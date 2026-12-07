"""MIDNIGHT STAIRWAY (bars 32-39), mirrored so the stair climbs up and to the LEFT (round-3 note):
the whole shot is the round-2 stairway flipped left-right, with the clock's numerals and hands
laid out mirror-wise beforehand so they read correctly (and still turn clockwise) after the flip.
Out of the clock tower and up the great stair to the keep,
after the SotN reference: a stone stair with an urn-topped balustrade climbing past the
dark clock tower (gilt numerals) under a pink crescent moon; the camera rises diagonally
and arrives at the keep's door on the downbeat of bar 40."""
import math
import numpy as np
import cv2
from core import *
from art import *
from kit import *
from kit import _norm
from throne2 import GOLD

SKY = pal('#08051a', '#0e0824', '#150b30', '#1d103e', '#26164e', '#301c5e', '#3c2470', '#4a2e82', '#5a3a92', '#6c4aa2', '#8260b4')
CLOUD = pal('#120a26', '#1a1034', '#241642', '#301e52', '#3e2864', '#4e3476', '#604288', '#76549a', '#906aae', '#b088c4')
CRESC = pal('#4a1e30', '#7a2c40', '#a84250', '#cc5c5c', '#e8806e', '#ffb49a', '#ffd8c8')
TOWER = {M_STONE: pal('#05070b', '#0a0e14', '#10161e', '#171f29', '#1f2934', '#283441', '#32404e', '#3e4e5e', '#4c5e6e', '#5e7080', '#748694'),
         M_ROOF: pal('#04080a', '#08100f', '#0d1918', '#132322', '#1a2e2c', '#223a38', '#2c4844', '#385852', '#466a62'),
         M_TRIM: pal('#0a0c12', '#12161e', '#1c222c', '#262e3a', '#323c4a', '#404c5a', '#505e6c', '#62707e', '#768494'),
         M_DARK: pal('#030407', '#05060b', '#070910'),
         M_METAL: GOLD,
         M_MOSS: pal('#030805', '#061208', '#0b1c0d', '#112812', '#183618', '#22461e', '#2e5826')}
STAIR = {M_STONE: pal('#0a080c', '#120e16', '#1a1520', '#231c2a', '#2e2536', '#3a2f43', '#473a52', '#564662', '#665472', '#786484'),
         M_TRIM: pal('#0e0b12', '#18131e', '#221b2a', '#2e2438', '#3a2e46', '#483a56', '#584866', '#6a5878', '#7e6a8a'),
         M_DARK: pal('#040306', '#06050a', '#09070e'),
         M_MOSS: TOWER[M_MOSS],
         M_METAL: GOLD,
         M_WOOD: pal('#0c0604', '#160c08', '#22120c', '#301a10', '#402416', '#52301c'),
         M_ROOF: TOWER[M_ROOF]}

# camera path (screen offsets of the foreground layer)
CAM0 = (0.0, 380.0)
CAM1 = (430.0, 96.0)
PAR_BG = 0.55
CRES_K = 51.0 / 44.0   # round 3: the crescent a little bigger


class Stairway:
    def __init__(self):
        self.build_tower()
        self.build_fg()
        self.build_sky()

    def build_tower(self):
        """background: the clock tower (parallax 0.55)"""
        h, w = 760, 560
        gb = GB(h, w, seed=81, blk=(6, 9, 10, 18))
        cx = 300
        x0, x1 = 196, 404
        body = (gb.xx >= x0) & (gb.xx < x1) & (gb.yy >= 150) & (gb.yy < h)
        gb.put(body, M_STONE, 0.95, gb.two_face(cx, 0.35), bump=1.6)
        # corner buttresses
        for (b0, b1) in [(x0 - 10, x0 + 8), (x1 - 8, x1 + 10)]:
            bm = (gb.xx >= b0) & (gb.xx < b1) & (gb.yy >= 170) & (gb.yy < h)
            gb.put(bm, M_STONE, 1.0, gb.two_face((b0 + b1) / 2, 0.6), bump=1.2)
            for yc in range(210, h, 70):
                off = (gb.xx >= b0 - 1) & (gb.xx < b1 + 1) & (gb.yy >= yc) & (gb.yy < yc + 4)
                gb.put(off, M_TRIM, 1.05, (0.0, -0.7, 0.7))
        # string courses
        for yc in (230, 420, 560):
            sc = (gb.xx >= x0 - 4) & (gb.xx < x1 + 4) & (gb.yy >= yc) & (gb.yy < yc + 5)
            gb.put(sc, M_TRIM, 1.05, (0.0, -0.7, 0.7))
            dm = (gb.xx >= x0 - 2) & (gb.xx < x1 + 2) & (gb.yy >= yc + 5) & (gb.yy < yc + 9) & ((gb.xx.astype(int) % 6) < 3)
            gb.put(dm, M_TRIM, 0.85, (0.0, 0.4, 0.9))
        # parapet with crenels
        par = (gb.xx >= x0 - 6) & (gb.xx < x1 + 6) & (gb.yy >= 132) & (gb.yy < 152)
        gb.put(par, M_STONE, 1.0, (0.0, -0.2, 0.98), bump=1.2)
        cren = (gb.xx >= x0 - 6) & (gb.xx < x1 + 6) & (gb.yy >= 122) & (gb.yy < 132) & ((gb.xx.astype(int) % 12) < 7)
        gb.put(cren, M_STONE, 1.05, (0.0, -0.5, 0.86), bump=1.0)
        # corner turrets with pointed roofs + central spire
        for tx in (x0 + 4, x1 - 4):
            gb.round_tower(tx, 13, 96, 160, roof_h=70, flare=3, corbel=5, pole=10, seed=int(tx), wins=((-2, 112, 3, 9),))
        gb.square_tower(cx - 26, cx + 26, 100, 150, roof='pyramid', roof_h=78, seed=83, pole=14, wins=((10, 112, 3, 9), (39, 112, 3, 9)))
        # lancet windows down the tower
        for (wx, wy) in [(232, 450), (360, 450), (232, 600), (360, 600), (296, 470), (296, 640)]:
            gb.window(wx, wy, 5, 18, lit=0.7, seed=wx + wy)
        # moss stains from the parapet and buttresses
        moss = body & (fbm(h, w, 6, 3, 84) > 0.70) & ((gb.yy < 300) | (gb.yy > 560)) & (fbm(h, w, 3, 2, 85) > 0.45)
        gb.mat[moss] = M_MOSS
        # the clock: dark face, double gilt ring, gilt numerals
        self.clock_c = (cx, 312)
        cxc, cyc = self.clock_c
        rr = np.sqrt((gb.xx + 0.5 - cxc) ** 2 + (gb.yy + 0.5 - cyc) ** 2)
        surround = (rr <= 62) & (rr > 52)
        gb.put(surround, M_TRIM, 1.0, _norm(np.dstack([(gb.xx + 0.5 - cxc) / np.maximum(rr, 1) * 0.5, (gb.yy + 0.5 - cyc) / np.maximum(rr, 1) * 0.5, np.full((h, w), 0.85)])), bump=0.6)
        face = rr <= 50
        gb.mat[face] = M_DARK
        for (r0, r1) in [(48, 52), (34, 36)]:
            ring = (rr > r0) & (rr <= r1)
            gb.put(ring, M_METAL, 1.0, _norm(np.dstack([(gb.xx + 0.5 - cxc) / np.maximum(rr, 1) * 0.6, (gb.yy + 0.5 - cyc) / np.maximum(rr, 1) * 0.6, np.full((h, w), 0.8)])))
        from scene_clock import numeral_mask
        for k in range(12):
            a = -math.pi / 2 + k * math.pi / 6
            ncx, ncy = cxc - math.cos(a) * 41.5, cyc + math.sin(a) * 41.5
            gm = numeral_mask(k if k else 12)[:, ::-1]
            gy0, gx0 = int(round(ncy - gm.shape[0] / 2)), int(round(ncx - gm.shape[1] / 2))
            m = np.zeros((h, w), bool)
            m[gy0:gy0 + gm.shape[0], gx0:gx0 + gm.shape[1]] = gm
            gb.put(m, M_METAL, 1.1, (0.3, -0.5, 0.8))
        self.tower_gb = gb
        self.tower_img, self.tower_m = shade(gb, TOWER, L=(-0.72, -0.5, 0.48), amb=0.05, fill=0.12, rim=0.5, rim_dir=(-0.95, -0.2, -0.1), dither=0.3, lit_k=0.95,
                                             hfall=(100, 760, 0.45))

    def build_fg(self):
        """foreground: the stair, its balustrade, mossy masonry below, the keep door"""
        h, w = 900, 720
        gb = GB(h, w, seed=91, blk=(7, 10, 12, 22))
        yy, xx = gb.yy, gb.xx
        # stair line: rises from (0, 860) to (500, 410), then a landing to the door
        x_end, y_end = 500, 410
        slope = (860 - y_end) / x_end
        def step_y(x):
            xs = np.clip(x, 0, x_end)
            k = np.floor(xs / 7.0)
            return 860 - k * 7.0 * slope
        sy = np.where(xx < x_end, step_y(xx), y_end)
        self.step_line = sy
        # stringer (the stair's side face) and the masonry mass beneath it
        under = (yy >= sy) & (yy < h)
        gb.put(under, M_STONE, 0.9, (0.0, 0.0, 1.0), bump=1.6)
        # the steps' nosing (lit tread edge)
        nose = (yy >= sy) & (yy < sy + 2)
        gb.put(nose, M_TRIM, 1.2, (-0.2, -0.85, 0.5))
        rise = (np.abs(((xx % 7) - 0)) < 1) & (yy >= sy - 7 * slope) & (yy < sy) & (xx < x_end)
        # stringer moulding band following the slope
        band = (yy >= sy + 10) & (yy < sy + 15) & (xx < x_end + 4)
        gb.put(band, M_TRIM, 1.05, (0.0, -0.6, 0.8))
        band2 = (yy >= sy + 15) & (yy < sy + 18) & (xx < x_end + 4) & ((xx.astype(int) % 5) < 2)
        gb.put(band2, M_TRIM, 0.85, (0.0, 0.4, 0.9))
        # arches opening under the stair (dark), with moss and ivy
        for (ax, ay) in [(70, 900), (190, 860), (310, 780), (430, 700)]:
            am = arch_mask(h, w, ax - 26, ax + 26, ay - 90, ay + 20, r_scale=0.7) & (yy > step_y(ax) + 40)
            gb.mat[am] = M_DARK
            fr = arch_mask(h, w, ax - 31, ax + 31, ay - 92, ay + 20, r_scale=0.7) & ~am & (yy > step_y(ax) + 36)
            gb.put(fr, M_TRIM, 1.0, normals_from_height(bevel_height(fr, 2.5), 2.0), bump=0.8)
        moss = under & (fbm(h, w, 7, 3, 92) > 0.68) & (yy > sy + 20) & (fbm(h, w, 3, 2, 93) > 0.45)
        gb.mat[moss] = M_MOSS
        ivy_rng = np.random.default_rng(5)
        for _ in range(26):
            x0 = ivy_rng.uniform(0, x_end)
            y0 = float(step_y(np.array([x0]))[0]) + 18
            L = ivy_rng.uniform(16, 60)
            pts = [(x0 + math.sin(k * 0.4 + x0) * 1.5, y0 + k) for k in range(int(L))]
            m = np.zeros((h, w), np.uint8)
            cv2.polylines(m, [np.round(np.array(pts)).astype(np.int32)], False, 1, 1)
            for k in range(0, int(L), 3):
                cv2.circle(m, (int(pts[k][0] + (1 if k % 2 else -1)), int(pts[k][1])), 1, 1, -1)
            gb.mat[m.astype(bool)] = M_MOSS
        # balustrade: rail parallel to the slope, vase balusters, urn-topped posts
        rail_off = 24
        rail_y = sy - rail_off
        rail = (yy >= rail_y - 3) & (yy < rail_y) & (xx < x_end + 120)
        gb.put(rail, M_TRIM, 1.15, (0.0, -0.8, 0.6))
        rail2 = (yy >= rail_y) & (yy < rail_y + 2) & (xx < x_end + 120)
        gb.put(rail2, M_TRIM, 0.8, (0.0, 0.3, 0.95))
        plinth = (yy >= sy - 4) & (yy < sy) & (xx < x_end + 120)
        gb.put(plinth, M_TRIM, 1.0, (0.0, -0.6, 0.8))
        bal = np.zeros((h, w), bool)
        for bx in range(2, x_end + 118, 5):
            y_top = float(step_y(np.array([bx]))[0]) - rail_off if bx < x_end else y_end - rail_off
            y_bot = float(step_y(np.array([bx]))[0]) - 4 if bx < x_end else y_end - 4
            L = y_bot - y_top
            for yv in range(int(y_top), int(y_bot)):
                u = (yv - y_top) / max(1, L)
                wv = 1 if (u < 0.2 or u > 0.85) else (2 if 0.3 < u < 0.75 else 1)
                bal[yv, bx:bx + wv] = True
        gb.put(bal, M_TRIM, 1.05, gb.cyl(0, 1) * 0 + np.array([-0.4, 0, 0.9], np.float32))
        self.posts = []
        for px in range(20, x_end + 100, 64):
            yb = float(step_y(np.array([px]))[0]) if px < x_end else y_end
            pm = (xx >= px - 5) & (xx < px + 5) & (yy >= yb - rail_off - 10) & (yy < yb)
            gb.put(pm, M_STONE, 1.0, gb.two_face(px, 0.5), bump=0.8)
            cap = (xx >= px - 6) & (xx < px + 6) & (yy >= yb - rail_off - 12) & (yy < yb - rail_off - 9)
            gb.put(cap, M_TRIM, 1.15, (0.0, -0.8, 0.6))
            # urn finial
            ut = yb - rail_off - 12
            urn = (ellipse_mask(h, w, px, ut - 7, 5, 6) | ((np.abs(xx + 0.5 - px) < 2) & (yy >= ut - 2) & (yy < ut)) |
                   ((np.abs(xx + 0.5 - px) < 4) & (yy >= ut - 15) & (yy < ut - 12)) | ((np.abs(xx + 0.5 - px) < 1) & (yy >= ut - 18) & (yy < ut - 15)))
            gb.put(urn, M_TRIM, 1.1, normals_from_height(bevel_height(urn, 3.0), 2.5))
            self.posts.append((px, yb))
        # the landing and the keep door (top right)
        land = (xx >= x_end) & (yy >= y_end) & (yy < h)
        gb.put(land, M_STONE, 0.9, (0.0, 0.0, 1.0), bump=1.6)
        wall = (xx >= 560) & (yy >= 250) & (yy < y_end)
        gb.put(wall, M_STONE, 0.85, (-0.2, 0.0, 0.98), bump=1.6)
        portal = arch_mask(h, w, 586, 650, 330, y_end, r_scale=0.85)
        frame = arch_mask(h, w, 578, 658, 326, y_end, r_scale=0.85) & ~portal
        gb.put(frame, M_TRIM, 1.05, normals_from_height(bevel_height(frame, 3.0), 2.5), bump=0.5)
        door = portal
        gb.put(door, M_WOOD, 0.9, (0.0, 0.0, 1.0))
        planks = door & ((xx.astype(int) % 8) == 0)
        gb.alb[planks] *= 0.6
        straps = door & ((np.abs(yy - 360) < 1.5) | (np.abs(yy - 392) < 1.5))
        gb.put(straps, M_METAL, 0.7, (0.0, -0.5, 0.86))
        seam = door & (np.abs(xx + 0.5 - 618) < 0.8)
        gb.mat[seam] = M_DARK
        self.door = door
        # torches flanking the door
        self.torches = [(574, 372), (662, 372)]
        for (tx, ty) in self.torches:
            br = (xx >= tx - 1) & (xx < tx + 2) & (yy >= ty) & (yy < ty + 10)
            gb.put(br, M_METAL, 0.8, (0.3, -0.3, 0.9))
        self.fg_gb = gb
        self.fg_img, self.fg_m = shade(gb, STAIR, L=(-0.65, -0.62, 0.43), amb=0.05, fill=0.15, rim=0.45, rim_dir=(-0.9, -0.4, -0.1), dither=0.3, lit_k=0.95)
        # warm torchlight on the landing (baked)
        for (tx, ty) in self.torches:
            d = np.sqrt((xx - tx) ** 2 + (yy - ty) ** 2)
            k = np.clip(1 - d / 70.0, 0, 1) ** 2 * 0.35
            sel = self.fg_m & (k > 0.02)
            self.fg_img[sel] = np.clip(self.fg_img[sel] + k[sel][:, None] * np.array([0.9, 0.45, 0.15], np.float32), 0, 1)

    def build_sky(self):
        h, w = 640, 420
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        self.cres_c = (120, 160)
        d = np.sqrt((xx - self.cres_c[0]) ** 2 + (yy - self.cres_c[1]) ** 2)
        k_ = CRES_K
        v = 0.08 + 0.5 * (yy / h) + 0.35 * np.exp(-np.clip(d - 44 * k_, 0, None) / 90.0)
        self.sky_img = SKY[quant(np.clip(v, 0, 1), len(SKY), bayer_map(h, w, B4))]
        # crescent moon
        cx, cy = self.cres_c
        disc = d <= 44 * k_
        bite = np.sqrt((xx - cx - 17 * k_) ** 2 + (yy - cy + 9 * k_) ** 2) <= 40 * k_
        cres = disc & ~bite
        shade_ = np.clip(1 - (np.sqrt((xx - cx + 20 * k_) ** 2 + (yy - cy - 10 * k_) ** 2) / (60.0 * k_)), 0, 1)
        lv = quant(np.clip(0.45 + 0.55 * shade_, 0, 1), len(CRESC), soften_thr(bayer_map(h, w, B4), 0.6))
        self.sky_img[cres] = CRESC[lv][cres]
        self.cres_mask = cres
        self.cloud_tex = cv2.resize(fbm(200, 180, 14, 5, 95, tile_x=True), (720, 200), interpolation=cv2.INTER_CUBIC)
        rng = np.random.default_rng(3)
        self.stars = [(rng.uniform(0, w), rng.uniform(0, h * 0.6), rng.uniform(0, 6.28)) for _ in range(70)]

    def cam(self, t):
        u = smoother((t - tbar(32)) / (tbar(40) - tbar(32)))
        return (CAM0[0] + (CAM1[0] - CAM0[0]) * u, CAM0[1] + (CAM1[1] - CAM0[1]) * u)

    def render(self, cv, t, cam=None, variant='night'):
        cx, cy = cam if cam is not None else self.cam(t)
        # sky
        blit(cv.base, self.sky_img, None, -int(round(cx * 0.12)), -int(round(cy * 0.12)))
        for (x, y, ph) in self.stars:
            X_, Y_ = int(x - cx * 0.12), int(y - cy * 0.12)
            if 0 <= X_ < W and 0 <= Y_ < H and not self.cres_mask[int(y), int(x)]:
                if math.sin(t * 2 + ph) > -0.3:
                    cv.base[Y_, X_] = SKY[8]
        # crescent glow (added at the end, only where the crescent is actually visible)
        mx, my = self.cres_c[0] - cx * 0.12, self.cres_c[1] - cy * 0.12
        cm = self.cres_mask
        em = np.zeros(cm.shape + (3,), np.float32)
        em[cm] = np.array([1.0, 0.45, 0.4], np.float32) * 0.12
        cres_em = np.zeros((H, W, 3), np.float32)
        add_into(cres_em, em, -int(round(cx * 0.12)), -int(round(cy * 0.12)))
        sky_before = None
        # clouds racing across the crescent
        for (layer, y0, sp, thr, par) in [(0, 60, 16.0, 0.56, 0.2), (1, 240, 26.0, 0.58, 0.3)]:
            off = int(t * sp + cx * par)
            tex = self.cloud_tex
            cols = (np.arange(W) + off + layer * 200) % tex.shape[1]
            sub = tex[:, cols]
            th = sub.shape[0]
            env = np.clip(np.sin(np.linspace(0, math.pi, th)), 0, 1)[:, None] ** 0.7
            D = sub * env
            m = D > thr
            v = np.clip(0.2 + (D - thr) * 2.5 + 0.35 * (D - np.roll(D, 2, axis=0) > 0.01), 0, 1)
            img = CLOUD[quant(v, len(CLOUD), soften_thr(bayer_map(th, W, B4, off % 4, 0), 0.7))]
            sy0 = int(y0 - cy * par)
            a0, a1 = max(0, sy0), min(H, sy0 + th)
            if a1 > a0:
                mm = m[a0 - sy0:a1 - sy0]
                reg = cv.base[a0:a1]
                reg[mm] = img[a0 - sy0:a1 - sy0][mm]
        sky_before = cv.base.copy()
        # the clock tower (background)
        bx, by = -int(round(cx * PAR_BG)) + 0, -int(round(cy * PAR_BG)) + 0
        blit(cv.base, self.tower_img, self.tower_m, bx, by)
        for (m, sd, lv, kind) in self.tower_gb.wins:
            ys, xs = np.nonzero(m)
            Xw, Yw = xs + bx, ys + by
            ok = (Xw >= 0) & (Xw < W) & (Yw >= 0) & (Yw < H)
            if ok.any():
                cv.base[Yw[ok], Xw[ok]] = np.array([0.85, 0.55, 0.25], np.float32) * (0.7 + 0.2 * fbm1(t * 3 + sd, sd))
                cv.emis[Yw[ok], Xw[ok]] += np.array([0.5, 0.3, 0.1], np.float32) * 0.3
        # clock hands: midnight passing, ticking on the beats
        cxc, cyc = self.clock_c
        Xc, Yc = cxc + bx, cyc + by
        b = beat(t) - 128
        tk = math.floor(b) + ease_out(min(1.0, (b - math.floor(b)) / 0.15), 3)
        mins = max(0.0, tk) * (6.0 / 32.0)
        for (val, per, L_, wd) in [(mins / 60.0, 12.0, 24, 3), (mins, 60.0, 36, 2)]:
            a = -math.pi / 2 + (val / per) * 2 * math.pi
            m = np.zeros((H, W), np.uint8)
            cv2.line(m, (int(Xc), int(Yc)), (int(round(Xc - math.cos(a) * L_)), int(round(Yc + math.sin(a) * L_))), 1, wd)
            mb = m.astype(bool)
            cv.base[mb] = GOLD[5]
            # little spade tip
        hub = (np.sqrt((np.arange(W)[None, :] - Xc) ** 2 + (np.arange(H)[:, None] - Yc) ** 2) < 4)
        cv.base[hub] = GOLD[6]
        # foreground stair (parallax 1)
        fx, fy = -int(round(cx)), -int(round(cy))
        blit(cv.base, self.fg_img, self.fg_m, fx, fy)
        # torch flames
        for k, (tx, ty) in enumerate(self.torches):
            X_, Y_ = tx + fx, ty + fy
            for (dx, dy, lev) in flame_pixels(7 * (1 + 0.2 * fbm1(t * 8 + k, k)), 3.4, 1.0 * fbm1(t * 4 + k, k + 3), t):
                xx_, yy_ = X_ + dx, Y_ + dy
                if 0 <= xx_ < W and 0 <= yy_ < H:
                    cv.base[yy_, xx_] = pal('#d0661c', '#ffa33c', '#ffe08a')[lev]
                    cv.emis[yy_, xx_] += np.array([1.0, 0.55, 0.2], np.float32) * (0.3, 0.5, 0.8)[lev]
        # bats crossing the moon
        for i in range(9):
            ph = i * 0.9
            u = ((t - tbar(32)) * 0.12 + i * 0.11) % 1.0
            bxp = -30 + u * 340 - cx * 0.2
            byp = 120 + math.sin(u * 9 + ph) * 30 + i * 8 - cy * 0.2
            draw_bat(cv.base, bxp, byp, 6 + (i % 3) * 3, (t * 8 + ph) % 1, SKY[0])
        open_sky = np.all(np.abs(cv.base - sky_before) < 1e-4, axis=2)
        cv.emis += cres_em * open_sky[..., None]
        # the whole shot flipped left-right: the stair now climbs up and to the left
        cv.base[:] = cv.base[:, ::-1]
        cv.emis[:] = cv.emis[:, ::-1]
        if cv.cover is not None:
            cv.cover[:] = cv.cover[:, ::-1]
