"""The castle on its crag under the moon: hand-laid procedural architecture with
material ids + normals, shaded per palette variant (night / blood / dawn)."""
import math
import numpy as np
import cv2
from core import *
from art import *

# materials
M_NONE, M_STONE, M_ROOF, M_ROCK, M_DARK, M_METAL, M_TRIM = 0, 1, 2, 3, 4, 5, 6

# ----------------------------------------------------------------------------- palettes (per variant)
PALS = {
    'night': {
        'sky': pal('#03030c', '#06071a', '#0a0c26', '#0f1333', '#151a42', '#1c2352', '#252d63', '#303a75',
                   '#3e4a88', '#52609c', '#6c7ab2'),
        'moon': pal('#5a5e7a', '#8a8ca0', '#b4b2b8', '#d6d0c2', '#ece4cc', '#fbf5df', '#fffdf2'),
        'cloud': pal('#0a0c22', '#10142e', '#171d3c', '#20284c', '#2c365e', '#3c4874', '#55628e', '#7784ac', '#a3aed0', '#d0d8ee'),
        M_STONE: pal('#06071a', '#0a0c22', '#10132e', '#171c3c', '#20284e', '#2c3762', '#3d4b7a', '#566894', '#7a8db2', '#a9b8d4'),
        M_ROOF: pal('#05051a', '#090a22', '#0e102c', '#151838', '#1e2248', '#292f5c', '#384072', '#4e588a', '#6d78a6'),
        M_ROCK: pal('#04050f', '#070918', '#0b0e22', '#11152e', '#191e3c', '#232a4c', '#303a60', '#434f78', '#5d6b92'),
        M_DARK: pal('#030308', '#05050e', '#080814'),
        M_METAL: pal('#08081a', '#14183a', '#2e3868', '#6f7eb0', '#c2cae6'),
        M_TRIM: pal('#0b0c24', '#151a3a', '#232b52', '#36426c', '#55628c', '#8090b8'),
        'win': pal('#3a1606', '#8a3410', '#d0661c', '#ffa33c', '#ffd27a', '#fff2c4'),
        'tree': pal('#020209', '#04050f', '#070818', '#0c0e22', '#151a36'),
        'mist': pal('#1a2148', '#26305c', '#344072', '#46548a', '#5e6ea2'),
        'glowcol': np.array([1.0, 0.62, 0.25], np.float32),
        'moonglow': np.array([0.55, 0.62, 0.95], np.float32),
    },
}


def _blood():
    p = {}
    p['sky'] = pal('#050106', '#0c0209', '#14030d', '#1e0512', '#2a0718', '#380a1e', '#480e24', '#5c122a',
                   '#741a30', '#8e2636', '#ab3a3e')
    p['moon'] = pal('#4a0a10', '#7a1418', '#a8221e', '#cc3a26', '#e4602e', '#f48a44', '#ffc078')
    p['cloud'] = pal('#0c0208', '#14030c', '#1e0612', '#2a0a18', '#3a0e1e', '#4e1424', '#681c2a', '#8a2a34', '#b2463e', '#e07a56')
    p[M_STONE] = pal('#080208', '#0e030d', '#160514', '#20081c', '#2c0c26', '#3c1230', '#521a3c', '#6e2648', '#923858', '#bc5268')
    p[M_ROOF] = pal('#070107', '#0c020b', '#130410', '#1c0618', '#270a20', '#360e2a', '#4a1434', '#641c40', '#84284e')
    p[M_ROCK] = pal('#050105', '#090208', '#0f040c', '#170612', '#200a18', '#2c0e20', '#3c142a', '#521c36', '#6c2844')
    p[M_DARK] = pal('#030103', '#050106', '#080209')
    p[M_METAL] = pal('#0c020a', '#260816', '#4e1428', '#a0404a', '#f08a78')
    p[M_TRIM] = pal('#0e020c', '#1a0614', '#2a0c1e', '#40142a', '#5e2038', '#8a344a')
    p['win'] = pal('#1a0420', '#3a0a46', '#6a1a7a', '#9a40b0', '#c87ae0', '#f0c8ff')
    p['tree'] = pal('#030102', '#060205', '#0a0309', '#10050e', '#1c0a18')
    p['mist'] = pal('#2a0a1c', '#3c1026', '#541a32', '#702a40', '#8e3e4e')
    p['glowcol'] = np.array([0.75, 0.35, 1.0], np.float32)
    p['moonglow'] = np.array([1.0, 0.25, 0.18], np.float32)
    return p


def _dawn():
    p = {}
    p['sky'] = pal('#0c1030', '#16184a', '#24205a', '#3a2a68', '#56346e', '#78406e', '#a0506a', '#c86866',
                   '#e8885e', '#fbb46a', '#ffe0a0')
    p['moon'] = pal('#7a6a8a', '#9a8ca8', '#bab0c4', '#d6cede', '#ece6f0', '#f8f4fa', '#ffffff')
    p['cloud'] = pal('#1c1844', '#2a2050', '#3c285a', '#542e62', '#723868', '#984468', '#c05a66', '#e07c64', '#f8a868', '#ffd896')
    p[M_STONE] = pal('#0e0a22', '#16102e', '#1e163a', '#281c46', '#342454', '#442e60', '#5c3a6a', '#7c4c70', '#a46470', '#d08a72')
    p[M_ROOF] = pal('#0c0820', '#140c2a', '#1c1236', '#261842', '#32204e', '#422a5a', '#583666', '#76466e', '#9c5c70')
    p[M_ROCK] = pal('#0a0618', '#100a22', '#16102c', '#1e1638', '#281c44', '#342452', '#46305e', '#5e3e68', '#7c5070')
    p[M_DARK] = pal('#08051a', '#0c0820', '#100a26')
    p[M_METAL] = pal('#140c26', '#2a1a3c', '#5a3a5a', '#c08070', '#ffd0a0')
    p[M_TRIM] = pal('#16102c', '#22183a', '#32224a', '#4a305a', '#6e4468', '#a06470')
    p['win'] = pal('#2a1410', '#5a2a18', '#8a4420', '#b0682c', '#d8984a', '#f0c070')
    p['tree'] = pal('#08061a', '#0e0a22', '#140e2c', '#1c1436', '#2a1e44')
    p['mist'] = pal('#5a4a78', '#7a5e86', '#9e7490', '#c48c94', '#e8aa9c')
    p['glowcol'] = np.array([1.0, 0.7, 0.4], np.float32)
    p['moonglow'] = np.array([1.0, 0.75, 0.55], np.float32)
    return p


PALS['blood'] = _blood()
PALS['dawn'] = _dawn()


# ----------------------------------------------------------------------------- G-buffer
class GBuf:
    def __init__(self, h, w):
        self.h, self.w = h, w
        self.mat = np.zeros((h, w), np.uint8)
        self.alb = np.zeros((h, w), np.float32)
        self.nrm = np.zeros((h, w, 3), np.float32)
        self.nrm[..., 2] = 1
        self.yy, self.xx = np.mgrid[0:h, 0:w].astype(np.float32)
        self.wins = []          # list of (mask(bool), seed, level)
        self.win_mask = np.zeros((h, w), bool)
        self.win_id = np.full((h, w), -1, np.int32)

    def put(self, m, mat, alb, nrm):
        self.mat[m] = mat
        self.alb[m] = alb[m] if np.ndim(alb) == 2 else alb
        if np.ndim(nrm) == 3:
            self.nrm[m] = nrm[m]
        else:
            self.nrm[m] = nrm
        # anything painted over windows hides them
        self.win_mask[m] = False
        self.win_id[m] = -1


def courses(gb, x0, x1, y0, y1, step=5, seed=0):
    """subtle masonry: horizontal course lines + staggered joints -> albedo modulation"""
    yy, xx = gb.yy, gb.xx
    row = np.floor((yy - y0) / step)
    joint_h = ((yy - y0) % step) < 1
    off = (row % 2) * 5
    joint_v = (((xx - x0 + off) % 11) < 1) & (hash_noise(gb.h, gb.w, seed) > 0.45)
    tone = fbm(gb.h, gb.w, 3, 2, seed)
    a = 0.95 + 0.10 * (tone - 0.5)
    a = np.where(joint_h, 0.86, a)
    a = np.where(joint_v & ~joint_h, 0.9, a)
    return a


_hn = {}


def hash_noise(h, w, seed):
    k = (h, w, seed)
    if k not in _hn:
        _hn[k] = np.random.default_rng(seed + 991).random((h, w)).astype(np.float32)
    return _hn[k]


def cyl_n(gb, cx, half):
    u = np.clip((gb.xx + 0.5 - cx) / max(half, 0.5), -0.98, 0.98)
    n = np.zeros((gb.h, gb.w, 3), np.float32)
    n[..., 0] = u
    n[..., 2] = np.sqrt(1 - u * u)
    return n


def cone_n(gb, cx, half_at, slope=0.55):
    """normals for a cone: half_at(y) = half width per row (array over yy)"""
    u = np.clip((gb.xx + 0.5 - cx) / np.maximum(half_at, 0.5), -0.98, 0.98)
    c = math.cos(math.atan(slope))
    s = math.sin(math.atan(slope))
    n = np.zeros((gb.h, gb.w, 3), np.float32)
    n[..., 0] = u * c
    n[..., 1] = -s
    n[..., 2] = np.sqrt(1 - u * u) * c
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def window(gb, x, y, w=2, h=4, arched=True, seed=0, lit=True, frame=True):
    """pointed window slit: dark recess, optional warm emissive light"""
    m = np.zeros((gb.h, gb.w), bool)
    m[y:y + h, x:x + w] = True
    if arched and w >= 2 and h >= 4:
        m[y, x] = False
        m[y, x + w - 1] = False if w > 2 else m[y, x + w - 1]
        if w == 2:
            m[y, x + 1] = False
            m[y - 1:y, x:x + 1] = False
    if frame:
        fr = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~m
        fr[y - 2:y, :] = fr[y - 2:y, :]
        gb.put(fr & ~gb.win_mask, M_DARK, 1.0, np.array([0, 0, 1], np.float32))
    gb.mat[m] = M_DARK
    if lit:
        idx = len(gb.wins)
        gb.wins.append((m, seed, 1.0))
        gb.win_mask |= m
        gb.win_id[m] = idx
    return m


def round_tower(gb, cx, half, y_top, y_bot, roof_h=0, roof_over=2, seed=0, wins=(), crenels=False, corbel=0, spire_pole=0, roof_slope=None):
    x0, x1 = cx - half, cx + half
    m = (gb.xx >= x0) & (gb.xx < x1) & (gb.yy >= y_top) & (gb.yy < y_bot)
    a = courses(gb, x0, x1, y_top, y_bot, step=5, seed=seed)
    gb.put(m, M_STONE, a, cyl_n(gb, cx, half))
    if corbel:
        # machicolation ring under the roof
        cm = (gb.xx >= x0 - 1) & (gb.xx < x1 + 1) & (gb.yy >= y_top) & (gb.yy < y_top + corbel)
        ca = np.where(((gb.xx.astype(int) - int(x0)) % 3 == 0) & (gb.yy >= y_top + corbel - 2), 0.55, 1.0)
        gb.put(cm, M_TRIM, ca, cyl_n(gb, cx, half + 1))
    if crenels:
        cr = (gb.xx >= x0 - 1) & (gb.xx < x1 + 1) & (gb.yy >= y_top - 4) & (gb.yy < y_top)
        merl = ((gb.xx.astype(int) - int(x0)) % 4 < 2) | (gb.yy >= y_top - 2)
        gb.put(cr & merl, M_STONE, 0.95, cyl_n(gb, cx, half + 1))
    if roof_h > 0:
        hw = half + roof_over
        yb = y_top + 1
        ya = y_top - roof_h
        tt = np.clip((gb.yy - ya) / max(1, (yb - ya)), 0, 1)
        half_at = hw * (tt ** 1.08)
        rm = (gb.yy >= ya) & (gb.yy < yb) & (np.abs(gb.xx + 0.5 - cx) <= half_at)
        slope = roof_slope if roof_slope is not None else hw / max(1.0, roof_h) * 1.4
        tiles = np.where(((gb.yy.astype(int) - int(ya)) % 3 == 0), 0.78, 1.0)
        gb.put(rm, M_ROOF, tiles, cone_n(gb, cx, half_at, slope=slope))
        # eave line
        ev = (gb.yy >= yb - 1) & (gb.yy < yb + 1) & (np.abs(gb.xx + 0.5 - cx) <= hw)
        gb.put(ev, M_TRIM, 1.0, cyl_n(gb, cx, hw))
        if spire_pole:
            pm = (np.abs(gb.xx + 0.5 - (cx)) < 0.6) & (gb.yy >= ya - spire_pole) & (gb.yy < ya + 1)
            gb.put(pm, M_METAL, 1.0, np.array([0.5, -0.3, 0.8], np.float32))
    for (wx, wy, ww, wh) in wins:
        window(gb, int(round(cx + wx)), int(wy), ww, wh, seed=seed + wy)
    return m


def square_tower(gb, x0, x1, y_top, y_bot, roof_h=0, roof_over=2, seed=0, wins=(), crenels=False, spire=False):
    """corner faces the viewer: left face shaded, right face lit"""
    cx = (x0 + x1) / 2.0
    m = (gb.xx >= x0) & (gb.xx < x1) & (gb.yy >= y_top) & (gb.yy < y_bot)
    a = courses(gb, x0, x1, y_top, y_bot, step=5, seed=seed)
    n = np.zeros((gb.h, gb.w, 3), np.float32)
    left = gb.xx + 0.5 < cx
    n[..., 0] = np.where(left, -0.62, 0.62)
    n[..., 2] = 0.78
    gb.put(m, M_STONE, a, n)
    # corner edge highlight line
    ce = m & (np.abs(gb.xx + 0.5 - cx) < 0.6)
    gb.alb[ce] *= 1.12
    if crenels:
        cr = (gb.xx >= x0 - 1) & (gb.xx < x1 + 1) & (gb.yy >= y_top - 4) & (gb.yy < y_top)
        merl = ((gb.xx.astype(int) - int(x0)) % 4 < 2) | (gb.yy >= y_top - 2)
        nn = n.copy()
        nn[..., 1] = -0.3
        gb.put(cr & merl, M_STONE, 1.0, nn / np.linalg.norm(nn, axis=2, keepdims=True))
    if roof_h > 0:
        hw = (x1 - x0) / 2.0 + roof_over
        yb = y_top + 1
        ya = y_top - roof_h
        tt = np.clip((gb.yy - ya) / max(1, (yb - ya)), 0, 1)
        half_at = hw * tt
        rm = (gb.yy >= ya) & (gb.yy < yb) & (np.abs(gb.xx + 0.5 - cx) <= half_at)
        rn = np.zeros((gb.h, gb.w, 3), np.float32)
        lft = gb.xx + 0.5 < cx
        s = min(0.85, hw / max(1.0, roof_h) * 2.2)
        rn[..., 0] = np.where(lft, -0.55, 0.55)
        rn[..., 1] = -s
        rn[..., 2] = 0.6
        rn /= np.linalg.norm(rn, axis=2, keepdims=True)
        tiles = np.where(((gb.yy.astype(int) - int(ya)) % 3 == 0), 0.8, 1.0)
        gb.put(rm, M_ROOF, tiles, rn)
        ridge = rm & (np.abs(gb.xx + 0.5 - cx) < 0.6)
        gb.alb[ridge] *= 1.15
        ev = (gb.yy >= yb - 1) & (gb.yy < yb + 1) & (np.abs(gb.xx + 0.5 - cx) <= hw)
        gb.put(ev, M_TRIM, 1.0, np.array([0.3, -0.2, 0.93], np.float32))
        if spire:
            pm = (np.abs(gb.xx + 0.5 - cx) < 0.6) & (gb.yy >= ya - spire) & (gb.yy < ya + 1)
            gb.put(pm, M_METAL, 1.0, np.array([0.5, -0.3, 0.8], np.float32))
    for (wx, wy, ww, wh) in wins:
        window(gb, int(round(x0 + wx)), int(wy), ww, wh, seed=seed + wy * 3)
    return m


def wall(gb, x0, x1, y_top, y_bot, seed=0, crenels=True, wins=(), n=None):
    m = (gb.xx >= x0) & (gb.xx < x1) & (gb.yy >= y_top) & (gb.yy < y_bot)
    a = courses(gb, x0, x1, y_top, y_bot, step=4, seed=seed) * 0.9
    nn = np.array([0.05, 0.0, 1.0], np.float32) if n is None else n
    gb.put(m, M_STONE, a, nn)
    if crenels:
        cr = (gb.xx >= x0) & (gb.xx < x1) & (gb.yy >= y_top - 3) & (gb.yy < y_top)
        merl = ((gb.xx.astype(int) - int(x0)) % 4 < 2) | (gb.yy >= y_top - 1)
        gb.put(cr & merl, M_STONE, 1.0, np.array([0.1, -0.55, 0.83], np.float32))
    for (wx, wy, ww, wh) in wins:
        window(gb, int(x0 + wx), int(wy), ww, wh, seed=seed + wx)
    return m


def gable(gb, x0, x1, y_eave, y_peak, y_bot, seed=0, rose=True):
    cx = (x0 + x1) / 2.0
    m = (gb.xx >= x0) & (gb.xx < x1) & (gb.yy >= y_eave) & (gb.yy < y_bot)
    tri = poly_mask(gb.h, gb.w, [(x0 - 1, y_eave + 1), (cx, y_peak), (x1 + 1, y_eave + 1)])
    a = courses(gb, x0, x1, y_peak, y_bot, step=4, seed=seed)
    gb.put(m | tri, M_STONE, a, np.array([0.08, 0, 1.0], np.float32))
    # coping along the gable edges
    edge = tri & ~cv2.erode(tri.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & (gb.yy < y_eave + 1)
    rn = np.zeros((gb.h, gb.w, 3), np.float32)
    rn[..., 0] = np.where(gb.xx < cx, -0.5, 0.6)
    rn[..., 1] = -0.6
    rn[..., 2] = 0.6
    gb.put(edge, M_TRIM, 1.0, rn / np.linalg.norm(rn, axis=2, keepdims=True))
    if rose:
        r = (x1 - x0) * 0.22
        cy = y_eave + r + 3
        rm = circle_mask(gb.h, gb.w, cx, cy, r)
        gb.mat[rm] = M_DARK
        ang = np.arctan2(gb.yy + 0.5 - cy, gb.xx + 0.5 - cx)
        rr = np.sqrt((gb.xx + 0.5 - cx) ** 2 + (gb.yy + 0.5 - cy) ** 2)
        petals = (np.cos(ang * 8) > 0.2) & (rr > r * 0.35) & (rr < r * 0.92)
        hub = rr < r * 0.3
        glass = rm & (petals | hub)
        idx = len(gb.wins)
        gb.wins.append((glass, seed + 77, 0.8))
        gb.win_mask |= glass
        gb.win_id[glass] = idx
        tr = cv2.dilate(rm.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~rm
        gb.put(tr, M_TRIM, 1.0, np.array([0.2, -0.2, 0.95], np.float32))
    return m | tri


def buttress(gb, x0, x1, y_top, y_bot, lean=1):
    pts = [(x0, y_bot), (x0, y_top + 6), (x0 + (x1 - x0) * 0.5, y_top), (x1, y_top + 3), (x1, y_bot)]
    m = poly_mask(gb.h, gb.w, pts)
    n = np.zeros((gb.h, gb.w, 3), np.float32)
    n[..., 0] = 0.7 * lean
    n[..., 2] = 0.7
    gb.put(m, M_STONE, 0.85, n)
    return m


def finial(gb, x, y, h=6, flag=False):
    m = (np.abs(gb.xx + 0.5 - x) < 0.6) & (gb.yy >= y - h) & (gb.yy < y)
    gb.put(m, M_METAL, 1.0, np.array([0.6, -0.2, 0.77], np.float32))
    ball = circle_mask(gb.h, gb.w, x, y - h * 0.45, 1.0)
    gb.put(ball, M_METAL, 1.2, np.array([0.7, -0.4, 0.6], np.float32))


def shade_gbuf(gb, pals, L, amb=0.12, fill_up=0.18, rim=0.0, rim_dir=None, dither_k=0.35, levels_bias=0.0, ox=0, oy=0, lit_k=1.0):
    """returns rgb image (h,w,3) and coverage mask"""
    h, w = gb.h, gb.w
    L = np.asarray(L, np.float32)
    L = L / np.linalg.norm(L)
    nd = gb.nrm[..., 0] * L[0] + gb.nrm[..., 1] * L[1] + gb.nrm[..., 2] * L[2]
    lit = np.clip(nd, 0, 1)
    up = np.clip(-gb.nrm[..., 1], 0, 1)
    v = gb.alb * (amb + (1 - amb) * lit * lit_k + fill_up * up)
    if rim and rim_dir is not None:
        R = np.asarray(rim_dir, np.float32)
        R /= np.linalg.norm(R)
        rd = np.clip(gb.nrm[..., 0] * R[0] + gb.nrm[..., 1] * R[1] + gb.nrm[..., 2] * R[2], 0, 1)
        v = v + rim * rd ** 3
    v = np.clip(v + levels_bias, 0, 1)
    out = np.zeros((h, w, 3), np.float32)
    thr = soften_thr(bayer_map(h, w, B4, ox, oy), dither_k)
    for mat in (M_STONE, M_ROOF, M_ROCK, M_DARK, M_METAL, M_TRIM):
        sel = gb.mat == mat
        if not sel.any():
            continue
        ramp = pals[mat]
        idx = quant(v, len(ramp), thr)
        if mat == M_DARK:
            idx = np.zeros_like(idx) + 1
        out[sel] = ramp[idx[sel]]
    return out, gb.mat > 0


def pinnacle(gb, x, y_base, h, w=3, mat=M_STONE):
    shaft_h = int(h * 0.35)
    m = (gb.xx >= x - w / 2) & (gb.xx < x + w / 2) & (gb.yy >= y_base - shaft_h) & (gb.yy < y_base)
    n = np.zeros((gb.h, gb.w, 3), np.float32)
    n[..., 0] = np.where(gb.xx + 0.5 < x, -0.6, 0.6)
    n[..., 2] = 0.8
    gb.put(m, mat, 0.95, n)
    ya = y_base - h
    tt = np.clip((gb.yy - ya) / max(1, (y_base - shaft_h - ya)), 0, 1)
    half = (w / 2 + 0.5) * tt
    sp = (gb.yy >= ya) & (gb.yy < y_base - shaft_h) & (np.abs(gb.xx + 0.5 - x) <= half + 0.01)
    rn = n.copy()
    rn[..., 1] = -0.5
    gb.put(sp, M_ROOF, 1.0, rn / np.linalg.norm(rn, axis=2, keepdims=True))
    # crockets: little nubs on both edges
    for yk in range(int(ya) + 3, int(y_base - shaft_h), 3):
        hh = (w / 2 + 0.5) * (yk - ya) / max(1, (y_base - shaft_h - ya))
        for side in (-1, 1):
            xk = int(round(x + side * (hh + 0.6)))
            if 0 <= xk < gb.w and 0 <= yk < gb.h:
                gb.mat[yk, xk] = M_ROOF
                gb.alb[yk, xk] = 1.0
                gb.nrm[yk, xk] = (0.6 * side, -0.5, 0.6)


def dormer(gb, cx, y, w=5, h=6, seed=0, lit=True):
    pts = [(cx - w / 2, y + h), (cx - w / 2, y + 2), (cx, y - 1), (cx + w / 2, y + 2), (cx + w / 2, y + h)]
    m = poly_mask(gb.h, gb.w, pts)
    n = np.zeros((gb.h, gb.w, 3), np.float32)
    n[..., 0] = np.where(gb.xx + 0.5 < cx, -0.4, 0.5)
    n[..., 1] = -0.3
    n[..., 2] = 0.8
    gb.put(m, M_TRIM, 0.9, n / np.linalg.norm(n, axis=2, keepdims=True))
    window(gb, int(round(cx - 0.5)), int(y + 3), 1, 2, arched=False, seed=seed, lit=lit, frame=False)


def flying_buttress(gb, x_wall, y_wall, x_pier, y_pier_top, y_bot, w=3):
    """arched strut from a pier up to a wall"""
    pier = (gb.xx >= x_pier - w / 2) & (gb.xx < x_pier + w / 2) & (gb.yy >= y_pier_top) & (gb.yy < y_bot)
    n = np.zeros((gb.h, gb.w, 3), np.float32)
    n[..., 0] = 0.6
    n[..., 2] = 0.8
    gb.put(pier, M_STONE, 0.9, n)
    pts = bezier((x_pier, y_pier_top + 2), ((x_pier + x_wall) / 2, y_pier_top - 2), (x_wall, y_wall), n=24)
    m = np.zeros((gb.h, gb.w), np.uint8)
    cv2.polylines(m, [np.round(pts).astype(np.int32)], False, 1, 2, lineType=cv2.LINE_8)
    gb.put(m.astype(bool), M_STONE, 0.95, np.array([0.3, -0.6, 0.74], np.float32))
    pinnacle(gb, x_pier, y_pier_top, 12, w=w)


def snap(img, palette, thr, k=0.5):
    """snap an rgb image to the nearest palette colours, ordered-dithering between the two nearest"""
    h, w = img.shape[:2]
    flat = img.reshape(-1, 3)
    d = ((flat[:, None, :] - palette[None, :, :]) ** 2).sum(-1)
    o = np.argsort(d, axis=1)[:, :2]
    i1, i2 = o[:, 0], o[:, 1]
    p1, p2 = palette[i1], palette[i2]
    seg = p2 - p1
    f = ((flat - p1) * seg).sum(-1) / np.maximum((seg * seg).sum(-1), 1e-9)
    f = np.clip(f, 0, 1)
    tt = soften_thr(thr.reshape(-1), k)
    pick = np.where(f > tt, i2, i1)
    return palette[pick].reshape(h, w, 3)
