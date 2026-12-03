'use strict';
/* RhythMAX — background video, screen manager, transitions, main loop, boot. */
(function (RX) {
  const G = RX.gfx, A = RX.audio;
  const W = RX.W, H = RX.H;

  // ------------------------------------------------------------------ background video (MV)
  // The MV is muted and follows the music: the frame on screen should be the one whose timestamp is the
  // song time. Every frame the video's playbackRate is steered (continuous, proportional, +-10%); only big
  // jumps (start, resume, a stalled decoder) are fixed with a seek. The error is measured on the frames the
  // browser actually presents (requestVideoFrameCallback gives each frame's media time and the moment it
  // reaches the screen); browsers without it fall back to video.currentTime.
  const B = (RX.bga = { src: null, op: 0, target: 0, rate: 0, ok: false,
    fn: null, err: 0, errN: 0, errAt: 0, lastSeek: -1e9, rvfc: false });
  function onFrame(now, md) {
    const v = G.video;
    try {
      if (B.fn && !v.paused && !v.seeking) {
        const e = md.mediaTime - B.fn(md.expectedDisplayTime);
        if (isFinite(e)) {
          B.err = B.errN ? B.err + (e - B.err) * 0.25 : e;
          B.errN++;
          B.errAt = now;
        }
      }
    } catch (er) { /* ignore */ }
    v.requestVideoFrameCallback(onFrame);
  }
  B.init = function () {
    const v = G.video;
    if (typeof v.requestVideoFrameCallback === 'function') { B.rvfc = true; v.requestVideoFrameCallback(onFrame); }
  };
  B.set = function (src) {
    const v = G.video;
    if (B.src !== src) {
      B.src = src;
      B.ok = false;
      B.errN = 0;
      v.src = src;
      v.load();
    }
    v.style.display = '';
  };
  B.hide = function () { B.fn = null; G.video.pause(); G.video.style.display = 'none'; };
  B.play = function () { const p = G.video.play(); if (p && p.catch) p.catch(() => {}); };
  B.pause = function () { B.fn = null; B.errN = 0; G.video.pause(); };
  B.seek = function (t) {
    const v = G.video;
    B.errN = 0;
    if (v.readyState >= 1) { try { v.currentTime = Math.max(0, t); } catch (e) { /* ignore */ } } else v.addEventListener('loadedmetadata', () => { try { v.currentTime = Math.max(0, t); } catch (e) { /* ignore */ } }, { once: true });
  };
  B.pauseAt = function (t) { B.pause(); B.seek(t); };
  /* t: where the video should be now; fn(perf): where it should be at performance time perf */
  B.sync = function (t, fn) {
    const v = G.video;
    B.fn = fn || null;
    if (!B.src || v.readyState < 2) return;
    const now = performance.now();
    if (v.paused) {
      if (Math.abs(v.currentTime - t) > 0.05) { try { v.currentTime = Math.max(0, t); } catch (e) { /* ignore */ } B.lastSeek = now; }
      B.errN = 0;
      B.play();
      return;
    }
    if (v.seeking) return;
    // + = video ahead of the music, - = behind
    const fresh = B.rvfc && B.errN >= 3 && now - B.errAt < 250;
    const e = fresh ? B.err : v.currentTime - t;
    if (Math.abs(e) > 0.25 && now - B.lastSeek > 1500) {
      // big jump: seek slightly ahead to cover the decoder's start-up time, the rate control does the rest
      try { v.currentTime = Math.max(0, t + 0.04); } catch (er) { /* ignore */ }
      B.lastSeek = now;
      B.errN = 0;
      if (v.playbackRate !== 1) v.playbackRate = 1;
      return;
    }
    const r = Math.round(RX.clamp(1 - e * 2.0, 0.9, 1.1) * 200) / 200;
    if (v.playbackRate !== r) v.playbackRate = r;
  };
  B.opacity = function (o) { B.op = B.target = o; G.video.style.opacity = o; };
  B.fadeTo = function (o, dur) { B.target = o; B.rate = dur > 0 ? Math.abs(o - B.op) / dur : 999; };
  B.fadeOut = function (dur) { B.fadeTo(0, dur); };
  B.update = function (dt) {
    if (B.op !== B.target) {
      const s = B.rate * dt;
      B.op = Math.abs(B.target - B.op) <= s ? B.target : B.op + (B.op < B.target ? s : -s);
      G.video.style.opacity = B.op;
    }
  };
  // menus: show a song's MV synced to the music preview
  B.menu = function (song, opacity) {
    if (song && song.mv) {
      B.set(song.base + song.mv);
      B.fadeTo(opacity, 0.5);
    } else B.fadeTo(0, 0.3);
  };

  // ------------------------------------------------------------------ transitions
  const T = { kind: null, phase: null, t: 0, dur: 0.28, next: null };
  function drawIris(frac, ang) {
    // frac 1 open .. 0 closed (hexagonal camera aperture, as in the MV)
    if (frac >= 1) return;
    const c = G.c;
    const R = 420 * Math.max(0, frac);
    const cx = W / 2, cy = H / 2;
    c.save();
    c.beginPath();
    c.rect(0, 0, W, H);
    if (R > 0.5) {
      for (let k = 0; k < 6; k++) {
        const a = ang + (k * Math.PI) / 3;
        const x = cx + R * Math.cos(a), y = cy + R * Math.sin(a);
        if (k === 0) c.moveTo(x, y); else c.lineTo(x, y);
      }
      c.closePath();
    }
    c.fillStyle = '#0b0a12';
    c.fill('evenodd');
    c.restore();
    // the bloom layer sits above the main canvas: erase it where the shutter covers the screen
    const e = G.e;
    e.save();
    e.beginPath();
    e.rect(0, 0, W, H);
    if (R > 0.5) {
      for (let k = 0; k < 6; k++) {
        const a = ang + (k * Math.PI) / 3;
        const x = cx + R * Math.cos(a), y = cy + R * Math.sin(a);
        if (k === 0) e.moveTo(x, y); else e.lineTo(x, y);
      }
      e.closePath();
    }
    e.globalCompositeOperation = 'destination-out';
    e.fillStyle = '#000';
    e.fill('evenodd');
    e.restore();
    if (R > 0.5) {
      const pts = [];
      for (let k = 0; k < 6; k++) { const a = ang + (k * Math.PI) / 3; pts.push([cx + R * Math.cos(a), cy + R * Math.sin(a)]); }
      for (let k = 0; k < 6; k++) {
        const p = pts[k], q = pts[(k + 1) % 6];
        G.line(c, p[0], p[1], q[0], q[1], '#4a4660');
        G.line(G.e, p[0], p[1], q[0], q[1], '#19e6ff');
        const dx = q[0] - p[0], dy = q[1] - p[1], L = Math.hypot(dx, dy) || 1;
        G.line(c, p[0], p[1], p[0] - (dx / L) * 500, p[1] - (dy / L) * 500, '#25222f');
      }
    }
  }
  function drawCurtain(frac) {
    if (frac >= 1) return;
    const hh = Math.round((H / 2 + 1) * (1 - frac));
    const c = G.c;
    G.rect(c, 0, 0, W, hh, '#0b0a12');
    G.rect(c, 0, H - hh, W, hh, '#0b0a12');
    G.e.clearRect(0, 0, W, hh);
    G.e.clearRect(0, H - hh, W, hh);
    if (hh > 0 && hh < H / 2) {
      G.hline(c, 0, W, hh - 1, '#4a4660');
      G.hline(c, 0, W, H - hh, '#4a4660');
      G.hline(G.e, 0, W, hh - 1, '#19e6ff');
      G.hline(G.e, 0, W, H - hh, '#19e6ff');
    }
  }
  function drawFlash(a) {
    if (a <= 0) return;
    const c = G.c;
    c.globalAlpha = RX.clamp(a, 0, 1) * (RX.settings.flashes ? 1 : 0.35);
    G.rect(c, 0, 0, W, H, RX.settings.flashes ? '#ffffff' : '#0b0a12');
    c.globalAlpha = 1;
  }
  function drawTransition() {
    if (!T.kind) return;
    const u = RX.clamp(T.t / T.dur, 0, 1);
    const cover = T.phase === 'out' ? RX.ease.in(u) : 1 - RX.ease.out(u); // 0 = open, 1 = fully covered
    if (T.kind === 'iris') drawIris(1 - cover, cover * 1.4);
    else if (T.kind === 'curtain') drawCurtain(1 - cover);
    else if (T.kind === 'flash') drawFlash(cover);
    else {
      G.c.globalAlpha = cover;
      G.rect(G.c, 0, 0, W, H, '#05030c');
      G.c.globalAlpha = 1;
      G.dimGlow(cover);
    }
  }

  // ------------------------------------------------------------------ screen manager
  const M = (RX.main = { screen: null, screens: {}, time: 0, transitioning: false });
  M.register = (name, factory) => { M.screens[name] = factory; };
  M.go = function (name, params, kind) {
    if (T.kind && M.transitioning) return;
    const doSwitch = () => {
      const prev = M.screen;
      if (prev && prev.exit) prev.exit();
      const s = M.screens[name](params || {}, prev);
      s.name = name;
      M.screen = s;
      if (s.enter) s.enter();
    };
    if (!kind || !M.screen) { doSwitch(); return; }
    M.transitioning = true;
    T.kind = kind;
    T.phase = 'out';
    T.t = 0;
    T.dur = kind === 'flash' ? 0.12 : 0.26;
    T.next = doSwitch;
    if (kind === 'iris' || kind === 'curtain') A.sfx('shutter');
  };
  M.key = function (ev) {
    if (M.transitioning) {
      // gameplay must still see key-ups (holds) during transitions out of the game
      if (ev.type === 'up' && M.screen && M.screen.key) M.screen.key(ev);
      return;
    }
    if (M.screen && M.screen.key) M.screen.key(ev);
  };
  M.blur = function () { if (M.screen && M.screen.blur) M.screen.blur(); };

  let last = 0;
  // one-time automatic step down of the bloom quality if the computer cannot keep up (menus, first seconds)
  const perf = { samples: [], done: false };
  function watchPerf(ms) {
    if (perf.done || document.visibilityState !== 'visible' || ms > 250) return;
    if (!M.screen || M.screen.name === 'boot' || M.screen.name === 'game') return;
    perf.samples.push(ms);
    if (perf.samples.length < 180) return;
    perf.done = true;
    const L = perf.samples.slice().sort((a, b) => a - b);
    const med = L[L.length >> 1];
    if (med > 24 && RX.settings.bloom === 2) {
      RX.settings.bloom = 1;
      G.applyBloom();
      RX.log('slow frames (' + med.toFixed(1) + ' ms): bloom set to LOW');
    }
  }
  function frame() {
    requestAnimationFrame(frame);
    const now = performance.now();
    if (last) watchPerf(now - last);
    const dt = last ? Math.min(0.1, (now - last) / 1000) : 1 / 60;
    last = now;
    M.time += dt;
    try {
      A.update(dt);
      B.update(dt);
      if (T.kind) {
        T.t += dt;
        if (T.t >= T.dur) {
          if (T.phase === 'out') { T.phase = 'in'; T.t = 0; T.dur = T.kind === 'flash' ? 0.35 : 0.32; if (T.next) T.next(); T.next = null; }
          else { T.kind = null; T.phase = null; M.transitioning = false; }
        }
      }
      if (M.screen && M.screen.update) M.screen.update(dt, now);
      G.begin();
      if (M.screen && M.screen.render) M.screen.render(now);
      drawTransition();
      G.end();
    } catch (e) {
      RX.warn('frame error', e);
      if (!M.errShown) { M.errShown = true; showFatal('Something went wrong: ' + (e && e.message) + '\nCheck the browser console for details.'); }
    }
  }
  function showFatal(msg) {
    const d = document.getElementById('fatal');
    d.textContent = msg;
    d.hidden = false;
  }
  RX.showFatal = showFatal;

  // ------------------------------------------------------------------ boot
  M.boot = async function () {
    G.init();
    B.init();
    A.init();
    RX.input.init();
    M.loading = { p: 0, done: false, errors: [] };
    M.go('boot', {});
    requestAnimationFrame(frame);
    const tasks = [
      G.loadImage('notes', 'engine/img/notes.png'),
      G.loadImage('burst', 'engine/img/burst.png'),
      G.loadImage('logo', 'engine/img/logo.png'),
      G.loadImage('logoGlow', 'engine/img/logo_glow.png'),
      G.loadImage('kana', 'engine/img/kana.png'),
    ];
    await RX.data.loadAll((p) => { M.loading.p = 0.2 + p * 0.6; });
    await Promise.all(tasks);
    A.loadVoices(RX.data.voiceManifest, 'voice/');
    for (const s of RX.data.songs) {
      if (s.jacket) await G.loadImage('jacket:' + s.id, s.base + s.jacket);
    }
    M.loading.p = 0.9;
    await RX.scores.restoreFolder();
    await RX.scores.detectServer();
    M.loading.p = 1;
    M.loading.errors = RX.data.errors.slice();
    if (!G.img.notes) M.loading.errors.push('engine/img/notes.png missing');
    M.loading.done = true;
  };
  window.addEventListener('DOMContentLoaded', () => {
    try {
      M.boot().catch((e) => { RX.warn(e); showFatal('RhythMAX failed to start: ' + (e && e.message)); });
    } catch (e) { showFatal('RhythMAX failed to start: ' + e.message); }
  });
})(window.RX);
