"""Check that beat-synced pulses in the encoded video land on the song's beat grid."""
import sys, subprocess, numpy as np
sys.path.insert(0, '/home/claude/mv')
from core import *
path = sys.argv[1]
# decode at native size (270x480) – nearest keeps the pixel grid
p = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-t', '6.0', '-vf', 'scale=270:480:flags=neighbor',
                    '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
fr = np.frombuffer(p.stdout, np.uint8).reshape(-1, 480, 270, 3).astype(np.float32)
# horizon line in the intro wireframe pulses on every beat (beats 2..16)
sig = fr[:, 370:375, 20:250].mean(axis=(1, 2, 3))
n = len(sig)
ts = np.arange(n) / FPS + EVAL_LEAD
exp_ = np.array([beat_pulse(t, 0.15) if bt(t) >= 2 else 0.0 for t in ts])
sel = (bt(ts) >= 3.0) & (bt(ts) < 15.5)
s = sig[sel] - sig[sel].mean()
best = None
for lag in range(-4, 5):
    e = np.roll(exp_, lag)[sel]
    e = e - e.mean()
    c = (s * e).sum() / np.sqrt((s * s).sum() * (e * e).sum())
    print(f'lag {lag:+d} frames: corr {c:.3f}')
    if best is None or c > best[0]:
        best = (c, lag)
print('best lag (frames):', best[1], ' corr', round(best[0], 3))
# frames where the measured pulse jumps vs beat times
d = np.diff(sig)
jumps = np.where(d > np.percentile(d, 97))[0] + 1
for j in jumps[:10]:
    b = bt(j / FPS)
    print(f'jump at frame {j} (display t={j / FPS:.3f}s) → nearest beat {round(b)} at {tb(round(b)):.3f}s, offset {(j / FPS - tb(round(b))) * 1000:+.0f} ms')
