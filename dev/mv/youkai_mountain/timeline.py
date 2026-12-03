"""Song-structure timeline: which scene draws each frame, transitions, global fades.

Song: 168 BPM, beat 0 at 0.046 s, 4/4. Loop of 208 beats; structure (beats):
  intro 0-48 | A 48-98 | B 98-144 | chorus 144-210 | break 210-224 | intro2 224-256 |
  A2 256-306 | B2 306-352 | chorus2 352-418 | break2 418-432 | outro 432-end (fade 161-170.8 s)
"""
import math
import numpy as np
from core import *
from art import NEON_C, NEON_W
from fx import iris, curtain, dissolve

_S = {}


def scene(name):
    if name not in _S:
        if name == 'intro':
            from scene_intro import Intro
            _S[name] = Intro()
        elif name == 'outro':
            from scene_intro import Outro
            _S[name] = Outro()
        elif name == 'A':
            from scene_a import SceneA
            _S[name] = SceneA()
        elif name == 'A2':
            from scene_a import SceneA2
            _S[name] = SceneA2()
        elif name == 'B':
            from scene_b import SceneB
            _S[name] = SceneB()
        elif name == 'B2':
            from scene_b2 import SceneB2
            _S[name] = SceneB2()
        elif name == 'C':
            from scene_c import Hyperdrive
            _S[name] = Hyperdrive('C')
        elif name == 'C2':
            from scene_c import Hyperdrive
            _S[name] = Hyperdrive('C2')
        elif name == 'clouds':
            from scene_clouds import CloudSea
            _S[name] = CloudSea('night')
        elif name == 'dawn':
            from scene_clouds import CloudSea
            _S[name] = CloudSea('dawn')
    return _S[name]


# (name, start beat) in order; each runs until the next one starts
PLAN = [('intro', -1e9), ('A', 48), ('B', 98), ('C', 144), ('clouds', 210), ('A2', 256), ('B2', 306),
        ('C2', 352), ('dawn', 418), ('outro', 432)]

FADE_T = [160.5, 162.0, 164.0, 166.0, 167.0, 168.0, 169.0, 170.0, 170.6]
FADE_G = [1.0, 0.92, 0.70, 0.48, 0.36, 0.24, 0.13, 0.05, 0.0]


def frame_time(i):
    return i / FPS + EVAL_LEAD


def scene_at(b):
    name = PLAN[0][0]
    for n, sb in PLAN:
        if b >= sb:
            name = n
    return name


def segments():
    """frame ranges per scene: list of (name, first_frame, end_frame_exclusive)"""
    out = []
    cur = None
    for i in range(NFRAMES):
        n = scene_at(bt(frame_time(i)))
        if n != cur:
            if cur is not None:
                out[-1][2] = i
            out.append([n, i, None])
            cur = n
    out[-1][2] = NFRAMES
    return [tuple(s) for s in out]


def compose(t):
    """returns (canvas, white, gain, bloom) for eval time t"""
    b = bt(t)
    name = scene_at(b)
    cv = Canvas()
    scene(name).draw(cv, t)
    white = 0.0
    gain = 1.0
    bloom_amt = 1.15 if name in ('C', 'C2') else 1.0

    # ---- transitions
    if name == 'intro':
        if t < 0.72:
            # boot cursor blinking where the horizon line will be born
            on = (0.10 <= t < 0.32) or (0.46 <= t < 0.70)
            if on:
                cv.base[369:373, 134:137] = NEON_C
                cv.emis[369:373, 134:137] = NEON_C * 1.2
        if b >= 47.0:
            u = clamp(b - 47.0)
            iris(cv, 1.0 - ease_in(u), ang=u * 1.1)
    elif name == 'A':
        if b < 48.75:
            u = clamp((b - 48.0) / 0.75)
            iris(cv, ease_out(u), ang=1.1 + u * 0.6)
        if b >= 97.5:
            curtain(cv, 1.0 - smooth((b - 97.5) / 0.5))
    elif name == 'B':
        if b < 98.5:
            curtain(cv, smooth((b - 98.0) / 0.5))
    elif name in ('C', 'C2'):
        b0 = 144.0 if name == 'C' else 352.0
        b1 = 208.0 if name == 'C' else 416.0
        dt = t - tb(b0)
        if dt < 0.5:
            white = max(white, 0.55 * math.exp(-dt / 0.14))
        if b >= b1:
            white = max(white, 0.88 * smooth((b - b1) / 2.0) ** 2)
    elif name in ('clouds', 'dawn'):
        b0 = 210.0 if name == 'clouds' else 418.0
        if b < b0 + 1.5:
            white = max(white, 0.88 * (1.0 - smooth((b - b0) / 1.5)))
        if name == 'clouds' and b >= 255.0:
            u = clamp(b - 255.0)
            iris(cv, 1.0 - ease_in(u), ang=u * 1.1)
        if name == 'dawn' and b >= 430.0:
            nxt = Canvas()
            scene('outro').draw(nxt, t)
            cv = dissolve(cv, nxt, smooth((b - 430.0) / 2.0))
    elif name == 'A2':
        if b < 256.75:
            u = clamp((b - 256.0) / 0.75)
            iris(cv, ease_out(u), ang=1.1 + u * 0.6)
        if b >= 305.5:
            curtain(cv, 1.0 - smooth((b - 305.5) / 0.5))
    elif name == 'B2':
        if b < 306.5:
            curtain(cv, smooth((b - 306.0) / 0.5))
    elif name == 'outro':
        gain = float(np.interp(t, FADE_T, FADE_G))
    return cv, white, gain, bloom_amt


def render_rgb(i):
    t = frame_time(i)
    cv, white, gain, bloom_amt = compose(t)
    if gain < 1.0:
        cv.base *= gain
        cv.emis *= gain
    # closing bookend: the lake's neon horizon collapses to a point as the music dies
    if 169.0 <= t < 170.5:
        u = clamp((t - 169.0) / 1.2)
        hw = (W / 2) * (1 - ease_in(u))
        a = 0.9 * (1 - clamp((t - 169.9) / 0.6))
        if hw >= 1:
            cv.base[372, int(W / 2 - hw):int(W / 2 + hw) + 1] = np.maximum(cv.base[372, int(W / 2 - hw):int(W / 2 + hw) + 1], NEON_C * a)
            cv.emis[372, int(W / 2 - hw):int(W / 2 + hw) + 1] += NEON_C * a
        cv.base[371:374, 134:137] = np.maximum(cv.base[371:374, 134:137], NEON_C * a)
        cv.emis[371:374, 134:137] += NEON_C * a
    out = finalize(cv, bloom_amt=bloom_amt)
    if white > 0:
        out *= (1.0 - white)
        out += white
    return out


def render_yuv(i):
    return to_yuv420(render_rgb(i))
