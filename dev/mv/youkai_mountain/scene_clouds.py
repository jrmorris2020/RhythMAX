"""BREAK (beats 210-224) + INTRO 2 (224-256): moon over a sea of clouds, then sky lanterns rising.
DAWN (418-432): the same sea of clouds at sunrise."""
import math
import numpy as np
import cv2
from core import *
from art import *
from fx import *

CLOUD_N = pal('#100d2c', '#17133c', '#201a4c', '#2a2360', '#362e74', '#463e8a', '#5c54a2', '#7a72bc', '#a29cd8')
CLOUD_D = pal('#2a1a46', '#3c2252', '#53305e', '#6e3e68', '#8c4e70', '#ae6476', '#d08078', '#eca482', '#ffcc92')
SKY_BREAK = [(0.0, C('#030210')), (0.35, C('#0a0826')), (0.62, C('#16123c')), (0.82, C('#251e56')), (1.0, C('#352a6c'))]
SKY_DAWN = [(0.0, C('#0e1a44')), (0.30, C('#263a76')), (0.52, C('#5a5a9c')), (0.68, C('#a674a4')),
            (0.80, C('#e68e8e')), (0.90, C('#ffb27a')), (1.0, C('#ffd896'))]


class CloudSea:
    def __init__(self, mode='night'):
        self.mode = mode
        night = mode == 'night'
        self.b0 = 210.0 if night else 418.0
        self.moon = (135, 172, 62)
        P = CLOUD_N if night else CLOUD_D
        self.layers = []
        specs = [(276, 10, 14, 7, 0.25, 2.0), (318, 14, 18, 9, 0.45, 4.0), (372, 18, 22, 12, 0.75, 7.0), (430, 22, 26, 15, 1.1, 11.0)]
        for i, (top, amp, cell, puff, par, drift) in enumerate(specs):
            hgt = H - top + 260
            rgb, m = cloud_band(W * 2, hgt, 70 + i, 14, amp, cell, P, puff=puff)
            # darken farther layers a bit (atmospheric depth reversed: far = lighter at night)
            self.layers.append((rgb, m, top, par, drift))
        self.sky = make_sky(H, SKY_BREAK if night else SKY_DAWN, moon=self.moon if night else (135, 300, 24),
                            halo=2.4 if night else 1.8, halo_r=2.6 if night else 5.0)
        self.stars = make_stars(260, 71, 0, 300)
        rng = np.random.default_rng(72)
        self.flock = [(rng.random() * 40, rng.random() * 30, rng.random()) for _ in range(6)]
        # sky lanterns: (spawn beat, x0, depth 0..3, speed, sway phase)
        self.lan = []
        if night:
            for i in range(150):
                sb = 225.0 + rng.random() ** 0.8 * 29.0
                d = int(rng.integers(0, 4))
                self.lan.append((sb, rng.random() * W, d, 8 + d * 6 + rng.random() * 8, rng.random() * 6.28))
            self.lan.sort(key=lambda l: l[2])
        # floating island
        isl = [(-30, 0), (-24, -8), (-12, -12), (0, -10), (14, -13), (26, -6), (30, 0), (18, 10), (4, 22), (-6, 14), (-18, 9)]
        self.island = isl
        self.shooting = [(241.0, 40, 60), (245.0, 220, 40), (249.0, 90, 30), (252.0, 200, 80)]

    def cam(self, t):
        b = bt(t)
        if self.mode != 'night':
            return 0.0
        return 13.0 * max(0.0, t - tb(224.0)) * 1.0

    def draw_island(self, cv, t, x, y, scale=1.0):
        pts = [(x + px * scale, y + py * scale) for px, py in self.island]
        poly(cv.base, pts, C('#08061a') if self.mode == 'night' else C('#2a1830'))
        polyline(cv.base, pts[:7], C('#5a52a0') if self.mode == 'night' else C('#ffb08a'))
        draw_torii(cv, x - 4 * scale, y - 10 * scale, 2.6 * scale, col_main=C('#c8301f') if self.mode == 'night' else C('#e04a2a'))
        # little pine
        poly(cv.base, [(x + 14 * scale, y - 12 * scale), (x + 18 * scale, y - 26 * scale), (x + 22 * scale, y - 12 * scale)], C('#05060e'))
        put(cv.emis, x - 4 * scale, y - 14 * scale, C('#ffb060') * 0.9)

    def draw(self, cv, t):
        b = bt(t)
        night = self.mode == 'night'
        cam = self.cam(t)
        cv.base[:] = self.sky
        draw_stars(cv, t, self.stars, alpha=1.0 if night else max(0.0, 0.6 - (b - 418) / 14.0))
        if night:
            draw_moon(cv, *self.moon, glow=0.10, seed=9)
        else:
            sy = 318 - (b - 418.0) / 14.0 * 52
            circle(cv.base, (135, sy), 24, C('#ffb45a'))
            circle(cv.base, (135, sy), 21, C('#ffd88a'))
            circle(cv.base, (135, sy), 16, C('#fff4cc'))
            circle(cv.emis, (135, sy), 24, C('#ff9a4a') * 0.55)
            circle(cv.emis, (135, sy), 14, C('#fff0c0') * 0.35)
            # god rays
            for k in range(9):
                a = -math.pi / 2 + (k - 4) * 0.22 + math.sin(t * 0.3 + k) * 0.02
                p0 = (135 + math.cos(a) * 30, sy + math.sin(a) * 30)
                p1 = (135 + math.cos(a) * 420, sy + math.sin(a) * 420)
                line(cv.emis, p0, p1, C('#ffb878') * 0.10)
        # crows across the moon (break) / toward the sun (dawn)
        if night and 211.0 <= b < 222.0:
            u = (b - 211.0) / 11.0
            for i, (ox, oy, ph) in enumerate(self.flock):
                draw_crow(cv.base, 300 - u * 380 + ox + i * 10, 150 + oy + i * 4, 13, (t * 2.4 + ph) % 1.0, -1)
        if not night:
            u = (b - 418.0) / 14.0
            for i, (ox, oy, ph) in enumerate(self.flock[:5]):
                draw_crow(cv.base, -30 + u * 200 + ox, 330 - u * 90 + oy, 10 + i % 3, (t * 2.4 + ph) % 1.0, 1, col=C('#1a0e22'))
        # shooting stars
        if night:
            for (sb, x0, y0) in self.shooting:
                age = b - sb
                if 0 <= age < 1.2:
                    x = x0 + age * 120
                    y = y0 + age * 40
                    line(cv.base, (x - 16, y - 5), (x, y), mix(C('#a0c8ff'), NEON_W, 0.5) * (1 - age / 1.2))
                    line(cv.emis, (x - 16, y - 5), (x, y), NEON_C * 0.9 * (1 - age / 1.2))
        # clouds, back to front, with lanterns interleaved by depth
        for i, (rgb, m, top, par, drift) in enumerate(self.layers):
            ox = int((t * drift + i * 57) % W)
            y = top + cam * par
            if i == 1:
                self.draw_island(cv, t, 64, y - 6 + math.sin(t * 0.8) * 1.5, 1.0)
            if night and i == 0:
                # moonlight path shimmering on the cloud tops
                rng = np.random.default_rng(int(t * 8))
                for k in range(30):
                    yy = int(top + 4 + rng.random() * 120 + cam * 0.4)
                    w = int(2 + rng.random() * 10)
                    xx = int(self.moon[0] + (rng.random() - 0.5) * 34)
                    if 0 <= yy < H:
                        cv.base[yy, max(0, xx - w // 2):xx + w // 2] = np.minimum(cv.base[yy, max(0, xx - w // 2):xx + w // 2] + 0.15, 1)
            sub_r = rgb[:, ox:ox + W]
            sub_m = m[:, ox:ox + W]
            blit(cv.base, sub_r, sub_m, 0, int(y) - 14)
            if night:
                self.lanterns(cv, t, b, depth=i, cam=cam)

    def lanterns(self, cv, t, b, depth, cam):
        for (sb, x0, d, sp, ph) in self.lan:
            if d != depth or b < sb:
                continue
            age = t - tb(sb)
            top = self.layers[d][2] + cam * self.layers[d][3]
            y = top + 10 - age * sp
            if y < -12:
                continue
            x = x0 + math.sin(age * 0.9 + ph) * (3 + d)
            sz = 1 + d
            fl = 0.75 + 0.25 * math.sin(t * 6 + ph * 5)
            fade = min(1.0, age / 0.8)
            if 253.0 <= b < 255.0:
                fl *= 0.55
            if sz <= 1:
                put(cv.base, x, y, C('#ffcf8a') * fade)
                put(cv.emis, x, y, C('#ff9a3a') * 0.8 * fl * fade)
            else:
                sky_lantern(cv, x, y, sz + 1, fl * fade)
