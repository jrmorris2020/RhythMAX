"""THE APPROACH v4 (bars 12-15): the round-2 forest run (the castle on its crag above the hills,
near trunks whipping past once per beat), with the crag's foot planted in the hill and the moon's
glow kept off the far castle's silhouette. FIX=False reproduces the round-2 frames exactly."""
import os
import math
import numpy as np
import cv2
from core import *
from art import *
from scene_forest import ForestRun
from castle2 import PALS2, M_ROCK

T0 = tbar(12)
SPEED = 520.0
FIX = True
CUT = 600
# the round-2 hill's top edge (rows below the castle's top-left anchor fy), columns fx-100 .. fx+300
HILL = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hill_profile_v2.npy'))


class ForestRun4(ForestRun):
    def __init__(self, castle2, castle_scene_v1):
        super().__init__(castle_scene_v1)
        self.c2 = castle2
        gbf, gbb = castle2.gb_front, castle2.gb_back
        sil = ((gbf.mat > 0) | (gbb.mat > 0))
        sil[CUT:] = False
        ys, xs = np.nonzero(sil)
        sil = sil[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32)
        k = 0.34
        small = cv2.resize(sil, (int(sil.shape[1] * k), int(sil.shape[0] * k)), interpolation=cv2.INTER_AREA) > 0.4
        if FIX:
            # no sky showing through the far castle: fill every pocket the silhouette encloses
            inv = (~small).astype(np.uint8)
            ffm = np.zeros((inv.shape[0] + 2, inv.shape[1] + 2), np.uint8)
            for x0 in range(inv.shape[1]):
                if inv[0, x0] == 1:
                    cv2.floodFill(inv, ffm, (x0, 0), 2)
            for y0 in range(inv.shape[0]):
                for x0 in (0, inv.shape[1] - 1):
                    if inv[y0, x0] == 1:
                        cv2.floodFill(inv, ffm, (x0, y0), 2)
            for x0 in range(inv.shape[1]):
                if inv[-1, x0] == 1:
                    cv2.floodFill(inv, ffm, (x0, inv.shape[0] - 1), 2)
            small = small | (inv == 1)
        self.far2 = small
        wm = np.zeros_like(gbf.mat, dtype=bool)
        for (m, sd, lv, kind, isf) in castle2.wins:
            wm |= m if m.shape == wm.shape else False
        wm = wm[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32)
        self.far2_wins = cv2.resize(wm, (small.shape[1], small.shape[0]), interpolation=cv2.INTER_AREA) > 0.1
        self.spacing = SPEED * PA

    def render(self, cv, t, variant='night', speed_mul=1.0):
        cs = self.cs
        P2 = PALS2['night']
        from castle_art import PALS
        P = PALS['night']
        u = t - T0
        dist = SPEED * u * speed_mul
        # running gait: two footfalls per beat
        bob = int(round(1.5 * abs(math.sin(math.pi * 2 * beat(t)))))
        sky = cs.sky_img('night')
        blit(cv.base, sky, None, -16, -24 - 30)
        a = cs.a
        for (x, y, b, ph, big) in a.stars:
            X_, Y_ = int(x - 16 - dist * 0.004) % W, int(y - 24)
            if 0 <= Y_ < H:
                tw = 0.6 + 0.4 * math.sin(t * (1.5 + b * 2) + ph)
                cv.base[Y_, X_] = P['sky'][int(np.clip(b * tw * 4.0 + 6, 0, 10))]
        mb, mm = self.c2.moon_b, self.c2.moon_m
        ramp = P2['moon']
        mi = quant(mb, len(ramp), soften_thr(bayer_map(mb.shape[0], mb.shape[1], B4), 0.5))
        mx0, my0 = getattr(self, 'moon_xy', (128, 26))
        blit(cv.base, ramp[mi], mm, mx0, my0)
        ge = np.zeros(mb.shape + (3,), np.float32)
        ge[mm] = P2['moonglow'] * 0.11
        moon_em = np.zeros((H, W, 3), np.float32)
        add_into(moon_em, ge, mx0, my0)
        cs.draw_clouds(cv.base, t, 'night', dist * 0.2, 0, layer=0, speed=14.0, y0=16, thr0=0.55, k_parallax=0.08)
        # the castle on its crag, standing on the far hills (grounded)
        fc = self.far2
        fx = int(84 - dist * 0.02)
        fy = 34 + bob // 2
        col = P2['sky'][1]
        blit(cv.base, np.broadcast_to(col, fc.shape + (3,)), fc, fx, fy)
        rim = fc & ~np.roll(fc, -1, axis=1)
        blit(cv.base, np.broadcast_to(P2['sky'][5], fc.shape + (3,)), rim, fx, fy)
        ys, xs = np.nonzero(self.far2_wins & fc)
        for yv, xv in zip(ys, xs):
            X_, Y_ = fx + xv, fy + yv
            if 0 <= X_ < W and 0 <= Y_ < H and hash01(xv, yv) < 0.6:
                cv.base[Y_, X_] = P2['win'][4]
                cv.emis[Y_, X_] += P2['glowcol'] * 0.14
        # the hill the crag rises from (round-2 outline)
        xr = np.arange(W) - fx
        top = HILL[np.clip(xr + 100, 0, len(HILL) - 1)] + fy
        sil_scr = np.zeros((H, W), bool)
        blit(sil_scr, fc, fc, fx, fy)
        if FIX:
            # plant the crag: under its foot the hill rises to swallow the crag's base, easing back
            # down to the old outline on either side (no sky between crag and hill)
            foot = np.zeros(W, bool)
            fcols = np.nonzero(fc[-5:].any(axis=0))[0]
            xs_ = fx + fcols
            ok = (xs_ >= 0) & (xs_ < W)
            foot[xs_[ok]] = True
            bot = fy + fc.shape[0] - 1
            want = np.full(W, 1e9)
            fx_idx = np.nonzero(foot)[0]
            if len(fx_idx):
                xx_ = np.arange(W)
                dl = np.min(np.abs(xx_[:, None] - fx_idx[None, :]), axis=1)
                want = (bot - 3) + 1.2 * dl
            top = np.minimum(top, np.round(want)).astype(np.int32)
        yy_ = np.arange(H)[:, None]
        hill = (yy_ >= top[None, :]) & (yy_ <= 340)
        cv.base[hill] = col
        if FIX:
            cv.emis += moon_em * (~(sil_scr | hill))[..., None]
        else:
            cv.emis += moon_em
        hr = hill & ~np.roll(hill, 1, axis=0) & (np.arange(W)[None, :] > fx + fc.shape[1] * 0.4)
        if FIX:
            # no light seam across the crag's foot
            hr &= ~sil_scr & ~np.roll(sil_scr, 1, axis=0)
        cv.base[hr] = P2['sky'][4]
        # far ridge
        rx = int(dist * 0.10)
        cols = (np.arange(W) + rx) % self.ridge.shape[1]
        r = self.ridge[:, cols]
        ry = 226 + bob
        reg = cv.base[ry:ry + 140]
        reg[r[:reg.shape[0]]] = P['sky'][4]
        self._mist(cv, t, P, dist * 0.2, y0=300 + bob, hgt=50, lvl_base=1)
        # mid forest
        mx = int(dist * 0.42)
        cols = (np.arange(W) + mx) % self.mid.shape[1]
        r = self.mid[:, cols]
        my = 252 + bob
        reg = cv.base[my:my + 220]
        reg[r[:reg.shape[0]]] = P['tree'][3]
        self._mist(cv, t, P, dist * 0.6, y0=392 + bob, hgt=50, lvl_base=0)
        # ground with graves
        gx = int(dist * 1.0)
        cols = (np.arange(W) + gx) % self.ground.shape[1]
        g = self.ground[:, cols]
        gy = 402 + bob
        reg = cv.base[gy:gy + 80]
        reg[g[:reg.shape[0]]] = P['tree'][1]
        # mid trunks (parallax 0.6, twice per beat)
        S = self.spacing
        for (k, w_t, kind, seed) in self.trunks:
            xk = 135 + (k + 0.5) * S * 0.6 * 0.5 - dist * 0.6
            if -60 < xk < W + 60 and k % 2 == 0:
                mm_, rim_, rim2, cx0 = self.trunk_sprite(k + 100, w_t * 0.6, 'dead', seed + 7)
                X_ = int(round(xk - cx0))
                blit(cv.base, np.broadcast_to(P['tree'][2], mm_.shape + (3,)), mm_, X_, -40 + bob)
        # near trunks: one whips past the centre on every beat
        for (k, w_t, kind, seed) in self.trunks:
            xk = 135 + k * S - dist
            if xk < -80 or xk > W + 80:
                continue
            mm_, rim_, rim2, cx0 = self.trunk_sprite(k, w_t * 1.3, kind, seed)
            X_ = int(round(xk - cx0))
            blit(cv.base, np.broadcast_to(P['tree'][0], mm_.shape + (3,)), mm_, X_, -20 + bob)
            blit(cv.base, np.broadcast_to(P['tree'][3], mm_.shape + (3,)), rim2, X_, -20 + bob)
            blit(cv.base, np.broadcast_to(P['mist'][2], mm_.shape + (3,)), rim_, X_, -20 + bob)
            gr = getattr(self, '_grooves', {}).get((k, kind))
            if gr is not None:
                blit(cv.base, np.broadcast_to(P['tree'][2], mm_.shape + (3,)), gr, X_, -20 + bob)
