"""Per-16th-slot features for charting Dracula's Castle (SotN) on its measured tempo map.

Tempo map: 136.1069 BPM from beat 0 (0.7654 s) to beat 188 (83.644 s), then 132.1528 BPM.
Slot n = beat n/4. The song is charted up to the hard cut at 104.12 s (slot 932 = beat 233).
Inputs: the song decoded by ffmpeg to 44.1 kHz WAV (ffmpeg -i audio.mp3 song.wav).
Output: features.npz with, per slot: t, beat, onset strengths (all/low/mid/high, normalised to the
local 90th percentile), drum band fluxes (kick/snare/hat/crash), harmonic band fluxes (mel/lowh),
rms, pitched-onset strength + pitch, and the lead line (onset flag, pitch, length in slots, prominence).
"""
import os
import sys
import numpy as np
import librosa
import scipy.signal as ss
import scipy.ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__))
WAV = sys.argv[1] if len(sys.argv) > 1 else 'song.wav'   # ffmpeg -i songs/draculas_castle/audio.mp3 song.wav
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, '..', '..', 'charts', 'draculas_castle', 'features.npz')
T0, PA = 0.7654, 60.0 / 136.1069      # beat 0, seconds per beat (section A)
B1, TB, PB = 188, 83.644, 60.0 / 132.1528
CUT = 104.12
NSLOT = 933                            # beats 0 .. 233.0


def time_of(beat):
    return T0 + beat * PA if beat < B1 else TB + (beat - B1) * PB


ts = np.array([time_of(n / 4) for n in range(NSLOT)])
beats = np.arange(NSLOT) / 4.0
y44, sr = librosa.load(WAV, sr=44100, mono=True)


def sample(env, fr, a=-0.020, b=0.025):
    v = np.zeros(NSLOT)
    for i, t in enumerate(ts):
        lo, hi = int((t + a) * fr), int((t + b) * fr) + 1
        v[i] = env[max(lo, 0):hi].max() if hi > lo else 0
    return v


def local_norm(v, k=32, q=90):
    ref = np.array([np.percentile(v[max(0, i - k):i + k + 1], q) for i in range(len(v))]) + 1e-6
    return v / ref


F = {'t': ts, 'beat': beats}
# --- band fluxes (drums from the percussive part, melody/bass from the harmonic part)
yh44, yp44 = librosa.effects.hpss(y44, margin=1.5)


def bandflux(sig, lo, hi, win=256, hop=32):
    sos = ss.butter(4, [lo, hi], btype='band', fs=sr, output='sos')
    yf = ss.sosfiltfilt(sos, sig)
    e = np.sqrt(np.convolve(yf ** 2, np.ones(win) / win, mode='same'))[::hop]
    le = np.log(e + 1e-5)
    d = np.maximum(np.diff(le, prepend=le[0]), 0)
    return np.convolve(d, np.ones(4) / 4, mode='same'), sr / hop


for name, (sig, lo, hi) in {'kick': (yp44, 30, 120), 'snare': (yp44, 150, 900), 'hat': (yp44, 6000, 15000),
                            'crash': (y44, 4000, 16000), 'mel': (yh44, 300, 2500), 'lowh': (yh44, 40, 250)}.items():
    d, fr = bandflux(sig, lo, hi)
    v = sample(d, fr)
    ref = np.percentile(v[(ts > 15) & (ts < 80)], 95) + 1e-6
    F[name] = np.clip(v / ref, 0, 3)
F['rms'] = np.array([np.sqrt(np.mean(y44[int(t * sr):int((t + 0.11) * sr)] ** 2)) for t in ts])
F['rms'] /= F['rms'].max()
# --- superflux onset envelopes (full band and three bands)
SR = 22050
y = librosa.resample(y44, orig_sr=44100, target_sr=SR)
hop = 64
M = librosa.power_to_db(librosa.feature.melspectrogram(y=y, sr=SR, hop_length=hop, n_fft=1024, n_mels=96, fmax=11000), ref=np.max)


def flux(LMb, lag=2, mx=3):
    ref = nd.maximum_filter1d(LMb, mx, axis=0)
    d = np.maximum(0, LMb[:, lag:] - ref[:, :-lag])
    return np.concatenate([np.zeros((LMb.shape[0], lag)), d], axis=1).mean(axis=0)


for k, band in {'all': M, 'olow': M[:14], 'omid': M[14:60], 'ohigh': M[60:]}.items():
    F[k] = local_norm(sample(flux(band), SR / hop, -0.018, 0.022))
# --- pitched onsets + lead line from the harmonic CQT
yh, _ = librosa.effects.hpss(y, margin=2.0)
hop = 128
fr = SR / hop
Cq = np.abs(librosa.cqt(yh, sr=SR, hop_length=hop, fmin=librosa.note_to_hz('C2'), n_bins=72 * 3, bins_per_octave=36))
S = Cq.reshape(72, 3, -1).max(axis=1)               # semitones C2 (36) .. B7
L = np.log1p(S * 30)
prev = np.maximum.reduce([np.roll(L, k, axis=1) for k in (2, 3, 4)])
D = np.maximum(0, L - prev)
w = np.ones(72); w[:12] = 0.45; w[60:] = 0.6
onset = np.convolve((D * w[:, None]).sum(axis=0), np.ones(3) / 3, mode='same')
po = np.zeros(NSLOT); pp = np.zeros(NSLOT, int)
for i, t in enumerate(ts):
    a, b = int((t - 0.025) * fr), int((t + 0.030) * fr) + 1
    if b >= L.shape[1]:
        break
    j = a + int(np.argmax(onset[a:b]))
    po[i] = onset[a:b].max()
    pp[i] = 36 + int(np.argmax(D[:, j:j + 4].sum(axis=1) * w))
F['pon'] = local_norm(po, 16, 85)
F['ppitch'] = pp
# harmonic-sum salience for f0 55..96, predominant line by Viterbi over 60..84
Sm = np.expm1(L) / 30.0
f0s = np.arange(55, 97)
Sal = np.zeros((len(f0s), Sm.shape[1]))
for k, f in enumerate(f0s):
    for dm, wgt in [(0, 1.0), (12, 0.8), (19, 0.6), (24, 0.5), (28, 0.4)]:
        j = f + dm - 36
        if 0 <= j < Sm.shape[0]:
            Sal[k] += wgt * Sm[j]
Sal = np.log1p(Sal * 20)
LO, HI = 60, 85
Z = Sal[LO - 55:HI - 55]
med = np.median(Z, axis=0, keepdims=True)
Zn = (Z - med) / (Z.max(axis=0, keepdims=True) - med + 1e-6)
P, T = Zn.shape
pen = 0.35 + 0.03 * np.abs(np.arange(P)[:, None] - np.arange(P)[None, :])
np.fill_diagonal(pen, 0.0)
score = Zn[:, 0].copy()
back = np.zeros((P, T), np.int16)
for t in range(1, T):
    cand = score[None, :] - pen
    back[:, t] = np.argmax(cand, axis=1)
    score = cand[np.arange(P), back[:, t]] + Zn[:, t]
path = np.zeros(T, int)
path[-1] = int(np.argmax(score))
for t in range(T - 1, 0, -1):
    path[t - 1] = back[path[t], t]
srt = np.sort(Zn, axis=0)
prom = Zn[path, np.arange(T)] - srt[-2]
lead_on = np.zeros(NSLOT); lead_p = np.zeros(NSLOT, int); lead_len = np.zeros(NSLOT, int)
s0 = 0
for t in range(1, T + 1):
    if t == T or path[t] != path[s0]:
        ta, tb = s0 / fr, t / fr
        if tb - ta >= 0.16 and ta < CUT:
            sa = int(np.argmin(np.abs(ts - ta)))
            sb = int(np.argmin(np.abs(ts - tb)))
            if sb > sa and lead_on[sa] == 0:
                lead_on[sa] = max(1e-3, float(prom[s0:t].mean()))
                lead_p[sa] = int(path[s0]) + LO
                lead_len[sa] = sb - sa
        s0 = t
F['lead_on'], F['lead_p'], F['lead_len'] = lead_on, lead_p, lead_len
np.savez(OUT, **F)
print('slots', NSLOT, 'lead notes', int((lead_on > 0).sum()))
