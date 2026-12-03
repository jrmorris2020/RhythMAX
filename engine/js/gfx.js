'use strict';
/* RhythMAX — graphics: layered canvases, sharp scaling, bloom layers, pixel font, primitives, sprites, particles. */
(function (RX) {
  const W = RX.W, H = RX.H;
  const G = (RX.gfx = {});

  G.init = function () {
    G.stage = document.getElementById('stage');
    G.view = document.getElementById('cv-main');
    G.glowA = document.getElementById('cv-glow-a');
    G.glowB = document.getElementById('cv-glow-b');
    G.video = document.getElementById('bga');
    G.dim = document.getElementById('bga-dim');
    G.main = document.createElement('canvas');
    G.main.width = W;
    G.main.height = H;
    G.c = G.main.getContext('2d');
    G.glowA.width = W;
    G.glowA.height = H;
    G.glowB.width = W;
    G.glowB.height = H;
    G.e = G.glowA.getContext('2d');
    G.eB = G.glowB.getContext('2d');
    G.vctx = G.view.getContext('2d');
    [G.c, G.e, G.eB, G.vctx].forEach((x) => (x.imageSmoothingEnabled = false));
    G.amb = document.getElementById('ambient');
    if (G.amb) {
      G.amb.width = 24;
      G.amb.height = 43;
      G.actx = G.amb.getContext('2d');
      G.actx.imageSmoothingEnabled = true;
      G.actx.imageSmoothingQuality = 'high';
    }
    G.frameNo = 0;
    G.video.muted = true;
    G.video.playsInline = true;
    G.video.setAttribute('playsinline', '');
    G.video.setAttribute('muted', '');
    window.addEventListener('resize', G.resize);
    G.resize();
    G.applyBloom();
  };
  // bloom quality: 2 = both blur layers, 1 = small blur only, 0 = none (the GPU cost of large blurs adds up on slow machines)
  G.applyBloom = function () {
    const b = RX.settings.bloom;
    G.glowA.style.display = b >= 1 ? '' : 'none';
    G.glowB.style.display = b >= 2 ? '' : 'none';
    G.applyAmbient();
  };

  G.resize = function () {
    const ww = window.innerWidth, wh = window.innerHeight;
    let h = wh, w = (h * 9) / 16;
    if (w > ww) { w = ww; h = (w * 16) / 9; }
    w = Math.max(90, Math.floor(w));
    h = Math.max(160, Math.floor(h));
    const st = G.stage.style;
    st.width = w + 'px';
    st.height = h + 'px';
    st.left = Math.floor((ww - w) / 2) + 'px';
    st.top = Math.floor((wh - h) / 2) + 'px';
    const dpr = window.devicePixelRatio || 1;
    const k = Math.max(1, Math.ceil((h * dpr) / H));
    if (G.view.width !== W * k) {
      G.view.width = W * k;
      G.view.height = H * k;
      G.vctx = G.view.getContext('2d');
      G.vctx.imageSmoothingEnabled = false;
    }
    G.k = k;
    G.cssScale = h / H;
    G.glowA.style.filter = 'blur(' + (1.3 * G.cssScale).toFixed(2) + 'px) brightness(1.3)';
    G.glowB.style.filter = 'blur(' + (6.5 * G.cssScale).toFixed(2) + 'px) brightness(1.15)';
    if (G.amb) {
      const aw = Math.min(ww + 80, Math.round(w * 2.6)), ah = Math.round(h * 1.04);
      const as = G.amb.style;
      as.width = aw + 'px';
      as.height = ah + 'px';
      as.left = Math.round((ww - aw) / 2) + 'px';
      as.top = Math.round((wh - ah) / 2) + 'px';
      G.ambOn = ww - w > 60;
      G.applyAmbient();
    }
  };
  G.applyAmbient = function () {
    if (G.amb) G.amb.style.display = G.ambOn && RX.settings.bloom >= 2 ? '' : 'none';
  };

  G.begin = function () {
    for (const x of [G.c, G.e]) {
      x.setTransform(1, 0, 0, 1, 0, 0);
      x.globalAlpha = 1;
      x.globalCompositeOperation = 'source-over';
      x.clearRect(0, 0, W, H);
    }
  };

  G.end = function () {
    const v = G.vctx;
    v.clearRect(0, 0, G.view.width, G.view.height);
    v.drawImage(G.main, 0, 0, G.view.width, G.view.height);
    if (RX.settings.bloom >= 2) {
      G.eB.clearRect(0, 0, W, H);
      G.eB.drawImage(G.glowA, 0, 0);
    }
    // ambient light: refreshed 20 times a second from the video + game picture
    G.frameNo++;
    if (G.actx && G.ambOn && RX.settings.bloom >= 2 && G.frameNo % 3 === 0) {
      const a = G.actx, vid = G.video, aw = G.amb.width, ah = G.amb.height;
      a.filter = 'none';
      a.globalAlpha = 1;
      a.fillStyle = '#05030c';
      a.fillRect(0, 0, aw, ah);
      a.filter = 'blur(1px)';
      const op = RX.bga ? RX.bga.op : 0;
      if (op > 0.01 && vid.style.display !== 'none' && vid.readyState >= 2) {
        a.globalAlpha = op;
        try { a.drawImage(vid, 0, 0, aw, ah); } catch (e) { /* ignore */ }
      }
      a.globalAlpha = 1;
      a.drawImage(G.main, 0, 0, aw, ah);
    }
  };

  // fade the bloom layer by a = 0..1 (used under full-screen overlays, which only darken the main canvas)
  G.dimGlow = function (a) {
    if (a <= 0) return;
    const e = G.e;
    e.save();
    e.setTransform(1, 0, 0, 1, 0, 0);
    e.globalCompositeOperation = 'destination-out';
    e.globalAlpha = RX.clamp(a, 0, 1);
    e.fillStyle = '#000';
    e.fillRect(0, 0, W, H);
    e.restore();
  };

  // ------------------------------------------------------------------ images
  G.img = {};
  G.loadImage = function (name, src) {
    return new Promise((resolve) => {
      const im = new Image();
      im.onload = () => { G.img[name] = im; resolve(im); };
      im.onerror = () => { RX.warn('image failed', src); resolve(null); };
      im.src = src;
    });
  };

  // ------------------------------------------------------------------ primitives (crisp, integer)
  G.rect = function (ctx, x, y, w, h, col) {
    ctx.fillStyle = col;
    ctx.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h));
  };
  G.hline = function (ctx, x0, x1, y, col) {
    ctx.fillStyle = col;
    const a = Math.round(Math.min(x0, x1)), b = Math.round(Math.max(x0, x1));
    ctx.fillRect(a, Math.round(y), b - a + 1, 1);
  };
  G.vline = function (ctx, x, y0, y1, col) {
    ctx.fillStyle = col;
    const a = Math.round(Math.min(y0, y1)), b = Math.round(Math.max(y0, y1));
    ctx.fillRect(Math.round(x), a, 1, b - a + 1);
  };
  G.line = function (ctx, x0, y0, x1, y1, col, th) {
    // Bresenham with square brush
    ctx.fillStyle = col;
    th = th || 1;
    x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
    const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0);
    const sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
    let err = dx + dy, n = 0;
    const o = (th / 2) | 0;
    for (;;) {
      ctx.fillRect(x0 - o, y0 - o, th, th);
      if ((x0 === x1 && y0 === y1) || ++n > 4000) break;
      const e2 = 2 * err;
      if (e2 >= dy) { err += dy; x0 += sx; }
      if (e2 <= dx) { err += dx; y0 += sy; }
    }
  };
  G.frame = function (ctx, x, y, w, h, col) {
    G.hline(ctx, x, x + w - 1, y, col);
    G.hline(ctx, x, x + w - 1, y + h - 1, col);
    G.vline(ctx, x, y, y + h - 1, col);
    G.vline(ctx, x + w - 1, y, y + h - 1, col);
  };
  G.circle = function (ctx, cx, cy, r, col, filled) {
    ctx.fillStyle = col;
    cx = Math.round(cx); cy = Math.round(cy); r = Math.max(0, Math.round(r));
    if (filled) {
      for (let dy = -r; dy <= r; dy++) {
        const dx = Math.floor(Math.sqrt(r * r - dy * dy + r * 0.8));
        ctx.fillRect(cx - dx, cy + dy, dx * 2 + 1, 1);
      }
      return;
    }
    let x = r, y = 0, e = 1 - r;
    while (x >= y) {
      ctx.fillRect(cx + x, cy + y, 1, 1); ctx.fillRect(cx - x, cy + y, 1, 1);
      ctx.fillRect(cx + x, cy - y, 1, 1); ctx.fillRect(cx - x, cy - y, 1, 1);
      ctx.fillRect(cx + y, cy + x, 1, 1); ctx.fillRect(cx - y, cy + x, 1, 1);
      ctx.fillRect(cx + y, cy - x, 1, 1); ctx.fillRect(cx - y, cy - x, 1, 1);
      y++;
      if (e < 0) e += 2 * y + 1; else { x--; e += 2 * (y - x) + 1; }
    }
  };
  // neon panel: translucent body, 1px border, corner brackets, optional glow
  G.panel = function (ctx, x, y, w, h, opt) {
    opt = opt || {};
    x = Math.round(x); y = Math.round(y); w = Math.round(w); h = Math.round(h);
    ctx.fillStyle = opt.fill || 'rgba(6,4,20,0.78)';
    ctx.fillRect(x, y, w, h);
    const b = opt.border || 'rgba(120,130,200,0.55)';
    G.frame(ctx, x, y, w, h, b);
    G.hline(ctx, x + 1, x + w - 2, y + 1, 'rgba(255,255,255,0.08)');
    const c = opt.corner || '#19e6ff';
    const L = opt.cl || 6;
    for (const [cx, cy, sx, sy] of [[x, y, 1, 1], [x + w - 1, y, -1, 1], [x, y + h - 1, 1, -1], [x + w - 1, y + h - 1, -1, -1]]) {
      G.hline(ctx, cx, cx + sx * (L - 1), cy, c);
      G.vline(ctx, cx, cy, cy + sy * (L - 1), c);
      if (opt.glow !== false) {
        G.hline(G.e, cx, cx + sx * (L - 1), cy, c);
        G.vline(G.e, cx, cy, cy + sy * (L - 1), c);
      }
    }
    if (opt.glowBorder) G.frame(G.e, x, y, w, h, opt.glowBorder);
  };

  // ------------------------------------------------------------------ pixel font
  const FONT = RX.FONT5x7;
  const glyphCache = new Map();
  function fillKey(f) { return Array.isArray(f) ? f.join('>') : String(f); }
  function makeGlyph(ch, s, fill, outline, ow) {
    const rows = FONT[ch] || FONT[' '];
    const o = outline ? ow : 0;
    const cw = 5 * s + 2 * o, chh = 7 * s + 2 * o;
    const fc = document.createElement('canvas');
    fc.width = cw; fc.height = chh;
    const fx = fc.getContext('2d');
    if (Array.isArray(fill)) {
      const gr = fx.createLinearGradient(0, o, 0, o + 7 * s);
      fill.forEach((c, i) => gr.addColorStop(fill.length === 1 ? 0 : i / (fill.length - 1), c));
      fx.fillStyle = gr;
    } else fx.fillStyle = fill;
    for (let r = 0; r < 7; r++) for (let c = 0; c < 5; c++) if (rows[r][c] === '#') fx.fillRect(o + c * s, o + r * s, s, s);
    let oc = null;
    if (outline) {
      oc = document.createElement('canvas');
      oc.width = cw; oc.height = chh;
      const ox = oc.getContext('2d');
      ox.fillStyle = outline;
      for (let r = 0; r < 7; r++) for (let c = 0; c < 5; c++) if (rows[r][c] === '#') ox.fillRect(c * s, r * s, s + 2 * o, s + 2 * o);
    }
    return { fill: fc, outline: oc, o: o };
  }
  G.glyph = function (ch, s, fill, outline, ow) {
    const key = ch + '|' + s + '|' + fillKey(fill) + '|' + (outline || '') + '|' + (ow || 0);
    let g = glyphCache.get(key);
    if (!g) {
      g = makeGlyph(ch, s, fill, outline, ow || Math.max(1, Math.min(2, s)));
      if (glyphCache.size > 3000) glyphCache.clear();
      glyphCache.set(key, g);
    }
    return g;
  };
  G.textWidth = function (str, s) { s = s || 1; return str.length ? str.length * 6 * s - s : 0; };
  /* opt: s (scale), color (string or [top..bottom]), outline (color), ow, align, glow (color), alpha, spacing */
  G.text = function (ctx, str, x, y, opt) {
    opt = opt || {};
    str = String(str).toUpperCase();
    const s = opt.s || 1;
    const sp = (opt.spacing == null ? 1 : opt.spacing) * s;
    const adv = 5 * s + sp;
    const w = str.length ? str.length * adv - sp : 0;
    let x0 = Math.round(opt.align === 'center' ? x - w / 2 : opt.align === 'right' ? x - w : x);
    const y0 = Math.round(y);
    const fill = opt.color || '#ffffff';
    const outline = opt.outline || null;
    const ow = opt.ow || Math.max(1, Math.min(2, s));
    const a0 = ctx.globalAlpha;
    if (opt.alpha != null) ctx.globalAlpha = a0 * opt.alpha;
    if (outline) {
      for (let i = 0; i < str.length; i++) {
        const ch = str[i];
        if (ch === ' ') continue;
        const g = G.glyph(ch, s, fill, outline, ow);
        ctx.drawImage(g.outline, x0 + i * adv - g.o, y0 - g.o);
      }
    }
    for (let i = 0; i < str.length; i++) {
      const ch = str[i];
      if (ch === ' ') continue;
      const g = G.glyph(ch, s, fill, outline, ow);
      ctx.drawImage(g.fill, x0 + i * adv - g.o, y0 - g.o);
    }
    if (opt.glow) {
      const ea = G.e.globalAlpha;
      G.e.globalAlpha = ea * (opt.alpha != null ? opt.alpha : 1) * (opt.glowAlpha != null ? opt.glowAlpha : 1);
      for (let i = 0; i < str.length; i++) {
        const ch = str[i];
        if (ch === ' ') continue;
        const g = G.glyph(ch, s, opt.glow, null, 0);
        G.e.drawImage(g.fill, x0 + i * adv, y0);
      }
      G.e.globalAlpha = ea;
    }
    ctx.globalAlpha = a0;
    return w;
  };

  // ------------------------------------------------------------------ sprites
  // notes.png rows: 0 quarter, 1 eighth, 2 twelfth, 3 sixteenth, 4 other, 5 receptor, 6 receptor pressed; cols L D U R
  G.note = function (ctx, q, dir, x, y, alpha) {
    const im = G.img.notes;
    if (!im) return;
    if (alpha != null) { const a = ctx.globalAlpha; ctx.globalAlpha = a * alpha; ctx.drawImage(im, dir * 32, q * 32, 32, 32, Math.round(x) - 16, Math.round(y) - 16, 32, 32); ctx.globalAlpha = a; return; }
    ctx.drawImage(im, dir * 32, q * 32, 32, 32, Math.round(x) - 16, Math.round(y) - 16, 32, 32);
  };
  G.burst = function (ctx, colorRow, frame, x, y, scale) {
    const im = G.img.burst;
    if (!im || frame < 0 || frame > 7) return;
    const sz = Math.round(64 * (scale || 1));
    ctx.drawImage(im, frame * 64, colorRow * 64, 64, 64, Math.round(x - sz / 2), Math.round(y - sz / 2), sz, sz);
  };

  // ------------------------------------------------------------------ particles (screen-space sparks)
  G.parts = [];
  G.spark = function (x, y, vx, vy, life, col, size, grav) {
    if (G.parts.length > 600) G.parts.shift();
    G.parts.push({ x, y, vx, vy, life, t: 0, col, size: size || 1, grav: grav == null ? 120 : grav });
  };
  G.sparkBurst = function (x, y, n, col, speed, life) {
    for (let i = 0; i < n; i++) {
      const a = Math.random() * Math.PI * 2;
      const v = (0.35 + Math.random() * 0.65) * (speed || 120);
      G.spark(x, y, Math.cos(a) * v, Math.sin(a) * v, (life || 0.45) * (0.6 + Math.random() * 0.6), col, Math.random() < 0.3 ? 2 : 1);
    }
  };
  G.updateParts = function (dt) {
    const P = G.parts;
    for (let i = P.length - 1; i >= 0; i--) {
      const p = P[i];
      p.t += dt;
      if (p.t >= p.life) { P.splice(i, 1); continue; }
      p.vy += p.grav * dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.vx *= 1 - 2.2 * dt;
    }
  };
  G.drawParts = function () {
    const c = G.c, e = G.e;
    for (const p of G.parts) {
      const a = 1 - p.t / p.life;
      c.globalAlpha = a;
      e.globalAlpha = a;
      c.fillStyle = p.col;
      e.fillStyle = p.col;
      const x = Math.round(p.x), y = Math.round(p.y);
      c.fillRect(x, y, p.size, p.size);
      e.fillRect(x, y, p.size, p.size);
    }
    c.globalAlpha = 1;
    e.globalAlpha = 1;
  };

  // ------------------------------------------------------------------ backgrounds
  // starfield + slow neon grid used behind menus when no video is available
  const stars = [];
  for (let i = 0; i < 140; i++) stars.push([Math.random() * W, Math.random() * H, Math.random(), Math.random() * 6.28]);
  G.fallbackBG = function (t) {
    const c = G.c;
    const gr = c.createLinearGradient(0, 0, 0, H);
    gr.addColorStop(0, '#05030f');
    gr.addColorStop(0.6, '#120a30');
    gr.addColorStop(1, '#22104a');
    c.fillStyle = gr;
    c.fillRect(0, 0, W, H);
    for (const s of stars) {
      const b = 0.35 + 0.65 * Math.abs(Math.sin(t * (0.6 + s[2]) + s[3]));
      c.fillStyle = 'rgba(200,210,255,' + (b * (0.3 + s[2] * 0.7)).toFixed(3) + ')';
      c.fillRect(Math.round(s[0]), Math.round(s[1]), 1, 1);
    }
  };
  // diagonal electric scan lines for menus
  G.menuOverlay = function (t, strength) {
    const c = G.c;
    const s = strength == null ? 1 : strength;
    const gr = c.createLinearGradient(0, 0, 0, H);
    gr.addColorStop(0, 'rgba(3,2,12,' + (0.55 * s) + ')');
    gr.addColorStop(0.5, 'rgba(3,2,12,' + (0.25 * s) + ')');
    gr.addColorStop(1, 'rgba(3,2,12,' + (0.65 * s) + ')');
    c.fillStyle = gr;
    c.fillRect(0, 0, W, H);
  };
})(window.RX);
