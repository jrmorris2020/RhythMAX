"""DRACULA'S CASTLE v2: a towering gothic megastructure crowning a crag that plunges to the
forest floor. Storm sky, giant moon behind the keep's needle spire, lightning, bats.
World is 302 x 800; the camera tilts from the spires down to the forest."""
import math
import numpy as np
import cv2
from core import *
from art import *
from kit import *
from kit import _norm

OX = 16
CWW, CWH = W + 2 * OX, 800
X = lambda x: x + OX

PALS2 = {
    'night': {
        'sky': pal('#020210', '#05051c', '#08092a', '#0c0f3a', '#11164c', '#171f60', '#1f2a75', '#29378a', '#35469e', '#4458b0', '#5a6ec2'),
        'cloud': pal('#06081e', '#0b0f2c', '#11183c', '#18214e', '#212c62', '#2c3a78', '#3a4a8e', '#4e60a6', '#687cbc', '#8c9ed2', '#bac6ea'),
        'moon': pal('#6c6a7a', '#9a96a0', '#c4bfbe', '#e0dacc', '#f2ecd8', '#fdf8ea', '#fffef8'),
        M_STONE: pal('#07050f', '#0e0919', '#170e25', '#211432', '#2d1b41', '#3b2352', '#4c2c62', '#5f3772', '#754381', '#8d5190', '#a8629e', '#c477ac'),
        M_ROOF: pal('#030a0c', '#061214', '#0a1b1d', '#0f2628', '#153234', '#1c3f40', '#254d4d', '#305d5a', '#3d6e68', '#4e8178', '#67988a'),
        M_TRIM: pal('#0d0a18', '#1a1228', '#281a38', '#38244a', '#4a305c', '#5e3d6e', '#764c80', '#905e90', '#ad74a2', '#c98cb4'),
        M_ROCK: pal('#060407', '#0c080d', '#140d14', '#1d131b', '#271a22', '#33222a', '#402a32', '#4f343b', '#604045', '#744e52', '#8a6062'),
        M_DARK: pal('#040208', '#07040c', '#0a0610'),
        M_METAL: pal('#1a0e06', '#3a220a', '#6a4412', '#a07020', '#d8a842', '#fff0a8'),
        M_MOSS: pal('#04080a', '#08120e', '#0e1c14', '#152818', '#1e361e', '#2a4624', '#38582c'),
        'win': pal('#3a1206', '#7a2e0c', '#c0581a', '#f09038', '#ffc464', '#fff0bc'),
        'glass': [pal('#0a1640', '#1a3a90', '#3a6ad8', '#8ab0ff'), pal('#3a0610', '#8a1420', '#d8343a', '#ff8a7a'), pal('#3a2606', '#8a6010', '#e0a82a', '#fff09a')],
        'tree': pal('#020206', '#04040c', '#070714', '#0b0b1e', '#11122a'),
        'mist': pal('#1a1c48', '#262a5e', '#343a74', '#464e8c', '#5c66a4'),
        'glowcol': np.array([1.0, 0.62, 0.25], np.float32),
        'moonglow': np.array([0.55, 0.60, 0.95], np.float32),
    }
}


def _variant(base, tint, amt, gain, keep=()):
    from scene_hall import tint_pal
    out = {}
    for k, v in base.items():
        if isinstance(v, np.ndarray) and v.ndim == 2:
            out[k] = v if k in keep else tint_pal(v, tint, amt, gain)
        elif isinstance(v, list):
            out[k] = [tint_pal(p, tint, amt, gain) for p in v]
        else:
            out[k] = v
    return out


def _make_variants():
    n = PALS2['night']
    b = _variant(n, (2.0, 0.30, 0.55), 0.88, 1.25)
    b['moon'] = pal('#3a060a', '#6a0e12', '#9a1a18', '#c42c1e', '#e24a26', '#f8783a', '#ffb070')
    b['win'] = pal('#1a0420', '#3a0a46', '#6a1a7a', '#9a40b0', '#c87ae0', '#f0c8ff')
    b['glowcol'] = np.array([0.75, 0.3, 1.0], np.float32)
    b['moonglow'] = np.array([1.0, 0.2, 0.15], np.float32)
    PALS2['blood'] = b
    d = {}
    d['sky'] = pal('#0c1030', '#16184a', '#24205a', '#3a2a68', '#56346e', '#78406e', '#a0506a', '#c86866', '#e8885e', '#fbb46a', '#ffe0a0')
    d['cloud'] = pal('#1c1844', '#2a2050', '#3c285a', '#542e62', '#723868', '#984468', '#c05a66', '#e07c64', '#f8a868', '#ffd896', '#fff0c8')
    d['moon'] = pal('#7a6a8a', '#9a8ca8', '#bab0c4', '#d6cede', '#ece6f0', '#f8f4fa', '#ffffff')
    d[M_STONE] = pal('#0c0718', '#140c24', '#1c1230', '#26183c', '#321e48', '#402654', '#52305e', '#683c66', '#82486c', '#a05a70', '#c06e72', '#dc8a78')
    d[M_ROOF] = pal('#0a0a1c', '#121226', '#1a1a30', '#24223c', '#302a48', '#3e3454', '#50405e', '#664e66', '#80606c', '#9c7472', '#b88a7a')
    d[M_TRIM] = pal('#140c24', '#20142e', '#2e1c3a', '#3e2646', '#503052', '#663c5c', '#804c64', '#9c5e6a', '#bc7470', '#dc9078')
    d[M_ROCK] = pal('#0c0612', '#140a1a', '#1c1022', '#26162a', '#301c32', '#3c243a', '#4a2c40', '#5a3646', '#6e424c', '#865050', '#a06456')
    d[M_DARK] = pal('#0a0616', '#0e0a1c', '#120c22')
    d[M_METAL] = pal('#2a1410', '#5a2a18', '#8a4a24', '#c07a3a', '#f0b060', '#fff0c0')
    d[M_MOSS] = n[M_MOSS]
    d['win'] = pal('#2a1410', '#4a2414', '#6a341a', '#8a4a22', '#a86030', '#c07a40')
    d['glass'] = n['glass']
    d['tree'] = pal('#08061a', '#0e0a22', '#140e2c', '#1c1436', '#2a1e44')
    d['mist'] = pal('#5a4a78', '#7a5e86', '#9e7490', '#c48c94', '#e8aa9c')
    d['glowcol'] = np.array([1.0, 0.7, 0.4], np.float32)
    d['moonglow'] = np.array([1.0, 0.75, 0.55], np.float32)
    PALS2['dawn'] = d


_make_variants()


class Castle2:
    def __init__(self):
        self.build()

    # ------------------------------------------------------------------ architecture
    def build(self):
        h, w = CWH, CWW
        # ---------- back layer: a skyline of spires and roofs behind the main mass
        gb = GB(h, w, seed=11)
        gb.hall(X(8), X(262), 236, 340, roof_h=20, dormers=0, chimneys=((X(60), 10), (X(214), 12)))
        for (cx, yb, yt, bw) in [(X(24), 250, 128, 10), (X(76), 214, 70, 12), (X(110), 230, 120, 8),
                                 (X(212), 210, 96, 12), (X(254), 250, 150, 10), (X(168), 240, 150, 8)]:
            gb.square_tower(cx - bw / 2, cx + bw / 2, yb - 30, yb + 60, seed=int(cx))
            gb.spire(cx, bw + 2, yb - 30, yt, crockets=True, cross=(bw >= 10), seed=int(cx))
        self.gb_back = gb
        # ---------- front layer
        gb = GB(h, w, seed=21)
        # crag first (so the architecture sits in front of it)
        crag_pts = [(X(-20), 372), (X(10), 362), (X(60), 368), (X(120), 360), (X(180), 366), (X(240), 360), (X(262), 372),
                    (X(258), 404), (X(250), 440), (X(244), 474), (X(248), 520), (X(238), 560), (X(250), 600), (X(266), 640),
                    (X(290), 690), (CWW + 10, 720), (CWW + 10, h + 10), (-10, h + 10), (-10, 704), (X(4), 664), (X(24), 612),
                    (X(36), 562), (X(26), 520), (X(32), 470), (X(20), 424), (X(-20), 400)]
        rng = np.random.default_rng(3)
        jag = []
        for i in range(len(crag_pts)):
            a_ = np.array(crag_pts[i], float)
            b_ = np.array(crag_pts[(i + 1) % len(crag_pts)], float)
            for k in range(5):
                p = a_ + (b_ - a_) * k / 5
                jag.append((p[0] + rng.normal(0, 2.0), p[1] + rng.normal(0, 2.0)))
        crag = poly_mask(h, w, jag)
        self.crag_mask = crag
        ra, rn = rock_mass(h, w, crag, 31, mass_w=46.0)
        # darker toward the base, lighter where the moon catches the upper crag
        ra *= np.clip(1.08 - (gb.yy - 380) / 700.0, 0.55, 1.05)
        gb.put(crag, M_ROCK, ra, rn)
        # moss in the crevices low on the crag
        moss = crag & (fbm(h, w, 5, 3, 41) > 0.70) & (gb.yy > 500) & (rn[..., 1] < -0.25)
        gb.put(moss, M_MOSS, 0.9, rn)
        # zig-zag path carved into the crag, with lanterns
        self.lanterns = []
        path = [(X(150), 700), (X(208), 660), (X(96), 610), (X(214), 556), (X(84), 506), (X(196), 452), (X(170), 432)]
        pm = np.zeros((h, w), np.uint8)
        for i in range(len(path) - 1):
            cv2.line(pm, (int(path[i][0]), int(path[i][1])), (int(path[i + 1][0]), int(path[i + 1][1])), 1, 2)
            self.lanterns.append(((path[i][0] + path[i + 1][0]) / 2, (path[i][1] + path[i + 1][1]) / 2 - 3))
        pm = pm.astype(bool) & crag
        gb.put(pm, M_ROCK, 0.7, (0.0, -0.95, 0.3))
        edge = cv2.dilate(pm.astype(np.uint8), np.ones((2, 1), np.uint8)).astype(bool) & ~pm & crag
        gb.mat[np.roll(pm, 1, 0) & crag & ~pm] = M_DARK
        # base gate at the foot of the crag
        gb.wall(X(132), X(170), 672, 706, crenel=True)
        ga = arch_mask(h, w, X(144), X(158), 690, 706, r_scale=0.6)
        gb.mat[ga] = M_DARK
        gb.wins.append((ga & (((gb.xx.astype(int)) % 2 == 0) | ((gb.yy.astype(int)) % 3 == 0)), 999, 0.6, 'warm'))
        gb.round_tower(X(132), 5, 664, 708, roof_h=14, seed=5)
        gb.round_tower(X(170), 5, 664, 708, roof_h=14, seed=6)
        # high bridge from the left void into the castle
        by = 398
        deck = (gb.xx >= 0) & (gb.xx < X(58)) & (gb.yy >= by) & (gb.yy < by + 6)
        gb.put(deck, M_STONE, 0.95, (0.0, -0.35, 0.94), bump=0.6)
        par = (gb.xx >= 0) & (gb.xx < X(58)) & (gb.yy >= by - 3) & (gb.yy < by) & ((gb.xx.astype(int) % 4) < 2)
        gb.put(par, M_STONE, 1.0, (0.1, -0.5, 0.86))
        for (a0, a1) in [(-14, 8), (12, 34), (38, 58)]:
            span = (gb.xx >= X(a0) - 3) & (gb.xx < X(a1)) & (gb.yy >= by + 6) & (gb.yy < 640)
            hole = arch_mask(h, w, X(a0), X(a1), by + 18, 700, r_scale=0.5)
            body = span & ~hole & ~crag
            n = np.zeros((h, w, 3), np.float32)
            n[..., 0] = np.where(gb.xx < X(a0), 0.7, 0.1)
            n[..., 2] = 0.75
            n[..., 1] = np.where((gb.yy > by + 14) & (gb.xx >= X(a0)), 0.45, 0.0)
            gb.put(body, M_STONE, 0.9, n / np.linalg.norm(n, axis=2, keepdims=True), bump=0.8)
        # ---- tier 3: curtain walls hugging the crag rim, broken by drum towers
        gb.bastion(X(70), 20, 380, 430, seed=1)
        gb.bastion(X(204), 18, 384, 440, seed=2)
        gb.wall(X(20), X(60), 352, 392, crenel=True, slits=[(8, 366), (22, 370), (34, 366)])
        gb.wall(X(84), X(196), 360, 398, crenel=True, slits=[(k, 374) for k in range(8, 110, 12)])
        gb.wall(X(218), X(252), 348, 392, crenel=True, slits=[(8, 362), (22, 366)])
        gb.round_tower(X(28), 9, 300, 404, roof_h=34, seed=31, corbel=4, pole=6, wins=((-3, 318, 1, 4), (1, 350, 2, 4)))
        gb.round_tower(X(110), 8, 330, 410, roof_h=26, seed=32, corbel=3, pole=5, wins=((-2, 348, 1, 3),))
        gb.round_tower(X(172), 7, 336, 412, roof_h=24, seed=33, corbel=3, pole=5, wins=((1, 352, 1, 3),))
        gb.round_tower(X(246), 10, 290, 420, roof_h=38, seed=34, corbel=4, pole=7, wins=((-4, 310, 1, 4), (2, 336, 2, 4), (-2, 372, 1, 3)))
        gb.round_tower(X(140), 6, 392, 452, roof_h=18, seed=35, wins=((-1, 408, 1, 3),))
        # ---- tier 2: the inner buildings (chapel nave, keep base, clock base) with buttresses
        gb.hall(X(34), X(112), 220, 344, roof_h=24, dormers=0, seed=13)
        for k, gx in enumerate((44, 60, 76, 92)):
            gb.window(X(gx), 242, 4, 24, lit=1.0, seed=100 + k, kind='glass')
        for bx in (38, 54, 70, 86, 102):
            pb = (gb.xx >= X(bx)) & (gb.xx < X(bx) + 3) & (gb.yy >= 236) & (gb.yy < 344)
            gb.put(pb, M_STONE, 1.05, gb.two_face(X(bx) + 1.5, 0.6), bump=0.4)
            gb.pinnacle(X(bx) + 1.5, 236, 12, w=3)
        gb.buttress_arc(X(34), 246, X(20), 264, 344)
        # gallery bridge between the keep and the clock tower
        gal = (gb.xx >= X(160)) & (gb.xx < X(176)) & (gb.yy >= 262) & (gb.yy < 276)
        gb.put(gal, M_STONE, 0.95, (0.05, 0, 1), bump=0.6)
        ga = arch_mask(CWH, CWW, X(162), X(174), 268, 276, r_scale=0.6)
        gb.mat[ga] = M_DARK
        gb.wall(X(150), X(176), 300, 352, crenel=True)
        # ---- tier 1: the Royal Chapel's twin spires
        gb.square_tower(X(40), X(60), 136, 232, seed=14, wins=((4, 154, 2, 6), (14, 154, 2, 6), (8, 184, 3, 10)))
        gb.spire(X(50), 22, 136, 46, lucarnes=((44, 5),), seed=15)
        gb.square_tower(X(90), X(108), 154, 226, seed=16, wins=((4, 172, 2, 5), (12, 172, 2, 5)))
        gb.spire(X(99), 20, 154, 86, lucarnes=((34, 5),), seed=17)
        # the keep: stepped mass, corner turrets, the great needle spire
        gb.square_tower(X(114), X(166), 236, 356, seed=24, wins=((8, 256, 2, 6), (42, 256, 2, 6), (22, 300, 8, 16)))
        gb.square_tower(X(122), X(158), 158, 240, seed=18, turrets=True,
                        wins=((6, 176, 2, 6), (28, 176, 2, 6), (11, 200, 3, 10), (22, 200, 3, 10)))
        gb.spire(X(140), 36, 158, 18, lucarnes=((60, 7), (96, 8), (120, 6)), seed=19)
        for (gx, s_) in ((X(114), -1), (X(166), 1)):
            gb.gargoyle(gx, 244, s_)
        bal = (gb.xx >= X(126)) & (gb.xx < X(154)) & (gb.yy >= 228) & (gb.yy < 232)
        gb.put(bal, M_TRIM, 1.05, (0.05, -0.6, 0.8))
        # the clock tower
        gb.square_tower(X(174), X(206), 162, 352, roof='pyramid', roof_h=44, seed=20, turrets=True, pole=9,
                        wins=((6, 240, 2, 5), (24, 240, 2, 5), (13, 270, 6, 12), (6, 316, 2, 5), (24, 316, 2, 5)))
        self.clock_c = (X(190), 202)
        cxc, cyc = self.clock_c
        rr = np.sqrt((gb.xx + 0.5 - cxc) ** 2 + (gb.yy + 0.5 - cyc) ** 2)
        face = rr <= 12
        gb.mat[face] = M_DARK
        ring = (rr > 12) & (rr <= 14.5)
        gb.put(ring, M_METAL, 1.0, _norm(np.dstack([(gb.xx + 0.5 - cxc) / np.maximum(rr, 1) * 0.6, (gb.yy + 0.5 - cyc) / np.maximum(rr, 1) * 0.6, np.full((CWH, CWW), 0.8)])))
        ang = np.arctan2(gb.yy + 0.5 - cyc, gb.xx + 0.5 - cxc)
        ticks = face & (rr > 8.5) & (rr < 11.5) & (np.abs(((ang + math.pi / 12) % (math.pi / 6)) - math.pi / 12) * rr < 0.9)
        gb.put(ticks, M_METAL, 1.1, (0.3, -0.5, 0.8))
        self.clock_face = face
        # the outer-wall tower on the right flank, on its own buttressed base
        gb.round_tower(X(228), 9, 140, 300, roof_h=46, seed=22, corbel=5, pole=9,
                       wins=((-3, 166, 2, 5), (2, 192, 1, 4), (-4, 230, 2, 5), (1, 268, 1, 4)))
        gb.square_tower(X(216), X(240), 296, 360, seed=25, crenel=True, wins=((5, 312, 1, 4), (16, 312, 1, 4)))
        self.gb_front = gb
        # flags & lanterns
        self.flags = [(X(140), 6), (X(228), 85), (X(190), 109)]
        P = PALS2['night']
        self.cache = {}
        self.sky_v = self._sky()
        self.cloud_tex = [cv2.resize(fbm(170, 160, 14, 5, 61, tile_x=True), (640, 170), interpolation=cv2.INTER_CUBIC),
                          cv2.resize(fbm(140, 160, 12, 5, 62, tile_x=True), (640, 140), interpolation=cv2.INTER_CUBIC)]
        b, mm = moon_sprite(54, seed=11)
        self.moon_b, self.moon_m = b, mm
        self.moon_c = (X(190), 112)
        rng = np.random.default_rng(9)
        st = []
        for i in range(140):
            x, y = rng.uniform(0, CWW), rng.uniform(0, 360)
            if math.hypot(x - self.moon_c[0], y - self.moon_c[1]) < 80:
                continue
            st.append((x, y, rng.uniform(0.3, 1.0), rng.uniform(0, 6.28), rng.random() < 0.07))
        self.stars = st
        self._forest()
        self._branch()
        rng = np.random.default_rng(91)
        self.flock = [(rng.uniform(0, 6.28), rng.uniform(0.5, 1.3), rng.uniform(10, 80), rng.uniform(0.5, 1.0), rng.uniform(0, 1), rng.uniform(-1, 1))
                      for _ in range(34)]
        # windows: shuffle the awakening order
        allw = [(m, sd, lv, k, 1) for (m, sd, lv, k) in self.gb_front.wins] + [(m, sd, lv * 0.6, k, 0) for (m, sd, lv, k) in self.gb_back.wins]
        rngw = np.random.default_rng(13)
        self.wins = []
        for item in allw:
            if item[1] == 999 or item[3] == 'glass' or rngw.random() < 0.7:
                self.wins.append(item)
        order = sorted(range(len(self.wins)), key=lambda i: rngw.random())
        self.win_on = {i: tbeat(32 + (k * 15.0 / len(order)) // 0.5 * 0.5) for k, i in enumerate(order)}

    def _sky(self):
        h, w = CWH, CWW
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        mx, my = X(190), 112
        d = np.sqrt((xx + 0.5 - mx) ** 2 + (yy + 0.5 - my) ** 2)
        grad = np.clip(yy / 700.0, 0, 1) * 0.45
        glow = 0.8 * np.exp(-np.clip(d - 54, 0, None) / 70.0) + 0.3 * np.exp(-np.clip(d - 54, 0, None) / 200.0)
        return np.clip(0.06 + grad + glow * 0.55, 0, 1).astype(np.float32)

    def _forest(self):
        h, w = CWH, CWW
        rng = np.random.default_rng(31)
        m = np.zeros((h, w), np.uint8)
        x = -10.0
        while x < w + 10:
            th = rng.uniform(26, 70)
            tw = th * rng.uniform(0.3, 0.42)
            yb = 760 + rng.normal(0, 6)
            ytop = yb - th
            tiers = int(rng.integers(5, 8))
            for t_ in range(tiers):
                u = t_ / tiers
                yt = ytop + th * 0.9 * u
                half = tw * (0.22 + 0.78 * (u + 1 / tiers)) * 0.5
                pts = [(x, yt), (x - half, yt + th / tiers * 1.8), (x - half * 0.35, yt + th / tiers * 1.4),
                       (x + half * 0.35, yt + th / tiers * 1.4), (x + half, yt + th / tiers * 1.8)]
                cv2.fillPoly(m, [np.round(np.array(pts)).astype(np.int32)], 1)
            x += rng.uniform(6, 15)
        m[750:, :] = 1
        self.forest = m.astype(bool)
        # far forest band (hazy) right at the crag foot
        m2 = np.zeros((h, w), np.uint8)
        x = -10.0
        while x < w + 10:
            th = rng.uniform(14, 30)
            pts = [(x, 708 - th), (x - th * 0.22, 712), (x + th * 0.22, 712)]
            cv2.fillPoly(m2, [np.round(np.array(pts)).astype(np.int32)], 1)
            x += rng.uniform(4, 9)
        m2[710:760, :] = 1
        self.forest_far = m2.astype(bool)

    def _branch(self):
        """gnarled foreground branch reaching in from the top-left"""
        from scene_castle import tree_branches
        rng = np.random.default_rng(44)
        lines = []
        trunk = bezier((-30, 150), (10, 120), (40, 70), (60, 40), n=40)
        th = np.linspace(9, 3, len(trunk))
        for i in range(len(trunk) - 1):
            lines.append(([trunk[i], trunk[i + 1]], int(th[i])))
        for (i, ang, L) in [(10, -0.4, 40), (18, 0.6, 34), (26, -1.0, 30), (32, 0.2, 26), (39, -0.6, 22)]:
            tree_branches(rng, trunk[i][0], trunk[i][1], ang, L * 0.5, 2.5, 5, lines)
        m = np.zeros((260, 200), np.uint8)
        for pts, t_ in lines:
            p = np.round(np.asarray(pts) + [20, 20]).astype(np.int32)
            cv2.polylines(m, [p], False, 1, thickness=max(1, t_), lineType=cv2.LINE_8)
        self.branch = m.astype(bool)

    def shaded(self, variant, flash=False):
        key = (variant, flash)
        if key in self.cache:
            return self.cache[key]
        P = PALS2[variant]
        if variant == 'dawn':
            kw = dict(L=(0.5, -0.2, -0.4), amb=0.12, fill=0.18, rim=0.8, rim_dir=(0.9, -0.3, -0.2), lit_k=0.6)
        else:
            kw = dict(L=(0.86, -0.42, 0.28), amb=0.04, fill=0.12, rim=0.55, rim_dir=(0.96, -0.2, -0.15), lit_k=0.95, hfall=(60, 720, 0.38))
        if flash:
            kw = dict(L=(-0.4, -0.6, 0.7), amb=0.30, fill=0.35, rim=0.3, rim_dir=(-0.9, -0.3, 0.1), lit_k=1.0, gain=1.15)
        front, fm = shade(self.gb_front, P, **kw)
        back, bm = shade(self.gb_back, P, **kw)
        sky = P['sky'][quant(self.sky_v, len(P['sky']), bayer_map(CWH, CWW, B4))]
        back = back * 0.5 + sky * 0.5
        from castle_art import snap
        back = snap(back, np.concatenate([P[M_STONE], P[M_ROOF], P['sky']]), bayer_map(CWH, CWW, B4), 0.5)
        self.cache[key] = (front, fm, back, bm)
        return self.cache[key]

    # ------------------------------------------------------------------ frame
    def render(self, cv, t, variant='night', cam=(0.0, 0.0), flash=0.0, bolt=None, windows_all=False, win_t0=None,
               crumble=None, flock=True, branch=True, sun=None):
        P = PALS2[variant]
        cx, cy = cam
        front, fm, back, bm = self.shaded(variant)
        # sky (slow parallax)
        sky = P['sky'][quant(self.sky_v, len(P['sky']), bayer_map(CWH, CWW, B4))]
        if flash > 0.15:
            sky = P['sky'][np.clip(quant(self.sky_v, len(P['sky']), bayer_map(CWH, CWW, B4)) + (4 if flash > 0.5 else 2), 0, len(P['sky']) - 1)]
        sy = int(round(cy * 0.35))
        blit(cv.base, sky, None, -OX - int(round(cx * 0.1)), -sy)
        if variant != 'dawn':
            for (x, y, b, ph, big) in self.stars:
                tw = 0.6 + 0.4 * math.sin(t * (1.5 + b * 2) + ph)
                Xs, Ys = int(x - OX - cx * 0.1), int(y - sy)
                if 0 <= Xs < W and 0 <= Ys < H:
                    lv = int(np.clip(b * tw * 4 + 6, 0, len(P['sky']) - 1))
                    cv.base[Ys, Xs] = P['sky'][lv]
        # moon
        mb, mm = self.moon_b, self.moon_m
        ramp = P['moon']
        mi = quant(mb, len(ramp), soften_thr(bayer_map(mb.shape[0], mb.shape[1], B4), 0.5))
        mx0 = int(round(self.moon_c[0] - OX - cx * 0.12 - mb.shape[1] / 2))
        my0 = int(round(self.moon_c[1] - cy * 0.4 - mb.shape[0] / 2))
        blit(cv.base, ramp[mi], mm, mx0, my0)
        ge = np.zeros(mb.shape + (3,), np.float32)
        ge[mm] = P['moonglow'] * (0.11 if variant != 'dawn' else 0.03)
        add_into(cv.emis, ge, mx0, my0)
        sun_em = None
        if sun is not None:
            sun_em = self._sun(cv, P, sun, cy)
        # storm clouds: wind-swept streaks
        self._clouds(cv.base, t, P, cx, cy, 0, y0=30, speed=11.0, thr=0.55, par=0.4, variant=variant)
        self._clouds(cv.base, t + 30, P, cx, cy, 1, y0=190, speed=18.0, thr=0.57, par=0.55, variant=variant)
        if bolt is not None:
            self._bolt(cv, bolt, cy)
        bg_copy = cv.base.copy() if (crumble is not None or sun is not None) else None
        # castle back layer, front layer (+crag)
        Y0 = -int(round(cy))
        X0 = -int(round(cx))
        blit(cv.base, back, bm, X0 - OX + int(round(cx * 0.06)), Y0)
        if flash > 0.5:
            ff, ffm, fb, fbm_ = self.shaded(variant, flash=True)
            front_img = ff
        else:
            front_img = front
        blit(cv.base, front_img, fm, X0 - OX, Y0)
        # windows (awakening on beats) + stained glass + clock face
        wl = P['win']
        for i, (m, seed, lvl0, kind, isfront) in enumerate(self.wins):
            on_t = self.win_on.get(i, 0) if win_t0 is None else win_t0
            on = 1.0 if windows_all else (clamp((t - on_t) / 0.08) if t >= on_t else 0.0)
            if kind == 'glass':
                on = 1.0 if win_t0 is None or t >= win_t0 else 0.0
            if on <= 0:
                continue
            ys, xs = np.nonzero(m)
            Xw = xs - OX + X0 + (int(round(cx * 0.06)) if not isfront else 0)
            Yw = ys + Y0
            ok = (Xw >= 0) & (Xw < W) & (Yw >= 0) & (Yw < H)
            if not ok.any():
                continue
            fl = 0.85 + 0.15 * fbm1(t * 3 + seed * 0.37, seed)
            if kind == 'glass':
                gi = seed % 3
                g = P['glass'][gi]
                lv = np.clip(((ys - ys.min()) // 4 + (xs % 2) + seed) % len(g), 0, len(g) - 1)
                cols = g[lv]
                cv.base[Yw[ok], Xw[ok]] = cols[ok]
                cv.emis[Yw[ok], Xw[ok]] += cols[ok] * 0.18
            else:
                lv = int(np.clip(round((2.2 + 2.6 * lvl0 * fl) * on), 0, len(wl) - 1))
                cv.base[Yw[ok], Xw[ok]] = wl[lv]
                cv.emis[Yw[ok], Xw[ok]] += P['glowcol'] * 0.22 * on * lvl0
        # lanterns along the crag path
        for (lx, ly) in self.lanterns:
            Xl, Yl = int(lx - OX + X0), int(ly + Y0)
            if 0 <= Xl < W and 0 <= Yl < H and variant != 'dawn':
                cv.base[Yl, Xl] = wl[4]
                cv.emis[Yl, Xl] += P['glowcol'] * 0.6
        # clock hands at midnight
        cxc, cyc = self.clock_c
        Xc, Yc = cxc - OX + X0, cyc + Y0
        if -20 < Yc < H + 20:
            for (L_, a_) in ((9, -math.pi / 2), (12, -math.pi / 2 + 0.06)):
                for r_ in range(0, L_):
                    px_, py_ = int(round(Xc + math.cos(a_) * r_)), int(round(Yc + math.sin(a_) * r_))
                    if 0 <= px_ < W and 0 <= py_ < H:
                        cv.base[py_, px_] = P[M_METAL][4]
        # flags
        for (fx, fy) in self.flags:
            Xf, Yf = int(fx - OX + X0), int(fy + Y0)
            for j in range(10):
                wave = math.sin(t * 7 - j * 0.7) * (j / 10) * 2.2
                hgt = 3 - int(j / 4)
                for k in range(hgt):
                    px_, py_ = Xf + 1 + j, Yf + k + int(round(wave))
                    if 0 <= px_ < W and 0 <= py_ < H:
                        cv.base[py_, px_] = P[M_METAL][1 if k == hgt - 1 else 2] if variant != 'night' else np.array([0.45, 0.06, 0.10], np.float32)
        # crumble
        if crumble is not None:
            gone, moving = crumble.draw(t, X0 - OX, Y0)
            cv.base[gone] = bg_copy[gone]
            cv.emis[gone] = 0
            for (Xm, Ym, col) in moving:
                ok = (Xm >= 0) & (Xm < W) & (Ym >= 0) & (Ym < H)
                cv.base[Ym[ok], Xm[ok]] = col[ok]
        if sun_em is not None:
            open_sky = np.all(np.abs(cv.base - bg_copy) < 1e-4, axis=2)
            cv.emis += sun_em * open_sky[..., None]
        # mist: a thin band at the crag's waist, ground mist at its foot
        self._mist(cv, t, P, cx, cy, 548, 40, 0.48, 6, 0)
        # forest at the foot
        ff_ = self.forest_far
        blit(cv.base, np.broadcast_to(P['mist'][1], ff_.shape + (3,)), ff_, X0 - OX + int(cx * -0.05), Y0)
        self._mist(cv, t, P, cx, cy, 700, 30, 0.42, 10, 1)
        fo = self.forest
        blit(cv.base, np.broadcast_to(P['tree'][1], fo.shape + (3,)), fo, X0 - OX - int(cx * 0.1), Y0 - int(cy * 0.1))
        # bats circling the spires
        if flock:
            for (ph, sp, rad, sz, ph2, tilt) in self.flock:
                ang = ph + t * sp * 0.8
                bx = 150 + math.cos(ang) * (40 + rad * 0.9) - cx
                by = 110 + math.sin(ang) * (18 + rad * 0.3) + math.sin(t * 2 + ph2 * 6) * 6 + tilt * 30 - cy
                draw_bat(cv.base, bx, by, 5 + sz * 5, (t * 7 * sp + ph2) % 1, P['tree'][0])
        # foreground branch (parallax 1.4)
        if branch:
            br = self.branch
            blit(cv.base, np.broadcast_to(P['tree'][0], br.shape + (3,)), br, -20 - int(cx * 1.4), -20 - int(cy * 1.4))

    def _clouds(self, base, t, P, cx, cy, layer, y0, speed, thr, par, variant):
        tex = self.cloud_tex[layer]
        th, tw = tex.shape
        off = int(t * speed + cx * par)
        cols = (np.arange(W) + off) % tw
        sub = tex[:, cols]
        sy0 = int(y0 - cy * par)
        mx = self.moon_c[0] - OX - cx * 0.12
        my = self.moon_c[1] - cy * 0.4
        yy, xx = np.mgrid[0:th, 0:W].astype(np.float32)
        yys = yy + sy0
        env = np.clip(np.sin(np.clip(yy / th, 0, 1) * math.pi), 0, 1) ** 0.7
        D = sub * env
        mask = D > thr
        vx, vy = mx - (xx + 0.5), my - (yys + 0.5)
        dist = np.sqrt(vx * vx + vy * vy) + 1e-3
        ux, uy = vx / dist, vy / dist
        sx = np.clip(np.round(xx + ux * 3).astype(int), 0, W - 1)
        syy = np.clip(np.round(yy + uy * 3).astype(int), 0, th - 1)
        rim = np.clip((D - D[syy, sx]) * 7.0, 0, 1)
        prox = np.exp(-np.clip(dist - 54, 0, None) / 80.0)
        v = 0.12 + 0.5 * prox + 0.55 * rim * (0.35 + 0.65 * prox) - 0.25 * np.clip((D - thr) * 3, 0, 1)
        if variant == 'dawn':
            v = 0.3 + 0.5 * (yys / 480.0) + 0.4 * rim
        ramp = P['cloud']
        idx = quant(np.clip(v, 0, 1), len(ramp), soften_thr(bayer_map(th, W, B4, off % 4, 0), 0.7))
        img = ramp[idx]
        a0, a1 = max(0, sy0), min(H, sy0 + th)
        if a1 > a0:
            m = mask[a0 - sy0:a1 - sy0]
            reg = base[a0:a1]
            reg[m] = img[a0 - sy0:a1 - sy0][m]

    def _bolt(self, cv, bolt, cy):
        """bolt = (seed, intensity): jagged lightning from the top into the clouds behind the castle"""
        seed, inten = bolt
        if inten <= 0:
            return
        rng = np.random.default_rng(seed)
        x, y = rng.uniform(20, 90), -10 - cy * 0.35
        pts = [(x, y)]
        while y < 250 - cy * 0.35:
            x += rng.normal(0, 6)
            y += rng.uniform(6, 14)
            pts.append((x, y))
        m = np.zeros((H, W), np.uint8)
        cv2.polylines(m, [np.round(np.array(pts)).astype(np.int32)], False, 1, 2)
        # a branch
        k = len(pts) // 2
        bx, by_ = pts[k]
        bp = [(bx, by_)]
        for i in range(6):
            bx += rng.uniform(4, 9)
            by_ += rng.uniform(5, 10)
            bp.append((bx, by_))
        cv2.polylines(m, [np.round(np.array(bp)).astype(np.int32)], False, 1, 1)
        core = m.astype(bool)
        glow = cv2.dilate(m, np.ones((3, 3), np.uint8)).astype(bool) & ~core
        cv.base[glow] = np.array([0.55, 0.55, 1.0], np.float32) * inten + cv.base[glow] * (1 - inten)
        cv.base[core] = np.array([1.0, 1.0, 1.0], np.float32)
        cv.emis[core] += np.array([0.8, 0.8, 1.2], np.float32) * inten

    def _mist(self, cv, t, P, cx, cy, y0, hgt, dens, speed, layer):
        if not hasattr(self, 'mist_tex'):
            self.mist_tex = [cv2.resize(fbm(60, 200, 14, 4, 300 + i, tile_x=True), (600, 60), interpolation=cv2.INTER_CUBIC) for i in range(2)]
        tex = self.mist_tex[layer]
        off = int(t * speed + cx)
        cols = (np.arange(W) + off) % tex.shape[1]
        sub = cv2.resize(tex[:, cols], (W, hgt), interpolation=cv2.INTER_LINEAR)
        env = np.sin(np.linspace(0, math.pi, hgt))[:, None] ** 0.8
        a_ = np.clip((sub * env - dens * 0.7) * 3.0, 0, 1)
        sy0 = int(round(y0 - cy))
        thr = bayer_map(hgt, W, B4, off % 4, 0)
        m = a_ > thr * 0.9 + 0.08
        lvl = np.clip((a_ * 3.5).astype(int) + 1, 0, len(P['mist']) - 1)
        img = P['mist'][lvl]
        a0, a1 = max(0, sy0), min(H, sy0 + hgt)
        if a1 > a0:
            mm = m[a0 - sy0:a1 - sy0]
            reg = cv.base[a0:a1]
            reg[mm] = img[a0 - sy0:a1 - sy0][mm]

    def _sun(self, cv, P, sun, cy):
        sx_, sy_ = sun
        if not hasattr(self, '_gyy'):
            self._gyy, self._gxx = np.mgrid[0:H, 0:W].astype(np.float32)
        sy_ = sy_ - cy
        d = np.sqrt((self._gxx + 0.5 - sx_) ** 2 + (self._gyy + 0.5 - sy_) ** 2)
        halo = np.exp(-np.clip(d - 15, 0, None) / 60.0)
        hm = halo > bayer_map(H, W, B4) * 0.9 + 0.08
        lv = np.clip((halo * 4).astype(int) + 7, 0, len(P['sky']) - 1)
        cv.base[hm] = np.maximum(cv.base[hm], P['sky'][lv][hm])
        disc = d <= 15
        cv.base[disc] = np.array([1.0, 0.95, 0.80], np.float32)
        cv.base[disc & (d > 13)] = np.array([1.0, 0.82, 0.55], np.float32)
        em = np.zeros((H, W, 3), np.float32)
        em[disc] += np.array([1.0, 0.7, 0.35], np.float32) * 0.5
        em += (halo * 0.09)[..., None] * np.array([1.0, 0.6, 0.3], np.float32)
        return em


class Crumble2:
    """the castle (not the crag) breaking into falling fragments"""

    def __init__(self, c2, variant='dawn', t_start=99.8, t_end=103.9, seed=5):
        front, fm, back, bm = c2.shaded(variant)
        rng = np.random.default_rng(seed)
        arch = fm & (c2.gb_front.mat != M_ROCK) & (c2.gb_front.mat != M_MOSS) & ~c2.crag_mask
        arch |= fm & ~c2.crag_mask
        self.frags = []
        for (img, m, layer) in [(back, bm, 0), (front, arch, 1)]:
            ys, xs = np.nonzero(m & (np.mgrid[0:CWH, 0:CWW][0] < 470))
            if len(ys) == 0:
                continue
            cell = 6
            gx = (xs + ((ys // cell) % 2) * 3) // cell
            gy = ys // cell
            key = gx * 1000 + gy
            order = np.argsort(key, kind='stable')
            keys = key[order]
            groups = np.split(order, np.nonzero(np.diff(keys))[0] + 1)
            ymin, ymax = ys.min(), ys.max()
            for g in groups:
                gy_, gx_ = ys[g], xs[g]
                u = (gy_.mean() - ymin) / max(1, ymax - ymin)
                ts = t_start + (t_end - t_start - 1.0) * (u ** 0.85) + rng.uniform(0, 0.45) + (0.2 if layer == 0 else 0)
                self.frags.append((ts, gx_, gy_, img[gy_, gx_], rng.uniform(-12, 12), rng.uniform(0.7, 1.3)))

    def draw(self, t, X0, Y0):
        gone = np.zeros((H, W), bool)
        moving = []
        for (ts, gx_, gy_, col, vx, gm) in self.frags:
            u = t - ts
            if u <= 0:
                continue
            Xf = gx_ + X0
            Yf = gy_ + Y0
            ok = (Xf >= 0) & (Xf < W) & (Yf >= 0) & (Yf < H)
            gone[Yf[ok], Xf[ok]] = True
            dy = 0.5 * 300 * gm * u * u
            if dy > 150:
                continue
            keep = np.random.default_rng(int(ts * 1000) % 99991).random(len(Xf)) > (dy / 150.0) ** 1.5
            moving.append((Xf[keep] + int(round(vx * u)), Yf[keep] + int(round(dy)), col[keep]))
        return gone, moving
