"""INTRO (beats 0-48) and OUTRO (beats 432-end): the Youkai Mountain over a still lake."""
import math
import numpy as np
import cv2
from core import *
from art import *
from art import _leaf_poly
from fx import *

HZ = 372  # lake line

NIGHT_MAIN = pal('#07061a', '#0d0b26', '#151133', '#1e1843', '#282054', '#352a68', '#463980')
NIGHT_FAR = pal('#191643', '#201c53', '#282362', '#312b72', '#3c3584')
MAPLE_NIGHT = pal('#12040e', '#200715', '#33091d', '#4b0d25', '#68142d', '#8a1e35', '#b0303b', '#d64e3c')
MAPLE_DEEP = pal('#0c0410', '#170719', '#240b22', '#33102b', '#461633', '#5e1d3a')

DAWN_SKY = [(0.0, C('#1a2a5c')), (0.25, C('#30407a')), (0.5, C('#5a5f9c')), (0.7, C('#a07aa8')),
            (0.86, C('#e79a8f')), (1.0, C('#ffc98a'))]
DAWN_MAIN = pal('#1d1538', '#2a1d4a', '#3a2658', '#523166', '#6d3e6e', '#8e5072', '#b86a72')
DAWN_FAR = pal('#5c4c86', '#6c5890', '#7f6799', '#9677a2', '#ad88aa')
MAPLE_DAWN = pal('#2a0c24', '#45122c', '#661a32', '#8c2436', '#b4343a', '#d8503c', '#f2783e', '#ffab52')


def make_branch(seed, side, w=150, h=200, moon=None, dark=None, lit=None, rim=None):
    """hanging maple branch silhouette with real leaf shapes; leaves in front of the moon glow (backlit)."""
    rng = np.random.default_rng(seed)
    dark = C('#1a0610') if dark is None else dark
    lit = C('#d0283a') if lit is None else lit
    rim = C('#5a1424') if rim is None else rim
    base = np.zeros((h, w, 3), np.float32)
    mimg = np.zeros((h, w), np.uint8)
    bark = C('#07040a')
    pts = []
    x, y = (0.0 if side < 0 else w - 1.0), 4.0
    for i in range(15):
        pts.append((x, y))
        x += (8 + rng.random() * 3) * (1 if side < 0 else -1)
        y += 2 + rng.random() * 4 + i * 0.55
    thick = [7, 6, 6, 5, 5, 4, 4, 3, 3, 3, 2, 2, 2, 1, 1]
    for i in range(len(pts) - 1):
        cv2.line(mimg, (int(pts[i][0]), int(pts[i][1])), (int(pts[i + 1][0]), int(pts[i + 1][1])), 1, thick[i], cv2.LINE_8)
    twig_ends = []
    for i in range(1, len(pts) - 1):
        sx, sy = pts[i]
        for k in range(2):
            L = 10 + rng.random() * 22
            a = math.radians(40 + rng.random() * 100)
            ex = sx + math.cos(a) * L * (1 if side < 0 else -1) * (0.3 + rng.random() * 0.7)
            ey = sy + math.sin(a) * L
            cv2.line(mimg, (int(sx), int(sy)), (int(ex), int(ey)), 1, 1, cv2.LINE_8)
            twig_ends.append((ex, ey))
    twig_ends.append(pts[-1])
    mask = mimg.astype(bool)
    base[mask] = bark
    # leaves: clusters of real maple-leaf polygons at twig ends
    for (tx, ty) in twig_ends:
        for k in range(5):
            lx = tx + (rng.random() - 0.5) * 12
            ly = ty + (rng.random() - 0.3) * 10
            sz = 7 + rng.random() * 5
            ang = rng.random() * 6.283
            poly_pts = _leaf_poly(sz, ang, 1.0 if rng.random() < 0.7 else 0.6)
            P = [(lx + px, ly + py) for px, py in poly_pts]
            lm = np.zeros((h, w), np.uint8)
            cv2.fillPoly(lm, [np.round(np.array(P)).astype(np.int32)], 1, cv2.LINE_8)
            lmb = lm.astype(bool)
            col = dark
            if moon is not None:
                mx, my, mr = moon
                d = math.hypot(lx - mx, ly - my) / (mr * 2.2)
                glow = clamp(1.0 - d) ** 1.5
                col = mix(dark, lit, glow * 0.95)
            base[lmb] = col
            edge = lmb & ~np.roll(lmb, 1, axis=0)
            base[edge] = mix(col, rim, 0.6) if moon is None else np.minimum(col * 1.35 + 0.03, 1)
            mask |= lmb
    return base, mask


class Vista:
    """the mountain-over-lake composition, in night or dawn colouring"""

    def __init__(self, dawn=False):
        self.dawn = dawn
        self.moon = (198, 92, 24)
        if not dawn:
            self.sky = make_sky(H, NIGHT_SKY, moon=self.moon, halo=2.0, halo_r=3.2)
        else:
            self.sun = (44, 244, 16)
            self.sky = make_sky(H, DAWN_SKY, moon=self.sun, halo=1.6, halo_r=4.0)
        self.stars = make_stars(230, 11, 0, HZ - 40)
        self.pf = massif(W, [(18, 298, 58, 1.4), (252, 292, 66, 1.4), (140, 326, 190, 2.0)], 400, 6, 16, 21)
        self.pm = massif(W, [(126, 152, 78, 1.55), (206, 226, 44, 1.6), (54, 238, 42, 1.6), (130, 262, 150, 2.0)],
                         420, 11, 11, 7)
        light = (0.75, -0.55) if not dawn else (-0.85, -0.3)
        self.far = render_mountain(W, H, self.pf, NIGHT_FAR if not dawn else DAWN_FAR, light=light, seed=31,
                                   rim=C('#6f66c0') if not dawn else C('#f0b49a'), vgrad=0.5, texture=0.5, gully=0.5)
        self.main = render_mountain(W, H, self.pm, NIGHT_MAIN if not dawn else DAWN_MAIN, light=light, seed=9,
                                    rim=C('#a49aea') if not dawn else C('#ffd2a0'), rim_w=2, face_cell=12, gully=0.65)
        for r in (self.far, self.main):
            r[1][HZ:] = False
        # autumn forest on the lower slopes
        frgb, fm, _ = blob_canopy(W, H, 77, 1500, 2, 4, MAPLE_NIGHT if not dawn else MAPLE_DAWN,
                                  light=(0.7, -0.7) if not dawn else (-0.8, -0.5), base=0.20, contrast=0.85,
                                  y_bias=lambda r: 250 + r.random() ** 0.6 * 126)
        yy = np.arange(H)[:, None]
        nse = fbm(H, W, 10, 3, 5)
        lim = np.maximum(self.pm[None, :] + 30 + nse * 50, 262 + nse * 40)
        fm &= (yy > lim) & self.main[1]
        self.forest = (frgb, fm)
        # village lights
        rng = np.random.default_rng(4)
        L = []
        tries = 0
        while len(L) < 22 and tries < 20000:
            tries += 1
            x = int(rng.integers(10, W - 10))
            y = int(rng.integers(286, HZ - 3))
            if fm[y, x] and y > self.pm[x] + 50:
                L.append((x, y, rng.random() * 6.28))
        self.lights = L
        self.fall_x = 150
        self.fall_y0 = int(self.pm[150] + 46)
        self.wisps = cloud_wisps(W * 2, 70, 15, 18, 0.56,
                                 pal('#2a2660', '#3a3478', '#4c4590', '#6a62aa') if not dawn else pal('#c08aa0', '#e0a8a8', '#f4c4b0', '#ffe0c8'))
        bw = 150
        mpos = (self.moon[0] - (W - bw), self.moon[1] - 22, self.moon[2]) if not dawn else None
        self.branchR = make_branch(8, 1, w=bw, moon=mpos,
                                   dark=C('#1a0610') if not dawn else C('#3a1020'),
                                   lit=C('#d0283a') if not dawn else C('#ff6a3a'))
        self.susuki = Susuki(20, 5, -8, 78, 60, 128, lean=0.14)
        self.susuki2 = Susuki(8, 9, 214, 278, 44, 84, lean=-0.12)
        self.leaves = LeafField(46, 5, sizes=(5, 7, 9), speed=(16, 36))
        # wireframe geometry
        xs = np.arange(0, W, 2)
        self.ridge_pts = [(x, self.pm[x]) for x in xs if self.pm[x] < HZ]
        self.far_pts = [(x, self.pf[x]) for x in xs if self.pf[x] < HZ]
        self.contours = []
        for yc in (205, 240, 275, 310, 345):
            segs = []
            inside = self.pm < yc
            x = 0
            while x < W:
                if inside[x]:
                    x0 = x
                    while x < W and inside[x]:
                        x += 1
                    segs.append((x0, x - 1))
                x += 1
            self.contours.append((yc, segs))

    # ------------------------------------------------------------------ full pixel scene
    def draw_land(self, cv, t, crows=None, gain_lights=1.0):
        cv.base[:] = self.sky
        if not self.dawn:
            draw_stars(cv, t, self.stars)
            draw_moon(cv, *self.moon, glow=0.10)
        else:
            sx, sy, sr = self.sun
            circle(cv.base, (sx, sy), sr, C('#fff2c8'))
            circle(cv.emis, (sx, sy), sr + 2, C('#ffb060') * 0.6)
        blit(cv.base, self.far[0], self.far[1], 0, 0)
        cv.emis[self.far[1]] = 0
        ox = int((t * 4.0) % W)
        wr, wm = self.wisps
        blit(cv.base, wr[:, ox:ox + W], wm[:, ox:ox + W], 0, 262)
        blit(cv.base, self.main[0], self.main[1], 0, 0)
        cv.emis[self.main[1]] = 0
        blit(cv.base, self.forest[0], self.forest[1], 0, 0)
        # waterfall: two-pixel cascade with ledges, colour-cycled, soft mist at the foot
        x0f, y0 = self.fall_x, self.fall_y0
        for y in range(y0, HZ - 1):
            step = (y - y0) // 34
            x = x0f + (step % 2)
            k = int((y - t * 70) // 3) % 4
            c = WATER[3 + (k % 3)] if not self.dawn else mix(WATER[4 + (k % 2)], C('#ffd8b0'), 0.3)
            cv.base[y, x:x + 2] = c * 0.9
            if (y - y0) % 34 == 0 and y > y0:
                cv.base[y, x - 1:x + 3] = WATER[6] * 0.9
        rng = np.random.default_rng(int(t * 10))
        mcol = C('#9fb6e8') if not self.dawn else C('#ffe6d6')
        for i in range(4):
            mx = x0f + 1 + (rng.random() - 0.5) * 8
            my = HZ - 3 - rng.random() * 4
            rr = 1.5 + rng.random() * 2.5
            for yy in range(max(0, int(my - rr)), min(HZ, int(my + rr) + 1)):
                for xx in range(max(0, int(mx - rr)), min(W, int(mx + rr) + 1)):
                    if (xx - mx) ** 2 + (yy - my) ** 2 <= rr * rr and B4[yy % 4, xx % 4] < 0.35:
                        cv.base[yy, xx] = mcol
        # village lights
        for (lx, ly, ph) in self.lights:
            f = 0.7 + 0.3 * math.sin(t * 3.1 + ph * 3) * math.sin(t * 1.7 + ph)
            c = C('#ffb347') * f * gain_lights
            put(cv.base, lx, ly, np.minimum(c * 1.2, 1))
            put(cv.emis, lx, ly, c * 0.9)
        # summit shrine
        px = 128
        py = int(self.pm[px]) + 1
        draw_torii(cv, px, py, 1.6, col_main=C('#d8391f'))
        put(cv.emis, px, py - 6, C('#ffb060') * 0.8)
        if crows is not None:
            crows(cv, t)

    def draw_lake(self, cv, t, grid_amt=0.25, ripple_amt=1.0):
        n = H - HZ
        src = cv.base[HZ - n:HZ][::-1].copy()
        srce = cv.emis[HZ - n:HZ][::-1].copy()
        k = np.arange(n)
        shift = np.round(np.sin(k * 0.45 + t * 2.2) * (0.6 + k * 0.035) * ripple_amt).astype(int)
        for i in range(n):
            if shift[i]:
                src[i] = np.roll(src[i], shift[i], axis=0)
                srce[i] = np.roll(srce[i], shift[i], axis=0)
        dark = np.where((k % 3) == 2, 0.42, 0.58)[:, None, None].astype(np.float32)
        tint = C('#7f88d8') if not self.dawn else C('#f2c0b0')
        cv.base[HZ:] = src * dark * tint + (C('#05040e') if not self.dawn else C('#2a1c3c')) * 0.6
        cv.emis[HZ:] = srce * 0.5
        gx = self.moon[0] if not self.dawn else self.sun[0]
        rng = np.random.default_rng(int(t * 12))
        for i in range(26):
            yy = HZ + 2 + int(rng.random() ** 1.6 * (n - 4))
            w = int(2 + rng.random() * 7 * (1 - (yy - HZ) / n))
            xx = gx + int((rng.random() - 0.5) * (10 + (yy - HZ) * 0.5))
            c = C('#fff4d8') if not self.dawn else C('#ffe2b0')
            cv.base[yy, max(0, xx - w // 2):min(W, xx + w // 2)] = c * (0.6 + 0.4 * rng.random())
        line(cv.base, (0, HZ), (W, HZ), C('#2c2766') if not self.dawn else C('#d8a0a0'))
        if grid_amt > 0:
            draw_floor_grid(cv, HZ, W / 2, 120, 1.0, t * 1.4, NEON_C, amt=grid_amt, spacing=2.0, xspan=10,
                            zfar=40, base_amt=0.25)

    def draw_ridge_glow(self, cv, amt, col=NEON_C):
        if amt > 0:
            polyline(cv.emis, self.ridge_pts, col * amt)
            polyline(cv.emis, self.far_pts, NEON_M * amt * 0.5)

    def draw_fg(self, cv, t, slide=1.0, leaves=0, freeze=None, sway=1.0):
        if slide > 0:
            br, bm = self.branchR
            dx = int(br.shape[1] * (1 - slide))
            dy = int(math.sin(t * 1.3) * 1.2 * sway)
            blit(cv.base, br, bm, W - br.shape[1] + dx, -22 + dy - int(40 * (1 - slide)))
            rise = int(60 * (1 - slide))
            if not self.dawn:
                self.susuki.base_y = H + 2 + rise
                self.susuki2.base_y = H + 2 + rise
                self.susuki.draw(cv, t, wind=sway)
                self.susuki2.draw(cv, t, wind=sway)
            else:
                self.susuki.base_y = H + 2 + rise
                self.susuki.draw(cv, t, stalk=C('#2a1626'), plume=C('#e8c8a0'), plume_hi=C('#fff0d8'), wind=sway)
        if leaves > 0:
            self.leaves.draw(cv, t, count=leaves, freeze_t=freeze)

    # ------------------------------------------------------------------ wireframe version
    def draw_wire(self, cv, t, b):
        cv.base[:] = C('#020108')
        xs, ys, mag, ph, fr, hue = self.stars
        nst = int(len(xs) * clamp((b - 2) / 14))
        if nst > 0:
            sub = (xs[:nst], ys[:nst], mag[:nst], ph[:nst], fr[:nst], hue[:nst])
            draw_stars(cv, t, sub, alpha=0.8)
        e = ease_out(ramp(b, 2.0, 3.2))
        if e > 0:
            hw = W / 2 * e
            line(cv.base, (W / 2 - hw, HZ), (W / 2 + hw, HZ), mix(NEON_C, NEON_W, 0.6))
            line(cv.emis, (W / 2 - hw, HZ), (W / 2 + hw, HZ), NEON_C * (1.0 + 1.5 * (1 - e)))
        g = ramp(b, 3.0, 8.0)
        if g > 0:
            draw_floor_grid(cv, HZ, W / 2, 120, 1.0, t * 1.4, NEON_C, amt=0.9 * g, spacing=2.0,
                            xspan=max(1, int(10 * g)), zfar=40, base_amt=0.6)
        m = ramp(b, 6.0, 10.0)
        if m > 0:
            cx, cy, R = self.moon
            n = int(48 * m)
            pts = [(cx + R * math.cos(-math.pi / 2 + i / 48 * 2 * math.pi), cy + R * math.sin(-math.pi / 2 + i / 48 * 2 * math.pi)) for i in range(n + 1)]
            polyline(cv.base, pts, mix(NEON_W, C('#fff2c0'), 0.5))
            polyline(cv.emis, pts, C('#ffe9a0') * 0.9)
        f1 = ramp(b, 7.0, 11.0)
        if f1 > 0:
            k = max(2, int(len(self.far_pts) * f1))
            polyline(cv.base, self.far_pts[:k], mix(NEON_M, NEON_W, 0.4))
            polyline(cv.emis, self.far_pts[:k], NEON_M * 1.0)
        f2 = ramp(b, 4.0, 10.0)
        if f2 > 0:
            k = max(2, int(len(self.ridge_pts) * f2))
            polyline(cv.base, self.ridge_pts[:k], mix(NEON_C, NEON_W, 0.6))
            polyline(cv.emis, self.ridge_pts[:k], NEON_C * 1.2)
            hx, hy = self.ridge_pts[k - 1]
            circle(cv.emis, (hx, hy), 2, NEON_W * 1.2)
        for i, (yc, segs) in enumerate(self.contours):
            a = ramp(b, 10.0 + i, 10.6 + i)
            if a <= 0:
                continue
            for (x0, x1) in segs:
                xm = (x0 + x1) / 2
                hw = (x1 - x0) / 2 * a
                line(cv.base, (xm - hw, yc), (xm + hw, yc), NEON_C * 0.55)
                line(cv.emis, (xm - hw, yc), (xm + hw, yc), NEON_C * 0.45)
        p = beat_pulse(t, 0.15)
        if b >= 2:
            line(cv.emis, (0, HZ), (W, HZ), NEON_C * 0.6 * p)


class Intro:
    def __init__(self):
        self.v = Vista(False)
        rng = np.random.default_rng(12)
        self.flock = [(i * 15 + rng.random() * 6, (abs(i - 3)) * 9 + rng.random() * 4, rng.random()) for i in range(7)]

    def crows(self, cv, t):
        b = bt(t)
        if not (33.0 <= b <= 46.0):
            return
        u = (b - 33.0) / 13.0
        for i, (ox, oy, ph) in enumerate(self.flock):
            x = 300 - u * 420 + ox
            y = 70 + oy + math.sin(t * 2 + i) * 2 + u * 30
            draw_crow(cv.base, x, y, 12 + (i % 3), (t * 2.6 + ph) % 1.0, -1)

    def draw(self, cv, t):
        b = bt(t)
        V = self.v
        if b < 16.0:
            V.draw_wire(cv, t, b)
            return
        self.full(cv, t, b)
        if b < 20.0:
            wc = Canvas()
            V.draw_wire(wc, t, b)
            u = smooth((b - 16.0) / 4.0)
            ys = int(round(H * u))
            cv.base[ys:] = wc.base[ys:]
            cv.emis[ys:] = np.maximum(cv.emis[ys:], wc.emis[ys:])
            if ys < H:
                line(cv.base, (0, ys), (W, ys), NEON_W)
                line(cv.emis, (0, ys), (W, ys), NEON_C * 1.6)
                rng = np.random.default_rng(int(t * 60))
                for i in range(18):
                    yy = ys + int(rng.integers(-5, 3))
                    xx = int(rng.integers(0, W))
                    ln = int(rng.integers(3, 30))
                    c = [NEON_C, NEON_M, NEON_W, NEON_Y][int(rng.integers(0, 4))]
                    if 0 <= yy < H:
                        cv.base[yy, xx:xx + ln] = c
                        cv.emis[yy, xx:xx + ln] = c * 0.6

    def full(self, cv, t, b):
        V = self.v
        V.draw_land(cv, t, crows=self.crows)
        V.draw_lake(cv, t, grid_amt=0.22 + 0.25 * beat_pulse(t, 0.2, every=4))
        amt = 0.30 + 0.35 * beat_pulse(t, 0.25, every=2)
        if 44.0 <= b < 45.0:
            amt += 1.2 * (1 - (b - 44.0))
        V.draw_ridge_glow(cv, amt)
        if b >= 28:
            k = math.floor(b / 4) * 4
            u = (b - k) / 4.0
            cx, cy = V.moon[0], HZ + 34
            for j in range(2):
                uu = u + j * 0.5
                if uu < 1.0:
                    rx, ry = 6 + uu * 70, 1.5 + uu * 14
                    cv2.ellipse(cv.emis, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, tup(NEON_C * 0.5 * (1 - uu)), 1, cv2.LINE_8)
                    cv2.ellipse(cv.base, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, tup(C('#8fa6ff') * 0.6 * (1 - uu)), 1, cv2.LINE_8)
        slide = ease_out(ramp(b, 32.0, 36.0))
        nleaves = int(46 * ramp(b, 32.0, 42.0))
        freeze = tb(45.0) if 45.0 <= b < 47.0 else None
        V.draw_fg(cv, t, slide=slide, leaves=nleaves, freeze=freeze)
        self.title(cv, t, b)

    def title(self, cv, t, b):
        if not (24.0 <= b < 42.5):
            return
        appear = ramp(b, 24.0, 24.25)
        glitch = 1.0 - ramp(b, 24.0, 26.0)
        fade = 1.0 - ramp(b, 40.0, 42.5)
        tc = Canvas()
        kanji_vertical(tc, '妖怪の山', 14, 30, 30, 4, C('#f6f1ff'), NEON_C * 0.55, 1.0, 'serif',
                       outline=C('#3a0d4a'), glitch=glitch, seed=3, t=t)
        cnt = int((b - 26.0) * 2) + 1 if b >= 26.0 else 0
        text_vertical(tc, '~ MYSTERIOUS MOUNTAIN ~', 50, 34, C('#ffd9f4'), emis=NEON_M * 0.7, count=cnt)
        if b >= 25.0:
            ln = ease_out(ramp(b, 25.0, 27.0))
            line(tc.base, (46, 30), (46, 30 + 150 * ln), C('#9a7cff'))
            line(tc.emis, (46, 30), (46, 30 + 150 * ln), NEON_M * 0.5)
        a = appear * fade
        if a <= 0:
            return
        if fade < 1.0:
            th = bayer_tile(H, W)
            sel = (th < fade) & (tc.base.sum(axis=2) > 0)
            cv.base[sel] = tc.base[sel]
            cv.emis += tc.emis * fade
        else:
            sel = tc.base.sum(axis=2) > 0
            cv.base[sel] = tc.base[sel]
            cv.emis += tc.emis


class Outro:
    """beats 432 → end: dawn vista, title reprise, fade with the music."""

    def __init__(self):
        self.v = Vista(True)
        rng = np.random.default_rng(31)
        self.flock = [(i * 17 + rng.random() * 8, abs(i - 2) * 10 + rng.random() * 5, rng.random()) for i in range(5)]

    def crows(self, cv, t):
        b = bt(t)
        u = (b - 432.0) / 30.0
        if not (0 <= u <= 1):
            return
        for i, (ox, oy, ph) in enumerate(self.flock):
            x = -40 + u * 360 + ox
            y = 250 - u * 120 + oy
            draw_crow(cv.base, x, y, 11 + (i % 3), (t * 2.4 + ph) % 1.0, 1, col=C('#1a0f24'))

    def draw(self, cv, t):
        b = bt(t)
        V = self.v
        V.draw_land(cv, t, crows=self.crows, gain_lights=0.5)
        V.draw_lake(cv, t, grid_amt=0.12)
        V.draw_ridge_glow(cv, 0.18 + 0.2 * beat_pulse(t, 0.25, every=2), col=C('#ffb070'))
        V.draw_fg(cv, t, slide=1.0, leaves=40)
        a = ramp(b, 436.0, 438.0) * (1 - ramp(b, 452.0, 456.0))
        if a > 0:
            tc = Canvas()
            kanji_vertical(tc, '妖怪の山', 14, 30, 30, 4, C('#fff6ec'), C('#ff9a5a') * 0.5, 1.0, 'serif', outline=C('#4a1a3a'))
            text_vertical(tc, '~ MYSTERIOUS MOUNTAIN ~', 50, 34, C('#ffe6d0'), emis=C('#ff7a6a') * 0.5)
            line(tc.base, (46, 30), (46, 180), C('#c98aa0'))
            th = bayer_tile(H, W)
            sel = (th < a) & (tc.base.sum(axis=2) > 0)
            cv.base[sel] = tc.base[sel]
            cv.emis += tc.emis * a
