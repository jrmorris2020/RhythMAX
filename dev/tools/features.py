"""Per-16th-slot musical features for charting."""
import numpy as np, sys
sys.path.insert(0, '/home/claude/rx/tools')
from lead import load, quantize, lead_line, T0, Q, SPB
ev = np.load('/home/claude/mv/analysis/events.npz')
N = len(ev['kick'])
a = load(); s, e = quantize(a)
p = a[:, 2].astype(int); amp = a[:, 3]
harm = np.zeros(N); bass = np.zeros(N); hi_on = np.zeros(N)
for i in range(len(s)):
    if not (0 <= s[i] < N):
        continue
    if p[i] >= 55:
        harm[s[i]] += amp[i]
    else:
        bass[s[i]] += amp[i]
lead = lead_line()
lead_on = np.zeros(N); lead_len = np.zeros(N, int); lead_p = np.zeros(N, int)
for (ss, ee, pp, aa) in lead:
    if 0 <= ss < N:
        lead_on[ss] = aa
        lead_len[ss] = ee - ss
        lead_p[ss] = pp
def norm(x):
    k = int(4 / Q)
    ref = np.array([np.percentile(x[max(0, i - k):i + k + 1], 92) for i in range(len(x))]) + 1e-6
    return np.clip(x / ref, 0, 2.0)
F = dict(kick=ev['kick'], snare=ev['snare'], hat=ev['hat'], rms=ev['rms'], harm=norm(harm), bass=norm(bass),
         lead_on=lead_on, lead_len=lead_len, lead_p=lead_p)
np.savez('/home/claude/rx/charts/features.npz', **F)
if __name__ == '__main__':
    names = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
    def show(b0, b1):
        for sl in range(b0 * 4, b1 * 4):
            b = sl / 4
            tag = '#' if sl % 16 == 0 else ('|' if sl % 4 == 0 else ' ')
            ld = f"L{names[lead_p[sl]%12]}{lead_p[sl]//12-1}x{lead_len[sl]:<2d}" if lead_on[sl] > 0 else '        '
            print(f"{tag}{b:7.2f} {ld} H{F['harm'][sl]:4.2f} B{F['bass'][sl]:4.2f} K{F['kick'][sl]:4.2f} S{F['snare'][sl]:4.2f} rms{F['rms'][sl]:4.2f}")
    show(int(sys.argv[1]), int(sys.argv[2]))
