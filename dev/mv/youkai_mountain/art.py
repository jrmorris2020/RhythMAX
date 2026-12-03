"""Procedural pixel-art assets: palettes, sky, moon, mountains, clouds, foliage, sprites."""
import math
import numpy as np
import cv2
from core import *

# ----------------------------------------------------------------------------- palettes
NIGHT_SKY = [(0.0, C('#04030d')), (0.30, C('#0a0822')), (0.55, C('#141038')), (0.78, C('#211a52')),
             (0.92, C('#33276b')), (1.0, C('#45307c'))]
MOON_PAL = pal('#2e2a4c', '#56507a', '#8c84a0', '#b9b0b0', '#d9cfb8', '#efe6cf')
MAPLE = pal('#1c0716', '#33091e', '#560d27', '#82142d', '#ad2333', '#d23e36', '#ee6638', '#ffa24a')
MAPLE_DUSK = pal('#120612', '#1f0a1e', '#36102a', '#521834', '#72203b', '#952c40')
ROCK = pal('#07060f', '#0e0b1c', '#16122b', '#201a3b', '#2b2450', '#3a3268', '#4d4583')
WATER = pal('#14244f', '#1e3b77', '#2c5da3', '#4a86cc', '#7ab4ec', '#b5e0ff', '#eefaff')
NEON_C = C('#19e6ff')
NEON_M = C('#ff2bd6')
NEON_Y = C('#ffd23f')
NEON_W = C('#ffffff')
NEON_O = C('#ff7a2b')
VERMILION = pal('#3a0710', '#6d0f15', '#a8201a', '#d8391f', '#f2602e', '#ff9a5a')
INK = C('#050309')

_cache = {}


def cached(key, fn):
    if key not in _cache:
        _cache[key] = fn()
    return _cache[key]


# ----------------------------------------------------------------------------- stars
def make_stars(n, seed, y0=0, y1=H, x0=0, x1=W):
    rng = np.random.default_rng(seed)
    xs = rng.integers(x0, x1, n)
    ys = rng.integers(y0, y1, n)
    mag = rng.random(n) ** 2.2
    ph = rng.random(n) * 6.283
    fr = 0.6 + rng.random(n) * 2.2
    hue = rng.random(n)
    return xs, ys, mag, ph, fr, hue


def draw_stars(cv, t, stars, alpha=1.0, oy=0.0, ox=0.0, wrap_h=None, twinkle=1.0, tint=None):
    xs, ys, mag, ph, fr, hue = stars
    yy = ys + oy
    xx = xs + ox
    if wrap_h:
        yy = np.mod(yy, wrap_h)
        xx = np.mod(xx, W)
    tw = 0.65 + 0.35 * np.sin(ph + t * fr * twinkle)
    b = np.clip((0.25 + 0.95 * mag) * tw * alpha, 0, 1.2)
    cols = np.stack([b * 0.85, b * 0.9, b], axis=1)
    if tint is not None:
        cols = cols * np.asarray(tint, np.float32)[None, :]
    sel = mag < 0.85
    xi = np.asarray(xx[sel]).astype(np.int32)
    yi = np.asarray(yy[sel]).astype(np.int32)
    ok = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
    xi, yi, cs = xi[ok], yi[ok], cols[sel][ok]
    cv.base[yi, xi] = np.maximum(cv.base[yi, xi], cs)
    big = ~sel
    for x, y, c in zip(xx[big], yy[big], cols[big]):
        c = np.asarray(c, np.float32)
        for dx, dy, k in ((0, 0, 1.2), (1, 0, 0.45), (-1, 0, 0.45), (0, 1, 0.45), (0, -1, 0.45)):
            px, py = int(x + dx), int(y + dy)
            if 0 <= px < W and 0 <= py < H:
                cv.base[py, px] = np.maximum(cv.base[py, px], np.minimum(c * k, 1))
        put(cv.emis, x, y, c * 0.7)


# ----------------------------------------------------------------------------- sky with moon halo
def sky_field(h, stops_n, top=0.0, bottom=1.0):
    y = (np.arange(h, dtype=np.float32) + 0.5) / h
    return np.interp(y, [top, bottom], [0, stops_n - 1]).astype(np.float32)


def make_sky(h, stops, moon=None, halo=2.4, halo_r=3.2, w=W):
    """dithered gradient sky. moon=(cx, cy, R) adds a soft dithered halo."""
    pos = np.array([s[0] for s in stops], np.float32)
    cols = np.stack([s[1] for s in stops])
    y = (np.arange(h, dtype=np.float32) + 0.5) / h
    v = np.interp(y, pos, np.arange(len(stops), dtype=np.float32))
    field = np.repeat(v[:, None], w, axis=1)
    if moon is not None:
        cx, cy, R = moon
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / R
        field = field + halo * np.clip(1.0 - (d - 1.0) / halo_r, 0, 1) ** 2.2
    return pal_map(np.clip(field, 0, len(stops) - 1), cols)


def moon_sprite(R, seed=7, light=(-0.45, -0.35), palette=MOON_PAL):
    def build():
        n = 2 * R + 1
        yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
        d2 = xx ** 2 + yy ** 2
        mask = d2 <= (R + 0.35) ** 2
        nx, ny = xx / R, yy / R
        nz = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, 0, 1))
        L = np.array([light[0], light[1], 0.8])
        L = L / np.linalg.norm(L)
        sh = nx * L[0] + ny * L[1] + nz * L[2]
        maria = fbm(n, n, max(3, R / 2.2), 3, seed)
        v = 2.6 + 2.0 * sh
        v -= 1.3 * np.clip((maria - 0.52) * 5, 0, 1)
        rng = np.random.default_rng(seed + 1)
        for _ in range(max(3, R // 5)):
            a = rng.random() * 6.283
            rr = rng.random() ** 0.6 * R * 0.78
            cx, cy = math.cos(a) * rr, math.sin(a) * rr
            cr = 1.2 + rng.random() * R * 0.13
            dd = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
            v -= 0.9 * (dd < cr)
            v += 0.7 * ((dd >= cr) & (dd < cr + 1.2) & ((xx - cx) + (yy - cy) > 0))
        rim = (d2 > (R - 1.3) ** 2) & mask
        v = np.where(rim, np.minimum(v, 3.3), v)
        rgb = pal_map(np.clip(v, 0, len(palette) - 1), palette)
        return rgb.astype(np.float32), mask
    return cached(('moon', R, seed, light), build)


def draw_moon(cv, cx, cy, R, glow=0.10, seed=7, light=(-0.45, -0.35), palette=MOON_PAL, tint=None):
    rgb, m = moon_sprite(R, seed, light, palette)
    if tint is not None:
        rgb = rgb * np.asarray(tint, np.float32)
    blit(cv.base, rgb, m, cx - R, cy - R)
    if glow > 0:
        blit(cv.emis, rgb * glow, m, cx - R, cy - R)


# ----------------------------------------------------------------------------- mountains
def ridge(width, x_peak, y_top, y_base, spread, rough, cell, seed, power=0.9, extra=None):
    x = np.arange(width, dtype=np.float64)
    d = np.abs(x - x_peak) / spread
    prof = y_top + (y_base - y_top) * np.clip(d, 0, 4) ** power
    n = fbm1d(width, cell, 5, seed)
    prof += (n - 0.5) * 2 * rough
    if extra:
        for (xp, yt, sp, pw) in extra:
            d2 = np.abs(x - xp) / sp
            prof = np.minimum(prof, yt + (y_base - yt) * np.clip(d2, 0, 4) ** pw + (n - 0.5) * rough)
    return prof


def massif(width, peaks, base_y, rough, cell, seed, rough_top=1.0):
    """natural mountain profile: max of exp(-|u|^p) bumps + fBm ridge noise (stronger near summits)."""
    x = np.arange(width, dtype=np.float64)
    h = np.zeros(width)
    for (xp, yt, s, p) in peaks:
        u = np.abs(x - xp) / s
        h = np.maximum(h, (base_y - yt) * np.exp(-u ** p))
    n = fbm1d(width, cell, 5, seed) - 0.5
    hn = h / max(1e-6, h.max())
    return base_y - h + n * 2 * rough * (0.35 + 0.65 * hn * rough_top)


def render_mountain(width, height, prof, palette, light=(-1.0, 0.0), seed=3, face_cell=9,
                    rim=None, rim_w=1, texture=1.0, vgrad=1.2, gully=0.6, base_level=0.55):
    """silhouette with shaded rocky face. light=(lx, ly) points toward the light (x right, y down)."""
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    top = prof[None, :].astype(np.float32)
    mask = yy >= np.round(top)
    nse = fbm(height, width, face_cell, 3, seed)
    # vertical gullies: noise stretched along y
    g = fbm(max(8, height // 5), width, max(2.0, face_cell * 0.45), 3, seed + 3)
    g = cv2.resize(g, (width, height), interpolation=cv2.INTER_CUBIC)
    hgt = nse * (1 - gully) + g * gully
    gx = cv2.Sobel(hgt, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(hgt, cv2.CV_32F, 0, 1, ksize=3)
    slope = np.gradient(prof)[None, :].astype(np.float32)
    shade = -(gx * light[0] + gy * light[1]) * 5.0 * texture
    shade += np.clip(slope, -3, 3) * light[0] * 0.6
    depth = np.clip((yy - top) / 70.0, 0, 1)
    v = (len(palette) - 1) * base_level + shade - depth * vgrad
    rgb = pal_map(np.clip(v, 0, len(palette) - 1), palette)
    if rim is not None:
        face_light = (slope[0] * light[0]) > -0.15
        for k in range(rim_w):
            rr = np.round(prof).astype(int) + k
            ok = (rr >= 0) & (rr < height) & face_light
            cols = np.nonzero(ok)[0]
            rgb[rr[cols], cols] = rim if k == 0 else mix(rim, rgb[rr[cols], cols], 0.5)
    return rgb.astype(np.float32), mask


# ----------------------------------------------------------------------------- clouds
def cloud_band(width, height, seed, top_y, amp, cell, palette, light_top=True, dens=0.5, puff=10):
    """sea of clouds band: puffy top edge from 1D noise, shaded body."""
    x = np.arange(width)
    prof = top_y + (fbm1d(width, puff * 2.0, 4, seed) - 0.5) * 2 * amp
    # puffs: add circular bumps
    rng = np.random.default_rng(seed)
    bumps = np.full(width, 1e9)
    for _ in range(int(width / puff * 1.6)):
        cx = rng.random() * width
        r = puff * (0.6 + rng.random() * 0.9)
        cy = top_y + (rng.random() - 0.3) * amp * 1.4 + r * 0.55
        dx = x - cx
        inside = np.abs(dx) < r
        yb = np.where(inside, cy - np.sqrt(np.clip(r * r - dx * dx, 0, None)), 1e9)
        bumps = np.minimum(bumps, yb)
    prof = np.minimum(prof, bumps)
    yy = np.arange(height, dtype=np.float32)[:, None]
    mask = yy >= prof[None, :]
    nse = fbm(height, width, cell, 4, seed + 9)
    depth = (yy - prof[None, :]) / max(8.0, amp * 1.6)
    v = (len(palette) - 1) * (1.0 - np.clip(depth, 0, 1.3) * 0.75) + (nse - 0.5) * 2.2
    if not light_top:
        v = (len(palette) - 1) - v
    rgb = pal_map(np.clip(v, 0, len(palette) - 1), palette)
    return rgb.astype(np.float32), mask


def cloud_wisps(width, height, seed, cell, thresh, palette, stretch=3.0):
    """thin horizontal wispy clouds: noise stretched along x, thresholded with dithered edge."""
    ws = max(4, int(width / stretch))
    n = fbm(height, ws, cell / stretch * 1.5, 4, seed)
    n = cv2.resize(n, (width, height), interpolation=cv2.INTER_CUBIC)
    # fade top & bottom so the band has soft edges
    yy = (np.arange(height, dtype=np.float32)[:, None] + 0.5) / height
    n = n - 0.25 * (np.abs(yy - 0.5) * 2) ** 2
    cov = np.clip((n - thresh) / 0.10, 0, 1)
    mask = dither_mask(cov * 0.999)
    v = np.clip((n - thresh) / 0.22, 0, 1) * (len(palette) - 1)
    rgb = pal_map(v, palette)
    return rgb.astype(np.float32), mask


# ----------------------------------------------------------------------------- foliage
def blob_canopy(width, height, seed, n, rmin, rmax, palette, light=(-0.6, -0.8), edge_noise=0.35,
                y_bias=None, base=0.42, contrast=1.0, x_range=None):
    """many shaded leafy blobs, painter-ordered top to bottom. returns rgb, mask, idx"""
    rng = np.random.default_rng(seed)
    idx = np.full((height, width), -1.0, np.float32)
    nse = fbm(height, width, 3.0, 2, seed + 5)
    L = np.array([light[0], light[1], 0.7])
    L /= np.linalg.norm(L)
    blobs = []
    for _ in range(n):
        r = rmin + (rmax - rmin) * rng.random() ** 1.5
        if x_range is None:
            cx = rng.random() * width
        else:
            cx = x_range[0] + rng.random() * (x_range[1] - x_range[0])
        cy = rng.random() * height if y_bias is None else y_bias(rng)
        blobs.append((cy, cx, r))
    blobs.sort()
    P = len(palette) - 1
    for cy, cx, r in blobs:
        x0, x1 = int(max(0, cx - r - 2)), int(min(width, cx + r + 3))
        y0, y1 = int(max(0, cy - r - 2)), int(min(height, cy + r + 3))
        if x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dx, dy = (xx - cx) / r, (yy - cy) / r
        d = np.sqrt(dx * dx + dy * dy)
        rr = 1.0 + (nse[y0:y1, x0:x1] - 0.5) * 2 * edge_noise
        inside = d <= rr
        nz = np.sqrt(np.clip(1 - d * d, 0, 1))
        sh = dx * L[0] + dy * L[1] + nz * L[2]
        v = P * (base + 0.5 * contrast * sh) + (nse[y0:y1, x0:x1] - 0.5) * 2.0
        sub = idx[y0:y1, x0:x1]
        sub[inside] = np.clip(v[inside], 0, P)
    mask = idx >= 0
    rgb = pal_map(np.clip(idx, 0, P), palette)
    return rgb.astype(np.float32), mask, idx


# ----------------------------------------------------------------------------- maple leaves
def _leaf_poly(size, ang, sx):
    pts = []
    lobes = [(0, 1.0), (1, 0.62), (2, 0.92), (3, 0.62), (4, 1.0)]
    # 5-lobe star: tips at angles spread over the top, notches between
    tip_angles = [-150, -115, -90, -65, -30]
    tip_len = [0.78, 0.92, 1.0, 0.92, 0.78]
    out = []
    for i, (a, l) in enumerate(zip(tip_angles, tip_len)):
        a_r = math.radians(a)
        out.append((math.cos(a_r) * l, math.sin(a_r) * l))
        if i < 4:
            an = math.radians((a + tip_angles[i + 1]) / 2)
            out.append((math.cos(an) * 0.42, math.sin(an) * 0.42))
    out.append((math.cos(math.radians(-10)) * 0.4, math.sin(math.radians(-10)) * 0.4 + 0.2))
    out.append((0.08, 0.45))
    out.append((0.0, 0.95))  # stem
    out.append((-0.08, 0.45))
    out.append((math.cos(math.radians(-170)) * 0.4, math.sin(math.radians(-170)) * 0.4 + 0.2))
    ca, sa = math.cos(ang), math.sin(ang)
    s = size * 0.5
    res = []
    for x, y in out:
        x *= sx
        res.append((x * ca - y * sa, x * sa + y * ca))
    return [(x * s, y * s) for x, y in res]


LEAF_COLS = [
    (C('#c32a3a'), C('#ee5a3e'), C('#6e1128')),   # crimson
    (C('#e2602a'), C('#ffa548'), C('#7d2a14')),   # orange
    (C('#e9b232'), C('#fff08c'), C('#86561a')),   # gold
    (C('#a3163a'), C('#e2385a'), C('#4d0a24')),   # deep red
]


def leaf_sprite(size, rot_i, flut, col_i):
    """rot_i in 0..15, flut in 0..5 (face width), col_i into LEAF_COLS"""
    key = ('leaf', size, rot_i, flut, col_i)

    def build():
        sx = [1.0, 0.72, 0.38, -0.38, -0.72, -1.0][flut]
        ang = rot_i / 16.0 * 2 * math.pi
        pts = _leaf_poly(size, ang, sx)
        n = size + 3
        m = np.zeros((n, n), np.uint8)
        c = n / 2.0
        a = np.array([(x + c, y + c) for x, y in pts])
        cv2.fillPoly(m, [np.round(a).astype(np.int32)], 1, cv2.LINE_8)
        mask = m.astype(bool)
        base, hi, dark = LEAF_COLS[col_i]
        if sx < 0:
            base, hi = base * 0.72, base * 0.95
        rgb = np.zeros((n, n, 3), np.float32)
        rgb[:] = base
        # highlight upper-left pixels, dark lower-right edge
        up = mask & ~np.roll(mask, 1, axis=0)
        lf = mask & ~np.roll(mask, 1, axis=1)
        dn = mask & ~np.roll(mask, -1, axis=0)
        rgb[up | lf] = hi
        rgb[dn] = dark
        if not mask.any():
            mask[n // 2, n // 2] = True
            rgb[n // 2, n // 2] = base
        return rgb, mask
    return cached(key, build)


class LeafField:
    """deterministic falling maple leaves (screen space, with optional camera scroll)."""

    def __init__(self, n, seed, sizes=(5, 7, 9), speed=(18, 42), sway=(6, 22), cols=(0, 0, 1, 1, 2, 3), wind=6.0):
        rng = np.random.default_rng(seed)
        self.n = n
        self.x0 = rng.random(n) * (W + 60) - 30
        self.y0 = rng.random(n) * (H + 60)
        self.size = rng.choice(sizes, n)
        self.vy = speed[0] + rng.random(n) * (speed[1] - speed[0])
        self.vy *= (0.6 + self.size / max(sizes) * 0.6)
        self.sw = sway[0] + rng.random(n) * (sway[1] - sway[0])
        self.sf = 0.5 + rng.random(n) * 1.3
        self.ph = rng.random(n) * 6.283
        self.rs = (rng.random(n) - 0.5) * 6.0
        self.fs = 1.5 + rng.random(n) * 3.0
        self.col = rng.choice(cols, n)
        self.wind = wind
        self.depth = self.size / max(sizes)

    def draw(self, cv, t, scroll=0.0, alpha=1.0, count=None, wind_gust=0.0, freeze_t=None, emis=0.0, xscroll=0.0):
        tt = t if freeze_t is None else freeze_t
        n = self.n if count is None else min(self.n, int(count))
        span = H + 60
        for i in range(n):
            y = (self.y0[i] + self.vy[i] * tt + scroll * self.depth[i]) % span - 30
            x = self.x0[i] + math.sin(tt * self.sf[i] + self.ph[i]) * self.sw[i] + (self.wind + wind_gust) * tt * self.depth[i] + xscroll * self.depth[i]
            x = (x + 30) % (W + 60) - 30
            rot = int((tt * self.rs[i] / 6.283 * 16 + self.ph[i] * 3)) % 16
            fl = int((tt * self.fs[i] + self.ph[i]) % 6)
            rgb, m = leaf_sprite(int(self.size[i]), rot, fl, int(self.col[i]))
            hs = m.shape[0] // 2
            blit(cv.base, rgb, m, x - hs, y - hs, alpha=alpha if alpha < 1 else 1.0)
            if emis > 0:
                blit(cv.emis, rgb * emis, m, x - hs, y - hs)


# ----------------------------------------------------------------------------- crows
def crow_polys(x, y, size, phase, facing=1, bank=0.0):
    """crow seen from below/behind: body + two fingered wings. phase 0..1 flap cycle."""
    s = size / 22.0
    fl = math.sin(phase * 2 * math.pi)
    e = -fl * 2.2          # elbow vertical offset
    w = -fl * 5.0          # wrist / tip vertical offset
    right = [(1.0, -0.8), (4.5, -1.8 + e * 0.6), (8.0, -2.4 + e), (11.5, -2.0 + w), (13.2, -1.0 + w * 1.15),
             (12.6, 0.0 + w * 1.1), (11.8, -0.3 + w), (11.6, 0.9 + w), (10.6, 0.4 + w * 0.95), (10.2, 1.4 + w * 0.9),
             (9.0, 0.9 + w * 0.8), (7.0, 1.6 + e), (4.0, 1.8 + e * 0.5), (1.0, 1.3)]
    left = [(-px, py) for px, py in right]
    body = [(-1.2, -2.6), (0, -3.4), (1.2, -2.6), (1.6, 0.2), (1.2, 2.8), (0, 3.4), (-1.2, 2.8), (-1.6, 0.2)]
    tail = [(-0.9, 2.6), (0.9, 2.6), (2.0, 5.6), (0.6, 5.0), (0, 5.8), (-0.6, 5.0), (-2.0, 5.6)]
    head = [(-0.8, -2.8), (0.8, -2.8), (0.9, -4.0), (0.3, -5.2), (-0.3, -5.2), (-0.9, -4.0)]
    cb, sb = math.cos(bank), math.sin(bank)

    def tr(pts):
        out = []
        for px, py in pts:
            px *= facing
            rx, ry = px * cb - py * sb, px * sb + py * cb
            out.append((x + rx * s, y + ry * s))
        return out
    return [tr(left), tr(right), tr(tail), tr(body), tr(head)]


def draw_crow(img, x, y, size, phase, facing=1, col=None, rim=None, emis=None, ecol=None, bank=0.0):
    col = C('#06040b') if col is None else col
    ps = crow_polys(x, y, size, phase, facing, bank)
    for p in ps:
        poly(img, p, col)
    if rim is not None and size >= 14:
        for p in ps[:2]:
            polyline(img, p[:5], rim)
    if emis is not None and ecol is not None:
        for p in ps:
            polyline(emis, p, ecol, closed=True)


# ----------------------------------------------------------------------------- torii
def torii_shapes(cx, base_y, sc, tilt=0.0):
    """return list of (name, polygon) for a torii with base centre (cx, base_y), scale sc = px per unit."""
    def P(pts):
        return [(cx + x * sc, base_y - y * sc) for x, y in pts]
    shapes = []
    # pillars (hashira), slight inward lean
    for sgn in (-1, 1):
        shapes.append(('pillar', P([(sgn * 1.32, 0), (sgn * 1.0, 0), (sgn * 0.96, 2.62), (sgn * 1.24, 2.62)])))
        # base stones (kamaki)
        shapes.append(('kamaki', P([(sgn * 1.40, 0), (sgn * 0.92, 0), (sgn * 0.94, 0.22), (sgn * 1.38, 0.22)])))
    # nuki (tie beam)
    shapes.append(('nuki', P([(-1.62, 2.02), (1.62, 2.02), (1.62, 2.22), (-1.62, 2.22)])))
    # gakuzuka (centre strut)
    shapes.append(('strut', P([(-0.11, 2.22), (0.11, 2.22), (0.11, 2.55), (-0.11, 2.55)])))
    # shimaki (lower lintel)
    shapes.append(('shimaki', P([(-1.78, 2.55), (1.78, 2.55), (1.80, 2.72), (-1.80, 2.72)])))
    # kasagi (top lintel, upturned ends)
    shapes.append(('kasagi', P([(-2.05, 2.98), (-1.85, 2.72), (1.85, 2.72), (2.05, 2.98), (2.18, 3.12),
                                (1.6, 3.0), (0, 2.96), (-1.6, 3.0), (-2.18, 3.12)])))
    return shapes


def draw_torii(cv, cx, base_y, sc, col_main=None, col_dark=None, col_top=None, neon=None, neon_amt=0.0,
               outline_only=False, light=None):
    col_main = VERMILION[3] if col_main is None else col_main
    col_dark = VERMILION[1] if col_dark is None else col_dark
    col_top = C('#120609') if col_top is None else col_top
    shapes = torii_shapes(cx, base_y, sc)
    for name, pts in shapes:
        if not outline_only:
            c = col_top if name in ('kasagi', 'kamaki') else col_main
            poly(cv.base, pts, c)
            if sc >= 10 and name in ('pillar',):
                # shaded right half
                xs = [p[0] for p in pts]
                xm = (min(xs) + max(xs)) / 2
                ys = [p[1] for p in pts]
                dark = [(xm + (max(xs) - xm) * 0.1, max(ys)), (max(xs), max(ys)), (max(xs) - (max(xs) - min(xs)) * 0.1, min(ys)), (xm, min(ys))]
                poly(cv.base, dark, col_dark)
            if light is not None and sc >= 8 and name in ('kasagi', 'shimaki', 'nuki'):
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                line(cv.base, (min(xs) + 1, min(ys)), (max(xs) - 1, min(ys)), light)
        if neon is not None and neon_amt > 0:
            polyline(cv.emis, pts, neon * neon_amt, closed=True)
            if outline_only:
                polyline(cv.base, pts, np.minimum(neon * 0.6 + 0.35, 1) * min(1, neon_amt), closed=True)


# ----------------------------------------------------------------------------- bullets & glows
def draw_bullet(cv, x, y, r, col, core=None, emis_amt=0.9):
    core = NEON_W if core is None else core
    if r <= 1:
        put(cv.base, x, y, core)
        put(cv.emis, x, y, col * emis_amt)
        return
    circle(cv.base, (x, y), r, col)
    circle(cv.base, (x, y), max(0, r - 1), core)
    circle(cv.emis, (x, y), r, col * emis_amt)


def draw_rice(cv, x, y, ang, ln, col, emis_amt=0.9):
    dx, dy = math.cos(ang) * ln, math.sin(ang) * ln
    line(cv.base, (x - dx, y - dy), (x + dx, y + dy), col, 2)
    line(cv.base, (x - dx * 0.5, y - dy * 0.5), (x + dx * 0.5, y + dy * 0.5), NEON_W, 1)
    line(cv.emis, (x - dx, y - dy), (x + dx, y + dy), col * emis_amt, 2)


def ring(cv, cx, cy, r, col, amt=1.0, th=1, base_too=True):
    if r < 0.5:
        return
    circle(cv.emis, (cx, cy), r, col * amt, th)
    if base_too:
        circle(cv.base, (cx, cy), r, np.minimum(col * 0.5 + 0.5 * amt, 1.0), th)


def hitodama(cv, x, y, sz, t, ph, col=None):
    col = C('#7fd8ff') if col is None else col
    wob = math.sin(t * 7 + ph) * 1.5
    pts = [(x, y - sz * 0.2)]
    for k in range(1, 6):
        pts.append((x + math.sin(t * 6 + ph + k) * k * 0.5 + wob * k * 0.2, y + k * sz * 0.55))
    for (px, py), rr in zip(pts, [sz * 0.75, sz * 0.6, sz * 0.45, sz * 0.32, sz * 0.2, sz * 0.1]):
        circle(cv.base, (px, py), rr, mix(col, NEON_W, 0.35 if rr > sz * 0.5 else 0.0))
        circle(cv.emis, (px, py), rr, col * 0.8)
    circle(cv.base, (x, y), max(1, sz * 0.35), NEON_W)


def lantern(cv, x, y, sz=1, flick=1.0, col=None):
    """chouchin paper lantern, top-centre at (x, y). sz 1..3"""
    col = C('#e2452b') if col is None else col
    w, h = 2 + sz * 2, 3 + sz * 3
    rect(cv.base, x - w // 2, y, x - w // 2 + w, y + h, col)
    rect(cv.base, x - w // 2 + 1, y + 1, x - w // 2 + w - 1, y + h - 1, mix(col, C('#ffd27a'), 0.65 * flick))
    rect(cv.base, x - w // 2, y, x - w // 2 + w, y + 1, INK)
    rect(cv.base, x - w // 2, y + h - 1, x - w // 2 + w, y + h, INK)
    if sz >= 2:
        rect(cv.base, x - w // 2, y + h // 2, x - w // 2 + w, y + h // 2 + 1, mix(col, INK, 0.4))
    rect(cv.emis, x - w // 2, y + 1, x - w // 2 + w, y + h - 1, C('#ff7a2a') * 0.75 * flick)


def sky_lantern(cv, x, y, sz, flick):
    """floating paper sky-lantern (trapezoid)"""
    w0, w1, h = sz * 1.2, sz * 1.7, sz * 2.2
    pts = [(x - w0 / 2, y), (x + w0 / 2, y), (x + w1 / 2, y + h), (x - w1 / 2, y + h)]
    poly(cv.base, pts, mix(C('#ff9a3a'), C('#fff0b0'), 0.5 * flick))
    if sz >= 3:
        line(cv.base, (x - w1 / 2, y + h), (x + w1 / 2, y + h), C('#7a2a10'))
        put(cv.base, x, y + h - 1, NEON_W)
    poly(cv.emis, pts, C('#ff8a2a') * (0.55 + 0.35 * flick))


# ----------------------------------------------------------------------------- lightning
def bolt_points(x0, y0, x1, y1, seed, depth=5, disp=0.28):
    rng = np.random.default_rng(seed)
    pts = [(x0, y0), (x1, y1)]
    d = disp
    for _ in range(depth):
        new = [pts[0]]
        for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
            mx, my = (ax + bx) / 2, (ay + by) / 2
            L = math.hypot(bx - ax, by - ay)
            nx, ny = -(by - ay) / (L + 1e-6), (bx - ax) / (L + 1e-6)
            o = (rng.random() - 0.5) * 2 * d * L
            new += [(mx + nx * o, my + ny * o), (bx, by)]
        pts = new
        d *= 0.6
    return pts


def draw_bolt(cv, pts, col, amt=1.0, th=1):
    polyline(cv.base, pts, mix(col, NEON_W, 0.7), th=th)
    polyline(cv.emis, pts, col * amt, th=th + 1)


# ----------------------------------------------------------------------------- neon perspective grid
def draw_floor_grid(cv, horizon, cx, f, cam_h, z_off, col, amt=1.0, spacing=2.0, xspan=12, zfar=60.0,
                    roll=0.0, fade_col=None, xlines=True, base_amt=0.55):
    """Tron floor. points (X, 0, Z) project to (cx + f X / Z, horizon + f cam_h / Z)."""
    def proj(X, Z):
        return cx + f * X / Z, horizon + f * cam_h / Z
    # longitudinal lines
    znear = 0.35
    for i in range(-xspan, xspan + 1):
        X = i * spacing * 0.5
        a = proj(X, znear)
        b = proj(X, zfar)
        k = 1.0 - min(1.0, abs(i) / (xspan + 1)) * 0.5
        line(cv.emis, a, b, col * amt * 0.55 * k)
        line(cv.base, a, b, mix(fade_col if fade_col is not None else col * 0.4, col, 0.35) * base_amt * k)
    if xlines:
        # transverse lines moving toward camera
        z0 = spacing - (z_off % spacing)
        Z = z0
        while Z < zfar:
            if Z > znear:
                y = horizon + f * cam_h / Z
                fade = min(1.0, (Z - znear) * 2.0) * max(0.0, 1.0 - Z / zfar) ** 1.6
                a = (cx - f * xspan * spacing * 0.5 / Z, y)
                b = (cx + f * xspan * spacing * 0.5 / Z, y)
                line(cv.emis, a, b, col * amt * 0.9 * fade)
                line(cv.base, a, b, mix(C('#000000'), col, 0.55) * fade * base_amt)
            Z += spacing


# ----------------------------------------------------------------------------- susuki (pampas grass)
class Susuki:
    def __init__(self, n, seed, x0, x1, hmin, hmax, base_y=H + 2, lean=0.15):
        rng = np.random.default_rng(seed)
        self.st = []
        for i in range(n):
            x = x0 + rng.random() * (x1 - x0)
            h = hmin + rng.random() * (hmax - hmin)
            self.st.append((x, h, rng.random() * 6.28, 0.6 + rng.random() * 0.8, lean + (rng.random() - 0.5) * 0.25))
        self.base_y = base_y

    def draw(self, cv, t, stalk=None, plume=None, plume_hi=None, wind=1.0, emis=0.0):
        stalk = C('#2a2238') if stalk is None else stalk
        plume = C('#b9a98e') if plume is None else plume
        plume_hi = C('#efe4c8') if plume_hi is None else plume_hi
        for (x, h, ph, fr, lean) in self.st:
            sw = math.sin(t * fr * 1.7 + ph) * 0.10 * wind + lean
            pts = []
            n = 10
            for k in range(n + 1):
                u = k / n
                ang = sw * u * u * 1.6
                px = x + math.sin(ang) * h * u * 0.9
                py = self.base_y - h * u * math.cos(ang * 0.6)
                pts.append((px, py))
            polyline(cv.base, pts, stalk)
            # plume: drooping feathery tip
            tx, ty = pts[-1]
            px2, py2 = pts[-3]
            dx, dy = tx - px2, ty - py2
            L = math.hypot(dx, dy) + 1e-6
            dx, dy = dx / L, dy / L
            side = 1 if sw > 0 else -1
            for j in range(14):
                u = j / 13
                bx = tx - dx * u * 15
                by = ty - dy * u * 15 + u * u * 6
                put(cv.base, bx, by, plume_hi if j < 9 else plume)
                put(cv.base, bx + side, by + 1, plume)
                if j % 4 == 1:
                    put(cv.base, bx + side * 2, by + 2, plume * 0.8)
                if emis > 0:
                    put(cv.emis, bx, by, plume_hi * emis)
