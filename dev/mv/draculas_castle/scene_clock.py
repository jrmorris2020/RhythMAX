"""THE CLOCK TOWER (bars 24-31): climbing the inside of the clock tower.
Brass gears tick one tooth per beat, the great pendulum swings beat-for-beat, and the camera
rises to the back of the moonlit dial, whose hands reach midnight on the downbeat of bar 32."""
import math
import numpy as np
import cv2
from core import *
from art import *
from scene_hall import tint_pal

CW, CH = W, 1240
STONE = pal('#05060c', '#090b16', '#0e1120', '#14182c', '#1b2038', '#242a46', '#2f3656', '#3c4468', '#4e587c')
BRASS = pal('#140a04', '#2a1506', '#45240a', '#653810', '#8a5018', '#b06c22', '#d08e34', '#eab456', '#fadc8c', '#fff6d0')
WOOD = pal('#0a0604', '#140c08', '#20140c', '#2e1c10', '#3e2616', '#52321c')
IRON = pal('#040407', '#0a0a10', '#14141c', '#22222c', '#363644', '#525262')
DIAL = pal('#1a2440', '#26345a', '#344878', '#4a6296', '#6680b0', '#8aa2c8', '#b4c6e0', '#dce6f4')
BEAM_C = np.array([0.20, 0.26, 0.42], np.float32)


def gear_mask(r, teeth, ang, tooth_h=None, spokes=5, hub=None):
    """analytic gear silhouette (bool) in a (2R+3)^2 box, plus edge-light terms"""
    th = tooth_h or max(2.0, r * 0.12)
    R = int(math.ceil(r + th)) + 2
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
    rr = np.sqrt(xx * xx + yy * yy)
    a = np.arctan2(yy, xx) - ang
    # trapezoidal teeth
    ph = (a * teeth / (2 * math.pi)) % 1.0
    tooth = np.clip(1.6 - np.abs(ph - 0.5) * 4.0, 0, 1)
    outer = r + th * np.clip(tooth, 0, 1)
    body = rr <= outer
    rim_in = r - max(2.0, r * 0.16)
    hole = rr < rim_in
    # spokes
    sp = (a * spokes / (2 * math.pi)) % 1.0
    spoke = (np.abs(sp - 0.5) * 2 * math.pi * rr / spokes) < max(1.2, r * 0.07) + 0.0 * rr
    spoke = (np.abs(sp - 0.5) * (2 * math.pi * rr / spokes)) < max(1.0, r * 0.075)
    hubr = hub or max(2.5, r * 0.2)
    m = body & (~hole | spoke | (rr <= hubr))
    axle = rr <= max(1.0, hubr * 0.35)
    return m, axle, rr, R


_num_cache = {}


def numeral_mask(n):
    if n in _num_cache:
        return _num_cache[n]
    from PIL import Image, ImageDraw, ImageFont
    txt = ['', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII'][n]
    ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', 12)
    im = Image.new('L', (60, 24), 0)
    d = ImageDraw.Draw(im)
    d.fontmode = '1'
    d.text((2, 2), txt, fill=255, font=ft)
    a = np.array(im) > 127
    ys, xs = np.nonzero(a)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    _num_cache[n] = a
    return a


class ClockTower:
    def __init__(self):
        self.build()

    def build(self):
        h, w = CH, CW
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        # back wall masonry, darker downward, lighter near the dial
        from art import ashlar, block_height
        ids, mort, tone = ashlar(h, w, 51, row_h=(10, 14), blk_w=(16, 30))
        hb = block_height(mort, 1.6, rough=0.3, seed=52)
        nb = normals_from_height(hb, 2.0)
        light_from_dial = np.clip(1.0 - np.sqrt((xx - 135) ** 2 + (yy - 150) ** 2) / 520.0, 0, 1) ** 1.6
        lit = np.clip(nb[..., 1] * -0.6 + nb[..., 0] * 0.2 + 0.5, 0, 1)
        v = (0.10 + 0.55 * light_from_dial) * (0.75 + 0.35 * lit) * (0.9 + 0.12 * tone)
        v[mort] *= 0.45
        self.wall_v = v.astype(np.float32)
        # slit windows on the back wall + their beams
        self.slits = [(206, 330), (64, 620), (200, 940)]
        self.slit_mask = np.zeros((h, w), bool)
        for (sx, sy) in self.slits:
            m = arch_mask(h, w, sx - 4, sx + 4, sy, sy + 40, r_scale=1.0)
            self.slit_mask |= m
        # wooden beams
        self.beams = []
        for by in (470, 880, 1130):
            self.beams.append(by)
        # gears: (x, y, r, teeth, layer, dir, ratio)
        self.gears = [
            (58, 300, 54, 36, 'back', 1, 1.0), (214, 560, 62, 40, 'back', -1, 0.8), (40, 1000, 70, 44, 'back', 1, 0.6),
            (96, 650, 40, 24, 'mid', 1, 1.0), (96 + 40 + 23, 650, 23, 14, 'mid', -1, 24 / 14),
            (190, 360, 34, 22, 'mid', -1, 1.0), (190 - 34 - 17, 360 - 6, 17, 11, 'mid', 1, 22 / 11),
            (176, 1060, 46, 28, 'mid', -1, 0.9), (176 - 46 - 20, 1060 + 10, 20, 12, 'mid', 1, 28 / 12 * 0.9),
            (230, 820, 30, 18, 'mid', 1, 1.2),
            (150, 790, 84, 52, 'back', -1, 0.4), (226, 1160, 52, 32, 'back', 1, 0.7), (120, 470, 60, 40, 'back', 1, 0.5),
            (62, 880, 36, 22, 'mid', 1, 1.0), (62 + 36 + 19, 880, 19, 12, 'mid', -1, 22 / 12),
            (72, 268, 42, 26, 'mid', -1, 0.8), (72 + 42 + 18, 262, 18, 11, 'mid', 1, 26 / 11 * 0.8),
            (238, 300, 24, 16, 'mid', 1, 1.1),
        ]
        rng = np.random.default_rng(4)
        self.motes = rng.random((90, 4)).astype(np.float32)
        self.bayer = bayer_map(h, w, B4)

    def tick(self, t):
        b = beat(t)
        k = math.floor(b)
        f = b - k
        return k + ease_out(min(1.0, f / 0.16), 3.0) + 0.06 * math.sin(min(1.0, f / 0.3) * math.pi) * math.exp(-f * 6)

    def render(self, cv, t, cam_y, variant='night', flip=False, hands_t=None):
        P = self._pals(variant)
        cy = int(round(cam_y))
        cy = max(0, min(CH - H, cy))
        sl = slice(cy, cy + H)
        img = np.zeros((H, W, 3), np.float32)
        v = self.wall_v[sl]
        thr = soften_thr(self.bayer[sl], 0.6)
        img[:] = P['stone'][quant(v, len(P['stone']), thr)]
        # slits glowing + beams
        sm = self.slit_mask[sl]
        img[sm] = P['dial'][5]
        cv.emis[sm] += P['beam'] * 0.35
        frame = cv2.dilate(sm.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~sm
        img[frame] = P['stone'][7]
        img[sm & ((np.arange(H)[:, None] + cy) % 9 == 0)] = P['iron'][1]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        beam = np.zeros((H, W), np.float32)
        for (sx, sy) in self.slits:
            syy = sy - cy
            if syy < -400 or syy > H + 50:
                continue
            dirx = -0.7 if sx > 135 else 0.7
            cxl = sx + (yy - syy - 20) * dirx
            half = 4 + (yy - syy) * 0.10
            b = np.clip(1 - np.abs(xx - cxl) / np.maximum(half, 1), 0, 1) * (yy > syy + 10) * np.clip(1 - (yy - syy) / 300, 0, 1)
            beam = np.maximum(beam, b)
        # the dial's glow falling down the shaft
        dial_y = 150 - cy
        glow = np.clip(1 - np.abs(xx - 135) / (110 + (yy - dial_y) * 0.12), 0, 1) * (yy > dial_y) * np.clip(1 - (yy - dial_y) / 520.0, 0, 1)
        beam = np.maximum(beam, glow * 0.55)
        bm = (beam * 0.5) > bayer_map(H, W, B4, 0, cy % 4)
        img[bm] = np.clip(img[bm] * 0.8 + P['beam'] * 0.55, 0, 1)
        # back gears (dark, slow) behind everything
        tk = self.tick(t)
        for g in self.gears:
            if g[4] == 'back':
                self._gear(img, cv.emis, g, tk, cy, P, dark=True)
        # the dial (back of the clock face, moonlit glass, reversed numerals)
        self._dial(img, cv.emis, cy, t, P, hands_t)
        # beams across the shaft
        for by in self.beams:
            Y = by - cy
            if -20 < Y < H + 10:
                for k in range(14):
                    yk = Y + k
                    if 0 <= yk < H:
                        img[yk, :] = P['wood'][int(np.clip(4 - abs(k - 4) * 0.6 - (k > 9) * 2, 0, 5))]
                for x_ in range(8, W, 46):
                    img[max(0, Y):max(0, min(H, Y + 14)), x_:x_ + 3] = P['iron'][3]
        # pendulum (pivot high in the shaft): one swing per beat
        self._pendulum(img, cv.emis, t, cy, P)
        # mid gears (main train)
        for g in self.gears:
            if g[4] == 'mid':
                self._gear(img, cv.emis, g, tk, cy, P, dark=False)
        # chains with weights
        for (chx, ph) in ((24, 0.0), (248, 1.7)):
            for yv in range(-6, H + 6, 6):
                yw = yv - (cy % 6)
                k = ((yv + cy) // 6) % 2
                if k == 0:
                    for q in range(5):
                        Yq = yw + q
                        if 0 <= Yq < H:
                            img[Yq, chx - 1] = P['iron'][4]
                            img[Yq, chx + 1] = P['iron'][2]
                    if 0 <= yw < H:
                        img[yw, chx] = P['iron'][5]
                else:
                    for q in range(1, 5):
                        Yq = yw + q
                        if 0 <= Yq < H:
                            img[Yq, chx] = P['iron'][3]
            wy = int(700 + 120 * math.sin(t * 0.05 + ph)) - cy
            if -40 < wy < H:
                wm = np.zeros((H, W), bool)
                wm[max(0, wy):max(0, min(H, wy + 34)), chx - 6:chx + 7] = True
                img[wm] = shade_mask(wm, P['iron'], bevel_w=2.0)[wm]
        # dust in the light
        for k in range(len(self.motes)):
            mx_, my_, sp, ph = self.motes[k]
            py = (my_ * CH + t * (2 + sp * 4)) % CH - cy
            px = mx_ * W + math.sin(t * 0.7 + ph * 6) * 3
            xi, yi = int(px), int(py)
            if 0 <= xi < W and 0 <= yi < H and beam[yi, xi] > 0.2:
                img[yi, xi] = P['dial'][7]
        cv.base[:] = img

    def _pals(self, variant):
        if variant == 'night':
            return dict(stone=STONE, brass=BRASS, wood=WOOD, iron=IRON, dial=DIAL, beam=BEAM_C)
        tint = (1.9, 0.35, 0.6)
        return dict(stone=tint_pal(STONE, tint, 0.85, 1.25), brass=tint_pal(BRASS, (1.6, 0.6, 0.9), 0.7, 1.0),
                    wood=tint_pal(WOOD, tint, 0.8, 1.2), iron=tint_pal(IRON, tint, 0.7, 1.2),
                    dial=tint_pal(DIAL, (2.0, 0.4, 0.35), 0.9, 1.15), beam=np.array([0.45, 0.06, 0.10], np.float32))

    def _gear(self, img, emis, g, tk, cy, P, dark):
        x, y, r, teeth, layer, d, ratio = g
        Y = y - cy
        R = r * 1.3 + 6
        if Y + R < 0 or Y - R > H:
            return
        ang = d * tk * ratio * (2 * math.pi / teeth) * (1.0 if layer == 'mid' else 0.5)
        m, axle, rr, Rb = gear_mask(r, teeth, ang)
        br = P['brass']
        if dark:
            ramp = br[:5] * 0.75
            col = shade_mask(m, ramp, L=(-0.3, -0.85, 0.45), bevel_w=2.0, amb=0.25, k_lit=0.8, dither=0.2)
            blit(img, col, m, x - Rb, Y - Rb)
            return
        # thickness: the gear's side, offset down-right in dark bronze
        side = np.zeros_like(img[:1, :1])
        th = max(2, int(r * 0.08))
        sm = np.zeros((m.shape[0] + th, m.shape[1] + th), bool)
        for k in range(1, th + 1):
            sm[k:k + m.shape[0], k:k + m.shape[1]] |= m
        sc = np.zeros(sm.shape + (3,), np.float32)
        sc[sm] = br[1]
        blit(img, sc, sm, x - Rb, Y - Rb)
        # face: bevelled, lit from the dial above-left, with hub rings and rivets
        extra = np.zeros(m.shape, np.float32)
        extra[(np.abs(rr - r * 0.25) < 0.8)] -= 0.6
        riv = (np.abs(rr - (r - max(2.0, r * 0.16) / 2 - 0.3)) < 0.9) & (((np.arctan2(*np.mgrid[-Rb:Rb + 1, -Rb:Rb + 1]) + ang) * teeth / 2 / math.pi) % 2 < 0.25)
        extra[riv & m] += 0.8
        col = shade_mask(m, br[1:], L=(-0.45, -0.8, 0.45), bevel_w=2.2, amb=0.22, k_lit=0.95, extra_h=extra, dither=0.25)
        col[axle] = P['iron'][1]
        blit(img, col, m, x - Rb, Y - Rb)
        # a moving glint on the upper rim
        ys, xs = np.nonzero(m & (rr > r - 2) & (rr < r))
        if len(ys):
            a = np.arctan2(ys - Rb, xs - Rb)
            gl = np.abs(((a + 2.2) + math.pi) % (2 * math.pi) - math.pi) < 0.18
            for yv, xv in zip(ys[gl], xs[gl]):
                Xg, Yg = x - Rb + xv, Y - Rb + yv
                if 0 <= Xg < W and 0 <= Yg < H:
                    img[Yg, Xg] = br[9]
                    emis[Yg, Xg] += np.array([0.3, 0.25, 0.15], np.float32)

    def _dial(self, img, emis, cy, t, P, hands_t):
        cxd, cyd, R = 135, 150, 116
        Y = cyd - cy
        if Y - R > H or Y + R < 0:
            return
        y0, y1 = max(0, int(Y - R - 6)), min(H, int(Y + R + 6))
        yy, xx = np.mgrid[y0:y1, 0:W].astype(np.float32)
        dx, dy = xx + 0.5 - cxd, yy + 0.5 - Y
        rr = np.sqrt(dx * dx + dy * dy)
        ang = np.arctan2(dy, dx)
        face = rr <= R
        frame = (rr > R) & (rr <= R + 6)
        # moonlit glass: brighter toward the moon behind (upper left), subtle rings
        v = 0.55 + 0.35 * np.clip(1 - np.sqrt((dx + 40) ** 2 + (dy + 30) ** 2) / 140.0, 0, 1) - 0.08 * (np.sin(rr * 0.35) > 0.85)
        dial = P['dial']
        thr = soften_thr(bayer_map(y1 - y0, W, B4, 0, y0 % 4), 0.8)
        reg = img[y0:y1]
        col = dial[quant(np.clip(v, 0, 1), len(dial), thr)]
        reg[face] = col[face]
        # the moon itself seen through the glass (a bright disc, mirrored world)
        mh = np.clip(1 - np.sqrt((dx + 38) ** 2 + (dy + 28) ** 2) / 40.0, 0, 1)
        mlv = quant(np.clip(v + 0.45 * mh, 0, 1), len(dial), thr)
        reg[face & (mh > 0)] = dial[mlv][face & (mh > 0)]
        emis[y0:y1][face] += P['beam'] * 0.10
        # iron: chapter ring, roman numerals (seen from behind = mirrored), spokes
        iron = P['iron']
        ring = ((np.abs(rr - R * 0.80) < 1.2) | (np.abs(rr - R * 0.60) < 1.0) | (np.abs(rr - R * 0.98) < 1.5)) & face
        spokes = (np.abs(((ang + math.pi / 12) % (math.pi / 6)) - math.pi / 12) * rr < 1.0) & (rr > R * 0.6) & (rr < R * 0.8) & face
        reg[ring | spokes] = iron[1]
        # roman numerals, mirrored (we see the dial from behind)
        for k in range(12):
            a = -math.pi / 2 + k * math.pi / 6
            ncx, ncy = cxd - math.cos(a) * R * 0.70, Y + math.sin(a) * R * 0.70
            gm = numeral_mask(k if k else 12)
            gm = gm[:, ::-1]
            gy0, gx0 = int(round(ncy - gm.shape[0] / 2)), int(round(ncx - gm.shape[1] / 2))
            blit(img, np.broadcast_to(iron[0], gm.shape + (3,)), gm, gx0, gy0)
        reg[frame] = P['brass'][3]
        reg[frame & (rr > R + 4)] = P['brass'][1]
        # hands: approach midnight; minute hand sweeps to 12 at bar 32
        ht = t if hands_t is None else hands_t
        tk = self.tick(ht)
        mins = 52.0 + 8.0 * clamp((tk - 96.0) / 32.0)
        hour = 11.0 + mins / 60.0
        for (val, per, L, wd) in [(hour, 12.0, R * 0.48, 3), (mins, 60.0, R * 0.74, 2)]:
            a = -math.pi / 2 + (val / per) * 2 * math.pi
            # mirrored (seen from behind): x flips
            ex = cxd - math.cos(a) * L
            ey = Y + math.sin(a) * L
            m = np.zeros((H, W), np.uint8)
            cv2.line(m, (int(cxd), int(round(Y))), (int(round(ex)), int(round(ey))), 1, wd)
            img[m.astype(bool)] = iron[0]
        hub = (rr < 5) & face
        reg[hub] = P['brass'][6]

    def _pendulum(self, img, emis, t, cy, P):
        px, py, L = 135, 440, 330
        b = beat(t)
        th = math.radians(16) * math.cos(math.pi * b)
        bx = px + math.sin(th) * L
        by = py + math.cos(th) * L
        m = np.zeros((H, W), np.uint8)
        cv2.line(m, (px, py - cy), (int(round(bx)), int(round(by - cy))), 1, 3)
        rod = m.astype(bool)
        img[rod] = P['brass'][4]
        edge = rod & ~np.roll(rod, 1, axis=1)
        img[edge] = P['brass'][6]
        # ornate bob: disc with rings and a sun face
        R = 30
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dx, dy = xx + 0.5 - bx, yy + 0.5 - (by - cy)
        rr = np.sqrt(dx * dx + dy * dy)
        disc = rr <= R
        if disc.any():
            br = P['brass']
            lv = np.clip(5 - dy / R * 2.5 - dx / R * 0.8 - np.clip(rr / R - 0.8, 0, 1) * 4, 1, len(br) - 1).astype(int)
            img[disc] = br[lv[disc]]
            rings = disc & ((np.abs(rr - R * 0.72) < 0.9) | (np.abs(rr - R * 0.98) < 0.9))
            img[rings] = br[2]
            rays = disc & (rr < R * 0.6) & (np.abs(np.sin(np.arctan2(dy, dx) * 8)) > 0.92)
            img[rays] = br[8]
            emis[disc & (dy < -R * 0.4)] += P['beam'] * 0.15
        # pivot / escapement anchor
        a = math.radians(10) * math.cos(math.pi * b)
        m2 = np.zeros((H, W), np.uint8)
        for side in (-1, 1):
            ex = px + side * 22 * math.cos(a) - 0
            ey = py - cy + 14 + side * 22 * math.sin(a)
            cv2.line(m2, (px, py - cy), (int(ex), int(ey)), 1, 2)
        img[m2.astype(bool)] = P['iron'][4]
        cv2.circle(m2, (px, py - cy), 5, 1, -1)
        img[m2.astype(bool) & (np.sqrt((xx - px) ** 2 + (yy - py + cy) ** 2) < 5.5)] = P['brass'][6]
