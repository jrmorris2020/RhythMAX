"""Add long-combo announcer lines (v1.1) with the same voice, ASR check and processing as voices.py."""
import sys, json, subprocess
import numpy as np, soundfile as sf, librosa
sys.path.insert(0, '/home/claude/rx/tools')
from tts_lib import tts, asr, f0_median
from voices import process, similarity

NEW = [
    ('combo_600', 'ワンダフル!', 'Wonderful!'),
    ('combo_800', 'スーパー スター!', 'Super star!'),
    ('combo_900', 'ノー ストップ!', 'No stop!'),
]
OUT = '/home/claude/rx/voice_out'
lines = json.load(open(OUT + '/lines.json'))
have = {l['id'] for l in lines}
for vid, text, eng in NEW:
    best = None
    for speed in (1.0, 0.92, 1.08):
        y, sr, ph = tts(text, 'jf_tebukuro', speed)
        got = asr(y, sr)
        sim = similarity(text, got)
        if best is None or sim > best[0] + 1e-9:
            best = (sim, speed, y, sr, got, ph)
        if sim >= 0.85:
            break
    sim, speed, y, sr, got, ph = best
    y2 = process(y, sr)
    y2 = librosa.resample(y2, orig_sr=sr, target_sr=44100)
    wav = f'/tmp/{vid}.wav'
    sf.write(wav, y2, 44100)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-ac', '1', '-ar', '44100', '-c:a', 'libmp3lame', '-b:a', '128k',
                    f'{OUT}/{vid}.mp3'], check=True)
    got2 = asr(y2.astype(np.float32), 44100)
    f0 = f0_median(y.astype(np.float32), sr)
    dur = round(len(y2) / 44100, 2)
    print(f'{vid:10s} sim={sim:4.2f} speed={speed} dur={dur}s f0={f0:4.0f}Hz phon="{ph}" "{text}" -> ASR "{got}" | after FX "{got2}"')
    entry = dict(id=vid, file=f'{vid}.mp3', text=text, en=eng, dur=dur)
    lines = [l for l in lines if l['id'] != vid]
    # keep combo lines in numeric order
    idx = next((i for i, l in enumerate(lines) if l['id'].startswith('combo_') and int(l['id'][6:]) > int(vid[6:])), len(lines))
    lines.insert(idx, entry)
json.dump(lines, open(OUT + '/lines.json', 'w'), ensure_ascii=False, indent=1)
print('lines:', len(lines), [l['id'] for l in lines if l['id'].startswith('combo_')])
