"""Render the MV: one H.264 file per scene (2 workers in parallel), concat with -c copy, mux the song."""
import os
import sys
import json
import time
import subprocess
import multiprocessing as mp

sys.path.insert(0, '/home/claude/mv')
ROOT = '/home/claude/mv'
SEGDIR = os.path.join(ROOT, 'segs')
CRF = os.environ.get('MV_CRF', '20')


def ff_cmd(path):
    return ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', '1080x1920',
            '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', CRF, '-tune', 'animation',
            '-profile:v', 'high', '-level:v', '4.1', '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '2',
            '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv',
            '-an', path]


def count_frames(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries',
                        'stream=nb_read_packets', '-of', 'csv=p=0', path], capture_output=True, text=True)
    return int(r.stdout.strip())


def render_segment(job):
    idx, name, i0, i1 = job
    out = os.path.join(SEGDIR, f'{idx:02d}_{name}.mp4')
    if os.path.exists(out) and count_frames(out) == i1 - i0:
        return out, 0.0
    from timeline import render_yuv
    tmp = os.path.join(SEGDIR, f'{idx:02d}_{name}.tmp.mp4')
    t0 = time.time()
    p = subprocess.Popen(ff_cmd(tmp), stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(render_yuv(i))
    p.stdin.close()
    rc = p.wait()
    if rc != 0:
        raise RuntimeError(f'ffmpeg failed on {name}')
    n = count_frames(tmp)
    if n != i1 - i0:
        raise RuntimeError(f'{name}: expected {i1 - i0} frames, got {n}')
    os.rename(tmp, out)
    return out, time.time() - t0


def main(only=None):
    from timeline import segments
    os.makedirs(SEGDIR, exist_ok=True)
    segs = segments()
    jobs = [(k, n, a, b) for k, (n, a, b) in enumerate(segs)]
    if only:
        jobs = [j for j in jobs if j[1] in only]
    # longest first so the two workers finish together
    order = sorted(jobs, key=lambda j: -(j[3] - j[2]))
    t0 = time.time()
    with mp.get_context('fork').Pool(2) as pool:
        for out, dt in pool.imap_unordered(render_segment, order):
            print(f'{os.path.basename(out)}  {dt:6.1f}s  (elapsed {time.time() - t0:6.1f}s)', flush=True)
    return [os.path.join(SEGDIR, f'{k:02d}_{n}.mp4') for k, n, a, b in jobs]


if __name__ == '__main__':
    only = sys.argv[1:] or None
    main(only)
