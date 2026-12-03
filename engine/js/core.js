'use strict';
/* RhythMAX — core: namespace, constants, helpers, settings, storage. */
window.RX = window.RX || {};
(function (RX) {
  RX.VERSION = '1.1.0';
  RX.W = 360;
  RX.H = 640;
  RX.LANES = 8;
  RX.LANE_KEYS = ['A', 'S', 'D', 'F', 'J', 'K', 'L', ';'];
  RX.LANE_CODES = ['KeyA', 'KeyS', 'KeyD', 'KeyF', 'KeyJ', 'KeyK', 'KeyL', 'Semicolon'];
  RX.LANE_DIR = [0, 1, 2, 3, 0, 1, 2, 3];          // 0 left, 1 down, 2 up, 3 right
  RX.DIFFS = ['easy', 'normal', 'hard', 'lunatic'];
  RX.DIFF_NAMES = { easy: 'EASY', normal: 'NORMAL', hard: 'HARD', lunatic: 'LUNATIC' };
  RX.DIFF_COLORS = { easy: '#46ff9a', normal: '#2aa8ff', hard: '#ff9a2a', lunatic: '#ff2bd6' };

  RX.clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
  RX.lerp = (a, b, t) => a + (b - a) * t;
  RX.ease = {
    out: (t) => 1 - Math.pow(1 - RX.clamp(t, 0, 1), 3),
    in: (t) => Math.pow(RX.clamp(t, 0, 1), 3),
    inOut: (t) => { t = RX.clamp(t, 0, 1); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; },
    back: (t) => { t = RX.clamp(t, 0, 1); const c = 1.70158; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); },
    elastic: (t) => { t = RX.clamp(t, 0, 1); if (t === 0 || t === 1) return t; return Math.pow(2, -10 * t) * Math.sin((t * 10 - 0.75) * (2 * Math.PI / 3)) + 1; },
  };
  RX.now = () => performance.now();
  RX.fmtInt = (n) => Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  RX.pad = (n, w, c) => { let s = String(n); while (s.length < w) s = (c || '0') + s; return s; };
  RX.hash = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; };
  RX.rng = (seed) => { let s = seed >>> 0 || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; };
  RX.dateStr = (d) => { d = d || new Date(); return d.getFullYear() + '-' + RX.pad(d.getMonth() + 1, 2) + '-' + RX.pad(d.getDate(), 2) + ' ' + RX.pad(d.getHours(), 2) + ':' + RX.pad(d.getMinutes(), 2); };

  // ------------------------------------------------------------------ storage (localStorage, failure tolerant)
  RX.store = {
    get(key, def) {
      try { const v = window.localStorage.getItem(key); return v == null ? def : JSON.parse(v); } catch (e) { return def; }
    },
    set(key, val) {
      try { window.localStorage.setItem(key, JSON.stringify(val)); return true; } catch (e) { return false; }
    },
  };

  // ------------------------------------------------------------------ settings
  RX.DEFAULTS = {
    speed: 3.0,        // note speed multiplier (1.0 = 150 px/s on the 640 px field)
    offset: 0,         // ms; positive = notes later (compensates audio latency)
    bga: 45,           // background video brightness %
    judge: 1,          // 0 easy, 1 normal, 2 hard
    fail: 1,           // stage break on/off
    cover: 0,          // 0 off, 1 sudden 25, 2 sudden 40, 3 hidden 25
    clap: 0,           // assist clap
    fastslow: 1,       // FAST/SLOW indicator
    volMusic: 8, volVoice: 8, volSfx: 7,
    voice: 1,          // announcer on/off
    noteMod: 0,        // 0 off, 1 mirror, 2 random
    auto: 0,           // autoplay (per session; not persisted as on)
    flashes: 1,        // full-screen flash effects on/off (photosensitivity)
    scoreFiles: 1,     // write scores/*.txt when a folder/server is available
    bloom: 2,          // glow layers: 2 high, 1 low, 0 off (lower on slow computers)
  };
  const saved = RX.store.get('rhythmax.settings.v1', {});
  RX.settings = Object.assign({}, RX.DEFAULTS, saved || {});
  RX.settings.auto = 0;
  RX.saveSettings = () => { const s = Object.assign({}, RX.settings); s.auto = 0; RX.store.set('rhythmax.settings.v1', s); };
  RX.favorites = new Set(RX.store.get('rhythmax.favorites.v1', []) || []);
  RX.saveFavorites = () => RX.store.set('rhythmax.favorites.v1', Array.from(RX.favorites));
  RX.ui = Object.assign({ channel: 0, song: null, diff: 'normal', sort: 0, mode: 0 }, RX.store.get('rhythmax.ui.v1', {}) || {});
  RX.saveUI = () => RX.store.set('rhythmax.ui.v1', RX.ui);

  // judgement windows (seconds) at "normal"; scaled by judge setting
  RX.WINDOWS = { perfect: 0.042, great: 0.084, good: 0.126, bad: 0.168 };
  RX.judgeScale = () => [1.25, 1.0, 0.8][RX.settings.judge] || 1.0;

  RX.log = (...a) => { try { console.log('[RhythMAX]', ...a); } catch (e) { /* ignore */ } };
  RX.warn = (...a) => { try { console.warn('[RhythMAX]', ...a); } catch (e) { /* ignore */ } };
})(window.RX);
