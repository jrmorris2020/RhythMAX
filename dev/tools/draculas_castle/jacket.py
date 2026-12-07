"""Song-select jacket (160x160) for Dracula's Castle: the keep's needle spire against the giant moon, cut
straight from the music video's 270x480 pixel canvas (t = 16.0 s), with the title in bone white.

    python3 jacket.py [OUT.png]      (default: songs/draculas_castle/jacket.png)
"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'songs', 'draculas_castle', 'jacket.png')
MV = os.path.join(ROOT, 'dev', 'mv', 'draculas_castle')
sys.path.insert(0, MV)
os.chdir(MV)
import timeline3 as tl   # noqa: E402

tl.scenes()
frame = tl.render_native(16.0)                     # 270x480 RGB, bloom included
arr = np.clip(frame[24:184, 55:215], 0, 1) * 255.0
ramp = np.clip((np.arange(160) - 98) / 40.0, 0, 1)[:, None, None]
arr = arr * (1 - 0.45 * ramp)                      # darker under the title
img = Image.fromarray(arr.astype(np.uint8), 'RGB')
d = ImageDraw.Draw(img)
d.fontmode = '1'                                   # no anti-aliasing: crisp pixels


def outlined(text, font, y, fill, edge, cx=80):
    ws = [d.textlength(c, font=font) for c in text]
    x = cx - sum(ws) / 2
    for c, w in zip(text, ws):
        xi = int(round(x))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx or dy:
                    d.text((xi + dx, y + dy), c, font=font, fill=edge)
        d.text((xi, y), c, font=font, fill=fill)
        x += w


outlined('ドラキュラ城', ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc', 23, index=0), 108,
         (244, 236, 216), (16, 6, 14))
outlined("DRACULA'S CASTLE", ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', 9), 141,
         (236, 72, 96), (12, 4, 10))
img.save(OUT)
print('jacket', OUT, img.size)
