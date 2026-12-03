import numpy as np, librosa, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
SR = 22050; BPM = 168.0; SPB = 60 / BPM; T0 = 0.046; Q = SPB / 4
y, _ = librosa.load('/home/claude/mv/song.wav', sr=SR, mono=True)
yh, yp = librosa.effects.hpss(y, margin=2.0)
hop = 128
fmin = librosa.note_to_hz('C4')
Cq = np.abs(librosa.cqt(yh, sr=SR, hop_length=hop, fmin=fmin, n_bins=48 * 3, bins_per_octave=36))
S = Cq.reshape(48, 3, -1).max(axis=1)
L = np.log1p(S * 30)
# pitched onset: new energy per semitone (vs max of previous 3 frames), lead register weighted
prev = np.maximum.reduce([np.roll(L, k, axis=1) for k in (2, 3, 4)])
D = np.maximum(0, L - prev)
w = np.ones(48); w[:7] = 0.5; w[38:] = 0.6
onset = (D * w[:, None]).sum(axis=0)
onset = np.convolve(onset, np.ones(3) / 3, mode='same')
n = int((len(y) / SR - T0) / Q) + 1
fr = SR / hop
po = np.zeros(n, np.float32); pp = np.zeros(n, np.int16); pe = np.zeros(n, np.float32)
for i in range(n):
    t = T0 + i * Q
    a, b = int((t - 0.025) * fr), int((t + 0.030) * fr) + 1
    if b >= L.shape[1]:
        break
    seg = onset[a:b]
    po[i] = seg.max()
    j = a + int(np.argmax(seg))
    # pitch that gained the most energy around the onset (lead register preferred)
    dd = D[:, j:j + 4].sum(axis=1) * w
    pp[i] = 60 + int(np.argmax(dd))
    pe[i] = L[:, j + 2:j + 6].mean(axis=1).max() if j + 6 < L.shape[1] else 0
k = int(4 / Q)
ref = np.array([np.percentile(po[max(0, i - k):i + k + 1], 85) for i in range(n)]) + 1e-6
pon = po / ref
np.savez('/home/claude/rx/charts/melody2.npz', pon=pon, pitch=pp, energy=pe)
# figure for beats 48-64 and 144-160
for (b0, b1, name) in ((48, 64, 'A'), (144, 160, 'C'), (98, 114, 'B')):
    t0, t1 = T0 + b0 * SPB, T0 + b1 * SPB
    f0, f1 = int(t0 * fr), int(t1 * fr)
    fig, ax = plt.subplots(2, 1, figsize=(30, 11), sharex=True, gridspec_kw={'height_ratios': [3, 1]})
    ax[0].imshow(L[:, f0:f1], origin='lower', aspect='auto', extent=[b0, b1, 60, 108], cmap='magma')
    for s in range(b0 * 4, b1 * 4):
        bb = s / 4
        ax[0].axvline(bb, color='w' if s % 4 == 0 else '0.4', lw=0.8 if s % 4 == 0 else 0.3)
        if pon[s] > 0.75:
            ax[0].plot(bb + 0.06, pp[s], 'c^' if pon[s] > 1.0 else 'y^', ms=9)
    ax[1].bar(np.arange(b0 * 4, b1 * 4) / 4, pon[b0 * 4:b1 * 4], width=0.2)
    ax[1].axhline(0.75, color='y'); ax[1].axhline(1.0, color='c')
    ax[0].set_yticks(range(60, 109, 12))
    plt.tight_layout(); plt.savefig(f'/home/claude/rx/charts/mel_{name}.png', dpi=45); plt.close()
print('ok', n)
