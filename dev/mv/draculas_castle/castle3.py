"""DRACULA'S CASTLE v3 (after the user's reference): the citadel crowns a colossal rock that
plunges all the way to the forest floor; a giant moon sits directly behind the keep's needle
spire, storm clouds wheel around it, bats circle the spires. Moody night palette; the castle is
lit from behind by the moon (rim light toward the moon) with a cool sky fill."""
import math
import numpy as np
import cv2
from core import *
from art import *
from kit import *
from kit import _norm
from castle2 import Castle2, Crumble2, CWW, CWH, OX, X

PALS3 = {
    'night': {
        'sky': pal('#020208', '#040514', '#07091f', '#0b0e2b', '#101538', '#161d47', '#1e2756', '#283267', '#343f79', '#43508c', '#5866a2', '#7482ba'),
        'cloud': pal('#05060f', '#080a18', '#0c1022', '#11162d', '#171e3a', '#1f2848', '#293458', '#36436a', '#47557e', '#5e6e96', '#7e8db2', '#a9b6d2', '#d6def0'),
        'moon': pal('#7c7c88', '#a4a2a6', '#c8c4bc', '#e2dccc', '#f1ead6', '#faf5e6', '#fffdf6'),
        M_STONE: pal('#030308', '#06060f', '#0a0a18', '#0f1022', '#15172d', '#1c1f3a', '#252948', '#303557', '#3d4368', '#4d547b', '#61698f', '#7b83a6'),
        M_ROOF: pal('#020306', '#04060c', '#070a13', '#0b101b', '#101624', '#161e2f', '#1e283b', '#283448', '#334157', '#415067', '#536379'),
        M_TRIM: pal('#05050c', '#0a0a16', '#101222', '#17192e', '#1f233c', '#292e4c', '#353b5e', '#444b72', '#575f88', '#6e779e'),
        M_ROCK: pal('#020204', '#050508', '#08080d', '#0c0c13', '#11111a', '#171722', '#1e1e2b', '#262636', '#2f3042', '#3a3b50', '#47495f'),
        M_DARK: pal('#020205', '#040409', '#06060c'),
        M_METAL: pal('#120c06', '#2a1c0a', '#4a3210', '#76521a', '#a8782a', '#d8a84a', '#ffe8a0'),
        M_MOSS: pal('#020404', '#040807', '#070d0b', '#0b1410', '#101c16', '#16261c'),
        'win': pal('#3a1206', '#7a2e0c', '#c0581a', '#f09038', '#ffc464', '#fff0bc'),
        'glass': [pal('#060c26', '#10245a', '#2a4c9c', '#6a8ed8'), pal('#260408', '#5a0c16', '#a0242a', '#e06a5a'), pal('#261a04', '#5a400c', '#a07a20', '#e8c868')],
        'tree': pal('#010104', '#030309', '#05060f', '#090a17', '#0e1022'),
        'mist': pal('#0e1226', '#151b36', '#1f2747', '#2c375c', '#3c4972'),
        'glowcol': np.array([1.0, 0.6, 0.24], np.float32),
        'moonglow': np.array([0.60, 0.64, 0.90], np.float32),
    }
}


def _derive():
    from scene_hall import tint_pal
    n = PALS3['night']
    b = {}
    for k, v in n.items():
        if isinstance(v, np.ndarray) and v.ndim == 2:
            b[k] = tint_pal(v, (2.0, 0.30, 0.55), 0.88, 1.35)
        elif isinstance(v, list):
            b[k] = [tint_pal(p, (2.0, 0.3, 0.55), 0.88, 1.35) for p in v]
        else:
            b[k] = v
    b['moon'] = pal('#3a060a', '#6a0e12', '#9a1a18', '#c42c1e', '#e24a26', '#f8783a', '#ffb070')
    b['win'] = pal('#1a0420', '#3a0a46', '#6a1a7a', '#9a40b0', '#c87ae0', '#f0c8ff')
    b['glowcol'] = np.array([0.75, 0.3, 1.0], np.float32)
    b['moonglow'] = np.array([1.0, 0.2, 0.15], np.float32)
    PALS3['blood'] = b
    d = {}
    d['sky'] = pal('#0a0c26', '#12143a', '#1c1a4a', '#2a2258', '#3c2a62', '#543268', '#703c6a', '#924868', '#b85a64', '#da7460', '#f49a62', '#ffc87e', '#ffeab8')
    d['cloud'] = pal('#120f2e', '#1c163a', '#281c46', '#362252', '#482a5c', '#5e3262', '#783c64', '#984a64', '#bc5e62', '#dc7a62', '#f4a068', '#ffcc8a', '#fff0c8')
    d['moon'] = pal('#7a6a8a', '#9a8ca8', '#bab0c4', '#d6cede', '#ece6f0', '#f8f4fa', '#ffffff')
    d[M_STONE] = pal('#06040e', '#0a0716', '#0f0a1e', '#150e27', '#1c1230', '#25173a', '#301c44', '#3e234e', '#502c58', '#663862', '#80466a', '#a05a72')
    d[M_ROOF] = pal('#050410', '#080716', '#0c0b1e', '#121027', '#181530', '#201b3a', '#2a2244', '#362a4e', '#443458', '#564062', '#6c4e6c')
    d[M_TRIM] = pal('#0a0716', '#100b1e', '#181028', '#211633', '#2c1c3e', '#3a244a', '#4a2e56', '#5e3a62', '#76486c', '#925874')
    d[M_ROCK] = pal('#040208', '#07040c', '#0b0612', '#100918', '#150c1e', '#1c1026', '#24152e', '#2e1a36', '#3a2040', '#48284a', '#583256')
    d[M_DARK] = pal('#040208', '#06040c', '#080510')
    d[M_METAL] = pal('#2a1410', '#5a2a18', '#8a4a24', '#c07a3a', '#f0b060', '#fff0c0')
    d[M_MOSS] = n[M_MOSS]
    d['win'] = pal('#2a1410', '#4a2414', '#6a341a', '#8a4a22', '#a86030', '#c07a40')
    d['glass'] = n['glass']
    d['tree'] = pal('#06041a', '#0a0720', '#0e0a28', '#140e30', '#1c143c')
    d['mist'] = pal('#3e3060', '#5a4072', '#7c5280', '#a0668a', '#c87e90')
    d['glowcol'] = np.array([1.0, 0.7, 0.4], np.float32)
    d['moonglow'] = np.array([1.0, 0.75, 0.55], np.float32)
    PALS3['dawn'] = d


_derive()
MOON_R = 76   # round 3: a little bigger (was 66)
MOON_R0 = 66  # round 2 radius: the dawn shot (no moon in the sky) keeps its round-2 storm and sky glow
# round 3: no see-through (sealed pockets/slits, body fill, haze without the baked moon halo, storm wisps
# only over open sky); everything else as delivered in round 2
OPT = dict(seal2=True, body=True, solidify=False, seal=False, haze='noglow', rim=True, wisp_restore=True, moon_em_open=True,
           mist470=(470, 40, 0.52, 4, 1), mist548=(548, 76, 0.42, 6, 0))


def shade_backlit(gb, P, moon_xy, dawn=False, dither=0.26, R=None):
    """moonlit-from-behind shading: a strong rim on every edge that faces the moon (in screen
    space), cool fill from the sky above, faint frontal light so the masonry still reads."""
    n = gb.nrm
    mx, my = moon_xy
    dx = mx - gb.xx
    dy = my - gb.yy
    dl = np.sqrt(dx * dx + dy * dy) + 1e-3
    ux, uy = dx / dl, dy / dl
    # rim: normal's screen-plane component pointing at the moon, sharpened
    nxy = np.sqrt(n[..., 0] ** 2 + n[..., 1] ** 2) + 1e-4
    facing = np.clip((n[..., 0] * ux + n[..., 1] * uy) / nxy, 0, 1) * np.clip(nxy * 1.6, 0, 1)
    near = np.exp(-np.clip(dl - (MOON_R if R is None else R), 0, None) / 260.0)
    rim = facing ** 1.8 * (0.45 + 0.55 * near)
    up = np.clip(-n[..., 1], 0, 1)
    front = np.clip(n[..., 2], 0, 1)
    side = np.clip(n[..., 0] * 0.55 + n[..., 2] * 0.45, 0, 1)
    if dawn:
        v = gb.alb * (0.12 + 0.16 * up + 0.14 * side + 0.95 * rim)
    else:
        v = gb.alb * (0.10 + 0.20 * up * (0.5 + 0.5 * near) + 0.24 * side * front + 1.25 * rim)
    # the rock: raking moonlight so the crag's strata and facets read
    rock = (gb.mat == M_ROCK) | (gb.mat == M_MOSS)
    if rock.any():
        Lr = np.array([0.55, -0.55, 0.62], np.float32)
        Lr /= np.linalg.norm(Lr)
        ndr = np.clip(n[..., 0] * Lr[0] + n[..., 1] * Lr[1] + n[..., 2] * Lr[2], 0, 1)
        vr = gb.alb * (0.07 + 0.62 * ndr ** 1.4 + 0.16 * up + 0.9 * rim)
        v = np.where(rock, vr, v)
    # darker toward the foot of the crag (atmospheric depth)
    v *= np.clip(1.05 - np.clip(gb.yy - 420, 0, None) / 650.0, 0.55, 1.05)
    roofish = (gb.mat == M_ROOF) | (gb.mat == M_TRIM)
    below = np.zeros_like(roofish)
    for k in (1, 2, 3):
        below[k:] |= roofish[:-k]
    v = np.where(below & (gb.mat == M_STONE), v * 0.6, v)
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
            out[sel] = ramp[1]
            continue
        idx = quant(v, len(ramp), thr)
        out[sel] = ramp[idx[sel]]
    return out, gb.mat > 0


def solidify(gb, y_max=470, rock_ids=(M_ROCK, M_MOSS)):
    """fill every column of the castle between its first and last architecture pixel (above
    y_max) with recessed masonry, replacing any rock or open sky that showed through gaps."""
    arch = (gb.mat > 0) & ~np.isin(gb.mat, rock_ids) & (gb.yy < y_max)
    h, w = arch.shape
    any_col = arch.any(axis=0)
    top = np.argmax(arch, axis=0)
    bot = h - 1 - np.argmax(arch[::-1], axis=0)
    yy = np.arange(h)[:, None]
    span = (yy >= top[None, :]) & (yy <= bot[None, :]) & any_col[None, :]
    fill = span & ((gb.mat == 0) | np.isin(gb.mat, rock_ids))
    # close small horizontal gaps too (slivers between neighbouring towers below the roofline)
    closed = cv2.morphologyEx(arch.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((1, 5), np.uint8)).astype(bool)
    low = yy >= (top[None, :] + 0)
    fill |= closed & ~arch & low & ((gb.mat == 0) | np.isin(gb.mat, rock_ids)) & (gb.yy < y_max)
    gb.put(fill, M_STONE, 0.62, (0.0, 0.0, 1.0), bump=1.0)
    return fill


def body_fill(gf, gbk, y_hi=395, win=31, margin=2):
    """no see-through: below the castle's main roofline (its skyline with the narrow spires taken
    out), and above the foot of the curtain walls, any sky or crag rock that shows between the
    walls is replaced by recessed masonry further back."""
    from scipy import ndimage as ndi
    rock = np.isin(gf.mat, (M_ROCK, M_MOSS))
    arch = ((gf.mat > 0) & ~rock) | (gbk.mat > 0)
    h, w = arch.shape
    has = arch.any(axis=0)
    top = np.where(has, np.argmax(arch, axis=0), h)
    roof = ndi.minimum_filter1d(ndi.maximum_filter1d(top, win), win)
    has_r = arch.any(axis=1)
    left = np.argmax(arch, axis=1)
    right = w - 1 - np.argmax(arch[:, ::-1], axis=1)
    xx = np.arange(w)[None, :]
    yi = np.arange(h)[:, None]
    zone = has_r[:, None] & (xx >= left[:, None]) & (xx <= right[:, None]) & (yi > roof[None, :] + margin) & (yi < y_hi)
    open_ = zone & (gf.mat == 0) & (gbk.mat == 0)
    rk = zone & rock
    gf.mat[rk] = 0
    newb = (open_ | rk) & (gbk.mat == 0)
    gbk.mat[newb] = M_STONE
    gbk.alb[newb] = (0.55 * gbk.st_a)[newb]
    gbk.nrm[newb] = gbk.st_n[newb]
    return open_ | rk


def main_roofline(arch, win=31):
    """the castle's skyline with the narrow spires taken out (rows, per column)"""
    from scipy import ndimage as ndi
    h = arch.shape[0]
    top = np.where(arch.any(axis=0), np.argmax(arch, axis=0), h)
    return ndi.minimum_filter1d(ndi.maximum_filter1d(top, win), win)


class Castle3(Castle2):
    def __init__(self):
        super().__init__()
        # round-2 materials, kept so the dawn crumble breaks the castle exactly as before
        self.mat_f0 = self.gb_front.mat.copy()
        self.mat_b0 = self.gb_back.mat.copy()
        if OPT['solidify']:
            self.filled_front = solidify(self.gb_front)
            solidify(self.gb_back, y_max=360)
        if OPT['seal']:
            self._seal()
        if OPT['seal2']:
            self._seal2()
        if OPT['body']:
            self.body_filled = body_fill(self.gb_front, self.gb_back)
        # the moon sits right behind the keep's needle spire
        self.moon_c = (X(140), 104)
        b, mm = moon_sprite(MOON_R, seed=11)
        self.moon_b, self.moon_m = b, mm
        h, w = CWH, CWW
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        mx, my = self.moon_c
        d = np.sqrt((xx + 0.5 - mx) ** 2 + (yy + 0.5 - my) ** 2)
        grad = np.clip(yy / 760.0, 0, 1) * 0.30
        glow = 0.85 * np.exp(-np.clip(d - MOON_R, 0, None) / 60.0) + 0.35 * np.exp(-np.clip(d - MOON_R, 0, None) / 190.0)
        self.sky_v = np.clip(0.04 + grad + glow * 0.58, 0, 1).astype(np.float32)
        glow0 = 0.85 * np.exp(-np.clip(d - MOON_R0, 0, None) / 60.0) + 0.35 * np.exp(-np.clip(d - MOON_R0, 0, None) / 190.0)
        self.sky_v0 = np.clip(0.04 + grad + glow0 * 0.58, 0, 1).astype(np.float32)
        rng = np.random.default_rng(9)
        st = []
        for i in range(170):
            x, y = rng.uniform(0, CWW), rng.uniform(0, 420)
            if math.hypot(x - mx, y - my) < MOON_R + 40:
                continue
            st.append((x, y, rng.uniform(0.3, 1.0), rng.uniform(0, 6.28), rng.random() < 0.07))
        self.stars = st
        self.swirl_tex = fbm(160, 512, 18, 5, 707, tile_x=True)
        self.swirl_tex2 = fbm(160, 512, 10, 4, 708, tile_x=True)
        rng = np.random.default_rng(93)
        self.flock = [(rng.uniform(0, 6.28), rng.uniform(0.45, 1.2), rng.uniform(10, 90), rng.uniform(0.5, 1.0), rng.uniform(0, 1), rng.uniform(-1, 1))
                      for _ in range(46)]
        self.cache = {}

    def _seal(self):
        """no see-through: close slits between towers, fill pockets of sky enclosed by the castle
        with dark masonry, and fill the gaps between the curtain walls and the crag with rock."""
        from scipy import ndimage as ndi
        gf, gbk = self.gb_front, self.gb_back
        yy = gf.yy
        cov = (gf.mat > 0) | (gbk.mat > 0)
        closed = ndi.binary_closing(cov, structure=np.ones((5, 5), bool), iterations=1)
        filled = ndi.binary_fill_holes(closed | cov)
        gaps = filled & ~cov
        hi = gaps & (yy < 334)
        lo = gaps & (yy >= 334)
        # high pockets: shadowed masonry far back (hazed later with the back layer)
        n = np.zeros((CWH, CWW, 3), np.float32)
        n[..., 2] = 1
        gbk.mat[hi] = M_STONE
        gbk.alb[hi] = (0.55 * gbk.st_a)[hi]
        gbk.nrm[hi] = gbk.st_n[hi]
        # low gaps: the crag's rock grows up to meet the walls
        rock_region = self.crag_mask | lo
        ra, rn = rock_mass(CWH, CWW, rock_region, 77, mass_w=46.0)
        ra *= np.clip(1.08 - (yy - 380) / 700.0, 0.55, 1.05)
        gf.mat[lo] = M_ROCK
        gf.alb[lo] = ra[lo]
        gf.nrm[lo] = rn[lo]
        self.crag_mask = rock_region
        self.sealed = int(gaps.sum())

    def _seal2(self, y_body=400, margin=2):
        """no see-through: fill the pockets of sky the castle encloses and the narrow slits between
        its towers below the main roofline (spire outlines untouched) with recessed masonry; only
        within the castle body, above the foot of its curtain walls (the crag is left alone)."""
        from scipy import ndimage as ndi
        gf, gbk = self.gb_front, self.gb_back
        yy = gf.yy
        rock = np.isin(gf.mat, (M_ROCK, M_MOSS))
        cov = (gf.mat > 0) | (gbk.mat > 0)
        arch = ((gf.mat > 0) & ~rock) | (gbk.mat > 0)
        roof = main_roofline(arch)
        below = np.arange(CWH)[:, None] > roof[None, :] + margin
        holes = ndi.binary_fill_holes(cov) & ~cov
        closed = ndi.binary_closing(cov, structure=np.ones((5, 5), bool), iterations=1)
        slits = ndi.binary_fill_holes(closed | cov) & ~cov & below
        gaps = (holes | slits) & (yy < y_body)
        gbk.mat[gaps] = M_STONE
        gbk.alb[gaps] = (0.55 * gbk.st_a)[gaps]
        gbk.nrm[gaps] = gbk.st_n[gaps]
        self.sealed = int(gaps.sum())

    def shaded(self, variant, flash=False):
        key = (variant, 'v3')
        if key in self.cache:
            return self.cache[key]
        P = PALS3[variant]
        dawn = variant == 'dawn'
        R = MOON_R0 if dawn else MOON_R
        front, fm = shade_backlit(self.gb_front, P, self.moon_c, dawn=dawn, R=R)
        back, bm = shade_backlit(self.gb_back, P, self.moon_c, dawn=dawn, R=R)
        if dawn:
            # round-2 aerial haze (the dawn sky)
            sky = P['sky'][quant(self.sky_v0, len(P['sky']), bayer_map(CWH, CWW, B4))]
        else:
            # aerial haze from the night-sky gradient only: the moon's halo is not baked into the back
            # towers, so they stay solid as the moon slides behind them (round 3: no see-through)
            yy = np.arange(CWH, dtype=np.float32)[:, None] * np.ones((1, CWW), np.float32)
            sv = np.clip(0.04 + np.clip(yy / 760.0, 0, 1) * 0.30, 0, 1)
            sky = P['sky'][quant(sv, len(P['sky']), bayer_map(CWH, CWW, B4))]
        back = back * 0.58 + sky * 0.42
        from castle_art import snap
        back = snap(back, np.concatenate([P[M_STONE], P[M_ROOF], P['sky']]), bayer_map(CWH, CWW, B4), 0.5)
        self.cache[key] = (front, fm, back, bm)
        return self.cache[key]

    # ------------------------------------------------------------------ storm wheel
    def _swirl(self, cv, t, P, mx, my, front=False, variant='night'):
        """clouds wheeling around the moon: polar-sampled noise, rotating slowly, moonlit edges"""
        R_ = MOON_R0 if variant == 'dawn' else MOON_R
        if not hasattr(self, '_syy'):
            self._syy, self._sxx = np.mgrid[0:H, 0:W].astype(np.float32)
        dx = self._sxx + 0.5 - mx
        dy = (self._syy + 0.5 - my) * 1.18
        r = np.sqrt(dx * dx + dy * dy)
        th = np.arctan2(dy, dx)
        spin = t * (0.045 if not front else 0.07)
        # logarithmic spiral arms
        ang = (th / (2 * math.pi) + spin + np.log(np.maximum(r, 1.0)) * 0.20) % 1.0
        tex = self.swirl_tex if not front else self.swirl_tex2
        tx = (ang * tex.shape[1]).astype(np.int32) % tex.shape[1]
        ty = np.clip((r - R_ * 0.55) * 0.55, 0, tex.shape[0] - 1).astype(np.int32)
        if not hasattr(self, '_cart'):
            self._cart = fbm(H, W, 22, 4, 991)
        thr_back = 0.54 if variant != 'dawn' else 0.63
        D = tex[ty, tx] * 0.75 + self._cart * 0.35
        if front:
            env = np.clip((r - R_ * 0.80) / 20.0, 0, 1) * np.clip(1 - (r - R_ * 1.30) / 40.0, 0, 1)
            env *= np.clip((my + 30 - self._syy) / 40.0, 0, 1)
            thr0 = 0.70
        else:
            env = np.clip((r - R_ * 0.85) / 40.0, 0, 1) * np.clip(1 - (r - 190) / 130.0, 0, 1)
            thr0 = thr_back
        D = D * (0.6 + 0.4 * env)
        mask = (D > thr0) & (env > 0.08)
        # light: inner edge (toward the moon) bright, far side dark
        tyi = np.clip(ty - 4, 0, tex.shape[0] - 1)
        Din = tex[tyi, tx] * (0.55 + 0.45 * env)
        rim = np.clip((D - Din) * 5.0, 0, 1)
        prox = np.exp(-np.clip(r - R_, 0, None) / 55.0)
        v = 0.05 + 0.55 * prox + 0.55 * rim * (0.3 + 0.7 * prox) - 0.18 * np.clip((D - thr0) * 4, 0, 1)
        if variant == 'dawn':
            v = v * 0.8 + 0.25 * np.clip(self._syy / H, 0, 1)
        ramp = P['cloud']
        idx = quant(np.clip(v, 0, 1), len(ramp), soften_thr(bayer_map(H, W, B4), 0.7))
        cv.base[mask] = ramp[idx][mask]
        cv.emis[mask] += (P['moonglow'] * 0.06 * prox[..., None] * rim[..., None])[mask]

    def render(self, cv, t, variant='night', cam=(0.0, 0.0), windows_all=False, win_t0=None,
               crumble=None, flock=True, branch=True, sun=None, draw_moon=True, **kw):
        P = PALS3[variant]
        cx, cy = cam
        front, fm, back, bm = self.shaded(variant)
        sky = P['sky'][quant(self.sky_v if variant != 'dawn' else self.sky_v0, len(P['sky']), bayer_map(CWH, CWW, B4))]
        sy = int(round(cy * 0.35))
        blit(cv.base, sky, None, -OX - int(round(cx * 0.1)), -sy)
        if variant != 'dawn':
            for (x, y, b, ph, big) in self.stars:
                tw = 0.6 + 0.4 * math.sin(t * (1.5 + b * 2) + ph)
                Xs, Ys = int(x - OX - cx * 0.1), int(y - sy)
                if 0 <= Xs < W and 0 <= Ys < H:
                    lv = int(np.clip(b * tw * 4 + 6, 0, len(P['sky']) - 1))
                    cv.base[Ys, Xs] = P['sky'][lv]
        # the moon (parallax 0.4 vertically so it lingers as the camera descends)
        mb, mm = self.moon_b, self.moon_m
        ramp = P['moon']
        mi = quant(mb, len(ramp), soften_thr(bayer_map(mb.shape[0], mb.shape[1], B4), 0.5))
        mxc = self.moon_c[0] - OX - cx * 0.12
        myc = self.moon_c[1] - cy * 0.4
        mx0 = int(round(mxc - mb.shape[1] / 2))
        my0 = int(round(myc - mb.shape[0] / 2))
        moon_em = np.zeros((H, W, 3), np.float32)
        if draw_moon:
            blit(cv.base, ramp[mi], mm, mx0, my0)
            ge = np.zeros(mb.shape + (3,), np.float32)
            ge[mm] = P['moonglow'] * (0.12 if variant != 'dawn' else 0.03)
            add_into(moon_em, ge, mx0, my0)
        sun_em = None
        if sun is not None:
            sun_em = self._sun(cv, P, sun, cy)
        # the storm wheeling around the moon, behind the castle
        self._swirl(cv, t, P, mxc, myc, front=False, variant=variant)
        if variant == 'dawn':
            self._clouds(cv.base, t, P, cx, cy, 0, y0=40, speed=9.0, thr=0.56, par=0.4, variant=variant)
            self._clouds(cv.base, t + 30, P, cx, cy, 1, y0=210, speed=15.0, thr=0.58, par=0.55, variant=variant)
        bg_copy = cv.base.copy()
        Y0 = -int(round(cy))
        X0 = -int(round(cx))
        blit(cv.base, back, bm, X0 - OX + int(round(cx * 0.06)), Y0)
        blit(cv.base, front, fm, X0 - OX, Y0)
        # silhouette edges against the bright sky catch the moonlight (1-px rim)
        covered = np.any(np.abs(cv.base - bg_copy) > 1e-4, axis=2)
        skylum = bg_copy[..., 0] * 0.3 + bg_copy[..., 1] * 0.5 + bg_copy[..., 2] * 0.2
        best = np.zeros((H, W), np.float32)
        for (ddx, ddy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb_open = ~np.roll(np.roll(covered, ddy, 0), ddx, 1)
            nb_lum = np.roll(np.roll(skylum, ddy, 0), ddx, 1)
            best = np.maximum(best, np.where(covered & nb_open, nb_lum, 0))
        rimm = best > 0.30
        if OPT['rim'] and rimm.any():
            rr_ = P[M_STONE] if variant != 'dawn' else P[M_TRIM]
            li = np.clip(((best - 0.30) / 0.6 * (len(rr_) - 1)).astype(int) + len(rr_) // 2, 0, len(rr_) - 1)
            cv.base[rimm] = np.maximum(cv.base[rimm], rr_[li][rimm])
        # windows, stained glass
        wl = P['win']
        for i, (m, seed, lvl0, kind, isfront) in enumerate(self.wins):
            on_t = self.win_on.get(i, 0) if win_t0 is None else win_t0
            on = 1.0 if windows_all else (clamp((t - on_t) / 0.08) if t >= on_t else 0.0)
            if kind == 'glass':
                on = 1.0 if (win_t0 is None or t >= win_t0) else 0.0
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
                g = P['glass'][seed % 3]
                lv = np.clip(((ys - ys.min()) // 4 + (xs % 2) + seed) % len(g), 0, len(g) - 1)
                cols = g[lv]
                cv.base[Yw[ok], Xw[ok]] = cols[ok]
                cv.emis[Yw[ok], Xw[ok]] += cols[ok] * 0.16
            else:
                lv = int(np.clip(round((2.2 + 2.6 * lvl0 * fl) * on), 0, len(wl) - 1))
                cv.base[Yw[ok], Xw[ok]] = wl[lv]
                cv.emis[Yw[ok], Xw[ok]] += P['glowcol'] * 0.22 * on * lvl0
        # lanterns on the crag path
        for (lx, ly) in self.lanterns:
            Xl, Yl = int(lx - OX + X0), int(ly + Y0)
            if 0 <= Xl < W and 0 <= Yl < H and variant != 'dawn':
                cv.base[Yl, Xl] = wl[4]
                cv.emis[Yl, Xl] += P['glowcol'] * 0.55
        # the clock just past midnight
        cxc, cyc = self.clock_c
        Xc, Yc = cxc - OX + X0, cyc + Y0
        if -20 < Yc < H + 20:
            for (L_, a_) in ((8, -math.pi / 2 + 0.02), (11, -math.pi / 2 + 0.10)):
                for r_ in range(0, L_):
                    px_, py_ = int(round(Xc + math.cos(a_) * r_)), int(round(Yc + math.sin(a_) * r_))
                    if 0 <= px_ < W and 0 <= py_ < H:
                        cv.base[py_, px_] = P[M_METAL][4]
        # pennants
        for (fx, fy) in self.flags:
            Xf, Yf = int(fx - OX + X0), int(fy + Y0)
            for j in range(10):
                wave = math.sin(t * 7 - j * 0.7) * (j / 10) * 2.2
                hgt = 3 - int(j / 4)
                for k in range(hgt):
                    px_, py_ = Xf + 1 + j, Yf + k + int(round(wave))
                    if 0 <= px_ < W and 0 <= py_ < H:
                        cv.base[py_, px_] = np.array([0.40, 0.05, 0.09], np.float32) if variant == 'night' else P[M_METAL][1 if k == hgt - 1 else 2]
        # crumble (dawn)
        if crumble is not None:
            gone, moving = crumble.draw(t, X0 - OX, Y0)
            cv.base[gone] = bg_copy[gone]
            cv.emis[gone] = 0
            for (Xm, Ym, col) in moving:
                ok = (Xm >= 0) & (Xm < W) & (Ym >= 0) & (Ym < H)
                cv.base[Ym[ok], Xm[ok]] = col[ok]
        open_sky = np.all(np.abs(cv.base - bg_copy) < 1e-4, axis=2)
        # wisps of the storm passing in front of the moon's rim (over open sky only)
        if variant != 'dawn':
            keep = cv.base.copy()
            kem = cv.emis.copy()
            self._swirl(cv, t, P, mxc, myc, front=True, variant=variant)
            if OPT['wisp_restore']:
                cv.base[~open_sky] = keep[~open_sky]
                cv.emis[~open_sky] = kem[~open_sky]
        open_sky2 = np.all(np.abs(cv.base - bg_copy) < 1e-4, axis=2)
        if OPT['moon_em_open']:
            cv.emis += moon_em * (open_sky & open_sky2)[..., None]
        else:
            cv.emis += moon_em
        if sun_em is not None:
            cv.emis += sun_em * open_sky[..., None]
        # cloud banks wrapping the mountain (the rock continues through them), ground mist at its foot
        if OPT['mist470'] is not None:
            self._mist(cv, t, P, cx, cy, *OPT['mist470'])
        self._mist(cv, t, P, cx, cy, *OPT['mist548'])
        ff_ = self.forest_far
        blit(cv.base, np.broadcast_to(P['mist'][1], ff_.shape + (3,)), ff_, X0 - OX + int(cx * -0.05), Y0)
        self._mist(cv, t, P, cx, cy, 700, 30, 0.42, 10, 1)
        fo = self.forest
        blit(cv.base, np.broadcast_to(P['tree'][1], fo.shape + (3,)), fo, X0 - OX - int(cx * 0.1), Y0 - int(cy * 0.1))
        # bats wheeling around the spires and across the moon
        if flock:
            for (ph, sp, rad, sz, ph2, tilt) in self.flock:
                ang = ph + t * sp * 0.75
                bx = mxc + math.cos(ang) * (30 + rad * 1.2)
                by = (self.moon_c[1] + 20 - cy) + math.sin(ang) * (16 + rad * 0.45) + math.sin(t * 2 + ph2 * 6) * 6 + tilt * 40
                draw_bat(cv.base, bx, by, 5 + sz * 5, (t * 7 * sp + ph2) % 1, P['tree'][0])
        if branch:
            br = self.branch
            blit(cv.base, np.broadcast_to(P['tree'][0], br.shape + (3,)), br, -20 - int(cx * 1.4), -20 - int(cy * 1.4))


class Crumble3(Crumble2):
    """the round-2 dawn crumble, fragment for fragment: groups and random draws come from the round-2
    materials, so every piece falls exactly as before; the masonry added in round 3 (sealed pockets,
    filled body) crumbles with its neighbours from its own random stream."""

    def __init__(self, c2, variant='dawn', t_start=99.8, t_end=103.9, seed=5):
        front, fm, back, bm = c2.shaded(variant)
        f0, b0 = c2.mat_f0, c2.mat_b0
        fm0, bm0 = f0 > 0, b0 > 0
        rng = np.random.default_rng(seed)
        arch = fm0 & (f0 != M_ROCK) & (f0 != M_MOSS) & ~c2.crag_mask
        arch |= fm0 & ~c2.crag_mask
        gone_front = fm0 & ~fm            # round-2 front pixels the fill removed (rock between walls)
        rows = np.mgrid[0:CWH, 0:CWW][0]
        self.frags = []

        def groups_of(m):
            ys, xs = np.nonzero(m & (rows < 470))
            if len(ys) == 0:
                return ys, xs, []
            cell = 6
            gx = (xs + ((ys // cell) % 2) * 3) // cell
            gy = ys // cell
            key = gx * 1000 + gy
            order = np.argsort(key, kind='stable')
            keys = key[order]
            return ys, xs, np.split(order, np.nonzero(np.diff(keys))[0] + 1)

        for (img, m, layer) in [(back, bm0, 0), (front, arch, 1)]:
            ys, xs, groups = groups_of(m)
            if not groups:
                continue
            ymin, ymax = ys.min(), ys.max()
            for g in groups:
                gy_, gx_ = ys[g], xs[g]
                u = (gy_.mean() - ymin) / max(1, ymax - ymin)
                ts = t_start + (t_end - t_start - 1.0) * (u ** 0.85) + rng.uniform(0, 0.45) + (0.2 if layer == 0 else 0)
                vx, gm = rng.uniform(-12, 12), rng.uniform(0.7, 1.3)
                if layer == 1:
                    keep = ~gone_front[gy_, gx_]
                    if not keep.any():
                        continue
                    gy_, gx_ = gy_[keep], gx_[keep]
                self.frags.append((ts, gx_, gy_, img[gy_, gx_], vx, gm))
        # the round-3 masonry
        rng2 = np.random.default_rng(seed + 1000)
        ys0, _, _ = groups_of(bm0)
        ymin, ymax = (ys0.min(), ys0.max()) if len(ys0) else (0, 470)
        ys, xs, groups = groups_of(bm & ~bm0)
        for g in groups:
            gy_, gx_ = ys[g], xs[g]
            u = np.clip((gy_.mean() - ymin) / max(1, ymax - ymin), 0, 1)
            ts = t_start + (t_end - t_start - 1.0) * (u ** 0.85) + rng2.uniform(0, 0.45) + 0.2
            self.frags.append((ts, gx_, gy_, back[gy_, gx_], rng2.uniform(-12, 12), rng2.uniform(0.7, 1.3)))
