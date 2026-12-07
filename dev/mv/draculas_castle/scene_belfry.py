"""MIDNIGHT (bars 32-39): out through the dial, the camera climbs the clock tower's face:
the lit clock (striking twelve), the belfry with bells swinging on the beat, the spire,
and above it all the moon over a sea of clouds."""
import math
import numpy as np
import cv2
from core import *
from art import *
from castle_art import *
from scene_castle import OX, OY

BW, BH = W, 1120
CLOCK_C = (135, 930)
CLOCK_R = 70


class Belfry:
    def __init__(self, castle_scene):
        self.cs = castle_scene
        self.build()

    def build(self):
        gb = GBuf(BH, BW)
        yy, xx = gb.yy, gb.xx
        x0, x1 = 58, 212
        body = (xx >= x0) & (xx < x1) & (yy >= 350) & (yy < BH)
        ids, mort, tone = ashlar(BH, BW, 71, row_h=(11, 15), blk_w=(18, 34))
        hb = block_height(mort, 1.8, rough=0.35, seed=72)
        nb = normals_from_height(hb, 1.4)
        a = 0.90 + 0.07 * tone + 0.06 * (fbm(BH, BW, 5, 3, 73) - 0.5)
        a[mort] = 0.74
        gb.put(body, M_STONE, a, nb)
        # corner pilasters
        for (p0, p1, sgn) in [(x0 - 4, x0 + 10, -1), (x1 - 10, x1 + 4, 1)]:
            pm = (xx >= p0) & (xx < p1) & (yy >= 350) & (yy < BH)
            n = np.zeros((BH, BW, 3), np.float32)
            n[..., 0] = np.where(xx < (p0 + p1) / 2, -0.55, 0.55)
            n[..., 2] = 0.83
            gb.put(pm, M_STONE, (0.95 + 0.05 * tone), n)
        # string courses
        for yc in (560, 830, 1060):
            sc = (xx >= x0 - 6) & (xx < x1 + 6) & (yy >= yc) & (yy < yc + 5)
            n = np.zeros((BH, BW, 3), np.float32)
            n[..., 1] = np.where(yy < yc + 2, -0.8, 0.5)
            n[..., 2] = 0.6
            gb.put(sc, M_TRIM, 1.0, n / np.linalg.norm(n, axis=2, keepdims=True))
            # dentils under the course
            dm = (xx >= x0 - 4) & (xx < x1 + 4) & (yy >= yc + 5) & (yy < yc + 8) & ((xx.astype(int) % 4) < 2)
            gb.put(dm, M_TRIM, 0.8, np.array([0, 0.3, 0.95], np.float32))
        # clock surround (round moulding)
        cx, cy = CLOCK_C
        rr = np.sqrt((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2)
        sur = (rr <= CLOCK_R + 9) & (rr > CLOCK_R)
        n = np.zeros((BH, BW, 3), np.float32)
        n[..., 0] = (xx + 0.5 - cx) / np.maximum(rr, 1) * 0.7
        n[..., 1] = (yy + 0.5 - cy) / np.maximum(rr, 1) * 0.7
        n[..., 2] = 0.7
        gb.put(sur, M_TRIM, np.where(np.abs(rr - CLOCK_R - 4.5) < 1.2, 1.15, 0.95), n / np.linalg.norm(n, axis=2, keepdims=True))
        gb.mat[rr <= CLOCK_R] = M_DARK
        # lancet windows between clock and belfry
        for wx in (98, 172):
            window(gb, wx - 2, 650, 4, 26, seed=wx, lit=True)
            window(gb, wx - 2, 740, 4, 20, seed=wx + 3, lit=(wx == 98))
        # belfry: three open arches
        self.bell_arches = []
        for (ax0, ax1) in [(74, 110), (117, 153), (160, 196)]:
            am = arch_mask(BH, BW, ax0, ax1, 420, 552, r_scale=0.8)
            gb.mat[am] = M_DARK
            gb.win_mask[am] = False
            fr = arch_mask(BH, BW, ax0 - 4, ax1 + 4, 420, 556, r_scale=0.8) & ~am
            n = normals_from_height(bevel_height(fr, 2.0), 2.0)
            gb.put(fr, M_TRIM, 1.0, n)
            self.bell_arches.append((ax0, ax1, am))
        # balustrade + parapet
        bal = (xx >= x0 - 8) & (xx < x1 + 8) & (yy >= 338) & (yy < 352)
        gb.put(bal, M_TRIM, 0.95, np.array([0.1, -0.3, 0.95], np.float32))
        for bxp in range(x0 - 6, x1 + 6, 6):
            hole = (xx >= bxp + 2) & (xx < bxp + 5) & (yy >= 326) & (yy < 337)
            post = (xx >= bxp) & (xx < bxp + 2) & (yy >= 326) & (yy < 338)
            gb.put(post, M_TRIM, 1.0, np.array([0.5, -0.1, 0.86], np.float32))
        rail = (xx >= x0 - 8) & (xx < x1 + 8) & (yy >= 322) & (yy < 326)
        gb.put(rail, M_TRIM, 1.05, np.array([0.1, -0.7, 0.7], np.float32))
        # corner pinnacles
        for px in (x0 - 2, x1 + 2):
            pinnacle(gb, px, 324, 70, w=8)
        # the spire: tall octagonal cone, tiled
        sx = 135
        ya, yb = 30, 324
        tt = np.clip((yy - ya) / (yb - ya), 0, 1)
        half = 52 * tt ** 1.05
        sp = (yy >= ya) & (yy < yb) & (np.abs(xx + 0.5 - sx) <= half)
        u = np.clip((xx + 0.5 - sx) / np.maximum(half, 0.5), -0.98, 0.98)
        facet = np.round(u * 3) / 3.0          # octagonal facets
        n = np.zeros((BH, BW, 3), np.float32)
        n[..., 0] = facet * 0.85
        n[..., 1] = -0.32
        n[..., 2] = np.sqrt(np.clip(1 - facet ** 2, 0.05, 1)) * 0.85
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        tiles = np.where(((yy.astype(int) - ya) % 4 == 0) | ((((xx - sx) / np.maximum(half, 1) * 9 + ((yy.astype(int) // 4) % 2) * 0.5) % 1) < 0.12), 0.78, 1.0)
        gb.put(sp, M_ROOF, tiles, n)
        # lucarnes (dormers) on the spire
        for (dx_, dy_) in ((0, 250), (-20, 290), (20, 290), (0, 190)):
            dormer(gb, sx + dx_, dy_, w=7, h=9, seed=dy_ + dx_)
        finial(gb, sx, ya, h=22)
        cross = (np.abs(xx + 0.5 - sx) < 0.6) & (yy >= ya - 34) & (yy < ya - 18) | ((np.abs(yy + 0.5 - (ya - 29)) < 0.6) & (np.abs(xx + 0.5 - sx) < 4.5))
        gb.put(cross, M_METAL, 1.1, np.array([0.6, -0.3, 0.75], np.float32))
        # gargoyles jutting from the corners at the string course
        for (gx, s) in ((x0 - 6, -1), (x1 + 6, 1)):
            pts = [(gx, 556), (gx + s * 16, 552), (gx + s * 22, 548), (gx + s * 20, 556), (gx + s * 12, 562), (gx, 566)]
            gm = poly_mask(BH, BW, pts)
            gb.put(gm, M_STONE, 0.9, normals_from_height(bevel_height(gm, 2.0), 2.0))
        self.gb = gb
        P = PALS['night']
        L = (0.86, -0.38, 0.30)
        self.tower_img, self.tower_m = shade_gbuf(gb, P, L, amb=0.05, fill_up=0.10, rim=0.4, rim_dir=(0.97, -0.2, -0.05), dither_k=0.25, lit_k=0.8)
        self.wins = [(m, sd, lv) for (m, sd, lv) in gb.wins]
        # far spires (from the hero castle's back layer) for depth
        cm = self.cs.a.gb_castle.mat > 0
        self.far_sil = cm
        self.cloud = fbm(260, 540, 30, 5, 909, tile_x=True)

    def _bell(self, img, emis, cx, top, ang, P, size=1.0):
        # bell profile, rotated about the yoke (top)
        hgt, wid = 34 * size, 30 * size
        pts = []
        for i in range(21):
            u = i / 20.0
            y = u * hgt
            half = wid * 0.5 * (0.32 + 0.68 * (u ** 1.8)) + (2.5 if u > 0.92 else 0)
            pts.append((half, y))
        poly = [(-p[0], p[1]) for p in pts] + [(p[0], p[1]) for p in reversed(pts)]
        ca, sa = math.cos(ang), math.sin(ang)
        rot = [(cx + x * ca - y * sa, top + x * sa + y * ca) for (x, y) in poly]
        m = poly_mask(H, W, rot)
        if not m.any():
            return
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        sub = m[y0:y1, x0:x1]
        bronze = pal('#120a04', '#24140a', '#3a2210', '#563418', '#74481e', '#946028', '#b47c36', '#d4a052', '#eec67e')
        col = shade_mask(sub, bronze, L=(0.7, -0.55, 0.45), bevel_w=6.0, amb=0.15, k_lit=0.95, dither=0.3)
        reg = img[y0:y1, x0:x1]
        reg[sub] = col[sub]
        # yoke
        yk = np.zeros((H, W), np.uint8)
        cv2.line(yk, (int(cx - 12 * size), int(top)), (int(cx + 12 * size), int(top)), 1, 3)
        img[yk.astype(bool)] = P[M_METAL][1]

    def render(self, cv, t, cam_y, variant='night', bell_amp=1.0):
        P = PALS[variant]
        cs = self.cs
        cy = int(round(cam_y))
        # sky (night), stars, the moon fixed high on the right
        sky = cs.sky_img(variant)
        blit(cv.base, sky, None, -OX, -OY - int(cy * 0.02))
        a = cs.a
        for (x, y, b, ph, big) in a.stars:
            X, Yy = int(x - OX), int(y - OY - cy * 0.02)
            if 0 <= X < W and 0 <= Yy < H:
                tw = 0.6 + 0.4 * math.sin(t * (1.5 + b * 2) + ph)
                cv.base[Yy, X] = P['sky'][int(np.clip(b * tw * 4.0 + 6, 0, 10))]
        mb, mm = a.moon_b, a.moon_m
        ramp = P['moon']
        midx = quant(mb, len(ramp), soften_thr(bayer_map(mb.shape[0], mb.shape[1], B4), 0.5))
        mx0, my0 = 150, 30 - int(cy * 0.03)
        blit(cv.base, ramp[midx], mm, mx0, my0)
        ge = np.zeros(mb.shape + (3,), np.float32)
        ge[mm] = P['moonglow'] * 0.10
        add_into(cv.emis, ge, mx0, my0)
        # distant spires below (hazed), rising out of the cloud sea
        far_y = 560 - cy * 0.55
        col = P['sky'][3]
        blit(cv.base, np.broadcast_to(col, self.far_sil.shape + (3,)), self.far_sil, -OX - 30, int(far_y) - OY)
        # sea of clouds below
        cloud_top = int(800 - cy * 0.62)
        if cloud_top < H:
            off = int(t * 6)
            tex = self.cloud[:, (np.arange(W) + off) % self.cloud.shape[1]]
            hh = min(H - cloud_top, tex.shape[0])
            if hh > 0:
                ys0 = max(0, cloud_top)
                sub = tex[ys0 - cloud_top: ys0 - cloud_top + (H - ys0)]
                yy = np.arange(sub.shape[0])[:, None] + (ys0 - cloud_top)
                surf = 6 + 22 * tex[30][None, :]
                dens = np.clip((yy - surf) / 18.0, 0, 1)
                v = np.clip(0.35 + 0.55 * (1 - np.clip(yy / 120.0, 0, 1)) * (0.6 + 0.6 * sub), 0, 1)
                m = dens > bayer_map(sub.shape[0], W, B4) * 0.85
                lvl = quant(v, len(P['cloud']), soften_thr(bayer_map(sub.shape[0], W, B4), 0.7))
                reg = cv.base[ys0:ys0 + sub.shape[0]]
                reg[m] = P['cloud'][lvl][m]
        # the tower
        Y0 = -cy
        blit(cv.base, self.tower_img, self.tower_m, 0, Y0)
        # windows
        for (m, sd, lv) in self.wins:
            ys, xs = np.nonzero(m)
            Yy = ys + Y0
            ok = (Yy >= 0) & (Yy < H)
            if ok.any():
                fl = 0.85 + 0.15 * fbm1(t * 3 + sd * 0.3, sd)
                cv.base[Yy[ok], xs[ok]] = P['win'][int(3 + 1.5 * fl)]
                cv.emis[Yy[ok], xs[ok]] += P['glowcol'] * 0.2
        # belfry interior + bells swinging one swing per beat
        for k, (ax0, ax1, am) in enumerate(self.bell_arches):
            sub = am[max(0, cy):max(0, cy) + H]
            if not sub.any():
                continue
            cxb = (ax0 + ax1) / 2
            top = 452 + Y0
            b = beat(t)
            ang = bell_amp * math.radians(24) * math.cos(math.pi * (b + k)) * (1 if k != 1 else 1.15)
            self._bell(cv.base, cv.emis, cxb, top, ang, P, size=1.0 if k == 1 else 0.82)
        # the clock face (lit, striking twelve)
        cx, cyc = CLOCK_C
        Yc = cyc + Y0
        if -CLOCK_R - 10 < Yc < H + CLOCK_R + 10:
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            dx, dy = xx + 0.5 - cx, yy + 0.5 - Yc
            rr = np.sqrt(dx * dx + dy * dy)
            face = rr <= CLOCK_R
            dial = pal('#4a3a2a', '#6e5a40', '#94805c', '#b8a27a', '#d8c69c', '#efe2c0', '#fff6dc')
            v = 0.62 + 0.3 * (1 - rr / CLOCK_R) - 0.15 * (dy / CLOCK_R)
            dl = dial[quant(np.clip(v, 0, 1), len(dial), soften_thr(bayer_map(H, W, B4), 0.6))]
            cv.base[face] = dl[face]
            cv.emis[face] += np.array([0.35, 0.28, 0.16], np.float32) * 0.18
            ring = face & ((np.abs(rr - CLOCK_R * 0.82) < 1.0) | (np.abs(rr - CLOCK_R * 0.97) < 1.2))
            cv.base[ring] = P[M_METAL][1]
            from scene_clock import numeral_mask
            for k in range(12):
                a_ = -math.pi / 2 + k * math.pi / 6
                ncx, ncy = cx + math.cos(a_) * CLOCK_R * 0.70, Yc + math.sin(a_) * CLOCK_R * 0.70
                gm = numeral_mask(k if k else 12)
                blit(cv.base, np.broadcast_to(P[M_METAL][0], gm.shape + (3,)), gm, int(round(ncx - gm.shape[1] / 2)), int(round(ncy - gm.shape[0] / 2)))
            # hands at midnight (minute hand ticks past twelve with the beats)
            mins = clamp((t - tbar(32)) / (tbar(40) - tbar(32))) * 6.0
            for (val, per, L, wd) in [(12 + mins / 60, 12.0, CLOCK_R * 0.45, 3), (mins, 60.0, CLOCK_R * 0.72, 2)]:
                a_ = -math.pi / 2 + (val / per) * 2 * math.pi
                m = np.zeros((H, W), np.uint8)
                cv2.line(m, (cx, int(Yc)), (int(round(cx + math.cos(a_) * L)), int(round(Yc + math.sin(a_) * L))), 1, wd)
                cv.base[m.astype(bool)] = P[M_METAL][0]
            hub = rr < 4
            cv.base[hub] = P[M_METAL][3]
        # bats spiralling up with the camera
        for i in range(14):
            ph = i * 0.7
            bx = 135 + math.cos(t * 1.1 + ph) * (90 + 30 * math.sin(ph * 3))
            by = (i * 61 + 400 - (t - tbar(32)) * 70) % 700 - 120
            draw_bat(cv.base, bx, by, 7 + (i % 3) * 3, (t * 8 + ph) % 1, P['tree'][0])
