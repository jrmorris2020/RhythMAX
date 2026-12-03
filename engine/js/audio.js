'use strict';
/* RhythMAX — audio: music element (preview/game), song clock, synthesized SFX, announcer voice. */
(function (RX) {
  const A = (RX.audio = {});

  // ------------------------------------------------------------------ music element
  A.init = function () {
    A.el = new Audio();
    A.el.preload = 'auto';
    A.src = null;
    A.vol = 0;
    A.target = 0;
    A.rate = 0;
    A.mode = 'idle';
    A.pv = null;
    A.onFadeOut = null;
  };
  A.musicVol = () => RX.settings.volMusic / 10;
  A.setSrc = function (src) {
    if (A.src === src) return;
    A.src = src;
    A.el.src = src;
    A.el.load();
  };
  A.seek = function (t) {
    const el = A.el;
    if (el.readyState >= 1) {
      try { el.currentTime = t; } catch (e) { /* ignore */ }
    } else {
      el.addEventListener('loadedmetadata', function f() { try { el.currentTime = t; } catch (e) { /* ignore */ } }, { once: true });
    }
  };
  A.play = function () {
    const p = A.el.play();
    if (p && p.catch) p.catch((e) => RX.warn('music play blocked:', e && e.name));
  };
  A.fadeTo = function (v, dur, then) {
    A.target = v;
    A.rate = dur > 0 ? Math.abs(v - A.vol) / dur : 999;
    A.onFadeOut = then || null;
  };
  // looped preview of a song (e.g. the chorus) with fade in/out
  A.preview = function (song, gain) {
    const src = song.base + song.audio;
    A.mode = 'preview';
    A.pv = { start: song.preview.start, len: song.preview.length, gain: gain == null ? 1 : gain, song: song.id };
    const same = A.src === src;
    A.setSrc(src);
    A.vol = 0;
    A.el.volume = 0;
    A.seek(A.pv.start);
    if (!same || A.el.paused) A.play();
    A.fadeTo(A.musicVol() * A.pv.gain, 0.6);
  };
  A.stopMusic = function (fade) {
    if (fade) {
      A.fadeTo(0, fade, () => { A.el.pause(); A.mode = 'idle'; });
    } else {
      A.el.pause();
      A.vol = 0;
      A.target = 0;
      A.el.volume = 0;
      A.mode = 'idle';
    }
  };
  A.update = function (dt) {
    A.updateVoice();
    if (A.vol !== A.target) {
      const step = A.rate * dt;
      if (Math.abs(A.target - A.vol) <= step) {
        A.vol = A.target;
        const f = A.onFadeOut;
        A.onFadeOut = null;
        if (f) f();
      } else A.vol += A.vol < A.target ? step : -step;
      A.el.volume = RX.clamp(A.vol, 0, 1);
    }
    if (A.mode === 'preview' && A.pv && !A.el.paused) {
      const t = A.el.currentTime;
      const end = A.pv.start + A.pv.len;
      if (t > end - 0.9 && A.target > 0 && !A.onFadeOut) {
        A.fadeTo(0, 0.85, () => {
          if (A.mode !== 'preview') return;
          A.seek(A.pv.start);
          A.fadeTo(A.musicVol() * A.pv.gain, 0.6);
        });
      }
      if (t < A.pv.start - 1 || t > end + 2) A.seek(A.pv.start);
    }
  };

  // ------------------------------------------------------------------ song clock for gameplay
  // Smoothed model of the audio element's playback position, extrapolated with performance.now().
  class SongClock {
    constructor(el) {
      this.el = el;
      this.state = 'stopped';
      this.base = 0;
      this.basePerf = 0;
      this.lastCt = -1;
      this.songStart = 0;
      this.startAt = 0;
      this.playPerf = 0;
    }
    model(p) {
      if (this.state === 'paused' || this.state === 'stopped') return this.base;
      return this.base + (p - this.basePerf) / 1000;
    }
    startLeadIn(leadIn, startAt) {
      this.songStart = startAt || 0;   // where the audio itself begins
      this.startAt = this.songStart;   // position the element was last seeked to
      this.state = 'lead';
      this.base = this.songStart - leadIn;
      this.basePerf = performance.now();
      this.lastCt = -1;
      this.el.pause();
      A.seek(this.songStart);
    }
    update(p) {
      if (this.state === 'lead') {
        if (this.model(p) >= this.startAt - 0.004) {
          this.state = 'starting';
          this.playPerf = p;
          A.vol = A.target = A.musicVol();
          this.el.volume = A.vol;
          A.play();
        }
        return;
      }
      if (this.state === 'starting' || this.state === 'playing') {
        const el = this.el;
        if (el.paused) return;
        const ct = el.currentTime;
        if (ct !== this.lastCt && ct > this.startAt) {
          this.lastCt = ct;
          const err = ct - this.model(p);
          if (this.state === 'starting') this.state = 'playing';
          if (Math.abs(err) > 0.1) {
            this.base = ct;
            this.basePerf = p;
          } else this.base += err * (p - this.playPerf < 1200 ? 0.3 : 0.1);  // converge fast right after (re)start, then gently
        }
      }
    }
    time(p) { return this.model(p == null ? performance.now() : p); }
    pause() {
      const p = performance.now();
      this.base = this.model(p);
      this.basePerf = p;
      this.state = 'paused';
      this.el.pause();
    }
    resume() {
      this.basePerf = performance.now();
      this.lastCt = -1;
      if (this.base < this.songStart) {
        // paused during the lead-in: keep counting down, the audio starts at songStart as before
        this.startAt = this.songStart;
        this.state = 'lead';
        A.seek(this.songStart);
        return;
      }
      this.startAt = this.base;
      A.seek(this.base);
      this.state = 'starting';
      this.playPerf = this.basePerf;
      A.vol = A.target = A.musicVol();
      this.el.volume = A.vol;
      A.play();
    }
    stop() { this.state = 'stopped'; this.el.pause(); }
  }
  A.SongClock = SongClock;

  // ------------------------------------------------------------------ Web Audio SFX synth
  A.ctx = null;
  A.unlock = function () {
    try {
      if (!A.ctx) {
        const AC = window.AudioContext || window.webkitAudioContext;
        if (!AC) return;
        A.ctx = new AC({ latencyHint: 'interactive' });
        A.sfxBus = A.ctx.createGain();
        const comp = A.ctx.createDynamicsCompressor();
        comp.threshold.value = -10;
        comp.ratio.value = 4;
        A.sfxBus.connect(comp);
        comp.connect(A.ctx.destination);
        const len = A.ctx.sampleRate;
        A.noiseBuf = A.ctx.createBuffer(1, len, A.ctx.sampleRate);
        const d = A.noiseBuf.getChannelData(0);
        for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
      }
      if (A.ctx.state === 'suspended') A.ctx.resume();
    } catch (e) { RX.warn('audio unlock failed', e); }
  };
  function sfxVol() { return RX.settings.volSfx / 10; }
  function tone(t, f0, f1, dur, type, vol, attack) {
    const c = A.ctx;
    const o = c.createOscillator();
    const g = c.createGain();
    o.type = type || 'square';
    o.frequency.setValueAtTime(f0, t);
    if (f1 && f1 !== f0) o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t + dur);
    const a = attack || 0.004;
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(Math.max(0.0002, vol * sfxVol()), t + a);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g);
    g.connect(A.sfxBus);
    o.start(t);
    o.stop(t + dur + 0.02);
  }
  function noise(t, dur, vol, ftype, f0, f1, q) {
    const c = A.ctx;
    const s = c.createBufferSource();
    s.buffer = A.noiseBuf;
    const flt = c.createBiquadFilter();
    flt.type = ftype || 'bandpass';
    flt.frequency.setValueAtTime(f0 || 2000, t);
    if (f1) flt.frequency.exponentialRampToValueAtTime(f1, t + dur);
    flt.Q.value = q || 1;
    const g = c.createGain();
    g.gain.setValueAtTime(Math.max(0.0002, vol * sfxVol()), t);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    s.connect(flt);
    flt.connect(g);
    g.connect(A.sfxBus);
    s.start(t, Math.random() * 0.5);
    s.stop(t + dur + 0.02);
  }
  A.sfx = function (name, when) {
    if (!A.ctx || A.ctx.state !== 'running') return;
    const t = when || A.ctx.currentTime + 0.002;
    switch (name) {
      case 'move': tone(t, 1320, 1560, 0.045, 'square', 0.07); break;
      case 'tick': tone(t, 2200, 2200, 0.02, 'triangle', 0.05); break;
      case 'ok': tone(t, 880, 880, 0.06, 'square', 0.08); tone(t + 0.055, 1320, 1320, 0.1, 'square', 0.08); noise(t, 0.03, 0.12, 'highpass', 4000); break;
      case 'back': tone(t, 700, 350, 0.11, 'square', 0.07); break;
      case 'deny': tone(t, 150, 120, 0.16, 'sawtooth', 0.12); break;
      case 'diff': tone(t, 990, 1480, 0.07, 'triangle', 0.1); break;
      case 'fav': tone(t, 1568, 1568, 0.08, 'sine', 0.1); tone(t + 0.07, 2093, 2093, 0.12, 'sine', 0.1); break;
      case 'shutter': noise(t, 0.014, 0.35, 'highpass', 3000); noise(t + 0.055, 0.02, 0.28, 'highpass', 2500); break;
      case 'start':
        tone(t, 220, 1760, 0.38, 'sawtooth', 0.07, 0.02);
        noise(t, 0.4, 0.16, 'bandpass', 600, 6000, 2);
        tone(t + 0.36, 1760, 1760, 0.25, 'square', 0.06);
        break;
      case 'ready': tone(t, 1046, 1046, 0.35, 'sine', 0.12); tone(t, 1568, 1568, 0.45, 'sine', 0.08); break;
      case 'clap': noise(t, 0.035, 0.45, 'bandpass', 1900, 0, 1.4); break;
      case 'burst':
        tone(t, 110, 55, 0.7, 'sawtooth', 0.14, 0.01);
        [523, 659, 784, 1046, 1318].forEach((f, i) => tone(t + i * 0.035, f, f, 0.12, 'square', 0.06));
        noise(t, 0.55, 0.2, 'bandpass', 8000, 500, 1.5);
        break;
      case 'denyburst': tone(t, 220, 180, 0.1, 'square', 0.06); break;
      case 'combo': [1046, 1318, 1568].forEach((f, i) => tone(t + i * 0.04, f, f, 0.09, 'triangle', 0.07)); break;
      case 'fail':
        tone(t, 440, 55, 1.2, 'sawtooth', 0.12, 0.01);
        noise(t, 1.0, 0.15, 'lowpass', 3000, 200, 1);
        break;
      case 'clear': [523, 659, 784, 1046].forEach((f, i) => tone(t + i * 0.07, f, f, 0.22, 'square', 0.07)); break;
      case 'grade': tone(t, 140, 40, 0.55, 'sine', 0.35, 0.002); noise(t, 0.3, 0.25, 'lowpass', 1200, 200, 0.8); break;
      case 'count': tone(t, 1800, 1800, 0.015, 'square', 0.035); break;
      case 'metro': tone(t, 1760, 1760, 0.03, 'square', 0.16); break;
      case 'metro1': tone(t, 2637, 2637, 0.04, 'square', 0.18); break;
      default: break;
    }
  };

  // ------------------------------------------------------------------ announcer voice
  A.voices = {};
  A.cur = null;
  A.curPri = 0;
  A.loadVoices = function (manifest, base) {
    (manifest || []).forEach((l) => {
      const el = new Audio();
      el.preload = 'auto';
      el.src = base + l.file;
      A.voices[l.id] = { el, text: l.text, en: l.en, dur: l.dur };
    });
  };
  A.say = function (id, pri) {
    pri = pri || 1;
    if (!RX.settings.voice) return false;
    const v = A.voices[id];
    if (!v) return false;
    const cur = A.cur;
    if (cur && !cur.paused && !cur.ended && A.curPri > pri) return false;
    if (cur && cur !== v.el) { try { cur.pause(); } catch (e) { /* ignore */ } }
    try { v.el.currentTime = 0; } catch (e) { /* ignore */ }
    v.el.volume = RX.clamp(RX.settings.volVoice / 10, 0, 1);
    const p = v.el.play();
    if (p && p.catch) p.catch(() => {});
    A.cur = v.el;
    A.curPri = pri;
    A.queued = null;
    return true;
  };
  A.voicePlaying = () => !!(A.cur && !A.cur.paused && !A.cur.ended);
  // speak after the current line finishes (only the latest request is kept; dropped if it waits too long)
  A.queued = null;
  A.sayNext = function (id, pri) {
    if (!A.voicePlaying()) return A.say(id, pri);
    A.queued = { id, pri: pri || 1, until: performance.now() + 3500 };
    return true;
  };
  A.clearVoiceQueue = () => { A.queued = null; };
  A.updateVoice = function () {
    const q = A.queued;
    if (!q) return;
    if (performance.now() > q.until) { A.queued = null; return; }
    // the clip's own tail is reverb; start the next line slightly before it fully ends
    const cur = A.cur;
    const nearlyDone = !cur || cur.paused || cur.ended || (cur.duration && cur.duration - cur.currentTime < 0.35);
    if (nearlyDone) { A.queued = null; A.say(q.id, Math.max(q.pri, A.curPri)); }
  };
})(window.RX);
