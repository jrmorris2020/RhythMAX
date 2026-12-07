"""Architecture kit v2: textured G-buffer building blocks shared by the castle, stairway and
throne room. Stone gets real ashlar relief, roofs get slate tiles, rock gets strata + facets."""
import math
import numpy as np
import cv2
from core import *
from art import *

M_STONE, M_ROOF, M_ROCK, M_DARK, M_METAL, M_TRIM, M_MOSS, M_GLASS, M_WOOD = 1, 2, 3, 4, 5, 6, 7, 8, 9


def _norm(n):
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)


class GB:
    """world G-buffer with built-in ashlar & slate relief maps"""

    def __init__(self, h, w, seed=1, blk=(3, 5, 5, 10), tile=3):
        self.h, self.w = h, w
        self.mat = np.zeros((h, w), np.uint8)
        self.alb = np.zeros((h, w), np.float32)
        self.nrm = np.zeros((h, w, 3), np.float32)
        self.nrm[..., 2] = 1
        self.emis = np.zeros((h, w), np.float32)      # emissive level 0..1 (windows, glass)
        self.ecol = np.zeros((h, w), np.uint8)        # emissive colour id
        self.yy, self.xx = np.mgrid[0:h, 0:w].astype(np.float32)
        self.wins = []
        # ashlar relief (small blocks)
        ids, mort, tone = ashlar(h, w, seed, row_h=(blk[0], blk[1]), blk_w=(blk[2], blk[3]))
        hb = block_height(mort, 1.2, rough=0.25, seed=seed + 1)
        self.st_n = normals_from_height(hb, 1.3)
        self.st_a = (0.95 + 0.06 * tone + 0.05 * (fbm(h, w, 4, 2, seed + 2) - 0.5)).astype(np.float32)
        self.st_a[mort] *= 0.88
        crk = cracks(h, w, int(h * w / 2500), seed + 3, length=(4, 12))
        self.st_a[crk & ~mort] *= 0.78
        # slate tiles (scalloped rows)
        row = (self.yy // tile).astype(int)
        u = (self.xx + (row % 2) * 2) % 4
        v = (self.yy % tile) / tile
        th = np.clip(v * 1.4, 0, 1) - 0.25 * (np.abs(u - 1.5) / 2.0) * (v > 0.6)
        self.rf_n = normals_from_height(th.astype(np.float32), 0.9)
        self.rf_a = np.where((self.yy % tile) < 1, 0.72, 1.0).astype(np.float32) * (0.95 + 0.08 * (fbm(h, w, 3, 2, seed + 5) - 0.5))

    def put(self, m, mat, alb, nrm, bump=0.0):
        self.mat[m] = mat
        a = alb[m] if np.ndim(alb) == 2 else alb
        if np.ndim(nrm) == 3:
            n = nrm[m]
        else:
            n = np.broadcast_to(np.asarray(nrm, np.float32), (int(m.sum()), 3))
        if bump > 0 and mat in (M_STONE, M_TRIM, M_MOSS):
            n = _norm(n + 0.45 * bump * np.concatenate([self.st_n[m][:, :2], np.zeros((int(m.sum()), 1), np.float32)], 1))
            a = a * self.st_a[m]
        elif bump > 0 and mat == M_ROOF:
            n = _norm(n + bump * np.concatenate([self.rf_n[m][:, :2], np.zeros((int(m.sum()), 1), np.float32)], 1))
            a = a * self.rf_a[m]
        self.alb[m] = a
        self.nrm[m] = _norm(np.asarray(n, np.float32))
        self.emis[m] = 0

    # ------------------------------------------------------------------ primitives
    def cyl(self, cx, r):
        u = np.clip((self.xx + 0.5 - cx) / max(r, 0.5), -0.97, 0.97)
        n = np.zeros((self.h, self.w, 3), np.float32)
        n[..., 0] = u
        n[..., 2] = np.sqrt(1 - u * u)
        return n

    def two_face(self, cx, tilt=0.6):
        n = np.zeros((self.h, self.w, 3), np.float32)
        n[..., 0] = np.where(self.xx + 0.5 < cx, -tilt, tilt)
        n[..., 2] = math.sqrt(1 - tilt * tilt)
        return n

    def window(self, x, y, w=2, h=5, lit=1.0, arched=True, seed=0, kind='warm', sill=True):
        m = (self.xx >= x) & (self.xx < x + w) & (self.yy >= y) & (self.yy < y + h)
        if arched and w >= 2 and h >= 4:
            m &= ~((self.yy == y) & ((self.xx == x) | (self.xx == x + w - 1)))
        rec = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~m
        self.mat[rec] = M_DARK
        self.mat[m] = M_DARK
        if sill:
            s = (self.xx >= x - 1) & (self.xx < x + w + 1) & (self.yy == y + h + 1)
            self.put(s, M_TRIM, 1.1, (0.2, -0.8, 0.56))
        if lit > 0:
            self.wins.append((m, seed, lit, kind))
        return m

    def round_tower(self, cx, r, y_top, y_bot, roof_h=0, flare=2, corbel=4, crenel=False, wins=(), pole=0, seed=0, alb=1.0, roof_alb=1.0):
        m = (np.abs(self.xx + 0.5 - cx) <= r) & (self.yy >= y_top) & (self.yy < y_bot)
        self.put(m, M_STONE, alb, self.cyl(cx, r), bump=0.9)
        # string courses every ~40 px
        for yc in range(int(y_top) + 22, int(y_bot), 38):
            s = (np.abs(self.xx + 0.5 - cx) <= r + 1) & (self.yy >= yc) & (self.yy < yc + 2)
            n = self.cyl(cx, r + 1)
            n[..., 1] = -0.45
            self.put(s, M_TRIM, 1.05, _norm(n))
        if corbel:
            cm = (np.abs(self.xx + 0.5 - cx) <= r + 2) & (self.yy >= y_top) & (self.yy < y_top + corbel)
            teeth = (((self.xx.astype(int) - int(cx)) % 3) == 0) & (self.yy >= y_top + corbel - 2)
            n = self.cyl(cx, r + 2)
            self.put(cm & ~teeth, M_TRIM, 1.0, n, bump=0.5)
            self.mat[cm & teeth] = M_DARK
        if crenel:
            cr = (np.abs(self.xx + 0.5 - cx) <= r + 2) & (self.yy >= y_top - 4) & (self.yy < y_top)
            merl = ((self.xx.astype(int) % 4) < 2) | (self.yy >= y_top - 2)
            self.put(cr & merl, M_STONE, 1.05, self.cyl(cx, r + 2), bump=0.6)
        if roof_h > 0:
            hw = r + flare
            ya, yb = y_top - roof_h, y_top + 1
            tt = np.clip((self.yy - ya) / max(1.0, yb - ya), 0, 1)
            # concave witch-hat profile with a flared eave
            half = hw * (tt ** 1.35) + flare * np.clip((tt - 0.82) / 0.18, 0, 1) ** 2
            rm = (self.yy >= ya) & (self.yy < yb) & (np.abs(self.xx + 0.5 - cx) <= half)
            u = np.clip((self.xx + 0.5 - cx) / np.maximum(half, 0.5), -0.97, 0.97)
            n = np.zeros((self.h, self.w, 3), np.float32)
            slope = 0.35 + 0.3 * (1 - tt)
            n[..., 0] = u * 0.85
            n[..., 1] = -slope
            n[..., 2] = np.sqrt(np.clip(1 - u * u, 0.02, 1)) * 0.85
            self.put(rm, M_ROOF, roof_alb, _norm(n), bump=0.8)
            ev = (np.abs(self.yy + 0.5 - yb) < 1.0) & (np.abs(self.xx + 0.5 - cx) <= hw + flare)
            self.put(ev, M_TRIM, 1.0, (0.2, -0.3, 0.93))
            if pole:
                pm = (np.abs(self.xx + 0.5 - cx) < 0.6) & (self.yy >= ya - pole) & (self.yy < ya + 1)
                self.put(pm, M_METAL, 1.0, (0.6, -0.3, 0.74))
            # dormer on the cone
            if roof_h > 24 and r >= 7:
                self.dormer(cx, ya + roof_h * 0.55, w=5, h=6, seed=seed + 1)
        for (dx, wy, ww, wh) in wins:
            self.window(int(round(cx + dx)), int(wy), ww, wh, seed=seed + int(wy))
        return m

    def square_tower(self, x0, x1, y_top, y_bot, roof='pyramid', roof_h=0, wins=(), turrets=False, seed=0, alb=1.0, crenel=False, pole=0):
        cx = (x0 + x1) / 2
        m = (self.xx >= x0) & (self.xx < x1) & (self.yy >= y_top) & (self.yy < y_bot)
        self.put(m, M_STONE, alb, self.two_face(cx, 0.55), bump=0.9)
        ce = m & (np.abs(self.xx + 0.5 - cx) < 0.6)
        self.alb[ce] *= 1.12
        for yc in range(int(y_top) + 20, int(y_bot), 36):
            s = (self.xx >= x0 - 1) & (self.xx < x1 + 1) & (self.yy >= yc) & (self.yy < yc + 2)
            n = self.two_face(cx, 0.5)
            n[..., 1] = -0.5
            self.put(s, M_TRIM, 1.05, _norm(n))
        if crenel:
            cr = (self.xx >= x0 - 1) & (self.xx < x1 + 1) & (self.yy >= y_top - 4) & (self.yy < y_top)
            merl = ((self.xx.astype(int) % 4) < 2) | (self.yy >= y_top - 2)
            self.put(cr & merl, M_STONE, 1.05, self.two_face(cx, 0.5), bump=0.5)
        if roof_h > 0:
            hw = (x1 - x0) / 2 + 2
            ya, yb = y_top - roof_h, y_top + 1
            tt = np.clip((self.yy - ya) / max(1.0, yb - ya), 0, 1)
            half = hw * tt ** (1.0 if roof == 'pyramid' else 1.6)
            rm = (self.yy >= ya) & (self.yy < yb) & (np.abs(self.xx + 0.5 - cx) <= half)
            n = np.zeros((self.h, self.w, 3), np.float32)
            n[..., 0] = np.where(self.xx + 0.5 < cx, -0.55, 0.55)
            n[..., 1] = -0.45
            n[..., 2] = 0.68
            self.put(rm, M_ROOF, 1.0, _norm(n), bump=0.8)
            ridge = rm & (np.abs(self.xx + 0.5 - cx) < 0.6)
            self.alb[ridge] *= 1.18
            ev = (np.abs(self.yy + 0.5 - yb) < 1.0) & (np.abs(self.xx + 0.5 - cx) <= hw)
            self.put(ev, M_TRIM, 1.0, (0.2, -0.3, 0.93))
            if pole:
                pm = (np.abs(self.xx + 0.5 - cx) < 0.6) & (self.yy >= ya - pole) & (self.yy < ya + 1)
                self.put(pm, M_METAL, 1.0, (0.6, -0.3, 0.74))
        if turrets:
            for tx in (x0, x1):
                self.round_tower(tx, 3, y_top - 2, y_top + 14, roof_h=16, flare=1, corbel=0, pole=3, seed=seed + int(tx))
                cm = poly_mask(self.h, self.w, [(tx - 3, y_top + 14), (tx + 3, y_top + 14), (tx, y_top + 22)])
                self.put(cm, M_STONE, 0.9, (0.3 if tx > cx else -0.3, 0.5, 0.8), bump=0.4)
        for (dx, wy, ww, wh) in wins:
            self.window(int(round(x0 + dx)), int(wy), ww, wh, seed=seed + int(wy) * 3)
        return m

    def spire(self, cx, base_w, y_base, y_top, crockets=True, cross=True, lucarnes=(), seed=0):
        """octagonal needle spire with crockets, lucarnes and a cross"""
        tt = np.clip((self.yy - y_top) / max(1.0, y_base - y_top), 0, 1)
        half = base_w / 2 * tt ** 1.15
        m = (self.yy >= y_top) & (self.yy < y_base) & (np.abs(self.xx + 0.5 - cx) <= half + 0.01)
        u = np.clip((self.xx + 0.5 - cx) / np.maximum(half, 0.5), -0.98, 0.98)
        facet = np.round(u * 2.5) / 2.5
        n = np.zeros((self.h, self.w, 3), np.float32)
        n[..., 0] = facet * 0.9
        n[..., 1] = -0.25
        n[..., 2] = np.sqrt(np.clip(1 - facet ** 2, 0.05, 1)) * 0.9
        self.put(m, M_ROOF, 1.0, _norm(n), bump=0.7)
        edges = m & (np.abs(np.abs(u) - 0.8) < 0.08)
        self.alb[edges] *= 1.15
        if crockets:
            for yk in range(int(y_top) + 6, int(y_base) - 2, 5):
                hh = base_w / 2 * ((yk - y_top) / max(1.0, y_base - y_top)) ** 1.15
                for s in (-1, 1):
                    xk = int(round(cx + s * (hh + 1)))
                    if 0 <= xk < self.w:
                        self.mat[yk, xk] = M_ROOF
                        self.alb[yk, xk] = 1.2
                        self.nrm[yk, xk] = _norm(np.array([0.7 * s, -0.5, 0.5], np.float32))
                        if yk + 1 < self.h:
                            self.mat[yk + 1, xk - s] = M_ROOF
                            self.alb[yk + 1, xk - s] = 0.9
        for (dy, ww) in lucarnes:
            self.dormer(cx, y_top + dy, w=ww, h=ww + 2, seed=seed + dy)
        if cross:
            c = ((np.abs(self.xx + 0.5 - cx) < 0.6) & (self.yy >= y_top - 12) & (self.yy < y_top + 1)) | \
                ((np.abs(self.yy + 0.5 - (y_top - 8)) < 0.6) & (np.abs(self.xx + 0.5 - cx) < 3.5))
            self.put(c, M_METAL, 1.1, (0.6, -0.3, 0.74))
        return m

    def dormer(self, cx, y, w=5, h=6, seed=0, lit=True):
        pts = [(cx - w / 2, y + h), (cx - w / 2, y + 2), (cx, y - 2), (cx + w / 2, y + 2), (cx + w / 2, y + h)]
        m = poly_mask(self.h, self.w, pts)
        n = np.zeros((self.h, self.w, 3), np.float32)
        n[..., 0] = np.where(self.xx + 0.5 < cx, -0.4, 0.5)
        n[..., 1] = -0.35
        n[..., 2] = 0.8
        self.put(m, M_TRIM, 0.95, _norm(n), bump=0.3)
        self.window(int(round(cx - 0.5)), int(y + 3), 1, 2, arched=False, seed=seed, lit=0.8 if lit else 0, sill=False)

    def hall(self, x0, x1, y_eave, y_bot, roof_h=16, dormers=0, wins=(), seed=0, chimneys=()):
        """building with a hipped roof seen from the long side"""
        m = (self.xx >= x0) & (self.xx < x1) & (self.yy >= y_eave) & (self.yy < y_bot)
        self.put(m, M_STONE, 0.95, (0.08, 0.0, 1.0), bump=0.9)
        ya = y_eave - roof_h
        pts = [(x0 - 2, y_eave + 1), (x0 + roof_h * 0.7, ya), (x1 - roof_h * 0.7, ya), (x1 + 2, y_eave + 1)]
        rm = poly_mask(self.h, self.w, pts)
        n = np.zeros((self.h, self.w, 3), np.float32)
        n[..., 0] = np.where(self.xx < x0 + roof_h * 0.7, -0.5, np.where(self.xx > x1 - roof_h * 0.7, 0.55, 0.0))
        n[..., 1] = -0.75
        n[..., 2] = 0.55
        self.put(rm, M_ROOF, 1.0, _norm(n), bump=0.8)
        ridge = rm & (self.yy < ya + 1)
        self.put(ridge, M_TRIM, 1.1, (0.1, -0.9, 0.4))
        if dormers:
            for k in range(dormers):
                dx = x0 + (k + 0.5) * (x1 - x0) / dormers
                self.dormer(dx, ya + roof_h * 0.35, w=6, h=7, seed=seed + k)
        for (cxh, hh) in chimneys:
            cm = (self.xx >= cxh - 2) & (self.xx < cxh + 2) & (self.yy >= ya - hh) & (self.yy < ya + 4)
            self.put(cm, M_STONE, 0.9, self.two_face(cxh, 0.5), bump=0.5)
        for (dx, wy, ww, wh) in wins:
            self.window(int(x0 + dx), int(wy), ww, wh, seed=seed + int(dx))
        return m | rm

    def wall(self, x0, x1, y_top, y_bot, crenel=True, slits=(), seed=0, nrm=(0.06, 0.0, 1.0), alb=0.95):
        m = (self.xx >= x0) & (self.xx < x1) & (self.yy >= y_top) & (self.yy < y_bot)
        self.put(m, M_STONE, alb, nrm, bump=1.0)
        if crenel:
            cr = (self.xx >= x0) & (self.xx < x1) & (self.yy >= y_top - 4) & (self.yy < y_top)
            merl = ((self.xx.astype(int) % 5) < 3) | (self.yy >= y_top - 2)
            self.put(cr & merl, M_STONE, 1.05, (0.1, -0.55, 0.83), bump=0.5)
        for (dx, wy) in slits:
            s = (self.xx >= x0 + dx) & (self.xx < x0 + dx + 1) & (self.yy >= wy) & (self.yy < wy + 4)
            self.mat[s] = M_DARK
        return m

    def bastion(self, cx, r, y_top, y_bot, seed=0):
        m = (np.abs(self.xx + 0.5 - cx) <= r) & (self.yy >= y_top) & (self.yy < y_bot)
        n = self.cyl(cx, r)
        self.put(m, M_STONE, 0.95, n, bump=1.0)
        cr = (np.abs(self.xx + 0.5 - cx) <= r + 1) & (self.yy >= y_top - 4) & (self.yy < y_top)
        merl = ((self.xx.astype(int) % 4) < 2) | (self.yy >= y_top - 2)
        self.put(cr & merl, M_STONE, 1.05, self.cyl(cx, r + 1), bump=0.5)
        # batter (sloped base flaring out)
        bt = (self.yy >= y_bot - 10) & (self.yy < y_bot) & (np.abs(self.xx + 0.5 - cx) <= r + (self.yy - (y_bot - 10)) * 0.4)
        nb = self.cyl(cx, r + 4)
        nb[..., 1] = -0.3
        self.put(bt, M_STONE, 0.9, _norm(nb), bump=1.0)
        return m

    def buttress_arc(self, x_wall, y_wall, x_pier, y_pier_top, y_bot, w=3):
        pier = (self.xx >= x_pier - w / 2) & (self.xx < x_pier + w / 2) & (self.yy >= y_pier_top) & (self.yy < y_bot)
        self.put(pier, M_STONE, 0.95, self.two_face(x_pier, 0.6), bump=0.6)
        pts = bezier((x_pier, y_pier_top + 2), ((x_pier + x_wall) / 2, y_pier_top - 3), (x_wall, y_wall), n=30)
        mm = np.zeros((self.h, self.w), np.uint8)
        cv2.polylines(mm, [np.round(pts).astype(np.int32)], False, 1, 2, lineType=cv2.LINE_8)
        self.put(mm.astype(bool), M_STONE, 1.0, (0.3, -0.6, 0.74), bump=0.3)
        self.pinnacle(x_pier, y_pier_top, 14, w=w + 1)

    def pinnacle(self, x, y_base, h, w=3):
        shaft = int(h * 0.35)
        m = (self.xx >= x - w / 2) & (self.xx < x + w / 2) & (self.yy >= y_base - shaft) & (self.yy < y_base)
        self.put(m, M_STONE, 1.0, self.two_face(x, 0.6), bump=0.4)
        ya = y_base - h
        tt = np.clip((self.yy - ya) / max(1, (y_base - shaft - ya)), 0, 1)
        half = (w / 2 + 0.5) * tt
        sp = (self.yy >= ya) & (self.yy < y_base - shaft) & (np.abs(self.xx + 0.5 - x) <= half + 0.01)
        n = self.two_face(x, 0.6)
        n[..., 1] = -0.5
        self.put(sp, M_ROOF, 1.05, _norm(n))

    def gargoyle(self, x, y, s=1):
        pts = [(x, y), (x + s * 9, y - 2), (x + s * 13, y - 5), (x + s * 12, y), (x + s * 7, y + 3), (x, y + 5)]
        m = poly_mask(self.h, self.w, pts)
        self.put(m, M_STONE, 0.95, normals_from_height(bevel_height(m, 1.5), 2.0))


def shade(gb, P, L=(0.85, -0.4, 0.33), amb=0.06, fill=0.10, rim=0.35, rim_dir=(0.95, -0.25, -0.1), dither=0.28, lit_k=0.85, gain=1.0, hfall=None):
    """per-material ramp shading of a GB -> rgb, mask"""
    Lv = np.asarray(L, np.float32)
    Lv /= np.linalg.norm(Lv)
    n = gb.nrm
    nd = np.clip(n[..., 0] * Lv[0] + n[..., 1] * Lv[1] + n[..., 2] * Lv[2], 0, 1)
    up = np.clip(-n[..., 1], 0, 1)
    v = gb.alb * (amb + lit_k * nd + fill * up) * gain
    if hfall is not None:
        y0_, y1_, lo = hfall
        v = v * np.clip(1.0 - (gb.yy - y0_) / max(1.0, (y1_ - y0_)) * (1 - lo), lo, 1.0)
    # ambient occlusion: darken just below roofs/trim overhangs
    roofish = (gb.mat == M_ROOF) | (gb.mat == M_TRIM)
    below = np.zeros_like(roofish)
    for k in (1, 2, 3):
        below[k:] |= roofish[:-k]
    occl = below & (gb.mat == M_STONE)
    v = np.where(occl, v * 0.62, v)
    if rim:
        R = np.asarray(rim_dir, np.float32)
        R /= np.linalg.norm(R)
        rd = np.clip(n[..., 0] * R[0] + n[..., 1] * R[1] + n[..., 2] * R[2], 0, 1)
        v = v + rim * rd ** 4 * gb.alb
    v = np.clip(v, 0, 1)
    thr = soften_thr(bayer_map(gb.h, gb.w, B4), dither)
    out = np.zeros((gb.h, gb.w, 3), np.float32)
    for mat, ramp in P.items():
        if not isinstance(mat, int):
            continue
        sel = gb.mat == mat
        if not sel.any():
            continue
        if mat == M_DARK:
            out[sel] = ramp[min(1, len(ramp) - 1)]
            continue
        idx = quant(v, len(ramp), thr)
        out[sel] = ramp[idx[sel]]
    return out, gb.mat > 0


def rock_mass(h, w, mask, seed, light=(0.85, -0.35, 0.4), cell=(1.7, 0.5), n_pts=None, mass_w=30.0):
    """returns (albedo, normals) for a craggy rock mass: big rounded form + strata + facets + cracks"""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # large-scale rounded mass from the silhouette
    hm = bevel_height(mask, mass_w) * 3.0
    # strata: wavy horizontal layers
    wav = fbm(h, w, 40, 3, seed + 1)
    strata_phase = (yy + 30 * wav) / 9.0
    strata = (np.sin(strata_phase * math.pi) * 0.5 + 0.5) ** 3
    hm += 0.35 * strata
    # facets
    n_pts = n_pts or int(mask.sum() / 70) + 50
    ys, xs = np.nonzero(mask)
    idx = rng.integers(0, len(ys), n_pts)
    P_ = np.stack([xs[idx] + rng.uniform(-2, 2, n_pts), ys[idx] + rng.uniform(-2, 2, n_pts)], 1).astype(np.float32)
    best = np.full((h, w), 1e9, np.float32)
    second = np.full((h, w), 1e9, np.float32)
    cid = np.zeros((h, w), np.int32)
    for i, (px, py) in enumerate(P_):
        x0, x1 = int(max(0, px - 40)), int(min(w, px + 40))
        y0, y1 = int(max(0, py - 60)), int(min(h, py + 60))
        sub = ((xx[y0:y1, x0:x1] - px) * cell[0]) ** 2 + ((yy[y0:y1, x0:x1] - py) * cell[1]) ** 2
        b = best[y0:y1, x0:x1]
        s2 = second[y0:y1, x0:x1]
        upd = sub < b
        second[y0:y1, x0:x1] = np.where(upd, b, np.minimum(s2, sub))
        cid[y0:y1, x0:x1] = np.where(upd, i, cid[y0:y1, x0:x1])
        best[y0:y1, x0:x1] = np.where(upd, sub, b)
    edge = (np.sqrt(second) - np.sqrt(best)) < 0.9
    tilt = rng.normal(0, 0.55, (n_pts, 2)).astype(np.float32)
    fn = np.zeros((h, w, 3), np.float32)
    fn[..., 0] = tilt[cid, 0]
    fn[..., 1] = tilt[cid, 1] * 0.6 - 0.2
    n_mass = normals_from_height(hm.astype(np.float32), 1.2)
    n = _norm(n_mass + fn * 0.8)
    a = 0.82 + 0.14 * rng.uniform(-1, 1, n_pts).astype(np.float32)[cid]
    a = np.where(edge, 0.55, a)
    a *= 0.92 + 0.12 * strata
    crk = cracks(h, w, int(mask.sum() / 900) + 5, seed + 9, length=(6, 22))
    a = np.where(crk, a * 0.55, a)
    return a.astype(np.float32), n.astype(np.float32)
