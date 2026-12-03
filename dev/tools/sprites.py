"""RhythMAX sprite sheets: arrows, receptors, explosions, logo, jacket."""
import sys, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '/home/claude/mv')
OUT = '/home/claude/rx/build/engine/img/'

def hexc(h):
    h = h.lstrip('#'); return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], np.float32) / 255

# rhythm colours: base, light, dark
COLS = {
    'q':  ('#ff3a7a', '#ffc0d8', '#8a0838'),   # quarter  - hot pink/red
    'e':  ('#2aa8ff', '#c0ecff', '#0a3a8a'),   # eighth   - electric blue
    't':  ('#b45aff', '#e8c8ff', '#4a1290'),   # 12th     - purple
    's':  ('#ffd23f', '#fff6c0', '#8a5a08'),   # 16th     - gold
    'o':  ('#46ff9a', '#c8ffe0', '#0a7a3c'),   # other    - green
}
ORDER = ['q', 'e', 't', 's', 'o']
B4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16

def arrow_mask(n=32):
    pts = np.array([(11, 2), (20, 2), (20, 13), (28, 13), (15.5, 28.5), (3, 13), (11, 13)], np.float64)
    m = np.zeros((n, n), np.uint8)
    cv2.fillPoly(m, [np.round(pts).astype(np.int32)], 1, cv2.LINE_8)
    return m.astype(bool)

def shade_arrow(mask, base, light, dark, core=True):
    n = mask.shape[0]
    rgba = np.zeros((n, n, 4), np.float32)
    yy, xx = np.mgrid[0:n, 0:n]
    # vertical gradient light→base→dark with ordered dithering
    v = (yy - 2) / 26.0
    th = B4[yy % 4, xx % 4]
    c_light, c_base, c_dark = hexc(light), hexc(base), hexc(dark)
    g = np.where((v * 3 + th * 0.9)[..., None] < 1.0, c_light * 0.55 + c_base * 0.45,
                 np.where((v * 3 + th * 0.9)[..., None] < 2.2, c_base, c_base * 0.6 + c_dark * 0.4))
    rgba[..., :3] = g
    rgba[..., 3] = mask
    # bevel: top/left edges light, bottom/right edges dark
    up = mask & ~np.roll(mask, 1, 0)
    lf = mask & ~np.roll(mask, 1, 1)
    dn = mask & ~np.roll(mask, -1, 0)
    rt = mask & ~np.roll(mask, -1, 1)
    rgba[up | lf, :3] = c_light
    rgba[dn | rt, :3] = c_dark
    # outline
    dil = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    ol = dil & ~mask
    rgba[ol] = [0.03, 0.01, 0.06, 1.0]
    if core:
        # glowing core stripe + chevron
        for y in range(5, 15):
            rgba[y, 15:17, :3] = np.minimum(c_light * 0.4 + 0.65, 1)
        for k in range(5):
            y = 16 + k
            rgba[y, 15 - (4 - k):17 + (4 - k) - 0, :3] = np.where(
                np.arange(15 - (4 - k), 17 + (4 - k))[:, None] % 1 == 0, np.minimum(c_light * 0.5 + 0.55, 1), 0)[:, :]
    return rgba

def rot(img, d):
    # base sprite points DOWN. directions: 0=left 1=down 2=up 3=right
    if d == 1: return img
    if d == 2: return img[::-1].copy()
    if d == 0: return np.rot90(img, k=-1).copy()   # down -> left
    return np.rot90(img, k=1).copy()                # down -> right

def receptor(mask, pressed=False):
    n = mask.shape[0]
    rgba = np.zeros((n, n, 4), np.float32)
    dil = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    ero = cv2.erode(mask.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    ring = mask & ~ero
    if not pressed:
        rgba[mask] = [0.06, 0.05, 0.16, 0.55]
        rgba[ring] = [0.70, 0.74, 0.92, 1.0]
        rgba[dil & ~mask] = [0.02, 0.01, 0.05, 0.9]
        rgba[ero & ~cv2.erode(ero.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)] = [0.30, 0.32, 0.55, 0.8]
    else:
        rgba[mask] = [0.92, 0.97, 1.0, 0.92]
        rgba[ring] = [1.0, 1.0, 1.0, 1.0]
        rgba[dil & ~mask] = [0.10, 0.85, 1.0, 1.0]
    return rgba

def explosion_frames(base, light, n=64, frames=8):
    out = []
    c_base, c_light = hexc(base), hexc(light)
    for f in range(frames):
        u = f / (frames - 1)
        img = np.zeros((n, n, 4), np.float32)
        c = n / 2 - 0.5
        yy, xx = np.mgrid[0:n, 0:n]
        d = np.sqrt((xx - c) ** 2 + (yy - c) ** 2)
        r = 9 + 20 * (1 - (1 - u) ** 2)
        thick = 3.5 * (1 - u) + 1.0
        ringm = np.abs(d - r) < thick / 2 + 0.3
        a = (1 - u) ** 0.8
        img[ringm, :3] = c_light * 0.5 + 0.5
        img[ringm, 3] = a
        inner = (np.abs(d - r) < thick / 2 + 1.3) & ~ringm
        img[inner, :3] = c_base
        img[inner, 3] = a * 0.9
        # core flash on early frames
        if u < 0.35:
            cm = d < (10 * (1 - u / 0.35) + 2)
            img[cm, :3] = 1.0
            img[cm, 3] = 1 - u / 0.35
        # sparks
        for k in range(8):
            ang = k * math.pi / 4 + 0.2
            r0, r1 = r + 2, r + 2 + 8 * (1 - u)
            for t in np.linspace(0, 1, 10):
                rr = r0 + (r1 - r0) * t
                x, y = int(round(c + math.cos(ang) * rr)), int(round(c + math.sin(ang) * rr))
                if 0 <= x < n and 0 <= y < n:
                    img[y, x, :3] = c_light * 0.6 + 0.4
                    img[y, x, 3] = a
        out.append(img)
    return out

def to_png(rgba, path):
    a = np.clip(rgba * 255 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(a, 'RGBA').save(path)

if __name__ == '__main__':
    m = arrow_mask()
    # notes sheet: rows 0-4 colours (q,e,t,s,o), row 5 receptor idle, row 6 receptor pressed; cols = dirs L D U R
    sheet = np.zeros((32 * 7, 32 * 4, 4), np.float32)
    for r, key in enumerate(ORDER):
        base, light, dark = COLS[key]
        a = shade_arrow(m, base, light, dark)
        for d in range(4):
            sheet[r * 32:(r + 1) * 32, d * 32:(d + 1) * 32] = rot(a, d)
    for d in range(4):
        sheet[5 * 32:6 * 32, d * 32:(d + 1) * 32] = rot(receptor(m), d)
        sheet[6 * 32:7 * 32, d * 32:(d + 1) * 32] = rot(receptor(m, True), d)
    to_png(sheet, OUT + 'notes.png')
    # explosions: rows = q,e,t,s,o,gold(burst); 8 frames of 64x64
    ex = np.zeros((64 * 6, 64 * 8, 4), np.float32)
    keys = ORDER + ['g']
    for r, key in enumerate(keys):
        base, light = (COLS[key][0], COLS[key][1]) if key != 'g' else ('#ffb020', '#fff2b0')
        for f, img in enumerate(explosion_frames(base, light)):
            ex[r * 64:(r + 1) * 64, f * 64:(f + 1) * 64] = img
    to_png(ex, OUT + 'burst.png')
    print('sheets ok')
