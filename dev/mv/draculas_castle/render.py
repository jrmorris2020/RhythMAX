"""Render the Dracula's Castle MV: 2 worker processes, each piping yuv420p frames into its own x264
encoder, then concat the segments.

    python3 render.py                 1080x1920 master with the song muxed in (out/Draculas Castle MV.mp4)
    MV_SCALE=2 MV_CRF=18 python3 render.py
                                      the in-game copy: 540x960, video only (out/mv.mp4), which goes to
                                      songs/draculas_castle/mv.mp4

Every frame is a pure function of song time (timeline3.render_canvas), drawn on a 270x480 pixel canvas
and upscaled by MV_SCALE with bloom. Fonts used: DejaVu Serif Bold, Cardo Bold (google-fonts)."""
import os
import sys
import time
import subprocess
import multiprocessing as mp

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import *

OUT = os.environ.get('MV_OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out'))
SEG = os.path.join(OUT, 'segs')
SONG = os.environ.get('MV_SONG', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'songs', 'draculas_castle', 'audio.mp3'))
CRF = os.environ.get('MV_CRF', '17')
GAME = os.environ.get('MV_SCALE', '4') == '2'   # in-game copy: 540x960, video only


def enc_cmd(path):
    return ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', f'{OW}x{OH}', '-r', str(FPS),
            '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-tune', 'animation', '-crf', CRF,
            '-g', '60' if GAME else '40', '-keyint_min', '60' if GAME else '40', '-sc_threshold', '0', '-profile:v', 'high', '-level', '4.1',
            '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
            '-color_range', 'tv', '-threads', '1', '-x264-params', 'threads=1', path]


def worker(args):
    k, a, b = args
    from timeline3 import render_rgb, scenes
    scenes()
    path = os.path.join(SEG, f'seg{k}.mp4')
    p = subprocess.Popen(enc_cmd(path), stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(a, b):
        rgb = render_rgb(i)
        p.stdin.write(to_yuv420(rgb))
        if (i - a) % 150 == 0:
            el = time.time() - t0
            print(f'[w{k}] frame {i} ({i - a}/{b - a}) {el:.0f}s', flush=True)
    p.stdin.close()
    p.wait()
    return path, time.time() - t0


def main():
    os.makedirs(SEG, exist_ok=True)
    n = NFRAMES
    mid = (n // 2) // 40 * 40
    jobs = [(0, 0, mid), (1, mid, n)]
    t0 = time.time()
    with mp.get_context('fork').Pool(2) as pool:
        res = pool.map(worker, jobs)
    print('segments done', res, f'{time.time() - t0:.0f}s', flush=True)
    lst = os.path.join(SEG, 'list.txt')
    with open(lst, 'w') as f:
        for (pth, _) in res:
            f.write(f"file '{pth}'\n")
    vid = os.path.join(OUT, 'video_only.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', vid], check=True)
    if GAME:
        # the in-game copy: video only (the game plays the song itself), moov up front
        final = os.path.join(OUT, 'mv.mp4')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-map', '0:v', '-c', 'copy', '-movflags', '+faststart', final], check=True)
        print('final', final, f'{time.time() - t0:.0f}s', flush=True)
        return
    final = os.path.join(OUT, 'Draculas Castle MV.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', SONG, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', final], check=True)
    print('final', final, f'{time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    main()
