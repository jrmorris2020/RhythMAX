"""Song-structure timeline: which scene draws each frame, with beat-locked transitions."""
import math
import numpy as np
import cv2
from core import *
from art import draw_bat

_S = {}


def scenes():
    if not _S:
        from scene_crypt import CryptShow
        from scene_castle import CastleScene, Crumble
        from scene_forest import ForestRun
        from scene_hall import Hall
        from scene_clock import ClockTower
        from scene_belfry import Belfry
        from scene_throne import ThroneRoom
        _S['crypt'] = CryptShow()
        _S['castle'] = CastleScene()
        _S['forest'] = ForestRun(_S['castle'])
        _S['hall'] = Hall()
        _S['clock'] = ClockTower()
        _S['belfry'] = Belfry(_S['castle'])
        _S['throne'] = ThroneRoom()
        _S['crumble'] = Crumble(_S['castle'], 'dawn', t_start=bridge_bar(9) - 0.2, t_end=T_CUT - 0.2)
    return _S


# key times
T_DROP = tbar(8)          # 14.872 castle reveal
T_RUN = tbar(12)          # 21.926 forest run
T_HALL = tbar(16)         # 28.979 great hall
T_CLOCK = tbar(24)        # 43.086 clock tower
T_BELL = tbar(32)         # 57.193 midnight: belfry
T_KEEP = tbar(40)         # 71.299 throne room
T_RED = tbar(45)          # 80.116 blood moon
T_FLIP = tbeat(186)       # 82.761 the world starts turning over
M = [bridge_bar(m) for m in range(12)]   # bridge bars (132.15 BPM)
T_DAWN = M[8]             # 98.173 flip back: dawn


def squash(cv, s, fill=0.0):
    """vertical scale about the centre; s<0 shows the image flipped."""
    if abs(s) >= 0.999 and s > 0:
        return
    out = np.zeros_like(cv.base)
    oem = np.zeros_like(cv.emis)
    ys = np.arange(H)
    if abs(s) < 1e-3:
        cv.base[:] = 0
        cv.emis[:] = 0
        return
    src = np.floor(H / 2 + (ys + 0.5 - H / 2) / s).astype(int)
    ok = (src >= 0) & (src < H)
    out[ok] = cv.base[src[ok]]
    oem[ok] = cv.emis[src[ok]]
    cv.base[:] = out
    cv.emis[:] = oem


def flash(cv, amt, col=(1.0, 1.0, 1.0)):
    if amt <= 0:
        return
    c = np.asarray(col, np.float32)
    cv.base[:] = cv.base * (1 - amt) + c * amt
    cv.emis[:] = cv.emis * (1 - amt)


_title = {}


def title_mask():
    if 'm' in _title:
        return _title['m']
    from PIL import Image, ImageDraw, ImageFont
    ft = ImageFont.truetype('/usr/share/fonts/truetype/google-fonts/ofl/cardo/Cardo-Bold.ttf', 16)
    txt = "DRACULA'S CASTLE"
    im = Image.new('L', (320, 40), 0)
    d = ImageDraw.Draw(im)
    d.fontmode = '1'
    x = 4
    xs = []
    for ch in txt:
        d.text((x, 8), ch, fill=255, font=ft)
        xs.append(x)
        x += d.textlength(ch, font=ft) + (2 if ch != ' ' else 3)
    a = np.array(im) > 127
    ys, xx = np.nonzero(a)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xx.min(), xx.max() + 1
    a = a[y0:y1, x0:x1]
    letter_x = [xv - x0 for xv in xs]
    _title['m'] = (a, letter_x)
    return _title['m']


def draw_title(cv, t):
    """letters appear one per sixteenth through bar 9, hold, then dissolve during bar 11"""
    a, lx = title_mask()
    t_in = tbar(9)
    if t < t_in or t > tbar(11) + 1.0:
        return
    n_vis = int((t - t_in) / (PA / 4)) + 1
    cut = int(lx[n_vis]) if n_vis < len(lx) else a.shape[1]
    m = a.copy()
    m[:, cut:] = False
    fade = 1.0 - smooth((t - tbar(11)) / 0.9)
    thr = bayer_map(a.shape[0], a.shape[1], B4)
    m &= thr < fade
    X0 = (W - a.shape[1]) // 2
    Y0 = 402
    # dark backing band, outline, then letters in moonlit silver
    out = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    blit(cv.base, np.broadcast_to(np.array([0.02, 0.02, 0.06], np.float32), a.shape + (3,)), out, X0, Y0)
    blit(cv.base, np.broadcast_to(np.array([0.80, 0.84, 0.96], np.float32), a.shape + (3,)), m, X0, Y0)
    top = m & ~np.roll(m, 1, 0)
    blit(cv.base, np.broadcast_to(np.array([1.0, 0.98, 0.92], np.float32), a.shape + (3,)), top, X0, Y0)
    blit(cv.emis, np.broadcast_to(np.array([0.10, 0.11, 0.16], np.float32), a.shape + (3,)), m, X0, Y0)
    # ornamental rule with a diamond
    if fade > 0.05 and n_vis > 3:
        y = Y0 + a.shape[0] + 5
        half = int(min(1.0, (t - t_in) / (PA * 2)) * 60 * fade)
        for x in range(W // 2 - half, W // 2 + half + 1):
            if abs(x - W // 2) > 4:
                cv.base[y, x] = np.array([0.55, 0.6, 0.78], np.float32)
        for k in range(-3, 4):
            cv.base[y + k, W // 2 - (3 - abs(k)):W // 2 + (3 - abs(k)) + 1] = np.array([0.9, 0.92, 1.0], np.float32)


def render_canvas(t):
    S = scenes()
    cv = Canvas()
    if t < T_DROP:
        S['crypt'].prologue(cv, t)
        return cv, 0.8
    if t < T_RUN:
        u = (t - T_DROP) / (T_RUN - T_DROP)
        cam = (-10 + 20 * smoother(u), 16 - 30 * smoother(u))
        S['castle'].render(cv, t, 'night', cam=cam)
        # the bat swarm from the coffin keeps flying out past the camera
        if t < T_DROP + 0.8:
            S['crypt'].swarm.draw(cv.base, t, np.array([0.01, 0.01, 0.03], np.float32), only_leaving=True)
        w = 1.0 - smooth((t - T_DROP) / 0.45)
        flash(cv, w, (1.0, 0.97, 0.9))
        draw_title(cv, t)
        return cv, 1.0
    if t < T_HALL:
        S['forest'].render(cv, t)
        flash(cv, 0.5 * max(0.0, 1 - (t - T_RUN) / 0.12))
        return cv, 1.0
    if t < T_CLOCK:
        u = (t - T_HALL) / (T_CLOCK - T_HALL)
        S['hall'].render(cv, t, 20 + 540 * u)
        # great doors part on the downbeat
        d = ease_out((t - T_HALL) / 0.55, 2.5)
        if d < 1:
            half = int(W / 2 * (1 - d))
            door = np.array([0.10, 0.04, 0.03], np.float32)
            for side in (0, 1):
                x0 = 0 if side == 0 else W - half
                cv.base[:, x0:x0 + half] = door
                # studs and a frame line
                cv.base[::12, x0:x0 + half] = np.array([0.25, 0.14, 0.06], np.float32)
                edge = half - 1 if side == 0 else W - half
                if 0 <= edge < W:
                    cv.base[:, edge] = np.array([0.6, 0.42, 0.16], np.float32)
        return cv, 1.0
    if t < T_BELL:
        u = (t - T_CLOCK) / (T_BELL - T_CLOCK)
        S['clock'].render(cv, t, 760 * (1 - smoother(u * 1.02)))
        # the dial floods with light as it strikes twelve
        f = smooth((t - (T_BELL - 0.35)) / 0.35)
        flash(cv, f * 0.9, (0.85, 0.9, 1.0))
        return cv, 1.0
    if t < T_KEEP:
        u = (t - T_BELL) / (T_KEEP - T_BELL)
        S['belfry'].render(cv, t, 640 * (1 - smoother(u)))
        flash(cv, 0.9 * max(0.0, 1 - (t - T_BELL) / 0.5), (0.85, 0.9, 1.0))
        return cv, 1.0
    if t < TB:
        u = (t - T_KEEP) / (T_RED - T_KEEP)
        red = smooth((t - T_RED) / (tbeat(181) - T_RED))
        S['throne'].render(cv, t, 160 * (1 - smoother(u)), red=red)
        if t >= T_FLIP:
            s = math.cos(math.pi * 0.5 * smooth((t - T_FLIP) / (TB - T_FLIP)))
            squash(cv, s)
        return cv, 1.0 + 0.6 * red
    if t < T_DAWN:
        # the inverted castle: blood-red memories, upside down
        k = 0
        while k < 3 and t >= M[2 * (k + 1)]:
            k += 1
        t0 = M[2 * k]
        u = (t - t0) / (M[2 * k + 2] - t0)
        if k == 0:
            S['throne'].render(cv, t, 30 * u, red=1.0)
        elif k == 1:
            S['hall'].render(cv, t, 560 - 260 * u, variant='blood', sky_speed=-40)
        elif k == 2:
            S['clock'].render(cv, t, 120 + 380 * u, variant='blood')
        else:
            S['castle'].render(cv, t, 'blood', cam=(10 - 20 * u, -10 + 20 * u), windows_all=True)
        cv.base[:] = cv.base[::-1]
        cv.emis[:] = cv.emis[::-1]
        if k == 0:
            s = smooth((t - TB) / (tbeat(BEAT_B0 + 1) - TB))
            squash(cv, max(0.002, s))
        else:
            flash(cv, 0.55 * max(0.0, 1 - (t - t0) / 0.1), (0.6, 0.05, 0.08))
        # squash out at the end of the inverted world
        if t > T_DAWN - 0.25:
            squash(cv, max(0.002, 1 - smooth((t - (T_DAWN - 0.25)) / 0.25)))
        return cv, 1.1
    if t < T_CUT:
        u = (t - T_DAWN) / (T_CUT - T_DAWN)
        S['castle'].render(cv, t, 'dawn', cam=(-6 + 12 * u, 6 - 18 * u), crumble=S['crumble'], windows_all=False, win_t0=1e9)
        s = smooth((t - T_DAWN) / 0.3)
        squash(cv, max(0.002, s))
        return cv, 0.9
    if t < TC:
        return cv, 0.0
    S['crypt'].epilogue(cv, t)
    return cv, 0.8


def render_rgb(i):
    t = i / FPS
    cv, b = render_canvas(t)
    return finalize(cv, bloom_amt=b)


def render_native(t):
    cv, b = render_canvas(t)
    return native_preview(cv, b)
