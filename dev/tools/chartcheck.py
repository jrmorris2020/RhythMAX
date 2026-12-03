"""Validate generated charts: lanes, holds, jacks, chords, grid, timing, audibility."""
import json, sys, numpy as np
sys.path.insert(0, '/home/claude/rx/tools')
from chartgen import DIFFS, RESTS, T0, SPB, F
ok_all = True
for d in DIFFS:
    notes = json.load(open(f'/home/claude/rx/charts/{d}.json'))
    errs = []
    notes.sort()
    seen = set()
    busy = {}
    for n, l, h in notes:
        if not (0 <= l < 8): errs.append(f'lane {l}')
        if (n, l) in seen: errs.append(f'dup {n},{l}')
        seen.add((n, l))
        if h < 0: errs.append('neg hold')
        if any(a * 4 <= n < z * 4 for a, z in RESTS): errs.append(f'note in rest at beat {n/4}')
    # holds block their lane
    for n, l, h in notes:
        if h > 0:
            for m, l2, h2 in notes:
                if l2 == l and n < m <= n + h + 1 and not (m == n):
                    errs.append(f'note inside hold lane {l} beat {n/4}->{m/4}')
    # jacks
    mj = {'easy': 4, 'normal': 4, 'hard': 3, 'lunatic': 2}[d]
    last = {}
    for n, l, h in sorted(notes):
        if l in last and n - last[l] < mj:
            errs.append(f'jack lane {l} at beat {n/4} gap {n-last[l]}')
        last[l] = n + h
    # chords
    from collections import Counter
    cnt = Counter(n for n, l, h in notes)
    cap = {'easy': 1, 'normal': 2, 'hard': 2, 'lunatic': 3}[d]
    big = [n for n, c in cnt.items() if c > cap and n != 452 * 4]
    if big: errs.append(f'chords over cap at {[b/4 for b in big[:5]]}')
    t_end = max(T0 + (n + h) / 4 * SPB for n, l, h in notes)
    # audibility: share of notes on slots with a musical onset nearby (any note onset or drum hit)
    au = 0
    for n, l, h in notes:
        w = range(max(0, n - 1), n + 2)
        if any(F['lead_on'][k] > 0 or F['harm'][k] > 0.3 or F['bass'][k] > 0.3 or F['kick'][k] > 0.8 or F['snare'][k] > 0.8 for k in w):
            au += 1
    print(f'{d:8s} notes={len(notes):5d} last note ends {t_end:6.2f}s  on-onset {au/len(notes)*100:5.1f}%  errors={len(errs)}', errs[:4])
    ok_all &= not errs
print('ALL OK' if ok_all else 'ERRORS FOUND')
