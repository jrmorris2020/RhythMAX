"""VERSE B (beats 98-144): the great waterfall, seen through a tengu reporter's viewfinder.
Snapshots on phrase starts, a frozen 'photo' moment on the stop before the chorus."""
import math
import numpy as np
import cv2
from core import *
from art import *
from fx import *
from scene_intro import MAPLE_NIGHT

ROCKB = pal('#05040b', '#0a0816', '#110d22', '#18132e', '#211a3b', '#2c2350', '#3a2f66', '#4b3f80')
FALLW = pal('#10204a', '#183070', '#22488f', '#2f63ad', '#4684c8', '#6aa6e0', '#9ccaf4', '#d2ecff', '#ffffff')
MIST = pal('#7c86c0', '#9aa4d8', '#bcc4ec', '#e2e8ff')


def tile_noise(h, w, cell_y, cell_x, octaves, seed):
    """noise periodic in y (period h)."""
    tot = np.zeros((h, w), np.float32)
    amp, norm = 1.0, 0.0
    rng = np.random.default_rng(seed)
    for o in range(octaves):
        cy = max(1.0, cell_y / (2 ** o))
        cx = max(1.0, cell_x / (2 ** o))
        gh = max(2, int(round(h / cy)))
        gw = int(w / cx) + 4
        g = rng.random((gh, gw)).astype(np.float32)
        g = np.concatenate([g[-2:], g, g[:3]], axis=0)
        big = cv2.resize(g, (int(gw * cx), int((gh + 5) * h / gh)), interpolation=cv2.INTER_CUBIC)
        off = int(round(2 * h / gh))
        tot += amp * big[off:off + h, :w]
        norm += amp
        amp *= 0.5
    return tot / norm


class SceneB:
    def __init__(self):
        self.t0, self.t1 = tb(98), tb(144)
        self.speed = 20.0
        self.len = int(self.speed * (self.t1 - self.t0) + 60)
        SH = H + self.len + 40
        self.SH = SH
        self.lip_wy = 700
        wy = (SH - 1 - np.arange(SH)).astype(np.float64)
        nl = fbm1d(SH, 22, 4, 41)
        nr = fbm1d(SH, 22, 4, 42)
        self.edgeL = 84 + 9 * np.sin(wy / 41.0) + (nl - 0.5) * 30
        self.edgeR = 186 + 9 * np.sin(wy / 37.0 + 2) + (nr - 0.5) * 30
        xx = np.arange(W)[None, :]
        maskL = xx < self.edgeL[:, None]
        maskR = xx > self.edgeR[:, None]
        cl = maskL | maskR
        # rock shading: columnar ribs, ledges, faces lit by the falls
        hgt = fbm(SH, W, 9, 4, 43) * 0.6 + cv2.resize(fbm(SH // 4, W, 4, 3, 44), (W, SH), interpolation=cv2.INTER_CUBIC) * 0.4
        gx = cv2.Sobel(hgt, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(hgt, cv2.CV_32F, 0, 1, ksize=3)
        shade = -(gx * 0.7 + gy * -0.6) * 4.0
        dist_edge = np.where(maskL, self.edgeL[:, None] - xx, xx - self.edgeR[:, None])
        warp = fbm(SH, W, 16, 2, 54) * 24
        ribs = np.sin((xx + warp) / 4.2)
        ledge_ph = (wy[:, None] + fbm(SH, W, 20, 2, 55) * 30) % 46.0
        ledge_top = ledge_ph < 2.0
        ledge_shadow = (ledge_ph >= 2.0) & (ledge_ph < 6.0)
        v = 2.0 + shade + 0.9 * ribs * np.clip(1 - dist_edge / 90.0, 0.3, 1) - np.clip(dist_edge / 70.0, 0, 1) * 1.3
        v += 2.2 * np.exp(-dist_edge / 16.0)
        v = np.where(ledge_top, v + 1.6, v)
        v = np.where(ledge_shadow, v - 1.0, v)
        rock = pal_map(np.clip(v, 0, len(ROCKB) - 1), ROCKB)
        self.ledge_top = ledge_top
        # waterfall-lit rim on the inner edges
        rimL = maskL & (xx >= self.edgeL[:, None] - 2)
        rimR = maskR & (xx <= self.edgeR[:, None] + 2)
        rock[rimL | rimR] = np.minimum(rock[rimL | rimR] * 1.6 + C('#3a4a8a') * 0.6, 1)
        rim1 = maskL & (xx >= self.edgeL[:, None] - 1) | maskR & (xx <= self.edgeR[:, None] + 1)
        rock[rim1] = C('#8fa4e8')
        # top of the cliffs above the lip: cut away to show sky
        above = wy[:, None] > self.lip_wy + 6 + (nl[:, None] - 0.5) * 10
        top_rows = wy > self.lip_wy + 40
        cl = cl & ~(top_rows[:, None] & (np.abs(xx - 135) < 200) & (wy[:, None] > self.lip_wy + 60 + 30 * np.sin(xx / 30.0)))
        self.rock = rock.astype(np.float32)
        self.rmask = cl
        # vegetation: maple clumps along ledges and overhanging the inner edges
        def ybias(r):
            return r.random() * SH
        crgb, cm, _ = blob_canopy(W, SH, 45, 900, 3, 9, MAPLE_NIGHT, light=(0.6, -0.7), base=0.36, contrast=0.95)
        near_edge = (maskL & (xx > self.edgeL[:, None] - 26)) | (maskR & (xx < self.edgeR[:, None] + 26))
        on_ledge = np.zeros_like(ledge_top)
        for k in range(1, 9):
            on_ledge |= np.roll(ledge_top, k, axis=0)
        clump = fbm(SH, W, 12, 2, 46) > 0.5
        cm &= cl & ((near_edge & clump) | (on_ledge & (fbm(SH, W, 8, 2, 56) > 0.58)))
        self.veg = (crgb, cm)
        # cliff lanterns
        rng = np.random.default_rng(47)
        self.lan = []
        for k in range(14):
            r = int(rng.integers(40, SH - 10))
            side = -1 if k % 2 == 0 else 1
            x = int(self.edgeL[r] - 6 - rng.integers(0, 20)) if side < 0 else int(self.edgeR[r] + 6 + rng.integers(0, 20))
            self.lan.append((SH - 1 - r, x, rng.random() * 6.28))
        # water texture (periodic)
        self.WH = 512
        wn = tile_noise(self.WH, W, 48, 3.0, 4, 48)
        wn2 = tile_noise(self.WH, W, 18, 1.5, 3, 49)
        self.wtex = (wn * 0.65 + wn2 * 0.35).astype(np.float32)
        self.mist_tex = tile_noise(256, W, 46, 34, 5, 50)
        self.sky = make_sky(H, NIGHT_SKY, moon=(135, 60, 30), halo=2.2, halo_r=3.0)
        self.stars = make_stars(120, 51, 0, 200)
        self.leaves = LeafField(20, 52, sizes=(5, 7), speed=(20, 40), wind=4)
        rng = np.random.default_rng(53)
        self.spray = [(rng.random() * 100 + 85, rng.random() * 6.28, 0.5 + rng.random(), rng.random()) for _ in range(70)]
        self.snaps = {}
        self.shots = [(112.0, 1), (128.0, -1), (140.0, 0)]

    def cam(self, t):
        return (t - self.t0) * self.speed

    # ------------------------------------------------------------------
    def scene(self, cv, t, tw=None):
        """the waterfall world. tw = time used for water/particle motion (freezable)"""
        tw = t if tw is None else tw
        cam = self.cam(t)
        b = bt(t)
        cv.base[:] = self.sky
        draw_stars(cv, t, self.stars)
        lip_sy = H - 1 - (self.lip_wy - cam)
        draw_moon(cv, 135, int(lip_sy - 46), 28, glow=0.12)
        # waterfall body (between the cliffs), from the lip down
        y0 = int(max(0, lip_sy))
        if y0 < H:
            off = int(tw * 210) % self.WH
            rows = (np.arange(y0, H) - off) % self.WH
            tex = self.wtex[rows]
            xs = np.arange(W)[None, :]
            edge_fade = np.clip(np.minimum(xs - 80, 190 - xs) / 26.0, 0, 1)
            v = (tex - 0.25) * 9.0 * (0.45 + 0.55 * edge_fade) + 1.2
            # brighter, foamy near the lip
            dy = (np.arange(y0, H) - lip_sy)[:, None]
            v += np.clip(1 - dy / 40.0, 0, 1) * 3.0
            col = pal_map(np.clip(v, 0, len(FALLW) - 1), FALLW, 0, y0)
            cv.base[y0:H] = col
            hi = v > len(FALLW) - 2.2
            e = np.zeros_like(col)
            e[hi] = FALLW[6] * 0.20
            cv.emis[y0:H] += e
        # cliffs + vegetation + lanterns
        oy = self.SH - H - cam
        blit_layer(cv.base, self.rock, self.rmask, oy)
        blit_layer(cv.base, self.veg[0], self.veg[1], oy)
        for (wy, x, ph) in self.lan:
            sy = H - 1 - (wy - cam)
            if -8 < sy < H + 8:
                lantern(cv, x, int(sy), 1, flick=0.8 + 0.2 * math.sin(t * 7 + ph))
        # basin: churning foam band
        basin_sy = H - 1 - (60 - cam)
        if basin_sy < H + 40:
            yb = int(basin_sy)
            y0b, y1b = max(0, yb - 10), min(H, yb + 46)
            if y1b > y0b:
                rows = np.arange(y0b, y1b)
                nn = self.mist_tex[(rows * 3 + int(tw * 140)) % 256]
                fo = np.clip(1 - np.abs(rows - (yb + 8))[:, None] / 24.0, 0, 1)
                cov = np.clip(fo * 1.5 - (1 - nn) * 0.8, 0, 1)
                sel = dither_mask(cov, 0, y0b)
                sub = cv.base[y0b:y1b]
                sub[sel] = np.where((nn[sel] > 0.55)[:, None], FALLW[8], FALLW[7])
                cv.base[y0b:y1b] = sub
        # spray particles arcing out
        for (x0, ph, sp, s2) in self.spray:
            age = (tw * sp + s2) % 1.0
            sx = x0 + math.cos(ph) * age * 40
            sy = H - 30 - age * 90 * (1 - age) * 2.2 + 30 * age
            put(cv.base, sx, sy, FALLW[8] * (1 - age * 0.6))
        # mist band (screen space, bottom), dithered
        mo = int(tw * 26) % 256
        rows = (np.arange(300, H) + mo) % 256
        m = self.mist_tex[rows]
        ramp_y = np.clip((np.arange(300, H)[:, None] - 300) / 160.0, 0, 1)
        cov = np.clip((m - 0.42) * 3.0, 0, 1) * ramp_y
        sel = dither_mask(cov, 0, 300)
        mc = pal_map(np.clip(m * 4.5 - 0.5, 0, 3), MIST, 0, 300)
        sub = cv.base[300:H]
        sub[sel] = sub[sel] * 0.5 + mc[sel] * 0.5
        cv.base[300:H] = sub
        # moonbow over the mist (only while the basin is in view)
        mb = clamp(1.0 - cam / 200.0)
        if mb > 0.02:
            cxb, cyb = 135, int(basin_sy + 60)
            cols = [C('#ff5a5a'), C('#ffb04a'), C('#fff07a'), C('#7aff9a'), C('#6ab0ff'), C('#b07aff')]
            for i, c in enumerate(cols):
                r = 150 - i * 2
                cv2.ellipse(cv.emis, (cxb, cyb), (r, r), 0, 200, 340, tup(c * 0.16 * mb), 1, cv2.LINE_8)
        # crows crossing in front of the falls
        if 116.0 <= b < 126.0:
            u = (b - 116.0) / 10.0
            for i in range(4):
                x = -30 + u * 340 - i * 22
                y = 200 + i * 14 + math.sin(t * 3 + i) * 3 - u * 40
                draw_crow(cv.base, x, y, 20, (t * 2.5 + i * 0.3) % 1.0, 1, col=C('#05030a'))
        self.leaves.draw(cv, tw, scroll=cam * 1.2, count=20)

    def snapshot(self, b_shot):
        if b_shot not in self.snaps:
            c = Canvas()
            self.scene(c, tb(b_shot))
            img = c.base + cv2.GaussianBlur(c.emis, (0, 0), 1.0) * 0.6
            small = cv2.resize(np.clip(img, 0, 1), (W // 2, H // 2), interpolation=cv2.INTER_NEAREST)
            self.snaps[b_shot] = small[30:170]
        return self.snaps[b_shot]

    def draw(self, cv, t):
        b = bt(t)
        frozen = 141.0 <= b < 143.0
        tw = tb(141.0) if frozen else t
        self.scene(cv, t if not frozen else tb(141.0), tw)
        # dim on the stop at beat 135
        if 135.0 <= b < 136.0:
            cv.base *= 0.72 + 0.28 * (b - 135.0)
        if frozen:
            mono(cv, C('#9fb4ff'), 0.85)
        # HUD
        extra = 'ISO 1600  F2.8  1/250'
        if frozen:
            extra = '|| PAUSE   ISO 1600'
        viewfinder(cv, t, alpha=0.9, rec=not frozen, extra=extra)
        # focus box drifting + snapping on beats
        p = beat_pulse(t, 0.12)
        fx = 135 + math.sin(t * 0.7) * 30
        fy = 230 + math.sin(t * 0.5 + 1) * 40
        focus_box(cv, fx, fy, int(22 - 4 * p), C('#e8f4ff'), 0.8)
        put(cv.base, fx, fy, C('#ff4a5a'))
        # snapshots
        for (bs, side) in self.shots:
            if b < bs or b > bs + 4.5:
                continue
            age = b - bs
            if age < 0.12:
                cv.base[:] = np.minimum(cv.base + (1 - age / 0.12) * 0.55, 1)
                rect(cv.base, 0, 0, W, 3, NEON_W)
                rect(cv.base, 0, H - 3, W, H, NEON_W)
            img = self.snapshot(bs)
            if side == 0:
                # held in the centre during the freeze, then shrinks away on the pickup
                if age < 3.0:
                    sc = 1.0 - 0.35 * ease_out(min(1, age / 0.5))
                    polaroid(cv, img, 135, 240, math.radians(-4 * min(1, age / 0.5)), sc)
                else:
                    u = (age - 3.0) / 1.0
                    if u < 1:
                        polaroid(cv, img, 135, 240 + u * 300, math.radians(-4 - 30 * u), 0.65 * (1 - 0.5 * u))
                continue
            if age < 0.4:
                sc = 1.0 - 0.45 * ease_out(age / 0.4)
                polaroid(cv, img, 135, 240, 0.0, sc)
            else:
                u = ease_in(min(1.0, (age - 0.4) / 2.2))
                x = 135 + side * u * 170
                y = 240 + u * 200
                polaroid(cv, img, x, y, side * u * 0.9, 0.55 - 0.15 * u)
        # pickup at 143: radial speed lines into the chorus
        if 143.0 <= b < 144.0:
            u = b - 143.0
            speed_lines(cv, t, 135, 240, int(30 + 50 * u), 0.4 + u, NEON_C, seed=7, inner=30 + 60 * (1 - u))
            cv.emis += NEON_W * 0.10 * u * u
