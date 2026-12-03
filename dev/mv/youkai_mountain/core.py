"""Core of the MV renderer: timing, palette helpers, pixel primitives, text, post-processing.

Everything is drawn on a 270x480 "native" pixel-art canvas and upscaled 4x (nearest)
to 1080x1920, then a smooth bloom pass built from a separate emissive buffer is added.
Every frame is a pure function of song time t, so any frame can be rendered in isolation.
"""
import math
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

# ----------------------------------------------------------------------------- geometry
W, H = 270, 480
SCALE = 4
OW, OH = W * SCALE, H * SCALE
FPS = 30

# ----------------------------------------------------------------------------- song timing
BPM = 168.0
SPB = 60.0 / BPM          # seconds per beat
T0 = 0.046                # time of beat 0 (16th-note grid phase measured from hi-hats)
SONG_DUR = 171.618685
NFRAMES = int(math.ceil(SONG_DUR * FPS))
EVAL_LEAD = 0.020         # each frame shows the state 20 ms after its timestamp (frame-centre, slight visual lead)


def tb(b):
    """time (s) of beat number b"""
    return T0 + b * SPB


def bt(t):
    """beat number at time t"""
    return (t - T0) / SPB


_EV = np.load('/home/claude/mv/analysis/events.npz')
KICK = _EV['kick']
SNARE = _EV['snare']
HAT = _EV['hat']
MEL = _EV['mel']
RMS = _EV['rms']
NSLOT = len(KICK)
QS = SPB / 4.0


def slot_at(t):
    return int(math.floor((t - T0) / QS + 1e-9))


def slot_time(n):
    return T0 + n * QS


# ----------------------------------------------------------------------------- math helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def lerp(a, b, f):
    return a + (b - a) * f


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp(x)
    return x ** 3


def ramp(t, t0, t1):
    """0 before t0, 1 after t1, linear between"""
    if t1 == t0:
        return 1.0 if t >= t1 else 0.0
    return clamp((t - t0) / (t1 - t0))


def beat_pulse(t, decay=0.12, every=1, offset=0.0):
    """exp-decay pulse that fires on every `every` beats (beat index ≡ offset mod every)."""
    b = bt(t)
    k = math.floor((b - offset) / every) * every + offset
    dt = t - tb(k)
    if dt < 0:
        return 0.0
    return math.exp(-dt / decay)


def event_pulse(t, arr, decay=0.12, thresh=0.85, lookback=6, cap=1.4):
    """strongest decaying pulse from recent per-16th audio events above threshold"""
    s = slot_at(t)
    best = 0.0
    for n in range(s, s - lookback, -1):
        if 0 <= n < NSLOT and arr[n] > thresh:
            dt = t - slot_time(n)
            if dt >= 0:
                v = min(float(arr[n]), cap) * math.exp(-dt / decay)
                if v > best:
                    best = v
    return best


def energy(t):
    """smoothed loudness 0..1 around t"""
    s = slot_at(t)
    a, b = max(0, s - 6), min(NSLOT, s + 2)
    if b <= a:
        return 0.0
    return float(RMS[a:b].mean())


def hash01(*args):
    """deterministic pseudo-random in [0,1) from integers"""
    h = 2166136261
    for a in args:
        h ^= (int(a) & 0xFFFFFFFF)
        h = (h * 16777619) & 0xFFFFFFFF
        h ^= h >> 13
        h = (h * 0x5bd1e995) & 0xFFFFFFFF
        h ^= h >> 15
    return (h & 0xFFFFFF) / float(0x1000000)


# ----------------------------------------------------------------------------- colour
def C(h, mul=1.0):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0 * mul


def pal(*hexes):
    return np.stack([C(h) for h in hexes]).astype(np.float32)


def tup(c, mul=1.0):
    c = np.asarray(c, np.float32) * mul
    return (float(c[0]), float(c[1]), float(c[2]))


def mix(a, b, f):
    return (np.asarray(a, np.float32) * (1 - f) + np.asarray(b, np.float32) * f).astype(np.float32)


def hsv(hh, s, v):
    """hue in [0,1)"""
    hh = hh % 1.0
    i = int(hh * 6)
    f = hh * 6 - i
    p, q, tt = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    r, g, b = [(v, tt, p), (q, v, p), (p, v, tt), (p, q, v), (tt, p, v), (v, p, q)][i % 6]
    return np.array([r, g, b], np.float32)


# ----------------------------------------------------------------------------- ordered dithering
def _bayer(n):
    if n == 1:
        return np.zeros((1, 1), np.int32)
    b = _bayer(n // 2)
    return np.block([[4 * b, 4 * b + 2], [4 * b + 3, 4 * b + 1]])


B8 = ((_bayer(8) + 0.5) / 64.0).astype(np.float32)
B4 = ((_bayer(4) + 0.5) / 16.0).astype(np.float32)


def bayer_tile(h, w, ox=0, oy=0, m=B8):
    n = m.shape[0]
    ys = (np.arange(h) + oy) % n
    xs = (np.arange(w) + ox) % n
    return m[ys[:, None], xs[None, :]]


BAYER = bayer_tile(H, W)


def pal_map(v, palette, ox=0, oy=0, m=B8):
    """map float field v in [0, n-1] to palette colours with ordered dithering"""
    th = bayer_tile(v.shape[0], v.shape[1], ox, oy, m)
    idx = np.clip(np.floor(v + th), 0, len(palette) - 1).astype(np.int32)
    return palette[idx]


def dither_mask(f, ox=0, oy=0, m=B8):
    """boolean coverage mask for a fractional coverage field f (0..1)"""
    th = bayer_tile(f.shape[0], f.shape[1], ox, oy, m)
    return f > th


def vgradient(h, w, stops, ox=0, oy=0):
    """vertical dithered gradient. stops: list of (pos 0..1, colour)"""
    pos = np.array([s[0] for s in stops], np.float32)
    cols = np.stack([np.asarray(s[1], np.float32) for s in stops])
    y = (np.arange(h, dtype=np.float32) + 0.5) / h
    # index-space coordinate: position between stops
    v = np.interp(y, pos, np.arange(len(stops), dtype=np.float32))
    field = np.repeat(v[:, None], w, axis=1)
    return pal_map(field, cols, ox, oy)


# ----------------------------------------------------------------------------- noise
def value_noise(h, w, cell, seed):
    rng = np.random.default_rng(seed)
    gh, gw = int(h / cell) + 4, int(w / cell) + 4
    g = rng.random((gh, gw)).astype(np.float32)
    big = cv2.resize(g, (int(gw * cell), int(gh * cell)), interpolation=cv2.INTER_CUBIC)
    c = int(cell)
    return big[c:c + h, c:c + w]


def fbm(h, w, cell, octaves, seed, persistence=0.5):
    tot = np.zeros((h, w), np.float32)
    amp, norm = 1.0, 0.0
    for o in range(octaves):
        c = max(1.0, cell / (2 ** o))
        tot += amp * value_noise(h, w, c, seed + 101 * o)
        norm += amp
        amp *= persistence
    return tot / norm


def fbm1d(n, cell, octaves, seed, persistence=0.5):
    x = np.arange(n, dtype=np.float64)
    tot = np.zeros(n)
    amp, norm = 1.0, 0.0
    rng = np.random.default_rng(seed)
    for o in range(octaves):
        c = max(1.0, cell / (2 ** o))
        g = rng.random(int(n / c) + 4)
        xs = x / c
        i0 = np.floor(xs).astype(int)
        f = xs - i0
        f = f * f * (3 - 2 * f)
        tot += amp * (g[i0] * (1 - f) + g[i0 + 1] * f)
        norm += amp
        amp *= persistence
    return tot / norm


# ----------------------------------------------------------------------------- canvas & primitives
class Canvas:
    def __init__(self):
        self.base = np.zeros((H, W, 3), np.float32)
        self.emis = np.zeros((H, W, 3), np.float32)

    def copy(self):
        c = Canvas.__new__(Canvas)
        c.base = self.base.copy()
        c.emis = self.emis.copy()
        return c


def _ip(p):
    return (int(round(p[0])), int(round(p[1])))


def line(img, p0, p1, col, th=1):
    cv2.line(img, _ip(p0), _ip(p1), tup(col), th, cv2.LINE_8)


def polyline(img, pts, col, closed=False, th=1):
    if len(pts) < 2:
        return
    a = np.round(np.asarray(pts, np.float64)).astype(np.int32).reshape(-1, 1, 2)
    cv2.polylines(img, [a], closed, tup(col), th, cv2.LINE_8)


def poly(img, pts, col):
    a = np.round(np.asarray(pts, np.float64)).astype(np.int32).reshape(-1, 1, 2)
    cv2.fillPoly(img, [a], tup(col), cv2.LINE_8)


def circle(img, c, r, col, th=-1):
    cv2.circle(img, _ip(c), max(0, int(round(r))), tup(col), th, cv2.LINE_8)


def rect(img, x0, y0, x1, y1, col):
    x0, y0, x1, y1 = int(max(0, x0)), int(max(0, y0)), int(min(img.shape[1], x1)), int(min(img.shape[0], y1))
    if x1 > x0 and y1 > y0:
        img[y0:y1, x0:x1] = col


def put(img, x, y, col):
    x, y = int(x), int(y)
    if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]:
        img[y, x] = col


def put_many(img, xs, ys, cols):
    xs = np.asarray(xs).astype(np.int32)
    ys = np.asarray(ys).astype(np.int32)
    m = (xs >= 0) & (xs < img.shape[1]) & (ys >= 0) & (ys < img.shape[0])
    if np.ndim(cols) == 1:
        img[ys[m], xs[m]] = cols
    else:
        img[ys[m], xs[m]] = np.asarray(cols)[m]


def _clip_box(img, x, y, w, h):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(img.shape[1], x + w), min(img.shape[0], y + h)
    if x1 <= x0 or y1 <= y0:
        return None
    return x0, y0, x1, y1, x0 - x, y0 - y


def blit(img, rgb, mask, x, y, alpha=1.0):
    """paste sprite (rgb HxWx3, mask HxW bool/float) at integer (x, y) top-left"""
    x, y = int(round(x)), int(round(y))
    h, w = mask.shape
    cb = _clip_box(img, x, y, w, h)
    if cb is None:
        return
    x0, y0, x1, y1, sx, sy = cb
    m = mask[sy:sy + (y1 - y0), sx:sx + (x1 - x0)]
    src = rgb[sy:sy + (y1 - y0), sx:sx + (x1 - x0)]
    dst = img[y0:y1, x0:x1]
    if m.dtype == bool and alpha >= 1.0:
        dst[m] = src[m]
    else:
        a = (m.astype(np.float32) * alpha)[..., None]
        dst[:] = dst * (1 - a) + src * a


def blit_layer(img, layer_rgb, layer_mask, oy, ox=0):
    """paste a full-width tall layer so that layer row `oy` lands at screen row 0 (wraps none)."""
    oy = int(round(oy))
    ox = int(round(ox))
    lh, lw = layer_mask.shape
    y0 = max(0, -oy)
    y1 = min(H, lh - oy)
    if y1 <= y0:
        return
    if ox == 0 and lw == W:
        m = layer_mask[oy + y0:oy + y1]
        src = layer_rgb[oy + y0:oy + y1]
        dst = img[y0:y1]
        dst[m] = src[m]
    else:
        blit(img, layer_rgb[oy + y0:oy + y1], layer_mask[oy + y0:oy + y1], -ox, y0)


def add_glow_dot(emis, x, y, col, r=0):
    if r <= 0:
        put(emis, x, y, col)
    else:
        circle(emis, (x, y), r, col)


# ----------------------------------------------------------------------------- pixel font 5x7
_F = {
    'A': ".###.|#...#|#...#|#####|#...#|#...#|#...#",
    'B': "####.|#...#|#...#|####.|#...#|#...#|####.",
    'C': ".###.|#...#|#....|#....|#....|#...#|.###.",
    'D': "###..|#..#.|#...#|#...#|#...#|#..#.|###..",
    'E': "#####|#....|#....|####.|#....|#....|#####",
    'F': "#####|#....|#....|####.|#....|#....|#....",
    'G': ".###.|#...#|#....|#.###|#...#|#...#|.####",
    'H': "#...#|#...#|#...#|#####|#...#|#...#|#...#",
    'I': ".###.|..#..|..#..|..#..|..#..|..#..|.###.",
    'J': "..###|...#.|...#.|...#.|...#.|#..#.|.##..",
    'K': "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#",
    'L': "#....|#....|#....|#....|#....|#....|#####",
    'M': "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#",
    'N': "#...#|#...#|##..#|#.#.#|#..##|#...#|#...#",
    'O': ".###.|#...#|#...#|#...#|#...#|#...#|.###.",
    'P': "####.|#...#|#...#|####.|#....|#....|#....",
    'Q': ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#",
    'R': "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
    'S': ".####|#....|#....|.###.|....#|....#|####.",
    'T': "#####|..#..|..#..|..#..|..#..|..#..|..#..",
    'U': "#...#|#...#|#...#|#...#|#...#|#...#|.###.",
    'V': "#...#|#...#|#...#|#...#|#...#|.#.#.|..#..",
    'W': "#...#|#...#|#...#|#.#.#|#.#.#|#.#.#|.#.#.",
    'X': "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
    'Y': "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..",
    'Z': "#####|....#|...#.|..#..|.#...|#....|#####",
    '0': ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.",
    '1': "..#..|.##..|..#..|..#..|..#..|..#..|.###.",
    '2': ".###.|#...#|....#|...#.|..#..|.#...|#####",
    '3': "#####|...#.|..#..|...#.|....#|#...#|.###.",
    '4': "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.",
    '5': "#####|#....|####.|....#|....#|#...#|.###.",
    '6': "..##.|.#...|#....|####.|#...#|#...#|.###.",
    '7': "#####|....#|...#.|..#..|.#...|.#...|.#...",
    '8': ".###.|#...#|#...#|.###.|#...#|#...#|.###.",
    '9': ".###.|#...#|#...#|.####|....#|...#.|.##..",
    ' ': ".....|.....|.....|.....|.....|.....|.....",
    '~': ".....|.....|.#...|#.#.#|...#.|.....|.....",
    ':': ".....|.##..|.##..|.....|.##..|.##..|.....",
    '.': ".....|.....|.....|.....|.....|.##..|.##..",
    '-': ".....|.....|.....|#####|.....|.....|.....",
    '/': ".....|....#|...#.|..#..|.#...|#....|.....",
    '!': "..#..|..#..|..#..|..#..|..#..|.....|..#..",
    '+': ".....|..#..|..#..|#####|..#..|..#..|.....",
    '>': ".#...|..#..|...#.|....#|...#.|..#..|.#...",
    '<': "...#.|..#..|.#...|#....|.#...|..#..|...#.",
    '*': ".....|.###.|#####|#####|#####|.###.|.....",
    '=': ".....|.....|#####|.....|#####|.....|.....",
    '[': ".###.|.#...|.#...|.#...|.#...|.#...|.###.",
    ']': ".###.|...#.|...#.|...#.|...#.|...#.|.###.",
    "'": "..#..|..#..|.#...|.....|.....|.....|.....",
    '|': "..#..|..#..|..#..|..#..|..#..|..#..|..#..",
    '#': ".#.#.|#####|.#.#.|.#.#.|.#.#.|#####|.#.#.",
    '%': "##..#|##.#.|...#.|..#..|.#...|.#.##|#..##",
    '(': "...#.|..#..|.#...|.#...|.#...|..#..|...#.",
    ')': ".#...|..#..|...#.|...#.|...#.|..#..|.#...",
    '?': ".###.|#...#|....#|...#.|..#..|.....|..#..",
    ',': ".....|.....|.....|.....|.##..|..#..|.#...",
}
GLYPH = {k: np.array([[c == '#' for c in row] for row in v.split('|')], bool) for k, v in _F.items()}


def text_mask(s, spacing=1):
    s = s.upper()
    cols = []
    for i, ch in enumerate(s):
        g = GLYPH.get(ch, GLYPH[' '])
        cols.append(g)
        if i < len(s) - 1:
            cols.append(np.zeros((7, spacing), bool))
    if not cols:
        return np.zeros((7, 1), bool)
    return np.concatenate(cols, axis=1)


def text_width(s, spacing=1, scale=1):
    return (len(s) * (5 + spacing) - spacing) * scale


def draw_text(img, s, x, y, col, scale=1, spacing=1, emis=None, ecol=None, count=None):
    if count is not None:
        s = s[:max(0, int(count))]
    if not s:
        return
    m = text_mask(s, spacing)
    if scale > 1:
        m = np.kron(m, np.ones((scale, scale), bool))
    rgb = np.broadcast_to(np.asarray(col, np.float32), m.shape + (3,))
    blit(img, rgb, m, x, y)
    if emis is not None:
        e = np.broadcast_to(np.asarray(ecol if ecol is not None else col, np.float32), m.shape + (3,))
        blit(emis, e, m, x, y)


_KFONTS = {
    'serif': '/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc',
    'sans': '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc',
}
_kcache = {}


def kanji_mask(s, size, face='serif'):
    """1-bit (no anti-alias) rendering of CJK text → bool mask cropped to ink."""
    key = (s, size, face)
    if key in _kcache:
        return _kcache[key]
    ft = ImageFont.truetype(_KFONTS[face], size, index=0)
    im = Image.new('L', (size * (len(s) + 2), size * 2), 0)
    d = ImageDraw.Draw(im)
    d.fontmode = '1'
    d.text((size // 2, size // 3), s, fill=255, font=ft)
    a = np.array(im) > 127
    ys, xs = np.nonzero(a)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    _kcache[key] = a
    return a


def dilate(mask, r=1, cross=False):
    if r <= 0:
        return mask
    k = cv2.getStructuringElement(cv2.MORPH_CROSS if cross else cv2.MORPH_RECT, (2 * r + 1, 2 * r + 1))
    return cv2.dilate(mask.astype(np.uint8), k).astype(bool)


def pad_mask(mask, p):
    return np.pad(mask, p)


# ----------------------------------------------------------------------------- post process
def _vignette():
    yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32)
    nx = (xx + 0.5) / OW * 2 - 1
    ny = (yy + 0.5) / OH * 2 - 1
    r = np.sqrt((nx * 0.95) ** 2 + (ny * 0.62) ** 2)
    v = 1.0 - 0.38 * np.clip(r - 0.35, 0, None) ** 1.6
    return np.clip(v, 0.55, 1.0)[..., None].astype(np.float32)


VIG = _vignette()


def bloom(emis, amount=1.0):
    if amount <= 0:
        return None
    b1 = cv2.GaussianBlur(emis, (0, 0), 1.1)
    b2 = cv2.GaussianBlur(emis, (0, 0), 3.2)
    small = cv2.resize(emis, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    b3 = cv2.resize(cv2.GaussianBlur(small, (0, 0), 5.5), (W, H), interpolation=cv2.INTER_LINEAR)
    g = (b1 * 0.85 + b2 * 0.65 + b3 * 0.55) * amount
    return g


def finalize(cv, gain=1.0, bloom_amt=1.0, vignette=True, lift=None):
    """canvas → float RGB at output size (OH, OW, 3) in [0,1]"""
    up = cv2.resize(cv.base, (OW, OH), interpolation=cv2.INTER_NEAREST)
    g = bloom(cv.emis, bloom_amt)
    if g is not None:
        up += cv2.resize(g, (OW, OH), interpolation=cv2.INTER_LINEAR)
    if vignette:
        up *= VIG
    if gain != 1.0:
        up *= gain
    if lift is not None:
        up += np.asarray(lift, np.float32)
    np.clip(up, 0.0, 1.0, out=up)
    return up


def to_yuv420(rgb):
    """float RGB (OH,OW,3) in [0,1] → bytes of planar yuv420p, BT.709 limited range."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    Y = np.clip(16.0 + 219.0 * y + 0.5, 0, 255).astype(np.uint8)
    small = cv2.resize(rgb, (OW // 2, OH // 2), interpolation=cv2.INTER_AREA)
    rs, gs, bs = small[..., 0], small[..., 1], small[..., 2]
    ys = 0.2126 * rs + 0.7152 * gs + 0.0722 * bs
    U = np.clip(128.0 + 224.0 * (bs - ys) / 1.8556 + 0.5, 0, 255).astype(np.uint8)
    V = np.clip(128.0 + 224.0 * (rs - ys) / 1.5748 + 0.5, 0, 255).astype(np.uint8)
    return Y.tobytes() + U.tobytes() + V.tobytes()
