import json, sys, numpy as np, cv2
sys.path.insert(0, '/home/claude/rx/tools')
from chartgen import SECTIONS, RESTS
COLS = [(255,80,200),(80,220,255),(80,220,255),(255,80,200),(255,80,200),(80,220,255),(80,220,255),(255,80,200)]
def rhythm_col(n):
    if n % 4 == 0: return (60, 60, 255)     # quarter: red (BGR)
    if n % 2 == 0: return (255, 160, 40)    # 8th: blue
    return (40, 220, 255)                   # 16th: yellow
def render(d, b0, b1, out, beats_per_col=16, px_per_beat=36, lane_w=11):
    notes = json.load(open(f'/home/claude/rx/charts/{d}.json'))
    ncol = int(np.ceil((b1 - b0) / beats_per_col))
    colw = lane_w * 8 + 30
    Hh = beats_per_col * px_per_beat + 20
    img = np.full((Hh, ncol * colw + 10, 3), 18, np.uint8)
    for c in range(ncol):
        cb0 = b0 + c * beats_per_col
        x0 = 10 + c * colw
        for bb in range(beats_per_col + 1):
            y = Hh - 10 - bb * px_per_beat
            cv2.line(img, (x0, y), (x0 + lane_w * 8, y), (90, 90, 90) if (cb0 + bb) % 4 else (200, 200, 200), 1)
            if (cb0 + bb) % 4 == 0:
                cv2.putText(img, str(cb0 + bb), (x0 + lane_w * 8 + 2, y + 4), cv2.FONT_HERSHEY_PLAIN, 0.7, (200, 200, 200), 1)
        cv2.line(img, (x0 + lane_w * 4, 10), (x0 + lane_w * 4, Hh - 10), (70, 70, 70), 1)
        for (a, z) in RESTS:
            if a < cb0 + beats_per_col and z > cb0:
                ya = Hh - 10 - int((max(a, cb0) - cb0) * px_per_beat); yz = Hh - 10 - int((min(z, cb0 + beats_per_col) - cb0) * px_per_beat)
                cv2.rectangle(img, (x0, yz), (x0 + lane_w * 8, ya), (40, 20, 20), -1)
        for name, s, e, k in SECTIONS:
            if cb0 <= s < cb0 + beats_per_col:
                y = Hh - 10 - int((s - cb0) * px_per_beat)
                cv2.putText(img, name, (x0, y - 3), cv2.FONT_HERSHEY_PLAIN, 0.8, (120, 255, 120), 1)
        for (n, l, h) in notes:
            b = n / 4
            if not (cb0 <= b < cb0 + beats_per_col):
                continue
            y = Hh - 10 - int((b - cb0) * px_per_beat)
            x = x0 + l * lane_w + lane_w // 2
            if h > 0:
                yh = y - int(h / 4 * px_per_beat)
                cv2.rectangle(img, (x - 3, max(yh, 0)), (x + 3, y), (80, 200, 80), -1)
            cv2.rectangle(img, (x - 4, y - 3), (x + 4, y + 2), rhythm_col(n), -1)
    cv2.imwrite(out, img)
for d in sys.argv[1].split(','):
    render(d, int(sys.argv[2]), int(sys.argv[3]), f'/home/claude/rx/charts/viz_{d}_{sys.argv[2]}.png')
