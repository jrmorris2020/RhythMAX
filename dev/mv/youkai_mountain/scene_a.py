"""VERSE A (beats 48-98, and reused palette for A2): top-down flight up the shrine path
through the autumn forest — a vertical-shmup stage background with a Groove-Coaster style neon lane."""
import math
import numpy as np
import cv2
from core import *
from art import *
from art import _leaf_poly
from fx import *

GROUND = pal('#05040a', '#0a0810', '#0f0c18', '#151020', '#1c1529', '#241a30')
STONE = pal('#1a1828', '#24223a', '#2f2c4a', '#3b385c', '#4a476e', '#5c5982')
CANOPY = {
    'crimson': pal('#12040c', '#240818', '#3c0c22', '#5c112b', '#801932', '#a62536', '#cc3c3a', '#ec6440'),
    'orange': pal('#1c0806', '#36120a', '#5a200e', '#823214', '#a8481c', '#cc6426', '#ec8a38', '#ffb75a'),
    'gold': pal('#1e1406', '#36260a', '#5a4010', '#805c16', '#a67c1e', '#c99e2a', '#e8c444', '#fff08a'),
    'cedar': pal('#020a0a', '#051412', '#0a201c', '#102e27', '#173d33', '#204f41', '#2c634f'),
}


class TopDownForest:
    """reusable top-down forest-with-path world. world y grows upward; strip row 0 = top (highest y)."""

    def __init__(self, length, seed=1, path_w=15, kinds=('crimson', 'crimson', 'orange', 'gold', 'cedar'),
                 torii_every=170, lantern_every=52, bridge_at=None, ground_pal=None, stone_pal=None, snow=False,
                 torii_ys=None, lantern_ys=None):
        GROUND_ = GROUND if ground_pal is None else ground_pal
        STONE_ = STONE if stone_pal is None else stone_pal
        self.snow = snow
        self.L = length
        self.SH = H + length + 40
        self.seed = seed
        self.pw = path_w
        self.torii_every = torii_every
        self.lantern_every = lantern_every
        self.bridge_at = bridge_at
        rng = np.random.default_rng(seed)
        self.ph1, self.ph2 = rng.random() * 6.28, rng.random() * 6.28
        h = self.SH
        wy = (h - 1 - np.arange(h)).astype(np.float32)
        xp = self.path_x(wy)
        self.xp_rows = xp
        xx = np.arange(W, dtype=np.float32)[None, :]
        u = xx - xp[:, None]
        d = np.abs(u)
        # ---- ground
        n1 = fbm(h, W, 7, 3, seed + 1)
        n2 = fbm(h, W, 2.5, 2, seed + 2)
        v = 2.0 + (n1 - 0.5) * 3.2 + (n2 - 0.5) * 1.6 - np.clip((d - self.pw) / 60.0, 0, 1) * 0.6
        g = pal_map(np.clip(v, 0, len(GROUND_) - 1), GROUND_)
        # fallen leaves on the ground
        lf = fbm(h, W, 3, 2, seed + 3)
        rnd = np.random.default_rng(seed + 4).random((h, W)).astype(np.float32)
        leaves = (rnd > 0.93) & (lf > 0.45)
        lcol = np.where((rnd > 0.985)[..., None], C('#a0461e'), np.where((rnd > 0.965)[..., None], C('#6e1a26'), C('#4a0f1e')))
        g = np.where(leaves[..., None], lcol, g)
        # ---- stone path
        on = d < self.pw
        j = np.floor(wy / 5.0)[:, None]
        off = (j % 2) * 3.5
        uu = u + 40 + off
        mortar = (np.mod(wy, 5.0)[:, None] < 1.0) | (np.mod(uu, 7.0) < 1.0)
        si = np.floor(uu / 7.0)
        hsh = np.mod(np.sin(si * 12.9898 + j * 78.233) * 43758.5453, 1.0)
        sv = 2.2 + hsh * 1.6 + (n2 - 0.5) * 1.2 - (d / self.pw) * 0.6
        stone = pal_map(np.clip(sv, 0, len(STONE_) - 1), STONE_)
        stone = np.where(mortar[..., None], STONE_[0] * 0.8, stone)
        if snow:
            drift = on & ((n2 > 0.58) | (d > self.pw - 3)) & (rnd > 0.35)
            stone = np.where(drift[..., None], C('#8a98c8'), stone)
        moss = on & (n1 > 0.62) & (rnd > 0.5)
        stone = np.where(moss[..., None], C('#14261c'), stone)
        g = np.where(on[..., None], stone, g)
        curb = (d >= self.pw) & (d < self.pw + 1.5)
        g = np.where(curb[..., None], STONE_[1], g)
        self.ground = g.astype(np.float32)
        self.gmask = np.ones((h, W), bool)
        # ---- trees (canopy layer, slightly taller → scrolls a touch faster)
        self.cf = 1.10
        CH = int(H + length * self.cf + 60)
        self.CH = CH
        canopy = np.zeros((CH, W, 3), np.float32)
        cidx = np.full((CH, W), -1, np.int16)
        cm = np.zeros((CH, W), bool)
        trees = []
        tr = np.random.default_rng(seed + 10)
        tries = 0
        while len(trees) < int(length / 2.3) + 110 and tries < 60000:
            tries += 1
            cy_row = tr.random() * CH
            cwy = CH - 1 - cy_row
            gw = cwy / self.cf
            pxp = float(self.path_x(np.array([gw]))[0])
            R = 10 + tr.random() ** 1.3 * 16
            x = tr.random() * (W + 40) - 20
            if abs(x - pxp) < self.pw + R * 0.35:
                continue
            kind = kinds[tr.integers(0, len(kinds))]
            trees.append((cy_row, x, R, kind, tr.integers(0, 1 << 30)))
        trees.sort()
        self.trees = trees
        Lx, Ly = 0.62, -0.72
        nse = fbm(CH, W, 2.2, 2, seed + 12)
        shadow = np.zeros((h, W), bool)
        for (cy_row, x, R, kind, ts) in trees:
            P = CANOPY[kind]
            r2 = np.random.default_rng(ts)
            nb = 6 if kind != 'cedar' else 3
            subs = [(x, cy_row, R * 0.72)]
            for k in range(nb):
                a = r2.random() * 6.283
                rr = R * (0.25 + r2.random() * 0.45)
                subs.append((x + math.cos(a) * rr, cy_row + math.sin(a) * rr, R * (0.35 + r2.random() * 0.3)))
            # shadow on ground (offset down-left), in ground strip coords
            gy = (CH - 1 - cy_row) / self.cf
            grow = h - 1 - gy
            for (sx, sy, sr) in subs:
                sgy = grow + (sy - cy_row) + 6
                cv2.circle(shadow.view(np.uint8), (int(sx - 6), int(sgy)), int(sr), 1, -1, cv2.LINE_8)
            subs.sort(key=lambda s: -(s[0] * Lx - s[1] * Ly))
            for (sx, sy, sr) in sorted(subs, key=lambda s: s[1]):
                x0, x1 = int(max(0, sx - sr - 2)), int(min(W, sx + sr + 3))
                y0, y1 = int(max(0, sy - sr - 2)), int(min(CH, sy + sr + 3))
                if x1 <= x0 or y1 <= y0:
                    continue
                yy, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32)
                dx, dy = (xs - sx) / sr, (yy - sy) / sr
                dd = np.sqrt(dx * dx + dy * dy)
                en = 0.42 if kind == 'cedar' else 0.28
                rr = 1.0 + (nse[y0:y1, x0:x1] - 0.5) * 2 * en
                inside = dd <= rr
                nz = np.sqrt(np.clip(1 - dd * dd, 0, 1))
                sh = dx * Lx + dy * Ly + nz * 0.55
                vv = (len(P) - 1) * (0.30 + 0.42 * sh) + (nse[y0:y1, x0:x1] - 0.5) * 2.4
                ring_ = (dd > rr - 0.18) & inside
                vv = np.where(ring_, np.minimum(vv, 1.2), vv)
                col = pal_map(np.clip(vv, 0, len(P) - 1), P, x0, y0)
                if self.snow:
                    snowy = (sh > 0.55) & (nse[y0:y1, x0:x1] > 0.42)
                    col = np.where(snowy[..., None], np.where((sh > 0.8)[..., None], C('#e6eeff'), C('#a8b6e0')), col)
                sub = canopy[y0:y1, x0:x1]
                sub[inside] = col[inside]
                cm[y0:y1, x0:x1] |= inside
        self.canopy = canopy
        self.cmask = cm
        sh = shadow & ~on
        self.ground[sh] *= 0.55
        # ---- static props: torii from above + stone lanterns
        self.lanterns = []
        lys = lantern_ys if lantern_ys is not None else [k * lantern_every for k in range(1, int(self.SH / lantern_every) + 2)]
        for k, gwy in enumerate(lys):
            pxp = float(self.path_x(np.array([gwy]))[0])
            for s in (-1, 1):
                self.lanterns.append((gwy, pxp + s * (self.pw + 6), (k * 7 + s) % 13 / 13.0 * 6.28))
        self.toriis = list(torii_ys) if torii_ys is not None else [k * torii_every + 40 for k in range(1, int(self.SH / torii_every) + 1)]
        for gwy in self.toriis:
            row = int(h - 1 - gwy)
            pxp = float(self.path_x(np.array([gwy]))[0])
            hw = self.pw + 12
            if 4 <= row < h - 6:
                # kasagi seen from above: long dark beam with vermilion edge & upturned (wider) ends
                self.ground[row - 3:row + 1, int(pxp - hw):int(pxp + hw)] = C('#120608')
                self.ground[row + 1:row + 4, int(pxp - hw + 2):int(pxp + hw - 2)] = VERMILION[3]
                self.ground[row + 4:row + 5, int(pxp - hw + 3):int(pxp + hw - 3)] = VERMILION[1]
                self.ground[row - 4:row - 3, int(pxp - hw + 3):int(pxp + hw - 3)] = C('#4a1c20')
                for s in (-1, 1):
                    ex = int(pxp + s * hw)
                    self.ground[row - 3:row + 3, ex - 2 if s < 0 else ex - 1:ex + 1 if s < 0 else ex + 2] = C('#100608')
                    # pillar shadow stubs
                    self.ground[row + 3:row + 9, int(pxp + s * (self.pw + 3)) - 1:int(pxp + s * (self.pw + 3)) + 2] = C('#08040a')

    def path_x(self, wy):
        return (W / 2 + 46 * np.sin(wy / 157.0 + self.ph1) + 16 * np.sin(wy / 53.0 + self.ph2)).astype(np.float32)

    # ------------------------------------------------------------------
    def draw(self, cv, t, cam, lane_amt=1.0, comet_y=356, node_every=1, glow_col=NEON_C, lantern_gain=1.0,
             mist=None, extra_ground=None):
        h = self.SH
        oy = h - H - cam
        blit_layer(cv.base, self.ground, self.gmask, oy)
        # stone lanterns (each pair sits on a beat: it crosses the comet line exactly on that beat)
        for (gwy, lx, ph) in self.lanterns:
            sy = H - 1 - (gwy - cam)
            if -6 < sy < H + 6:
                rect(cv.base, lx - 2, sy - 2, lx + 3, sy + 3, STONE[2])
                rect(cv.base, lx - 1, sy - 1, lx + 2, sy + 2, STONE[4])
                f = (0.75 + 0.25 * math.sin(t * 9 + ph)) * lantern_gain
                if sy >= comet_y:
                    # just passed the comet: flare, decaying with distance travelled since the beat
                    f += 1.4 * max(0.0, 1.0 - (sy - comet_y) / 14.0)
                put(cv.base, lx, sy, mix(C('#ffcf7a'), NEON_W, 0.3))
                circle(cv.emis, (lx, sy), 2, C('#ff9a3a') * 1.1 * f)
        # torii flare as the comet passes beneath them (on downbeats)
        for gwy in self.toriis:
            sy = H - 1 - (gwy - cam)
            if comet_y - 0.5 <= sy < comet_y + 18:
                a = max(0.0, 1.0 - (sy - comet_y) / 18.0) * lane_amt
                pxp = float(self.path_x(np.array([gwy], np.float32))[0])
                hw = self.pw + 12
                line(cv.emis, (pxp - hw, sy - 1), (pxp + hw, sy - 1), glow_col * 1.6 * a)
                line(cv.emis, (pxp - hw, sy + 2), (pxp + hw, sy + 2), VERMILION[4] * 1.4 * a)
        if extra_ground is not None:
            extra_ground(cv, t, cam)
        # neon lane on the path edges + centre trail
        if lane_amt > 0:
            rows = np.arange(H)
            gwy = cam + (H - 1 - rows)
            xp = self.path_x(gwy.astype(np.float32))
            for s in (-1, 1):
                xs = np.round(xp + s * (self.pw + 0.5)).astype(int)
                m = (xs >= 0) & (xs < W)
                cv.emis[rows[m], xs[m]] += glow_col * 0.55 * lane_amt
                cv.base[rows[m], xs[m]] = np.minimum(cv.base[rows[m], xs[m]] + glow_col * 0.35 * lane_amt, 1)
            # travelled trail below the comet
            below = rows > comet_y
            fade = np.clip(1 - (rows - comet_y) / 120.0, 0, 1) * below
            xs = np.round(xp).astype(int)
            cv.emis[rows, np.clip(xs, 0, W - 1)] += (glow_col * 1.1)[None, :] * (fade * lane_amt)[:, None]
            # beat nodes: a node passes the comet exactly on each beat
            b_now = bt(t)
            for k in range(int(math.floor(b_now)) - 3, int(math.floor(b_now)) + 30):
                if k % node_every:
                    continue
                # node world y = comet world y at its beat time
                nwy = self.cam_at(tb(k)) + (H - 1 - comet_y)
                sy = H - 1 - (nwy - cam)
                if sy < -4 or sy > H + 4:
                    continue
                nx = float(self.path_x(np.array([nwy], np.float32))[0])
                big = (k % 4 == 0)
                r = 2 if big else 1
                passed = sy > comet_y + 0.5
                c = glow_col if not passed else NEON_M
                pts = [(nx, sy - r - 1), (nx + r + 1, sy), (nx, sy + r + 1), (nx - r - 1, sy)]
                poly(cv.base, pts, mix(c, NEON_W, 0.4))
                poly(cv.emis, pts, c * (0.6 if not passed else 0.35) * lane_amt)
            # comet
            cwy = cam + (H - 1 - comet_y)
            cx = float(self.path_x(np.array([cwy], np.float32))[0])
            p = beat_pulse(t, 0.16)
            circle(cv.base, (cx, comet_y), 2, NEON_W)
            circle(cv.emis, (cx, comet_y), 3, glow_col * (1.0 + 0.8 * p) * lane_amt)
            if p > 0.05:
                ring(cv, cx, comet_y, 4 + (1 - p) * 22, glow_col, amt=p * lane_amt)
            pd = beat_pulse(t, 0.3, every=4)
            if pd > 0.05:
                ring(cv, cx, comet_y, 6 + (1 - pd) * 60, NEON_M, amt=pd * 0.8 * lane_amt)
        # canopy (parallax)
        coy = self.CH - H - cam * self.cf
        blit_layer(cv.base, self.canopy, self.cmask, coy)
        if mist is not None:
            mist(cv, t, cam)

    def cam_at(self, t):
        return self._cam(t)


class SceneA:
    def __init__(self):
        self.t0, self.t1 = tb(48), tb(98)
        self.v = 56.0
        # camera: constant speed, easing down over the held note (beats 95-98)
        ts = np.arange(self.t0 - 1.0, self.t1 + 1.0, 0.001)
        sp = np.full(len(ts), self.v)
        k0, k1 = tb(95.0), tb(98.0)
        u = np.clip((ts - k0) / (k1 - k0), 0, 1)
        sp *= 1 - 0.78 * (u * u * (3 - 2 * u))
        cam = np.cumsum(sp) * 0.001
        cam -= np.interp(self.t0, ts, cam)
        self._ts, self._cam = ts, cam
        length = int(cam[-1] + 80)
        cy = H - 1 - 356
        torii_ys = [self.cam(tb(b)) + cy for b in range(56, 97, 8)]
        lantern_ys = [self.cam(tb(b)) + cy for b in range(50, 98, 2)]
        self.world = TopDownForest(length, seed=3, bridge_at=None, torii_ys=torii_ys, lantern_ys=lantern_ys)
        self.world._cam = self.cam
        self.leaves = LeafField(34, 21, sizes=(5, 7, 9), speed=(30, 60), wind=10)
        self.mist = cloud_wisps(W, H + length + 200, 33, 26, 0.63, pal('#4a4680', '#625e9a', '#8580ba', '#aaa6d8'))
        rng = np.random.default_rng(5)
        self.flock = [(rng.random() * 50 - 25, rng.random() * 70, rng.random()) for _ in range(9)]
        self.wisp_ph = rng.random(6) * 6.28

    def cam(self, t):
        return float(np.interp(t, self._ts, self._cam))

    def draw_mist(self, cv, t, cam):
        mr, mm = self.mist
        oy = mr.shape[0] - H - cam * 1.25 - 60
        oy = int(round(oy))
        if oy < 0:
            return
        sub_m = mm[oy:oy + H]
        sub_r = mr[oy:oy + H]
        sel = sub_m & (BAYER < 0.5)
        cv.base[sel] = np.minimum(cv.base[sel] * 0.7 + sub_r[sel] * 0.42, 1)

    def crows(self, cv, t, b):
        if not (63.0 <= b < 81.0):
            return
        u = (b - 63.0) / 18.0
        for i, (ox, oy, ph) in enumerate(self.flock):
            x = 300 - u * 360 + ox + i * 6
            y = 520 - u * 640 + oy + i * 10
            fl = (t * 2.2 + ph) % 1.0
            # ground shadow
            draw_crow(cv.base, x - 16, y + 20, 26, fl, 1, col=C('#020104'), bank=-0.6)
            draw_crow(cv.base, x, y, 26, fl, 1, col=C('#1c1430'), bank=-0.6)
            draw_crow(cv.emis, x, y, 26, fl, 1, col=C('#000000'), emis=cv.emis, ecol=C('#6a5cc0') * 0.35, bank=-0.6)

    def hitodama(self, cv, t, b):
        if not (79.0 <= b < 97.0):
            return
        for i in range(6):
            sb = 79.0 + i * 2.5
            if b < sb:
                continue
            age = (t - tb(sb))
            x = 40 + i * 37 + math.sin(age * 1.7 + i) * 14
            y = H + 20 - age * 46
            if -20 < y < H + 20:
                hitodama(cv, x, y, 5, t, i * 1.3, col=C('#7fd8ff') if i % 2 else C('#b48cff'))

    def draw(self, cv, t):
        b = bt(t)
        cam = self.cam(t)
        self.world.draw(cv, t, cam, lane_amt=1.0 if b < 97.5 else 1.0, mist=self.draw_mist)
        self.crows(cv, t, b)
        self.hitodama(cv, t, b)
        freeze = None
        self.leaves.draw(cv, t, scroll=cam * 1.4, count=34)


SNOW_GROUND = pal('#1c2242', '#252d52', '#2f3a64', '#3b4876', '#4a5888', '#5c6c9c', '#7384b2')
SNOW_STONE = pal('#14142a', '#1c1c36', '#262644', '#313154', '#3e3e66', '#4e4e7a')


class SceneA2:
    """beats 256-306: snowy summit approach, magenta lane, magic circles ignite on phrase downbeats."""

    def __init__(self):
        self.t0, self.t1 = tb(256), tb(306)
        self.v = 62.0
        ts = np.arange(self.t0 - 1.0, self.t1 + 1.0, 0.001)
        sp = np.full(len(ts), self.v)
        k0, k1 = tb(303.0), tb(306.0)
        u = np.clip((ts - k0) / (k1 - k0), 0, 1)
        sp *= 1 - 0.75 * (u * u * (3 - 2 * u))
        cam = np.cumsum(sp) * 0.001
        cam -= np.interp(self.t0, ts, cam)
        self._ts, self._cam = ts, cam
        length = int(cam[-1] + 80)
        self.comet_y = 356
        cy = H - 1 - self.comet_y
        torii_ys = [self.cam(tb(b)) + cy for b in range(260, 301, 8)]
        lantern_ys = [self.cam(tb(b)) + cy for b in range(258, 306, 2)]
        self.world = TopDownForest(length, seed=7, kinds=('crimson', 'cedar', 'cedar', 'crimson', 'gold', 'cedar'),
                                   ground_pal=SNOW_GROUND, stone_pal=SNOW_STONE, snow=True,
                                   torii_ys=torii_ys, lantern_ys=lantern_ys)
        self.world._cam = self.cam
        self.circles = []
        for kb in (264.0, 272.0, 280.0, 288.0, 296.0):
            wy = self.cam(tb(kb)) + (H - 1 - self.comet_y)
            self.circles.append((kb, wy))
        rng = np.random.default_rng(81)
        self.snow = [(rng.random() * W, rng.random() * H, 0.5 + rng.random() * 1.5, rng.random() * 6.28) for _ in range(140)]
        self.leaves = LeafField(18, 82, sizes=(5, 7), speed=(30, 55), cols=(0, 3), wind=12)

    def cam(self, t):
        return float(np.interp(t, self._ts, self._cam))

    def magic(self, cv, t, cam):
        b = bt(t)
        for (kb, wy) in self.circles:
            sy = H - 1 - (wy - cam)
            if sy < -90 or sy > H + 90:
                continue
            x = float(self.world.path_x(np.array([wy], np.float32))[0])
            if b < kb:
                amt = 0.18 + 0.5 * ramp(b, kb - 1.0, kb)
            else:
                amt = 0.30 + 1.3 * math.exp(-(t - tb(kb)) / 0.45)
            rot = b * 0.10
            col = NEON_M
            for r, c, a in ((54, col, 1.0), (47, NEON_C, 0.7), (30, col, 0.8)):
                cv2.ellipse(cv.emis, (int(x), int(sy)), (r, r), 0, 0, 360, tup(c * amt * a), 1, cv2.LINE_8)
                cv2.ellipse(cv.base, (int(x), int(sy)), (r, r), 0, 0, 360, tup(mix(cv.base[min(H - 1, max(0, int(sy))), min(W - 1, max(0, int(x)))], mix(c, NEON_W, 0.5), min(1.0, amt))), 1, cv2.LINE_8)
            for tri in range(2):
                pts = [(x + 47 * math.cos(rot + tri * math.pi + k * 2 * math.pi / 3), sy + 47 * math.sin(rot + tri * math.pi + k * 2 * math.pi / 3)) for k in range(3)]
                polyline(cv.emis, pts, col * amt * 0.8, closed=True)
                polyline(cv.base, pts, mix(col, NEON_W, 0.4) * min(1.0, 0.4 + amt * 0.5), closed=True)
            for k, ch in enumerate('風雷山月天狗'):
                a = -rot * 1.3 + k * math.pi / 3
                km = kanji_mask(ch, 10, 'sans')
                kx = x + math.cos(a) * 39 - km.shape[1] / 2
                ky = sy + math.sin(a) * 39 - km.shape[0] / 2
                blit(cv.base, np.broadcast_to(mix(col, NEON_W, 0.6) * min(1.0, 0.4 + amt * 0.6), km.shape + (3,)), km, kx, ky)
                blit(cv.emis, np.broadcast_to(col * amt * 0.6, km.shape + (3,)), km, kx, ky)

    def draw(self, cv, t):
        b = bt(t)
        cam = self.cam(t)
        self.world.draw(cv, t, cam, lane_amt=1.0, glow_col=NEON_M, comet_y=self.comet_y, extra_ground=self.magic)
        # snowfall (two depths)
        for i, (x0, y0, sp, ph) in enumerate(self.snow):
            y = (y0 + t * 22 * sp + cam * 0.3 * sp) % (H + 10) - 5
            x = (x0 + math.sin(t * 0.9 + ph) * 6 + t * 5 * sp) % W
            c = C('#dfe8ff') if sp > 1.2 else C('#9aa8d8')
            put(cv.base, x, y, c)
            if sp > 1.6:
                put(cv.base, x + 1, y, c * 0.7)
                put(cv.emis, x, y, c * 0.25)
        self.leaves.draw(cv, t, scroll=cam * 1.3, count=18)
