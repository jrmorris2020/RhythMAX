"""RhythMAX chart generator for 'The Youkai Mountain ~ Mysterious Mountain' (168 BPM, beat 0 at 0.046 s).

Notes live on a 16th-note grid (slot = beat*4). Lanes 0-3 = left pad (A S D F = L D U R),
lanes 4-7 = right pad (J K L ; = L D U R).
"""
import json
import math
import numpy as np

BPM = 168.0
SPB = 60.0 / BPM
T0 = 0.046
F = np.load('/home/claude/rx/charts/features.npz')
NSLOT = len(F['kick'])

# ------------------------------------------------------------------ song structure (beats)
SECTIONS = [  # name, start, end, intensity
    ('intro', 2, 48, 0.55), ('A', 48, 98, 1.0), ('B', 98, 144, 0.85), ('C', 144, 210, 1.35),
    ('break', 210, 224, 0.35), ('intro2', 224, 256, 0.6), ('A2', 256, 306, 1.0), ('B2', 306, 352, 0.9),
    ('C2', 352, 418, 1.45), ('break2', 418, 432, 0.35), ('outro', 432, 450, 0.45),
]
RESTS = [(45.0, 47.0), (135.0, 136.0), (141.0, 143.0), (253.0, 255.0), (343.0, 344.0), (349.0, 351.0)]
HOLDS_FIXED = [(95.0, 97.75), (208.0, 209.75), (303.0, 305.75), (416.0, 417.75)]
ACCENTS = [47.0, 48.0, 140.0, 143.0, 144.0, 210.0, 224.0, 255.0, 256.0, 348.0, 351.0, 352.0, 418.0, 432.0]

DIFFS = {
    # base notes/beat in an intensity-1.0 section, rhythmic grid (slots), min gap (slots), jump chance on accents,
    # hold threshold (slots), max consecutive 16ths (normal sections / chorus), min importance to place a note
    'easy':    dict(level=3, base=0.52, grid=4, min_gap=4, jump=0.00, hold_min=7, burst=0, burst_c=0, chord3=0.0, vmin=0.30),
    'normal':  dict(level=6, base=0.98, grid=2, min_gap=2, jump=0.30, hold_min=7, burst=0, burst_c=0, chord3=0.0, vmin=0.30),
    'hard':    dict(level=10, base=1.75, grid=1, min_gap=1, jump=0.50, hold_min=6, burst=3, burst_c=4, chord3=0.0, vmin=0.22),
    'lunatic': dict(level=14, base=2.85, grid=1, min_gap=1, jump=0.70, hold_min=6, burst=7, burst_c=14, chord3=0.30, vmin=0.12),
}


def section_of(b):
    for name, s, e, k in SECTIONS:
        if s <= b < e:
            return name, k
    return None, 0.0


def in_rest(b):
    return any(a <= b < z for a, z in RESTS)


def importance(n):
    b = n / 4.0
    pos = n % 16
    metric = 0.45 if pos == 0 else (0.3 if pos % 4 == 0 else (0.12 if pos % 2 == 0 else 0.0))
    lead = 1.0 + 0.4 * min(1.0, F['lead_on'][n]) if F['lead_on'][n] > 0 else 0.0
    v = (lead + 0.55 * F['harm'][n] + 0.30 * F['bass'][n] + 0.35 * max(0.0, F['kick'][n] - 0.6)
         + 0.35 * max(0.0, F['snare'][n] - 0.6) + 0.22 * max(0.0, F['hat'][n] - 0.5) + metric)
    v *= 0.55 + 0.45 * min(1.0, F['rms'][n] / 0.55)
    return float(v)


IMP = np.array([importance(n) for n in range(NSLOT)])


def choose_slots(d):
    """pick note slots per bar from importance, honouring grid, min gap, rests and accents."""
    P = DIFFS[d]
    chosen = set()
    for name, s, e, k in SECTIONS:
        for bar0 in range(int(s), int(e), 4):
            b0, b1 = max(bar0, s), min(bar0 + 4, e)
            beats = b1 - b0
            want = P['base'] * k * beats
            if name in ('C', 'C2') and d in ('hard', 'lunatic'):
                want *= 1.08 if name == 'C' else 1.15
            cands = []
            for n in range(int(b0 * 4), int(b1 * 4)):
                if n % P['grid']:
                    continue
                if in_rest(n / 4.0):
                    continue
                cands.append((IMP[n], n))
            cands.sort(reverse=True)
            # stochastic rounding of the budget keeps long-run density exact but deterministic
            frac = want - math.floor(want)
            kk = int(math.floor(want) + (1 if ((bar0 * 7919) % 100) / 100.0 < frac else 0))
            picked = []
            for v, n in cands:
                if len(picked) >= kk:
                    break
                if v < P['vmin']:
                    continue
                if all(abs(n - m) >= P['min_gap'] for m in picked):
                    picked.append(n)
            chosen.update(picked)
    for a in ACCENTS:
        n = int(round(a * 4))
        chosen.add(n)
    # limit runs of consecutive 16ths (longer runs allowed in the choruses)
    sl = sorted(chosen)
    if P['grid'] == 1:
        acc = set(int(a * 4) for a in ACCENTS)
        out = []
        run = 0
        for n in sl:
            if out and n - out[-1] == 1:
                run += 1
                sec, _ = section_of(n / 4.0)
                lim = P['burst_c'] if sec in ('C', 'C2') else P['burst']
                if run > lim and n % 2 == 1 and n not in acc:
                    continue
                if run > lim:
                    run = 0
            else:
                run = 0
            out.append(n)
        sl = out
    return sorted(set(sl))


# ------------------------------------------------------------------ lane engine
LEFT, RIGHT = range(0, 4), range(4, 8)


def hand(l):
    return 0 if l < 4 else 1


STREAMS = [
    [0, 7, 1, 6, 2, 5, 3, 4],      # cross-hand roll inward
    [3, 4, 2, 5, 1, 6, 0, 7],      # cross-hand roll outward
    [3, 4],                        # index-finger trill
    [1, 5, 2, 6],                  # parallel alternation
    [0, 1, 2, 3, 4, 5, 6, 7, 6, 5, 4, 3, 2, 1],  # staircase across both pads
    [2, 6, 1, 5, 2, 6, 3, 7],
]


class Lanes:
    def __init__(self, d, seed):
        self.d = d
        self.P = DIFFS[d]
        self.rng = np.random.default_rng(seed)
        self.last_lane = 3
        self.last_slot = -99
        self.lane_free = [-99] * 8   # slot until which a lane is held
        self.lane_last = [-99] * 8   # last tap slot per lane
        self.prev_pitch = None
        self.dir = 1
        self.stream = None
        self.si = 0
        self.min_jack = {'easy': 4, 'normal': 4, 'hard': 3, 'lunatic': 2}[d]

    def ok(self, lane, n):
        if not (0 <= lane < 8):
            return False
        if self.lane_free[lane] >= n - 1:
            return False
        if n - self.lane_last[lane] < self.min_jack:
            return False
        if self.d in ('easy', 'normal'):
            # while a hold is active, keep the held hand free of extra taps
            for l2 in range(8):
                if self.lane_free[l2] >= n and hand(l2) == hand(lane):
                    return False
        return True

    def pick(self, n, pitch):
        gap = n - self.last_slot
        if gap <= 1:
            # 16th run: follow a stream pattern (alternating hands / rolls)
            if self.stream is None:
                choices = list(range(len(STREAMS)))
                self.rng.shuffle(choices)
                for c in choices:
                    seq = STREAMS[c]
                    for start in range(len(seq)):
                        if seq[start] != self.last_lane and hand(seq[start]) != hand(self.last_lane):
                            self.stream, self.si = seq, start
                            break
                    if self.stream is not None:
                        break
            seq = self.stream
            self.run = getattr(self, 'run', 0) + 1
            if self.run > 8:
                # switch to a different pattern after 8 notes to keep long runs varied
                self.run = 0
                alts = [q for q in STREAMS if q is not seq]
                seq = alts[int(self.rng.integers(0, len(alts)))]
                self.stream = seq
                self.si = 0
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
        if gap == 2 and self.d in ('hard', 'lunatic') and self.rng.random() < 0.55:
            # 8ths: prefer swapping hands (mirror position nudged by the melody)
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
        for c in cands:
            if self.ok(int(c), n) and int(c) != base or (int(c) == base and gap >= self.min_jack and self.ok(int(c), n)):
                return int(c)
        order = sorted(range(8), key=lambda l: abs(l - base))
        for l in order:
            if self.ok(l, n):
                return l
        return None

    def commit(self, lane, n, hold_end=None):
        self.last_lane = lane
        self.last_slot = n
        self.lane_last[lane] = n
        if hold_end is not None:
            self.lane_free[lane] = hold_end + 1


def gen(d, seed=7):
    P = DIFFS[d]
    slots = choose_slots(d)
    L = Lanes(d, seed)
    notes = []   # (slot, lane, hold_len_slots)
    fixed_holds = {int(a * 4): int(z * 4) for a, z in HOLDS_FIXED}
    accents = set(int(a * 4) for a in ACCENTS)
    first_loop_end = 224 * 4
    for n in slots:
        if n >= first_loop_end and n < 432 * 4 and not (352 * 4 <= n < 418 * 4):
            continue   # second loop (except the final chorus) is copied mirrored below
        if 352 * 4 <= n < 418 * 4 and L.last_slot < 352 * 4:
            L.last_slot = n - 8
            L.last_lane = 4
        b = n / 4.0
        sec, k = section_of(b)
        pitch = int(F['lead_p'][n]) if F['lead_on'][n] > 0 else None
        hold_end = None
        if n in fixed_holds:
            hold_end = fixed_holds[n]
        elif F['lead_on'][n] > 0 and F['lead_len'][n] >= P['hold_min']:
            ln = int(F['lead_len'][n])
            nxt = [m for m in slots if m > n]
            lim = (nxt[0] - 2) if nxt else n + ln
            he = min(n + ln - 1, lim)
            if he - n >= P['hold_min'] - 1:
                hold_end = he
        if sec in ('break', 'break2') and hold_end is None:
            nxt = [m for m in slots if m > n]
            lim = (nxt[0] - 2) if nxt else n + 8
            if lim - n >= 4:
                hold_end = min(lim, n + 7)
        lane = L.pick(n, pitch)
        if lane is None:
            continue
        L.commit(lane, n, hold_end)
        notes.append([n, lane, (hold_end - n) if hold_end else 0])
        # jumps on accents / strong downbeats
        strong = n in accents or (n % 16 == 0 and IMP[n] > 1.4) or (n % 4 == 0 and F['kick'][n] > 1.15 and F['snare'][n] > 0.9)
        if P['jump'] > 0 and strong and L.rng.random() < P['jump'] + (0.4 if n in accents else 0):
            other = 7 - lane
            if other != lane and L.ok(other, n):
                L.lane_last[other] = n
                notes.append([n, other, 0])
                if P['chord3'] > 0 and n in accents and L.rng.random() < P['chord3']:
                    third = other + (1 if other in (0, 4) else -1)
                    if hand(third) == hand(other) and third != lane and L.ok(third, n):
                        L.lane_last[third] = n
                        notes.append([n, third, 0])
    # second loop: beats 16..224 → 224..432, mirrored (lane 7 - lane); intro part 16..48 maps to 224..256
    first = [x for x in notes if 16 * 4 <= x[0] < 224 * 4 and not (144 * 4 <= x[0] < 210 * 4)]
    for (n, l, h) in first:
        m = n + 208 * 4
        if any(a * 4 <= m < z * 4 for a, z in RESTS if a >= 224):
            continue
        notes.append([m, 7 - l, h])
    # outro (432+): from the generated slots
    for n in slots:
        if n >= 432 * 4:
            lane = L.pick(n, int(F['lead_p'][n]) if F['lead_on'][n] > 0 else None)
            if lane is None:
                continue
            L.commit(lane, n)
            notes.append([n, lane, 0])
    # final note while the fade-out is still clearly audible: jump + hold on beat 452 → 456
    notes = [x for x in notes if x[0] < 450 * 4 and x[0] + x[2] < 451 * 4]
    notes += [[452 * 4, 0, 16], [452 * 4, 7, 16]] if d != 'easy' else [[452 * 4, 3, 16]]
    return clean(notes, d)


def clean(notes, d):
    """remove conflicts: one note per lane per slot, nothing inside a hold, no notes overlapping hold ends."""
    notes.sort(key=lambda x: (x[0], x[1]))
    busy = [-1] * 8
    out = []
    seen = set()
    for n, l, h in notes:
        if (n, l) in seen:
            continue
        if n <= busy[l] + 1:
            continue
        seen.add((n, l))
        out.append([n, l, h])
        if h > 0:
            busy[l] = n + h
    # chords: max 2 simultaneous for easy/normal (3 for hard/lunatic) incl. active holds
    final = []
    for n, l, h in out:
        active = sum(1 for (m, ll, hh) in final if m == n) + sum(1 for (m, ll, hh) in final if hh > 0 and m < n <= m + hh)
        cap = {'easy': 1, 'normal': 2, 'hard': 2, 'lunatic': 3}[d]
        if active >= cap:
            continue
        final.append([n, l, h])
    return final


def stats(notes):
    taps = len(notes)
    holds = sum(1 for x in notes if x[2] > 0)
    t = [T0 + x[0] / 4 * SPB for x in notes]
    dur = max(t) - min(t)
    # peak density over 4-second windows
    tt = np.array(sorted(t))
    peak = max(((tt >= a) & (tt < a + 4)).sum() / 4.0 for a in np.arange(0, tt.max(), 0.5))
    return dict(notes=taps, holds=holds, nps=round(taps / dur, 2), peak_nps=round(float(peak), 2))


if __name__ == '__main__':
    for d in DIFFS:
        ns = gen(d)
        print(d, DIFFS[d]['level'], stats(ns))
        json.dump(ns, open(f'/home/claude/rx/charts/{d}.json', 'w'))
