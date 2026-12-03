"""VERSE B2 (beats 306-352): starry sky above the summit shrine, aurora curtains, and two film strips
replaying snapshots of the climb. Freeze-frame on the stop before the final chorus."""
import math
import numpy as np
import cv2
from core import *
from art import *
from fx import *

SKY_B2 = [(0.0, C('#020210')), (0.4, C('#050722')), (0.7, C('#0b1036')), (0.9, C('#141a4a')), (1.0, C('#1c2256'))]


def _thumbs():
    """render snapshots of earlier scenes (cached per process)."""
    from scene_intro import Intro
    from scene_a import SceneA, SceneA2
    from scene_b import SceneB
    from scene_c import Hyperdrive
    from scene_clouds import CloudSea
    shots = []
    plan = [(Intro, (), 30.0, 'draw', 250), (SceneA, (), 70.0, 'draw', 240), (SceneB, (), 120.0, 'scene', 240),
            (Hyperdrive, ('C',), 150.62, 'draw', 250), (CloudSea, ('night',), 214.0, 'draw', 250),
            (Hyperdrive, ('C',), 186.0, 'draw', 250), (CloudSea, ('night',), 246.0, 'draw', 300),
            (SceneA2, (), 272.05, 'draw', 330)]
    objs = {}
    for cls, args, b, meth, cy in plan:
        key = (cls.__name__, args)
        if key not in objs:
            objs[key] = cls(*args)
        c = Canvas()
        getattr(objs[key], meth)(c, tb(b))
        img = np.clip(c.base + cv2.GaussianBlur(c.emis, (0, 0), 1.2) * 0.8, 0, 1)
        y0 = int(np.clip(cy - 101, 0, H - 203))
        crop = img[y0:y0 + 203, :]
        shots.append(cv2.resize(crop, (64, 48), interpolation=cv2.INTER_AREA).astype(np.float32))
    return shots


class SceneB2:
    def __init__(self):
        self.t0, self.t1 = tb(306), tb(352)
        self.sky = make_sky(H, SKY_B2)
        self.stars = [make_stars(260, 91, -10, H), make_stars(140, 92, -10, H), make_stars(60, 93, -10, H)]
        rng = np.random.default_rng(94)
        # milky way: dense faint star dust along a diagonal band
        n = 900
        u = rng.random(n)
        v = rng.normal(0, 1, n)
        x = u * 340 - 35
        y = 40 + u * 330 + v * 18
        self.dust = (x.astype(np.int32), y.astype(np.int32), rng.random(n))
        self.curtains = [(150, 48, C('#28ff9a'), C('#7a4dff'), 1.0, 0.0),
                         (190, 40, C('#1ae0ff'), C('#ff3ad8'), 1.3, 2.1),
                         (120, 56, C('#5aff6a'), C('#1a8aff'), 0.8, 4.2)]
        self.thumbs = None
        self.raynoise = [fbm1d(W * 6, 3.0, 3, 96 + i) for i in range(3)]
        self.YY = np.arange(H, dtype=np.float32)[:, None]
        self.XS = np.arange(W, dtype=np.float32)
        # summit silhouette
        self.hill = 420 + 14 * np.sin(np.arange(W) / 60.0 + 0.5) + (fbm1d(W, 12, 3, 95) - 0.5) * 8

    def aurora(self, cv, t, amt):
        xs = self.XS
        for ci, (by, hgt, ca, cb, sp, ph) in enumerate(self.curtains):
            yb = by + 24 * np.sin(xs / 57.0 + t * 0.35 * sp + ph) + 9 * np.sin(xs / 21.0 - t * 0.7 + ph * 2)
            rn = self.raynoise[ci]
            idx = (xs.astype(np.int64) + int(t * 9 * sp)) % len(rn)
            rays = np.clip((rn[idx] - 0.30) * 2.4, 0, 1) ** 1.3
            rays *= 0.55 + 0.45 * np.sin(xs / 37.0 + t * 0.5 + ph) ** 2
            dy = yb[None, :] - self.YY
            I = np.where(dy >= 0, np.exp(-np.maximum(dy, 0) / hgt), np.exp(np.minimum(dy, 0) / 2.5)) * rays[None, :]
            I *= amt
            f = np.clip(dy / (hgt * 2.2), 0, 1)[..., None]
            col = ca[None, None, :] * (1 - f) + cb[None, None, :] * f
            q = np.floor(I * 4 + BAYER) / 4.0
            cv.base += col * (q[..., None] * 0.30)
            cv.emis += col * (I[..., None] * 0.22)

    def strip(self, cv, x0, offset, t, frozen):
        sw = 78
        pitch = 58
        film = C('#0b0a10')
        sub = cv.base[:, x0:x0 + sw]
        sub *= 0.12
        sub += film * 0.88
        # sprocket holes
        for y in range(int(-offset % 8) - 8, H, 8):
            for hx in (x0 + 3, x0 + sw - 7):
                rect(cv.base, hx, y, hx + 4, y + 3, C('#3a3646'))
        thumbs = self.thumbs
        k0 = int(math.floor(offset / pitch)) - 1
        for k in range(k0, k0 + H // pitch + 3):
            y = int(round(k * pitch - offset)) + 5
            if y > H or y < -pitch:
                continue
            img = thumbs[k % len(thumbs)]
            rect(cv.base, x0 + 6, y - 1, x0 + 6 + 66, y + 50, C('#2a2630'))
            blit(cv.base, img, np.ones(img.shape[:2], bool), x0 + 7, y)
            # frame number
            draw_text(cv.base, '%02d' % (k % 36), x0 + 8, y + 51, C('#c89a4a'))

    def shrine(self, cv, t, b):
        # hill
        for x in range(W):
            y0 = int(self.hill[x])
            cv.base[y0:, x] = C('#05040c')
            cv.base[y0, x] = C('#2a2a52')
        ink = C('#06050d')
        cx, gy = 135, 416
        # onbashira (far pair then near pair)
        for px, top, w_ in ((96, 300, 2), (174, 304, 2), (60, 250, 3), (210, 246, 3)):
            rect(cv.base, px, top, px + w_, gy + 20, ink)
            line(cv.base, (px, top), (px + w_ - 1, top - 3), ink)
            put(cv.base, px + w_, top + 2, C('#3a3a6a'))
        # honden: platform, body, sweeping roof
        rect(cv.base, cx - 40, gy - 6, cx + 41, gy, ink)
        rect(cv.base, cx - 30, gy - 26, cx + 31, gy - 6, ink)
        roof = []
        for i in range(21):
            u = i / 20.0
            x = cx - 50 + u * 100
            y = gy - 26 - 22 * (1 - (2 * u - 1) ** 2) ** 0.6 + 6 * abs(2 * u - 1) ** 6
            roof.append((x, y))
        poly(cv.base, [(cx - 52, gy - 24)] + roof + [(cx + 52, gy - 24)], ink)
        polyline(cv.base, roof, C('#3c3a78'))
        # chigi crossed finials
        line(cv.base, (cx - 6, gy - 54), (cx + 2, gy - 44), ink, 2)
        line(cv.base, (cx + 6, gy - 54), (cx - 2, gy - 44), ink, 2)
        # warm windows + lantern string between the near pillars
        for wx in (cx - 20, cx - 4, cx + 12):
            rect(cv.base, wx, gy - 20, wx + 7, gy - 10, C('#ff9a4a') * (0.85 + 0.15 * math.sin(t * 5 + wx)))
            rect(cv.emis, wx, gy - 20, wx + 7, gy - 10, C('#ff7a2a') * 0.5)
        pts = []
        for i in range(31):
            u = i / 30.0
            x = 63 + u * 148
            y = 262 + 34 * (1 - (2 * u - 1) ** 2)
            pts.append((x, y))
        polyline(cv.base, pts, C('#0c0a16'))
        for i in range(2, 30, 3):
            x, y = pts[i]
            lantern(cv, int(x), int(y) + 1, 1, flick=0.8 + 0.2 * math.sin(t * 7 + i))

    def draw(self, cv, t):
        b = bt(t)
        if self.thumbs is None:
            self.thumbs = _thumbs()
        frozen = 349.0 <= b < 351.0
        tt = tb(349.0) if frozen else t
        cv.base[:] = self.sky
        # star layers drifting downward (camera tilting up)
        for i, st in enumerate(self.stars):
            draw_stars(cv, tt, st, oy=tt * (2 + i * 3), wrap_h=H + 10, alpha=0.7 + i * 0.15)
        dx, dy, br = self.dust
        yy = (dy + int(tt * 2)) % H
        ok = (dx >= 0) & (dx < W)
        cv.base[yy[ok], dx[ok]] = np.maximum(cv.base[yy[ok], dx[ok]], (C('#3a3c6a') * (0.5 + br[ok, None])))
        self.aurora(cv, tt, 0.85 + 0.25 * beat_pulse(t, 0.4, every=4))
        self.shrine(cv, tt, b)
        # film strips
        self.strip(cv, 6, -tt * 26.0, tt, frozen)
        self.strip(cv, W - 6 - 78, tt * 26.0 + 29, tt, frozen)
        # playback HUD
        if 343.0 <= b < 344.0:
            cv.base *= 0.7 + 0.3 * (b - 343.0)
        viewfinder(cv, t, alpha=0.75, rec=False, tc=True, extra=('|| PAUSE' if frozen else '> PLAYBACK'))
        if frozen:
            mono(cv, C('#ffd9a8'), 0.8)
        if 348.0 <= b < 348.15:
            a = 1 - (b - 348.0) / 0.15
            cv.base[:] = np.minimum(cv.base + a * 0.5, 1)
            rect(cv.base, 0, 0, W, 3, NEON_W)
            rect(cv.base, 0, H - 3, W, H, NEON_W)
        if 351.0 <= b < 352.0:
            u = b - 351.0
            speed_lines(cv, t, 135, 240, int(30 + 50 * u), 0.4 + u, NEON_M, seed=9, inner=30 + 60 * (1 - u))
            cv.emis += NEON_W * 0.10 * u * u
