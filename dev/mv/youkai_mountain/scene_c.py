"""CHORUS (beats 144-210) and FINAL CHORUS (beats 352-418): flight through a tunnel of torii gates
over a neon grid toward the mountain. One gate flares on every beat; bullet-hell rings on downbeats."""
import math
import numpy as np
import cv2
from core import *
from art import *
from fx import *

SKY_C = pal('#05020f', '#0b0420', '#160732', '#250a46', '#3b0d58', '#561266', '#77186e', '#9c2270')
FLOOR_C = pal('#020106', '#04020a', '#070310', '#0b0517', '#12081f', '#1d0b2c')
SKY_C2 = pal('#010210', '#020620', '#040c34', '#071548', '#0b205e', '#112e78', '#1a4094', '#2856b0')
FLOOR_C2 = pal('#010208', '#02040e', '#030716', '#050b20', '#08102a', '#0c1838')
WATER_C = pal('#020108', '#04030d', '#070515', '#0b081d', '#100b27', '#171033')
MOON_RED = pal('#2a0610', '#58101e', '#8e1c24', '#c2322c', '#e85e36', '#ffa25e')
SUN = pal('#ff2b8a', '#ff4a6a', '#ff6a4a', '#ff8a3a', '#ffae3a', '#ffd25a', '#fff08a')
KANJI_RING = '風雷山月天狗葉神'


class Hyperdrive:
    def __init__(self, mode='C'):
        self.mode = mode
        self.b0, self.b1 = (144, 210) if mode == 'C' else (352, 418)
        self.cx, self.hy, self.f, self.camh = 135.0, 236.0, 190.0, 1.1
        self.D = 3.0
        self.v = self.D / SPB
        self.Zhit = 2.6
        self.Zoff = self.D - self.Zhit
        self.stars = make_stars(220, 61 if mode == 'C' else 62, -40, 250, -40, W + 40)
        xs = np.arange(-60, W + 60)
        prof = massif(len(xs), [(190, 40, 60, 1.4), (120, 70, 40, 1.5), (270, 66, 46, 1.5), (360, 84, 40, 1.5),
                                (40, 84, 40, 1.5)], 100, 5, 9, 63)
        self.mx = xs.astype(np.float32)
        self.mh = np.clip(100 - prof, 0, None) * 0.9
        self.sky_pal = SKY_C if mode == 'C' else SKY_C2
        self.floor_pal = FLOOR_C if mode == 'C' else FLOOR_C2
        self.grid_col = NEON_M if mode == 'C' else NEON_C
        self.gate_neon = NEON_C if mode == 'C' else NEON_M
        self._bg_cache = {}
        rng = np.random.default_rng(64)
        self.flock = [(rng.random() * 30, rng.random() * 26, rng.random()) for _ in range(8)]
        rng2 = np.random.default_rng(65)
        self.rip = [(rng2.random() * 46.0, (rng2.random() - 0.5) * 2 * (rng2.random() ** 0.7) * 16.0,
                     0.4 + rng2.random() * 1.8, rng2.random()) for _ in range(240)]
        self.streaks = [(rng2.random() * W, -96 + k * 13 + rng2.random() * 6, 50 + rng2.random() * 110,
                         2 + int(rng2.random() * 3), 1.5 + rng2.random() * 4.0) for k in range(6)]
        if mode == 'C':
            self.floor_pal = WATER_C
        self.words = {144: '疾風', 160: '天狗', 176: '紅葉', 192: '妖怪の山'} if mode == 'C' else \
                     {352: '神速', 368: '雷光', 384: '天地', 400: '妖怪の山'}

    # ------------------------------------------------------------------ geometry helpers
    def theta(self, b):
        if self.mode == 'C':
            a, z = 176.0, 192.0
            amp = 0.11
        else:
            a, z = 384.0, 400.0
            amp = 0.15
        if not (a - 1 <= b <= z + 1):
            return 0.0
        env = smooth((b - (a - 1)) / 2.0) * (1 - smooth((b - (z - 1)) / 2.0))
        return amp * env * math.sin((b - a) / 8.0 * math.pi)

    def rot(self, x, y, th):
        if th == 0.0:
            return (x, y)
        dx, dy = x - self.cx, y - self.hy
        c, s = math.cos(th), math.sin(th)
        return (self.cx + dx * c - dy * s, self.hy + dx * s + dy * c)

    def rots(self, pts, th):
        return [self.rot(x, y, th) for x, y in pts]

    def background(self, th):
        key = round(th, 3)
        if key in self._bg_cache:
            return self._bg_cache[key]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        c, s = math.cos(-th), math.sin(-th)
        dx, dy = xx - self.cx, yy - self.hy
        yr = dx * s + dy * c
        sky_v = np.clip((1 - (-yr) / 236.0), 0, 1) ** 1.6 * (len(self.sky_pal) - 1)
        floor_v = np.clip(1 - yr / 80.0, 0, 1) ** 2.0 * (len(self.floor_pal) - 1)
        img = np.where((yr < 0)[..., None], pal_map(sky_v, self.sky_pal), pal_map(floor_v, self.floor_pal))
        img = img.astype(np.float32)
        if len(self._bg_cache) > 64:
            self._bg_cache.clear()
        self._bg_cache[key] = img
        return img

    # ------------------------------------------------------------------ elements
    def sun(self, cv, t, th, b, mirror=False):
        R = 50
        sx, sy = self.rot(self.cx, self.hy + (44 if mirror else -44), th)
        x0, x1 = int(sx - R - 1), int(sx + R + 2)
        y0, y1 = int(sy - R - 1), int(sy + R + 2)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        c, s = math.cos(-th), math.sin(-th)
        lx = (xx - sx) * c - (yy - sy) * s
        ly = (xx - sx) * s + (yy - sy) * c
        if mirror:
            ly = -ly
        d = np.sqrt(lx * lx + ly * ly)
        inside = d <= R
        # slats in the lower half, widening downward
        band = (ly > 4) & (np.mod(ly, 9.0) < np.clip((ly - 4) / 10.0, 0, 6))
        inside &= ~band
        v = np.clip((1 - (ly + R) / (2 * R)) * (len(SUN) - 1) + 0.3, 0, len(SUN) - 1)
        col = pal_map(v, SUN, x0, y0)
        p = beat_pulse(t, 0.3, every=4)
        sub_b = np.zeros((y1 - y0, x1 - x0, 3), np.float32)
        sub_b[inside] = col[inside]
        if mirror:
            # reflection: dim, only below the horizon, every other row (glossy floor)
            yrow = np.arange(y0, y1)[:, None]
            below = (yrow - self.hy) * math.cos(th) > 1
            inside &= below & ((np.arange(y0, y1)[:, None] % 2) == 0)
            blit(cv.base, sub_b * 0.32, inside, x0, y0)
            blit(cv.emis, sub_b * 0.08, inside, x0, y0)
            return
        blit(cv.base, sub_b, inside, x0, y0)
        blit(cv.emis, sub_b * (0.35 + 0.25 * p), inside, x0, y0)

    def blood_moon(self, cv, t, th, b):
        mx, my = self.rot(self.cx, self.hy - 50, th)
        p = beat_pulse(t, 0.35, every=4)
        draw_moon(cv, int(round(mx)), int(round(my)), 50, glow=0.16 + 0.10 * p, seed=13, light=(-0.35, -0.45),
                  palette=MOON_RED)

    def cloud_streaks(self, cv, t, th):
        for (x0, dy, ln, thick, sp) in self.streaks:
            x = (x0 + t * sp) % (W + 200) - 100
            y = self.hy - 50 + dy
            a = self.rot(x, y, th)
            bb = self.rot(x + ln, y, th)
            line(cv.base, a, bb, C('#0c0614'), thick)
            a2 = self.rot(x + 3, y - thick // 2 - 1, th)
            b2 = self.rot(x + ln - 3, y - thick // 2 - 1, th)
            line(cv.base, a2, b2, C('#5a1626'))

    def water(self, cv, t, th, zc):
        f, camh, cx, hy = self.f, self.camh, self.cx, self.hy
        span = 46.0
        for (z0, X, L, br) in self.rip:
            z = (z0 - zc) % span
            if z < 0.5:
                continue
            y = hy + f * camh / z
            if y > H + 4:
                continue
            half = f * L / z * 0.5
            x = cx + f * X / z
            near_path = abs(X) < 1.1
            fade = max(0.0, 1.0 - z / span) ** 0.8
            if near_path:
                col = mix(C('#5a1a2a'), C('#ffb070'), (0.35 + 0.65 * br) * fade)
                e = C('#ff6a3a') * 0.35 * fade * br
            else:
                col = mix(C('#0c0a1c'), C('#3a3070'), (0.3 + 0.7 * br) * fade)
                e = None
            a = self.rot(x - half, y, th)
            bb = self.rot(x + half, y, th)
            line(cv.base, a, bb, col)
            if e is not None:
                line(cv.emis, a, bb, e)
        # moonlight glitter path straight below the moon
        rng = np.random.default_rng(int(t * 12))
        for i in range(34):
            yy = hy + 3 + (rng.random() ** 1.5) * (H - hy)
            w = 2 + rng.random() * (4 + (yy - hy) * 0.10)
            xx = cx + (rng.random() - 0.5) * (6 + (yy - hy) * 0.22)
            c = mix(C('#ff7a4a'), C('#fff0c0'), rng.random())
            a = self.rot(xx - w / 2, yy, th)
            bb = self.rot(xx + w / 2, yy, th)
            line(cv.base, a, bb, c * (0.55 + 0.45 * rng.random()))
            line(cv.emis, a, bb, C('#ff8a4a') * 0.25)
        a = self.rot(-80, hy, th)
        bb = self.rot(W + 80, hy, th)
        line(cv.base, a, bb, C('#4a1628'))
        line(cv.emis, a, bb, C('#ff4a5a') * (0.25 + 0.35 * beat_pulse(t, 0.3, every=4)))

    def ripple_rings(self, cv, t, th, zc, b):
        k0 = int(math.floor(b))
        for k in range(k0 - 2, k0 + 1):
            if k < self.b0:
                continue
            age = t - tb(k)
            if age < 0 or age > 0.8:
                continue
            # the gate that flared on beat k (it was at Zhit at that moment)
            zb = self.Zhit - self.v * age
            if zb < 0.9:
                continue
            sc = self.f / zb
            base_y = self.hy + self.f * self.camh / zb
            col = NEON_C if k % 2 == 0 else NEON_M
            for j, lag in enumerate((0.0, 0.22)):
                u = (age - lag) / 0.58
                if not (0 <= u <= 1):
                    continue
                for sgn in (-1, 1):
                    px = self.cx + sgn * 1.16 * sc
                    c = self.rot(px, base_y, th)
                    rx = max(1, int(sc * (0.25 + 0.9 * u)))
                    ry = max(1, int(rx * 0.22))
                    cv2.ellipse(cv.emis, (int(c[0]), int(c[1])), (rx, ry), math.degrees(th), 0, 360,
                                tup(col * 0.9 * (1 - u)), 1, cv2.LINE_8)
                    cv2.ellipse(cv.base, (int(c[0]), int(c[1])), (rx, ry), math.degrees(th), 0, 360,
                                tup(mix(C('#000000'), mix(col, NEON_W, 0.4), 0.8 * (1 - u))), 1, cv2.LINE_8)

    def mandala(self, cv, t, th, b):
        cx, cy = self.rot(self.cx, self.hy - 50, th)
        p = beat_pulse(t, 0.25)
        pd = beat_pulse(t, 0.35, every=4)
        col = hsv(0.83 + 0.05 * math.sin(b * 0.2), 0.8, 1.0) if b < 400 else hsv((b * 0.03) % 1.0, 0.85, 1.0)
        col2 = NEON_C
        rot = b * 0.12
        for r, cc, a in ((60 + 4 * pd, col, 0.9), (46, col2, 0.7), (30, col, 0.8)):
            ring(cv, cx, cy, r, cc, amt=a * (0.7 + 0.5 * p))
        for k in range(24):
            a = rot + k * math.pi / 12
            r0, r1 = 46, 52 if k % 2 else 56
            p0 = (cx + math.cos(a) * r0, cy + math.sin(a) * r0)
            p1 = (cx + math.cos(a) * r1, cy + math.sin(a) * r1)
            line(cv.emis, p0, p1, col2 * 0.8)
            line(cv.base, p0, p1, mix(col2, NEON_W, 0.5))
        for tri in range(2):
            pts = [(cx + 30 * math.cos(-rot * 1.5 + tri * math.pi + k * 2 * math.pi / 3 - math.pi / 2),
                    cy + 30 * math.sin(-rot * 1.5 + tri * math.pi + k * 2 * math.pi / 3 - math.pi / 2)) for k in range(3)]
            polyline(cv.emis, pts, col * (0.9 + 0.6 * p), closed=True)
            polyline(cv.base, pts, mix(col, NEON_W, 0.5), closed=True)
        mirrored = 384.0 <= b < 400.0
        for k, ch in enumerate(KANJI_RING):
            a = -rot * 0.8 + k * 2 * math.pi / len(KANJI_RING)
            if mirrored:
                # the kaleidoscope would mirror-write glyphs: use diamond markers instead
                dx_, dy_ = cx + math.cos(a) * 72, cy + math.sin(a) * 72
                pts = [(dx_, dy_ - 3), (dx_ + 3, dy_), (dx_, dy_ + 3), (dx_ - 3, dy_)]
                poly(cv.base, pts, mix(col, NEON_W, 0.6))
                poly(cv.emis, pts, col * 0.7)
                continue
            km = kanji_mask(ch, 11, 'sans')
            kx = cx + math.cos(a) * 72 - km.shape[1] / 2
            ky = cy + math.sin(a) * 72 - km.shape[0] / 2
            blit(cv.base, np.broadcast_to(mix(col, NEON_W, 0.6), km.shape + (3,)), km, kx, ky)
            blit(cv.emis, np.broadcast_to(col * 0.6, km.shape + (3,)), km, kx, ky)
        circle(cv.emis, (cx, cy), 6 + 3 * p, NEON_W * (0.5 + 0.8 * pd))
        circle(cv.base, (cx, cy), 4, NEON_W)

    def mountains(self, cv, th, t, mirror=False):
        if mirror:
            pts = [(x, self.hy + h * 0.9) for x, h in zip(self.mx[::2], self.mh[::2])]
            poly_pts = [(self.mx[0], self.hy)] + pts + [(self.mx[-1], self.hy)]
            poly(cv.base, self.rots(poly_pts, th), C('#040208') if self.mode == 'C' else C('#01030a'))
            if self.mode != 'C':
                polyline(cv.emis, self.rots(pts, th), NEON_M * 0.18)
            return
        pts = [(x, self.hy - h) for x, h in zip(self.mx[::2], self.mh[::2])]
        poly_pts = [(self.mx[0], self.hy + 2)] + pts + [(self.mx[-1], self.hy + 2)]
        poly(cv.base, self.rots(poly_pts, th), C('#06030d') if self.mode == 'C' else C('#02040c'))
        rp = self.rots(pts, th)
        p = beat_pulse(t, 0.3, every=2)
        if self.mode == 'C':
            polyline(cv.base, rp, C('#8a2a36'))
            polyline(cv.emis, rp, C('#ff4a4a') * (0.12 + 0.12 * p))
            return
        polyline(cv.emis, rp, NEON_M * (0.5 + 0.6 * p))
        polyline(cv.base, rp, mix(NEON_M, NEON_W, 0.3) * 0.8)

    def floor(self, cv, t, th, zc, amt):
        f, camh, cx, hy = self.f, self.camh, self.cx, self.hy
        col = self.grid_col
        znear, zfar = 0.35, 60.0
        for i in range(-10, 11):
            X = i * 1.5
            a = self.rot(cx + f * X / znear, hy + f * camh / znear, th)
            bb = self.rot(cx + f * X / zfar, hy + f * camh / zfar, th)
            k = 1.0 - abs(i) / 12.0
            rail = abs(abs(X) - 3.0) < 1e-6
            line(cv.emis, a, bb, col * amt * (0.9 if rail else 0.45) * k)
            line(cv.base, a, bb, mix(C('#000000'), col, 0.5 if rail else 0.3) * k)
        sp = 1.5
        Z = sp - (zc % sp)
        zfar = 34.0
        while Z < zfar:
            if Z > znear:
                y = hy + f * camh / Z
                fade = min(1.0, (Z - znear) * 2.0) * max(0.0, 1.0 - Z / zfar) ** 1.6
                a = self.rot(cx - f * 16 / Z, y, th)
                bb = self.rot(cx + f * 16 / Z, y, th)
                line(cv.emis, a, bb, col * amt * 0.8 * fade)
                line(cv.base, a, bb, mix(C('#000000'), col, 0.55) * fade)
            Z += sp
        # horizon line glow
        a = self.rot(-80, hy, th)
        bb = self.rot(W + 80, hy, th)
        pd = beat_pulse(t, 0.3, every=4)
        line(cv.emis, a, bb, col * (0.8 + 1.0 * pd))
        line(cv.base, a, bb, mix(col, NEON_W, 0.6))

    def gate(self, cv, z, th, glow, outline_only, neon, lantern_on=True, t=0.0, mirror=False):
        if z < 1.25:
            return
        target = cv
        near = z < 2.25 and not mirror
        if near:
            target = Canvas()
            target.base[:] = cv.base
            target.emis[:] = 0
        sc = self.f / z
        base_y = self.hy + self.f * self.camh / z
        fog = clamp((z - 4.0) / 36.0)
        fogc = self.sky_pal[-2]
        main = mix(VERMILION[3], fogc, fog * 0.9)
        dark = mix(VERMILION[1], fogc, fog * 0.9)
        top = mix(C('#140609'), fogc, fog * 0.75)
        if mirror:
            main, dark, top = main * 0.30, dark * 0.30, top * 0.5
        shapes = torii_shapes(self.cx, base_y, sc)
        def M(pts):
            return [(x, 2 * base_y - y) for x, y in pts] if mirror else pts
        for name, pts in shapes:
            rp = self.rots(M(pts), th)
            if not outline_only:
                poly(target.base, rp, top if name in ('kasagi', 'kamaki') else main)
                if name == 'pillar' and sc > 8:
                    xs = [p[0] for p in pts]
                    ys = [p[1] for p in pts]
                    xm = (min(xs) + max(xs)) / 2
                    dpts = [(xm, max(ys)), (max(xs), max(ys)), (max(xs) - (max(xs) - min(xs)) * 0.12, min(ys)), (xm, min(ys))]
                    poly(target.base, self.rots(M(dpts), th), dark)
                if name in ('kasagi', 'shimaki') and sc > 10 and not mirror:
                    ys = [p[1] for p in pts]
                    xs = [p[0] for p in pts]
                    a = self.rot(min(xs) + 2, max(ys) - 1, th)
                    bb = self.rot(max(xs) - 2, max(ys) - 1, th)
                    line(target.base, a, bb, mix(VERMILION[4], fogc, fog))
            g = glow * (1 - fog * 0.7) * (0.25 if mirror else 1.0)
            if g > 0.01:
                polyline(target.emis, rp, neon * g, closed=True)
                if outline_only:
                    polyline(target.base, rp, np.minimum(mix(neon, NEON_W, 0.4) * (0.35 + g), 1) * (0.4 if mirror else 1.0), closed=True)
        if lantern_on and z < 18 and not mirror:
            for s_ in (-0.72, 0.72):
                lx, ly = self.cx + s_ * sc, base_y - 1.72 * sc
                rr = min(5.0, max(1.0, 0.13 * sc))
                lp = self.rot(lx, ly, th)
                line(target.base, self.rot(lx, base_y - 2.02 * sc, th), self.rot(lx, ly - rr * 1.2, th), C('#100608'))
                cv2.ellipse(target.base, (int(lp[0]), int(lp[1])), (int(rr), int(rr * 1.3)), math.degrees(th), 0, 360,
                            tup(mix(C('#ff6a3a'), C('#ffd27a'), 0.55)), -1, cv2.LINE_8)
                if rr >= 3:
                    for yy_ in (-1, 1):
                        a = self.rot(lx - rr, ly + yy_ * rr * 1.3, th)
                        bb = self.rot(lx + rr, ly + yy_ * rr * 1.3, th)
                        line(target.base, a, bb, C('#140608'))
                cv2.ellipse(target.emis, (int(lp[0]), int(lp[1])), (int(rr), int(rr * 1.3)), math.degrees(th), 0, 360,
                            tup(C('#ff8a3a') * (0.6 * (1 - fog))), -1, cv2.LINE_8)
        if near:
            # hologram dissolve as the gate passes the camera; neon edge stays
            cov = clamp((z - 1.25) / 1.0)
            th_ = bayer_tile(H, W)
            sel = th_ < cov
            cv.base[sel] = target.base[sel]
            cv.emis += target.emis * (0.5 + 0.5 * cov)

    def bursts(self, cv, t, b, th):
        cx, cy = self.rot(self.cx, self.hy - 44, th)
        evs = []
        k0 = int(math.floor(b))
        for k in range(k0 - 4, k0 + 1):
            if k < self.b0 or k >= self.b1 - 2:
                continue
            ph = k - self.b0
            if self.mode == 'C':
                if k % 4 == 0:
                    evs.append((k, 18, 'ring', NEON_M))
                if k >= 160 and k % 4 == 2:
                    evs.append((k, 12, 'rice', NEON_C))
                if k >= 192:
                    evs.append((k, 14, 'ring', NEON_Y if k % 2 else NEON_C))
            else:
                if k % 2 == 0:
                    evs.append((k, 20, 'ring', NEON_C if k % 4 == 0 else NEON_M))
                if k >= 368 and k % 2 == 1:
                    evs.append((k, 16, 'rice', NEON_Y))
                if k >= 400:
                    evs.append((k, 24, 'ring', hsv((k * 0.07) % 1, 0.8, 1)))
        for (k, n, kind, col) in evs:
            age = t - tb(k)
            if age < 0 or age > 1.5:
                continue
            r = 6 + 70 * age + 200 * age * age
            rot0 = k * 0.37
            sz = 1 + int(age * 2.2)
            for i in range(n):
                a = rot0 + i * 2 * math.pi / n + (age * 0.8 if kind == 'rice' else 0)
                x = cx + math.cos(a) * r
                y = cy + math.sin(a) * r * 0.9
                if -10 < x < W + 10 and -10 < y < H + 10:
                    if kind == 'ring':
                        draw_bullet(cv, x, y, sz, col)
                    else:
                        draw_rice(cv, x, y, a, 2 + sz, col)

    def crows(self, cv, t, b, th):
        if self.mode != 'C' or not (161.0 <= b < 173.0):
            return
        u = (b - 161.0) / 12.0
        for i, (ox, oy, ph) in enumerate(self.flock):
            x = -40 + u * 360 - ox - i * 8
            y = 150 + oy + math.sin(t * 2 + i) * 3 - u * 50
            px, py = self.rot(x, y, th)
            draw_crow(cv.base, px, py, 15 + i % 3, (t * 2.7 + ph) % 1.0, 1, col=C('#07030c'))

    def lightning(self, cv, t, b, th, zc):
        if self.mode != 'C2' or not (368.0 <= b < 416.0):
            return
        s = slot_at(t)
        for n in range(s, s - 3, -1):
            if 0 <= n < NSLOT and KICK[n] > 1.0:
                age = t - slot_time(n)
                if age < 0 or age > 0.12:
                    continue
                amt = 1.0 - age / 0.12
                # arc between two upcoming gates' kasagi ends
                kk = int(math.floor((zc + 6.0) / self.D)) + 1
                for side in (-1, 1):
                    pts_ = []
                    for g in (kk, kk + 1):
                        z = g * self.D - zc
                        sc = self.f / z
                        by = self.hy + self.f * self.camh / z
                        pts_.append(self.rot(self.cx + side * 2.1 * sc, by - 3.1 * sc, th))
                    pb = bolt_points(pts_[0][0], pts_[0][1], pts_[1][0], pts_[1][1], n * 3 + side, depth=4, disp=0.3)
                    draw_bolt(cv, pb, C('#bfe8ff'), amt=amt * 1.2)
                break

    def word(self, cv, t, b):
        for kb, w in self.words.items():
            age = b - kb
            if 0 <= age < 3.0:
                a = (1 - ramp(age, 1.8, 3.0)) * ramp(age, 0.0, 0.15)
                if a <= 0:
                    continue
                size = 46 if len(w) <= 2 else 30
                km = [kanji_mask(ch, size, 'serif') for ch in w]
                tw_ = sum(k.shape[1] for k in km) + 4 * (len(km) - 1)
                x = int(W / 2 - tw_ / 2)
                y = 300 if self.mode == 'C' else 310
                tc = Canvas()
                for k in km:
                    o = dilate(np.pad(k, 1), 1)
                    blit(tc.base, np.broadcast_to(C('#1a0420'), o.shape + (3,)), o, x - 1, y - 1)
                    blit(tc.base, np.broadcast_to(C('#fff4ff'), k.shape + (3,)), k, x, y)
                    blit(tc.emis, np.broadcast_to(self.gate_neon * 0.8, k.shape + (3,)), k, x, y)
                    x += k.shape[1] + 4
                th_ = bayer_tile(H, W)
                sel = (th_ < a) & (tc.base.sum(axis=2) > 0)
                cv.base[sel] = tc.base[sel]
                cv.emis += tc.emis * a

    # ------------------------------------------------------------------
    def draw(self, cv, t):
        b = bt(t)
        th = self.theta(b)
        zc = self.v * (t - tb(self.b0)) + self.Zoff
        cv.base[:] = self.background(th)
        # stars
        xs, ys, mag, ph, fr, hue = self.stars
        if th != 0.0:
            c, s = math.cos(th), math.sin(th)
            dx, dy = xs - self.cx, ys - self.hy
            rx = self.cx + dx * c - dy * s
            ry = self.hy + dx * s + dy * c
            draw_stars(cv, t, (rx, ry, mag, ph, fr, hue), alpha=0.9)
        else:
            draw_stars(cv, t, self.stars, alpha=0.9)
        if self.mode == 'C':
            self.blood_moon(cv, t, th, b)
            self.cloud_streaks(cv, t, th)
        else:
            self.mandala(cv, t, th, b)
        self.mountains(cv, th, t)
        self.mountains(cv, th, t, mirror=True)
        if self.mode == 'C':
            self.water(cv, t, th, zc)
        self.crows(cv, t, b, th)
        # glossy floor: reflections of the gates
        kmin_r = int(math.floor((zc + 1.25) / self.D)) + 1
        kmax_r = int((zc + 30.0) / self.D)
        for k in range(kmax_r, kmin_r - 1, -1):
            z = k * self.D - zc
            self.gate(cv, z, th, 0.4, self.mode == 'C2', self.gate_neon, lantern_on=False, mirror=True)
        if self.mode == 'C':
            self.ripple_rings(cv, t, th, zc, b)
        else:
            self.floor(cv, t, th, zc, 1.25)
        # gates far → near
        kmin = int(math.floor((zc + 0.35) / self.D)) + 1
        kmax = int((zc + 46.0) / self.D)
        neon = self.gate_neon
        hue_cycle = self.mode == 'C2' and b >= 400
        for k in range(kmax, kmin - 1, -1):
            z = k * self.D - zc
            if z <= 0.35:
                continue
            dz = z - self.Zhit
            g = 0.28 + (1.3 * max(0.0, 1 - dz / 0.3) if dz >= 0 else 1.3 * max(0.0, 1 + dz / 1.2) ** 2)
            outline = False
            nc = neon
            if self.mode == 'C':
                if b >= 160 and k % 2 == 0:
                    nc = NEON_M
            else:
                outline = True
                nc = NEON_C if k % 2 == 0 else NEON_M
                if hue_cycle:
                    nc = hsv((k * 0.11 + b * 0.02) % 1.0, 0.8, 1.0)
            self.gate(cv, z, th, g, outline, nc, t=t)
            if self.mode == 'C2' and b >= 400:
                # ghost gate on the half beat
                zg = z - self.D / 2
                if zg > 0.6:
                    self.gate(cv, zg, th, 0.35, True, NEON_W * 0.6, lantern_on=False)
        self.lightning(cv, t, b, th, zc)
        self.bursts(cv, t, b, th)
        if (self.mode == 'C' and b >= 192) or (self.mode == 'C2' and b >= 400):
            speed_lines(cv, t, self.cx, self.hy - 40, 26, 0.7, NEON_W if self.mode == 'C' else NEON_C, seed=11,
                        inner=70, length=160)
        if self.mode == 'C2' and 384.0 <= b < 400.0:
            # kaleidoscope mirror (text is drawn afterwards so it never reads mirrored)
            hw = W // 2
            cv.base[:, W - hw:] = cv.base[:, :hw][:, ::-1]
            cv.emis[:, W - hw:] = cv.emis[:, :hw][:, ::-1]
        self.word(cv, t, b)
