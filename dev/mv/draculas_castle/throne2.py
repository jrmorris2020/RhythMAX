"""DRACULA'S THRONE ROOM v2 (after the SotN reference): green stone hall, a colossal carved skull
above the throne, tattered crimson drapes, fluted columns on carved pedestals, blue-and-red stairs.
Deferred lighting on a sculpted G-buffer. On the held chords the skull's eyes ignite."""
import math
import numpy as np
import cv2
from core import *
from art import *
from kit import _norm

TW2, TH2 = W, 620
GREEN = pal('#030806', '#06100b', '#0a1710', '#0f2016', '#152a1d', '#1c3626', '#244430', '#2e543a', '#3a6646', '#487852', '#588a60', '#6c9e70')
TAN = pal('#140e0a', '#221810', '#302418', '#403020', '#523e2a', '#664e36', '#7a6044', '#907454', '#a68a66', '#bca07a', '#d0b690')
RED = pal('#120304', '#200508', '#32080c', '#480c12', '#601218', '#7a1a1e', '#942426', '#ae322e', '#c84638', '#de6244')
THRONE = pal('#05051a', '#0a0a26', '#121234', '#1a1944', '#242256', '#302c6a', '#3e387e', '#4e4694', '#6258aa', '#7a6ec0')
BLUE = pal('#050817', '#0a1126', '#101a36', '#172448', '#1f305c', '#283e70', '#344e86', '#42609c')
CARPET = pal('#140405', '#22070a', '#340b0e', '#4a1014', '#62161a', '#7c1e20', '#962a28', '#b03a30')
GOLD = pal('#1e1006', '#3a220a', '#5e3a10', '#86561a', '#ae7626', '#d49c3a', '#f0c464', '#fff0b0')
MATS = {1: GREEN, 2: TAN, 3: RED, 4: THRONE, 5: BLUE, 6: CARPET, 7: GOLD}
M_GRN, M_TAN, M_RED, M_THR, M_BLU, M_CAR, M_GLD, M_HOLE = 1, 2, 3, 4, 5, 6, 7, 9


def blood(p, amt=1.0):
    from scene_hall import tint_pal
    return tint_pal(p, (1.75, 0.16, 0.26), 0.92 * amt, 0.95)


class Throne2:
    def __init__(self):
        self.build()

    def build(self):
        h, w = TH2, TW2
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        self.yy, self.xx = yy, xx
        mat = np.full((h, w), M_GRN, np.uint8)
        alb = np.ones((h, w), np.float32)
        hgt = np.zeros((h, w), np.float32)
        nrm_override = {}
        # ---- back wall: big green stone blocks, darker in the recess behind the throne
        ids, mort, tone = ashlar(h, w, 61, row_h=(16, 22), blk_w=(26, 44))
        hb = block_height(mort, 2.2, rough=0.4, seed=62)
        alb = 0.78 + 0.08 * tone + 0.06 * (fbm(h, w, 5, 3, 63) - 0.5)
        alb[mort] = 0.45
        hgt += hb * 1.0
        crk = cracks(h, w, 40, 64, length=(6, 20))
        alb[crk & ~mort] *= 0.6
        # ceiling beam / cornice band
        corn = yy < 34
        alb[corn] = 0.9
        hgt[corn] = 1.0 + 0.6 * np.sin((yy[corn] / 34.0) * math.pi * 3)
        dent = (yy >= 26) & (yy < 32) & ((xx.astype(int) % 6) < 3)
        hgt[dent] += 0.8
        # ---- the colossal skull relief (sculpted height field)
        cx = 135.0
        def ell(x0, y0, rx, ry):
            return np.clip(1 - ((xx + 0.5 - x0) / rx) ** 2 - ((yy + 0.5 - y0) / ry) ** 2, 0, 1)
        def sell(x0, y0, rx, ry, p=4.0):
            return np.clip(1 - np.abs((xx + 0.5 - x0) / rx) ** p - np.abs((yy + 0.5 - y0) / ry) ** 2, 0, 1)
        sk = np.sqrt(sell(cx, 104, 50, 50, 2.6)) * 4.0                      # cranium
        sk = np.maximum(sk, np.sqrt(ell(cx, 150, 40, 30)) * 3.4)             # face plate
        sk = np.maximum(sk, np.sqrt(ell(cx - 33, 150, 15, 12)) * 3.6)        # cheekbones
        sk = np.maximum(sk, np.sqrt(ell(cx + 33, 150, 15, 12)) * 3.6)
        sk = np.maximum(sk, np.sqrt(sell(cx, 168, 27, 14, 3.0)) * 3.2)       # maxilla
        brow = np.clip(1 - np.abs(yy + 0.5 - (121 + np.abs(xx + 0.5 - cx) * 0.10)) / 4.5, 0, 1) * (np.abs(xx + 0.5 - cx) < 44)
        sk = sk + brow * 1.4 * (sk > 0.5)
        sk = sk - (np.sqrt(ell(cx - 47, 132, 8, 16)) + np.sqrt(ell(cx + 47, 132, 8, 16))) * 1.2   # temples
        # eye sockets: slanted, angular, deep
        eyes = np.zeros((h, w), np.float32)
        for sgn in (-1, 1):
            ex0, ey0 = cx + sgn * 21, 134
            dx_ = (xx + 0.5 - ex0)
            dy_ = (yy + 0.5 - ey0) - sgn * dx_ * 0.18
            e = np.clip(1 - np.abs(dx_ / 15.5) ** 2.6 - np.abs(dy_ / 12.0) ** 2.2, 0, 1)
            eyes = np.maximum(eyes, e)
        self.eyes = eyes > 0.02
        sk = sk - eyes * 6.0
        nose_pts = [(cx, 142), (cx - 8, 160), (cx - 3, 163), (cx, 158), (cx + 3, 163), (cx + 8, 160)]
        nose = poly_mask(h, w, nose_pts)
        self.nose = nose
        sk[nose] -= 4.0
        teeth = np.zeros((h, w), bool)
        tooth_h = np.zeros((h, w), np.float32)
        for k in range(-4, 4):
            tx = cx + (k + 0.5) * 6.0
            L_ = 13 if k in (-3, 2) else 11
            tm = (np.abs(xx + 0.5 - tx) < 2.6) & (yy >= 170) & (yy < 170 + L_) & ~((yy >= 170 + L_ - 2) & (np.abs(xx + 0.5 - tx) > 1.6))
            teeth |= tm
            tooth_h = np.where(tm, 3.0 + np.sqrt(np.clip(1 - ((xx + 0.5 - tx) / 2.6) ** 2, 0, 1)) * 1.2 - (yy - 170) * 0.04, tooth_h)
        mouth = (yy >= 168) & (yy < 186) & (np.abs(xx + 0.5 - cx) < 26) & ~teeth
        sk = np.where(teeth, tooth_h + 0.6, sk)
        sk[mouth & (sk < 3.5)] -= 2.5
        skull = (sk > 0.2) | teeth
        cracks_sk = cracks(h, w, 22, 65, length=(5, 16)) & skull & ~self.eyes & ~nose
        self.skull = skull
        hgt = np.where(skull, 3.0 + sk, hgt)
        alb = np.where(skull, 0.98 + 0.07 * (fbm(h, w, 4, 2, 66) - 0.5), alb)
        alb[cracks_sk] *= 0.55
        alb[teeth] = 1.25
        hole = (self.eyes & (sk < -0.5)) | (nose & skull) | (mouth & (sk < 0.5) & ((yy < 171) | (yy > 182)))
        self.skull_holes = hole
        mat[hole] = M_HOLE
        # carved halo / niche frame around the skull
        niche = (np.sqrt(((xx + 0.5 - cx) / 64) ** 2 + ((yy + 0.5 - 132) / 74) ** 2) <= 1.0) & ~skull
        hgt[niche] -= 1.2
        alb[niche] *= 0.8
        # ---- columns (fluted) on carved pedestals
        self.col_x = [(6, 44), (226, 264)]
        for (c0, c1) in self.col_x:
            sh = (xx >= c0) & (xx < c1) & (yy >= 50) & (yy < 452)
            mat[sh] = M_TAN
            u = (xx + 0.5 - (c0 + c1) / 2) / ((c1 - c0) / 2)
            cylh = np.sqrt(np.clip(1 - u * u, 0, 1)) * 6
            flutes = np.cos((xx - c0) * (2 * math.pi / 5.0)) * 0.8
            hgt[sh] = (cylh + flutes)[sh] + 4
            alb[sh] = (0.9 + 0.06 * (fbm(h, w, 6, 2, 67) - 0.5))[sh]
            drums = sh & (((yy.astype(int) - 50) % 64) == 0)
            alb[drums] *= 0.6
            # capital
            cap = (xx >= c0 - 5) & (xx < c1 + 5) & (yy >= 34) & (yy < 52)
            mat[cap] = M_TAN
            hgt[cap] = 6 + 2.0 * np.sin((yy[cap] - 34) / 18.0 * math.pi * 2) + np.sqrt(np.clip(1 - ((xx[cap] + 0.5 - (c0 + c1) / 2) / ((c1 - c0) / 2 + 5)) ** 2, 0, 1)) * 4
            alb[cap] = 0.95
            # pedestal with a carved bat emblem
            ped = (xx >= c0 - 6) & (xx < c1 + 6) & (yy >= 452) & (yy < 520)
            mat[ped] = M_TAN
            hgt[ped] = 5 + bevel_height(ped, 4.0)[ped] * 2
            alb[ped] = 0.82
            panel = (xx >= c0) & (xx < c1) & (yy >= 466) & (yy < 506)
            hgt[panel] -= 1.5
            em, (ax, ay) = bat_mask(30, 0.3)
            ey, ex = int(486 - ay), int((c0 + c1) / 2 - ax)
            emw = np.zeros((h, w), bool)
            emw[ey:ey + em.shape[0], ex:ex + em.shape[1]] = em
            hgt[emw & panel] += 1.8
            for (y0, y1) in [(452, 458), (512, 520)]:
                band = (xx >= c0 - 7) & (xx < c1 + 7) & (yy >= y0) & (yy < y1)
                mat[band] = M_TAN
                hgt[band] = 7 + np.sin((yy[band] - y0) / (y1 - y0) * math.pi) * 2
        # ---- tattered crimson drapes: gathered at the cornice, sweeping out behind the columns
        rng = np.random.default_rng(7)
        self.drape = np.zeros((h, w), bool)
        dh = np.zeros((h, w), np.float32)
        da = np.ones((h, w), np.float32)
        for side in (-1, 1):
            x_in, x_out = 135 + side * 58, 135 + side * 150
            hem_in, hem_out = 76, 336
            ys_ = np.arange(h)
            region = np.zeros((h, w), bool)
            xl = np.zeros(h)
            xr = np.zeros(h)
            for yv in range(28, 360):
                # inner boundary sweeps outward as it descends (the swag), outer stays behind the column
                u = np.clip((yv - 28) / (hem_out - 28), 0, 1)
                inner = x_in + side * (u ** 1.3) * 70
                if yv > hem_in + (hem_out - hem_in) * u ** 0.85 + 0:
                    pass
                a0, a1 = sorted((inner, x_out))
                xl[yv], xr[yv] = a0, a1
                region[yv, int(max(0, a0)):int(min(w, a1))] = True
            # diagonal ragged hem from (x_in, hem_in) to (x_out, hem_out)
            hem_y = hem_in + (hem_out - hem_in) * np.clip((xx + 0.5 - x_in) / (x_out - x_in), 0, 1) ** 0.9
            rag = np.zeros(w, np.float32)
            for xv in range(w):
                rag[xv] = rng.uniform(-3, 10) if (xv // 3) % 2 else rng.uniform(-2, 3)
            region &= (yy < hem_y + rag[None, :])
            region &= (yy >= 28)
            # long vertical folds, gathered (denser) at the top
            uu = np.where(region, (xx + 0.5 - x_in) / (x_out - x_in), 0)
            gather = 1.0 + 1.8 * np.clip(1 - (yy - 28) / 80.0, 0, 1)
            warp = fbm(h, w, 24, 2, 70 + side) - 0.5
            phase = (uu * 6.0 * gather + warp * 0.9) * math.pi * 2 + np.sin(yy * 0.02 + side) * 0.6
            fold = np.sin(phase)
            dh = np.where(region, 6 + 2.2 * fold, dh)
            da = np.where(region, 0.80 - 0.18 * np.clip((yy - 200) / 160.0, 0, 1) - 0.2 * np.clip(np.abs(uu - 0.5) * 2 - 0.6, 0, 1), da)
            # tears
            for _ in range(12):
                hx = rng.uniform(min(x_in, x_out), max(x_in, x_out))
                hy = rng.uniform(150, 320)
                hm_ = ellipse_mask(h, w, hx, hy, rng.uniform(1.2, 3.0), rng.uniform(3, 8)) & region
                region &= ~hm_
            self.drape |= region
        mat[self.drape] = M_RED
        hgt = np.where(self.drape, dh, hgt)
        alb = np.where(self.drape, da, alb)
        # gold tasselled rope across each drape
        for side in (-1, 1):
            rp = bezier((135 + side * 70, 120), (135 + side * 110, 175), (135 + side * 150, 150), n=40)
            rm = np.zeros((h, w), np.uint8)
            cv2.polylines(rm, [np.round(rp).astype(np.int32)], False, 1, 2)
            rmb = rm.astype(bool) & self.drape
            mat[rmb] = M_GLD
            hgt[rmb] += 2
        # ---- the stairs: blue stone sides, crimson carpet down the middle
        steps = []
        y = 352
        half = 64
        for k in range(7):
            steps.append((135 - half, 135 + half, y, y + 13))
            y += 13
            half += 12
        self.steps = steps
        for (x0, x1, y0, y1) in steps:
            tread = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y0 + 3)
            riser = (xx >= x0) & (xx < x1) & (yy >= y0 + 3) & (yy < y1)
            mat[tread | riser] = M_BLU
            hgt[tread] = 6
            hgt[riser] = 4
            alb[tread] = 1.0
            alb[riser] = 0.8
            joints = riser & ((((xx - x0).astype(int)) % 20) == 0)
            alb[joints] = 0.5
        carpet = (np.abs(xx + 0.5 - 135) < 30 + np.clip(yy - 352, 0, None) * 0.25) & (yy >= 340) & (yy < 455)
        mat[carpet] = M_CAR
        cedge = carpet & ~(np.abs(xx + 0.5 - 135) < 27 + np.clip(yy - 352, 0, None) * 0.25)
        mat[cedge] = M_GLD
        # dais floor + front floor (crimson stone)
        floor = yy >= 443
        sel = floor & (mat != M_TAN)
        mat[sel] = M_CAR
        alb[sel] = (0.8 + 0.2 * (((xx.astype(int) // 24 + (yy.astype(int) - 443) // 12) % 2)))[sel]
        hgt[sel] = 3
        lip = (yy >= 443) & (yy < 447) & (mat == M_CAR)
        alb[lip] = 1.1
        # ---- the throne (layer drawn over the stairs top)
        tm = np.zeros((h, w), np.uint8)
        tcx = 135
        back = arch_pts(tcx - 26, tcx + 26, 230, 352, r_scale=1.4, n=40)
        cv2.fillPoly(tm, [np.round(np.array(back)).astype(np.int32)], 1)
        cv2.rectangle(tm, (tcx - 36, 300), (tcx + 36, 312), 1, -1)
        cv2.rectangle(tm, (tcx - 40, 312), (tcx - 30, 352), 1, -1)
        cv2.rectangle(tm, (tcx + 30, 312), (tcx + 40, 352), 1, -1)
        cv2.rectangle(tm, (tcx - 34, 312), (tcx + 34, 340), 1, -1)
        for px in (tcx - 35, tcx + 35):
            cv2.fillPoly(tm, [np.array([(px - 4, 300), (px, 270), (px + 4, 300)], np.int32)], 1)
        throne = tm.astype(bool)
        th_h = bevel_height(throne, 4.0) * 5 + 10
        inner = np.zeros((h, w), np.uint8)
        ib = arch_pts(tcx - 17, tcx + 17, 236, 300, r_scale=1.4, n=30)
        cv2.fillPoly(inner, [np.round(np.array(ib)).astype(np.int32)], 1)
        inner = inner.astype(bool)
        th_h[inner] -= 2.5
        # tracery bars on the throne back
        tb = inner & ((np.abs(xx + 0.5 - tcx) < 0.8) | (np.abs(yy - 270) < 0.8))
        th_h[tb] += 2
        mat[throne] = M_THR
        hgt = np.where(throne, th_h, hgt)
        alb = np.where(throne, np.where(inner, 0.75, 0.95), alb)
        self.throne = throne
        gold_trim = throne & ~cv2.erode(throne.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        mat[gold_trim & (yy < 300)] = M_GLD
        self.mat, self.alb, self.hgt = mat, alb.astype(np.float32), hgt.astype(np.float32)
        self.nrm = normals_from_height(self.hgt, 1.0)
        sk_n = normals_from_height(np.where(self.skull | self.throne, self.hgt, 0).astype(np.float32), 5.0)
        selx = (self.skull | self.throne)
        self.nrm[selx] = sk_n[selx]
        dr_n = normals_from_height(cv2.GaussianBlur(np.where(self.drape, self.hgt, 0).astype(np.float32), (0, 0), 0.8), 2.2)
        self.nrm[self.drape] = dr_n[self.drape]
        # lights: soft key from above-front + two candelabra-like warm points on the stair sides + skull eyes
        self.lights = [(135, 40, 160.0, 1.25, 260.0), (40, 330, 40.0, 0.5, 80.0), (230, 330, 40.0, 0.5, 80.0)]
        self.maps = []
        for (lx, ly, lz, inten, rad) in self.lights:
            dx = lx - (xx + 0.5)
            dy = ly - (yy + 0.5)
            dz = lz - self.hgt * 2
            d = np.sqrt(dx * dx + dy * dy + dz * dz)
            ndl = np.clip((self.nrm[..., 0] * dx + self.nrm[..., 1] * dy + self.nrm[..., 2] * dz) / d, 0, 1)
            self.maps.append((ndl * inten / (1 + (d / rad) ** 2)).astype(np.float32))
        # the eyes' red light (used at the blood moment)
        ex1, ex2, ey = 113.0, 157.0, 134.0
        m = np.zeros((h, w), np.float32)
        for exx in (ex1, ex2):
            dx = exx - (xx + 0.5)
            dy = ey - (yy + 0.5)
            dz = 30 - self.hgt * 2
            d = np.sqrt(dx * dx + dy * dy + dz * dz)
            ndl = np.clip((self.nrm[..., 0] * dx + self.nrm[..., 1] * dy + self.nrm[..., 2] * dz) / d, 0, 1)
            m += ndl / (1 + (d / 70.0) ** 2)
        self.eye_map = m.astype(np.float32)
        self.bayer = bayer_map(h, w, B4)
        rng = np.random.default_rng(5)
        self.motes = rng.random((70, 4)).astype(np.float32)

    def render(self, cv, t, cam_y, red=0.0, eyes=0.0, variant='night'):
        cy = int(round(max(0, min(TH2 - H, cam_y))))
        sl = slice(cy, cy + H)
        k1 = 1.0 + 0.06 * fbm1(t * 5, 3)
        k2 = 1.0 + 0.06 * fbm1(t * 5 + 9, 4)
        L = self.maps[0][sl] * 1.0 + self.maps[1][sl] * k1 + self.maps[2][sl] * k2
        alb = self.alb[sl]
        mat = self.mat[sl]
        v = alb * (0.035 + 1.3 * L + 1.6 * eyes * self.eye_map[sl])
        v = 1 - np.exp(-2.2 * v)
        thr = soften_thr(self.bayer[sl], 0.55)
        img = np.zeros((H, W, 3), np.float32)
        amt = max(red, 1.0 if variant == 'blood' else 0.0)
        for m_id, ramp in MATS.items():
            if amt > 0:
                ramp = ramp * (1 - amt) + blood(ramp) * amt
            sel = mat == m_id
            if sel.any():
                img[sel] = ramp[quant(v, len(ramp), thr)[sel]]
        holes = mat == M_HOLE
        img[holes] = np.array([0.01, 0.015, 0.012], np.float32)
        # eyes ignite: embers deep in the sockets
        if eyes > 0:
            eye = self.eyes[sl] & holes
            ys, xs = np.nonzero(eye)
            for (yv, xv) in zip(ys, xs):
                d = min(math.hypot(xv - 113, yv + cy - 134), math.hypot(xv - 157, yv + cy - 134))
                lv = eyes * (1.0 - d / 12.0) * (0.85 + 0.15 * math.sin(t * 9 + xv))
                if lv > 0.15:
                    c = np.array([1.0, 0.25 + 0.5 * max(0, lv - 0.6), 0.1], np.float32) * min(1, lv * 1.3)
                    img[yv, xv] = c
                    cv.emis[yv, xv] += c * 0.6
        # dust in the air
        for k in range(len(self.motes)):
            mx_, my_, sp, ph = self.motes[k]
            py = (my_ * 600 + t * (2 + sp * 3)) % 600 - cy
            px = mx_ * W + math.sin(t * 0.6 + ph * 6) * 4
            xi, yi = int(px), int(py)
            if 0 <= xi < W and 0 <= yi < H and v[yi, xi] > 0.2:
                img[yi, xi] = img[yi, xi] * 0.5 + np.array([0.55, 0.6, 0.5], np.float32) * 0.5
        cv.base[:] = img
