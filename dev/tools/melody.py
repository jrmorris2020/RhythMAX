"""Per-16th melody pitch + onset table for chart design."""
import numpy as np, librosa
SR = 22050
BPM = 168.0; SPB = 60 / BPM; T0 = 0.046; Q = SPB / 4
y, _ = librosa.load('/home/claude/mv/song.wav', sr=SR, mono=True)
yh, yp = librosa.effects.hpss(y, margin=2.0)
hop = 128
fmin = librosa.note_to_hz('C4')
C = np.abs(librosa.cqt(yh, sr=SR, hop_length=hop, fmin=fmin, n_bins=48 * 3, bins_per_octave=36))
C = librosa.amplitude_to_db(C, ref=np.max)
# fold to semitones (3 bins per semitone, take max)
S = C.reshape(48, 3, -1).max(axis=1)          # (48 semitones C4..B7, frames)
ev = np.load('/home/claude/mv/analysis/events.npz')
n = len(ev['mel'])
pitch = np.zeros(n, np.int16); sal = np.zeros(n, np.float32)
for i in range(n):
    t = T0 + i * Q + 0.03
    f = int(t * SR / hop)
    if f >= S.shape[1]:
        break
    col = S[:, f:f + 3].mean(axis=1)
    # favour the lead register (C5..C7) slightly
    w = col + np.where((np.arange(48) >= 12) & (np.arange(48) < 36), 3.0, 0.0)
    k = int(np.argmax(w))
    pitch[i] = 60 + k
    sal[i] = col[k]
np.savez('/home/claude/rx/charts/melody.npz', pitch=pitch, sal=sal, mel=ev['mel'], kick=ev['kick'],
         snare=ev['snare'], hat=ev['hat'], rms=ev['rms'])
print('saved', n)
