'use strict';
/* RhythMAX — song/chart registry, file:// friendly script loader, timing model, chart preparation. */
(function (RX) {
  const D = (RX.data = { songs: [], byId: {}, errors: [], voiceManifest: [] });
  let pendingIndex = null;
  let pendingSong = null;

  // Public API used by the data files in songs/ and voice/
  window.RhythMAX = {
    songIndex(list) { pendingIndex = Array.isArray(list) ? list.slice() : []; },
    song(meta) { pendingSong = meta; },
    chart(songId, diff, data) {
      const s = D.byId[songId];
      if (!s) { D.errors.push('chart for unknown song "' + songId + '"'); return; }
      s.chartData[String(diff).toLowerCase()] = data;
    },
    voiceLines(list) { D.voiceManifest = Array.isArray(list) ? list : []; },
  };

  D.loadScript = function (src) {
    return new Promise((resolve) => {
      const s = document.createElement('script');
      s.src = src;
      s.async = false;
      s.onload = () => resolve(true);
      s.onerror = () => resolve(false);
      document.head.appendChild(s);
    });
  };

  // ------------------------------------------------------------------ timing (BPM changes + stops)
  class Timing {
    constructor(t) {
      t = t || {};
      this.offset = +t.offset || 0;
      let bpms = (t.bpms || [[0, 120]]).map((x) => [+x[0], +x[1]]).filter((x) => isFinite(x[0]) && x[1] > 0);
      bpms.sort((a, b) => a[0] - b[0]);
      if (!bpms.length) bpms = [[0, 120]];
      if (bpms[0][0] > 0) bpms.unshift([0, bpms[0][1]]);
      this.stops = (t.stops || []).map((x) => [+x[0], +x[1]]).filter((x) => isFinite(x[0]) && x[1] > 0).sort((a, b) => a[0] - b[0]);
      this.seg = [];
      let time = this.offset;
      for (let i = 0; i < bpms.length; i++) {
        if (i > 0) time += ((bpms[i][0] - bpms[i - 1][0]) * 60) / bpms[i - 1][1];
        this.seg.push({ b: bpms[i][0], bpm: bpms[i][1], t: time });
      }
    }
    timeOf(beat) {
      let s = this.seg[0];
      for (let i = 1; i < this.seg.length; i++) { if (this.seg[i].b <= beat) s = this.seg[i]; else break; }
      let t = s.t + ((beat - s.b) * 60) / s.bpm;
      for (const st of this.stops) { if (st[0] < beat) t += st[1]; else break; }
      return t;
    }
    beatOf(time) {
      // monotonic inverse by bisection (cheap; used for visuals only)
      let lo = -64, hi = 100000;
      if (this.timeOf(lo) > time) return lo;
      for (let i = 0; i < 48; i++) {
        const m = (lo + hi) / 2;
        if (this.timeOf(m) <= time) lo = m; else hi = m;
      }
      return lo;
    }
    bpmAt(beat) {
      let s = this.seg[0];
      for (let i = 1; i < this.seg.length; i++) { if (this.seg[i].b <= beat) s = this.seg[i]; else break; }
      return s.bpm;
    }
  }
  RX.Timing = Timing;

  function normalizeSong(m, folderId, base) {
    const s = {};
    s.id = String(m.id || folderId);
    if (s.id !== folderId) RX.warn('song id "' + s.id + '" differs from folder "' + folderId + '"; using folder name');
    s.id = folderId;
    s.base = base;
    s.title = String(m.title || folderId);
    s.subtitle = String(m.subtitle || '');
    s.artist = String(m.artist || 'UNKNOWN');
    s.category = (Array.isArray(m.category) ? m.category : [m.category || 'OTHER']).map((x) => String(x).toUpperCase());
    s.bpm = +m.bpm || 120;
    s.bpmDisplay = String(m.bpmDisplay || s.bpm);
    s.timing = new Timing(m.timing || { offset: 0, bpms: [[0, s.bpm]] });
    s.audio = String(m.audio || 'audio.m4a');
    s.mv = m.mv ? String(m.mv) : null;
    s.mvOffset = +m.mvOffset || 0;
    s.jacket = m.jacket ? String(m.jacket) : null;
    s.preview = { start: +(m.preview && m.preview.start) || 0, length: +(m.preview && m.preview.length) || 15 };
    s.end = +m.end || 0;
    s.credits = String(m.credits || '');
    s.charts = {};
    const ch = m.charts || {};
    for (const k of Object.keys(ch)) {
      const d = String(k).toLowerCase();
      s.charts[d] = { file: String(ch[k].file || d + '.chart.js'), level: +ch[k].level || 1 };
    }
    s.chartData = {};
    return s;
  }

  D.loadAll = async function (progress) {
    const okIdx = await D.loadScript('songs/index.js');
    if (!okIdx || !pendingIndex) { D.errors.push('songs/index.js is missing or empty'); return; }
    const ids = pendingIndex;
    for (let i = 0; i < ids.length; i++) {
      const id = String(ids[i]);
      pendingSong = null;
      const base = 'songs/' + id + '/';
      const ok = await D.loadScript(base + 'song.js');
      if (!ok || !pendingSong) { D.errors.push('songs/' + id + '/song.js could not be loaded'); continue; }
      const s = normalizeSong(pendingSong, id, base);
      D.byId[s.id] = s;
      for (const diff of Object.keys(s.charts)) {
        const ok2 = await D.loadScript(base + s.charts[diff].file);
        if (!ok2 || !s.chartData[diff] || !Array.isArray(s.chartData[diff].notes)) {
          D.errors.push('chart ' + id + '/' + s.charts[diff].file + ' could not be loaded');
          delete s.charts[diff];
        }
      }
      if (Object.keys(s.charts).length) D.songs.push(s);
      else { D.errors.push('song ' + id + ' has no playable charts'); delete D.byId[s.id]; }
      if (progress) progress((i + 1) / ids.length);
    }
    const okV = await D.loadScript('voice/lines.js');
    if (!okV) D.errors.push('voice/lines.js could not be loaded (announcer disabled)');
  };

  // ------------------------------------------------------------------ chart preparation
  function quant(beat) {
    const f = ((beat % 1) + 1) % 1;
    const e = 0.003;
    if (f < e || f > 1 - e) return 0;
    if (Math.abs(f - 0.5) < e) return 1;
    if (Math.abs(f - 1 / 3) < e || Math.abs(f - 2 / 3) < e) return 2;
    if (Math.abs(f - 0.25) < e || Math.abs(f - 0.75) < e) return 3;
    return 4;
  }
  RX.quant = quant;
  /* mod: 0 none, 1 mirror, 2 random (per-pad shuffle) */
  D.prepare = function (song, diff, mod, seed) {
    const data = song.chartData[diff];
    let perm = [0, 1, 2, 3, 4, 5, 6, 7];
    if (mod === 1) perm = [7, 6, 5, 4, 3, 2, 1, 0];
    if (mod === 2) {
      const r = RX.rng(seed || 12345);
      const shuffle = (a) => { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
      const L = shuffle([0, 1, 2, 3]);
      const R = shuffle([4, 5, 6, 7]);
      perm = L.concat(R);
      if (r() < 0.5) perm = R.concat(L);
    }
    const notes = [];
    for (const n of data.notes) {
      if (!Array.isArray(n) || n.length < 2) continue;
      const beat = +n[0];
      const ln = n[1] | 0;
      if (!isFinite(beat) || ln < 0 || ln > 7) continue;
      const hb = Math.max(0, +(n[2] || 0));
      const t = song.timing.timeOf(beat);
      notes.push({
        beat, lane: perm[ln], t, hold: hb > 0, endBeat: beat + hb, endT: hb > 0 ? song.timing.timeOf(beat + hb) : t,
        q: quant(beat), state: 0, hstate: 0, rel: -1, judge: -1, dt: 0,
      });
    }
    notes.sort((a, b) => a.t - b.t || a.lane - b.lane);
    return notes;
  };
})(window.RX);
