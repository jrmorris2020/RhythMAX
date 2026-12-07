"""THE APPROACH: running through the night forest toward the castle (bars 12-15).
Parallax layers; the near trunks sweep past the centre exactly on each beat."""
import math
import numpy as np
import cv2
from core import *
from art import *
from castle_art import PALS, M_STONE, M_ROOF, M_METAL
from scene_castle import CastleScene, OX, OY, LW, LH, tree_branches

T0 = tbar(12)
SPEED = 170.0                      # near-layer px/s


class ForestRun:
    def __init__(self, castle_scene):
        self.cs = castle_scene
        a = castle_scene.a
        # distant castle silhouette: downscaled masks of the hero castle
        cm = a.gb_castle.mat > 0
        bm = a.gb_back.mat > 0
        sil = (cm | bm).astype(np.float32)
        ys, xs = np.nonzero(sil)
        sil = sil[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        k = 0.40
        small = cv2.resize(sil, (int(sil.shape[1] * k), int(sil.shape[0] * k)), interpolation=cv2.INTER_AREA) > 0.35
        self.far_castle = small
        wm = np.zeros_like(cm)
        for (m, sd, lv, fr) in a.wins:
            wm |= m
        wm = wm[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32)
        self.far_wins = cv2.resize(wm, (small.shape[1], small.shape[0]), interpolation=cv2.INTER_AREA) > 0.12
        rng = np.random.default_rng(8)
        # far ridge
        w_r = 1200
        ridge = np.zeros((140, w_r), np.uint8)
        x = 0.0
        while x < w_r:
            th = rng.uniform(8, 22)
            pts = [(x, 140), (x, 140 - th * 0.3), (x + th * 0.18, 140 - th), (x + th * 0.36, 140 - th * 0.3), (x + th * 0.36, 140)]
            cv2.fillPoly(ridge, [np.round(np.array(pts)).astype(np.int32)], 1)
            x += rng.uniform(3, 9)
        hill = (fbm(140, w_r, 60, 3, 3, tile_x=True) * 50 + 70).astype(np.float32)
        yy = np.arange(140)[:, None]
        ridge = ridge.astype(bool) | (yy > hill)
        self.ridge = ridge
        # mid forest band (tileable)
        w_m = 1080
        mid = np.zeros((220, w_m), np.uint8)
        x = 0.0
        while x < w_m:
            th = rng.uniform(50, 120)
            tw = th * rng.uniform(0.3, 0.4)
            ytop = 220 - th - rng.uniform(0, 30)
            tiers = int(rng.integers(5, 8))
            for t_ in range(tiers):
                u = t_ / tiers
                yt = ytop + th * 0.92 * u
                half = tw * (0.2 + 0.8 * (u + 1 / tiers)) * 0.5
                pts = [(x, yt), (x - half, yt + th / tiers * 1.8), (x - half * 0.35, yt + th / tiers * 1.45),
                       (x + half * 0.35, yt + th / tiers * 1.45), (x + half, yt + th / tiers * 1.8)]
                cv2.fillPoly(mid, [np.round(np.array(pts)).astype(np.int32)], 1)
            x += rng.uniform(14, 30)
        self.mid = mid.astype(bool)
        # near trunks: one per beat spacing, alternating dead trees and pines
        self.trunks = []
        S = SPEED * PA
        for k in range(-3, 40):
            w_t = rng.uniform(9, 18)
            kind = 'pine' if k % 4 == 2 else 'dead'
            self.trunks.append((k, w_t, kind, int(rng.integers(0, 10 ** 6))))
        self.spacing = S
        self._trunk_cache = {}
        # ground strip with grass, crosses and a low wall
        w_g = 1360
        g = np.zeros((80, w_g), np.uint8)
        g[40:, :] = 1
        for x in range(0, w_g, 2):
            hgt = int(rng.integers(2, 9))
            cv2.line(g, (x, 40), (x + int(rng.integers(-2, 3)), 40 - hgt), 1, 1)
        for k in range(10):
            x = int(rng.uniform(0, w_g - 20))
            kind = rng.integers(0, 3)
            if kind == 0:   # cross
                cv2.rectangle(g, (x, 12), (x + 2, 42), 1, -1)
                cv2.rectangle(g, (x - 5, 18), (x + 7, 20), 1, -1)
            elif kind == 1:  # tombstone
                cv2.ellipse(g, (x + 6, 26), (6, 6), 0, 180, 360, 1, -1)
                cv2.rectangle(g, (x, 26), (x + 12, 42), 1, -1)
            else:            # iron fence piece
                for j in range(5):
                    cv2.line(g, (x + j * 5, 42), (x + j * 5, 20), 1, 1)
                    cv2.line(g, (x + j * 5 - 1, 21), (x + j * 5 + 1, 21), 1, 1)
                cv2.line(g, (x, 28), (x + 20, 28), 1, 1)
        self.ground = g.astype(bool)
        self.mist_tex = fbm(60, 540, 20, 4, 77, tile_x=True)

    def trunk_sprite(self, k, w_t, kind, seed):
        key = (k, kind)
        if key in self._trunk_cache:
            return self._trunk_cache[key]
        rng = np.random.default_rng(seed)
        h = H + 40
        wid = int(w_t) + 70
        m = np.zeros((h, wid), np.uint8)
        cx = wid // 2
        if kind == 'pine':
            ww = int(w_t * 1.4)
            cv2.rectangle(m, (cx - ww // 2, 0), (cx + ww // 2, h), 1, -1)
            # flared roots
            cv2.fillPoly(m, [np.array([(cx - ww // 2 - 10, h), (cx - ww // 2, h - 40), (cx + ww // 2, h - 40), (cx + ww // 2 + 12, h)], np.int32)], 1)
            groove = np.zeros_like(m)
            for j in range(14):
                y = int(rng.uniform(0, h))
                groove[y:y + int(rng.integers(6, 18)), cx + int(rng.integers(-ww // 2 + 2, ww // 2 - 2))] = 1
            self._grooves = getattr(self, '_grooves', {})
            self._grooves[key] = groove.astype(bool)
        else:
            lines = []
            trunk = bezier((cx, h), (cx - 6, h * 0.6), (cx + 8, h * 0.3), (cx - 2, -10), n=40)
            for i in range(len(trunk) - 1):
                lines.append(([trunk[i], trunk[i + 1]], int(w_t * (0.6 + 0.4 * (i / len(trunk))))))
            for j in range(5):
                i = int(rng.uniform(5, 30))
                tree_branches(rng, trunk[i][0], trunk[i][1], -math.pi / 2 + rng.uniform(-1.2, 1.2), rng.uniform(20, 36), 3, 4, lines)
            for pts, th in lines:
                cv2.polylines(m, [np.round(np.asarray(pts)).astype(np.int32)], False, 1, max(1, th))
        mm = m.astype(bool)
        # moonlit rim on the right edge
        rim = mm & ~np.roll(mm, -1, axis=1)
        rim2 = mm & ~np.roll(mm, -2, axis=1) & ~rim
        res = (mm, rim, rim2, cx)
        self._trunk_cache[key] = res
        return res

    def render(self, cv, t, variant='night', speed_mul=1.0):
        cs = self.cs
        P = PALS[variant]
        u = t - T0
        dist = SPEED * u * speed_mul
        # sky + moon + clouds from the castle scene
        sky = cs.sky_img(variant)
        blit(cv.base, sky, None, -OX, -OY - 30)
        a = cs.a
        for (x, y, b, ph, big) in a.stars:
            X, Yy = int(x - OX - dist * 0.01) % W, int(y - OY)
            if 0 <= Yy < H:
                tw = 0.6 + 0.4 * math.sin(t * (1.5 + b * 2) + ph)
                cv.base[Yy, X] = P['sky'][int(np.clip(b * tw * 4.0 + 6, 0, 10))]
        mb, mm = a.moon_b, a.moon_m
        ramp = P['moon']
        midx = quant(mb, len(ramp), soften_thr(bayer_map(mb.shape[0], mb.shape[1], B4), 0.5))
        mx0, my0 = 150, 40
        blit(cv.base, ramp[midx], mm, mx0, my0)
        ge = np.zeros(mb.shape + (3,), np.float32)
        ge[mm] = P['moonglow'] * 0.10
        add_into(cv.emis, ge, mx0, my0)
        cs.draw_clouds(cv.base, t, variant, dist * 0.6, 0, layer=0, speed=5.0, y0=20, thr0=0.55, k_parallax=0.08)
        # distant castle on its hill
        fc = self.far_castle
        fx = int(120 - dist * 0.04)
        fy = 236 - fc.shape[0]
        col = P['sky'][2]
        blit(cv.base, np.broadcast_to(col, fc.shape + (3,)), fc, fx, fy)
        ys, xs = np.nonzero(self.far_wins & fc)
        for yv, xv in zip(ys, xs):
            X, Yy = fx + xv, fy + yv
            if 0 <= X < W and 0 <= Yy < H and hash01(xv, yv) < 0.5:
                cv.base[Yy, X] = P['win'][3]
                cv.emis[Yy, X] += P['glowcol'] * 0.12
        hx0, hx1 = fx + 4, fx + fc.shape[1] - 4
        pts = [(hx0 - 50, 330), (hx0 - 20, 300), (hx0 - 6, 262), (hx0 + 2, 238), (hx1 - 2, 238), (hx1 + 8, 258),
               (hx1 + 14, 280), (hx1 + 40, 306), (hx1 + 80, 330)]
        hill = poly_mask(H, W, pts)
        cv.base[hill] = col
        # moonlit rim on the right flank of the crag
        rim = hill & ~np.roll(hill, -1, axis=1)
        cv.base[rim & (np.arange(W)[None, :] > hx1 - 4)] = P['sky'][5]
        # far ridge
        rx = int(dist * 0.12)
        cols = (np.arange(W) + rx) % self.ridge.shape[1]
        r = self.ridge[:, cols]
        ry = 210
        reg = cv.base[ry:ry + 140]
        reg[r[:reg.shape[0]]] = P['sky'][4]
        # mist between ridge and mid forest
        self._mist(cv, t, P, dist * 0.25, y0=290, hgt=50, lvl_base=1)
        # mid forest
        mx = int(dist * 0.38)
        cols = (np.arange(W) + mx) % self.mid.shape[1]
        r = self.mid[:, cols]
        my = 250
        reg = cv.base[my:my + 220]
        reg[r[:reg.shape[0]]] = P['tree'][3]
        self._mist(cv, t, P, dist * 0.5, y0=390, hgt=50, lvl_base=0)
        # ground strip
        gx = int(dist * 1.0)
        cols = (np.arange(W) + gx) % self.ground.shape[1]
        g = self.ground[:, cols]
        gy = 400
        reg = cv.base[gy:gy + 80]
        reg[g[:reg.shape[0]]] = P['tree'][1]
        # near trunks (one sweeps the centre on every beat)
        S = self.spacing
        for (k, w_t, kind, seed) in self.trunks:
            xk = 135 + k * S - dist
            if xk < -60 or xk > W + 60:
                continue
            mm_, rim, rim2, cx0 = self.trunk_sprite(k, w_t, kind, seed)
            X = int(round(xk - cx0))
            blit(cv.base, np.broadcast_to(P['tree'][0], mm_.shape + (3,)), mm_, X, -20)
            blit(cv.base, np.broadcast_to(P['tree'][3], mm_.shape + (3,)), rim2, X, -20)
            blit(cv.base, np.broadcast_to(P['mist'][2], mm_.shape + (3,)), rim, X, -20)
            gr = getattr(self, '_grooves', {}).get((k, kind))
            if gr is not None:
                blit(cv.base, np.broadcast_to(P['tree'][2], mm_.shape + (3,)), gr, X, -20)

    def _mist(self, cv, t, P, off, y0, hgt, lvl_base):
        tex = self.mist_tex
        o = int(off + t * 8)
        cols = (np.arange(W) + o) % tex.shape[1]
        sub = tex[:hgt, cols]
        env = np.sin(np.linspace(0, math.pi, hgt))[:, None]
        a_ = np.clip((sub * env - 0.33) * 3.0, 0, 1)
        thr = bayer_map(hgt, W, B4, o % 4, 0)
        m = a_ > thr
        reg = cv.base[y0:y0 + hgt]
        reg[m[:reg.shape[0]]] = P['mist'][lvl_base + 1]
