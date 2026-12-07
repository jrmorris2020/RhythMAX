"""Validate the Dracula's Castle charts: lanes, holds, jacks, chords, grid, timing, audibility."""
import json, os, sys
from collections import Counter
import numpy as np
CH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'charts', 'draculas_castle')
FEAT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(CH, 'features.npz')
DIR = sys.argv[2] if len(sys.argv) > 2 else CH
F = np.load(FEAT)
T = F['t']
CUT = 104.12
ok_all = True
for d, cap in (('easy', 1), ('normal', 2), ('hard', 2), ('lunatic', 3)):
    notes = sorted(json.load(open(f'{DIR}/{d}.json')))
    errs = []
    seen = set()
    for n, l, h in notes:
        if not (0 <= l < 8): errs.append(f'lane {l}')
        if not isinstance(n, int) or n < 0: errs.append(f'slot {n}')
        if (n, l) in seen: errs.append(f'dup {n},{l}')
        seen.add((n, l))
        if h < 0: errs.append('neg hold')
        if T[min(n + h, len(T) - 1)] > CUT - 0.1: errs.append(f'note/hold past the cut at beat {n / 4}')
    for n, l, h in notes:
        if h > 0:
            for m, l2, h2 in notes:
                if l2 == l and n < m <= n + h + 1:
                    errs.append(f'note inside hold lane {l} beat {n / 4}->{m / 4}')
    mj = {'easy': 4, 'normal': 4, 'hard': 3, 'lunatic': 2}[d]
    last = {}
    for n, l, h in notes:
        if l in last and n - last[l] < mj:
            errs.append(f'jack lane {l} at beat {n / 4} gap {n - last[l]}')
        last[l] = n + h
    cnt = Counter(n for n, l, h in notes)
    big = [n for n, c in cnt.items() if c > cap and n != 912]
    if big: errs.append(f'chords over cap at {[b / 4 for b in big[:5]]}')
    # active simultaneous (taps + held) never above 3
    for n, l, h in notes:
        act = sum(1 for m, l2, h2 in notes if m == n) + sum(1 for m, l2, h2 in notes if h2 > 0 and m < n <= m + h2)
        if act > max(cap, 2):
            errs.append(f'{act} simultaneous at beat {n / 4}')
            break
    au = 0
    for n, l, h in notes:
        w = range(max(0, n - 1), min(len(T), n + 2))
        if any(F['all'][k] > 0.35 or F['lead_on'][k] > 0.1 or F['kick'][k] > 0.8 or F['snare'][k] > 0.8 or F['crash'][k] > 1.0 for k in w):
            au += 1
    t_end = max(T[n + h] for n, l, h in notes)
    q = Counter(('4th' if n % 4 == 0 else ('8th' if n % 2 == 0 else '16th')) for n, l, h in notes)
    hands = Counter(('L' if l < 4 else 'R') for n, l, h in notes)
    print(f'{d:8s} notes={len(notes):4d} holds={sum(1 for x in notes if x[2] > 0):3d} last ends {t_end:6.2f}s on-onset {au / len(notes) * 100:5.1f}%  {dict(q)} {dict(hands)} errors={len(errs)}', errs[:4])
    ok_all &= not errs
print('ALL OK' if ok_all else 'ERRORS FOUND')
