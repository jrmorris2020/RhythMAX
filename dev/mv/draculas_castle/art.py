"""Shared procedural pixel-art generators: masonry, ironwork, candles, flames, bats, webs."""
import math
import numpy as np
import cv2
from core import *


# ----------------------------------------------------------------------------- masonry
def ashlar(h, w, seed, row_h=(12, 17), blk_w=(16, 34), mortar=1, x_off=0):
    """block ids, mortar mask, block-tone (per block random in [-1,1])"""
    rng = np.random.default_rng(seed)
    ids = np.zeros((h, w), np.int32)
    y = 0
    bid = 1
    tones = [0.0]
    row = 0
    while y < h:
        rh = int(rng.integers(row_h[0], row_h[1] + 1))
        x = -int(rng.integers(0, blk_w[1])) + x_off
        while x < w:
            bw = int(rng.integers(blk_w[0], blk_w[1] + 1))
            ids[y:y + rh, max(0, x):max(0, min(w, x + bw))] = bid
            tones.append(float(rng.uniform(-1, 1)))
            bid += 1
            x += bw
        y += rh
        row += 1
    mort = np.zeros((h, w), bool)
    mort[:, :-1] |= ids[:, :-1] != ids[:, 1:]
    mort[:-1, :] |= ids[:-1, :] != ids[1:, :]
    if mortar > 1:
        mort = cv2.dilate(mort.astype(np.uint8), np.ones((mortar, mortar), np.uint8)).astype(bool)
    tone = np.asarray(tones, np.float32)[ids]
    return ids, mort, tone


def block_height(mort, bevel=2.0, rough=0.0, seed=0):
    d = cv2.distanceTransform((~mort).astype(np.uint8), cv2.DIST_L2, 3).astype(np.float32)
    hgt = np.sqrt(np.clip(1 - (1 - np.clip(d / bevel, 0, 1)) ** 2, 0, 1))
    if rough > 0:
        hgt = hgt + rough * (fbm(mort.shape[0], mort.shape[1], 6, 3, seed) - 0.5)
    return hgt.astype(np.float32)


def cracks(h, w, n, seed, length=(6, 18)):
    rng = np.random.default_rng(seed)
    m = np.zeros((h, w), np.uint8)
    for _ in range(n):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        a = rng.uniform(0, 2 * math.pi)
        L = int(rng.integers(length[0], length[1]))
        for i in range(L):
            nx, ny = x + math.cos(a), y + math.sin(a)
            draw_line(m, x, y, nx, ny)
            x, y = nx, ny
            a += rng.normal(0, 0.5)
    return m.astype(bool)


# ----------------------------------------------------------------------------- strokes (iron, scrolls)
def stroke_mask(h, w, polylines, thick=2):
    m = np.zeros((h, w), np.uint8)
    for pts, th in polylines:
        p = np.round(np.asarray(pts, np.float64)).astype(np.int32)
        cv2.polylines(m, [p], False, 1, thickness=th if th else thick, lineType=cv2.LINE_8)
    return m.astype(bool)


def scroll(cx, cy, r, turns=1.25, ang0=0.0, direction=1, n=50, shrink=0.8):
    return spiral_pts(cx, cy, r, turns, ang0, direction, n, shrink)


# ----------------------------------------------------------------------------- flames
def flame_pixels(h_fl, w_fl, sway, seed_t):
    """returns list of (dx, dy, level) for a candle flame anchored at base (0,0), dy negative up.
    level: 0 outer, 1 mid, 2 core"""
    out = []
    H_ = max(2, int(round(h_fl)))
    for j in range(H_):
        u = (j + 0.5) / H_            # 0 base .. 1 tip
        prof = math.sin(math.pi * min(1.0, (u ** 0.55))) if u < 0.999 else 0
        half = w_fl * 0.5 * prof * (1.0 - 0.15 * u)
        cxo = sway * (u ** 1.6)
        xs = np.arange(math.floor(cxo - half - 1), math.ceil(cxo + half + 1) + 1)
        for x in xs:
            dxn = (x + 0.5 - cxo) / max(half, 0.35)
            if abs(dxn) <= 1.0:
                core = (abs(dxn) < 0.45 and 0.12 < u < 0.62)
                mid = (abs(dxn) < 0.8 and u < 0.85)
                lev = 2 if core else (1 if mid else 0)
                out.append((int(x), -j - 1, lev))
    return out


# ----------------------------------------------------------------------------- bats
_bat_cache = {}


def bat_mask(span, phase):
    """silhouette of a bat with wingspan ~span px, flap phase in [0,1). returns bool mask, anchor (cx,cy)"""
    q = int(phase * 6) % 6
    key = (int(span), q)
    if key in _bat_cache:
        return _bat_cache[key]
    s = max(4, int(span))
    if s <= 7:
        # tiny classic pixel bats
        pats = {
            0: ["X...X", ".XXX.", "..X.."],
            1: ["X...X", ".XXX.", "..X.."],
            2: [".....", "XXXXX", "..X.."],
            3: [".....", "XXXXX", ".X.X."],
            4: [".XXX.", "X.X.X", "....."],
            5: [".XXX.", "X.X.X", "....."],
        }
        if s >= 6:
            pats = {
                0: ["X.....X", ".X...X.", "..XXX..", "...X..."],
                1: ["X.....X", ".XX.XX.", "..XXX..", "...X..."],
                2: [".......", "XXX.XXX", "..XXX..", "...X..."],
                3: [".......", ".XXXXX.", "X.XXX.X", "...X..."],
                4: ["..XXX..", ".X.X.X.", "X.....X", "......."],
                5: [".......", "XXXXXXX", "..XXX..", "...X..."],
            }
        p = pats[q]
        m = np.array([[c == 'X' for c in row] for row in p], bool)
        res = (m, (m.shape[1] // 2, m.shape[0] // 2))
        _bat_cache[key] = res
        return res
    ang = math.sin(2 * math.pi * (q / 6.0)) * 0.9      # wing elevation (-0.9..0.9)
    half = s / 2.0
    bw = max(1.5, s * 0.07)
    bh = max(2.5, s * 0.20)
    pad = int(s * 0.7) + 4
    hgt = int(s * 1.2) + 8
    m = np.zeros((hgt, s + 2 * pad // 2 + 4), np.uint8)
    cx = m.shape[1] / 2.0
    cy = hgt / 2.0
    polys = []
    for side in (-1, 1):
        sh = (cx + side * bw * 0.6, cy - bh * 0.15)
        el = (cx + side * half * 0.42, cy - half * 0.55 * ang - s * 0.05)
        tip = (cx + side * half, cy - half * 0.85 * ang + s * 0.02)
        f1 = (cx + side * half * 0.78, cy - half * 0.35 * ang + s * 0.20)
        f2 = (cx + side * half * 0.48, cy - half * 0.12 * ang + s * 0.24)
        sc1 = (cx + side * half * 0.88, cy - half * 0.55 * ang + s * 0.10)
        sc2 = (cx + side * half * 0.62, cy - half * 0.20 * ang + s * 0.16)
        sc3 = (cx + side * half * 0.30, cy - half * 0.04 * ang + s * 0.15)
        body_low = (cx + side * bw * 0.5, cy + bh * 0.35)
        polys.append([sh, el, tip, sc1, f1, sc2, f2, sc3, body_low])
    for p in polys:
        cv2.fillPoly(m, [np.round(np.array(p)).astype(np.int32)], 1, lineType=cv2.LINE_8)
    cv2.ellipse(m, (int(round(cx)), int(round(cy))), (max(1, int(round(bw))), max(1, int(round(bh / 2)))), 0, 0, 360, 1, -1, lineType=cv2.LINE_8)
    # head + ears
    hx, hy = int(round(cx)), int(round(cy - bh / 2 - 1))
    cv2.circle(m, (hx, hy), max(1, int(round(bw * 0.9))), 1, -1, lineType=cv2.LINE_8)
    e = max(1, int(round(s * 0.05)))
    cv2.line(m, (hx - e, hy), (hx - e, hy - e - 1), 1, 1)
    cv2.line(m, (hx + e, hy), (hx + e, hy - e - 1), 1, 1)
    mm = m.astype(bool)
    ys, xs = np.nonzero(mm)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    mm = mm[y0:y1, x0:x1]
    res = (mm, (cx - x0, cy - y0))
    _bat_cache[key] = res
    return res


def draw_bat(dst_base, x, y, span, phase, col, rim=None, rim_dir=(1, -1), dst_mask=None):
    m, (ax, ay) = bat_mask(span, phase)
    X = int(round(x - ax))
    Y = int(round(y - ay))
    src = np.broadcast_to(col, m.shape + (3,))
    blit(dst_base, src, m, X, Y)
    if rim is not None and m.shape[0] > 3:
        sh = np.zeros_like(m)
        dx, dy = rim_dir
        # rim pixels: inside mask whose neighbour toward light is outside
        shifted = np.zeros_like(m)
        if dy < 0:
            shifted[1:, :] = m[:-1, :]
        else:
            shifted[:-1, :] = m[1:, :]
        edge = m & ~shifted
        blit(dst_base, np.broadcast_to(rim, m.shape + (3,)), edge, X, Y)
    if dst_mask is not None:
        blit(dst_mask, np.ones(m.shape, np.float32), m, X, Y)


# ----------------------------------------------------------------------------- cobwebs
def cobweb(h, w, cx, cy, anchors, rings=6, sag=0.18, seed=0, ox=0, oy=0):
    """radial web: strands from (cx,cy) to each anchor, with sagging spiral rings."""
    rng = np.random.default_rng(seed)
    m = np.zeros((h, w), np.uint8)
    anchors = list(anchors)
    for (ax, ay) in anchors:
        draw_line(m, cx - ox, cy - oy, ax - ox, ay - oy)
    for k in range(1, rings + 1):
        f = (k / (rings + 0.6)) ** 1.15 * rng.uniform(0.92, 1.05)
        for i in range(len(anchors) - 1):
            a, b = anchors[i], anchors[i + 1]
            p0 = (cx + (a[0] - cx) * f, cy + (a[1] - cy) * f)
            p1 = (cx + (b[0] - cx) * f, cy + (b[1] - cy) * f)
            midx = (p0[0] + p1[0]) / 2
            midy = (p0[1] + p1[1]) / 2
            L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            # sag towards web centre and downward
            vx, vy = cx - midx, cy - midy
            vl = math.hypot(vx, vy) + 1e-6
            ctrl = (midx + vx / vl * L * sag * 0.6, midy + vy / vl * L * sag * 0.6 + L * sag * 0.5)
            pts = bezier(p0, ctrl, p1, n=max(6, int(L)))
            p = np.round(pts - [ox, oy]).astype(np.int32)
            cv2.polylines(m, [p], False, 1, 1, lineType=cv2.LINE_8)
    return m.astype(bool)


def hanging_strand(h, w, x0, y0, x1, y1, sag, ox=0, oy=0):
    m = np.zeros((h, w), np.uint8)
    mid = ((x0 + x1) / 2, (y0 + y1) / 2 + sag)
    pts = bezier((x0, y0), mid, (x1, y1), n=40)
    cv2.polylines(m, [np.round(pts - [ox, oy]).astype(np.int32)], False, 1, 1, lineType=cv2.LINE_8)
    return m.astype(bool)


# ----------------------------------------------------------------------------- moon
def moon_sprite(r, seed=7, phase_light=(-0.35, -0.25)):
    """returns (rgb-level map 0..1 brightness, mask) for a full moon of radius r"""
    d = int(math.ceil(r * 2)) + 2
    yy, xx = np.mgrid[0:d, 0:d].astype(np.float32)
    cx = cy = d / 2.0
    nx = (xx + 0.5 - cx) / r
    ny = (yy + 0.5 - cy) / r
    rr = nx * nx + ny * ny
    mask = rr <= 1.0
    nz = np.sqrt(np.clip(1 - rr, 0, 1))
    limb = 0.80 + 0.20 * nz
    # maria: low-frequency dark patches
    big = fbm(d, d, max(3, int(r * 0.6)), 3, seed)
    maria = np.clip((big - 0.52) * 4.0, 0, 1)
    # craters
    rng = np.random.default_rng(seed + 3)
    cr = np.zeros((d, d), np.float32)
    for _ in range(int(r * 0.9)):
        a = rng.uniform(0, 2 * math.pi)
        rad = math.sqrt(rng.uniform(0, 0.85))
        px = cx + math.cos(a) * rad * r
        py = cy + math.sin(a) * rad * r
        s = rng.uniform(0.6, 0.11 * r + 1.2)
        dd = np.sqrt((xx + 0.5 - px) ** 2 + (yy + 0.5 - py) ** 2)
        ring = np.exp(-((dd - s) / 0.7) ** 2) * 0.5
        bowl = (dd < s) * 0.35
        # light from upper-left: rim bright on lower-right inside, shade upper-left
        side = ((xx + 0.5 - px) * phase_light[0] + (yy + 0.5 - py) * phase_light[1]) / (s + 1e-3)
        cr += bowl * np.clip(0.5 + side, 0, 1) - ring * 0.0 + np.exp(-((dd - s) / 0.8) ** 2) * np.clip(-side, 0, 1) * 0.35
    fine = fbm(d, d, 3, 2, seed + 9)
    b = limb * (1.0 - 0.34 * maria) - 0.10 * cr + 0.05 * (fine - 0.5)
    b = np.clip(b, 0, 1) * mask
    return b.astype(np.float32), mask


def shade_mask(mask, ramp, L=(-0.45, -0.75, 0.5), bevel_w=2.5, amb=0.18, k_lit=0.95, extra_h=None, dither=0.3, ox=0, oy=0, gain=1.0):
    """bevel-shade a silhouette: distance-transform bevel -> normals -> lambert -> palette ramp.
    returns rgb (h,w,3) (zeros outside mask)."""
    hgt = bevel_height(mask, bevel_w)
    if extra_h is not None:
        hgt = hgt + extra_h
    n = normals_from_height(hgt.astype(np.float32), 2.4)
    Lv = np.asarray(L, np.float32)
    Lv /= np.linalg.norm(Lv)
    nd = np.clip(n[..., 0] * Lv[0] + n[..., 1] * Lv[1] + n[..., 2] * Lv[2], 0, 1)
    v = np.clip((amb + k_lit * nd) * gain, 0, 1)
    thr = soften_thr(bayer_map(mask.shape[0], mask.shape[1], B4, ox, oy), dither)
    idx = quant(v, len(ramp), thr)
    out = ramp[idx]
    out[~mask] = 0
    return out


def swirl_field(h, w, t=0.0, seed=1, scale=1.0, warp=26.0, drift=(3.0, 0.6)):
    """domain-warped fbm (swirling SotN storm clouds), deterministic in t. returns (h,w) in ~[0,1]"""
    key = (h, w, seed, scale)
    cache = swirl_field.__dict__.setdefault('cache', {})
    if key not in cache:
        pad = 64
        H2, W2 = h + 2 * pad, w + 2 * pad
        cache[key] = (fbm(H2, W2, int(46 * scale), 5, seed), fbm(H2, W2, int(40 * scale), 4, seed + 7),
                      fbm(H2, W2, int(38 * scale), 4, seed + 13), fbm(H2, W2, int(26 * scale), 4, seed + 21), pad)
    A, B, Cn, D, pad = cache[key]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ox = (t * drift[0]) % 40.0
    oy = (t * drift[1]) % 40.0
    bx = xx + pad + ox
    by = yy + pad + oy
    q1 = cv2.remap(B, bx, by, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    q2 = cv2.remap(Cn, bx, by, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    wx = bx + warp * (q1 - 0.5) * 2 + 6 * math.sin(t * 0.13)
    wy = by + warp * (q2 - 0.5) * 2
    r1 = cv2.remap(D, wx, wy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    wx2 = bx + warp * 1.6 * (r1 - 0.5) * 2
    wy2 = by + warp * 1.6 * (q1 - 0.5) * 2
    v = cv2.remap(A, wx2, wy2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return v
