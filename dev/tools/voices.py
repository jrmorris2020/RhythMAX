"""Generate RhythMAX announcer voice lines (katakana 'Engrish'), verify with ASR, post-process, export MP3."""
import sys, json, subprocess, difflib, re
import numpy as np, soundfile as sf, librosa, jaconv
sys.path.insert(0, '/home/claude/rx/tools')
from tts_lib import tts, asr, f0_median

LINES = [
    # id, katakana text, english gloss
    ('rhythmax', 'リズマックス!', 'RhythMAX!'),
    ('welcome', 'ウェルカム トゥ リズマックス!', 'Welcome to RhythMAX!'),
    ('press_start', 'プレス スタート!', 'Press start!'),
    ('welcome_back', 'ウェルカム バック!', 'Welcome back!'),
    ('select_mode', 'セレクト ユア モード!', 'Select your mode!'),
    ('choose_channel', 'チューズ ユア チャンネル!', 'Choose your channel!'),
    ('select_song', 'セレクト ユア ソング!', 'Select your song!'),
    ('nice_choice', 'ナイス チョイス!', 'Nice choice!'),
    ('so_cool', 'ワオ! ソー クール!', 'Wow! So cool!'),
    ('favorite', 'アイ ラブ イット!', 'I love it!'),
    ('options', 'オプション セッティング!', 'Option setting!'),
    ('ranking', 'ランキング チェック!', 'Ranking check!'),
    ('how_to', 'ハウ トゥ プレイ!', 'How to play!'),
    ('easy', 'イージー! リラックス してね!', 'Easy! Relax, okay?'),
    ('normal', 'ノーマル! ファイト!', 'Normal! Fight!'),
    ('hard', 'ハード! ユー アー ソー ストロング!', 'Hard! You are so strong!'),
    ('lunatic', 'ルナティック! オーマイガー!', 'Lunatic! Oh my gah!'),
    ('are_you_ready', 'アー ユー レディ?', 'Are you ready?'),
    ('lets_go', 'レッツ ゴー!', "Let's go!"),
    ('here_we_go', 'ヒア ウィー ゴー!', 'Here we go!'),
    ('ganbatte', 'ガンバッテ!', 'Do your best!'),
    ('combo_50', 'ナイス コンボ!', 'Nice combo!'),
    ('combo_100', 'グレイト! ハンドレッド コンボ!', 'Great! Hundred combo!'),
    ('combo_200', 'アメイジング!', 'Amazing!'),
    ('combo_300', 'ファンタスティック!', 'Fantastic!'),
    ('combo_400', 'アンビリーバブル!', 'Unbelievable!'),
    ('combo_500', 'オン ファイア!', 'On fire!'),
    ('combo_600', 'ワンダフル!', 'Wonderful!'),
    ('combo_700', 'スゴイ スゴーイ!', 'Sugoi sugoi!'),
    ('combo_800', 'スーパー スター!', 'Super star!'),
    ('combo_900', 'ノー ストップ!', 'No stop!'),
    ('combo_1000', 'レジェンド!', 'Legend!'),
    ('keep_it_up', 'キープ イット アップ!', 'Keep it up!'),
    ('you_can_do_it', 'ユー キャン ドゥー イット!', 'You can do it!'),
    ('burst_ready', 'マックス バースト レディ! プレス スペース!', 'MAX Burst ready! Press space!'),
    ('burst', 'リズマックス バースト!', 'RhythMAX Burst!'),
    ('just_burst', 'ジャスト タイミング!', 'Just timing!'),
    ('dont_give_up', 'ドント ギブ アップ!', "Don't give up!"),
    ('stage_clear', 'ステージ クリア!', 'Stage clear!'),
    ('full_combo', 'フル コンボ! パーフェクト!', 'Full combo! Perfect!'),
    ('all_perfect', 'オール パーフェクト! ユー アー ナンバー ワン!', 'All perfect! You are number one!'),
    ('stage_failed', 'ステージ フェイルド。 ドンマイ! トライ アゲイン!', "Stage failed. Don't mind! Try again!"),
    ('new_record', 'ニュー レコード!', 'New record!'),
    ('rank_sss', 'トリプル エス!', 'Triple S!'),
    ('rank_ss', 'ダブル エス!', 'Double S!'),
    ('rank_s', 'エス ランク!', 'S rank!'),
    ('rank_a', 'エー ランク!', 'A rank!'),
    ('rank_b', 'グッド! ビー ランク!', 'Good! B rank!'),
    ('rank_c', 'シー ランク!', 'C rank!'),
    ('rank_d', 'ディー ランク!', 'D rank!'),
    ('thank_you', 'サンキュー フォー プレイング!', 'Thank you for playing!'),
    ('yatta', 'ヤッター!', 'Yay!'),
    ('pause', 'ポーズ!', 'Pause!'),
    ('tap_to_the_beat', 'タップ トゥ ザ ビート!', 'Tap to the beat!'),
    ('see_you', 'シー ユー ネクスト タイム! バイバーイ!', 'See you next time! Bye-bye!'),
]

LETTERS = {'S': 'エス', 'A': 'エー', 'B': 'ビー', 'C': 'シー', 'D': 'ディー', 'V': 'ビー'}


def norm_kana(s):
    s = jaconv.hira2kata(s)
    s = ''.join(LETTERS.get(ch.upper(), ch) for ch in s)
    return re.sub(r'[\s!?！？。、・…ー〜~,.]', '', s)

def similarity(a, b):
    return difflib.SequenceMatcher(None, norm_kana(a), norm_kana(b)).ratio()

def ir(sr, decay=0.38, seed=1):
    rng = np.random.default_rng(seed)
    n = int(sr * decay * 3)
    t = np.arange(n) / sr
    x = rng.standard_normal(n) * np.exp(-t / decay * 3.0)
    # darken the tail (simple one-pole low-pass)
    y = np.zeros_like(x)
    a = 0.6
    for i in range(1, n):
        y[i] = a * y[i - 1] + (1 - a) * x[i]
    y[:int(sr * 0.012)] = 0  # pre-delay
    return (y / np.sqrt((y ** 2).sum())).astype(np.float32)

def process(y, sr):
    # trim silence
    yt, idx = librosa.effects.trim(y, top_db=60, frame_length=512, hop_length=128)
    a = max(0, idx[0] - int(sr * 0.04))
    y = y[a:idx[1]]
    # gentle high-pass (remove rumble) via first-order filter
    hp = np.zeros_like(y); a = 0.985
    for i in range(1, len(y)):
        hp[i] = a * (hp[i - 1] + y[i] - y[i - 1])
    y = hp
    # loudness normalise (RMS of voiced part) then soft-limit
    rms = np.sqrt(np.mean(y[np.abs(y) > 0.02] ** 2)) if np.any(np.abs(y) > 0.02) else 1e-3
    y = y * (0.16 / rms)
    # reverb: short arcade hall, low wet
    r = np.convolve(y, ir(sr), mode='full')[:len(y) + int(sr * 0.5)]
    out = np.zeros(len(r), np.float32)
    out[:len(y)] += y
    out += r * 0.13
    out = np.tanh(out * 1.15) / np.tanh(1.15)
    peak = np.abs(out).max()
    if peak > 0.89:
        out *= 0.89 / peak
    # fades
    fi, fo = int(sr * 0.006), int(sr * 0.08)
    out[:fi] *= np.linspace(0, 1, fi)
    out[-fo:] *= np.linspace(1, 0, fo)
    return out

if __name__ == '__main__':
    outdir = sys.argv[1]
    import os
    os.makedirs(outdir, exist_ok=True)
    report = []
    manifest = []
    for vid, text, eng in LINES:
        best = None
        for voice, speed in (('jf_tebukuro', 1.0), ('jf_tebukuro', 0.92), ('jf_tebukuro', 1.08)):
            y, sr, ph = tts(text, voice, speed)
            got = asr(y, sr)
            sim = similarity(text, got)
            cand = (sim, voice, speed, y, sr, got)
            if best is None or sim > best[0] + 1e-9:
                best = cand
            if sim >= 0.85 and voice == 'jf_tebukuro':
                break
        sim, voice, speed, y, sr, got = best
        y2 = process(y, sr)
        y2 = librosa.resample(y2, orig_sr=sr, target_sr=44100)
        wav = f'/tmp/{vid}.wav'
        sf.write(wav, y2, 44100)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-ac', '1', '-ar', '44100', '-c:a', 'libmp3lame',
                        '-b:a', '128k', f'{outdir}/{vid}.mp3'], check=True)
        got2 = asr(y2.astype(np.float32), 44100)
        f0 = f0_median(y.astype(np.float32), sr)
        report.append((vid, text, got, round(sim, 2), voice, speed, round(len(y2) / 44100, 2), int(f0), got2))
        manifest.append(dict(id=vid, file=f'{vid}.mp3', text=text, en=eng, dur=round(len(y2) / 44100, 2)))
        print(f'{vid:16s} sim={sim:4.2f} {voice}@{speed} dur={len(y2)/44100:4.2f}s f0={f0:4.0f}  "{text}" -> ASR "{got}" | after FX "{got2}"', flush=True)
    json.dump(manifest, open(f'{outdir}/lines.json', 'w'), ensure_ascii=False, indent=1)
