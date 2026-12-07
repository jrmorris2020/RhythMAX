"""Song-structure timeline v3 (round-2 feedback): the castle rebuilt on its mountain after the
user's reference, the SotN stairway past the clock tower replaces the belfry, the hall cuts on
the bar-20 phrase change; everything else as approved in round 1."""
import math
import numpy as np
import cv2
from core import *
from art import draw_bat
from timeline_v1 import squash, flash, draw_title

_S = {}


def scenes():
    if not _S:
        import forest4
        forest4.SPEED = 330.0
        from scene_crypt import CryptShow
        from scene_castle import CastleScene
        from castle3 import Castle3, Crumble3
        from forest4 import ForestRun4
        from scene_hall import Hall
        from scene_clock import ClockTower
        from stairway_m import Stairway
        from scene_throne import ThroneRoom
        _S['crypt'] = CryptShow()
        _S['castle_v1'] = CastleScene()
        _S['castle'] = Castle3()
        fr = ForestRun4(_S['castle'], _S['castle_v1'])
        # the giant moon centred behind the distant keep
        fr.moon_xy = (137 - _S['castle'].moon_b.shape[1] // 2, 66 - _S['castle'].moon_b.shape[0] // 2)
        _S['forest'] = fr
        _S['hall'] = Hall()
        _S['clock'] = ClockTower()
        _S['stair'] = Stairway()
        _S['throne'] = ThroneRoom()
        _S['crumble'] = Crumble3(_S['castle'], 'dawn', t_start=bridge_bar(9) - 0.25, t_end=T_CUT - 0.25)
    return _S


T_DROP = tbar(8)          # 14.872 the castle
T_RUN = tbar(12)          # 21.926 forest run
T_HALL = tbar(16)         # 28.979 great hall
T_HALL2 = tbar(20)        # 36.033 phrase change: further down the hall
T_CLOCK = tbar(24)        # 43.086 clock tower interior
T_STAIR = tbar(32)        # 57.193 midnight: out onto the great stair
T_KEEP = tbar(40)         # 71.299 throne room
T_RED = tbar(45)          # 80.116 blood moon
T_FLIP = tbeat(186)       # 82.761 the world turns over
M = [bridge_bar(m) for m in range(12)]
T_DAWN = M[8]             # 98.173


def castle_cam(t):
    u = smoother(clamp((t - (T_DROP + 1.3)) / (T_RUN - T_DROP - 1.5)))
    return (0.0, 320.0 * u)


def render_canvas(t):
    S = scenes()
    cv = Canvas()
    if t < T_DROP:
        S['crypt'].prologue(cv, t)
        return cv, 0.8
    if t < T_RUN:
        S['castle'].render(cv, t, 'night', cam=castle_cam(t))
        if t < T_DROP + 0.8:
            S['crypt'].swarm.draw(cv.base, t, np.array([0.01, 0.01, 0.03], np.float32), only_leaving=True)
        flash(cv, 1.0 - smooth((t - T_DROP) / 0.45), (1.0, 0.97, 0.9))
        draw_title(cv, t)
        return cv, 1.0
    if t < T_HALL:
        S['forest'].render(cv, t)
        flash(cv, 0.5 * max(0.0, 1 - (t - T_RUN) / 0.15), (0.85, 0.85, 1.0))
        return cv, 1.0
    if t < T_CLOCK:
        if t < T_HALL2:
            u = (t - T_HALL) / (T_HALL2 - T_HALL)
            S['hall'].render(cv, t, 20 + 280 * u)
        else:
            u = (t - T_HALL2) / (T_CLOCK - T_HALL2)
            S['hall'].render(cv, t, 450 + 280 * u)
            flash(cv, 0.35 * max(0.0, 1 - (t - T_HALL2) / 0.12), (1.0, 0.9, 0.8))
        d = ease_out((t - T_HALL) / 0.55, 2.5)
        if d < 1:
            half = int(W / 2 * (1 - d))
            door = np.array([0.10, 0.04, 0.03], np.float32)
            for side in (0, 1):
                x0 = 0 if side == 0 else W - half
                cv.base[:, x0:x0 + half] = door
                cv.base[::12, x0:x0 + half] = np.array([0.25, 0.14, 0.06], np.float32)
                edge = half - 1 if side == 0 else W - half
                if 0 <= edge < W:
                    cv.base[:, edge] = np.array([0.6, 0.42, 0.16], np.float32)
        return cv, 1.0
    if t < T_STAIR:
        u = (t - T_CLOCK) / (T_STAIR - T_CLOCK)
        S['clock'].render(cv, t, 760 * (1 - smoother(u * 1.02)))
        f = smooth((t - (T_STAIR - 0.35)) / 0.35)
        flash(cv, f * 0.9, (0.85, 0.9, 1.0))
        return cv, 1.0
    if t < T_KEEP:
        S['stair'].render(cv, t)
        flash(cv, 0.9 * max(0.0, 1 - (t - T_STAIR) / 0.5), (0.85, 0.9, 1.0))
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
        k = 0
        while k < 3 and t >= M[2 * (k + 1)]:
            k += 1
        t0 = M[2 * k]
        u = (t - t0) / (M[2 * k + 2] - t0)
        if k == 0:
            S['throne'].render(cv, t, 30 * u, red=1.0)
        elif k == 1:
            S['hall'].render(cv, t, 700 - 260 * u, variant='blood', sky_speed=-40)
        elif k == 2:
            S['clock'].render(cv, t, 120 + 380 * u, variant='blood')
        else:
            S['castle'].render(cv, t, 'blood', cam=(0, 30 + 70 * u), windows_all=True, branch=False)
        cv.base[:] = cv.base[::-1]
        cv.emis[:] = cv.emis[::-1]
        if k == 0:
            s = smooth((t - TB) / (tbeat(BEAT_B0 + 1) - TB))
            squash(cv, max(0.002, s))
        else:
            flash(cv, 0.55 * max(0.0, 1 - (t - t0) / 0.1), (0.6, 0.05, 0.08))
        if t > T_DAWN - 0.25:
            squash(cv, max(0.002, 1 - smooth((t - (T_DAWN - 0.25)) / 0.25)))
        return cv, 1.1
    if t < T_CUT:
        u = (t - T_DAWN) / (T_CUT - T_DAWN)
        S['castle'].render(cv, t, 'dawn', cam=(0, 70 + 40 * u), crumble=S['crumble'], win_t0=1e9,
                           sun=(140.0, 330.0 - 70.0 * u), draw_moon=False)
        squash(cv, max(0.002, smooth((t - T_DAWN) / 0.3)))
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
