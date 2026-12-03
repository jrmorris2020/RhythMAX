import sys, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '/home/claude/mv')
OUT = '/home/claude/rx/build/engine/img/'
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'
B4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16

def text_mask(s, size):
    ft = ImageFont.truetype(FONT, size, index=0)
    im = Image.new('L', (size * len(s) + 40, size * 2), 0)
    d = ImageDraw.Draw(im); d.fontmode = '1'
    d.text((10, 0), s, fill=255, font=ft)
    a = np.array(im) > 127
    ys, xs = np.nonzero(a)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

def shear(mask, k):
    h, w = mask.shape
    extra = int(abs(k) * h) + 2
    out = np.zeros((h, w + extra), bool)
    for y in range(h):
        off = int(round((h - 1 - y) * k))
        out[y, off:off + w] = mask[y]
    return out

def hexc(h):
    h = h.lstrip('#'); return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], np.float32) / 255

def chrome(mask, stops):
    """horizontal-band chrome gradient with dithered transitions. stops: list of (pos, hex)"""
    h, w = mask.shape
    yy, xx = np.mgrid[0:h, 0:w]
    v = (yy + 0.5) / h
    pos = np.array([s[0] for s in stops]); cols = np.stack([hexc(s[1]) for s in stops])
    idx = np.interp(v, pos, np.arange(len(stops)))
    th = B4[yy % 4, xx % 4]
    i0 = np.clip(np.floor(idx + th - 0.5).astype(int), 0, len(stops) - 1)
    rgb = cols[i0]
    return rgb

def build():
    S = 50
    r = shear(text_mask('Rhyth', S), 0.22)
    m = shear(text_mask('MAX', S + 6), 0.22)
    gap = 4
    H = max(r.shape[0], m.shape[0]) + 16
    W = r.shape[1] + m.shape[1] + gap + 20
    base = np.zeros((H, W, 4), np.float32)
    glow = np.zeros((H, W, 4), np.float32)
    oy_r = H - 8 - r.shape[0]
    oy_m = H - 8 - m.shape[0]
    ox_r, ox_m = 8, 8 + r.shape[1] + gap
    def place(mask, ox, oy, stops, neon, outline):
        M = np.zeros((H, W), bool); M[oy:oy + mask.shape[0], ox:ox + mask.shape[1]] = mask
        rgb = chrome(M, stops)
        d1 = cv2.dilate(M.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        d2 = cv2.dilate(M.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
        d3 = cv2.dilate(M.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
        base[d3 & ~d2, :3] = hexc(neon); base[d3 & ~d2, 3] = 1
        base[d2 & ~M, :3] = hexc(outline); base[d2 & ~M, 3] = 1
        base[M, :3] = rgb[M]; base[M, 3] = 1
        # bevel highlight on top edges
        up = M & ~np.roll(M, 1, 0)
        base[up, :3] = np.minimum(base[up, :3] + 0.35, 1)
        glow[d3 & ~d2, :3] = hexc(neon); glow[d3 & ~d2, 3] = 1
        glow[M, :3] = hexc(neon) * 0.45; glow[M, 3] = 1
        return M
    # lightning bolt across MAX
    bx0, by0 = ox_m + m.shape[1] * 0.30, oy_m - 8
    pts = [(bx0 + 0, by0), (bx0 + 34, by0 + 26), (bx0 + 24, by0 + 29), (bx0 + 58, by0 + 64), (bx0 + 16, by0 + 33), (bx0 + 27, by0 + 30)]
    bm = np.zeros((H, W), np.uint8)
    cv2.fillPoly(bm, [np.round(np.array(pts)).astype(np.int32)], 1, cv2.LINE_8)
    bm = bm.astype(bool)
    bo = cv2.dilate(bm.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~bm
    base[bo, :3] = hexc('#1a0412'); base[bo, 3] = 1
    base[bm, :3] = hexc('#fffbe0'); base[bm, 3] = 1
    glow[bm | bo, :3] = hexc('#ffe060'); glow[bm | bo, 3] = 1
    place(r, ox_r, oy_r, [(0, '#ffffff'), (0.32, '#d8f4ff'), (0.50, '#6ad0ff'), (0.52, '#1a3a8a'), (0.70, '#3a8ae0'), (1.0, '#c8f0ff')], '#19e6ff', '#08051a')
    Mm = place(m, ox_m, oy_m, [(0, '#fff6c0'), (0.30, '#ffd23f'), (0.50, '#ff8a2a'), (0.52, '#8a1040'), (0.72, '#ff2b8a'), (1.0, '#ffc0e8')], '#ff2bd6', '#1a0412')
    return base, glow

def save(rgba, path):
    Image.fromarray(np.clip(rgba * 255 + 0.5, 0, 255).astype(np.uint8), 'RGBA').save(path)

base, glow = build()
save(base, OUT + 'logo.png'); save(glow, OUT + 'logo_glow.png')
print('logo', base.shape)
