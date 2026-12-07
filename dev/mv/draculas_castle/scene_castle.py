"""THE CASTLE: hero shot of the castle on its crag under a giant moon.
Layers (back to front): dithered sky + stars, moon + halo, high clouds, castle, crag & bridge,
mist, forest, iron fence, dead tree. Palette variants: night / blood (inverted world) / dawn."""
import math
import numpy as np
import cv2
from core import *
from art import *
from castle_art import *

OX, OY = 16, 24          # layer padding (layers are larger than the screen for camera drift)
LW, LH = W + 2 * OX, H + 2 * OY


def tree_branches(rng, x, y, ang, length, thick, depth, out):
    if depth == 0 or length < 3:
        return
    x2 = x + math.cos(ang) * length
    y2 = y + math.sin(ang) * length
    # slight curve
    mx = (x + x2) / 2 + rng.normal(0, length * 0.12)
    my = (y + y2) / 2 + rng.normal(0, length * 0.12)
    out.append((bezier((x, y), (mx, my), (x2, y2), n=max(4, int(length))), max(1, int(round(thick)))))
    nb = 2 if depth > 1 else rng.integers(1, 3)
    for i in range(nb):
        da = rng.uniform(0.25, 0.75) * (1 if i % 2 == 0 else -1)
        tree_branches(rng, x2, y2, ang + da + rng.normal(0, 0.15), length * rng.uniform(0.62, 0.8), thick * 0.68, depth - 1, out)


class CastleArt:
    def __init__(self):
        self.build()

    # ------------------------------------------------------------------ castle architecture
    def build_castle(self):
        X = lambda x: x + OX
        Y = lambda y: y + OY
        # ---------------- back layer (further away, hazed)
        gb = GBuf(LH, LW)
        round_tower(gb, X(108), 4, Y(128), Y(320), roof_h=50, roof_over=1, seed=21, spire_pole=7,
                    wins=[(-1, Y(150), 1, 3), (0, Y(200), 1, 3)])
        round_tower(gb, X(178), 7, Y(170), Y(320), roof_h=38, roof_over=2, seed=22, spire_pole=6, corbel=2,
                    wins=[(-2, Y(190), 1, 3), (2, Y(222), 1, 3)])
        square_tower(gb, X(226), X(240), Y(214), Y(320), roof_h=30, roof_over=1, seed=23, spire=5,
                     wins=[(3, Y(232), 1, 3), (9, Y(232), 1, 3)])
        wall(gb, X(60), X(232), Y(262), Y(330), seed=24, wins=[(20, Y(276), 1, 3), (60, Y(270), 1, 3), (110, Y(276), 1, 3), (150, Y(280), 1, 3)])
        for px in (66, 96, 166, 200):
            pinnacle(gb, X(px), Y(262), 14, w=3)
        self.gb_back = gb
        self.flags_back = [(X(108), Y(128 - 50 - 7)), (X(178), Y(170 - 38 - 6))]
        # ---------------- front layer
        gb = GBuf(LH, LW)
        # far-left round tower
        round_tower(gb, X(42), 8, Y(240), Y(352), roof_h=34, seed=1, corbel=3, spire_pole=5,
                    wins=[(-2, Y(262), 1, 3), (1, Y(300), 2, 4)])
        dormer(gb, X(42), Y(224), w=5, h=5, seed=3)
        # left great round tower: tall, with machicolations and a witch-hat roof
        round_tower(gb, X(80), 13, Y(182), Y(356), roof_h=62, roof_over=3, seed=2, corbel=5, spire_pole=10,
                    wins=[(-4, Y(204), 2, 5), (4, Y(222), 1, 4), (-6, Y(256), 2, 4), (2, Y(290), 2, 5), (-2, Y(326), 1, 3)])
        dormer(gb, X(80), Y(152), w=6, h=6, seed=4)
        # curtain walls with crenels and pinnacles
        wall(gb, X(50), X(68), Y(290), Y(358), seed=3, wins=[(8, Y(306), 1, 3)])
        wall(gb, X(93), X(128), Y(270), Y(358), seed=4, wins=[(6, Y(288), 1, 3), (20, Y(296), 2, 4), (12, Y(322), 1, 3)])
        pinnacle(gb, X(110), Y(270), 12, w=3)
        # chapel: gable, pinnacles, flying buttress, lancet windows
        gable(gb, X(158), X(194), Y(238), Y(210), Y(356), seed=5)
        pinnacle(gb, X(158), Y(240), 22, w=4)
        pinnacle(gb, X(194), Y(240), 22, w=4)
        for wx in (163, 170, 182, 189):
            window(gb, X(wx), Y(286), 2, 8, seed=wx)
        flying_buttress(gb, X(193), Y(264), X(203), Y(292), Y(356))
        # keep: square, corner to the viewer, tall spire that cuts the moon
        square_tower(gb, X(128), X(156), Y(162), Y(360), roof_h=84, roof_over=3, seed=6, spire=12,
                     wins=[(5, Y(180), 1, 4), (22, Y(180), 1, 4), (5, Y(206), 2, 5), (21, Y(206), 2, 5),
                           (9, Y(240), 2, 7), (17, Y(240), 2, 7), (5, Y(276), 1, 4), (22, Y(276), 1, 4),
                           (12, Y(306), 2, 6)])
        dormer(gb, X(137), Y(124), w=5, h=5, seed=8)
        dormer(gb, X(148), Y(124), w=5, h=5, seed=9)
        for (bx, side) in [(128, -1), (156, 1)]:
            round_tower(gb, X(bx), 3, Y(214), Y(226), roof_h=14, roof_over=1, seed=7 + bx, spire_pole=3)
            cm = poly_mask(LH, LW, [(X(bx - 3), Y(226)), (X(bx + 3), Y(226)), (X(bx), Y(234))])
            gb.put(cm, M_STONE, 0.8, np.array([0.3 * side, 0.5, 0.8], np.float32))
        # right round tower
        round_tower(gb, X(212), 11, Y(204), Y(358), roof_h=54, roof_over=3, seed=8, corbel=4, spire_pole=8,
                    wins=[(-3, Y(224), 1, 4), (3, Y(246), 2, 5), (-5, Y(280), 1, 3), (1, Y(310), 2, 4)])
        dormer(gb, X(212), Y(174), w=5, h=5, seed=10)
        # far right square tower
        square_tower(gb, X(232), X(248), Y(248), Y(356), roof_h=36, roof_over=2, seed=9, spire=6,
                     wins=[(3, Y(266), 1, 3), (11, Y(266), 1, 3), (7, Y(296), 2, 4)])
        wall(gb, X(222), X(232), Y(300), Y(356), seed=10, crenels=True)
        # lower terrace wall in front of everything
        wall(gb, X(36), X(250), Y(338), Y(370), seed=14, crenels=True,
             wins=[(30, Y(350), 1, 2), (150, Y(348), 1, 2), (182, Y(352), 1, 2)])
        for px in (36, 96, 160, 250):
            round_tower(gb, X(px), 4, Y(332), Y(372), roof_h=10, roof_over=1, seed=30 + px, spire_pole=2)
        # gatehouse
        wall(gb, X(100), X(124), Y(334), Y(374), seed=11, crenels=True)
        g_arch = arch_mask(LH, LW, X(106), X(118), Y(356), Y(374), r_scale=0.7)
        gb.mat[g_arch] = M_DARK
        portc = g_arch & (((gb.xx.astype(int)) % 2 == 0) | ((gb.yy.astype(int)) % 3 == 0))
        idx = len(gb.wins)
        gb.wins.append((portc, 999, 0.5))
        gb.win_mask |= portc
        gb.win_id[portc] = idx
        round_tower(gb, X(100), 5, Y(328), Y(376), roof_h=13, seed=12, spire_pole=3)
        round_tower(gb, X(124), 5, Y(328), Y(376), roof_h=13, seed=13, spire_pole=3)
        self.flags = [(X(80), Y(182 - 62 - 10)), (X(142), Y(162 - 84 - 12)), (X(212), Y(204 - 54 - 8))]
        self.gb_castle = gb

    def build_crag(self):
        gb = GBuf(LH, LW)
        X = lambda x: x + OX
        Y = lambda y: y + OY
        rng = np.random.default_rng(21)
        top = [(X(30), Y(362)), (X(70), Y(356)), (X(120), Y(364)), (X(170), Y(356)), (X(230), Y(354)), (X(256), Y(364))]
        right = [(X(258), Y(380)), (X(244), Y(398)), (X(238), Y(420)), (X(222), Y(446)), (X(214), Y(476)), (X(200), Y(520)), (X(194), Y(560))]
        left = [(X(96), Y(560)), (X(88), Y(512)), (X(70), Y(476)), (X(60), Y(446)), (X(48), Y(418)), (X(40), Y(394)), (X(30), Y(378))]
        pts = top + right + left
        jag = []
        for i in range(len(pts)):
            a = np.array(pts[i], float)
            b = np.array(pts[(i + 1) % len(pts)], float)
            for k in range(6):
                p = a + (b - a) * k / 6
                jag.append((p[0] + rng.normal(0, 1.8), p[1] + rng.normal(0, 1.8)))
        crag = poly_mask(LH, LW, jag)
        cliff = poly_mask(LH, LW, [(0, Y(380)), (X(8), Y(376)), (X(18), Y(386)), (X(24), Y(410)), (X(20), Y(460)), (X(28), Y(560)), (0, Y(560))])
        rock = crag | cliff
        h, w = LH, LW
        yy, xx = gb.yy, gb.xx
        n_pts = 900
        pts_v = np.stack([rng.uniform(0, w, n_pts), rng.uniform(Y(340), h, n_pts)], 1).astype(np.float32)
        best = np.full((h, w), 1e9, np.float32)
        second = np.full((h, w), 1e9, np.float32)
        cid = np.zeros((h, w), np.int32)
        for i, (px, py) in enumerate(pts_v):
            d = ((xx - px) * 1.7) ** 2 + ((yy - py) * 0.45) ** 2
            upd = d < best
            second = np.where(upd, best, np.minimum(second, d))
            cid = np.where(upd, i, cid)
            best = np.where(upd, d, best)
        edge = (np.sqrt(second) - np.sqrt(best)) < 1.0
        nrand = rng.normal(0, 1, (n_pts, 3)).astype(np.float32)
        nrand[:, 0] *= 1.2
        nrand[:, 2] = np.abs(nrand[:, 2]) + 1.0
        nrand[:, 1] = nrand[:, 1] * 0.5 - 0.35
        nrand /= np.linalg.norm(nrand, axis=1, keepdims=True)
        n = nrand[cid]
        a = 0.85 + 0.12 * rng.uniform(-1, 1, n_pts).astype(np.float32)[cid]
        a = np.where(edge, 0.55, a)
        a *= np.clip(1.05 - (yy - Y(370)) / 160.0, 0.35, 1.0)
        gb.put(rock, M_ROCK, a, n)
        # long thin bridge on tall arches, from the left cliff to the gate
        by0, by1 = Y(372), Y(377)
        deck = (xx >= X(10)) & (xx < X(104)) & (yy >= by0) & (yy < by1)
        gb.put(deck, M_STONE, 0.9, np.array([0.0, -0.3, 0.95], np.float32))
        par = (xx >= X(10)) & (xx < X(104)) & (yy >= by0 - 2) & (yy < by0) & (((xx.astype(int)) % 4) < 2)
        gb.put(par, M_STONE, 0.95, np.array([0.2, -0.5, 0.84], np.float32))
        for (ax0, ax1) in [(X(24), X(44)), (X(48), X(68)), (X(72), X(92))]:
            span = (xx >= ax0 - 4) & (xx < ax1) & (yy >= by1) & (yy < Y(480))
            hole = arch_mask(LH, LW, ax0, ax1, by1 + 9, Y(520), r_scale=0.5)
            body = span & ~hole
            nn = np.zeros((h, w, 3), np.float32)
            nn[..., 0] = np.where(xx < ax0, 0.7, 0.1)
            nn[..., 2] = 0.8
            nn[..., 1] = np.where((yy > by1 + 6) & (xx >= ax0), 0.4, 0.0)
            gb.put(body, M_STONE, 0.8, nn / np.linalg.norm(nn, axis=2, keepdims=True))
        self.gb_crag = gb

    def build_forest(self):
        rng = np.random.default_rng(31)
        bands = []
        h, w = LH, LW
        for k, (y_base, hmin, hmax, dens) in enumerate([(OY + 452, 8, 20, 7)]):
            m = np.zeros((h, w), np.uint8)
            x = -10.0
            while x < w + 10:
                th = rng.uniform(hmin, hmax)
                tw = th * rng.uniform(0.30, 0.42)
                ytop = y_base - th + rng.normal(0, 4)
                tiers = int(rng.integers(4, 7))
                for t_ in range(tiers):
                    u = t_ / tiers
                    yt = ytop + (th * 0.9) * u
                    half = tw * (0.25 + 0.75 * (u + 1 / tiers)) * 0.5
                    pts = [(x, yt), (x - half, yt + th / tiers * 1.7), (x - half * 0.4, yt + th / tiers * 1.4),
                           (x + half * 0.4, yt + th / tiers * 1.4), (x + half, yt + th / tiers * 1.7)]
                    cv2.fillPoly(m, [np.round(np.array(pts)).astype(np.int32)], 1, lineType=cv2.LINE_8)
                cv2.line(m, (int(x), int(ytop)), (int(x), int(ytop) - 2), 1, 1)
                x += rng.uniform(dens * 0.6, dens * 1.4)
            m[int(y_base) - 2:int(y_base) + 6, :] = 1
            bands.append(m.astype(bool))
        self.forest = bands

    def build_tree(self):
        """gnarled dead tree framing the left side"""
        rng = np.random.default_rng(44)
        lines = []
        base = (OX + 6, LH + 4)
        # trunk curving up and leaning right
        trunk = bezier(base, (OX + 2, OY + 330), (OX + 30, OY + 200), (OX + 22, OY + 120), n=60)
        thick = np.linspace(11, 4, len(trunk))
        for i in range(len(trunk) - 1):
            lines.append(([trunk[i], trunk[i + 1]], int(thick[i])))
        # main branches
        specs = [(OY + 140, -0.55, 70, 4), (OY + 180, -0.15, 60, 3), (OY + 230, 0.25, 40, 3), (OY + 128, -1.35, 55, 3), (OY + 260, -0.9, 30, 2)]
        for (yb, ang, L, th) in specs:
            i = int(np.argmin(np.abs(trunk[:, 1] - yb)))
            tree_branches(rng, trunk[i, 0], trunk[i, 1], ang, L * 0.45, th, 5, lines)
        tree_branches(rng, trunk[-1, 0], trunk[-1, 1], -1.2, 30, 3, 5, lines)
        m = np.zeros((LH, LW), np.uint8)
        for pts, th in lines:
            p = np.round(np.asarray(pts)).astype(np.int32)
            cv2.polylines(m, [p], False, 1, thickness=max(1, th), lineType=cv2.LINE_8)
        self.tree = m.astype(bool)

    def build_fence(self):
        h, w = LH, LW
        m = np.zeros((h, w), np.uint8)
        y_rail1, y_rail2, y_top = LH - 22, LH - 44, LH - 66
        for x in range(OX + 30, LW + 10, 13):
            cv2.line(m, (x, LH), (x, y_top + 6), 1, 2)
            # fleur-de-lis spear tip
            pts = [(x, y_top - 4), (x - 3, y_top + 2), (x, y_top + 6), (x + 3, y_top + 2)]
            cv2.fillPoly(m, [np.array(pts, np.int32)], 1, lineType=cv2.LINE_8)
            for side in (-1, 1):
                p = np.round(np.array(scroll(x + side * 3, y_top + 5, 2.0, 0.9, ang0=math.pi / 2, direction=-side, n=10))).astype(np.int32)
                cv2.polylines(m, [p], False, 1, 1, lineType=cv2.LINE_8)
            # scroll between bars
            p = np.round(np.array(scroll(x + 6, y_rail2 + 10, 3.5, 1.1, ang0=0, direction=1, n=20))).astype(np.int32)
            cv2.polylines(m, [p], False, 1, 1, lineType=cv2.LINE_8)
        cv2.line(m, (0, y_rail1), (w, y_rail1), 1, 2)
        cv2.line(m, (0, y_rail2), (w, y_rail2), 1, 2)
        self.fence = m.astype(bool)

    def build_sky(self):
        h, w = LH, LW
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        self.moon_c = (OX + 184, OY + 112)
        self.moon_r = 44
        mx, my = self.moon_c
        d = np.sqrt((xx + 0.5 - mx) ** 2 + (yy + 0.5 - my) ** 2)
        grad = (yy / h) * 0.55
        glow = 0.75 * np.exp(-np.clip(d - self.moon_r, 0, None) / 60.0) + 0.25 * np.exp(-np.clip(d - self.moon_r, 0, None) / 170.0)
        self.sky_v = np.clip(0.06 + grad + glow * 0.55, 0, 1).astype(np.float32)
        self.sky_d = d
        rng = np.random.default_rng(5)
        st = []
        for i in range(160):
            x, y = rng.uniform(0, w), rng.uniform(0, h * 0.75)
            if math.hypot(x - mx, y - my) < self.moon_r + 26:
                continue
            st.append((x, y, rng.uniform(0.3, 1.0), rng.uniform(0, 6.28), rng.random() < 0.08))
        self.stars = st
        b, mm = moon_sprite(self.moon_r, seed=11)
        self.moon_b, self.moon_m = b, mm
        self.cloud_tex = [cv2.resize(fbm(160, 200, 20, 5, 61, tile_x=True), (600, 160), interpolation=cv2.INTER_CUBIC),
                          cv2.resize(fbm(120, 200, 16, 5, 62, tile_x=True), (600, 120), interpolation=cv2.INTER_CUBIC)]

    def build(self):
        self.build_sky()
        self.build_castle()
        self.build_crag()
        self.build_forest()
        self.build_tree()
        self.build_fence()
        self.cache = {}
        rngw = np.random.default_rng(13)
        self.wins = []
        for (m, sd, lv) in self.gb_castle.wins:
            if sd == 999:
                self.wins.append((m, sd, lv, 1))
            elif m.sum() > 20:          # rose window: deep stained-glass glow
                self.wins.append((m, sd, 0.45, 1))
            elif rngw.random() < 0.62:
                self.wins.append((m, sd, lv * rngw.uniform(0.55, 1.0), 1))
        for (m, sd, lv) in self.gb_back.wins:
            if rngw.random() < 0.6:
                self.wins.append((m, sd, lv * 0.6, 0))
        rng = np.random.default_rng(77)
        # windows light up in waves on the beats of bars 8-11 (the castle awakens)
        order = sorted(range(len(self.wins)), key=lambda i: rng.random())
        self.win_on = {}
        for k, i in enumerate(order):
            self.win_on[i] = tbeat(32 + (k * 15.0 / len(order)) // 0.5 * 0.5)

    def shaded(self, variant):
        if variant in self.cache:
            return self.cache[variant]
        P = PALS[variant]
        if variant == 'dawn':
            L = (0.55, -0.25, -0.35)
            kw = dict(amb=0.16, fill_up=0.20, rim=0.65, rim_dir=(0.9, -0.3, -0.1), dither_k=0.3)
        else:
            L = (0.88, -0.38, 0.22)
            kw = dict(amb=0.04, fill_up=0.08, rim=0.40, rim_dir=(0.97, -0.2, -0.05), dither_k=0.25, lit_k=0.72)
        castle, cm = shade_gbuf(self.gb_castle, P, L, **kw)
        back, bm = shade_gbuf(self.gb_back, P, L, **kw)
        crag, rm = shade_gbuf(self.gb_crag, P, L, **dict(kw, amb=kw['amb'] * 0.8))
        # haze the back layer toward the sky colour behind it
        sky = self.sky_rgb(variant)
        back = back * 0.62 + sky * 0.38
        back = snap(back, np.concatenate([P[M_STONE], P[M_ROOF], P['sky']]), bayer_map(LH, LW, B4), 0.5)
        self.cache[variant] = (castle, cm, crag, rm, back, bm)
        return self.cache[variant]

    def sky_rgb(self, variant):
        P = PALS[variant]
        v = self.sky_v
        if variant == 'dawn':
            yy = np.mgrid[0:LH, 0:LW][0].astype(np.float32)
            v = np.clip(0.02 + (yy / LH) ** 1.4 * 1.05, 0, 1)
        idx = quant(v, len(P['sky']), bayer_map(LH, LW, B4))
        return P['sky'][idx]


def layer_blit(dst, src, mask, dx, dy):
    """blit a padded layer (LH,LW) to the screen with camera offset (dx,dy) in screen px"""
    blit(dst, src, mask, -OX - int(round(dx)), -OY - int(round(dy)))


class CastleScene:
    """renders the castle hero shot. cam=(x,y) camera offset in screen px (applied with parallax)."""

    def __init__(self):
        self.a = CastleArt()
        self.sky_cache = {}
        rng = np.random.default_rng(91)
        # bat flock circling the towers
        self.flock = [(rng.uniform(0, 6.28), rng.uniform(0.6, 1.4), rng.uniform(20, 90), rng.uniform(0.5, 1.0), rng.uniform(0, 1), rng.uniform(-1, 1))
                      for _ in range(26)]

    def sky_img(self, variant):
        if variant in self.sky_cache:
            return self.sky_cache[variant]
        P = PALS[variant]
        a = self.a
        thr = bayer_map(LH, LW, B4)
        v = a.sky_v
        if variant == 'dawn':
            yy = np.mgrid[0:LH, 0:LW][0].astype(np.float32)
            v = np.clip(0.02 + (yy / LH) ** 1.4 * 1.05, 0, 1)
        idx = quant(v, len(P['sky']), thr)
        img = P['sky'][idx]
        self.sky_cache[variant] = img
        return img

    def draw_clouds(self, base, t, variant, dx, dy, layer=0, speed=4.0, y0=40, thick=150, thr0=0.52, alpha_fn=None, k_parallax=0.15):
        P = PALS[variant]
        tex = self.a.cloud_tex[layer]
        th, tw = tex.shape
        off = int(t * speed)
        cols = (np.arange(W) + off + int(dx * k_parallax)) % tw
        sub = tex[:, cols]
        sy0 = int(y0 - dy * k_parallax)
        mx, my = self.a.moon_c[0] - OX - dx * 0.05, self.a.moon_c[1] - OY - dy * 0.05
        yy, xx = np.mgrid[0:th, 0:W].astype(np.float32)
        yy_s = yy + sy0
        # density with vertical envelope
        env = np.sin(np.clip(yy / th, 0, 1) * math.pi) ** 0.8
        D = sub * env
        mask = D > thr0 * env.max() * 0.95 + (1 - env) * 0.2
        mask = D > thr0
        # light from the moon: compare density toward the moon
        vx, vy = mx - (xx + 0.5), my - (yy_s + 0.5)
        dist = np.sqrt(vx * vx + vy * vy) + 1e-3
        ux, uy = vx / dist, vy / dist
        sx = np.clip(np.round(xx + ux * 3).astype(int), 0, W - 1)
        syy = np.clip(np.round(yy + uy * 3).astype(int), 0, th - 1)
        Dn = D[syy, sx]
        rim = np.clip((D - Dn) * 6.0, 0, 1)
        prox = np.exp(-np.clip(dist - self.a.moon_r, 0, None) / 70.0)
        v = 0.10 + 0.55 * prox + 0.5 * rim * (0.35 + 0.65 * prox) - 0.25 * np.clip((D - thr0) * 3, 0, 1)
        if variant == 'dawn':
            v = 0.25 + 0.55 * (yy_s / H) + 0.4 * rim
        ramp = P['cloud']
        idx = quant(np.clip(v, 0, 1), len(ramp), soften_thr(bayer_map(th, W, B4, off % 4, 0), 0.7))
        img = ramp[idx]
        ys = slice(max(0, sy0), min(H, sy0 + th))
        ty = slice(max(0, -sy0), max(0, -sy0) + (ys.stop - ys.start))
        if ys.stop > ys.start:
            m = mask[ty]
            region = base[ys]
            region[m] = img[ty][m]
        return mask, sy0

    def render(self, cv, t, variant='night', cam=(0.0, 0.0), win_t0=None, flock=True, flags=True, windows_all=False,
               fence=True, tree=True, crumble=None, extra_bats=None):
        a = self.a
        P = PALS[variant]
        cx, cy = cam
        castle, cm, crag, rm, back, bm = a.shaded(variant)
        # sky
        sky = self.sky_img(variant)
        blit(cv.base, sky, None, -OX - int(round(cx * 0.03)), -OY - int(round(cy * 0.03)))
        # stars
        if variant != 'dawn':
            for (x, y, b, ph, big) in a.stars:
                tw = 0.6 + 0.4 * math.sin(t * (1.5 + b * 2) + ph)
                X = int(x - OX - cx * 0.03)
                Yy = int(y - OY - cy * 0.03)
                if 0 <= X < W and 0 <= Yy < H:
                    lv = int(np.clip(b * tw * 4.0 + 6, 0, len(P['sky']) - 1))
                    cv.base[Yy, X] = P['sky'][lv]
                    if big and tw > 0.7:
                        for (ddx, ddy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            if 0 <= X + ddx < W and 0 <= Yy + ddy < H:
                                cv.base[Yy + ddy, X + ddx] = P['sky'][min(len(P['sky']) - 1, lv - 2)]
        # moon
        mx = a.moon_c[0] - OX - cx * 0.05
        my = a.moon_c[1] - OY - cy * 0.05
        if variant == 'dawn':
            my += 0
        mb, mm = a.moon_b, a.moon_m
        ramp = P['moon']
        midx = quant(mb, len(ramp), soften_thr(bayer_map(mb.shape[0], mb.shape[1], B4), 0.5))
        mimg = ramp[midx]
        mx0 = int(round(mx - mb.shape[1] / 2))
        my0 = int(round(my - mb.shape[0] / 2))
        blit(cv.base, mimg, mm, mx0, my0)
        ge = np.zeros(mb.shape + (3,), np.float32)
        ge[mm] = P['moonglow'] * (0.10 if variant != 'dawn' else 0.03)
        add_into(cv.emis, ge, mx0, my0)
        # dawn: the sun breaking the horizon behind the crag
        if variant == 'dawn':
            u = clamp((t - 98.17) / (104.12 - 98.17))
            sx_, sy_ = 150.0, 330.0 - 40.0 * u
            if not hasattr(self, '_gyy'):
                self._gyy, self._gxx = np.mgrid[0:H, 0:W].astype(np.float32)
            d = np.sqrt((self._gxx + 0.5 - sx_) ** 2 + (self._gyy + 0.5 - sy_) ** 2)
            halo = np.exp(-np.clip(d - 14, 0, None) / 55.0) * (0.5 + 0.5 * u)
            hm = halo > bayer_map(H, W, B4) * 0.9 + 0.08
            lv = np.clip((halo * 4).astype(int) + 7, 0, len(P['sky']) - 1)
            cv.base[hm] = np.maximum(cv.base[hm], P['sky'][lv][hm])
            disc = d <= 14
            cv.base[disc] = np.array([1.0, 0.95, 0.80], np.float32)
            cv.base[disc & (d > 12)] = np.array([1.0, 0.82, 0.55], np.float32)
            sun_em = np.zeros((H, W, 3), np.float32)
            sun_em[disc] += np.array([1.0, 0.7, 0.35], np.float32) * 0.5
            sun_em += (halo * 0.08)[..., None] * np.array([1.0, 0.6, 0.3], np.float32)
        else:
            sun_em = None
        # high clouds drifting across the moon
        self.draw_clouds(cv.base, t, variant, cx, cy, layer=0, speed=5.0, y0=40, thr0=0.55)
        self.draw_clouds(cv.base, t + 40, variant, cx, cy, layer=1, speed=9.0, y0=190, thr0=0.58, k_parallax=0.25)
        bg_copy = cv.base.copy() if (crumble is not None or sun_em is not None) else None
        # castle: back (hazed) layer, then the front
        layer_blit(cv.base, back, bm, cx * 0.30, cy * 0.30)
        layer_blit(cv.base, castle, cm, cx * 0.35, cy * 0.35)
        # windows
        wl = P['win']
        for i, (m, seed, lvl0, front) in enumerate(a.wins):
            kpar = 0.35 if front else 0.30
            on_t = a.win_on.get(i, 0) if win_t0 is None else win_t0
            if windows_all:
                on = 1.0
            else:
                on = clamp((t - on_t) / 0.08) if t >= on_t else 0.0
            if on <= 0:
                continue
            fl = 0.85 + 0.15 * fbm1(t * 3 + seed * 0.37, seed)
            lv = int(np.clip(round((2.2 + 2.6 * lvl0 * fl) * on), 0, len(wl) - 1))
            ys, xs = np.nonzero(m)
            X = xs - OX - int(round(cx * kpar))
            Yy = ys - OY - int(round(cy * kpar))
            ok = (X >= 0) & (X < W) & (Yy >= 0) & (Yy < H)
            if lv > 0:
                cv.base[Yy[ok], X[ok]] = wl[lv]
                cv.emis[Yy[ok], X[ok]] += P['glowcol'] * 0.22 * on * lvl0
        # flags on the spires
        if flags:
            for (fx, fy) in a.flags:
                X = int(fx - OX - cx * 0.35)
                Yy = int(fy - OY - cy * 0.35)
                for j in range(9):
                    wave = math.sin(t * 6 - j * 0.7) * (j / 9) * 2.0
                    hgt = 3 - int(j / 4)
                    for k in range(hgt):
                        px, py = X + 1 + j, Yy + k + int(round(wave))
                        if 0 <= px < W and 0 <= py < H:
                            cv.base[py, px] = P[M_METAL][1 if k == hgt - 1 else 2]
        # the castle crumbling: fragments leave their place and fall into the mist
        if crumble is not None:
            gone, moving = crumble.draw(cv, t, cx, cy)
            cv.base[gone] = bg_copy[gone]
            cv.emis[gone] = 0
            for (X, Y, col, u) in moving:
                ok = (X >= 0) & (X < W) & (Y >= 0) & (Y < H)
                cv.base[Y[ok], X[ok]] = col[ok]
        # crag + bridge
        layer_blit(cv.base, crag, rm, cx * 0.45, cy * 0.45)
        if sun_em is not None:
            open_sky = np.all(np.abs(cv.base - bg_copy) < 1e-4, axis=2)
            cv.emis += sun_em * open_sky[..., None]
        # sea of mist swallowing the crag's foot
        self.draw_mist_sea(cv, t, variant, cx, cy)
        # forest tops emerging from the mist (far hazy band, near dark band)
        tr = P['tree']
        for k, m in enumerate(a.forest):
            col = P['mist'][0]
            layer_blit(cv.base, np.broadcast_to(col, m.shape + (3,)), m, cx * 0.7, cy * 0.7)
        self.draw_mist(cv, t, variant, cx, cy, y0=444, hgt=40, k_par=0.8, speed=12, density=0.40, seed_layer=1)
        if fence:
            layer_blit(cv.base, np.broadcast_to(tr[0], a.fence.shape + (3,)), a.fence, cx * 1.15, cy * 1.15)
        if tree:
            layer_blit(cv.base, np.broadcast_to(tr[0], a.tree.shape + (3,)), a.tree, cx * 1.3, cy * 1.3)
        # bats circling the towers
        if flock:
            for (ph, sp, rad, sz, ph2, tilt) in self.flock:
                ang = ph + t * sp * 0.9
                bx = 160 + math.cos(ang) * (36 + rad * 0.7) - cx * 0.35
                by = 128 + math.sin(ang) * (16 + rad * 0.25) + math.sin(t * 2 + ph2 * 6) * 6 + tilt * 22 - cy * 0.35
                span = 5 + sz * 4
                draw_bat(cv.base, bx, by, span, (t * 7 * sp + ph2) % 1, tr[0])

    def draw_mist(self, cv, t, variant, cx, cy, y0, hgt, k_par, speed, density, seed_layer):
        P = PALS[variant]
        if not hasattr(self, 'mist_tex'):
            self.mist_tex = [fbm(100, 540, 22, 4, 300 + i, tile_x=True) for i in range(2)]
        tex = self.mist_tex[seed_layer]
        off = int(t * speed + cx * k_par)
        cols = (np.arange(W) + off) % tex.shape[1]
        sub = tex[:hgt, cols]
        env = np.sin(np.linspace(0, math.pi, hgt))[:, None] ** 0.7
        a_ = np.clip((sub * env - density * 0.75) * 3.2, 0, 1)
        sy0 = int(y0 - cy * k_par)
        thr = bayer_map(hgt, W, B4, off % 4, 0)
        m = a_ > thr * 0.9 + 0.05
        lvl = np.clip((a_ * 3.5).astype(int), 0, len(P['mist']) - 1)
        img = P['mist'][lvl]
        ys0 = max(0, sy0)
        ys1 = min(H, sy0 + hgt)
        if ys1 > ys0:
            mm = m[ys0 - sy0:ys1 - sy0]
            reg = cv.base[ys0:ys1]
            reg[mm] = img[ys0 - sy0:ys1 - sy0][mm]

    def draw_mist_sea(self, cv, t, variant, cx, cy):
        P = PALS[variant]
        if not hasattr(self, 'sea_tex'):
            self.sea_tex = fbm(140, 540, 26, 4, 404, tile_x=True)
        tex = self.sea_tex
        off = int(t * 4 + cx * 0.5)
        cols = (np.arange(W) + off) % tex.shape[1]
        y0 = int(436 - cy * 0.5)
        hh = H - y0 + 8
        if hh <= 0:
            return
        yy = np.arange(hh)[:, None].astype(np.float32)
        sub = tex[np.clip(yy.astype(int), 0, tex.shape[0] - 1)[:, 0]][:, cols]
        surf = 6 + 16 * (tex[20, cols][None, :])   # billowing top edge
        dens = np.clip((yy - surf + 8) / 30.0, 0, 1) * (0.55 + 0.6 * sub)
        v = np.clip(0.35 + 0.55 * dens - 0.15 * np.clip((yy - 30) / 40, 0, 1), 0, 1)
        thr = bayer_map(hh, W, B4, off % 4, 0)
        m = dens > thr * 0.8 + 0.1
        lvl = quant(v, len(P['mist']), soften_thr(thr, 0.8))
        img = P['mist'][lvl]
        ys0 = max(0, y0)
        ys1 = min(H, y0 + hh)
        if ys1 > ys0:
            mm = m[ys0 - y0:ys1 - y0]
            reg = cv.base[ys0:ys1]
            reg[mm] = img[ys0 - y0:ys1 - y0][mm]


class Crumble:
    """the castle breaking into falling fragments (dawn)"""

    def __init__(self, scene, variant='dawn', t_start=99.99, t_end=104.0, seed=5):
        a = scene.a
        castle, cm, crag, rm, back, bm = a.shaded(variant)
        rng = np.random.default_rng(seed)
        self.frags = []
        for (img, m, kpar, layer) in [(back, bm, 0.30, 0), (castle, cm, 0.35, 1)]:
            ys, xs = np.nonzero(m)
            if len(ys) == 0:
                continue
            # voronoi-ish cells: jittered grid ids
            cell = 7
            jx = (xs + (rng.random(len(xs)) * 0)).astype(int)
            gx = (xs + ((ys // cell) % 2) * 3) // cell
            gy = ys // cell
            key = gx * 1000 + gy
            order = np.argsort(key, kind='stable')
            keys = key[order]
            splits = np.nonzero(np.diff(keys))[0] + 1
            groups = np.split(order, splits)
            ymin, ymax = ys.min(), ys.max()
            for g in groups:
                gy_ = ys[g]
                gx_ = xs[g]
                cyf = gy_.mean()
                # top of the castle goes first
                u = (cyf - ymin) / max(1, (ymax - ymin))
                ts = t_start + (t_end - t_start - 1.2) * (u ** 0.8) + rng.uniform(0, 0.5) + (0.25 if layer == 0 else 0)
                self.frags.append((ts, gx_, gy_, img[gy_, gx_], kpar, rng.uniform(-14, 14), rng.uniform(0.6, 1.3)))
        self.t_start = t_start

    def draw(self, cv, t, cx, cy, bg_fn=None):
        """returns a mask of castle pixels that have left their place (to be replaced by sky)"""
        gone = np.zeros((H, W), bool)
        moving = []
        for (ts, gx_, gy_, col, kpar, vx, gmul) in self.frags:
            u = t - ts
            X = gx_ - OX - int(round(cx * kpar))
            Y = gy_ - OY - int(round(cy * kpar))
            if u <= 0:
                continue
            ok = (X >= 0) & (X < W) & (Y >= 0) & (Y < H)
            gone[Y[ok], X[ok]] = True
            dy = 0.5 * 260 * gmul * u * u
            dx = vx * u
            moving.append((X + int(round(dx)), Y + int(round(dy)), col, u))
        return gone, moving
