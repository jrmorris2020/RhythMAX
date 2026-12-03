# Renders the katakana sub-logo "リズマックス" as crisp 1-bit pixel art with gradient + outline.
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

out = sys.argv[1]
size = int(sys.argv[2]) if len(sys.argv) > 2 else 15
font = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc', size, index=0)
text = 'リズマックス'
glyphs = []
for ch in text:
    im = Image.new('L', (size * 2, size * 2), 0)
    d = ImageDraw.Draw(im)
    d.fontmode = '1'
    d.text((size // 2, size // 4), ch, font=font, fill=255)
    a = np.array(im) > 127
    glyphs.append(a)
# common vertical crop, per-glyph horizontal crop
rows = np.where(np.any(np.stack([g.any(axis=1) for g in glyphs]), axis=0))[0]
y0, y1 = rows[0], rows[-1] + 1
crops = []
for g in glyphs:
    g = g[y0:y1]
    cols = np.where(g.any(axis=0))[0]
    crops.append(g[:, cols[0]:cols[-1] + 1])
gap = 2
h = y1 - y0
w = sum(c.shape[1] for c in crops) + gap * (len(crops) - 1)
mask = np.zeros((h, w), bool)
x = 0
for c in crops:
    mask[:, x:x + c.shape[1]] |= c
    x += c.shape[1] + gap
# pad for outline
P = 2
m = np.pad(mask, P)
H, Wd = m.shape
outline = np.zeros_like(m)
for dy in (-1, 0, 1):
    for dx in (-1, 0, 1):
        outline |= np.roll(np.roll(m, dy, 0), dx, 1)
outline &= ~m
img = np.zeros((H, Wd, 4), np.uint8)
# vertical gradient white -> pink -> magenta
top = np.array([255, 255, 255]); mid = np.array([255, 170, 236]); bot = np.array([255, 43, 214])
for yy in range(H):
    u = (yy - P) / max(1, h - 1)
    u = min(1, max(0, u))
    col = top + (mid - top) * (u / 0.5) if u < 0.5 else mid + (bot - mid) * ((u - 0.5) / 0.5)
    img[yy, m[yy]] = list(col.astype(int)) + [255]
img[outline] = [5, 3, 12, 255]
Image.fromarray(img, 'RGBA').save(out)
print(out, img.shape[1], 'x', img.shape[0])
