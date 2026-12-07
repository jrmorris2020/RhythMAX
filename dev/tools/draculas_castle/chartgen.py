"""RhythMAX chart generator for "Dracula's Castle" (Castlevania: Symphony of the Night).

Tempo map (measured): 136.1069 BPM from beat 0 (0.7654 s) to beat 188 (83.644 s), then 132.1528 BPM
to the hard cut at 104.12 s. Notes live on a 16th grid (slot = beat * 4); every slot time comes from
that tempo map, so the bridge is charted on its own (slower) grid.

Lanes 0-3 = left pad (A S D F = left down up right), 4-7 = right pad (J K L ; = left down up right).
Output: dev/charts/draculas_castle/<diff>.json as [slot, lane, hold_slots]; make_song.py writes the .chart.js files.

    python3 chartgen.py FEATURES.npz OUTDIR
"""
import json
import math
import os
import sys
import numpy as np

CH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'charts', 'draculas_castle')
FEAT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(CH, 'features.npz')
OUTDIR = sys.argv[2] if len(sys.argv) > 2 else CH
F = np.load(FEAT)
NS = len(F['t'])
T = F['t']

# ------------------------------------------------------------------ song structure (beats)
SECTIONS = [  # name, start, end, intensity
    ('introA', 0, 16, 0.50),      # organ pads over a low arpeggio, no drums
    ('introB', 16, 32, 0.70),     # 16th ostinato, drum pickup
    ('riffA', 32, 48, 1.00),      # drums enter (bar 8)
    ('riffB', 48, 64, 0.95),      # bass eighths change, the lead appears
    ('mel1', 64, 96, 1.00),       # main theme
    ('mel2', 96, 128, 1.05),
    ('mel3', 128, 160, 1.15),
    ('mel4', 160, 180, 1.30),     # loudest stretch
    ('held', 180, 188, 0.45),     # held chords
    ('brg0', 188, 196, 0.60),     # bridge (132.15 BPM): drone + arpeggio
    ('brg1', 196, 204, 0.80),
    ('brg2', 204, 220, 1.05),     # bass enters
    ('brg3', 220, 228, 1.25),     # crash and build
    ('final', 228, 233, 0.00),    # the last held chord, into the hard cut
]
CLIMAX = ('mel3', 'mel4', 'brg2', 'brg3', 'riffA')
ACCENTS = [0.0, 16.0, 32.0, 48.0, 64.0, 96.0, 128.0, 144.0, 160.0, 176.0, 180.0, 188.0, 204.0, 220.0, 222.0, 224.0]
LAST_BEAT = 232.75                # the hard cut (104.12 s) lands just after this 16th

DIFFS = {
    # base notes/beat at intensity 1.0, grid (slots), min gap (slots), jump chance on accents, hold min (beats),
    # max consecutive 16ths (normal / climax), triple chance on big accents, min importance
    'easy':    dict(level=3, base=0.62, grid=4, min_gap=4, jump=0.00, hold_min=3.0, burst=0, burst_c=0, chord3=0.0, vmin=0.25),
    'normal':  dict(level=6, base=1.22, grid=2, min_gap=2, jump=0.35, hold_min=2.0, burst=0, burst_c=0, chord3=0.0, vmin=0.25),
    'hard':    dict(level=10, base=2.30, grid=1, min_gap=1, jump=0.50, hold_min=1.75, burst=3, burst_c=5, chord3=0.0, vmin=0.18),
    'lunatic': dict(level=14, base=3.30, grid=1, min_gap=1, jump=0.70, hold_min=2.0, burst=7, burst_c=15, chord3=0.30, vmin=0.10),
}


def section_of(b):
    for name, s, e, k in SECTIONS:
        if s <= b < e:
            return name, k
    return None, 0.0


def loud(n):
    return 0.6 + 0.4 * min(1.0, F['rms'][n] / 0.6)


def rhythm_imp(n):
    """how strongly the drums / bass / overall onsets mark this 16th"""
    pos = n % 16
    metric = 0.45 if pos == 0 else (0.30 if pos % 4 == 0 else (0.12 if pos % 2 == 0 else 0.0))
    ons = min(2.0, F['all'][n])
    v = (0.75 * ons + 0.25 * min(2.0, F['olow'][n]) + 0.20 * min(2.0, F['ohigh'][n])
         + 0.30 * max(0.0, F['kick'][n] - 0.6) + 0.30 * max(0.0, F['snare'][n] - 0.6)
         + 0.40 * max(0.0, F['crash'][n] - 1.0) + 0.15 * max(0.0, F['pon'][n] - 1.0) + metric)
    return float(v * loud(n))


def lead_imp(n):
    """a new note of the lead melody"""
    return float(((0.9 + 0.8 * min(1.0, F['lead_on'][n] / 0.3)) if F['lead_on'][n] > 0.12 else 0.0) * loud(n))


RIMP = np.array([rhythm_imp(n) for n in range(NS)])
LIMP = np.array([lead_imp(n) for n in range(NS)])
IMP = RIMP + LIMP
# per-section rhythm template (mean over the section's bars, per 16th position), so bars of a section
# share a groove and repeated phrases come out with the same rhythm
TEMPLATE = np.zeros(NS)
for _nm, _s, _e, _k in SECTIONS:
    a, b = int(_s * 4), min(int(_e * 4), NS)
    pos = (np.arange(a, b) - a) % 16
    tm = np.array([RIMP[a:b][pos == p].mean() if (pos == p).any() else 0 for p in range(16)])
    TEMPLATE[a:b] = tm[pos]
SEL = 0.55 * TEMPLATE + 0.45 * RIMP + LIMP


def lead_holds(d):
    """long lead-melody notes in the theme sections become hold arrows."""
    P = DIFFS[d]
    out = {}
    for n in range(48 * 4, 180 * 4):
        if n % P['grid']:
            continue
        if F['lead_on'][n] >= 0.15 and F['lead_len'][n] >= P['hold_min'] * 4:
            out[n] = n + int(F['lead_len'][n]) - 2          # release a 16th before the next note
    return out


def fixed_holds(d):
    """holds the music itself asks for: the opening chord, the held chords, the bridge drone, the last chord."""
    h = {0: 13}                                              # opening chord
    if d in ('easy', 'normal'):
        h.update({720: 734, 736: 750, 752: 766, 768: 782})  # held chords 180/184, drone 188/192
    else:
        h.update({720: 734, 736: 750, 752: 766})
    h[912] = 931                                             # final chord 228 -> 232.75 (the cut)
    return h


def choose_slots(d, holds):
    """pick note slots per bar from importance, honouring grid, min gap and section budgets."""
    P = DIFFS[d]
    chosen = set(holds)
    for name, s, e, k in SECTIONS:
        if k <= 0:
            continue
        for bar0 in range(int(s), int(e), 4):
            b0, b1 = max(bar0, s), min(bar0 + 4, e)
            want = P['base'] * k * (b1 - b0)
            if name in CLIMAX and d in ('hard', 'lunatic'):
                want *= 1.06
            frac = want - math.floor(want)
            kk = int(math.floor(want) + (1 if ((bar0 * 7919) % 100) / 100.0 < frac else 0))
            cands = []
            for n in range(int(b0 * 4), int(b1 * 4)):
                if n % P['grid'] or n > LAST_BEAT * 4:
                    continue
                cands.append((SEL[n], n))
            cands.sort(reverse=True)
            picked = [n for n in chosen if b0 * 4 <= n < b1 * 4]
            for v, n in cands:
                if len(picked) >= kk:
                    break
                if v < P['vmin'] or n in picked:
                    continue
                if all(abs(n - m) >= P['min_gap'] for m in picked):
                    picked.append(n)
            chosen.update(picked)
    for a in ACCENTS:
        n = int(round(a * 4))
        if n % P['grid'] == 0:
            chosen.add(n)
    # nothing inside the final chord or after the cut
    chosen = {n for n in chosen if n <= 912}
    sl = sorted(chosen)
    if P['grid'] == 1:
        acc = set(int(a * 4) for a in ACCENTS)
        out = []
        run = 0
        for n in sl:
            if out and n - out[-1] == 1:
                run += 1
                sec, _ = section_of(n / 4.0)
                lim = P['burst_c'] if sec in CLIMAX else P['burst']
                if run > lim and n not in acc and n not in holds:
                    continue
            else:
                run = 0
            out.append(n)
        sl = out
    return sorted(set(sl))


# ------------------------------------------------------------------ lane engine
def hand(l):
    return 0 if l < 4 else 1


STREAMS = [
    [0, 7, 1, 6, 2, 5, 3, 4],                      # cross-hand roll inward
    [3, 4, 2, 5, 1, 6, 0, 7],                      # cross-hand roll outward
    [3, 4],                                        # index-finger trill
    [1, 5, 2, 6],                                  # parallel alternation
    [0, 1, 2, 3, 4, 5, 6, 7, 6, 5, 4, 3, 2, 1],    # staircase across both pads
    [2, 6, 1, 5, 2, 6, 3, 7],
    [0, 4, 1, 5, 2, 6, 3, 7],                      # same-finger walk, hands alternating
    [3, 7, 2, 6, 1, 5, 0, 4],
]


class Lanes:
    def __init__(self, d, seed):
        self.d = d
        self.P = DIFFS[d]
        self.rng = np.random.default_rng(seed)
        self.last_lane = 4
        self.last_slot = -99
        self.lane_free = [-99] * 8   # slot until which a lane is held
        self.lane_last = [-99] * 8   # last tap slot per lane
        self.prev_pitch = None
        self.dir = 1
        self.stream = None
        self.si = 0
        self.run = 0
        self.hand_count = [0, 0]
        self.min_jack = {'easy': 4, 'normal': 4, 'hard': 3, 'lunatic': 2}[d]

    def ok(self, lane, n):
        if not (0 <= lane < 8):
            return False
        if self.lane_free[lane] >= n - 1:
            return False
        if n - self.lane_last[lane] < self.min_jack:
            return False
        # while a hold is active, keep the held hand free of extra taps
        for l2 in range(8):
            if self.lane_free[l2] >= n and hand(l2) == hand(lane):
                return False
        return True

    def holding(self, n):
        return [l for l in range(8) if self.lane_free[l] >= n]

    def pick(self, n, pitch):
        gap = n - self.last_slot
        held = self.holding(n)
        if gap <= 1:
            if self.stream is None:
                choices = list(range(len(STREAMS)))
                self.rng.shuffle(choices)
                for c in choices:
                    seq = STREAMS[c]
                    for start in range(len(seq)):
                        if seq[start] != self.last_lane and hand(seq[start]) != hand(self.last_lane) and self.ok(seq[start], n):
                            self.stream, self.si = seq, start
                            break
                    if self.stream is not None:
                        break
            seq = self.stream
            self.run += 1
            if seq is not None and self.run > 8:
                self.run = 0
                alts = [q for q in STREAMS if q is not seq]
                seq = alts[int(self.rng.integers(0, len(alts)))]
                self.stream = seq
                self.si = 0
            if seq is not None:
                for k in range(len(seq)):
                    l = seq[(self.si + k) % len(seq)]
                    if l != self.last_lane and self.ok(l, n):
                        self.si = (self.si + k + 1) % len(seq)
                        return l
            self.stream = None
        else:
            self.stream = None
            self.run = 0
        # melodic stepping on a continuous cursor across both pads
        if pitch and self.prev_pitch:
            dp = pitch - self.prev_pitch
            if dp:
                self.dir = 1 if dp > 0 else -1
            step = 0 if dp == 0 else (1 if abs(dp) <= 2 else 2)
        else:
            step = 1
            if self.rng.random() < 0.3:
                self.dir = -self.dir
        if pitch:
            self.prev_pitch = pitch
        base = self.last_lane
        cands = []
        if held:
            # one hand holds: the other hand keeps the rhythm, stepping across its own pad
            free = [l for l in range(8) if hand(l) != hand(held[0])]
            cur = base if base in free else free[int(self.rng.integers(0, 4))]
            cands = [cur + self.dir, cur - self.dir, cur + 2 * self.dir, cur, cur - 2 * self.dir]
            cands = [c for c in cands if c in free] + free
        else:
            if gap == 2 and self.d in ('hard', 'lunatic') and self.rng.random() < 0.55:
                m = 7 - base
                cands += [m + self.dir, m, m - self.dir]
            if step == 0 and gap >= self.min_jack:
                cands.append(base)
            t = base + self.dir * max(1, step)
            if t < 0 or t > 7:
                self.dir = -self.dir
                t = base + self.dir * max(1, step)
            cands += [t, t + self.dir, base - self.dir, base + 2 * self.dir, 7 - base]
            if self.d == 'easy':
                cands = [c for c in cands if abs(c - base) <= 2] + cands
            # keep both hands working: lean toward the hand that has played less
            tot = self.hand_count[0] + self.hand_count[1]
            if tot > 8:
                over = 0 if self.hand_count[0] > self.hand_count[1] else 1
                if abs(self.hand_count[0] - self.hand_count[1]) > 0.08 * tot:
                    cands = [c for c in cands if 0 <= c < 8 and hand(c) != over] + cands
        for c in cands:
            c = int(c)
            if self.ok(c, n) and (c != base or gap >= self.min_jack):
                return c
        order = sorted(range(8), key=lambda l: abs(l - base))
        for l in order:
            if self.ok(l, n):
                return l
        return None

    def commit(self, lane, n, hold_end=None):
        self.hand_count[hand(lane)] += 1
        self.last_lane = lane
        self.last_slot = n
        self.lane_last[lane] = n if hold_end is None else hold_end
        if hold_end is not None:
            self.lane_free[lane] = hold_end + 1


def plan_rhythm(d):
    """stage 1: which slots get notes, which are holds (start -> end), which get chords."""
    P = DIFFS[d]
    holds = dict(lead_holds(d))
    fx = fixed_holds(d)
    for a in list(holds):          # lead holds may not run into the fixed ones
        if any(a <= st <= holds[a] + 2 or st <= a <= en for st, en in fx.items()):
            holds.pop(a)
    holds.update(fx)
    slots = choose_slots(d, holds)
    if d in ('normal', 'hard'):
        # while a hold is down the free hand keeps to 8ths (16th runs one-handed are Lunatic material)
        spans = [(a, e) for a, e in holds.items()]
        slots = [n for n in slots if n % 2 == 0 or n in holds or not any(a < n <= e for a, e in spans)]
    rng = np.random.default_rng(101 + len(d))
    acc = set(int(a * 4) for a in ACCENTS)
    chords = {}
    for n in slots:
        strong = n in acc or (n % 16 == 0 and IMP[n] > 1.5) or (n % 4 == 0 and F['crash'][n] > 1.4)
        if P['jump'] > 0 and strong and rng.random() < P['jump'] + (0.35 if n in acc else 0):
            chords[n] = 3 if (P['chord3'] > 0 and n in acc and rng.random() < P['chord3']) else 2
    hold_len = {}
    for n in slots:
        if n in holds:
            he = holds[n] if n in fx else min(holds[n], n + 4 * 8)
            if he - n >= 4:
                hold_len[n] = he - n
    return slots, hold_len, chords


def bars_of(slots):
    """bars anchored at each section start"""
    out = []
    for name, s0, e0, k in SECTIONS:
        a, b = int(s0 * 4), int(e0 * 4)
        for w0 in range(a, b, 16):
            w1 = min(w0 + 16, b)
            out.append((name, w0, [n for n in slots if w0 <= n < w1]))
    return out


ECHOES = {}


def gen(d, seed=11):
    P = DIFFS[d]
    slots, hold_len, chords = plan_rhythm(d)
    L = Lanes(d, seed)
    notes = []
    prev = None          # previous freshly generated bar: (start slot, {rel slot: [lanes]})

    def place(n, lane, h):
        L.commit(lane, n, n + h if h else None)
        return [n, lane, h]

    def extra_lanes(n, lane, k, want=None):
        out = []
        other = want[0] if want else 7 - lane
        if other != lane and L.ok(other, n):
            L.lane_last[other] = n
            out.append([n, other, 0])
            if k >= 3:
                third = want[1] if want and len(want) > 1 else other + (1 if other in (0, 4) else -1)
                if hand(third) == hand(other) and third not in (lane, other) and L.ok(third, n):
                    L.lane_last[third] = n
                    out.append([n, third, 0])
        return out

    for name, w0, ws in bars_of(slots):
        if not ws:
            continue
        if w0 >= 912:
            # the final chord: one hold per hand above Easy, on lanes that have rested longest
            if d == 'easy':
                lane = min((3, 4), key=lambda l: L.lane_last[l])
                notes.append([912, lane, 931 - 912])
            else:
                lft = min(range(4), key=lambda l: (L.lane_last[l], abs(l - 1.5)))
                rgt = min(range(4, 8), key=lambda l: (L.lane_last[l], abs(l - 5.5)))
                notes += [[912, lft, 931 - 912], [912, rgt, 931 - 912]]
            continue
        echo = None
        if prev is not None and prev[0] == w0 - 16 and name not in ('held', 'introA'):
            A = set(n - w0 for n in ws)
            B = set(prev[1])
            if len(A) >= 3 and len(A & B) / max(1, len(A | B)) >= 0.55:
                echo = prev[1]
        bar = {}
        for n in ws:
            rel = n - w0
            lane = None
            if echo is not None and rel in echo:
                want = 7 - echo[rel][0]
                if want != L.last_lane or n - L.last_slot >= L.min_jack:
                    if L.ok(want, n):
                        lane = want
            if lane is None:
                pitch = int(F['lead_p'][n]) if F['lead_on'][n] > 0 else (int(F['ppitch'][n]) if F['pon'][n] > 1.0 else None)
                lane = L.pick(n, pitch)
            if lane is None:
                continue
            notes.append(place(n, lane, hold_len.get(n, 0)))
            lanes_here = [lane]
            if n in chords:
                want = [7 - x for x in echo[rel][1:]] if (echo is not None and rel in echo and len(echo[rel]) > 1) else None
                ex = extra_lanes(n, lane, chords[n], want)
                notes += ex
                lanes_here += [x[1] for x in ex]
            bar[rel] = lanes_here
        if echo is not None:
            ECHOES[d] = ECHOES.get(d, 0) + 1
            prev = None
        else:
            prev = (w0, bar)
    return clean(notes, d)


def clean(notes, d):
    """one note per lane per slot, nothing inside or right after a hold on its lane, chord caps."""
    notes.sort(key=lambda x: (x[0], -x[2], x[1]))
    busy = [-99] * 8
    out = []
    seen = set()
    for n, l, h in notes:
        if (n, l) in seen or n <= busy[l] + 1:
            continue
        seen.add((n, l))
        out.append([n, l, h])
        if h > 0:
            busy[l] = n + h
    final = []
    cap = {'easy': 1, 'normal': 2, 'hard': 2, 'lunatic': 3}[d]
    for n, l, h in out:
        active = sum(1 for (m, ll, hh) in final if m == n) + sum(1 for (m, ll, hh) in final if hh > 0 and m < n <= m + hh)
        if active >= cap and n != 912:
            continue
        final.append([n, l, h])
    return final


def stats(notes):
    holds = sum(1 for x in notes if x[2] > 0)
    t = np.array(sorted(T[x[0]] for x in notes))
    dur = t.max() - t.min()
    peak = max(((t >= a) & (t < a + 4)).sum() / 4.0 for a in np.arange(0, t.max(), 0.5))
    return dict(notes=len(notes), holds=holds, nps=round(len(notes) / dur, 2), peak_nps=round(float(peak), 2))


if __name__ == '__main__':
    for d in DIFFS:
        ns = gen(d)
        print(d, DIFFS[d]['level'], stats(ns), 'mirrored bar answers:', ECHOES.get(d, 0))
        json.dump(ns, open(f'{OUTDIR}/{d}.json', 'w'))
