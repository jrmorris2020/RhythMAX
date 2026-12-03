"""Kokoro TTS (Japanese voices speaking katakana 'Engrish') + ASR verification helpers."""
import numpy as np, soundfile as sf, librosa
_k = None
_g = None
_asr = None
KOKORO = '/home/claude/dl/kokoro/kokoro-v1.0.onnx'
VOICES = '/home/claude/dl/kokoro/voices-v1.0.bin'
ASR_DIR = '/home/claude/dl/asr/sherpa-onnx-zipformer-ja-reazonspeech-2024-08-01/'

def tts(text, voice='jf_alpha', speed=1.0):
    global _k, _g
    if _k is None:
        from kokoro_onnx import Kokoro
        from misaki import ja
        _k = Kokoro(KOKORO, VOICES)
        _g = ja.JAG2P()
    ph = _g(text)
    if isinstance(ph, tuple):
        ph = ph[0]
    samples, sr = _k.create(ph, voice=voice, speed=speed, lang='ja', is_phonemes=True)
    return np.asarray(samples, np.float32), sr, ph

def asr(samples, sr):
    global _asr
    import sherpa_onnx
    if _asr is None:
        _asr = sherpa_onnx.OfflineRecognizer.from_transducer(
            encoder=ASR_DIR + 'encoder-epoch-99-avg-1.int8.onnx', decoder=ASR_DIR + 'decoder-epoch-99-avg-1.onnx',
            joiner=ASR_DIR + 'joiner-epoch-99-avg-1.int8.onnx', tokens=ASR_DIR + 'tokens.txt',
            num_threads=2, sample_rate=16000, feature_dim=80, decoding_method='greedy_search')
    y = librosa.resample(samples, orig_sr=sr, target_sr=16000) if sr != 16000 else samples
    y = np.concatenate([np.zeros(9600, np.float32), y, np.zeros(6400, np.float32)])
    s = _asr.create_stream()
    s.accept_waveform(16000, y)
    _asr.decode_stream(s)
    return s.result.text

def f0_median(samples, sr):
    f0, vf, vp = librosa.pyin(samples, fmin=120, fmax=900, sr=sr, frame_length=1024)
    f0 = f0[~np.isnan(f0)]
    return float(np.median(f0)) if len(f0) else 0.0
