#!/usr/bin/env python3
"""RhythMAX local server (optional).

You do NOT need this to play: just open RhythMAX.html in Chrome or Edge.
Run it if you want high scores written to scores/<song>.txt automatically
without linking a folder in OPTIONS. Python 3.7+ only, no extra packages.

    python3 server.py            (or double-click a "Start RhythMAX" launcher)

It only listens on this computer (127.0.0.1) and only writes .txt files
inside the scores folder next to this script.
"""
import json
import os
import re
import sys
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
SCORES = os.path.join(ROOT, 'scores')
PORT = 8168
MAX_BODY = 2 * 1024 * 1024
SONG_ID = re.compile(r'^[A-Za-z0-9_\-]{1,80}$')


class Handler(SimpleHTTPRequestHandler):
    # fixed types so the result never depends on the OS registry
    extensions_map = {
        '': 'application/octet-stream',
        '.html': 'text/html; charset=utf-8',
        '.js': 'text/javascript; charset=utf-8',
        '.css': 'text/css; charset=utf-8',
        '.json': 'application/json',
        '.txt': 'text/plain; charset=utf-8',
        '.png': 'image/png',
        '.jpg': 'image/jpeg',
        '.gif': 'image/gif',
        '.mp3': 'audio/mpeg',
        '.m4a': 'audio/mp4',
        '.ogg': 'audio/ogg',
        '.wav': 'audio/wav',
        '.mp4': 'video/mp4',
        '.webm': 'video/webm',
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def log_message(self, fmt, *args):  # keep the console quiet
        pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    # ---------------------------------------------------------------- API
    def do_GET(self):
        if self.path.split('?')[0] == '/api/ping':
            self._json(200, {'rhythmax': True})
            return
        self._send_file(head_only=False)

    def do_HEAD(self):
        self._send_file(head_only=True)

    def do_POST(self):
        m = re.match(r'^/api/scores/([^/?#]+)$', self.path)
        if not m:
            self._json(404, {'ok': False, 'error': 'not found'})
            return
        song_id = m.group(1)
        if not SONG_ID.match(song_id):
            self._json(400, {'ok': False, 'error': 'bad song id'})
            return
        try:
            length = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            length = -1
        if length < 0 or length > MAX_BODY:
            self._json(413, {'ok': False, 'error': 'too large'})
            return
        body = self.rfile.read(length)
        try:
            text = body.decode('utf-8')
        except UnicodeDecodeError:
            self._json(400, {'ok': False, 'error': 'not utf-8'})
            return
        os.makedirs(SCORES, exist_ok=True)
        path = os.path.join(SCORES, song_id + '.txt')
        tmp = path + '.tmp'
        with open(tmp, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
        os.replace(tmp, path)
        self._json(200, {'ok': True})

    def _json(self, code, obj):
        data = json.dumps(obj).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    # ---------------------------------------------------------------- static files with Range support
    # (browsers need byte ranges to seek inside the music and the video)
    def _send_file(self, head_only):
        path = self.translate_path(self.path)
        if os.path.isdir(path):
            index = os.path.join(path, 'RhythMAX.html')
            if os.path.isfile(index) and self.path.split('?')[0] in ('/', ''):
                self.send_response(302)
                self.send_header('Location', '/RhythMAX.html')
                self.send_header('Content-Length', '0')
                self.end_headers()
                return
            self.send_error(404)
            return
        if not os.path.isfile(path):
            self.send_error(404)
            return
        ctype = self.guess_type(path)
        size = os.path.getsize(path)
        start, end = 0, size - 1
        partial = False
        rng = self.headers.get('Range')
        if rng:
            m = re.match(r'^bytes=(\d*)-(\d*)$', rng.strip())
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    start = int(m.group(1))
                    if m.group(2):
                        end = min(int(m.group(2)), size - 1)
                else:  # suffix range: last N bytes
                    n = int(m.group(2))
                    start = max(0, size - n)
                if start >= size or start > end:
                    self.send_response(416)
                    self.send_header('Content-Range', 'bytes */%d' % size)
                    self.send_header('Content-Length', '0')
                    self.end_headers()
                    return
                partial = True
        length = end - start + 1 if size else 0
        self.send_response(206 if partial else 200)
        self.send_header('Content-Type', ctype)
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Length', str(length))
        if partial:
            self.send_header('Content-Range', 'bytes %d-%d/%d' % (start, end, size))
        self.end_headers()
        if head_only or not length:
            return
        try:
            with open(path, 'rb') as f:
                f.seek(start)
                remaining = length
                while remaining > 0:
                    chunk = f.read(min(256 * 1024, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass  # the browser cancelled the request (normal while seeking media)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def handle_error(self, request, client_address):
        exc = sys.exc_info()[1]
        if isinstance(exc, (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)):
            return
        super().handle_error(request, client_address)


def main():
    os.makedirs(SCORES, exist_ok=True)
    httpd = None
    for port in [PORT] + list(range(PORT + 1, PORT + 20)) + [0]:
        try:
            httpd = Server(('127.0.0.1', port), Handler)
            break
        except OSError:
            continue
    if httpd is None:
        print('Could not start the server. Just open RhythMAX.html in your browser instead.')
        return 1
    port = httpd.server_address[1]
    url = 'http://127.0.0.1:%d/RhythMAX.html' % port
    print('=' * 60)
    print(' RhythMAX is running at  ' + url)
    print(' High scores are saved to  ' + SCORES)
    print(' Keep this window open while you play. Close it (or Ctrl+C) to quit.')
    print('=' * 60)
    if '--no-browser' not in sys.argv:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
