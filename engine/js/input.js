'use strict';
/* RhythMAX — keyboard input. Physical key codes (layout independent), event timestamps for judging. */
(function (RX) {
  const I = (RX.input = { held: new Set() });
  const ACT = {
    ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down',
    Enter: 'ok', NumpadEnter: 'ok', Space: 'space', Escape: 'back', Backspace: 'back',
    Tab: 'sort', KeyF: 'fav', KeyR: 'retry', KeyP: 'pause',
  };
  const PREVENT = new Set(['Space', 'Tab', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Backspace', 'Enter', 'NumpadEnter']);
  function stamp(e) {
    const now = performance.now();
    const ts = e.timeStamp;
    // DOMHighResTimeStamp on the performance.now() timeline; fall back if a browser reports something else
    if (typeof ts !== 'number' || ts <= 0 || ts > now + 50 || now - ts > 1000) return now;
    return ts;
  }
  I.init = function () {
    window.addEventListener('keydown', (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const lane = RX.LANE_CODES.indexOf(e.code);
      if (PREVENT.has(e.code) || lane >= 0) e.preventDefault();
      if (!e.repeat) I.held.add(e.code);
      const ev = { type: 'down', code: e.code, key: e.key, lane, action: ACT[e.code] || null, repeat: e.repeat, t: stamp(e), shift: e.shiftKey };
      if (RX.main) RX.main.key(ev);
    }, true);
    window.addEventListener('keyup', (e) => {
      I.held.delete(e.code);
      const lane = RX.LANE_CODES.indexOf(e.code);
      if (lane >= 0 || PREVENT.has(e.code)) e.preventDefault();
      if (RX.main) RX.main.key({ type: 'up', code: e.code, lane, action: ACT[e.code] || null, repeat: false, t: stamp(e) });
    }, true);
    // a click also works on the "press any key" screens (the game itself is keyboard only)
    window.addEventListener('pointerdown', () => {
      const s = RX.main && RX.main.screen;
      if (s && (s.name === 'boot' || s.name === 'goodbye') && s.key && !RX.main.transitioning) {
        s.key({ type: 'down', code: 'Pointer', key: '', lane: -1, action: 'ok', repeat: false, t: performance.now() });
      }
    });
    window.addEventListener('blur', () => { I.held.clear(); if (RX.main) RX.main.blur(); });
    document.addEventListener('visibilitychange', () => { if (document.hidden) { I.held.clear(); if (RX.main) RX.main.blur(); } });
  };
  I.laneHeld = (lane) => I.held.has(RX.LANE_CODES[lane]);
})(window.RX);
