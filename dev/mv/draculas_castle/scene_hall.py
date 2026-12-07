"""THE GREAT HALL (bars 16-23): a long crimson gallery seen from the side, as in SotN.
Tall lancet windows open on a racing moonlit sky; marble columns with gilded capitals,
candle sconces, banners, chandeliers, moonbeams across a checkered marble floor.
Deferred lighting on a world-sized G-buffer, quantised to per-material ramps."""
import math
import numpy as np
import cv2
from core import *
from art import *

HW = 1000          # world width
YF = 404           # floor line
BAY = 160          # bay width
WIN_W = 46

MAT = dict(none=0, wall=1, column=2, gold=3, wood=4, ceil=5, banner=6, iron=7, glass=8, fl_d=9, fl_l=10, dark=11, curtain=12)

PAL_NIGHT = {
    1: pal('#14040a', '#1f060e', '#2c0912', '#3c0d17', '#50121c', '#661822', '#7e2028', '#982c2e', '#b43c36', '#d0563e'),
    2: pal('#100c1a', '#1a1528', '#252036', '#322b46', '#413958', '#544a6c', '#6a6082', '#847a9a', '#a29ab4', '#c4bed2'),
    3: pal('#1e1006', '#38200a', '#5a360e', '#7e5214', '#a2701c', '#c4922a', '#e0b648', '#f6dc84', '#fff6c8'),
    4: pal('#0e0604', '#1a0c08', '#28140c', '#3a1e10', '#4e2a16', '#663a1e', '#805024'),
    5: pal('#060208', '#0c040c', '#140712', '#1c0a18', '#260e20', '#321428'),
    6: pal('#10030f', '#1a0518', '#260822', '#340b2e', '#460f3c', '#5c144a', '#761c58', '#922866'),
    7: pal('#050408', '#0c0b10', '#16141c', '#24222c', '#3a3844', '#585664'),
    9: pal('#06050a', '#0c0a14', '#14101e', '#1c162a', '#261e38', '#322848'),
    10: pal('#221c30', '#302840', '#423852', '#584e68', '#72687e', '#908698', '#b0a8b8'),
    11: pal('#040205', '#070308', '#0a040b'),
    12: pal('#14020a', '#22040e', '#340814', '#4a0c1a', '#641220', '#821a26', '#a22a2e'),
}
FLAME = pal('#7a2a08', '#d0661c', '#ffa33c', '#ffd27a', '#fff6d8')
SKY_N = pal('#04040e', '#070a1c', '#0c1028', '#121836', '#1a2246', '#242e58', '#303c6c', '#424f82', '#5a689a', '#7a88b4')
MOON_R = pal('#6a6e8a', '#9a9cb0', '#c2c0c6', '#dedad0', '#f0ead8', '#fcf8ec')
CLOUD_R = pal('#0c1028', '#141a36', '#1e2646', '#2a3458', '#3c4870', '#56648c', '#7a88aa', '#a8b4d0')


def tint_pal(p, tint, amt=0.85, gain=1.0):
    lum = (p @ np.array([0.30, 0.55, 0.15], np.float32))[:, None]
    t = np.asarray(tint, np.float32)[None, :]
    return np.clip(p * (1 - amt) + lum * t * amt * gain, 0, 1).astype(np.float32)


def blood_pals(P):
    Q = {}
    for k, v in P.items():
        if k in (1, 12):
            Q[k] = tint_pal(v, (2.1, 0.30, 0.55), 0.9, 1.25)
        elif k in (2, 10):
            Q[k] = tint_pal(v, (1.25, 0.55, 1.35), 0.85, 1.1)
        elif k == 3:
            Q[k] = tint_pal(v, (1.6, 0.7, 0.9), 0.75, 1.05)
        else:
            Q[k] = tint_pal(v, (1.6, 0.5, 0.9), 0.8, 1.0)
    return Q


PAL_BLOOD = blood_pals(PAL_NIGHT)


class Hall:
    def __init__(self):
        self.build()

    def build(self):
        h, w = H, HW
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        self.yy, self.xx = yy, xx
        mat = np.full((h, w), MAT['wall'], np.uint8)
        alb = np.ones((h, w), np.float32)
        nrm = np.zeros((h, w, 3), np.float32)
        nrm[..., 2] = 1
        zs = np.zeros((h, w), np.float32)
        # damask on the wall
        tile = np.zeros((16, 12), np.float32)
        for (y, x) in [(1, 6), (2, 5), (2, 7), (3, 4), (3, 8), (4, 5), (4, 7), (5, 6), (6, 6), (8, 2), (8, 10), (9, 1), (9, 11),
                       (10, 2), (10, 10), (12, 6), (13, 5), (13, 7), (14, 6)]:
            tile[y, x] = 1
        dam = np.tile(tile, (h // 16 + 1, w // 12 + 1))[:h, :w]
        self.dam = (dam > 0)
        stripe = ((xx.astype(int) % 12) == 0) | ((xx.astype(int) % 12) == 6)
        alb = 0.78 + 0.17 * dam - 0.07 * stripe + 0.08 * (fbm(h, w, 7, 4, 5) - 0.5)
        # ceiling vault
        ceil = yy < 64
        mat[ceil] = MAT['ceil']
        alb[ceil] = 0.8 + 0.2 * fbm(h, w, 5, 2, 6)[ceil]
        cols = [20 + k * BAY for k in range(-1, HW // BAY + 2)]
        wins = [100 + k * BAY for k in range(0, HW // BAY + 1)]
        self.cols, self.wins = cols, wins
        # vault ribs: pointed arches between column tops
        ribs = np.zeros((h, w), np.uint8)
        for c in cols:
            pts = arch_pts(c, c + BAY, 70, 70, r_scale=0.75, n=40)[1:-1]
            p = np.round(np.array(pts)).astype(np.int32)
            p[:, 1] -= 4
            cv2.polylines(ribs, [p], False, 1, 3)
        ribs = ribs.astype(bool) & (yy < 72)
        mat[ribs] = MAT['gold']
        alb[ribs] = 0.42
        nrm[ribs] = normals_from_height(bevel_height(ribs, 1.4), 2.0)[ribs]
        # cornice band under the vault
        corn = (yy >= 64) & (yy < 72)
        mat[corn] = MAT['gold']
        prof = np.zeros((h, w, 3), np.float32)
        prof[..., 1] = np.sin((yy - 64) / 8 * math.pi * 2) * 0.8
        prof[..., 2] = 0.6
        prof /= np.linalg.norm(prof, axis=2, keepdims=True)
        nrm[corn] = prof[corn]
        alb[corn] = np.where(((xx.astype(int)) % 6 < 2) & (yy >= 68), 0.55, 0.9)[corn]
        # windows: lancet with mullion & quatrefoil, deep reveals, gold frame
        self.glass = np.zeros((h, w), bool)
        for wx in wins:
            x0, x1 = wx - WIN_W // 2, wx + WIN_W // 2
            outer = arch_mask(h, w, x0 - 6, x1 + 6, 150, 340, r_scale=0.9)
            inner = arch_mask(h, w, x0, x1, 150, 332, r_scale=0.9)
            frame = outer & ~inner
            mat[frame] = MAT['gold']
            alb[frame] = 0.85
            nrm[frame] = normals_from_height(bevel_height(frame, 2.0), 2.2)[frame]
            # reveal (inner thickness)
            rev = inner & (dist_inside(inner) <= 4)
            mat[rev] = MAT['column']
            nr = np.zeros((h, w, 3), np.float32)
            nr[..., 0] = np.where(xx < wx, 0.8, -0.8)
            nr[..., 1] = np.where(yy < 150, 0.4, 0.0)
            nr[..., 2] = 0.5
            nrm[rev] = (nr / np.linalg.norm(nr, axis=2, keepdims=True))[rev]
            alb[rev] = 0.7
            gl = inner & ~rev
            self.glass |= gl
            mat[gl] = MAT['glass']
            # mullion + transom + tracery
            tr = np.zeros((h, w), np.uint8)
            cv2.line(tr, (wx, 120), (wx, 332), 1, 2)
            cv2.line(tr, (x0, 236), (x1, 236), 1, 1)
            cv2.circle(tr, (wx, 128), 9, 1, 1)
            for (dx, dy) in [(0, -4), (0, 4), (-4, 0), (4, 0)]:
                cv2.circle(tr, (wx + dx, 128 + dy), 4, 1, 1)
            for x_ in (x0 + 11, x1 - 11):
                pts = arch_pts(x_ - 11, x_ + 11, 158, 158, r_scale=0.9, n=20)[1:-1]
                cv2.polylines(tr, [np.round(np.array(pts)).astype(np.int32)], False, 1, 1)
            # leaded diamond lattice
            lat = ((((xx - x0) + (yy - 150)) % 8) < 1) | ((((xx - x0) - (yy - 150)) % 8) < 1)
            tr = tr.astype(bool) & inner
            mat[tr] = MAT['iron']
            alb[tr] = 0.9
            self.glass &= ~tr
            self.lattice = getattr(self, 'lattice', np.zeros((h, w), bool)) | (lat & gl & ~tr)
            # sill
            sill = (yy >= 332) & (yy < 340) & (xx >= x0 - 8) & (xx < x1 + 8)
            mat[sill] = MAT['gold']
            alb[sill] = 0.9
            nrm[sill] = np.array([0, -0.7, 0.7], np.float32)
        # side panels framed in gold between windows and columns
        for wx in wins:
            for side in (-1, 1):
                px0 = wx + side * (WIN_W // 2 + 14) - (0 if side > 0 else 30)
                pm = (xx >= px0) & (xx < px0 + 30) & (yy >= 100) & (yy < 360)
                fr = pm & ~((xx >= px0 + 2) & (xx < px0 + 28) & (yy >= 102) & (yy < 358))
                mat[fr] = MAT['gold']
                alb[fr] = 0.85
                nrm[fr] = normals_from_height(bevel_height(fr, 1.0), 2.5)[fr]
                field = pm & ~fr
                hgt = -bevel_height(field, 4.0)
                nn = normals_from_height(hgt.astype(np.float32), 2.0)
                nrm[field] = nn[field]
                alb[field] *= 0.92
        # columns (engaged, marble with veins)
        veins = fbm(h, w, 10, 4, 9)
        for c in cols:
            x0, x1 = c - 9, c + 9
            sh = (xx >= x0) & (xx < x1) & (yy >= 84) & (yy < 366)
            mat[sh] = MAT['column']
            v = np.abs(np.sin(veins * 22 + xx * 0.05))
            alb[sh] = (0.82 + 0.12 * (v < 0.15) - 0.08 * (v > 0.9))[sh]
            nrm[sh] = cyl_normals(h, w, x0, x1)[sh]
            zs[sh] = 10
            for (y0, y1, ext) in [(70, 84, 5), (366, 382, 5)]:
                m = (xx >= x0 - ext) & (xx < x1 + ext) & (yy >= y0) & (yy < y1)
                mat[m] = MAT['gold']
                pr = np.zeros((h, w, 3), np.float32)
                cn = cyl_normals(h, w, x0 - ext, x1 + ext)
                pr[..., 0] = cn[..., 0] * 0.8
                pr[..., 1] = np.sin((yy - y0) / (y1 - y0) * math.pi * 3) * 0.7
                pr[..., 2] = 0.6
                pr /= np.linalg.norm(pr, axis=2, keepdims=True)
                nrm[m] = pr[m]
                alb[m] = np.where((((xx - x0).astype(int)) % 4 == 0) & (yy < 80), 0.6, 0.92)[m]
                zs[m] = 12
            # sconce bracket
            br = np.zeros((h, w), np.uint8)
            cv2.line(br, (c, 250), (c, 238), 1, 2)
            cv2.ellipse(br, (c, 238), (5, 2), 0, 0, 360, 1, -1)
            cv2.ellipse(br, (c, 252), (3, 3), 0, 0, 360, 1, -1)
            br = br.astype(bool)
            mat[br] = MAT['gold']
            nrm[br] = normals_from_height(bevel_height(br, 1.2), 2.5)[br]
            alb[br] = 0.95
            zs[br] = 16
        # banners on alternate bays
        self.banners = []
        for k, wx in enumerate(wins):
            if k % 2:
                continue
            bx = wx + WIN_W // 2 + 30
            bw_ = 20
            if bx + 20 >= HW:
                continue
            pts = [(bx - bw_ / 2, 96), (bx + bw_ / 2, 96), (bx + bw_ / 2, 290), (bx, 280), (bx - bw_ / 2, 290)]
            bm = poly_mask(h, w, pts)
            mat[bm] = MAT['banner']
            folds = np.sin((xx - bx) / bw_ * math.pi * 3)
            nb = np.zeros((h, w, 3), np.float32)
            nb[..., 0] = folds * 0.45
            nb[..., 2] = 1
            nb /= np.linalg.norm(nb, axis=2, keepdims=True)
            nrm[bm] = nb[bm]
            alb[bm] = 0.9
            zs[bm] = 6
            border = bm & (dist_inside(bm) <= 2)
            mat[border] = MAT['gold']
            alb[border] = 0.8
            # emblem: a gold bat
            em, (ax, ay) = bat_mask(14, 0.25)
            ey, ex = int(150 - ay), int(bx - ax)
            emw = np.zeros((h, w), bool)
            emw[ey:ey + em.shape[0], ex:ex + em.shape[1]] = em
            mat[emw] = MAT['gold']
            alb[emw] = 1.0
            # cross bar & rod
            rod = (yy >= 92) & (yy < 95) & (xx >= bx - bw_ / 2 - 3) & (xx < bx + bw_ / 2 + 3)
            mat[rod] = MAT['gold']
            alb[rod] = 0.9
            nrm[rod] = np.array([0, -0.6, 0.8], np.float32)
            self.banners.append(bx)
        # wainscot
        wain = (yy >= 366) & (yy < YF)
        sel = wain & (mat == MAT['wall'])
        mat[sel] = MAT['wood']
        grain = fbm(h, w, 2, 2, 31)
        alb[sel] = (0.8 + 0.1 * (grain - 0.5))[sel]
        for px0 in range(0, w, 40):
            pnl = (xx >= px0 + 3) & (xx < px0 + 37) & (yy >= 371) & (yy < YF - 5)
            ph = bevel_height(pnl, 3.0)
            pn = normals_from_height(ph.astype(np.float32), 2.0)
            nrm[pnl & sel] = pn[pnl & sel]
            alb[pnl & sel] *= 1.08
        trim = ((yy >= 364) & (yy < 368)) | ((yy >= YF - 3) & (yy < YF))
        mat[trim & (mat != MAT['column'])] = MAT['gold']
        nrm[trim] = np.array([0, -0.5, 0.86], np.float32)
        self.mat, self.alb, self.nrm, self.zs = mat, alb.astype(np.float32), nrm, zs
        # lights: a sconce candle on every column, chandeliers in the middle of every other bay
        self.lights = []
        for c in cols:
            self.lights.append((c, 232, 26.0, 1.0, 'sconce', c * 7 + 1))
        self.chand = [wx for k, wx in enumerate(wins) if k % 2 == 1]
        for cxh in self.chand:
            for dx in (-12, -6, 0, 6, 12):
                pass
            self.lights.append((cxh, 140, 80.0, 1.6, 'chand', int(cxh)))
        self.maps = []
        for (lx, ly, lz, inten, kind, seed) in self.lights:
            dx = lx - (xx + 0.5)
            dy = ly - (yy + 0.5)
            dz = lz - zs
            d = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-3
            ndl = np.clip((nrm[..., 0] * dx + nrm[..., 1] * dy + nrm[..., 2] * dz) / d, 0, 1)
            ndl = (ndl + 0.2) / 1.2
            rad = 38.0 if kind == 'sconce' else 70.0
            att = 1 / (1 + (d / rad) ** 2) * np.clip(1.3 - d / (rad * 4.0), 0, 1)
            self.maps.append((ndl * att * inten).astype(np.float32))
        self.maps = np.stack(self.maps, 0)
        self.bayer = bayer_map(h, w, B4)
        self.vgrad = (0.55 + 0.45 * np.clip(np.sin(np.clip((yy - 40) / 360.0, 0, 1) * math.pi), 0, 1) ** 0.7)[:, :W].astype(np.float32)
        # sky behind the windows
        sh_, sw_ = H, 700
        syy = np.mgrid[0:sh_, 0:sw_][0].astype(np.float32)
        self.sky_v = np.clip(0.1 + syy / sh_ * 0.6, 0, 1)
        self.cloud_tex = cv2.resize(fbm(200, 240, 16, 5, 44, tile_x=True), (720, 200), interpolation=cv2.INTER_CUBIC)
        b, m = moon_sprite(25, seed=4)   # round 3: a little bigger (was 22), same centre
        self.moon_b, self.moon_m = b, m
        rng = np.random.default_rng(2)
        self.motes = rng.random((120, 4)).astype(np.float32)

    def floor(self, img, cam_x, P, beam_floor=None):
        """checkered marble floor in true perspective, with window reflections"""
        hh = H - YF
        ys = np.arange(YF, H)[:, None].astype(np.float32) + 0.5
        xs = np.arange(W)[None, :].astype(np.float32) + 0.5
        z = 164.0 / (ys - 240.0)
        X = (xs - W / 2) * z + cam_x + W / 2
        u = X / 26.0
        v = (1.0 / z - 1.0) * 11.0
        checker = ((np.floor(u) + np.floor(v)) % 2).astype(int)
        fu = u - np.floor(u)
        fv = v - np.floor(v)
        ju = (np.minimum(fu, 1 - fu) * 26.0 / z) < 0.6
        jv = (np.minimum(fv, 1 - fv)) < 0.03
        depth = np.clip(1.0 - (ys - YF) / hh * 0.6, 0.35, 1)
        # reflections of the windows (mirror image straight below each window)
        refl = np.zeros((hh, W), np.float32)
        for wx in self.wins:
            sx = wx - cam_x
            refl += np.exp(-((xs - sx) / 10.0) ** 2) * np.clip(1 - (ys - YF) / 60.0, 0, 1)
        dark, light = P[9], P[10]
        thr = soften_thr(bayer_map(hh, W, B4, int(cam_x) % 4, 0), 0.7)
        lv_l = quant(np.clip(0.42 * depth + 0.35 * refl, 0, 1), len(light), thr)
        lv_d = quant(np.clip(0.38 * depth + 0.5 * refl, 0, 1), len(dark), thr)
        out = np.where(checker[..., None] == 1, light[lv_l], dark[lv_d])
        out[ju | jv] = dark[0]
        img[YF:] = out

    def render(self, cv, t, cam_x, variant='night', flip=False, sky_speed=60.0):
        P = PAL_NIGHT if variant == 'night' else PAL_BLOOD
        cx = int(round(cam_x))
        cx = max(0, min(HW - W, cx))
        sl = slice(cx, cx + W)
        # lights with flicker
        wts = []
        for (lx, ly, lz, inten, kind, seed) in self.lights:
            wts.append(1.0 + 0.08 * fbm1(t * 6 + seed * 0.1, seed % 97) + 0.04 * math.sin(t * 17 + seed))
        L = np.tensordot(np.asarray(wts, np.float32), self.maps[:, :, sl], axes=1)
        alb = self.alb[:, sl]
        mat = self.mat[:, sl]
        vg = self.vgrad
        v = alb * (0.045 + 1.35 * L) * vg
        v = 1.0 - np.exp(-2.0 * v)
        thr = soften_thr(self.bayer[:, sl], 0.5)
        img = np.zeros((H, W, 3), np.float32)
        dam = self.dam[:, sl]
        for m_id, ramp in P.items():
            if m_id in (9, 10):
                continue
            sel = mat == m_id
            if not sel.any():
                continue
            idx = quant(v, len(ramp), thr)
            if m_id == MAT['wall']:
                idx = np.where(dam, np.maximum(0, idx - 1), idx)
            img[sel] = ramp[idx[sel]]
        # sky through the windows (slow parallax) with fast clouds
        glass = self.glass[:, sl]
        sky_ramp = SKY_N if variant == 'night' else tint_pal(SKY_N, (1.8, 0.35, 0.6), 0.85, 1.2)
        sk_off = int(cam_x * 0.25)
        skv = self.sky_v[:, (np.arange(W) + sk_off) % self.sky_v.shape[1]]
        sidx = quant(skv, len(sky_ramp), self.bayer[:, :W])
        skimg = sky_ramp[sidx]
        # clouds racing past (wind)
        co = int(t * sky_speed + cam_x * 0.25)
        ct = self.cloud_tex[:, (np.arange(W) + co) % self.cloud_tex.shape[1]]
        cy0 = 110
        cmask = np.zeros((H, W), bool)
        cl = ct > 0.56
        cmask[cy0:cy0 + 200] = cl
        cr = CLOUD_R if variant == 'night' else tint_pal(CLOUD_R, (1.8, 0.4, 0.6), 0.85, 1.2)
        cv_ = np.zeros((H, W), np.float32)
        cv_[cy0:cy0 + 200] = np.clip((ct - 0.56) * 3.0 + 0.2, 0, 1)
        cidx = quant(cv_, len(cr), self.bayer[:, :W])
        skimg[cmask] = cr[cidx][cmask]
        # the moon in the windows of one bay
        mxw = 420 - cam_x * 0.25
        mb, mm = self.moon_b, self.moon_m
        mr = MOON_R if variant == 'night' else tint_pal(MOON_R, (2.0, 0.4, 0.3), 0.9, 1.2)
        mi = quant(mb, len(mr), soften_thr(bayer_map(mb.shape[0], mb.shape[1], B4), 0.5))
        moonimg = np.zeros((H, W, 3), np.float32)
        moonm = np.zeros((H, W), bool)
        blit(moonimg, mr[mi], mm, int(mxw) - 3, 176 - 3)
        blit(moonm, mm, mm, int(mxw) - 3, 176 - 3)
        skimg[moonm & ~cmask] = moonimg[moonm & ~cmask]
        img[glass] = skimg[glass]
        lat = self.lattice[:, sl] & glass
        img[lat] = (img[lat] * 0.7)
        cv.emis[glass & moonm] += np.array([0.5, 0.55, 0.8], np.float32) * 0.05
        # floor
        self.floor(img, cam_x, P)
        # moonbeams: slanting shafts from each window to the floor
        if not hasattr(self, '_byy'):
            self._byy, self._bxx = np.mgrid[0:H, 0:W].astype(np.float32)
        beam = np.zeros((H, W), np.float32)
        for wx in self.wins:
            sx = wx - cam_x
            if sx < -200 or sx > W + 60:
                continue
            # beam centre line: from window centre (sx, 240) going down-right
            cxl = sx + (self._byy - 236) * 0.62
            half = 19 + (self._byy - 236) * 0.06
            b = np.clip(1 - np.abs(self._bxx + 0.5 - cxl) / np.maximum(half, 1), 0, 1) ** 0.6 * (self._byy > 236)
            b *= np.clip((self._byy - 236) / 40, 0, 1) * 0.75
            beam = np.maximum(beam, b)
        bthr = bayer_map(H, W, B4, cx % 4, 0)
        bm = (beam * 0.42) > bthr
        bm &= ~self.glass[:, sl]
        if variant == 'night':
            img[bm] = np.clip(img[bm] * 0.75 + np.array([0.16, 0.20, 0.36], np.float32), 0, 1)
        else:
            img[bm] = np.clip(img[bm] * 0.75 + np.array([0.30, 0.06, 0.12], np.float32), 0, 1)
        # dust motes in the beams
        for k in range(len(self.motes)):
            mx_, my_, sp, ph = self.motes[k]
            py = (my_ * 260 + t * (3 + sp * 5)) % 260 + 200
            px = (mx_ * HW + math.sin(t * 0.8 + ph * 6) * 4) - cam_x
            xi, yi = int(px), int(py)
            if 0 <= xi < W and 0 <= yi < H and beam[yi, xi] > 0.25:
                img[yi, xi] = np.array([0.75, 0.80, 0.95], np.float32) if variant == 'night' else np.array([0.95, 0.6, 0.6], np.float32)
        # flames
        for (lx, ly, lz, inten, kind, seed) in self.lights:
            if kind != 'sconce':
                continue
            X = int(lx - cam_x)
            if -5 < X < W + 5:
                self._flame(img, cv.emis, X, 234, t, seed, variant)
        # chandeliers (swaying, drawn on top)
        for cxh in self.chand:
            self._chandelier(img, cv.emis, cxh - cam_x, t, P, variant)
        # foreground: massive dark columns sweeping past (parallax 1.6) and a velvet swag
        self._foreground(img, cam_x, P, t)
        cv.base[:] = img

    def _foreground(self, img, cam_x, P, t):
        if not hasattr(self, '_fg'):
            ys = np.arange(H)[:, None].astype(np.float32)
            xs = np.arange(44)[None, :].astype(np.float32)
            u = (xs + 0.5 - 22) / 22.0
            self._fg_shade = np.clip(0.18 + 0.55 * np.clip(-u, 0, 1) ** 3 + 0.45 * np.clip(u, 0, 1) ** 4, 0, 1)
            self._fg = True
            rng = np.random.default_rng(3)
            # curtain swag profile (tileable over 240 px)
            xx = np.arange(240)
            self._swag = 26 + 16 * np.abs(np.sin(xx / 240 * math.pi * 2)) ** 0.8
        col = P[1]
        gold = P[3]
        for k in range(-1, 6):
            fx = 60 + k * 420 - cam_x * 1.6
            X0 = int(round(fx))
            if X0 > W or X0 + 44 < 0:
                continue
            for j in range(44):
                X = X0 + j
                if 0 <= X < W:
                    lv = int(self._fg_shade[0, j] * (len(col) - 1) * 0.55)
                    img[:, X] = col[lv] * 0.55
                    for (y0, y1) in [(54, 70), (440, 458)]:
                        img[y0:y1, X] = gold[int(np.clip(2 + 4 * self._fg_shade[0, j], 0, len(gold) - 1))] * 0.7
        # velvet swag with gold fringe along the top
        off = int(cam_x * 1.25)
        cr = P[12]
        for X in range(W):
            xw = (X + off) % 240
            hgt = int(self._swag[xw])
            fold = 0.5 + 0.5 * math.sin((X + off) / 240 * math.pi * 8)
            for Y in range(0, hgt):
                lv = int(np.clip((1 - Y / hgt) * 1.5 + fold * 3.2, 0, len(cr) - 1))
                img[Y, X] = cr[lv]
            if hgt < H:
                img[hgt:hgt + 2, X] = gold[4] if (X + off) % 3 else gold[2]
                if (X + off) % 4 == 0:
                    img[hgt + 2:hgt + 5, X] = gold[3]

    def _flame(self, img, emis, x, y, t, seed, variant, scale=1.0):
        fl = 0.85 + 0.15 * fbm1(t * 7 + seed, seed)
        cols = FLAME if variant == 'night' else tint_pal(FLAME, (0.9, 0.5, 1.9), 0.6, 1.1)
        glow = np.array([1.0, 0.6, 0.25], np.float32) if variant == 'night' else np.array([0.7, 0.3, 1.0], np.float32)
        for (dx, dy, lev) in flame_pixels(6 * fl * scale, 3, 0.8 * fbm1(t * 3 + seed, seed + 1), t):
            X, Y = x + dx, y + dy
            if 0 <= X < W and 0 <= Y < H:
                img[Y, X] = cols[2 + lev]
                emis[Y, X] += glow * (0.25, 0.45, 0.7)[lev]
        # candle body
        for yy_ in range(y, y + 6):
            for xx_ in (x - 1, x):
                if 0 <= xx_ < W and 0 <= yy_ < H:
                    img[yy_, xx_] = np.array([0.86, 0.80, 0.68], np.float32) * (1.0 if xx_ == x - 1 else 0.8)

    def _chandelier(self, img, emis, cx, t, P, variant):
        if cx < -40 or cx > W + 40:
            return
        sway = math.sin(t * 1.3 + cx * 0.01) * 0.035
        top_y = 0
        ring_y = 148
        iron = P[7]
        gold = P[3]
        def pt(x, y):
            return (cx + x + sway * (y - top_y), y)
        # chain
        for y in range(top_y, ring_y - 6, 2):
            X, Y = pt(0, y)
            Xi = int(round(X))
            if 0 <= Xi < W:
                img[y, Xi] = iron[3] if (y // 2) % 2 else iron[4]
        # ring and arms
        m = np.zeros((H, W), np.uint8)
        X, Y = pt(0, ring_y)
        cv2.ellipse(m, (int(round(X)), int(Y)), (26, 5), 0, 0, 360, 1, 2)
        cv2.ellipse(m, (int(round(X)), int(Y) + 8), (13, 3), 0, 0, 360, 1, 1)
        cv2.ellipse(m, (int(round(X)), int(Y) - 14), (6, 2), 0, 0, 360, 1, 1)
        for a in range(-26, 27, 13):
            cv2.line(m, (int(round(X)), int(Y) - 8), (int(round(X + a)), int(Y)), 1, 1)
        cv2.line(m, (int(round(X)), int(Y) - 10), (int(round(X)), int(Y) + 12), 1, 2)
        mm = m.astype(bool)
        img[mm] = gold[5]
        lo = mm & np.roll(mm, -1, 0) & ~np.roll(mm, 1, 0)
        img[lo] = gold[3]
        for a in (-24, -12, 0, 12, 24):
            xs_ = int(round(X + a))
            self._flame(img, emis, xs_, int(Y) - 7, t, int(cx * 3 + a), variant, scale=1.0)
