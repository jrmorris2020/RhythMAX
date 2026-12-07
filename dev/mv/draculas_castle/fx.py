"""Animated effects shared by scenes: bat swarms, falling dust, smoke wisps."""
import math
import numpy as np
from core import *
from art import *


class BatSwarm:
    """bats erupting from a point toward the camera (perspective growth), deterministic in t."""

    def __init__(self, n, t0, x0, y0, seed=1, spread=(30, 60), dur=(0.25, 0.55), max_span=150):
        rng = np.random.default_rng(seed)
        self.t0 = t0
        self.b = []
        for i in range(n):
            delay = (i / n) ** 0.7 * 0.36 + rng.uniform(0, 0.03)
            ang = rng.uniform(0, 2 * math.pi)
            rad = rng.uniform(0.15, 1.0)
            tx = x0 + math.cos(ang) * rng.uniform(40, 260) * rad * 1.3
            ty = y0 + math.sin(ang) * rng.uniform(40, 420) * rad * 1.1 - 20
            sx = x0 + rng.uniform(-spread[0], spread[0]) * 0.5
            sy = y0 + rng.uniform(-spread[1], spread[1]) * 0.5
            d = rng.uniform(*dur)
            span_end = rng.uniform(0.35, 1.0) * max_span
            self.b.append((delay, sx, sy, tx, ty, d, span_end, rng.uniform(0, 1), rng.uniform(9, 13)))

    def draw(self, base, t, col, rim=None, rim_dir=(0, -1), cover=None, only_leaving=False):
        u = t - self.t0
        if u < 0:
            return
        items = []
        for (delay, sx, sy, tx, ty, d, span_end, ph, fr) in self.b:
            v = (u - delay) / d
            if v <= 0 or (only_leaving and v < 1.0):
                continue
            # perspective: approach the camera; position moves outward fast near the end
            z = 1.0 / (1.0 + 7.0 * (1 - min(v, 1.6) / 1.0) ** 1) if v < 1 else 1.0 + (v - 1) * 3
            px = sx + (tx - sx) * (v ** 1.6)
            py = sy + (ty - sy) * (v ** 1.6)
            span = 3 + span_end * (v ** 2.2)
            if v > 1.0:
                # flying past the camera and out of frame, fast
                k = 1 + 6.0 * (v - 1)
                px = W / 2 + (px - W / 2) * k
                py = H / 2 + (py - H / 2) * k
                span = span_end * (1 + (v - 1) * 4.0)
            if span > 420 or v > 1.45 or (only_leaving and span > 120):
                continue
            items.append((span, px, py, ph + u * fr))
        items.sort(key=lambda a: a[0])
        for (span, px, py, phase) in items:
            draw_bat(base, px, py, span, phase % 1.0, col, rim=rim if span < 60 else None, rim_dir=rim_dir, dst_mask=cover)


class Dust:
    """bursts of dust falling from a ceiling line at given times."""

    def __init__(self, times, x_range, y0, seed=3, per=24):
        rng = np.random.default_rng(seed)
        self.p = []
        for k, tt in enumerate(times):
            for i in range(per):
                self.p.append((tt + rng.uniform(0, 0.12), rng.uniform(*x_range), y0 + rng.uniform(-6, 6),
                               rng.uniform(-6, 6), rng.uniform(10, 40), rng.uniform(0.6, 1.8)))

    def draw(self, img, t, cam_y, light_fn):
        for (ts, x, y, vx, vy, life) in self.p:
            u = t - ts
            if u < 0 or u > life:
                continue
            px = x + vx * u + math.sin(u * 4 + x) * 1.2
            py = y + vy * u + 60 * u * u
            sy = int(py - cam_y)
            sx = int(px)
            if 0 <= sx < img.shape[1] and 0 <= sy < img.shape[0]:
                light_fn(img, sx, sy, 1 - u / life)


class Smoke:
    """thin wisps rising from snuffed wicks"""

    def __init__(self):
        self.w = []

    def add(self, t0, x, y, seed):
        self.w.append((t0, x, y, seed))

    def draw(self, img, t, cam_y, cols):
        for (t0, x, y, seed) in self.w:
            u = t - t0
            if u < 0 or u > 2.2:
                continue
            n = int(min(30, u * 40))
            for j in range(n):
                hgt = j * 1.0
                age = u - j / 40.0
                if age < 0:
                    continue
                px = x + math.sin(hgt * 0.22 + seed + u * 1.5) * (hgt * 0.10) + fbm1(hgt * 0.1 + seed, seed) * 2
                py = y - hgt - u * 6
                fade = (1 - u / 2.2) * (1 - j / 32.0)
                if fade <= 0.05:
                    continue
                sx, sy = int(round(px)), int(round(py - cam_y))
                if 0 <= sx < img.shape[1] and 0 <= sy < img.shape[0] and (j + int(u * 30)) % 3 != 0:
                    img[sy, sx] = cols[min(len(cols) - 1, int(fade * len(cols)))]
