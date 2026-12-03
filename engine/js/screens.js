'use strict';
/* RhythMAX — menu screens. */
(function (RX) {
  const G = RX.gfx, A = RX.audio, M = RX.main, B = RX.bga;
  const W = RX.W, H = RX.H;
  const S = RX.settings;
  const CYAN = '#19e6ff', MAG = '#ff2bd6', GOLD = '#ffd23f', WHITE = '#ffffff', DIM = '#8a90c0', INK = '#05030c';
  const SORTS = ['TITLE', 'ARTIST', 'BPM', 'LEVEL'];

  // ------------------------------------------------------------------ shared UI
  function header(title, sub, col) {
    const c = G.c;
    col = col || CYAN;
    G.rect(c, 0, 0, W, 38, 'rgba(3,2,12,0.82)');
    G.hline(c, 0, W, 38, col);
    G.hline(G.e, 0, W, 38, col);
    G.text(c, title, 10, 8, { s: 2, color: [WHITE, col], outline: INK, glow: col, glowAlpha: 0.5 });
    if (sub) G.text(c, sub, W - 10, 16, { s: 1, color: DIM, align: 'right' });
  }
  function footer(hints) {
    const c = G.c;
    G.rect(c, 0, H - 30, W, 30, 'rgba(3,2,12,0.85)');
    G.hline(c, 0, W, H - 30, 'rgba(140,150,255,0.4)');
    if (Array.isArray(hints)) {
      G.text(c, hints[0], W / 2, H - 25, { color: '#b8c0ff', align: 'center' });
      if (hints[1]) G.text(c, hints[1], W / 2, H - 14, { color: '#7a80b0', align: 'center' });
    } else G.text(c, hints, W / 2, H - 19, { color: '#b8c0ff', align: 'center' });
  }
  function backdrop(t, strength) {
    if (!B.src || G.video.style.display === 'none' || B.op < 0.05) G.fallbackBG(t);
    G.menuOverlay(t, strength == null ? 1 : strength);
    // drifting electric scan line
    const y = Math.round((t * 90) % (H + 80)) - 40;
    G.c.globalAlpha = 0.06;
    G.rect(G.c, 0, y, W, 2, CYAN);
    G.c.globalAlpha = 1;
  }
  function jacket(song, x, y, size, alpha) {
    const im = G.img['jacket:' + song.id];
    const c = G.c;
    const a0 = c.globalAlpha;
    c.globalAlpha = a0 * (alpha == null ? 1 : alpha);
    if (im) {
      c.imageSmoothingEnabled = size < im.width;
      c.drawImage(im, Math.round(x), Math.round(y), size, size);
      c.imageSmoothingEnabled = false;
    } else {
      G.rect(c, x, y, size, size, '#140c30');
      G.text(c, song.title.slice(0, 10), x + size / 2, y + size / 2 - 3, { align: 'center', color: DIM });
    }
    c.globalAlpha = a0;
  }
  function sel(c, x, y, w, h, col, t) {
    const p = 0.5 + 0.5 * Math.sin(t * 6);
    G.frame(c, x - 2, y - 2, w + 4, h + 4, col);
    G.e.globalAlpha = 0.5 + 0.5 * p;
    G.frame(G.e, x - 2, y - 2, w + 4, h + 4, col);
    G.e.globalAlpha = 1;
  }
  function wrapText(str, maxChars) {
    const words = str.toUpperCase().split(' ');
    const lines = [];
    let cur = '';
    for (const w of words) {
      if ((cur + ' ' + w).trim().length > maxChars) { if (cur) lines.push(cur); cur = w; } else cur = (cur + ' ' + w).trim();
    }
    if (cur) lines.push(cur);
    return lines;
  }
  function channels() {
    const songs = RX.data.songs;
    const out = [{ key: 'all', name: 'ALL TUNES', desc: 'EVERY SONG', col: CYAN, songs: songs.slice() }];
    const cats = [];
    songs.forEach((s) => s.category.forEach((c) => { if (!cats.includes(c)) cats.push(c); }));
    const palette = [MAG, GOLD, '#46ff9a', '#ff7a3a', '#b45aff'];
    cats.forEach((c, i) => out.push({ key: 'cat:' + c, name: c, desc: 'CATEGORY', col: palette[i % palette.length], songs: songs.filter((s) => s.category.includes(c)) }));
    out.push({ key: 'fav', name: 'FAVORITES', desc: 'PRESS F ON A SONG TO ADD', col: '#ff6a9a', songs: songs.filter((s) => RX.favorites.has(s.id)) });
    return out;
  }
  function sortSongs(list, mode, diff) {
    const L = list.slice();
    const lv = (s) => (s.charts[diff] ? s.charts[diff].level : 99);
    if (mode === 0) L.sort((a, b) => a.title.localeCompare(b.title));
    else if (mode === 1) L.sort((a, b) => a.artist.localeCompare(b.artist) || a.title.localeCompare(b.title));
    else if (mode === 2) L.sort((a, b) => a.bpm - b.bpm || a.title.localeCompare(b.title));
    else L.sort((a, b) => lv(a) - lv(b) || a.title.localeCompare(b.title));
    return L;
  }
  // note-density graph for the song select screen
  const densityCache = {};
  function densityData(song, diff) {
    const key = song.id + '/' + diff;
    if (densityCache[key]) return densityCache[key];
    const cd = song.chartData[diff];
    const tm = song.timing;
    const times = cd.notes.map((n) => tm.timeOf(+n[0])).filter((x) => isFinite(x)).sort((a, b) => a - b);
    const end = Math.max(song.end || 0, times.length ? times[times.length - 1] + 1 : 1);
    const N = 82;
    const bins = new Array(N).fill(0);
    for (const x of times) bins[RX.clamp(Math.floor((x / end) * N), 0, N - 1)]++;
    // peak notes-per-second over a sliding 2-second window
    let peak = 0;
    for (let a = 0, b = 0; b < times.length; b++) {
      while (times[b] - times[a] > 2) a++;
      peak = Math.max(peak, (b - a + 1) / 2);
    }
    const max = Math.max(1, ...bins);
    const d = { bins, max, peak, avg: times.length / Math.max(1, end - (times[0] || 0)) };
    densityCache[key] = d;
    return d;
  }
  function density(song, diff, x, y, w, h) {
    const c = G.c;
    if (!song.chartData[diff]) return;
    const d = densityData(song, diff);
    const col = RX.DIFF_COLORS[diff];
    G.panel(c, x, y, w, h, { corner: col, glow: false });
    G.text(c, 'NOTE DENSITY', x + 10, y + 7, { color: col });
    G.text(c, 'PEAK ' + d.peak.toFixed(1) + ' NPS', x + w - 10, y + 7, { color: '#d8dcff', align: 'right' });
    const gx = x + 10, gy = y + h - 8, gh = h - 26;
    const bw = Math.floor((w - 20) / d.bins.length);
    const ox = gx + Math.floor((w - 20 - bw * d.bins.length) / 2);
    G.hline(c, gx, x + w - 11, gy, 'rgba(140,150,255,0.3)');
    d.bins.forEach((n, k) => {
      if (!n) return;
      const bh = Math.max(1, Math.round((n / d.max) * gh));
      G.rect(c, ox + k * bw, gy - bh, bw - 1, bh, col);
      G.rect(c, ox + k * bw, gy - bh, bw - 1, 1, '#ffffff');
    });
    G.e.globalAlpha = 0.35;
    d.bins.forEach((n, k) => { if (n) { const bh = Math.max(1, Math.round((n / d.max) * gh)); G.rect(G.e, ox + k * bw, gy - bh, bw - 1, bh, col); } });
    G.e.globalAlpha = 1;
  }
  function gradeColor(g) {
    return { SSS: ['#ffffff', '#ffe28a', '#ff2bd6'], SS: ['#ffffff', '#ffe28a', '#ffb02a'], S: ['#fffbe0', '#ffd23f', '#ff9a2a'],
      A: ['#ffffff', '#b8fbff', '#19d0ff'], B: ['#ffffff', '#c0ffc8', '#30e070'], C: ['#ffffff', '#e0c8ff', '#a060ff'],
      D: ['#ffffff', '#c8c8d8', '#7a7a90'], F: ['#ffd0d8', '#ff6a8a', '#c02040'] }[g] || [WHITE, DIM];
  }
  RX.ui.gradeColor = gradeColor;
  function menuMusic(song, gain) {
    if (!song) return;
    if (A.mode !== 'preview' || !A.pv || A.pv.song !== song.id) A.preview(song, gain);
    else A.fadeTo(A.musicVol() * gain, 0.4);
    B.menu(song, 0.5);
  }
  function syncMenuVideo(song) {
    if (song && song.mv && A.mode === 'preview' && !A.el.paused) {
      const off = song.mvOffset;
      B.sync(A.el.currentTime + off, (perf) => A.el.currentTime + off + (perf - performance.now()) / 1000);
    }
  }

  // ------------------------------------------------------------------ BOOT / CAUTION
  M.register('boot', () => {
    let t = 0;
    return {
      update(dt) { t += dt; },
      render() {
        const c = G.c;
        G.fallbackBG(t);
        const L = M.loading;
        if (!L.done) {
          G.text(c, 'LOADING', W / 2, 290, { s: 2, color: [WHITE, CYAN], outline: INK, align: 'center', glow: CYAN });
          G.frame(c, 60, 320, 240, 10, '#6a70b0');
          G.rect(c, 62, 322, Math.round(236 * L.p), 6, CYAN);
          G.rect(G.e, 62, 322, Math.round(236 * L.p), 6, CYAN);
          return;
        }
        G.panel(c, 24, 120, 312, 330, { corner: GOLD });
        G.text(c, 'CAUTION', W / 2, 138, { s: 3, color: ['#fffbe0', GOLD], outline: INK, align: 'center', glow: GOLD });
        const lines = ['THIS GAME CONTAINS FLASHING LIGHTS', 'AND FAST-MOVING PATTERNS.', '', 'IF FLASHES BOTHER YOU, TURN OFF',
          '"FLASH EFFECTS" IN OPTIONS.', '', 'PLAY AT A COMFORTABLE VOLUME', 'AND TAKE BREAKS. :)', '',
          'BEST IN CHROME OR EDGE.', 'PRESS F11 FOR FULL SCREEN.'];
        lines.forEach((s, i) => G.text(c, s, W / 2, 180 + i * 14, { color: i < 2 ? WHITE : '#c8ccf0', align: 'center' }));
        let y = 350;
        if (!RX.data.songs.length) { G.text(c, 'NO SONGS FOUND - SEE README.TXT', W / 2, y, { color: '#ff6a8a', align: 'center' }); y += 12; }
        for (const err of L.errors.slice(0, 4)) {
          const s = err.toUpperCase();
          G.text(c, s.length > 50 ? s.slice(0, 49) + '~' : s, W / 2, y, { color: '#ff9ab0', align: 'center' });
          y += 11;
        }
        if (Math.sin(t * 5) > -0.3) G.text(c, 'PRESS ANY KEY', W / 2, 410, { s: 2, color: [WHITE, CYAN], outline: INK, align: 'center', glow: CYAN });
        G.text(c, 'RHYTHMAX V' + RX.VERSION, W / 2, H - 20, { color: '#5a5f90', align: 'center' });
      },
      key(ev) {
        if (ev.type !== 'down' || !M.loading.done || ev.repeat) return;
        A.unlock();
        RX.scores.resumeFolderPermission();
        M.go('title', {}, 'flash');
      },
    };
  });

  // ------------------------------------------------------------------ TITLE
  M.register('title', () => {
    let t = 0, said = false;
    const song = RX.data.songs[0];
    return {
      enter() {
        if (song) { A.preview(song, 0.8); B.menu(song, 0.6); }
        A.say('rhythmax', 2);
      },
      update(dt) {
        t += dt;
        if (!said && t > 2.4) { said = true; A.say('press_start', 1); }
        syncMenuVideo(song);
      },
      render() {
        const c = G.c;
        backdrop(t, 0.75);
        // logo with glitch slices
        const lg = G.img.logo;
        if (lg) {
          const x = Math.round((W - lg.width) / 2), y = 170;
          const glitch = (t % 4.2) > 4.0;
          if (glitch) {
            for (let k = 0; k < lg.height; k += 6) {
              const off = Math.round(Math.sin(k * 3.1 + t * 50) * 4);
              c.drawImage(lg, 0, k, lg.width, 6, x + off, y + k, lg.width, 6);
            }
          } else c.drawImage(lg, x, y);
          const pulse = 0.55 + 0.45 * Math.sin(t * 2.2);
          G.e.globalAlpha = pulse;
          if (G.img.logoGlow) G.e.drawImage(G.img.logoGlow, x, y);
          G.e.globalAlpha = 1;
          if (G.img.kana) c.drawImage(G.img.kana, Math.round((W - G.img.kana.width) / 2), y + lg.height + 8);
        }
        G.text(c, '- ELECTRIC RHYTHM ACTION -', W / 2, 286, { color: '#c8ccf0', align: 'center', glow: MAG, glowAlpha: 0.4 });
        if (Math.sin(t * 4.5) > -0.2) G.text(c, 'PRESS ENTER', W / 2, 420, { s: 2, color: [WHITE, '#ffe28a', GOLD], outline: INK, align: 'center', glow: GOLD });
        G.text(c, 'A S D F  |  J K L ;', W / 2, 452, { color: '#9aa0d0', align: 'center' });
        if (song) {
          G.text(c, 'NOW PLAYING', W / 2, 520, { color: '#7a80b0', align: 'center' });
          const ttl = song.title.toUpperCase();
          G.text(c, ttl.length > 50 ? ttl.slice(0, 49) + '~' : ttl, W / 2, 532, { color: '#d8dcff', align: 'center' });
          if (song.credits) G.text(c, song.credits.toUpperCase().slice(0, 52), W / 2, 544, { color: '#7a80b0', align: 'center' });
        }
        G.text(c, 'V' + RX.VERSION, W - 8, H - 12, { color: '#4a4f80', align: 'right' });
      },
      key(ev) {
        if (ev.type !== 'down' || ev.repeat) return;
        if (ev.action === 'ok' || ev.code === 'Space') {
          A.sfx('ok');
          A.say(Object.keys(RX.scores.data).length ? 'welcome_back' : 'welcome', 2);
          M.go('mode', {}, 'curtain');
        }
      },
    };
  });

  // ------------------------------------------------------------------ MODE SELECT
  const MODES = [
    { key: 'arcade', name: 'ARCADE', desc: 'PLAY THE SONGS', col: CYAN },
    { key: 'ranking', name: 'RANKING', desc: 'HIGH SCORES', col: GOLD },
    { key: 'options', name: 'OPTIONS', desc: 'SPEED / OFFSET / SOUND / SCORES', col: MAG },
    { key: 'howto', name: 'HOW TO PLAY', desc: 'CONTROLS & RULES', col: '#46ff9a' },
    { key: 'exit', name: 'EXIT', desc: 'STOP THE MUSIC - SEE YOU!', col: '#ff6a8a' },
  ];
  function icon(c, kind, x, y, col, t) {
    if (kind === 'arcade') { G.note(c, 1, 2, x, y); return; }
    if (kind === 'ranking') {
      G.rect(c, x - 10, y + 2, 20, 8, col);
      for (const dx of [-10, -4, 2, 8]) G.rect(c, x + dx, y - 6 + (dx === -4 || dx === 2 ? -3 : 0), 3, 9, col);
      G.rect(c, x - 10, y + 10, 20, 2, '#fff2c0');
      return;
    }
    if (kind === 'options') {
      G.circle(c, x, y, 8, col, true);
      G.circle(c, x, y, 3, '#05030c', true);
      for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4 + t; G.rect(c, x + Math.cos(a) * 10 - 2, y + Math.sin(a) * 10 - 2, 4, 4, col); }
      return;
    }
    if (kind === 'exit') {
      G.frame(c, x - 9, y - 10, 13, 20, col);
      G.rect(c, x - 8, y - 9, 11, 18, 'rgba(255,106,138,0.18)');
      G.rect(c, x, y - 1, 2, 2, col);
      G.rect(c, x + 3, y - 1, 9, 2, col);
      G.rect(c, x + 9, y - 3, 2, 6, col);
      return;
    }
    G.circle(c, x, y, 10, col, false);
    G.text(c, '?', x - 4, y - 6, { s: 2, color: col });
  }
  M.register('mode', (p, prev) => {
    let t = 0;
    let i = RX.clamp(RX.ui.mode || 0, 0, MODES.length - 1);
    const song = RX.data.songs[0];
    return {
      enter() {
        if (!prev || prev.name === 'title') A.sayNext('select_mode', 1);
        menuMusic(RX.data.byId[RX.ui.song] || song, 0.7);
      },
      update(dt) { t += dt; syncMenuVideo(RX.data.byId[A.pv && A.pv.song]); },
      render() {
        const c = G.c;
        backdrop(t);
        header('MODE SELECT', 'RHYTHMAX');
        MODES.forEach((m, k) => {
          const y = 70 + k * 104;
          const on = k === i;
          const x = on ? 26 : 40;
          const h = 80;
          G.panel(c, x, y, W - x - 26, h, { corner: m.col, fill: on ? 'rgba(10,6,30,0.88)' : 'rgba(6,4,18,0.62)', glow: on });
          if (on) sel(c, x, y, W - x - 26, h, m.col, t);
          icon(c, m.key, x + 36, y + 40, m.col, t);
          G.text(c, m.name, x + 66, y + 22, { s: 3, color: on ? [WHITE, m.col] : ['#8a90c0', '#5a5f90'], outline: INK, glow: on ? m.col : null, glowAlpha: 0.5 });
          G.text(c, m.desc, x + 66, y + 52, { color: on ? '#d8dcff' : '#6a70a0' });
          if (on) G.text(c, '▶', x - 14 + Math.round(Math.sin(t * 8) * 2), y + 36, { s: 1, color: m.col, glow: m.col });
        });
        footer(['▲▼ SELECT    ENTER OK    ESC BACK']);
      },
      key(ev) {
        if (ev.type !== 'down') return;
        if (ev.action === 'up') { i = (i + MODES.length - 1) % MODES.length; A.sfx('move'); }
        else if (ev.action === 'down') { i = (i + 1) % MODES.length; A.sfx('move'); }
        else if ((ev.action === 'ok' || ev.code === 'Space') && !ev.repeat) {
          const k = MODES[i].key;
          RX.ui.mode = k === 'exit' ? 0 : i; RX.saveUI();
          A.sfx('ok');
          if (k === 'arcade') { if (!RX.data.songs.length) { A.sfx('deny'); return; } M.go('channel', {}, 'iris'); }
          else if (k === 'ranking') { A.say('ranking', 1); M.go('ranking', {}, 'curtain'); }
          else if (k === 'options') { A.say('options', 1); M.go('options', {}, 'curtain'); }
          else if (k === 'howto') { A.say('how_to', 1); M.go('howto', {}, 'curtain'); }
          else M.go('goodbye', {}, 'iris');
        } else if (ev.action === 'back' && !ev.repeat) { A.sfx('back'); M.go('title', {}, 'curtain'); }
      },
    };
  });

  // ------------------------------------------------------------------ CHANNEL SELECT
  M.register('channel', (p, prev) => {
    let t = 0;
    const list = channels();
    let i = RX.clamp(RX.ui.channel || 0, 0, list.length - 1);
    let slide = 0;
    let msgT = -9;
    return {
      enter() { if (!prev || prev.name === 'mode') A.say('choose_channel', 1); },
      update(dt) { t += dt; slide *= Math.pow(0.0005, dt); syncMenuVideo(RX.data.byId[A.pv && A.pv.song]); },
      render() {
        const c = G.c;
        backdrop(t);
        header('CHANNEL', (i + 1) + ' / ' + list.length);
        const collage = (ch, x, y, size, alpha) => {
          const js = ch.songs.slice(0, 4);
          if (!js.length) {
            G.rect(c, x, y, size, size, 'rgba(20,12,48,0.8)');
            G.frame(c, x, y, size, size, 'rgba(140,150,255,0.25)');
            G.text(c, '?', x + size / 2, y + size / 2 - 10, { s: 3, color: '#3a3f70', align: 'center', alpha });
            return;
          }
          if (js.length === 1) { jacket(js[0], x, y, size, alpha); return; }
          const cs = Math.floor(size / 2);
          js.forEach((s, n) => jacket(s, x + (n % 2) * cs, y + Math.floor(n / 2) * cs, cs, alpha));
        };
        const side = (k, off) => {
          // neighbouring channels peek in from the screen edges
          const ch = list[(k + list.length) % list.length];
          const w = 160, h = 224;
          const x = Math.round(W / 2 - w / 2 + off), y = 198;
          c.globalAlpha = 0.5;
          G.panel(c, x, y, w, h, { corner: ch.col, fill: 'rgba(8,5,24,0.9)', glow: false });
          collage(ch, x + 16, y + 16, 128, 0.8);
          c.globalAlpha = 1;
        };
        if (list.length > 1) { side(i - 1, -236 + slide); side(i + 1, 236 + slide); }
        {
          const ch = list[i];
          const w = 230, h = 320;
          const x = Math.round(W / 2 - w / 2 + slide), y = 150;
          G.panel(c, x, y, w, h, { corner: ch.col, fill: 'rgba(8,5,24,0.92)' });
          collage(ch, x + 35, y + 26, 160, 1);
          G.text(c, ch.name, x + w / 2, y + 216, { s: 2, color: [WHITE, ch.col], outline: INK, align: 'center', glow: ch.col });
          G.text(c, ch.songs.length + (ch.songs.length === 1 ? ' SONG' : ' SONGS'), x + w / 2, y + 250, { color: '#d8dcff', align: 'center' });
          G.text(c, ch.desc, x + w / 2, y + 268, { color: '#7a80b0', align: 'center' });
        }
        sel(c, W / 2 - 115 + slide, 150, 230, 320, list[i].col, t);
        const bob = Math.round(Math.sin(t * 6) * 2);
        G.text(c, '◀', 14 - bob, 300, { s: 2, color: CYAN, glow: CYAN });
        G.text(c, '▶', W - 24 + bob, 300, { s: 2, color: CYAN, glow: CYAN });
        if (t - msgT < 1.6) G.text(c, 'NO SONGS HERE YET', W / 2, 490, { s: 1, color: '#ff9ab0', align: 'center' });
        footer(['◀▶ CHANNEL    ENTER OPEN    ESC BACK']);
      },
      key(ev) {
        if (ev.type !== 'down') return;
        if (ev.action === 'left') { i = (i + list.length - 1) % list.length; slide = -60; A.sfx('move'); }
        else if (ev.action === 'right') { i = (i + 1) % list.length; slide = 60; A.sfx('move'); }
        else if ((ev.action === 'ok' || ev.code === 'Space') && !ev.repeat) {
          if (!list[i].songs.length) { A.sfx('deny'); msgT = t; return; }
          RX.ui.channel = i; RX.saveUI();
          A.sfx('ok');
          M.go('songselect', { channel: list[i] }, 'iris');
        } else if (ev.action === 'back' && !ev.repeat) { A.sfx('back'); M.go('mode', {}, 'curtain'); }
      },
    };
  });

  // ------------------------------------------------------------------ SONG SELECT
  M.register('songselect', (p, prev) => {
    let t = 0;
    const chList = channels();
    const ch = p.channel || chList[RX.clamp(RX.ui.channel || 0, 0, chList.length - 1)];
    let sortMode = RX.ui.sort || 0;
    let diff = RX.DIFFS.includes(RX.ui.diff) ? RX.ui.diff : 'normal';
    let songs = sortSongs(ch.songs.length ? ch.songs : RX.data.songs, sortMode, diff);
    let i = Math.max(0, songs.findIndex((s) => s.id === RX.ui.song));
    let slide = 0;
    let pvTimer = 0;
    let panel = null;  // ready panel state
    let sortT = -9, favT = -9;
    let lastVoice = 0;
    const cur = () => songs[i];
    function fixDiff() {
      const s = cur();
      if (!s.charts[diff]) diff = RX.DIFFS.find((d) => s.charts[d]) || Object.keys(s.charts)[0];
    }
    fixDiff();
    function remember() { RX.ui.song = cur().id; RX.ui.diff = diff; RX.ui.sort = sortMode; RX.saveUI(); }
    return {
      enter() {
        if (!prev || prev.name === 'channel') A.say('select_song', 1);
        menuMusic(cur(), 0.9);
      },
      update(dt) {
        t += dt;
        slide *= Math.pow(0.0004, dt);
        if (pvTimer > 0) { pvTimer -= dt; if (pvTimer <= 0) menuMusic(cur(), 0.9); }
        syncMenuVideo(RX.data.byId[A.pv && A.pv.song]);
      },
      render() {
        const c = G.c;
        const s = cur();
        backdrop(t, 0.85);
        header('SONG SELECT', ch.name);
        G.text(c, 'SORT: ' + SORTS[sortMode], 10, 46, { color: t - sortT < 0.6 ? GOLD : DIM });
        G.text(c, (i + 1) + ' / ' + songs.length, W - 10, 46, { color: DIM, align: 'right' });
        // wheel
        const js = 160;
        const jx = Math.round(W / 2 - js / 2 + slide), jy = 62;
        if (songs.length > 1) {
          const prevS = songs[(i + songs.length - 1) % songs.length], nextS = songs[(i + 1) % songs.length];
          jacket(prevS, jx - 120, jy + 38, 80, 0.5);
          jacket(nextS, jx + js + 40, jy + 38, 80, 0.5);
        }
        G.rect(c, jx - 4, jy - 4, js + 8, js + 8, '#05030c');
        jacket(s, jx, jy, js);
        sel(c, jx - 2, jy - 2, js + 4, js + 4, RX.DIFF_COLORS[diff], t);
        if (RX.favorites.has(s.id)) G.text(c, '★', jx + js - 14, jy + 6, { s: 2, color: [WHITE, '#ff6a9a'], outline: INK, glow: '#ff6a9a' });
        const bob = Math.round(Math.sin(t * 6) * 2);
        G.text(c, '◀', 12 - bob, jy + js / 2 - 6, { s: 2, color: songs.length > 1 ? CYAN : '#3a3f70', glow: songs.length > 1 ? CYAN : null });
        G.text(c, '▶', W - 22 + bob, jy + js / 2 - 6, { s: 2, color: songs.length > 1 ? CYAN : '#3a3f70', glow: songs.length > 1 ? CYAN : null });
        // info
        G.panel(c, 14, 232, W - 28, 74, { corner: CYAN });
        const lines = wrapText(s.title, 48).slice(0, 2);
        lines.forEach((ln, k) => G.text(c, ln, W / 2, 242 + k * 11, { color: WHITE, align: 'center' }));
        if (s.subtitle) G.text(c, s.subtitle.toUpperCase().slice(0, 50), W / 2, 268, { color: '#b8c0ff', align: 'center' });
        G.text(c, s.artist.toUpperCase(), W / 2, 280, { color: MAG, align: 'center' });
        G.text(c, 'BPM ' + s.bpmDisplay + '   ' + s.category.join(' / '), W / 2, 292, { color: '#9aa0d0', align: 'center' });
        // difficulty boxes
        const bw = 78, gap = 6, bx0 = Math.round((W - (bw * 4 + gap * 3)) / 2), by = 316;
        RX.DIFFS.forEach((d, k) => {
          const x = bx0 + k * (bw + gap);
          const has = !!s.charts[d];
          const on = d === diff;
          const col = has ? RX.DIFF_COLORS[d] : '#3a3a50';
          G.panel(c, x, by + (on ? -4 : 0), bw, 70, { corner: col, fill: on ? 'rgba(12,8,34,0.95)' : 'rgba(6,4,18,0.7)', glow: on });
          G.text(c, RX.DIFF_NAMES[d], x + bw / 2, by + 8 + (on ? -4 : 0), { color: has ? (on ? WHITE : '#a0a6d0') : '#4a4a60', align: 'center' });
          G.text(c, has ? String(s.charts[d].level) : '-', x + bw / 2, by + 24 + (on ? -4 : 0), { s: 3, color: has ? [WHITE, col] : ['#4a4a60', '#3a3a50'], outline: INK, align: 'center', glow: on ? col : null, glowAlpha: 0.6 });
          const b = RX.scores.best(s.id, d);
          if (b) G.text(c, b.grade + (b.ap ? ' AP' : b.fc ? ' FC' : ''), x + bw / 2, by + 54 + (on ? -4 : 0), { color: gradeColor(b.grade), align: 'center' });
          if (on) sel(c, x, by - 4, bw, 70, col, t);
        });
        // personal best
        G.panel(c, 14, 398, W - 28, 64, { corner: GOLD });
        const best = RX.scores.best(s.id, diff);
        G.text(c, 'PERSONAL BEST', 26, 408, { color: GOLD });
        if (best) {
          G.text(c, RX.fmtInt(best.score), W - 26, 405, { s: 2, color: [WHITE, '#ffe28a'], outline: INK, align: 'right' });
          G.text(c, 'RANK ' + best.grade + '   ACC ' + best.acc.toFixed(2) + '%   COMBO ' + best.combo, 26, 428, { color: '#d8dcff' });
          G.text(c, (best.ap ? 'ALL PERFECT  ' : best.fc ? 'FULL COMBO  ' : '') + best.date, 26, 442, { color: '#7a80b0' });
        } else G.text(c, 'NO PLAY YET - GO FOR IT!', 26, 428, { color: '#9aa0d0' });
        // notes count + chart info
        const cd = s.chartData[diff];
        if (cd) {
          const n = cd.notes.length, h = cd.notes.filter((x) => x[2] > 0).length;
          G.text(c, 'NOTES ' + n + '   HOLDS ' + h + '   SPEED X' + S.speed.toFixed(2).replace(/0$/, ''), W / 2, 474, { color: '#9aa0d0', align: 'center' });
        }
        density(s, diff, 14, 488, W - 28, 76);
        if (t - favT < 1.2) G.text(c, RX.favorites.has(s.id) ? 'ADDED TO FAVORITES' : 'REMOVED FROM FAVORITES', W / 2, 576, { color: '#ff9ac0', align: 'center' });
        footer(['◀▶ SONG   ▲▼ DIFFICULTY   ENTER PLAY', 'TAB SORT   F FAVORITE   ESC BACK']);
        if (panel) this.renderPanel();
      },
      renderPanel() {
        const c = G.c;
        const s = cur();
        G.rect(c, 0, 0, W, H, 'rgba(2,1,8,0.6)');
        G.dimGlow(0.7);
        G.e.clearRect(30, 170, 300, 270);
        G.panel(c, 30, 170, 300, 270, { corner: RX.DIFF_COLORS[diff], fill: 'rgba(6,4,20,0.96)' });
        G.text(c, 'READY?', W / 2, 184, { s: 3, color: [WHITE, RX.DIFF_COLORS[diff]], outline: INK, align: 'center', glow: RX.DIFF_COLORS[diff] });
        G.text(c, s.title.toUpperCase().slice(0, 44), W / 2, 216, { color: '#d8dcff', align: 'center' });
        G.text(c, RX.DIFF_NAMES[diff] + '  LV.' + s.charts[diff].level, W / 2, 228, { color: RX.DIFF_COLORS[diff], align: 'center' });
        const rows = [
          ['SPEED', 'X' + S.speed.toFixed(2)],
          ['NOTE MOD', ['OFF', 'MIRROR', 'RANDOM'][S.noteMod]],
          ['AUTO PLAY', S.auto ? 'ON (NO SCORE)' : 'OFF'],
          ['START!', ''],
        ];
        rows.forEach((r, k) => {
          const y = 254 + k * 34;
          const on = panel.row === k;
          if (on) G.rect(c, 44, y - 8, 272, 24, 'rgba(25,230,255,0.15)');
          if (k === 3) {
            G.text(c, 'START!', W / 2, y - 2, { s: 2, color: on ? [WHITE, GOLD] : ['#9aa0d0', '#6a70a0'], outline: INK, align: 'center', glow: on ? GOLD : null });
          } else {
            G.text(c, r[0], 56, y, { color: on ? WHITE : '#9aa0d0' });
            G.text(c, (on ? '◀ ' : '') + r[1] + (on ? ' ▶' : ''), W - 56, y, { color: on ? CYAN : '#9aa0d0', align: 'right' });
          }
          if (on) G.text(c, '▶', 40 + Math.round(Math.sin(t * 8) * 2), y, { color: CYAN, glow: CYAN });
        });
        G.text(c, '▲▼ SELECT  ◀▶ CHANGE  ENTER START  ESC CANCEL', W / 2, 420, { color: '#7a80b0', align: 'center' });
      },
      key(ev) {
        if (ev.type !== 'down') return;
        const s = cur();
        if (panel) {
          if (ev.action === 'up') { panel.row = (panel.row + 3) % 4; A.sfx('move'); }
          else if (ev.action === 'down') { panel.row = (panel.row + 1) % 4; A.sfx('move'); }
          else if (ev.action === 'left' || ev.action === 'right') {
            const dir = ev.action === 'left' ? -1 : 1;
            if (panel.row === 0) S.speed = RX.clamp(Math.round((S.speed + dir * 0.25) * 4) / 4, 1, 8);
            else if (panel.row === 1) S.noteMod = (S.noteMod + 3 + dir) % 3;
            else if (panel.row === 2) S.auto = S.auto ? 0 : 1;
            if (panel.row < 3) { RX.saveSettings(); A.sfx('tick'); }
          } else if ((ev.action === 'ok' || ev.code === 'Space') && !ev.repeat) {
            remember();
            RX.saveSettings();
            A.sfx('start');
            A.stopMusic(0.25);
            const opts = { speed: S.speed, mod: S.noteMod, auto: !!S.auto, fail: !!S.fail, offset: S.offset };
            M.go('game', { song: s, diff, opts }, 'iris');
          } else if (ev.action === 'back' && !ev.repeat) { panel = null; A.sfx('back'); }
          return;
        }
        if (ev.action === 'left' || ev.action === 'right') {
          if (songs.length < 2) { A.sfx('deny'); return; }
          i = (i + (ev.action === 'left' ? songs.length - 1 : 1)) % songs.length;
          slide = ev.action === 'left' ? -40 : 40;
          fixDiff();
          A.sfx('move');
          pvTimer = 0.3;
          remember();
        } else if (ev.action === 'up' || ev.action === 'down') {
          const avail = RX.DIFFS.filter((d) => s.charts[d]);
          let k = avail.indexOf(diff);
          k = RX.clamp(k + (ev.action === 'up' ? -1 : 1), 0, avail.length - 1);
          if (avail[k] !== diff) { diff = avail[k]; A.sfx('diff'); A.say(diff, 1); remember(); if (sortMode === 3) { songs = sortSongs(songs, 3, diff); i = songs.indexOf(s); } }
        } else if (ev.action === 'sort' && !ev.repeat) {
          sortMode = (sortMode + 1) % SORTS.length;
          songs = sortSongs(songs, sortMode, diff);
          i = songs.indexOf(s);
          sortT = t;
          A.sfx('tick');
          remember();
        } else if (ev.action === 'fav' && !ev.repeat) {
          if (RX.favorites.has(s.id)) { RX.favorites.delete(s.id); A.sfx('back'); } else { RX.favorites.add(s.id); A.sfx('fav'); A.say('favorite', 1); }
          RX.saveFavorites();
          favT = t;
        } else if ((ev.action === 'ok' || ev.code === 'Space') && !ev.repeat) {
          panel = { row: 3 };
          A.sfx('ok');
          lastVoice = (lastVoice + 1) % 2;
          A.say(lastVoice ? 'nice_choice' : 'so_cool', 1);
        } else if (ev.action === 'back' && !ev.repeat) {
          A.sfx('back');
          M.go('channel', {}, 'curtain');
        }
      },
    };
  });

  // ------------------------------------------------------------------ GAME (wrapper)
  M.register('game', (p) => {
    const game = new RX.Game(p.song, p.diff, p.opts);
    return {
      game,
      enter() { game.start(); },
      update(dt, now) { game.update(dt, now); },
      render() { game.render(); },
      key(ev) { game.key(ev); },
      blur() { game.blur(); },
      exit() { game.clock.stop(); A.el.pause(); A.mode = 'idle'; },
    };
  });

  // ------------------------------------------------------------------ RESULTS
  M.register('results', (p) => {
    const g = p.game, r = p.res, song = g.song;
    let t = 0;
    let info = null;
    let counted = 0;
    let lastTick = 0;
    let fileMsg = '', fileMsgT = -9;
    const said = {};
    return {
      res: r,
      played: g,
      get saved() { return info; },
      enter() {
        if (!g.auto && r.score > 0) info = RX.scores.add(song, g.diff, r);
        A.preview(song, 0.5);
        B.menu(song, 0.3);
      },
      update(dt) {
        t += dt;
        const target = r.score;
        const u = RX.clamp((t - 0.6) / 1.3, 0, 1);
        const nc = Math.round(target * RX.ease.out(u));
        if (nc !== counted && t - lastTick > 0.04 && u < 1) { A.sfx('count'); lastTick = t; }
        counted = nc;
        if (t > 2.0 && !said.grade) {
          said.grade = true;
          A.sfx('grade');
          if (r.grade === 'F') A.say('you_can_do_it', 2);
          else A.say('rank_' + r.grade.toLowerCase(), 2);
        }
        if (t > 3.7 && !said.rec) {
          said.rec = true;
          if (info && info.newRecord && r.cleared) A.say('new_record', 2);
          else if (r.ap) A.say('yatta', 1);
          else A.say('thank_you', 1);
        }
        syncMenuVideo(song);
      },
      render() {
        const c = G.c;
        backdrop(t, 0.9);
        header('RESULT', g.auto ? 'AUTO PLAY - NOT SAVED' : info ? 'SAVED: ' + RX.scores.modeLabel() : 'NOT SAVED');
        jacket(song, 16, 50, 72);
        G.frame(c, 15, 49, 74, 74, RX.DIFF_COLORS[g.diff]);
        wrapText(song.title, 38).slice(0, 2).forEach((ln, k) => G.text(c, ln, 98, 56 + k * 11, { color: WHITE }));
        G.text(c, song.artist.toUpperCase(), 98, 82, { color: MAG });
        G.text(c, RX.DIFF_NAMES[g.diff] + '  LV.' + g.level, 98, 96, { s: 1, color: RX.DIFF_COLORS[g.diff] });
        if (r.mods) G.text(c, r.mods, 98, 108, { color: '#7a80b0' });
        // grade stamp
        const gc = gradeColor(r.grade);
        const ga = t - 2.0;
        if (ga > 0) {
          // stamp lands big, then settles; sized to fit the space right of the score panel (x 200-350)
          const base = r.grade.length >= 3 ? 7 : r.grade.length === 2 ? 9 : 12;
          const s = ga < 0.12 ? base + 2 : base;
          const shake = ga < 0.25 ? Math.round(Math.sin(ga * 90) * 3) : 0;
          G.text(c, r.grade, 275 + shake, 171 - Math.round((7 * s) / 2), { s, color: gc, outline: INK, ow: 2, align: 'center', glow: gc[2], glowAlpha: 0.7 });
          if (ga < 0.2 && RX.settings.flashes) { G.e.globalAlpha = 1 - ga / 0.2; G.rect(G.e, 0, 120, W, 90, gc[2]); G.e.globalAlpha = 1; }
        } else G.text(c, 'RANK', 275, 164, { s: 2, color: '#3a3f70', align: 'center' });
        // score
        G.panel(c, 14, 132, 178, 78, { corner: CYAN });
        G.text(c, 'SCORE', 24, 142, { color: CYAN });
        G.text(c, RX.pad(counted, 7), 182, 156, { s: 3, color: [WHITE, '#c8d8ff'], outline: INK, align: 'right' });
        G.text(c, 'ACC ' + (t > 1.9 ? r.acc.toFixed(2) : '--.--') + '%', 24, 192, { color: '#d8dcff' });
        if (r.bonus > 0) G.text(c, 'BURST +' + RX.fmtInt(r.bonus), 182, 192, { color: GOLD, align: 'right' });
        // badges
        let by = 224;
        if (t > 2.3) {
          if (!r.cleared) { G.text(c, 'STAGE BREAK', W / 2, by, { s: 2, color: ['#ffd0d8', '#ff4a6a'], outline: INK, align: 'center', glow: '#ff4a6a' }); by += 24; }
          else if (r.ap) { G.text(c, 'ALL PERFECT', W / 2, by, { s: 2, color: ['#ffffff', GOLD, MAG], outline: INK, align: 'center', glow: GOLD }); by += 24; }
          else if (r.fc) { G.text(c, 'FULL COMBO', W / 2, by, { s: 2, color: ['#ffffff', GOLD], outline: INK, align: 'center', glow: GOLD }); by += 24; }
          if (info && info.newRecord && r.cleared && t > 3.7) {
            const a = 0.6 + 0.4 * Math.sin(t * 8);
            G.text(c, 'NEW RECORD!', W / 2, by, { s: 2, color: ['#ffffff', '#ff9ac0', MAG], outline: INK, align: 'center', glow: MAG, alpha: a });
          }
        }
        // judgements
        const rows = [['PERFECT', r.p, '#7ff8ff'], ['GREAT', r.g, '#7fffb0'], ['GOOD', r.go, GOLD], ['BAD', r.b, '#ff7aa0'], ['MISS', r.m, '#a090c8'],
          ['HOLD OK', r.hok, '#c8ffe0'], ['HOLD NG', r.hng, '#ff9ab0'], ['MAX COMBO', r.combo, WHITE], ['MAX BURST', r.bursts + (r.just ? ' (' + r.just + ' JUST)' : ''), GOLD]];
        G.panel(c, 14, 276, W - 28, 194, { corner: MAG });
        rows.forEach((row, k) => {
          const y = 290 + k * 19;
          const show = t > 0.8 + k * 0.08;
          if (!show) return;
          G.text(c, row[0], 30, y, { s: 1, color: row[2] });
          G.text(c, String(row[1]), W - 30, y - 3, { s: 2, color: [WHITE, row[2]], outline: INK, align: 'right' });
        });
        if (info) G.text(c, 'RANKING #' + info.rank + ' OF YOUR TOP 10', W / 2, 482, { color: info.rank === 1 ? GOLD : '#b8c0ff', align: 'center' });
        if (t - fileMsgT < 3) G.text(c, fileMsg, W / 2, 500, { color: GOLD, align: 'center' });
        else if (RX.scores.lastError) G.text(c, RX.scores.lastError, W / 2, 500, { color: '#ff9ab0', align: 'center' });
        else if (info && RX.scores.mode() === 'BROWSER' && RX.settings.scoreFiles) {
          G.text(c, RX.scores.fsSupported() ? 'PRESS L TO ALSO SAVE SCORES AS .TXT FILES' : 'PRESS L TO DOWNLOAD THE SCORE FILE (.TXT)', W / 2, 500, { color: '#7a80b0', align: 'center' });
        }
        footer(['ENTER CONTINUE    R RETRY']);
      },
      key(ev) {
        if (ev.type !== 'down' || ev.repeat || t < 0.6) return;
        if (ev.code === 'KeyL' && info) {
          A.sfx('ok');
          if (RX.scores.fsSupported()) {
            RX.scores.linkFolder().then((ok) => {
              fileMsg = ok ? 'SCORES NOW SAVE TO ' + RX.scores.dir.name.toUpperCase() + '/' + song.id.toUpperCase() + '.TXT' : RX.scores.lastError;
              if (!ok) RX.scores.lastError = '';
              fileMsgT = t;
            });
          } else { RX.scores.download(song); fileMsg = 'DOWNLOADED ' + song.id.toUpperCase() + '.TXT'; fileMsgT = t; }
          return;
        }
        if (ev.action === 'ok' || ev.code === 'Space' || ev.action === 'back') { A.sfx('ok'); M.go('songselect', {}, 'curtain'); }
        else if (ev.action === 'retry') { A.sfx('start'); A.stopMusic(0.2); M.go('game', { song, diff: g.diff, opts: Object.assign({}, g.opts, { retry: true }) }, 'iris'); }
      },
    };
  });

  // ------------------------------------------------------------------ RANKING
  M.register('ranking', () => {
    let t = 0;
    let si = Math.max(0, RX.data.songs.findIndex((s) => s.id === RX.ui.song));
    let di = Math.max(0, RX.DIFFS.indexOf(RX.ui.diff));
    return {
      update(dt) { t += dt; syncMenuVideo(RX.data.byId[A.pv && A.pv.song]); },
      render() {
        const c = G.c;
        backdrop(t);
        header('RANKING', 'SAVED: ' + RX.scores.modeLabel());
        const s = RX.data.songs[si];
        if (!s) { G.text(c, 'NO SONGS', W / 2, 300, { align: 'center' }); footer('ESC BACK'); return; }
        jacket(s, 16, 50, 60);
        wrapText(s.title, 40).slice(0, 2).forEach((ln, k) => G.text(c, ln, 86, 56 + k * 11, { color: WHITE }));
        G.text(c, s.artist.toUpperCase(), 86, 82, { color: MAG });
        const d = RX.DIFFS[di];
        RX.DIFFS.forEach((dd, k) => {
          const x = 16 + k * 84;
          const on = k === di;
          G.panel(c, x, 122, 78, 22, { corner: RX.DIFF_COLORS[dd], fill: on ? 'rgba(12,8,34,0.95)' : 'rgba(6,4,18,0.6)', glow: on });
          G.text(c, RX.DIFF_NAMES[dd], x + 39, 130, { color: on ? WHITE : '#7a80b0', align: 'center' });
        });
        const L = RX.scores.list(s.id, d);
        G.panel(c, 14, 156, W - 28, 330, { corner: GOLD });
        G.text(c, '#   SCORE      RANK  ACC     COMBO', 26, 168, { color: GOLD });
        if (!L.length) G.text(c, 'NO SCORES YET', W / 2, 300, { color: '#7a80b0', align: 'center' });
        L.forEach((e, k) => {
          const y = 188 + k * 29;
          const col = k === 0 ? WHITE : '#c8ccf0';
          G.text(c, String(k + 1), 26, y, { color: k === 0 ? GOLD : col });
          G.text(c, RX.fmtInt(e.score), 50, y, { color: col });
          G.text(c, e.grade, 134, y, { color: gradeColor(e.grade)[1] });
          G.text(c, e.acc.toFixed(2) + '%', 164, y, { color: col });
          G.text(c, String(e.combo) + (e.ap ? ' AP' : e.fc ? ' FC' : ''), 230, y, { color: col });
          G.text(c, e.date, 50, y + 10, { color: '#6a70a0' });
        });
        footer(['◀▶ SONG   ▲▼ DIFFICULTY   ESC BACK']);
      },
      key(ev) {
        if (ev.type !== 'down') return;
        const n = RX.data.songs.length;
        if (ev.action === 'left' && n) { si = (si + n - 1) % n; A.sfx('move'); }
        else if (ev.action === 'right' && n) { si = (si + 1) % n; A.sfx('move'); }
        else if (ev.action === 'up') { di = (di + 3) % 4; A.sfx('move'); }
        else if (ev.action === 'down') { di = (di + 1) % 4; A.sfx('move'); }
        else if ((ev.action === 'back' || ev.action === 'ok') && !ev.repeat) { A.sfx('back'); M.go('mode', {}, 'curtain'); }
      },
    };
  });

  // ------------------------------------------------------------------ OPTIONS
  M.register('options', (p) => {
    let t = 0;
    let row = p.row || 0;
    let msg = '', msgT = -9;
    const onoff = (v) => (v ? 'ON' : 'OFF');
    const rows = [
      { label: 'NOTE SPEED', get: () => 'X' + S.speed.toFixed(2), ch: (d) => { S.speed = RX.clamp(Math.round((S.speed + d * 0.25) * 4) / 4, 1, 8); }, help: 'HOW FAST THE ARROWS FALL (X1.00 - X8.00)' },
      { label: 'AUDIO OFFSET', get: () => (S.offset > 0 ? '+' : '') + S.offset + ' MS', ch: (d) => { S.offset = RX.clamp(S.offset + d * 5, -300, 300); }, help: '+ IF YOU HIT LATE ON EVERY NOTE, - IF EARLY' },
      { label: 'CALIBRATE OFFSET', get: () => '▶', act: () => M.go('calibrate', {}, 'curtain'), help: 'TAP ALONG TO A BEAT TO MEASURE YOUR OFFSET' },
      { label: 'JUDGEMENT', get: () => ['EASY', 'NORMAL', 'HARD'][S.judge], ch: (d) => { S.judge = RX.clamp(S.judge + d, 0, 2); }, help: 'TIMING WINDOW SIZE' },
      { label: 'STAGE BREAK', get: () => onoff(S.fail), ch: () => { S.fail = S.fail ? 0 : 1; }, help: 'OFF = YOU CANNOT FAIL A SONG' },
      { label: 'LANE COVER', get: () => ['OFF', 'SUDDEN 25%', 'SUDDEN 40%', 'HIDDEN 25%'][S.cover], ch: (d) => { S.cover = (S.cover + 4 + d) % 4; }, help: 'HIDES PART OF THE LANES (FOR HIGH SPEEDS)' },
      { label: 'MV BRIGHTNESS', get: () => S.bga + '%', ch: (d) => { S.bga = RX.clamp(S.bga + d * 5, 0, 100); }, help: 'MUSIC VIDEO OPACITY DURING PLAY' },
      { label: 'FAST / SLOW', get: () => onoff(S.fastslow), ch: () => { S.fastslow = S.fastslow ? 0 : 1; }, help: 'SHOWS IF YOU HIT EARLY OR LATE' },
      { label: 'ASSIST CLAP', get: () => onoff(S.clap), ch: () => { S.clap = S.clap ? 0 : 1; }, help: 'CLAP SOUND ON EVERY HIT' },
      { label: 'FLASH EFFECTS', get: () => onoff(S.flashes), ch: () => { S.flashes = S.flashes ? 0 : 1; }, help: 'TURN OFF IF FLASHING LIGHTS BOTHER YOU' },
      { label: 'GLOW EFFECTS', get: () => ['OFF', 'LOW', 'HIGH'][S.bloom], ch: (d) => { S.bloom = RX.clamp(S.bloom + d, 0, 2); G.applyBloom(); }, help: 'LOWER THIS IF THE GAME FEELS SLOW' },
      { label: 'ANNOUNCER', get: () => onoff(S.voice), ch: () => { S.voice = S.voice ? 0 : 1; if (S.voice) A.say('yatta', 2); }, help: 'THE CHEERFUL VOICE' },
      { label: 'MUSIC VOLUME', get: () => S.volMusic + ' / 10', ch: (d) => { S.volMusic = RX.clamp(S.volMusic + d, 0, 10); A.fadeTo(A.musicVol() * 0.7, 0.2); }, help: '' },
      { label: 'VOICE VOLUME', get: () => S.volVoice + ' / 10', ch: (d) => { S.volVoice = RX.clamp(S.volVoice + d, 0, 10); A.say('lets_go', 3); }, help: '' },
      { label: 'SFX VOLUME', get: () => S.volSfx + ' / 10', ch: (d) => { S.volSfx = RX.clamp(S.volSfx + d, 0, 10); }, help: '' },
      {
        label: 'SCORE FILES',
        get: () => (!S.scoreFiles ? 'OFF' : RX.scores.dir ? 'ON - FOLDER LINKED' : RX.scores.server ? 'ON - VIA SERVER' : 'ON - NOT LINKED YET'),
        ch: () => { S.scoreFiles = S.scoreFiles ? 0 : 1; },
        help: 'WRITES SCORES/<SONG>.TXT (LINK THE FOLDER BELOW)',
      },
      {
        label: RX.scores.fsSupported() ? 'LINK SCORE FOLDER' : 'DOWNLOAD SCORE FILES',
        get: () => '▶',
        act: () => {
          if (RX.scores.fsSupported()) {
            RX.scores.linkFolder().then((ok) => {
              msg = ok ? 'LINKED! SCORES SAVE TO ' + RX.scores.dir.name.toUpperCase() + '/' : RX.scores.lastError;
              if (!ok) RX.scores.lastError = '';
              msgT = t;
            });
          } else { RX.data.songs.forEach((s) => RX.scores.download(s)); msg = 'DOWNLOADED - MOVE THEM INTO THE SCORES FOLDER'; msgT = t; }
        },
        help: RX.scores.fsSupported() ? 'PICK THE RHYTHMAX FOLDER (OR ITS SCORES FOLDER)' : 'THIS BROWSER CANNOT WRITE FILES DIRECTLY',
      },
      { label: 'RESET OPTIONS', get: () => '▶', act: () => { const keep = S.auto; Object.assign(S, RX.DEFAULTS); S.auto = keep; G.applyBloom(); A.fadeTo(A.musicVol() * 0.7, 0.2); msg = 'OPTIONS RESET'; msgT = t; }, help: '' },
    ];
    return {
      update(dt) { t += dt; syncMenuVideo(RX.data.byId[A.pv && A.pv.song]); },
      render() {
        const c = G.c;
        backdrop(t);
        header('OPTIONS', 'SAVED AUTOMATICALLY');
        G.panel(c, 14, 50, W - 28, 500, { corner: MAG });
        rows.forEach((r, k) => {
          const y = 64 + k * 27;
          const on = k === row;
          if (on) G.rect(c, 20, y - 7, W - 40, 21, 'rgba(255,43,214,0.16)');
          G.text(c, r.label, 34, y, { color: on ? WHITE : '#9aa0d0' });
          const v = r.get();
          G.text(c, (on && r.ch ? '◀ ' : '') + v + (on && r.ch ? ' ▶' : ''), W - 30, y, { color: on ? CYAN : '#c8ccf0', align: 'right' });
          if (on) G.text(c, '▶', 22 + Math.round(Math.sin(t * 8)), y, { color: MAG, glow: MAG });
        });
        const help = rows[row].help;
        if (help) G.text(c, help, W / 2, 560, { color: '#b8c0ff', align: 'center' });
        if (t - msgT < 2.5) G.text(c, msg, W / 2, 574, { color: GOLD, align: 'center' });
        footer(['▲▼ SELECT   ◀▶ CHANGE   ENTER RUN   ESC BACK']);
      },
      key(ev) {
        if (ev.type !== 'down') return;
        if (ev.action === 'up') { row = (row + rows.length - 1) % rows.length; A.sfx('move'); }
        else if (ev.action === 'down') { row = (row + 1) % rows.length; A.sfx('move'); }
        else if ((ev.action === 'left' || ev.action === 'right') && rows[row].ch) { rows[row].ch(ev.action === 'left' ? -1 : 1); RX.saveSettings(); A.sfx('tick'); }
        else if ((ev.action === 'ok' || ev.code === 'Space') && !ev.repeat) {
          if (rows[row].act) { A.sfx('ok'); rows[row].act(); RX.saveSettings(); }
          else if (rows[row].ch) { rows[row].ch(1); RX.saveSettings(); A.sfx('tick'); }
        } else if (ev.action === 'back' && !ev.repeat) { RX.saveSettings(); A.sfx('back'); M.go('mode', {}, 'curtain'); }
      },
    };
  });

  // ------------------------------------------------------------------ CALIBRATION
  M.register('calibrate', () => {
    let t = 0;
    const SPB = 0.5;               // 120 BPM click
    let start = 0;
    const taps = [];
    let result = null;
    let lastSched = -1;
    let said = false;
    function audioNowPerf() {
      // map audio-context time to performance time (accounts for output latency where supported)
      const ctx = A.ctx;
      if (ctx && ctx.getOutputTimestamp) {
        const ts = ctx.getOutputTimestamp();
        if (ts && ts.contextTime != null && ts.performanceTime) return { ctxT: ts.contextTime, perf: ts.performanceTime };
      }
      return { ctxT: ctx ? ctx.currentTime - (ctx.outputLatency || ctx.baseLatency || 0) : 0, perf: performance.now() };
    }
    function perfToCtx(p) { const m = audioNowPerf(); return m.ctxT + (p - m.perf) / 1000; }
    return {
      get clickStart() { return start; },
      get result() { return result; },
      perfToCtx,
      enter() {
        A.stopMusic(0.3);
        B.fadeTo(0.15, 0.4);
        if (A.ctx) start = A.ctx.currentTime + 1.0;
      },
      exit() { menuMusic(RX.data.byId[RX.ui.song] || RX.data.songs[0], 0.7); },
      update(dt) {
        t += dt;
        if (!said && t > 0.3) { said = true; A.say('tap_to_the_beat', 2); }
        if (!A.ctx) return;
        const now = A.ctx.currentTime;
        // schedule clicks ~0.2 s ahead
        let k = Math.max(lastSched + 1, Math.ceil((now - start) / SPB));
        while (start + k * SPB < now + 0.25) {
          if (k >= 0) A.sfx(k % 4 === 0 ? 'metro1' : 'metro', start + k * SPB);
          lastSched = k;
          k++;
        }
      },
      render() {
        const c = G.c;
        G.fallbackBG(t);
        G.menuOverlay(t, 0.6);
        header('CALIBRATION', 'OFFSET NOW ' + S.offset + ' MS');
        G.text(c, 'TAP SPACE (OR ANY LANE KEY)', W / 2, 90, { color: WHITE, align: 'center' });
        G.text(c, 'EXACTLY ON THE CLICKS.', W / 2, 104, { color: WHITE, align: 'center' });
        G.text(c, 'LISTEN - DO NOT FOLLOW THE FLASH.', W / 2, 122, { color: '#9aa0d0', align: 'center' });
        if (A.ctx) {
          const ctxNow = perfToCtx(performance.now());
          const ph = (ctxNow - start) / SPB;
          const fr = ph - Math.floor(ph);
          const pulse = ph >= 0 ? Math.exp(-fr * 6) : 0;
          G.circle(c, W / 2, 250, 40 + Math.round(pulse * 10), CYAN, false);
          G.circle(G.e, W / 2, 250, 40 + Math.round(pulse * 10), CYAN, false);
          G.circle(c, W / 2, 250, Math.round(30 * pulse), '#b8fbff', true);
        }
        const n = taps.length;
        G.text(c, 'TAPS: ' + n + ' / 16', W / 2, 320, { s: 2, color: [WHITE, CYAN], outline: INK, align: 'center' });
        taps.slice(-16).forEach((d, k) => {
          const x = 40 + k * 18, y = 360 + RX.clamp(d, -150, 150) / 5;
          G.rect(c, x, Math.round(y), 8, 3, Math.abs(d) < 30 ? '#7fffb0' : GOLD);
        });
        G.hline(c, 36, 324, 360, 'rgba(160,170,255,0.35)');
        if (result != null) {
          G.text(c, 'YOUR OFFSET: ' + (result > 0 ? '+' : '') + result + ' MS', W / 2, 420, { s: 2, color: [WHITE, GOLD], outline: INK, align: 'center', glow: GOLD });
          G.text(c, 'ENTER = APPLY    ESC = CANCEL', W / 2, 450, { color: '#d8dcff', align: 'center' });
        } else G.text(c, 'ESC = CANCEL', W / 2, 450, { color: '#7a80b0', align: 'center' });
        footer('TAP ON THE BEAT');
      },
      key(ev) {
        if (ev.type !== 'down' || ev.repeat) return;
        if (ev.action === 'back') { A.sfx('back'); M.go('options', { row: 2 }, 'curtain'); return; }
        if (ev.action === 'ok' && result != null) {
          S.offset = RX.clamp(result, -300, 300);
          RX.saveSettings();
          A.sfx('ok');
          M.go('options', { row: 1 }, 'curtain');
          return;
        }
        if ((ev.code === 'Space' || ev.lane >= 0) && A.ctx) {
          const ct = perfToCtx(ev.t);
          const k = Math.round((ct - start) / SPB);
          if (k < 0) return;
          const d = (ct - (start + k * SPB)) * 1000;
          if (Math.abs(d) > 250) return;
          taps.push(d);
          if (taps.length >= 8) {
            const L = taps.slice(-16).slice().sort((a, b) => a - b);
            result = Math.round(L[Math.floor(L.length / 2)] / 5) * 5;
          }
        }
      },
    };
  });

  // ------------------------------------------------------------------ HOW TO PLAY
  M.register('howto', () => {
    let t = 0;
    let page = 0;
    const PAGES = 3;
    function key(c, x, y, label, lane, hl) {
      G.panel(c, x, y, 34, 34, { corner: lane < 4 ? CYAN : MAG, fill: hl ? 'rgba(40,30,90,0.95)' : 'rgba(10,8,30,0.9)', glow: hl });
      G.text(c, label, x + 17, y + 6, { s: 2, color: WHITE, align: 'center' });
      G.note(c, 0, RX.LANE_DIR[lane], x + 17, y + 56);
    }
    return {
      update(dt) { t += dt; syncMenuVideo(RX.data.byId[A.pv && A.pv.song]); },
      render() {
        const c = G.c;
        backdrop(t);
        header('HOW TO PLAY', (page + 1) + ' / ' + PAGES);
        if (page === 0) {
          G.text(c, 'ARROWS FALL TOWARD THE RECEPTORS.', W / 2, 60, { color: WHITE, align: 'center' });
          G.text(c, 'PRESS THE MATCHING KEY AS THEY ARRIVE!', W / 2, 74, { color: WHITE, align: 'center' });
          const hl = Math.floor(t * 3) % 8;
          G.text(c, 'LEFT HAND', 94, 104, { color: CYAN, align: 'center' });
          G.text(c, 'RIGHT HAND', 266, 104, { color: MAG, align: 'center' });
          ['A', 'S', 'D', 'F'].forEach((k, i) => key(c, 16 + i * 40, 120, k, i, hl === i));
          ['J', 'K', 'L', ';'].forEach((k, i) => key(c, 188 + i * 40, 120, k, i + 4, hl === i + 4));
          G.panel(c, 14, 210, W - 28, 128, { corner: GOLD });
          G.text(c, 'ARROW COLORS SHOW THE RHYTHM', 26, 222, { color: GOLD });
          [['1/4', 0], ['1/8', 1], ['1/12', 2], ['1/16', 3]].forEach(([s, q], k) => { G.note(c, q, 1, 50 + k * 80, 266); G.text(c, s, 50 + k * 80, 290, { color: WHITE, align: 'center' }); });
          G.text(c, 'HOLD ARROWS: KEEP THE KEY DOWN', 26, 312, { color: '#d8dcff' });
          G.text(c, 'UNTIL THE TAIL PASSES THE RECEPTOR.', 26, 324, { color: '#d8dcff' });
          G.panel(c, 14, 350, W - 28, 110, { corner: CYAN });
          G.text(c, 'MENUS', 26, 362, { color: CYAN });
          ['ARROW KEYS  MOVE', 'ENTER  CONFIRM     ESC  BACK', 'TAB  SORT SONGS    F  FAVORITE', 'ESC DURING A SONG  PAUSE'].forEach((s, k) => G.text(c, s, 26, 380 + k * 16, { color: '#d8dcff' }));
        } else if (page === 1) {
          G.panel(c, 14, 54, W - 28, 200, { corner: CYAN });
          G.text(c, 'TIMING', 26, 66, { color: CYAN });
          [['PERFECT', '+/- 42 MS', '#7ff8ff'], ['GREAT', '+/- 84 MS', '#7fffb0'], ['GOOD', '+/- 126 MS', GOLD], ['BAD', '+/- 168 MS', '#ff7aa0'], ['MISS', 'TOO LATE', '#a090c8']].forEach((r, k) => {
            G.text(c, r[0], 34, 90 + k * 22, { s: 2, color: [WHITE, r[2]], outline: INK });
            G.text(c, r[1], W - 30, 94 + k * 22, { color: '#d8dcff', align: 'right' });
          });
          G.text(c, 'BAD AND MISS BREAK YOUR COMBO.', 26, 210, { color: '#d8dcff' });
          G.text(c, '(JUDGEMENT CAN BE CHANGED IN OPTIONS)', 26, 226, { color: '#7a80b0' });
          G.panel(c, 14, 266, W - 28, 140, { corner: '#46ff9a' });
          G.text(c, 'LIFE & RANKS', 26, 278, { color: '#46ff9a' });
          ['THE LIFE BAR (TOP) DRAINS ON MISSES.', 'EMPTY = STAGE BREAK (CAN BE TURNED OFF).', '', 'RANK BY ACCURACY:', 'SSS ALL PERFECT  SS 98%  S 95%', 'A 90%  B 80%  C 70%  D BELOW'].forEach((s, k) => G.text(c, s, 26, 296 + k * 15, { color: '#d8dcff' }));
        } else {
          G.panel(c, 14, 54, W - 28, 210, { corner: GOLD });
          G.text(c, 'MAX BURST  (SPACE BAR)', 26, 66, { s: 1, color: GOLD, glow: GOLD });
          ['HITTING NOTES FILLS THE MAX GAUGE', 'AT THE BOTTOM OF THE SCREEN.', '', 'WHEN IT IS FULL, PRESS SPACE:', 'EVERY NOTE SCORES X1.5 FOR 16 BEATS.', '', 'PRESS SPACE EXACTLY ON THE BEAT', 'FOR A "JUST BURST" - IT LASTS 24 BEATS!'].forEach((s, k) => G.text(c, s, 26, 88 + k * 16, { color: k === 6 || k === 7 ? '#fff2c0' : '#d8dcff' }));
          G.panel(c, 14, 276, W - 28, 150, { corner: MAG });
          G.text(c, 'TIPS', 26, 288, { color: MAG });
          ['RAISE NOTE SPEED IF ARROWS FEEL CRAMPED.', 'IF EVERY HIT IS EARLY OR LATE, RUN', 'CALIBRATE OFFSET IN OPTIONS.', 'TRY EASY FIRST - LUNATIC IS... LUNATIC.', 'SCORES ARE SAVED TO SCORES/<SONG>.TXT', '(LINK THE FOLDER ONCE IN OPTIONS).'].forEach((s, k) => G.text(c, s, 26, 306 + k * 16, { color: '#d8dcff' }));
        }
        footer(['◀▶ PAGE    ESC BACK']);
      },
      key(ev) {
        if (ev.type !== 'down') return;
        if (ev.action === 'left') { page = (page + PAGES - 1) % PAGES; A.sfx('move'); }
        else if (ev.action === 'right' || ev.action === 'ok') { page = (page + 1) % PAGES; A.sfx('move'); }
        else if (ev.action === 'back' && !ev.repeat) { A.sfx('back'); M.go('mode', {}, 'curtain'); }
      },
    };
  });

  // ------------------------------------------------------------------ GOODBYE (exit)
  M.register('goodbye', () => {
    let t = 0;
    return {
      enter() { A.stopMusic(1.4); B.fadeTo(0, 1.2); A.say('see_you', 3); },
      update(dt) { t += dt; if (B.op <= 0.001 && !G.video.paused) B.pause(); },
      render() {
        const c = G.c;
        G.fallbackBG(t);
        const lg = G.img.logo;
        const a = RX.clamp(t / 0.6, 0, 1);
        if (lg) {
          c.globalAlpha = a;
          c.drawImage(lg, Math.round((W - lg.width) / 2), 200);
          c.globalAlpha = 1;
          G.e.globalAlpha = a * (0.5 + 0.3 * Math.sin(t * 2));
          if (G.img.logoGlow) G.e.drawImage(G.img.logoGlow, Math.round((W - lg.width) / 2), 200);
          G.e.globalAlpha = 1;
        }
        G.text(c, 'THANK YOU FOR PLAYING!', W / 2, 310, { s: 1, color: WHITE, align: 'center', alpha: a, glow: MAG, glowAlpha: 0.5 });
        G.text(c, 'SEE YOU NEXT TIME!', W / 2, 326, { s: 1, color: '#ffc0f0', align: 'center', alpha: RX.clamp((t - 0.6) / 0.6, 0, 1) });
        if (t > 2 && Math.sin(t * 4) > -0.3) G.text(c, 'PRESS ANY KEY TO PLAY AGAIN', W / 2, 420, { color: '#7a80b0', align: 'center' });
      },
      key(ev) {
        if (ev.type !== 'down' || ev.repeat || t < 1.0) return;
        A.sfx('ok');
        M.go('title', {}, 'curtain');
      },
    };
  });
})(window.RX);
