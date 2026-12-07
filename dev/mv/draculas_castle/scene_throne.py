"""THE KEEP (bars 40-46): the empty throne silhouetted against a great window that frames
the moon. On the held chords the moon bleeds red, and the world turns upside down."""
import math
import numpy as np
import cv2
from core import *
from art import *
from scene_hall import PAL_NIGHT, PAL_BLOOD, tint_pal, FLAME, SKY_N, CLOUD_R

TW_, TH_ = W, 640


THRONE_MOON_R = 67   # round 3: the moon a little bigger (was 58)


class ThroneRoom:
    def __init__(self):
        self.build()

    def build(self):
        h, w = TH_, TW_
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        mat = np.full((h, w), 1, np.uint8)       # wall (crimson)
        alb = np.ones((h, w), np.float32) * 0.8
        nrm = np.zeros((h, w, 3), np.float32)
        nrm[..., 2] = 1
        # wall masonry-damask
        # dressed ashlar walls with real relief (crimson-plastered stone)
        ids, mort, tone = ashlar(h, w, 17, row_h=(9, 12), blk_w=(16, 28))
        hb = block_height(mort, 1.6, rough=0.3, seed=18)
        nrm[:] = normals_from_height(hb, 1.6)
        alb = (0.80 + 0.06 * tone + 0.05 * (fbm(h, w, 6, 3, 15) - 0.5)).astype(np.float32)
        alb[mort] *= 0.62
        crk = cracks(h, w, 40, 19, length=(4, 12))
        alb[crk & ~mort] *= 0.7
        # great window
        wx0, wx1, wsp, wsill = 50, 220, 170, 330
        outer = arch_mask(h, w, wx0 - 10, wx1 + 10, wsp, wsill + 10, r_scale=0.82)
        inner = arch_mask(h, w, wx0, wx1, wsp, wsill, r_scale=0.82)
        fr = outer & ~inner
        mat[fr] = 3
        alb[fr] = 0.9
        nrm[fr] = normals_from_height(bevel_height(fr, 3.5), 2.2)[fr]
        self.glass = inner.copy()
        tr = np.zeros((h, w), np.uint8)
        # tracery: 3 lancets + rose
        for x_ in (wx0 + 56, wx1 - 56):
            cv2.line(tr, (x_, 150), (x_, wsill), 1, 3)
        for (a0, a1) in [(wx0, wx0 + 56), (wx0 + 56, wx1 - 56), (wx1 - 56, wx1)]:
            pts = arch_pts(a0 + 2, a1 - 2, 190, 190, r_scale=0.9, n=24)[1:-1]
            cv2.polylines(tr, [np.round(np.array(pts)).astype(np.int32)], False, 1, 2)
        cv2.circle(tr, (135, 112), 34, 1, 2)
        for k in range(8):
            a = k * math.pi / 4
            cv2.circle(tr, (int(135 + math.cos(a) * 20), int(112 + math.sin(a) * 20)), 10, 1, 1)
        cv2.line(tr, (wx0, 262), (wx1, 262), 1, 2)
        tr = tr.astype(bool) & inner
        mat[tr] = 7
        alb[tr] = 0.95
        nrm[tr] = normals_from_height(bevel_height(tr, 1.2), 2.0)[tr]
        self.glass &= ~tr
        mat[self.glass] = 8
        # columns at the sides
        for (c0, c1) in [(14, 36), (234, 256)]:
            m = (xx >= c0) & (xx < c1) & (yy >= 40) & (yy < 430)
            mat[m] = 2
            nrm[m] = cyl_normals(h, w, c0, c1)[m]
            alb[m] = 0.85
            for (y0, y1) in [(30, 44), (426, 442)]:
                cm = (xx >= c0 - 5) & (xx < c1 + 5) & (yy >= y0) & (yy < y1)
                mat[cm] = 3
                alb[cm] = 0.9
                pr = np.zeros((h, w, 3), np.float32)
                pr[..., 0] = cyl_normals(h, w, c0 - 5, c1 + 5)[..., 0] * 0.8
                pr[..., 1] = np.sin((yy - y0) / (y1 - y0) * math.pi * 3) * 0.7
                pr[..., 2] = 0.6
                nrm[cm] = (pr / np.linalg.norm(pr, axis=2, keepdims=True))[cm]
        # dais + steps with a red carpet
        steps = [(60, 210, 380, 392), (48, 222, 392, 404), (36, 234, 404, 416), (24, 246, 416, 428), (0, 270, 428, 440)]
        for (x0, x1, y0, y1) in steps:
            top = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y0 + 3)
            front = (xx >= x0) & (xx < x1) & (yy >= y0 + 3) & (yy < y1)
            mat[top | front] = 2
            alb[top] = 0.95
            alb[front] = 0.7
            nrm[top] = (0, -0.85, 0.53)
            nrm[front] = (0, 0, 1)
        floor = yy >= 440
        mat[floor] = 9
        alb[floor] = (0.7 + 0.3 * ((((xx.astype(int)) // 22 + (yy.astype(int) - 440) // 14) % 2)))[floor]
        nrm[floor] = (0, -0.8, 0.6)
        carpet = (np.abs(xx + 0.5 - 135) < 22 + np.clip(yy - 380, 0, None) * 0.25) & (yy >= 372)
        mat[carpet] = 12
        alb[carpet] = 0.85
        cedge = carpet & ~((np.abs(xx + 0.5 - 135) < 19 + np.clip(yy - 380, 0, None) * 0.25))
        mat[cedge] = 3
        alb[cedge] = 0.8
        # curtains draped at the window sides
        self.curtain = np.zeros((h, w), bool)
        for side in (-1, 1):
            xs_ = 135 + side * 112
            pts = []
            for k in range(31):
                y = 20 + k * 14
                sw = 22 + 10 * math.sin(k * 0.7)
                inner_x = xs_ - side * (sw + (k * 1.2 if k < 18 else (30 - k) * 1.6))
                pts.append((inner_x, y))
            poly = [(135 + side * 140, 0), (135 + side * 70, 0)] + pts + [(135 + side * 140, 450)]
            cm = poly_mask(h, w, poly)
            mat[cm] = 12
            folds = 0.7 * np.sin((xx - xs_) * 0.55 + np.sin(yy * 0.02) * 2) + 0.3 * np.sin((xx - xs_) * 1.4 + yy * 0.01)
            nn = np.zeros((h, w, 3), np.float32)
            nn[..., 0] = folds * 0.75
            nn[..., 2] = 1
            nrm[cm] = (nn / np.linalg.norm(nn, axis=2, keepdims=True))[cm]
            alb[cm] = (0.46 + 0.20 * np.clip(folds, 0, 1) - 0.16 * np.clip(-folds, 0, 1))[cm]
            # gold fringe along the curtain's inner edge
            inner_e = cm & ~np.roll(cm, side, axis=1)
            fr = cv2.dilate(inner_e.astype(np.uint8), np.ones((1, 3), np.uint8)).astype(bool) & cm
            mat[fr] = 3
            alb[fr] = np.where((yy.astype(int) % 3) == 0, 0.6, 1.0)[fr]
            self.curtain |= cm
            # gold tie-back
            tb = (np.abs(yy - 300) < 3) & cm & (np.abs(xx - (xs_ - side * 30)) < 26)
            mat[tb] = 3
        self.mat, self.alb, self.nrm = mat, alb.astype(np.float32), nrm
        # throne (silhouette, backlit), drawn as its own layer
        tm = np.zeros((h, w), np.uint8)
        cx = 135
        back = [(cx - 26, 372), (cx - 26, 250), (cx - 20, 236), (cx - 12, 214), (cx - 6, 186), (cx, 170), (cx + 6, 186),
                (cx + 12, 214), (cx + 20, 236), (cx + 26, 250), (cx + 26, 372)]
        cv2.fillPoly(tm, [np.array(back, np.int32)], 1)
        cv2.rectangle(tm, (cx - 34, 320), (cx + 34, 330), 1, -1)       # seat
        cv2.rectangle(tm, (cx - 36, 300), (cx - 30, 372), 1, -1)       # arms
        cv2.rectangle(tm, (cx + 30, 300), (cx + 36, 372), 1, -1)
        for px in (cx - 33, cx + 33):
            cv2.fillPoly(tm, [np.array([(px - 3, 300), (px, 284), (px + 3, 300)], np.int32)], 1)
        for px in (cx - 26, cx + 26):
            cv2.fillPoly(tm, [np.array([(px - 3, 252), (px, 226), (px + 3, 252)], np.int32)], 1)
        cv2.line(tm, (cx, 170), (cx, 156), 1, 1)
        cv2.line(tm, (cx - 4, 161), (cx + 4, 161), 1, 1)
        self.throne = tm.astype(bool)
        velvet = np.zeros((h, w), np.uint8)
        cv2.fillPoly(velvet, [np.array([(cx - 16, 318), (cx - 16, 250), (cx - 10, 232), (cx, 220), (cx + 10, 232), (cx + 16, 250), (cx + 16, 318)], np.int32)], 1)
        self.velvet = velvet.astype(bool) & self.throne
        # lights: candelabras on the steps, moonlight from the window
        self.cands = [(30, 330), (240, 330), (52, 350), (218, 350)]
        self.maps = []
        zs = np.zeros((h, w), np.float32)
        for (lx, ly) in self.cands:
            dx = lx - (xx + 0.5)
            dy = ly - (yy + 0.5)
            dz = 40.0 - zs
            d = np.sqrt(dx * dx + dy * dy + dz * dz)
            ndl = np.clip((nrm[..., 0] * dx + nrm[..., 1] * dy + nrm[..., 2] * dz) / d, 0, 1)
            self.maps.append((ndl / (1 + (d / 60.0) ** 2)).astype(np.float32))
        # moonlight from the window: strong on the floor/steps and the curtain edges
        dx = 135 - (xx + 0.5)
        dy = 160 - (yy + 0.5)
        dz = -30.0
        d = np.sqrt(dx * dx + dy * dy + dz * dz)
        self.moon_map = (np.clip((nrm[..., 0] * dx + nrm[..., 1] * dy + nrm[..., 2] * dz) / d, 0, 1) / (1 + (d / 160.0) ** 2)).astype(np.float32)
        self.maps = np.stack(self.maps, 0)
        self.bayer = bayer_map(h, w, B4)
        b, m = moon_sprite(THRONE_MOON_R, seed=21)
        self.moon_b, self.moon_m = b, m
        self.cloud_tex = cv2.resize(fbm(200, 240, 18, 5, 66, tile_x=True), (720, 200), interpolation=cv2.INTER_CUBIC)

    def render(self, cv, t, cam_y, red=0.0, variant='night'):
        """red: 0..1 blood-moon transition"""
        P = PAL_NIGHT if variant == 'night' else PAL_BLOOD
        if 0 < red < 1 and variant == 'night':
            P = {k: (PAL_NIGHT[k] * (1 - red) + PAL_BLOOD[k] * red).astype(np.float32) for k in PAL_NIGHT}
        elif red >= 1:
            P = PAL_BLOOD
        cy = int(round(cam_y))
        cy = max(0, min(TH_ - H, cy))
        sl = slice(cy, cy + H)
        wts = [1.0 + 0.1 * fbm1(t * 6 + k * 3.3, k) for k in range(len(self.cands))]
        L = np.tensordot(np.asarray(wts, np.float32), self.maps[:, sl], axes=1)
        alb = self.alb[sl]
        mat = self.mat[sl]
        mm = self.moon_map[sl]
        v = alb * (0.05 + 1.2 * L + 1.4 * mm)
        v = 1 - np.exp(-2.1 * v)
        thr = soften_thr(self.bayer[sl], 0.5)
        img = np.zeros((H, W, 3), np.float32)
        for m_id, ramp in P.items():
            sel = mat == m_id
            if sel.any():
                img[sel] = ramp[quant(v, len(ramp), thr)[sel]]
        # sky + the moon (bleeding red with `red`)
        glass = self.glass[sl]
        sky = SKY_N * (1 - red) + tint_pal(SKY_N, (1.9, 0.3, 0.5), 0.9, 1.25) * red
        yy = np.arange(H)[:, None].astype(np.float32) + cy
        sv = np.clip(0.15 + (yy / 400.0) * 0.5 + 0 * np.arange(W)[None, :], 0, 1)
        dxm = np.arange(W)[None, :] - 135.0
        dym = yy - 150.0
        sv = np.clip(sv + 0.45 * np.exp(-np.clip(np.sqrt(dxm ** 2 + dym ** 2) - THRONE_MOON_R, 0, None) / 40.0), 0, 1)
        sk = sky[quant(sv, len(sky), self.bayer[sl])]
        co = int(t * 14)
        ct = self.cloud_tex[:, (np.arange(W) + co) % self.cloud_tex.shape[1]]
        cl = np.zeros((H, W), bool)
        y0c = 190 - cy
        if -200 < y0c < H:
            a0, a1 = max(0, y0c), min(H, y0c + 200)
            cl[a0:a1] = ct[a0 - y0c:a1 - y0c] > 0.6
        mb, mmask = self.moon_b, self.moon_m
        mr = pal('#6a6e8a', '#9a9cb0', '#c2c0c6', '#dedad0', '#f0ead8', '#fcf8ec')
        mrr = pal('#3a060a', '#6a0e12', '#9a1a18', '#c42c1e', '#e24a26', '#f8783a')
        mramp = mr * (1 - red) + mrr * red
        mi = quant(mb, len(mramp), soften_thr(bayer_map(mb.shape[0], mb.shape[1], B4), 0.5))
        moon_img = np.zeros((H, W, 3), np.float32)
        moon_m = np.zeros((H, W), bool)
        blit(moon_img, mramp[mi], mmask, 135 - mb.shape[1] // 2, 150 - cy - mb.shape[0] // 2)
        blit(moon_m, mmask, mmask, 135 - mb.shape[1] // 2, 150 - cy - mb.shape[0] // 2)
        sk[moon_m] = moon_img[moon_m]
        cr = CLOUD_R * (1 - red) + tint_pal(CLOUD_R, (1.8, 0.4, 0.6), 0.85, 1.2) * red
        cvv = np.clip(0.3 + 0.5 * np.exp(-np.clip(np.sqrt(dxm ** 2 + dym ** 2) - THRONE_MOON_R, 0, None) / 30.0), 0, 1)
        sk[cl] = cr[quant(cvv, len(cr), self.bayer[sl])][cl]
        img[glass] = sk[glass]
        glow = np.array([0.5, 0.55, 0.8], np.float32) * (1 - red) + np.array([1.0, 0.15, 0.1], np.float32) * red
        cv.emis[glass & moon_m] += glow * 0.08
        # throne silhouette with moonlit rim
        th = self.throne[sl]
        dark = P[11][1] if 11 in P else np.array([0.02, 0.01, 0.02], np.float32)
        img[th] = dark
        rim = th & ~np.roll(th, 1, axis=0)
        img[rim] = P[3][4]
        rim2 = th & ~np.roll(th, 1, axis=1)
        img[rim2] = P[3][2]
        rim3 = th & ~np.roll(th, -1, axis=1)
        img[rim3] = P[3][2]
        vel = self.velvet[sl] & ~rim
        img[vel] = P[12][1]
        # candle flames on the candelabras
        fl = FLAME * (1 - red) + tint_pal(FLAME, (0.9, 0.4, 2.0), 0.7, 1.15) * red
        gcol = np.array([1.0, 0.6, 0.25], np.float32) * (1 - red) + np.array([0.7, 0.2, 1.0], np.float32) * red
        for k, (lx, ly) in enumerate(self.cands):
            Y = ly - cy
            # stand
            for yv in range(Y, min(H, Y + 110)):
                if 0 <= yv < H:
                    img[yv, lx] = P[7][3]
            for dxc in (-6, 0, 6):
                X = lx + dxc
                yb = Y - (3 if dxc == 0 else 0)
                for yv in range(yb, yb + 6):
                    if 0 <= yv < H:
                        img[yv, X] = np.array([0.85, 0.78, 0.66], np.float32)
                for (dx, dy, lev) in flame_pixels(6.5 * (1 + 0.15 * fbm1(t * 7 + k + dxc, k)), 3, 0.7 * fbm1(t * 3 + k + dxc, k + 1), t):
                    Xf, Yf = X + dx, yb + dy
                    if 0 <= Xf < W and 0 <= Yf < H:
                        img[Yf, Xf] = fl[2 + lev]
                        cv.emis[Yf, Xf] += gcol * (0.25, 0.45, 0.7)[lev] * (1 + red * 0.6)
        cv.base[:] = img
