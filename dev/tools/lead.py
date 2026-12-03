"""Lead-line extraction from basic-pitch notes: quantize to 16ths, skyline in the lead register."""
import numpy as np
BPM = 168.0; SPB = 60 / BPM; T0 = 0.046; Q = SPB / 4
def load():
    a = np.load('/home/claude/rx/charts/bp_notes.npy')
    return a
def quantize(a):
    s = np.round((a[:, 0] - T0) / Q).astype(int)
    e = np.maximum(s + 1, np.round((a[:, 1] - T0) / Q).astype(int))
    return s, e
def lead_line(lo=69, hi=96, min_amp=0.25):
    a = load()
    s, e = quantize(a)
    p = a[:, 2].astype(int); amp = a[:, 3]
    sel = (p >= lo) & (p <= hi) & (amp >= min_amp)
    s, e, p, amp = s[sel], e[sel], p[sel], amp[sel]
    nslot = int(s.max()) + 64
    # skyline: at each slot the highest sounding pitch; a lead note starts where a new note begins at the top
    top = np.full(nslot, -1); topamp = np.zeros(nslot)
    order = np.argsort(p)
    for i in order:  # ascending pitch: later (higher) overwrite
        top[s[i]:e[i]] = p[i]
        topamp[s[i]:e[i]] = amp[i]
    notes = []
    for i in range(len(s)):
        # keep note if it is the top voice at its onset slot (or within 1 semitone of it)
        if top[s[i]] - p[i] <= 1:
            notes.append((int(s[i]), int(e[i]), int(p[i]), float(amp[i])))
    notes.sort()
    # merge duplicates at same onset (keep highest)
    out = []
    for n in notes:
        if out and out[-1][0] == n[0]:
            if n[2] > out[-1][2]:
                out[-1] = n
            continue
        out.append(n)
    return out
