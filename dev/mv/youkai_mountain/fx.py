"""Transitions, HUD and shared effects."""
import math
import numpy as np
import cv2
from core import *
from art import *


def iris(cv, frac, ang=0.0, cx=W / 2, cy=H / 2):
    """camera aperture. frac 1 = fully open, 0 = closed."""
    if frac >= 1.0:
        return
    R = 330.0 * max(0.0, frac)
    pts = [(cx + R * math.cos(ang + k * math.pi / 3), cy + R * math.sin(ang + k * math.pi / 3)) for k in range(6)]
    m = np.ones((H, W), np.uint8)
    if R > 0.5:
        cv2.fillPoly(m, [np.round(np.array(pts)).astype(np.int32)], 0, cv2.LINE_8)
    mb = m.astype(bool)
    cv.base[mb] = C('#0b0a12')
    cv.emis[mb] = 0
    if R > 0.5:
        for k in range(6):
            a = pts[k]
            b = pts[(k + 1) % 6]
            d = (b[0] - a[0], b[1] - a[1])
            L = math.hypot(*d) + 1e-6
            line(cv.base, a, (a[0] - d[0] / L * 420, a[1] - d[1] / L * 420), C('#25222f'))
        polyline(cv.base, pts, C('#4a4660'), closed=True)
        polyline(cv.emis, pts, C('#19e6ff') * 0.25 * (1 - frac), closed=True)


def curtain(cv, frac, col=None):
    """horizontal shutter curtains closing toward the middle. frac 1 open, 0 closed"""
    if frac >= 1.0:
        return
    hh = int(round((H / 2 + 1) * (1 - frac)))
    col = C('#0b0a12') if col is None else col
    if hh > 0:
        cv.base[:hh] = col
        cv.emis[:hh] = 0
        cv.base[H - hh:] = col
        cv.emis[H - hh:] = 0
        if hh < H // 2:
            cv.base[hh - 1:hh] = C('#4a4660')
            cv.base[H - hh:H - hh + 1] = C('#4a4660')
            cv.emis[hh - 1:hh] = NEON_C * 0.6
            cv.emis[H - hh:H - hh + 1] = NEON_C * 0.6


def dissolve(cvA, cvB, f, m=B8):
    """ordered-dither dissolve A→B (writes into A)"""
    if f <= 0:
        return cvA
    if f >= 1:
        return cvB
    th = bayer_tile(H, W, 0, 0, m)
    sel = th < f
    cvA.base[sel] = cvB.base[sel]
    cvA.emis[sel] = cvB.emis[sel]
    return cvA


def speed_lines(cv, t, cx, cy, n, amt, col, seed=1, inner=40, length=140):
    rng = np.random.default_rng(seed + int(t * 30))
    for i in range(n):
        a = rng.random() * 2 * math.pi
        r0 = inner + rng.random() * 120
        ln = length * (0.4 + rng.random())
        p0 = (cx + math.cos(a) * r0, cy + math.sin(a) * r0)
        p1 = (cx + math.cos(a) * (r0 + ln), cy + math.sin(a) * (r0 + ln))
        line(cv.emis, p0, p1, col * amt * (0.5 + rng.random() * 0.5))
        line(cv.base, p0, p1, mix(cv.base[min(H - 1, max(0, int(p0[1]))), min(W - 1, max(0, int(p0[0])))], NEON_W, 0.5 * amt))


def mono(cv, tint, amt=1.0):
    y = (cv.base * np.array([0.3, 0.55, 0.15], np.float32)).sum(axis=2, keepdims=True)
    m = y * np.asarray(tint, np.float32)
    cv.base[:] = cv.base * (1 - amt) + m * amt
    cv.emis *= (1 - amt * 0.85)


def viewfinder(cv, t, alpha=1.0, rec=True, tc=True, extra=None, col=None):
    if alpha <= 0:
        return
    col = C('#e8f4ff') if col is None else col
    c = col * alpha
    L = 16
    m = 10
    for (x, y, sx, sy) in ((m, m, 1, 1), (W - 1 - m, m, -1, 1), (m, H - 1 - m, 1, -1), (W - 1 - m, H - 1 - m, -1, -1)):
        line(cv.base, (x, y), (x + sx * L, y), c)
        line(cv.base, (x, y), (x, y + sy * L), c)
        line(cv.emis, (x, y), (x + sx * L, y), NEON_C * 0.35 * alpha)
        line(cv.emis, (x, y), (x, y + sy * L), NEON_C * 0.35 * alpha)
    if rec:
        on = (t % 1.0) < 0.6
        if on:
            circle(cv.base, (m + 7, m + 13), 2, C('#ff2a3a') * alpha)
            circle(cv.emis, (m + 7, m + 13), 2, C('#ff2a3a') * 0.7 * alpha)
        draw_text(cv.base, 'REC', m + 12, m + 10, c)
    if tc:
        fr = int(t * 30) % 30
        s = int(t)
        txt = '%02d:%02d:%02d' % (s // 60, s % 60, fr)
        draw_text(cv.base, txt, W - m - 4 - text_width(txt), m + 10, c)
    if extra:
        draw_text(cv.base, extra, m + 4, H - m - 26, c)


def focus_box(cv, x, y, sz, col, amt=1.0):
    L = max(3, sz // 3)
    pts = [((x - sz, y - sz), (1, 1)), ((x + sz, y - sz), (-1, 1)), ((x - sz, y + sz), (1, -1)), ((x + sz, y + sz), (-1, -1))]
    for (px, py), (sx, sy) in pts:
        line(cv.base, (px, py), (px + sx * L, py), col * amt)
        line(cv.base, (px, py), (px, py + sy * L), col * amt)
        line(cv.emis, (px, py), (px + sx * L, py), col * 0.5 * amt)
        line(cv.emis, (px, py), (px, py + sy * L), col * 0.5 * amt)


def polaroid(cv, img, x, y, ang, scale, alpha=1.0, border=None):
    """paste a snapshot image (h,w,3 native) as a framed photo, rotated (nearest) about its centre (x, y)."""
    border = C('#f4f0e6') if border is None else border
    h, w = img.shape[:2]
    pad, padb = 4, 10
    ph, pw = h + pad + padb, w + 2 * pad
    photo = np.empty((ph, pw, 3), np.float32)
    photo[:] = border
    photo[pad:pad + h, pad:pad + w] = img
    M = cv2.getRotationMatrix2D((pw / 2, ph / 2), math.degrees(ang), scale)
    cs, sn = abs(M[0, 0]), abs(M[0, 1])
    nw, nh = int(ph * sn + pw * cs) + 2, int(ph * cs + pw * sn) + 2
    M[0, 2] += nw / 2 - pw / 2
    M[1, 2] += nh / 2 - ph / 2
    out = cv2.warpAffine(photo, M, (nw, nh), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
    msk = cv2.warpAffine(np.ones((ph, pw), np.uint8), M, (nw, nh), flags=cv2.INTER_NEAREST, borderValue=0).astype(bool)
    # drop shadow
    sh = np.zeros_like(out)
    blit(cv.base, sh, msk, x - nw / 2 + 2, y - nh / 2 + 3, alpha=0.5 * alpha)
    blit(cv.base, out, msk if alpha >= 1 else msk.astype(np.float32), x - nw / 2, y - nh / 2, alpha=alpha)


def big_kanji(cv, s, x, y, size, col, glow, amt, face='serif', outline=None):
    k = kanji_mask(s, size, face)
    if amt <= 0:
        return k.shape
    if outline is not None:
        o = dilate(np.pad(k, 1), 1)
        blit(cv.base, np.broadcast_to(outline, o.shape + (3,)), o, x - 1, y - 1, alpha=min(1, amt))
    blit(cv.base, np.broadcast_to(col, k.shape + (3,)), k, x, y, alpha=min(1, amt))
    if glow is not None:
        blit(cv.emis, np.broadcast_to(glow * amt, k.shape + (3,)), k, x, y)
    return k.shape


def kanji_vertical(cv, s, x, y, size, gap, col, glow, amt, face='serif', outline=None, glitch=0.0, seed=0, t=0.0):
    yy = y
    for i, ch in enumerate(s):
        k = kanji_mask(ch, size, face)
        dx = (size - k.shape[1]) // 2
        if glitch > 0:
            rng = np.random.default_rng(seed + i * 7 + int(t * 24))
            gx = int((rng.random() - 0.5) * 10 * glitch)
            # chromatic split into emissive channels
            for ch_i, off in ((0, -2), (2, 2)):
                e = np.zeros(k.shape + (3,), np.float32)
                e[..., ch_i] = glitch * 1.2
                blit(cv.emis, e, k, x + dx + gx + off * glitch * 2, yy)
            if rng.random() < glitch * 0.6:
                yy += 0
            big_kanji(cv, ch, x + dx + gx, yy, size, col, glow, amt * (0.5 + 0.5 * (rng.random() > glitch * 0.5)), face, outline)
        else:
            big_kanji(cv, ch, x + dx, yy, size, col, glow, amt, face, outline)
        yy += k.shape[0] + gap if ch != 'の' else size * 0.75 + gap
    return yy


def text_vertical(cv, s, x, y, col, emis=None, count=None):
    """5x7 latin text rotated 90° clockwise (reads top→bottom)."""
    if count is not None:
        s = s[:max(0, int(count))]
    if not s:
        return
    m = np.rot90(text_mask(s), k=-1)
    blit(cv.base, np.broadcast_to(col, m.shape + (3,)), m, x, y)
    if emis is not None:
        blit(cv.emis, np.broadcast_to(emis, m.shape + (3,)), m, x, y)
