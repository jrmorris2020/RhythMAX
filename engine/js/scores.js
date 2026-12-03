'use strict';
/* RhythMAX — high scores. Source of truth: localStorage. Mirrored to scores/<songId>.txt via
   (a) File System Access API (Chrome/Edge; folder linked once in OPTIONS) or (b) the optional local server. */
(function (RX) {
  const S = (RX.scores = {
    data: RX.store.get('rhythmax.scores.v1', {}) || {},
    dir: null,
    pendingHandle: null,
    server: false,
    lastError: '',
  });
  S.saveLocal = () => RX.store.set('rhythmax.scores.v1', S.data);
  S.list = (songId, diff) => (S.data[songId] && S.data[songId][diff]) || [];
  S.best = (songId, diff) => S.list(songId, diff)[0] || null;
  S.mode = () => (S.dir ? 'FOLDER' : S.server ? 'SERVER' : 'BROWSER');
  S.modeLabel = () => (S.dir || S.server ? 'SCORES FOLDER' : 'BROWSER ONLY');
  const keyOf = (e) => e.date + '|' + e.score + '|' + e.grade + '|' + e.combo;
  function sortList(L) {
    L.sort((a, b) => b.score - a.score || b.acc - a.acc || (a.date < b.date ? -1 : a.date > b.date ? 1 : 0));
    if (L.length > 10) L.length = 10;
  }

  S.add = function (song, diff, e) {
    const sd = (S.data[song.id] = S.data[song.id] || {});
    const L = (sd[diff] = sd[diff] || []);
    const prev = L.length ? L[0].score : -1;
    L.push(e);
    sortList(L);
    const rank = L.indexOf(e) + 1;
    S.saveLocal();
    S.writeTxt(song);
    return { rank, newRecord: e.score > prev, prevBest: prev };
  };

  // ------------------------------------------------------------------ text format
  function col(s, w, right) {
    s = String(s);
    if (s.length > w) s = s.slice(0, w);
    while (s.length < w) s = right ? ' ' + s : s + ' ';
    return s;
  }
  S.formatTxt = function (song) {
    const sd = S.data[song.id] || {};
    const out = [];
    const bar = '='.repeat(96);
    out.push(bar);
    out.push(' RhythMAX - HIGH SCORES');
    out.push(' ' + song.title.toUpperCase() + '  /  ' + song.artist.toUpperCase());
    out.push(' song id: ' + song.id + '    updated: ' + RX.dateStr());
    out.push(bar);
    const diffs = RX.DIFFS.filter((d) => song.charts[d]).concat(Object.keys(sd).filter((d) => !RX.DIFFS.includes(d)));
    for (const d of diffs) {
      const lv = song.charts[d] ? song.charts[d].level : '?';
      out.push('');
      out.push('[ ' + (RX.DIFF_NAMES[d] || d.toUpperCase()) + '  Lv.' + lv + ' ]');
      const L = sd[d] || [];
      if (!L.length) { out.push('  (no scores yet)'); continue; }
      out.push('  ' + col('#', 3) + col('SCORE', 12) + col('RANK', 6) + col('ACCURACY', 10) + col('COMBO', 7) +
        col('PERFECT GREAT GOOD BAD MISS', 29) + col('HOLD OK/NG', 12) + col('FLAGS', 14) + 'DATE');
      L.forEach((e, i) => {
        const flags = [e.ap ? 'ALL-PERFECT' : e.fc ? 'FULL-COMBO' : '', e.cleared === false ? 'FAILED' : '', e.mods || ''].filter(Boolean).join(' ');
        out.push('  ' + col(i + 1, 3) + col(RX.fmtInt(e.score), 12) + col(e.grade, 6) + col(e.acc.toFixed(2) + '%', 10) +
          col(e.combo, 7) + col([e.p, e.g, e.go, e.b, e.m].map((x, k) => col(x, [7, 5, 4, 3, 4][k])).join(' '), 29) +
          col(e.hok + '/' + e.hng, 12) + col(flags, 14) + e.date);
      });
    }
    out.push('');
    out.push('-'.repeat(96));
    out.push('# Machine-readable copy below (used by RhythMAX to restore scores). Edit at your own risk.');
    out.push('#RXDATA ' + JSON.stringify(sd));
    return out.join('\r\n') + '\r\n';
  };
  S.parseTxt = function (text) {
    const m = /^#RXDATA (.*)$/m.exec(text || '');
    if (!m) return null;
    try { const o = JSON.parse(m[1]); return o && typeof o === 'object' ? o : null; } catch (e) { return null; }
  };
  S.merge = function (songId, incoming) {
    if (!incoming) return false;
    const sd = (S.data[songId] = S.data[songId] || {});
    let changed = false;
    for (const d of Object.keys(incoming)) {
      const L = (sd[d] = sd[d] || []);
      const have = new Set(L.map(keyOf));
      for (const e of incoming[d] || []) {
        if (!e || typeof e.score !== 'number') continue;
        if (!have.has(keyOf(e))) { L.push(e); have.add(keyOf(e)); changed = true; }
      }
      sortList(L);
    }
    if (changed) S.saveLocal();
    return changed;
  };

  // ------------------------------------------------------------------ IndexedDB for the folder handle
  function idb() {
    return new Promise((res, rej) => {
      const r = indexedDB.open('rhythmax', 1);
      r.onupgradeneeded = () => r.result.createObjectStore('kv');
      r.onsuccess = () => res(r.result);
      r.onerror = () => rej(r.error);
    });
  }
  async function idbGet(k) {
    try {
      const db = await idb();
      return await new Promise((res) => {
        const q = db.transaction('kv', 'readonly').objectStore('kv').get(k);
        q.onsuccess = () => res(q.result || null);
        q.onerror = () => res(null);
      });
    } catch (e) { return null; }
  }
  async function idbPut(k, v) {
    try {
      const db = await idb();
      await new Promise((res) => {
        const tx = db.transaction('kv', 'readwrite');
        tx.objectStore('kv').put(v, k);
        tx.oncomplete = () => res(true);
        tx.onerror = () => res(false);
      });
    } catch (e) { /* ignore */ }
  }

  // ------------------------------------------------------------------ folder (File System Access API)
  S.fsSupported = () => typeof window.showDirectoryPicker === 'function';
  S.linkFolder = async function () {
    if (!S.fsSupported()) { S.lastError = 'NOT SUPPORTED IN THIS BROWSER'; return false; }
    try {
      const root = await window.showDirectoryPicker({ id: 'rhythmax-scores', mode: 'readwrite' });
      let dir = root;
      if (root.name.toLowerCase() !== 'scores') dir = await root.getDirectoryHandle('scores', { create: true });
      S.dir = dir;
      S.pendingHandle = null;
      await idbPut('scoresDir', dir);
      await S.syncAll();
      S.lastError = '';
      return true;
    } catch (e) {
      S.lastError = e && e.name === 'AbortError' ? 'CANCELLED' : 'COULD NOT OPEN FOLDER';
      return false;
    }
  };
  S.restoreFolder = async function () {
    if (!S.fsSupported() || !window.indexedDB) return;
    const h = await idbGet('scoresDir');
    if (!h || !h.queryPermission) return;
    try {
      const p = await h.queryPermission({ mode: 'readwrite' });
      if (p === 'granted') { S.dir = h; await S.syncAll(); } else S.pendingHandle = h;
    } catch (e) { /* ignore */ }
  };
  // must be called from inside a key/mouse handler (user activation)
  S.resumeFolderPermission = function () {
    const h = S.pendingHandle;
    if (!h || S.dir || !RX.settings.scoreFiles) return;
    S.pendingHandle = null;
    try {
      h.requestPermission({ mode: 'readwrite' }).then((p) => {
        if (p === 'granted') { S.dir = h; S.syncAll(); }
      }).catch(() => {});
    } catch (e) { /* ignore */ }
  };
  async function readFolder(id) {
    try {
      const fh = await S.dir.getFileHandle(id + '.txt');
      const f = await fh.getFile();
      return await f.text();
    } catch (e) { return null; }
  }
  async function writeFolder(id, text) {
    const fh = await S.dir.getFileHandle(id + '.txt', { create: true });
    const w = await fh.createWritable();
    await w.write(text);
    await w.close();
  }

  // ------------------------------------------------------------------ optional local server (server.py)
  S.detectServer = async function () {
    if (!/^https?:$/.test(location.protocol)) return false;
    try {
      const r = await fetch('api/ping', { cache: 'no-store' });
      if (!r.ok) return false;
      const j = await r.json();
      if (j && j.rhythmax) { S.server = true; await S.syncAll(); return true; }
    } catch (e) { /* not running under server.py */ }
    return false;
  };
  async function readServer(id) {
    try {
      const r = await fetch('scores/' + encodeURIComponent(id) + '.txt', { cache: 'no-store' });
      return r.ok ? await r.text() : null;
    } catch (e) { return null; }
  }
  async function writeServer(id, text) {
    const r = await fetch('api/scores/' + encodeURIComponent(id), { method: 'POST', headers: { 'Content-Type': 'text/plain; charset=utf-8' }, body: text });
    if (!r.ok) throw new Error('server write failed');
  }

  S.writeTxt = function (song) {
    if (!RX.settings.scoreFiles) return Promise.resolve(false);
    const text = S.formatTxt(song);
    const p = S.dir ? writeFolder(song.id, text) : S.server ? writeServer(song.id, text) : null;
    if (!p) return Promise.resolve(false);
    return p.then(() => { S.lastError = ''; return true; }).catch((e) => { S.lastError = 'SCORE FILE WRITE FAILED'; RX.warn(e); return false; });
  };
  S.syncAll = async function () {
    for (const song of RX.data.songs) {
      const text = S.dir ? await readFolder(song.id) : S.server ? await readServer(song.id) : null;
      if (text) S.merge(song.id, S.parseTxt(text));
      await S.writeTxt(song);
    }
  };
  // fallback for browsers without folder access: download the .txt
  S.download = function (song) {
    const blob = new Blob([S.formatTxt(song)], { type: 'text/plain' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = song.id + '.txt';
    document.body.appendChild(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  };
})(window.RX);
