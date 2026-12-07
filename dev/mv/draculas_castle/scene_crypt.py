"""PROLOGUE / EPILOGUE: a candle-lit crypt in sepia (after the liked wrought-iron cross piece
and the SotN manga's candles & cobwebs). Deferred lighting on a hand-built G-buffer:
every candle is a point light with its own projected shadow, quantised to a 12-tone sepia ramp."""
import math
import numpy as np
import cv2
from core import *
from art import *

SEPIA = pal('#070506', '#120c0b', '#1d1410', '#2a1d15', '#3a291c', '#4d3824', '#634a30',
            '#7d5f3e', '#9a7a52', '#b99a6c', '#d6bc8e', '#efdcb4', '#fff6e2')
NS = len(SEPIA)
GLOW = np.array([1.0, 0.80, 0.52], np.float32)

WW, WH = 270, 520
Y_FLOOR = 408          # where the floor meets the wall
Y_HOR = 250            # floor vanishing point
ZCAM = 260.0


def floor_z(y):
    return ZCAM * (1 - (Y_FLOOR - Y_HOR) / max(1e-3, (y - Y_HOR)))


class Candle:
    def __init__(self, x, y_base, height, width, z, seed, kind='floor'):
        self.x, self.yb, self.h, self.w, self.z = x, y_base, height, width, z
        self.seed = seed
        self.kind = kind
        self.top = y_base - height          # top of wax
        self.fx = x                          # flame anchor
        self.fy = self.top - 1
        self.t_on = None
        self.t_off = None


class Crypt:
    def __init__(self):
        self.dither_k = 0.55
        self._build()

    # ------------------------------------------------------------------ G-buffer
    def _build(self):
        h, w = WH, WW
        alb = np.zeros((h, w), np.float32)
        nrm = np.zeros((h, w, 3), np.float32)
        nrm[..., 2] = 1
        zs = np.zeros((h, w), np.float32)       # surface depth (towards viewer)
        recv = np.zeros((h, w), bool)           # receives projected shadows
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

        # --- back wall: ashlar
        ids, mort, tone = ashlar(h, w, 11, row_h=(14, 19), blk_w=(22, 40))
        hb = block_height(mort, 2.2, rough=0.35, seed=5)
        a_wall = 0.40 + 0.06 * tone + 0.05 * (fbm(h, w, 5, 3, 21) - 0.5)
        a_wall[mort] = 0.11
        crk = cracks(h, w, 26, 3)
        a_wall[crk & ~mort] *= 0.55
        n_wall = normals_from_height(hb, 2.2)
        alb[:] = a_wall
        nrm[:] = n_wall
        recv[:] = True

        # --- bay arch (big pointed arch spanning between the foreground pillars)
        bx0, bx1, bspring = 22, 248, 214
        outer = arch_mask(h, w, bx0 - 12, bx1 + 12, bspring, h, r_scale=0.92)
        inner = arch_mask(h, w, bx0, bx1, bspring, h, r_scale=0.92)
        band = outer & ~inner
        vault = ~outer
        # vault: dark ribbed ceiling
        a_v = 0.17 + 0.04 * (fbm(h, w, 8, 3, 33) - 0.5)
        rib = np.zeros((h, w), np.uint8)
        for (x0, y0, x1, y1) in [(-40, -60, 135, 40), (310, -60, 135, 40), (135, -80, 135, 40)]:
            draw_line(rib, x0, y0, x1, y1, thick=4)
        rib = rib.astype(bool) & vault
        a_v[rib] = 0.30
        hv = bevel_height(rib, 1.8)
        nv = normals_from_height(hv * 2.0 + 0.6 * fbm(h, w, 6, 2, 34), 2.0)
        alb[vault] = a_v[vault]
        nrm[vault] = nv[vault]
        zs[vault] = 8
        # voussoirs on the bay arch band
        self._voussoirs(alb, nrm, band, bx0 - 12, bx1 + 12, bspring, 0.92, n_stones=34, base=0.44, seed=41)
        zs[band] = 6
        recv[band] = True

        # --- niche (recessed apse) with its own arch
        nx0, nx1, nspring = 72, 198, 172
        n_out = arch_mask(h, w, nx0 - 8, nx1 + 8, nspring, Y_FLOOR, r_scale=0.86)
        n_in = arch_mask(h, w, nx0, nx1, nspring, Y_FLOOR, r_scale=0.86)
        nband = n_out & ~n_in
        ids2, mort2, tone2 = ashlar(h, w, 12, row_h=(10, 13), blk_w=(14, 26))
        hb2 = block_height(mort2, 1.8, rough=0.3, seed=6)
        a_n = 0.30 + 0.05 * tone2 + 0.04 * (fbm(h, w, 4, 3, 22) - 0.5)
        a_n[mort2] = 0.09
        n_n = normals_from_height(hb2, 2.0)
        alb[n_in] = a_n[n_in]
        nrm[n_in] = n_n[n_in]
        zs[n_in] = -16
        # reveals (the arch thickness seen inside the opening)
        d_in = dist_inside(n_in)
        rev = n_in & (d_in <= 5)
        side = np.sign(xx + 0.5 - 135.0)
        nr = np.zeros((h, w, 3), np.float32)
        nr[..., 0] = -side * 0.82
        nr[..., 1] = np.where(yy < nspring, 0.45, 0.0)
        nr[..., 2] = 0.45
        nr /= np.linalg.norm(nr, axis=2, keepdims=True)
        alb[rev] = 0.36 + 0.05 * tone2[rev]
        nrm[rev] = nr[rev]
        zs[rev] = -8
        self._voussoirs(alb, nrm, nband, nx0 - 8, nx1 + 8, nspring, 0.86, n_stones=22, base=0.47, seed=42)
        zs[nband] = 2

        # --- lancet window in the niche
        wx0, wx1, wspring, wsill = 126, 144, 116, 152
        win = arch_mask(h, w, wx0, wx1, wspring, wsill, r_scale=1.0)
        win_frame = arch_mask(h, w, wx0 - 3, wx1 + 3, wspring, wsill + 3, r_scale=1.0) & ~win
        alb[win_frame] = 0.42
        nrm[win_frame] = normals_from_height(bevel_height(win_frame, 1.5), 1.5)[win_frame]
        self.win = win
        self.win_bars = np.zeros((h, w), bool)
        bars = np.zeros((h, w), np.uint8)
        draw_line(bars, 135, 96, 135, 152, 1)
        for yb in (124, 136):
            draw_line(bars, wx0, yb, wx1, yb, 1)
        self.win_bars = bars.astype(bool) & win
        # sky behind the window (emissive, sepia): moon edge peeking at upper right
        sky = 0.55 + 0.20 * (1 - (yy - 96) / 60.0)
        moon = ((xx - 150) ** 2 + (yy - 104) ** 2) < 17 ** 2   # round 3: a little bigger (was 15)
        sky = np.where(moon, 1.0, sky)
        cloud = fbm(h, w, 6, 3, 77)
        sky = sky * (0.75 + 0.35 * cloud)
        self.win_sky = np.clip(sky, 0, 1).astype(np.float32)
        alb[win] = 0.0
        zs[win] = -30
        recv[win] = False

        # --- engaged columns at the niche sides
        for (c0, c1) in [(58, 72), (198, 212)]:
            shaft = np.zeros((h, w), bool)
            shaft[178:394, c0:c1] = True
            cn = cyl_normals(h, w, c0, c1)
            flute = (np.abs(((xx - c0) % 4) - 1.5) < 0.6)
            alb[shaft] = (0.47 - 0.06 * flute)[shaft]
            nrm[shaft] = cn[shaft]
            zs[shaft] = 8
            # capital + base
            for (y0, y1, ext) in [(164, 178, 4), (394, 408, 4)]:
                m = np.zeros((h, w), bool)
                m[y0:y1, c0 - ext:c1 + ext] = True
                prof = np.zeros((h, w, 3), np.float32)
                u = (yy - y0) / (y1 - y0)
                # mouldings: bands with up / down normals
                ny_ = np.sin(u * math.pi * 3) * 0.7
                cnn = cyl_normals(h, w, c0 - ext, c1 + ext)
                prof[..., 0] = cnn[..., 0] * 0.8
                prof[..., 1] = ny_
                prof[..., 2] = 0.6
                prof /= np.linalg.norm(prof, axis=2, keepdims=True)
                alb[m] = 0.5
                nrm[m] = prof[m]
                zs[m] = 10
                # leaf ornament dots on the capital
                if y0 == 164:
                    dots = m & (((xx - c0 + 1) % 3) == 0) & (((yy - y0) % 5) == 2)
                    alb[dots] = 0.62

        # --- plinth steps
        steps = [(97, 173, 370, 382), (86, 184, 382, 395), (75, 195, 395, 408)]
        for (x0, x1, y0, y1) in steps:
            top = np.zeros((h, w), bool)
            top[y0:y0 + 3, x0:x1] = True
            front = np.zeros((h, w), bool)
            front[y0 + 3:y1, x0:x1] = True
            alb[top] = 0.52
            nrm[top] = np.array([0, -0.85, 0.53], np.float32)
            alb[front] = (0.40 + 0.04 * (fbm(h, w, 3, 2, 50 + y0) - 0.5))[front]
            nrm[front] = np.array([0, 0.05, 1.0], np.float32) / 1.0
            edge = np.zeros((h, w), bool)
            edge[y0 + 3, x0:x1] = True
            alb[edge] = 0.30
            zs[top | front] = -6 + (y1 - 370) * 0.5
            recv[top | front] = True
            # step joints
            for jx in range(x0 + 12, x1, 24):
                alb[y0 + 3:y1, jx] = 0.2

        # --- the coffin (upright, hexagonal)
        cx = 135
        hexp = [(cx - 17, 194), (cx + 17, 194), (cx + 31, 232), (cx + 20, 370), (cx - 20, 370), (cx - 31, 232)]
        coffin = poly_mask(h, w, hexp)
        lid = coffin & (dist_inside(coffin) > 2.5)
        rim = coffin & ~lid
        grain = fbm(h, w, 2, 2, 61)
        gx = cv2.resize(cv2.resize(grain, (w, 12)), (w, h), interpolation=cv2.INTER_CUBIC)
        a_wood = 0.25 + 0.06 * (gx - 0.5) + 0.03 * (grain - 0.5)
        h_lid = bevel_height(lid, 3.0) * 1.0
        panel = lid & (dist_inside(lid) > 7)
        h_lid += bevel_height(panel, 2.0) * 0.5
        # cross relief
        cross = np.zeros((h, w), bool)
        cross[222:332, cx - 3:cx + 3] = True
        cross[248:254, cx - 17:cx + 18] = True
        h_lid += bevel_height(cross, 1.6) * 1.6
        # nail heads along the lid edge
        ring_path = lid & (dist_inside(lid) > 4) & (dist_inside(lid) <= 5)
        nails = ring_path & ((((xx + yy) % 9) == 0))
        h_lid += nails * 0.8
        n_c = normals_from_height(h_lid, 2.6)
        alb[coffin] = a_wood[coffin]
        alb[rim] = 0.16
        alb[cross] = 0.34
        alb[nails] = 0.62
        nrm[coffin] = n_c[coffin]
        side_n = np.zeros((h, w, 3), np.float32)
        side_n[..., 0] = np.sign(xx - cx) * 0.9
        side_n[..., 2] = 0.44
        nrm[rim] = (side_n / np.linalg.norm(side_n, axis=2, keepdims=True))[rim]
        # iron corner fittings
        fit = np.zeros((h, w), np.uint8)
        for (px, py) in hexp:
            cv2.circle(fit, (int(px), int(py)), 4, 1, -1)
        fit = fit.astype(bool) & coffin
        alb[fit] = 0.20
        nrm[fit] = normals_from_height(bevel_height(fit, 1.5), 2.0)[fit]
        zs[coffin] = -4
        recv[coffin] = False
        self.coffin = coffin
        self.lid = lid
        self.cross = cross
        self.hexp = hexp

        # --- floor (perspective flagstones)
        fl = yy >= Y_FLOOR
        rows = [Y_FLOOR]
        y = Y_FLOOR
        step = 5.0
        while y < h:
            y += step
            rows.append(int(round(y)))
            step *= 1.32
        fmask_j = np.zeros((h, w), bool)
        for r_ in rows:
            if r_ < h:
                fmask_j[r_, :] = True
        # vertical joints converging to the vanishing point, staggered per row
        for i in range(len(rows) - 1):
            ya, yb = rows[i], min(h, rows[i + 1])
            off = 0 if i % 2 == 0 else 13
            for xb in range(-400, 700, 26):
                x_back = xb + off
                for yv in range(ya, yb):
                    t_ = (yv - Y_HOR) / (Y_FLOOR - Y_HOR)
                    xv = 135 + (x_back - 135) * t_
                    xi = int(round(xv))
                    if 0 <= xi < w:
                        fmask_j[yv, xi] = True
        ftone = fbm(h, w, 7, 3, 70)
        a_floor = 0.29 + 0.08 * (ftone - 0.5)
        a_floor[fmask_j] = 0.12
        fh = block_height(fmask_j, 1.5, rough=0.3, seed=71)
        nf = normals_from_height(fh, 1.2)
        base_n = np.array([0, -0.86, 0.5], np.float32)
        nfl = nf.copy()
        nfl[..., 1] = nf[..., 1] * 0.5 + base_n[1]
        nfl[..., 2] = base_n[2] + 0.0 * nf[..., 2]
        nfl[..., 0] = nf[..., 0] * 0.5
        nfl /= np.linalg.norm(nfl, axis=2, keepdims=True)
        sel = fl & ~(np.zeros_like(fl))
        # steps sit on the floor: don't overwrite them
        stepmask = np.zeros((h, w), bool)
        for (x0, x1, y0, y1) in steps:
            stepmask[y0:y1, x0:x1] = True
        sel = fl & ~stepmask
        alb[sel] = a_floor[sel]
        nrm[sel] = nfl[sel]
        zs[sel] = np.vectorize(floor_z)(yy[sel] + 0.5)
        recv[sel] = False

        self.alb, self.nrm, self.zs, self.recv = alb, nrm, zs, recv

        # --- candles
        rng = np.random.default_rng(5)
        cands = []
        # floor candles in front of the plinth (x, y_base, height, width)
        fcs = [(114, 418, 26, 5), (124, 413, 12, 4), (146, 415, 34, 5), (157, 420, 17, 4),
               (170, 424, 9, 4), (100, 393, 9, 4), (178, 392, 15, 4)]
        for i, (x, yb, hh, ww_) in enumerate(fcs):
            cands.append(Candle(x, yb, hh, ww_, floor_z(yb) + 2, 100 + i, 'floor'))
        # candelabras
        self.candelabra = []
        for k, cx_ in enumerate((44, 226)):
            yb = 470
            zc = floor_z(yb)
            arms = [(-15, 214), (0, 203), (15, 214)]
            cs = []
            for j, (dx, cup_y) in enumerate(arms):
                c = Candle(cx_ + dx, cup_y - 2, 15 + (j == 1) * 3, 4, zc, 200 + k * 10 + j, 'stand')
                cs.append(c)
                cands.append(c)
            self.candelabra.append((cx_, yb, zc, arms, cs))
        self.cands = cands
        self.floor_cands = [c for c in cands if c.kind == 'floor']
        self.stand_cands = [c for c in cands if c.kind == 'stand']
        self._draw_candelabras()
        self._draw_candle_bodies()
        self._webs()
        self._pillars()
        self._light_maps()

    def _voussoirs(self, alb, nrm, band, x0, x1, spring, r_scale, n_stones, base, seed):
        h, w = band.shape
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        s = x1 - x0
        r = max(s * 0.5, s * r_scale)
        mid = (x0 + x1) / 2
        cxl, cxr = x0 + r, x1 - r
        left = xx < mid
        ang = np.where(left, np.arctan2(yy - spring, xx - cxl), np.arctan2(yy - spring, cxr - xx))
        # angle runs from pi (spring) to apex angle; map to stone index
        a_ap = math.atan2(-math.sqrt(max(0, r * r - (mid - cxl) ** 2)), mid - cxl)
        u = (np.pi - np.where(ang < 0, ang + 2 * np.pi, ang)) / (np.pi - (a_ap + 2 * np.pi if a_ap < 0 else a_ap))
        u = np.where(yy > spring, 0.0, u)
        idx = np.floor(np.clip(u, 0, 0.9999) * (n_stones / 2)).astype(np.int32) + np.where(left, 0, 1000)
        idx = np.where(yy > spring, ((yy - spring) // 14).astype(np.int32) + 5000 + np.where(left, 0, 100), idx)
        idx = np.where(band, idx, -1)
        j = np.zeros((h, w), bool)
        j[:, :-1] |= (idx[:, :-1] != idx[:, 1:])
        j[:-1, :] |= (idx[:-1, :] != idx[1:, :])
        j &= band
        rng = np.random.default_rng(seed)
        tone = rng.uniform(-1, 1, 7000).astype(np.float32)
        a = base + 0.05 * tone[np.clip(idx, 0, 6999)]
        hb = block_height(j | ~band, 1.8, rough=0.25, seed=seed)
        nb = normals_from_height(hb, 2.2)
        sel = band & ~j
        alb[sel] = a[sel]
        alb[band & j] = 0.12
        nrm[band] = nb[band]

    def _draw_candelabras(self):
        h, w = WH, WW
        for (cx_, yb, zc, arms, cs) in self.candelabra:
            lines = []
            top = 216
            lines.append(([(cx_, yb - 6), (cx_, top)], 3))
            # collar rings
            for ky in (top + 6, top + 26, yb - 40):
                lines.append(([(cx_ - 3, ky), (cx_ + 3, ky)], 2))
            # decorative S-scrolls on the shaft
            for side in (-1, 1):
                lines.append((scroll(cx_ + side * 5, top + 40, 3.4, 1.2, ang0=math.pi * (0 if side > 0 else 1), direction=side, n=24), 1))
                lines.append((bezier((cx_, top + 30), (cx_ + side * 7, top + 32), (cx_ + side * 6, top + 40), n=10), 1))
            # tripod feet with scrolls
            for side in (-1, 1):
                foot = bezier((cx_, yb - 10), (cx_ + side * 6, yb - 2), (cx_ + side * 15, yb), n=16)
                lines.append((foot, 2))
                lines.append((scroll(cx_ + side * 16, yb - 3, 3.0, 1.1, ang0=math.pi / 2 * side, direction=-side, n=20), 1))
            # arms
            for (dx, cup_y) in arms:
                if dx == 0:
                    lines.append(([(cx_, top), (cx_, cup_y)], 2))
                else:
                    arm = bezier((cx_, top + 2), (cx_ + dx * 0.4, top + 10), (cx_ + dx, cup_y + 8), (cx_ + dx, cup_y), n=20)
                    lines.append((arm, 2))
                    lines.append((scroll(cx_ + dx * 0.55, top + 4, 3.2, 1.2, ang0=0, direction=1 if dx > 0 else -1, n=22), 1))
                # drip pan / cup
                lines.append(([(cx_ + dx - 5, cup_y), (cx_ + dx + 5, cup_y)], 1))
                lines.append(([(cx_ + dx - 3, cup_y + 1), (cx_ + dx + 3, cup_y + 1)], 2))
                lines.append(([(cx_ + dx, cup_y + 2), (cx_ + dx, cup_y + 5)], 2))
            # knots on the shaft
            m = stroke_mask(h, w, lines)
            for ky in (300, 360, 420):
                mm = ellipse_mask(h, w, cx_ + 0.5, ky, 3, 2.2)
                m |= mm
            hh = bevel_height(m, 1.2)
            nn = normals_from_height(hh, 2.5)
            self.alb[m] = 0.20
            self.nrm[m] = nn[m]
            self.zs[m] = zc
            self.recv[m] = False

    def _draw_candle_bodies(self):
        h, w = WH, WW
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        rng = np.random.default_rng(9)
        body_all = np.zeros((h, w), bool)
        for c in self.cands:
            x0 = int(round(c.x - c.w / 2))
            x1 = x0 + c.w
            body = np.zeros((h, w), bool)
            body[c.top:c.yb, x0:x1] = True
            # irregular melted top
            body[c.top, x0] = False
            # drips
            for d in range(rng.integers(1, 3)):
                dx = int(rng.choice([x0 - 1, x1]))
                dl = int(rng.integers(3, max(4, c.h // 2)))
                dy0 = c.top + int(rng.integers(0, 3))
                body[dy0:dy0 + dl, dx] = True
                body[dy0 + dl, dx] = rng.random() < 0.5
            # wax pool
            if c.kind == 'floor':
                pool = ellipse_mask(h, w, c.x + 0.5, c.yb + 0.5, c.w * 0.9 + 1.5, 1.6)
                body |= pool
            cn = cyl_normals(h, w, x0 - 0.5, x1 + 0.5)
            self.alb[body] = 0.62
            self.nrm[body] = cn[body]
            self.zs[body] = c.z
            self.recv[body] = False
            c.body = body
            body_all |= body
        self.candle_body = body_all

    def _webs(self):
        h, w = WH, WW
        webs = np.zeros((h, w), bool)
        webs |= cobweb(h, w, 40, 70, [(24, 150), (24, 104), (26, 40), (40, 6), (70, 10), (104, 22)], rings=7, sag=0.16, seed=1)
        webs |= cobweb(h, w, 228, 84, [(170, 18), (204, 8), (236, 10), (246, 40), (246, 120), (246, 170)], rings=8, sag=0.18, seed=2)
        webs |= cobweb(h, w, 64, 196, [(60, 168), (72, 168), (74, 186), (60, 214), (52, 224), (46, 214)], rings=4, sag=0.2, seed=3)
        webs |= hanging_strand(h, w, 92, 30, 118, 52, 16)
        webs |= hanging_strand(h, w, 178, 40, 204, 30, 12)
        webs |= hanging_strand(h, w, 30, 230, 44, 214, 6)
        self.webs = webs & ~self.coffin
        self.alb[self.webs] = 0.62
        n = np.zeros((h, w, 3), np.float32)
        n[..., 2] = 1
        self.nrm[self.webs] = n[self.webs]
        self.zs[self.webs] = 30
        self.recv[self.webs] = False

    def _pillars(self):
        h, w = WH, WW
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        for (c0, c1) in [(-6, 22), (248, 276)]:
            m = (xx >= c0) & (xx < c1)
            cn = cyl_normals(h, w, c0, c1)
            drums = ((yy.astype(int) + (0 if c0 < 0 else 17)) % 46) == 0
            a = 0.30 + 0.05 * (fbm(h, w, 4, 2, 90 + c1) - 0.5)
            a = np.where(drums, 0.12, a)
            self.alb[m] = a[m]
            self.nrm[m] = cn[m]
            self.zs[m] = 150
            self.recv[m] = False
        self.pillar_mask = (xx < 22) | (xx >= 248)

    # ------------------------------------------------------------------ lights
    def _light_maps(self):
        h, w = WH, WW
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        occ_coffin = self.coffin.astype(np.float32)
        occ_stand = np.zeros((h, w), np.float32)
        for (cx_, yb, zc, arms, cs) in self.candelabra:
            pass
        maps = []
        for c in self.cands:
            lx, ly = c.fx + 0.5, c.fy - 2.0
            lz = c.z
            dx = lx - (xx + 0.5)
            dy = ly - (yy + 0.5)
            dz = lz - self.zs
            d = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-3
            ndl = (self.nrm[..., 0] * dx + self.nrm[..., 1] * dy + self.nrm[..., 2] * dz) / d
            ndl = np.clip(ndl, 0, 1)
            # wrap a little so grazing light still reads
            ndl = np.clip((ndl + 0.15) / 1.15, 0, 1)
            rad = 34.0 if c.kind == 'floor' else 40.0
            att = 1.0 / (1.0 + (d / rad) ** 2)
            att *= np.clip(1.25 - d / (rad * 4.5), 0, 1)
            if c.kind == 'floor':
                att = att + 0.26 / (1.0 + (d / 140.0) ** 2) * self.recv
            m = ndl * att
            # projected coffin shadow onto receivers (wall & niche)
            zr = np.where(self.zs < -10, -16.0, 0.0)
            zo = -4.0
            k = (lz - zr) / max(1e-3, (lz - zo))
            # sample occluder at the point that projects here: p = L + (q - L)/k
            sx = lx + ((xx + 0.5) - lx) / k - 0.5
            sy = ly + ((yy + 0.5) - ly) / k - 0.5
            occ = cv2.remap(occ_coffin, sx.astype(np.float32), sy.astype(np.float32), cv2.INTER_LINEAR, borderValue=0)
            occ = cv2.GaussianBlur(occ, (0, 0), 1.2)
            sh = 1.0 - 0.92 * np.clip(occ, 0, 1) * self.recv
            m *= sh
            maps.append(m.astype(np.float32))
        self.maps = np.stack(maps, 0)
        # moon window light: soft light falling inside the niche from above-behind
        lx, ly, lz = 135.0, 128.0, -10.0
        dx = lx - (xx + 0.5)
        dy = ly - (yy + 0.5)
        dz = lz - self.zs
        d = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-3
        ndl = np.clip((self.nrm[..., 0] * dx + self.nrm[..., 1] * dy + self.nrm[..., 2] * dz) / d, 0, 1)
        self.moon_map = (ndl / (1 + (d / 46.0) ** 2)).astype(np.float32)
        # moon beam (a slanted shaft through the air)
        bx = 135 + (yy - 150) * 0.06
        wbeam = np.maximum(1.0, 8 + (yy - 150) * 0.16)
        beam = np.clip(1 - np.abs(xx + 0.5 - bx) / wbeam, 0, 1) * (yy > 148) * np.clip(1 - (yy - 150) / 170.0, 0, 1)
        self.beam = (beam ** 1.5).astype(np.float32)
        self.bayer_w = bayer_map(h, w, B4)
        rng = np.random.default_rng(3)
        self.motes = rng.random((40, 4)).astype(np.float32)
        self.mist = fbm(WH - 360, 540, 18, 4, 88, tile_x=True)

    # ------------------------------------------------------------------ per frame
    def candle_level(self, c, t):
        """0..1 brightness of a candle (ignition / snuff) and its flame scale"""
        if c.t_on is None or t < c.t_on:
            return 0.0, 0.0
        u = t - c.t_on
        grow = ease_out(u / 0.22, 2.5)
        flare = 1.0 + 0.35 * math.exp(-u * 6.0) * (u > 0.05)
        lvl = grow * flare
        if c.t_off is not None and t >= c.t_off:
            v = 1.0 - (t - c.t_off) / 0.18
            if v <= 0:
                return 0.0, 0.0
            lvl *= v
            return lvl, v
        return lvl, grow

    def render(self, cv, t, cam_y=0.0, gust=0.0, jolt=0.0, flicker_amt=1.0, moon=1.0, global_dim=1.0,
               lid_open=0.0, shake=(0, 0), smoke_from=None, lean=0.0):
        cy = int(round(cam_y))
        sx, sy = shake
        # light sum
        Ls = np.zeros((H, WW), np.float32)
        y0 = cy
        maps = self.maps[:, y0:y0 + H, :]
        weights = []
        flames = []
        for i, c in enumerate(self.cands):
            lvl, fs = self.candle_level(c, t)
            fl = 1.0 + flicker_amt * (0.07 * fbm1(t * 7.0 + c.seed * 3.1, c.seed) + 0.04 * math.sin(t * 23 + c.seed))
            fl *= 1.0 - 0.6 * gust
            weights.append(lvl * fl)
            flames.append((c, lvl, fs, fl))
        wts = np.asarray(weights, np.float32)
        if wts.sum() > 0:
            Ls = np.tensordot(wts, maps, axes=1)
        alb = self.alb[y0:y0 + H]
        amb = 0.006
        v = alb * (amb + 1.9 * Ls + 0.9 * moon * self.moon_map[y0:y0 + H])
        # candle wax glows near its own flame
        # mist (floor fog) lit by candles
        mx = int(t * 6.0) % 540
        mist = np.roll(self.mist, -mx, axis=1)[:, :WW]
        mist_full = np.zeros((H, WW), np.float32)
        # mist texture covers world rows 360..WH
        hgt_fade = np.clip((np.arange(mist.shape[0])[:, None] - 10.0) / 50.0, 0, 1)
        a = np.clip((mist - 0.42) * 2.6, 0, 1) * hgt_fade
        wy0 = 360
        r0 = max(0, wy0 - y0)
        s0 = max(0, y0 - wy0)
        n = min(H - r0, a.shape[0] - s0)
        if n > 0:
            mist_full[r0:r0 + n] = a[s0:s0 + n]
        mist_light = 0.05 + 1.1 * Ls + 0.3 * moon * self.beam[y0:y0 + H]
        v = v * (1 - 0.45 * mist_full) + mist_full * 0.55 * mist_light
        # moon beam through the air
        beam = self.beam[y0:y0 + H] * moon
        v += 0.16 * beam
        v *= global_dim
        # tone map + quantise with ordered dither
        tm = 1.0 - np.exp(-2.6 * v ** 1.15)
        thr = soften_thr(self.bayer_w[y0:y0 + H], self.dither_k)
        idx = quant(tm, NS - 1, thr)
        img = SEPIA[idx]
        # window sky
        wm = self.win[y0:y0 + H]
        if wm.any():
            sk = self.win_sky[y0:y0 + H] * moon * global_dim
            wi = quant(np.clip(sk * 0.85, 0, 1), NS, soften_thr(self.bayer_w[y0:y0 + H], 0.9))
            img[wm] = SEPIA[wi][wm]
            cv.emis[wm] += (GLOW * 0.16 * moon * global_dim)
            bars = self.win_bars[y0:y0 + H]
            img[bars] = SEPIA[1]
        # dust motes in the beam
        for k in range(len(self.motes)):
            mx_, my_, sp, ph = self.motes[k]
            py = (my_ * 260 + t * (2 + sp * 3)) % 260 + 150
            px = 135 + (py - 150) * 0.10 + (mx_ - 0.5) * 2 * (7 + (py - 150) * 0.10) + math.sin(t * 0.7 + ph * 6) * 2
            yi, xi = int(py) - y0, int(px)
            if 0 <= yi < H and 0 <= xi < WW and self.beam[int(py), xi] > 0.2:
                b = 0.5 + 0.5 * math.sin(t * 2 + ph * 9)
                img[yi, xi] = SEPIA[min(NS - 1, 9 + int(b * 2.5))] if moon > 0.3 else img[yi, xi]
        cv.base[:] = img
        # flames
        for (c, lvl, fs, fl) in flames:
            if lvl <= 0.01:
                continue
            fh = (5.5 + (2.0 if c.kind == 'floor' else 1.5)) * fs * (0.85 + 0.25 * fl)
            sway = 0.9 * fbm1(t * 3.0 + c.seed, c.seed + 5) + gust * 5.5 + lean * 2.6 * (1 if c.fx < 135 else -1)
            fh *= (1 - 0.55 * gust)
            fx, fyw = c.fx, c.fy - y0
            for (dx, dy, lev) in flame_pixels(fh, 3.2 if c.kind == 'floor' else 3.0, sway, t):
                X, Y = fx + dx, fyw + dy + 1
                if 0 <= X < WW and 0 <= Y < H:
                    cv.base[Y, X] = SEPIA[(10, 11, 12)[lev]]
                    cv.emis[Y, X] += GLOW * (0.25, 0.45, 0.7)[lev] * lvl
            # wax glow just below the flame
            Y = c.top - y0
            for yy_ in range(Y, Y + 2):
                if 0 <= yy_ < H:
                    for xx_ in range(int(round(c.x - c.w / 2)), int(round(c.x - c.w / 2)) + c.w):
                        if 0 <= xx_ < WW:
                            cv.base[yy_, xx_] = SEPIA[11 - 2 * (yy_ - Y)] if lvl > 0.3 else cv.base[yy_, xx_]
        return idx


# ============================================================================ choreography
from fx import BatSwarm, Dust, Smoke

JOLT_BEATS = [16, 20, 24, 26, 28, 29, 30, 30.5]
T_BURST = tbeat(31)            # 14.431: the lid bursts open on the drum pickup


class CryptShow:
    def __init__(self):
        self.s = Crypt()
        s = self.s
        F = s.floor_cands
        S = s.stand_cands
        # ---- prologue schedule
        self.pro_on = {}
        self.pro_on[id(F[2])] = tbeat(0)
        for c, b in [(F[0], 4), (F[3], 4), (F[1], 4.5), (F[4], 5), (F[5], 6), (F[6], 6.5)]:
            self.pro_on[id(c)] = tbeat(b)
        for c, b in zip(S[:3], (8, 8.5, 9)):
            self.pro_on[id(c)] = tbeat(b)
        for c, b in zip(S[3:], (12, 12.5, 13)):
            self.pro_on[id(c)] = tbeat(b)
        self.pro_off = {id(c): T_BURST + 0.05 + 0.012 * i for i, c in enumerate(s.cands)}
        self.jolts = [tbeat(b) for b in JOLT_BEATS]
        self.dust = Dust(self.jolts, (40, 230), 40, seed=4, per=18)
        self.swarm = BatSwarm(240, T_BURST + 0.02, 135, 282 - 40, seed=7, max_span=170)
        rng = np.random.default_rng(12)
        self.flyers = []
        for i in range(7):
            t0 = tbeat(24 + i * 1.1 + rng.uniform(0, 0.4))
            side = -1 if i % 2 else 1
            self.flyers.append((t0, side, rng.uniform(40, 150), rng.uniform(0.9, 1.5), rng.uniform(0, 1)))
        # ---- epilogue schedule
        self.epi_off = {}
        for c, b in zip(S[3:], (4, 4.5, 5)):
            self.epi_off[id(c)] = tbeat(BEAT_C0 + b)
        for c, b in zip(S[:3], (8, 8.5, 9)):
            self.epi_off[id(c)] = tbeat(BEAT_C0 + b)
        for c, b in [(F[6], 12), (F[5], 12.25), (F[4], 12.5), (F[1], 13), (F[3], 13.25), (F[0], 13.75)]:
            self.epi_off[id(c)] = tbeat(BEAT_C0 + b)
        self.epi_off[id(F[2])] = tbeat(BEAT_C0 + 15.25)
        self.smoke = Smoke()
        for c in s.cands:
            self.smoke.add(self.epi_off[id(c)] + 0.05, c.fx, c.fy - 1, c.seed)
        self.smoke_pro = Smoke()
        for c in s.cands:
            self.smoke_pro.add(self.pro_off[id(c)] + 0.02, c.fx, c.fy - 1, c.seed)
        rng = np.random.default_rng(31)
        self.returning = []
        for i in range(11):
            self.returning.append((TC + 0.05 + i * 0.09 + rng.uniform(0, 0.05), rng.uniform(-40, 310), rng.uniform(-30, 120),
                                   rng.uniform(0.7, 1.1), rng.uniform(0, 1)))

    # ------------------------------------------------------------------ lid
    def _lid(self, cv, theta, cam_y):
        s = self.s
        cy = int(round(cam_y))
        lid = s.lid[cy:cy + H]
        ys, xs = np.nonzero(lid)
        if len(ys) == 0:
            return
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        spr = cv.base[y0:y1, x0:x1].copy()
        msk = lid[y0:y1, x0:x1]
        # interior: darkness with a faint inner edge
        inner = np.where(msk[..., None], SEPIA[0], cv.base[y0:y1, x0:x1])
        ed = msk & ~(np.roll(msk, 1, 1) & np.roll(msk, -1, 1) & np.roll(msk, 1, 0) & np.roll(msk, -1, 0))
        inner[ed] = SEPIA[2]
        cv.base[y0:y1, x0:x1] = inner
        c = math.cos(theta * math.pi / 2)
        wsp = x1 - x0
        nw = max(1, int(round(wsp * abs(c))))
        xr = x1  # hinge on the right edge
        dst_x0 = xr - nw
        shade = 1.0 - 0.55 * theta
        for dx in range(nw):
            sx_ = int((dx + 0.5) / nw * wsp)
            col = spr[:, sx_] * shade
            m = msk[:, sx_]
            X = dst_x0 + dx
            if 0 <= X < W:
                cv.base[y0:y1, X][m] = col[m]
        # lid thickness edge
        if theta > 0.05:
            th = max(1, int(round(4 * math.sin(theta * math.pi / 2))))
            for k in range(th):
                X = dst_x0 - 1 - k
                if 0 <= X < W:
                    m = msk[:, min(wsp - 1, 0)] | msk[:, wsp // 2]
                    cv.base[y0:y1, X][m] = SEPIA[3 if k == 0 else 2]

    # ------------------------------------------------------------------ frames
    def prologue(self, cv, t):
        s = self.s
        for c in s.cands:
            c.t_on = self.pro_on[id(c)]
            c.t_off = self.pro_off[id(c)]
        cam = 40.0 * smoother(ramp_t(t, tbar(4), T_BURST - 0.1))
        jolt = 0.0
        for tj in self.jolts:
            if t >= tj:
                jolt += math.exp(-(t - tj) * 10.0)
        jolt = min(jolt, 1.5)
        shake = (0, 0)
        if jolt > 0.25:
            shake = (int(round((hash01(int(t * 60), 3) - 0.5) * 2 * jolt)), int(round((hash01(int(t * 60), 9) - 0.5) * 2 * jolt)))
        gust = smooth((t - T_BURST) / 0.10) if t >= T_BURST else 0.0
        cam_s = cam + shake[1]
        moon = 1.0 if t < T_BURST else 1.0 - 0.4 * smooth((t - T_BURST) / 0.3)
        dim = smooth(ramp_t(t, 0.0, 0.5)) if t < 0.76 else 1.0
        lean = smooth(ramp_t(t, tbar(6), T_BURST)) * 0.9
        s.render(cv, t, cam_y=cam_s, gust=gust, flicker_amt=1.0 + 2.5 * jolt, moon=moon * (0.35 + 0.65 * smooth(ramp_t(t, 0.6, 2.5))),
                 global_dim=smooth(ramp_t(t, 0.0, 0.7)), lean=lean)
        # light leaking around the lid's seam on every jolt, growing toward the burst
        seam_k = clamp(jolt * 0.8 + 0.5 * smooth(ramp_t(t, tbar(7), T_BURST)))
        if seam_k > 0.05 and t < T_BURST:
            cyi = int(round(cam_s))
            lid = s.lid[cyi:cyi + H]
            seam = lid & ~(np.roll(lid, 1, 0) & np.roll(lid, -1, 0) & np.roll(lid, 1, 1) & np.roll(lid, -1, 1))
            lvl = int(8 + 4 * seam_k)
            cv.base[seam] = SEPIA[min(NS - 1, lvl)]
            cv.emis[seam] += GLOW * 0.35 * seam_k
        if shake[0]:
            cv.base[:] = np.roll(cv.base, shake[0], axis=1)
        # lid rattle / burst
        theta = 0.0
        if t >= T_BURST:
            u = (t - T_BURST) / 0.16
            theta = min(1.0, ease_out(u, 3.0)) * 0.93 + 0.04 * math.sin(min(u, 3) * 6) * math.exp(-u)
        elif jolt > 0.4:
            theta = 0.02 * jolt
        if theta > 0.004:
            self._lid(cv, theta, cam_s)
        # dust from the vault on each jolt
        def lit(img, x, y, a):
            img[y, x] = SEPIA[min(NS - 1, 4 + int(a * 5))]
        self.dust.draw(cv.base, t, cam_s, lit)
        # a few bats stir and cross the vault
        for (t0, side, yb, sp, ph) in self.flyers:
            u = (t - t0) / (1.6 / sp)
            if 0 <= u <= 1:
                x = (-20 + 310 * u) if side > 0 else (290 - 310 * u)
                y = yb - cam_s + math.sin(u * 9 + ph * 6) * 10 - 30 * math.sin(u * math.pi)
                draw_bat(cv.base, x, y, 9, (t * 9 + ph) % 1, SEPIA[0], rim=SEPIA[5])
        self.smoke_pro.draw(cv.base, t, cam_s, [SEPIA[4], SEPIA[5], SEPIA[6], SEPIA[7]])
        # the coffin bursts with pale light; bats pour out silhouetted against it
        if t >= T_BURST:
            g = smooth((t - T_BURST) / 0.10)
            grow = clamp((t - T_BURST) / (tbar(8) - T_BURST))
            cx, cy = 135.0, 282.0 - cam_s
            if not hasattr(self, '_yy'):
                self._yy, self._xx = np.mgrid[0:H, 0:W].astype(np.float32)
            dx = self._xx + 0.5 - cx
            dy = self._yy + 0.5 - cy
            ang = np.arctan2(dy, dx)
            d = np.sqrt(dx * dx + (dy * 0.62) ** 2)
            rays = 0.55 + 0.45 * np.sin(ang * 11 + t * 3.0) * np.sin(ang * 5 - t * 2.0 + 1.3)
            R = 20 + 300 * grow ** 2.2
            field = g * np.exp(-d / R) * (0.75 + 0.45 * rays) * (1.0 + 0.6 * grow)
            lidm = s.lid[int(round(cam_s)):int(round(cam_s)) + H]
            field = np.where(lidm, np.maximum(field, g * 1.0), field)
            lvl = quant(np.clip(field, 0, 1), NS, soften_thr(bayer_map(H, W, B4), 0.9))
            cur = np.argmin(np.abs(cv.base[..., :1] - SEPIA[None, None, :, 0]), axis=2)
            up = lvl > cur
            cv.base[up] = SEPIA[lvl[up]]
            cv.emis += (field * 0.35)[..., None] * GLOW
            if cv.cover is None:
                cv.cover = np.zeros((H, W), np.float32)
            self.swarm.draw(cv.base, t, SEPIA[0], rim=SEPIA[4], rim_dir=(0, -1), cover=cv.cover)

    def epilogue(self, cv, t):
        s = self.s
        for c in s.cands:
            c.t_on = TC - 2.0
            c.t_off = self.epi_off[id(c)]
        cam = 40.0 * (1 - smoother(ramp_t(t, TC + 0.5, TC + 7.2)))
        close_t = tbeat(BEAT_C0 + 3.0)
        u = ramp_t(t, TC + 0.9, close_t)
        theta = 0.75 * (1 - ease_in(u, 2.2))
        thud = math.exp(-(t - close_t) * 9) if t >= close_t else 0.0
        shake_y = int(round(thud * 1.4 * (1 if int(t * 30) % 2 else -1))) if thud > 0.2 else 0
        moon = 1.0 - smooth(ramp_t(t, 111.3, 112.9))
        dim = 1.0 - smooth(ramp_t(t, 112.4, 113.15))
        s.render(cv, t, cam_y=cam + shake_y, moon=moon, global_dim=dim, flicker_amt=1.0 + 2.0 * thud)
        if theta > 0.004:
            self._lid(cv, theta, cam + shake_y)
        # bats returning into the coffin
        cx, cy = 135, 282 - cam
        for (t0, sx, sy, d, ph) in self.returning:
            v = (t - t0) / d
            if 0 <= v <= 1:
                x = sx + (cx - sx) * (v ** 1.4)
                y = sy + (cy - sy) * (v ** 1.4) - math.sin(v * math.pi) * 30
                span = 18 * (1 - v) + 4
                draw_bat(cv.base, x, y, span, (t * 10 + ph) % 1, SEPIA[0], rim=SEPIA[6])
        self.smoke.draw(cv.base, t, cam, [SEPIA[4], SEPIA[5], SEPIA[6], SEPIA[7]])
        if dim < 1:
            cv.base *= dim
            cv.emis *= dim
