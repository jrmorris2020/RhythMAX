"""Core of the Dracula's Castle MV renderer.

Everything is drawn on a 270x480 native pixel-art canvas, upscaled 4x (nearest) to
1080x1920, plus a soft bloom built from a separate emissive buffer.
Every frame is a pure function of song time t.
"""
import math
import numpy as np
import cv2

W, H = 270, 480
import os as _os
SCALE = int(_os.environ.get('MV_SCALE', '4'))   # 4 = 1080x1920 master, 2 = 540x960 in-game copy
OW, OH = W * SCALE, H * SCALE
FPS = 30
DUR = 113.253878          # decoded song length (s)
NFRAMES = int(math.floor(DUR * FPS + 0.5))

# ----------------------------------------------------------------------------- tempo map (measured)
PA, TA = 0.440836, 0.7654          # 136.105 BPM; global beat 0 = first downbeat (sound starts 0.755 s)
PB, TB = 0.454020, 83.6440         # bridge 132.154 BPM from global beat 188 (bar 47)
BEAT_B0 = 188
T_CUT = 104.12                     # music cuts to silence
PC, TC = 0.440836, 105.32          # loop restart (intro reprise) fading out
BEAT_C0 = 1000


def beat(t):
    if t < TB:
        return (t - TA) / PA
    if t < TC:
        return BEAT_B0 + (t - TB) / PB
    return BEAT_C0 + (t - TC) / PC


def tbeat(b):
    if b < BEAT_B0:
        return TA + b * PA
    if b < BEAT_C0:
        return TB + (b - BEAT_B0) * PB
    return TC + (b - BEAT_C0) * PC


def tbar(n):
    return tbeat(4 * n)


def bridge_bar(m):
    return TB + 4 * m * PB


# ----------------------------------------------------------------------------- math helpers
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def smoother(x):
    x = clamp(x)
    return x * x * x * (x * (x * 6 - 15) + 10)


def ease_out(x, p=2.0):
    x = clamp(x)
    return 1 - (1 - x) ** p


def ease_in(x, p=2.0):
    x = clamp(x)
    return x ** p


def lerp(a, b, t):
    return a + (b - a) * t


def ramp_t(t, t0, t1):
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    return clamp((t - t0) / (t1 - t0))


def hash01(*args):
    """deterministic pseudo random in [0,1) from ints/floats"""
    h = 2166136261
    for a in args:
        v = int(a * 1000003) if isinstance(a, float) else int(a)
        h = ((h ^ (v & 0xffffffff)) * 16777619) & 0xffffffff
        h ^= h >> 13
        h = (h * 0x5bd1e995) & 0xffffffff
        h ^= h >> 15
    return (h & 0xffffff) / float(0x1000000)


def noise1(x, seed=0):
    """smooth 1D value noise in [-1,1]"""
    i = math.floor(x)
    f = x - i
    a = hash01(i, seed) * 2 - 1
    b = hash01(i + 1, seed) * 2 - 1
    u = f * f * (3 - 2 * f)
    return a + (b - a) * u


def fbm1(x, seed=0, oct=3):
    s, a, f, n = 0.0, 1.0, 1.0, 0.0
    for o in range(oct):
        s += a * noise1(x * f, seed + o * 17)
        n += a
        a *= 0.5
        f *= 2.03
    return s / n


# ----------------------------------------------------------------------------- colours
def C(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], np.float32)


def pal(*hexes):
    return np.stack([C(h) for h in hexes]).astype(np.float32)


def mix(a, b, t):
    return (np.asarray(a, np.float32) * (1 - t) + np.asarray(b, np.float32) * t).astype(np.float32)


def resample_ramp(r, n):
    """linearly resample a palette ramp to n entries (for smooth fades between ramps)"""
    x = np.linspace(0, len(r) - 1, n)
    i = np.clip(np.floor(x).astype(int), 0, len(r) - 2)
    f = (x - i)[:, None]
    return (r[i] * (1 - f) + r[i + 1] * f).astype(np.float32)


# ----------------------------------------------------------------------------- dithering
def _bayer(n):
    if n == 1:
        return np.zeros((1, 1))
    m = _bayer(n // 2)
    return np.block([[4 * m, 4 * m + 2], [4 * m + 3, 4 * m + 1]])


B2 = ((_bayer(2) + 0.5) / 4).astype(np.float32)
B4 = ((_bayer(4) + 0.5) / 16).astype(np.float32)
B8 = ((_bayer(8) + 0.5) / 64).astype(np.float32)


def bayer_map(h, w, b=B4, ox=0, oy=0):
    n = b.shape[0]
    reps = (h // n + 2, w // n + 2)
    big = np.tile(b, reps)
    ox %= n
    oy %= n
    return big[oy:oy + h, ox:ox + w]


def soften_thr(thr, k):
    """k=1 full ordered dither, k=0 hard rounding"""
    return 0.5 + (thr - 0.5) * k


def quant(v, n, thr=None):
    x = v * (n - 1)
    if thr is None:
        return np.clip(np.floor(x + 0.5), 0, n - 1).astype(np.int32)
    return np.clip(np.floor(x + thr), 0, n - 1).astype(np.int32)


# ----------------------------------------------------------------------------- noise fields
def value_noise(h, w, cell, seed, tile_x=False):
    rng = np.random.default_rng(seed)
    gh = int(math.ceil(h / cell)) + 3
    gw = int(math.ceil(w / cell)) + 3
    if tile_x:
        gw = max(2, int(round(w / cell)))
        g = rng.random((gh, gw)).astype(np.float32)
        g3 = np.concatenate([g, g, g], axis=1)
        big = cv2.resize(g3, (gw * 3 * cell, gh * cell), interpolation=cv2.INTER_CUBIC)
        out = big[cell:cell + h, gw * cell: gw * cell + w]
        if out.shape[1] < w:
            out = np.pad(out, ((0, 0), (0, w - out.shape[1])), mode='wrap')
        return out[:h, :w]
    g = rng.random((gh, gw)).astype(np.float32)
    big = cv2.resize(g, (gw * cell, gh * cell), interpolation=cv2.INTER_CUBIC)
    return big[cell:cell + h, cell:cell + w]


def fbm(h, w, cell, octaves, seed, pers=0.5, tile_x=False):
    tot = np.zeros((h, w), np.float32)
    amp, norm = 1.0, 0.0
    c = cell
    for o in range(octaves):
        if c < 1:
            break
        if tile_x:
            # keep the period exact: w must be divisible by c
            cc = max(1, int(round(c)))
            while w % cc and cc > 1:
                cc -= 1
            tot += amp * value_noise(h, w, cc, seed + o * 101, tile_x=True)
        else:
            tot += amp * value_noise(h, w, max(1, int(round(c))), seed + o * 101)
        norm += amp
        amp *= pers
        c /= 2.0
    return tot / norm


# ----------------------------------------------------------------------------- shapes
def poly_mask(h, w, pts, ox=0, oy=0):
    m = np.zeros((h, w), np.uint8)
    p = np.round(np.asarray(pts, np.float64) - [ox, oy]).astype(np.int32)
    cv2.fillPoly(m, [p], 1, lineType=cv2.LINE_8)
    return m.astype(bool)


def polys_mask(h, w, polys, ox=0, oy=0):
    m = np.zeros((h, w), np.uint8)
    ps = [np.round(np.asarray(p, np.float64) - [ox, oy]).astype(np.int32) for p in polys]
    cv2.fillPoly(m, ps, 1, lineType=cv2.LINE_8)
    return m.astype(bool)


def circle_mask(h, w, cx, cy, r):
    yy, xx = np.mgrid[0:h, 0:w]
    return (xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2 <= r * r


def ellipse_mask(h, w, cx, cy, rx, ry):
    yy, xx = np.mgrid[0:h, 0:w]
    return ((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - cy) / ry) ** 2 <= 1.0


def arch_pts(x0, x1, y_spring, y_base, r_scale=1.0, n=48):
    """pointed (gothic) arch polygon. r_scale=0.5 -> round arch, 1.0 -> equilateral."""
    s = x1 - x0
    r = max(s * 0.5, s * r_scale)
    mid = (x0 + x1) / 2.0
    cxl = x0 + r   # centre of the left arc
    cxr = x1 - r
    dy = math.sqrt(max(0.0, r * r - (mid - cxl) ** 2))
    a_end = math.atan2(-dy, mid - cxl)   # angle of apex from left centre
    pts = [(x0, y_base), (x0, y_spring)]
    # left arc: angle from pi (point x0) going to a_end (apex)
    a0 = math.pi
    a1 = a_end + 2 * math.pi if a_end < 0 else a_end
    for i in range(1, n):
        a = a0 + (a1 - a0) * i / n if a1 > a0 else a0 - (a0 - a1) * i / n
        pts.append((cxl + r * math.cos(a), y_spring + r * math.sin(a)))
    pts.append((mid, y_spring - dy))
    # right arc mirrored
    right = [(2 * mid - x, y) for (x, y) in reversed(pts[2:-1])]
    pts += right
    pts += [(x1, y_spring), (x1, y_base)]
    return pts


def arch_mask(h, w, x0, x1, y_spring, y_base, r_scale=1.0, ox=0, oy=0):
    return poly_mask(h, w, arch_pts(x0, x1, y_spring, y_base, r_scale), ox, oy)


def thick_polyline(h, w, pts, thick=1, ox=0, oy=0, closed=False):
    m = np.zeros((h, w), np.uint8)
    p = np.round(np.asarray(pts, np.float64) - [ox, oy]).astype(np.int32)
    cv2.polylines(m, [p], closed, 1, thickness=thick, lineType=cv2.LINE_8)
    return m.astype(bool)


def draw_line(m, x0, y0, x1, y1, thick=1):
    cv2.line(m, (int(round(x0)), int(round(y0))), (int(round(x1)), int(round(y1))), 1, thickness=thick, lineType=cv2.LINE_8)


def bezier(p0, p1, p2, p3=None, n=24):
    p0, p1, p2 = map(np.asarray, (p0, p1, p2))
    ts = np.linspace(0, 1, n)[:, None]
    if p3 is None:
        return ((1 - ts) ** 2) * p0 + 2 * (1 - ts) * ts * p1 + ts * ts * p2
    p3 = np.asarray(p3)
    return ((1 - ts) ** 3) * p0 + 3 * ((1 - ts) ** 2) * ts * p1 + 3 * (1 - ts) * ts * ts * p2 + ts ** 3 * p3


def spiral_pts(cx, cy, r0, turns, ang0=0.0, direction=1, n=60, shrink=0.75):
    """logarithmic-ish scroll curl (for ironwork)"""
    pts = []
    for i in range(n + 1):
        u = i / n
        a = ang0 + direction * u * turns * 2 * math.pi
        r = r0 * (shrink ** (u * turns * 4))
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


# ----------------------------------------------------------------------------- shading helpers
def dist_inside(mask):
    return cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 3).astype(np.float32)


def bevel_height(mask, width, profile='round'):
    d = dist_inside(mask)
    u = np.clip(d / max(width, 1e-3), 0, 1)
    if profile == 'round':
        return np.sqrt(np.clip(1 - (1 - u) ** 2, 0, 1)).astype(np.float32)
    if profile == 'chamfer':
        return u.astype(np.float32)
    return u.astype(np.float32)


def normals_from_height(hgt, strength=1.0):
    gx = cv2.Sobel(hgt, cv2.CV_32F, 1, 0, ksize=3) / 8.0
    gy = cv2.Sobel(hgt, cv2.CV_32F, 0, 1, ksize=3) / 8.0
    n = np.dstack([-gx * strength, -gy * strength, np.ones_like(hgt)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n.astype(np.float32)


def cyl_normals(h, w, x0, x1):
    """normals of a vertical cylinder spanning columns x0..x1 (screen space), shape (h,w,3)"""
    xs = (np.arange(w) + 0.5 - (x0 + x1) / 2.0) / max(1e-3, (x1 - x0) / 2.0)
    xs = np.clip(xs, -0.999, 0.999)
    nx = xs
    nz = np.sqrt(1 - xs * xs)
    n = np.zeros((h, w, 3), np.float32)
    n[..., 0] = nx[None, :]
    n[..., 2] = nz[None, :]
    return n


def lambert(normals, lx, ly, lz, px=None, py=None):
    """diffuse term for a point light at (lx,ly,lz) in pixel space (z towards viewer)."""
    h, w = normals.shape[:2]
    if px is None:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    else:
        xx, yy = px, py
    dx = lx - (xx + 0.5)
    dy = ly - (yy + 0.5)
    dz = np.full_like(dx, lz)
    d = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-6
    ndl = (normals[..., 0] * dx + normals[..., 1] * dy + normals[..., 2] * dz) / d
    return np.clip(ndl, 0, 1).astype(np.float32), d.astype(np.float32)


# ----------------------------------------------------------------------------- canvas & blit
class Canvas:
    __slots__ = ('base', 'emis', 'cover')

    def __init__(self, h=H, w=W):
        self.base = np.zeros((h, w, 3), np.float32)
        self.emis = np.zeros((h, w, 3), np.float32)
        self.cover = None     # optional (h,w) float: silhouettes that sit in front of the glow


def blit(dst, src, mask, x, y, alpha=1.0):
    """paste src (h,w,C) where mask (h,w bool or float) onto dst at integer (x,y)."""
    x = int(round(x))
    y = int(round(y))
    sh, sw = src.shape[:2]
    dh, dw = dst.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dw, x + sw), min(dh, y + sh)
    if x0 >= x1 or y0 >= y1:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    d = dst[y0:y1, x0:x1]
    if mask is None:
        if alpha >= 1.0:
            d[...] = s
        else:
            d[...] = d * (1 - alpha) + s * alpha
        return
    m = mask[y0 - y:y1 - y, x0 - x:x1 - x]
    if m.dtype == bool:
        if alpha >= 1.0:
            d[m] = s[m]
        else:
            d[m] = d[m] * (1 - alpha) + s[m] * alpha
    else:
        a = (m * alpha)[..., None] if d.ndim == 3 else m * alpha
        d[...] = d * (1 - a) + s * a


def add_into(dst, src, x, y, k=1.0):
    x = int(round(x))
    y = int(round(y))
    sh, sw = src.shape[:2]
    dh, dw = dst.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dw, x + sw), min(dh, y + sh)
    if x0 >= x1 or y0 >= y1:
        return
    dst[y0:y1, x0:x1] += src[y0 - y:y1 - y, x0 - x:x1 - x] * k


def crop_world(arr, cx, cy, w=W, h=H, fill=0):
    """crop a (h,w) window at integer top-left (cx,cy) from a world array, padding outside."""
    cx = int(round(cx))
    cy = int(round(cy))
    out_shape = (h, w) + arr.shape[2:]
    out = np.full(out_shape, fill, arr.dtype)
    ah, aw = arr.shape[:2]
    x0, y0 = max(0, cx), max(0, cy)
    x1, y1 = min(aw, cx + w), min(ah, cy + h)
    if x0 < x1 and y0 < y1:
        out[y0 - cy:y1 - cy, x0 - cx:x1 - cx] = arr[y0:y1, x0:x1]
    return out


# ----------------------------------------------------------------------------- post
def bloom(emis, amount=1.0):
    if amount <= 0 or not np.any(emis > 0.003):
        return None
    b1 = cv2.GaussianBlur(emis, (0, 0), 1.2)
    b2 = cv2.GaussianBlur(emis, (0, 0), 3.5)
    small = cv2.resize(emis, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    b3 = cv2.resize(cv2.GaussianBlur(small, (0, 0), 6.0), (W, H), interpolation=cv2.INTER_LINEAR)
    return (b1 * 0.55 + b2 * 0.55 + b3 * 0.6) * amount


def _vignette():
    yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32)
    nx = (xx + 0.5) / OW * 2 - 1
    ny = (yy + 0.5) / OH * 2 - 1
    r = np.sqrt((nx * 0.9) ** 2 + (ny * 0.6) ** 2)
    v = 1.0 - 0.30 * np.clip(r - 0.45, 0, None) ** 1.5
    return np.clip(v, 0.6, 1.0)[..., None].astype(np.float32)


VIG = None


def finalize(cv, bloom_amt=1.0, vignette=True, gain=1.0):
    global VIG
    up = cv2.resize(cv.base, (OW, OH), interpolation=cv2.INTER_NEAREST)
    g = bloom(cv.emis, bloom_amt)
    if g is not None:
        gu = cv2.resize(g, (OW, OH), interpolation=cv2.INTER_LINEAR)
        if cv.cover is not None:
            gu *= (1.0 - cv2.resize(np.clip(cv.cover, 0, 1), (OW, OH), interpolation=cv2.INTER_NEAREST))[..., None]
        up += gu
    if vignette:
        if VIG is None:
            VIG = _vignette()
        up *= VIG
    if gain != 1.0:
        up *= gain
    np.clip(up, 0.0, 1.0, out=up)
    return up


def native_preview(cv, bloom_amt=1.0):
    out = cv.base.copy()
    g = bloom(cv.emis, bloom_amt)
    if g is not None:
        if cv.cover is not None:
            g = g * (1.0 - np.clip(cv.cover, 0, 1))[..., None]
        out += g
    return np.clip(out, 0, 1)


def to_yuv420(rgb):
    """float RGB (OH,OW,3) in [0,1] -> planar yuv420p bytes, BT.709 limited range."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    Y = np.clip(16.0 + 219.0 * y + 0.5, 0, 255).astype(np.uint8)
    hh, ww = rgb.shape[0] // 2, rgb.shape[1] // 2
    small = cv2.resize(rgb, (ww, hh), interpolation=cv2.INTER_AREA)
    rs, gs, bs = small[..., 0], small[..., 1], small[..., 2]
    ys = 0.2126 * rs + 0.7152 * gs + 0.0722 * bs
    U = np.clip(128.0 + 224.0 * (bs - ys) / 1.8556 + 0.5, 0, 255).astype(np.uint8)
    V = np.clip(128.0 + 224.0 * (rs - ys) / 1.5748 + 0.5, 0, 255).astype(np.uint8)
    return Y.tobytes() + U.tobytes() + V.tobytes()


def save_png(path, rgb):
    cv2.imwrite(path, cv2.cvtColor((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8), cv2.COLOR_RGB2BGR))
