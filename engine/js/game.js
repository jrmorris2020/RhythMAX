'use strict';
/* RhythMAX — gameplay. */
(function (RX) {
  const G = RX.gfx, A = RX.audio;
  const W = RX.W, H = RX.H;
  const RY = 548;                                   // receptor line
  const LX = [45, 83, 121, 159, 201, 239, 277, 315]; // lane centres
  const PADS = [[26, 152], [182, 152]];              // x, width of each 4-lane pad
  const BASE_PX = 150;                               // px per second at speed 1.0
  const LEAD = 2.8;                                  // seconds before song time 0
  const JNAME = ['PERFECT', 'GREAT', 'GOOD', 'BAD', 'MISS'];
  const JCOL = [['#ffffff', '#b8fbff', '#19d0ff'], ['#ffffff', '#c0ffc8', '#30e070'], ['#fffbe0', '#ffd23f', '#ff9a2a'],
    ['#ffe0ea', '#ff7aa0', '#d02a5a'], ['#e8e0ff', '#a090c8', '#5a4a80']];
  const VALUE = [1.0, 0.7, 0.4, 0.1, 0];
  const LIFE = [1.0, 0.6, 0.1, -3, -6];
  const GAUGE = [1.25, 0.8, 0.3, 0, 0];
  const QCOL = ['#ff3a7a', '#2aa8ff', '#b45aff', '#ffd23f', '#46ff9a'];
  const HAND = ['#19e6ff', '#ff2bd6'];
  const MILESTONES = [[50, 'combo_50'], [100, 'combo_100'], [200, 'combo_200'], [300, 'combo_300'], [400, 'combo_400'],
    [500, 'combo_500'], [600, 'combo_600'], [700, 'combo_700'], [800, 'combo_800'], [900, 'combo_900'], [1000, 'combo_1000']];

  class Game {
    constructor(song, diff, opts) {
      this.song = song;
      this.diff = diff;
      this.level = song.charts[diff].level;
      this.opts = opts;
      this.auto = !!opts.auto;
      this.offset = (opts.offset || 0) / 1000;
      this.vel = BASE_PX * opts.speed;
      const js = RX.judgeScale();
      this.win = { perfect: RX.WINDOWS.perfect * js, great: RX.WINDOWS.great * js, good: RX.WINDOWS.good * js, bad: RX.WINDOWS.bad * js };
      this.notes = RX.data.prepare(song, diff, opts.mod, (Date.now() & 0xffff) + 7);
      this.byLane = [[], [], [], [], [], [], [], []];
      this.notes.forEach((n) => this.byLane[n.lane].push(n));
      this.ptr = [0, 0, 0, 0, 0, 0, 0, 0];
      this.holds = this.notes.filter((n) => n.hold).length;
      this.total = this.notes.length + this.holds;
      this.unit = this.total ? 1e6 / this.total : 0;
      const lastEnd = this.notes.reduce((m, n) => Math.max(m, n.endT), 0);
      this.endT = song.end > 0 ? Math.max(song.end, lastEnd + 1.0) : lastEnd + 2.5;
      this.firstT = this.notes.length ? this.notes[0].t : 0;
      this.counts = [0, 0, 0, 0, 0];
      this.hok = 0;
      this.hng = 0;
      this.combo = 0;
      this.maxCombo = 0;
      this.base = 0;
      this.bonus = 0;
      this.life = 50;
      this.gauge = 0;
      this.burst = null;
      this.bursts = 0;
      this.justBursts = 0;
      this.active = [];
      this.pressed = [false, false, false, false, false, false, false, false];
      this.autoRelease = [0, 0, 0, 0, 0, 0, 0, 0];
      this.flash = [-9, -9, -9, -9, -9, -9, -9, -9];
      this.fx = [];        // explosions {lane,t0,row,scale}
      this.texts = [];     // small floating texts at receptors (OK / NG)
      this.jdisp = null;   // {j, t0, fs}
      this.comboT = -9;
      this.banner = null;  // {text, sub, t0, col}
      this.milestone = 0;
      this.danger = false;
      this.dangerVoiceT = -99;
      this.recoverVoiceT = -99;
      this.voiceStage = 0;
      this.phase = 'intro';
      this.paused = false;
      this.pauseSel = 0;
      this.countdown = 0;
      this.failed = false;
      this.cleared = false;
      this.endAt = 0;
      this.t = -LEAD;
      this.clock = new A.SongClock(A.el);
      this.videoStarted = false;
      this.gaugeShake = -9;
      this.voiceReady = false;
    }

    // ---------------------------------------------------------------- lifecycle
    start() {
      A.mode = 'game';
      A.onFadeOut = null;            // cancel any menu-music fade callback
      A.vol = A.target = 0;
      A.el.volume = 0;
      A.setSrc(this.song.base + this.song.audio);
      A.el.pause();
      this.clock.startLeadIn(LEAD, 0);
      if (this.song.mv && RX.settings.bga > 0) {
        RX.bga.set(this.song.base + this.song.mv);
        RX.bga.pauseAt(Math.max(0, this.song.mvOffset));
        RX.bga.opacity(RX.settings.bga / 100);
      } else RX.bga.hide();
      this.t = -LEAD;
      this.voiceStage = 0;
      G.parts.length = 0;
    }
    songTimeAt(perf) { return this.clock.time(perf) - this.offset; }

    // ---------------------------------------------------------------- input
    key(ev) {
      if (this.paused) return this.pauseKey(ev);
      if (ev.type === 'down' && !ev.repeat && (ev.action === 'back' || ev.action === 'pause')) {
        if (this.phase === 'intro' || this.phase === 'play') this.pause();
        return;
      }
      if (this.phase !== 'intro' && this.phase !== 'play') return;
      if (ev.lane >= 0 && !this.auto) {
        if (ev.type === 'down' && !ev.repeat) this.press(ev.lane, this.songTimeAt(ev.t));
        else if (ev.type === 'up') this.release(ev.lane, this.songTimeAt(ev.t));
      } else if (ev.code === 'Space' && ev.type === 'down' && !ev.repeat) this.trigger(this.songTimeAt(ev.t));
    }
    press(lane, t) {
      this.pressed[lane] = true;
      this.flash[lane] = this.t;
      // re-grab an active hold in this lane
      for (const n of this.active) if (n.lane === lane) { n.rel = -1; return; }
      const L = this.byLane[lane];
      let i = this.ptr[lane];
      while (i < L.length && L[i].state !== 0) i++;
      this.ptr[lane] = i;
      const n = L[i];
      if (!n) return;
      const d = t - n.t;
      if (d < -this.win.bad) return;
      const a = Math.abs(d);
      const j = a <= this.win.perfect ? 0 : a <= this.win.great ? 1 : a <= this.win.good ? 2 : 3;
      this.judge(n, j, d);
    }
    release(lane, t) {
      this.pressed[lane] = false;
      for (const n of this.active) if (n.lane === lane && n.rel < 0) n.rel = t;
    }

    // ---------------------------------------------------------------- judgement
    judge(n, j, d) {
      n.state = j === 4 ? 2 : 1;
      n.judge = j;
      n.dt = d;
      this.counts[j]++;
      const inBurst = this.burst && this.t < this.burst.endT;
      if (j <= 2) {
        this.combo++;
        this.comboT = this.t;
      } else this.combo = 0;
      this.maxCombo = Math.max(this.maxCombo, this.combo);
      this.base += this.unit * VALUE[j];
      if (inBurst) this.bonus += this.unit * VALUE[j] * 0.5;
      this.addLife(LIFE[j]);
      if (!this.burst) this.gauge = Math.min(100, this.gauge + GAUGE[j]);
      this.jdisp = { j, t0: this.t, fs: j >= 1 && j <= 3 ? (d < 0 ? 'FAST' : 'SLOW') : null };
      if (j <= 2) {
        const row = inBurst ? 5 : n.q;
        this.fx.push({ lane: n.lane, t0: this.t, row, scale: j === 0 ? 1.0 : 0.8 });
        if (j === 0) G.sparkBurst(LX[n.lane], RY, inBurst ? 10 : 5, inBurst ? '#ffe070' : QCOL[n.q], 140, 0.4);
        if (inBurst && Math.random() < 0.5) this.zap(n.lane);
        if (RX.settings.clap) A.sfx('clap');
      }
      if (n.hold) {
        if (j <= 3) { n.hstate = 1; n.rel = this.auto ? -1 : (RX.input.laneHeld(n.lane) ? -1 : this.t); this.active.push(n); }
        else this.endHold(n, false, true);
      }
      this.checkMilestone();
    }
    endHold(n, ok, silent) {
      n.hstate = ok ? 2 : 3;
      const i = this.active.indexOf(n);
      if (i >= 0) this.active.splice(i, 1);
      const inBurst = this.burst && this.t < this.burst.endT;
      if (ok) {
        this.hok++;
        this.combo++;
        this.comboT = this.t;
        this.maxCombo = Math.max(this.maxCombo, this.combo);
        this.base += this.unit;
        if (inBurst) this.bonus += this.unit * 0.5;
        this.addLife(1.0);
        if (!this.burst) this.gauge = Math.min(100, this.gauge + 1);
        this.texts.push({ x: LX[n.lane], t0: this.t, s: 'OK', col: '#7fffb0' });
        this.fx.push({ lane: n.lane, t0: this.t, row: 4, scale: 0.9 });
        this.checkMilestone();
      } else {
        this.hng++;
        this.combo = 0;
        this.addLife(-4);
        if (!silent) this.texts.push({ x: LX[n.lane], t0: this.t, s: 'NG', col: '#ff6a8a' });
      }
    }
    addLife(v) {
      this.life = RX.clamp(this.life + v, 0, 100);
    }
    checkMilestone() {
      for (let k = this.milestone; k < MILESTONES.length; k++) {
        if (this.combo >= MILESTONES[k][0]) {
          this.milestone = k + 1;
          if (!A.say(MILESTONES[k][1], 1)) A.sayNext(MILESTONES[k][1], 1);   // a burst call-out is talking: say it right after
          this.banner = { text: MILESTONES[k][0] + ' COMBO!', sub: null, t0: this.t, col: '#ffd23f', small: true };
          A.sfx('combo');
        } else break;
      }
    }
    // MAX BURST (space bar)
    trigger(t) {
      if (this.burst && this.t < this.burst.endT) return;
      if (this.gauge < 100) { A.sfx('denyburst'); this.gaugeShake = this.t; return; }
      const tm = this.song.timing;
      const b = tm.beatOf(t);
      const nearest = Math.round(b);
      const off = Math.abs(t - tm.timeOf(nearest));
      const just = off <= 0.07;
      const len = just ? 24 : 16;
      this.burst = { t0: this.t, endT: tm.timeOf(b + len), just, len };
      this.bursts++;
      if (just) this.justBursts++;
      this.gauge = 0;
      A.sfx('burst');
      A.say(just ? 'just_burst' : 'burst', 3);
      this.banner = { text: just ? 'JUST BURST!' : 'MAX BURST!', sub: just ? 'x1.5 SCORE / 24 BEATS' : 'x1.5 SCORE / 16 BEATS', t0: this.t, col: '#ffe070' };
      for (let l = 0; l < 8; l++) G.sparkBurst(LX[l], RY, 6, '#ffe070', 180, 0.5);
    }
    zap(lane) {
      const other = (lane + 1 + Math.floor(Math.random() * 7)) % 8;
      this.fx.push({ zap: true, a: lane, b: other, t0: this.t, seed: Math.random() * 1e6 });
    }

    // ---------------------------------------------------------------- pause
    pause() {
      if (this.paused) return;
      this.paused = true;
      this.pauseSel = 0;
      this.clock.pause();
      RX.bga.pause();
      A.sfx('back');
      A.say('pause', 2);
      for (let l = 0; l < 8; l++) this.pressed[l] = false;
    }
    pauseKey(ev) {
      if (ev.type !== 'down' || this.countdown > 0) return;
      if (ev.action === 'up') { this.pauseSel = (this.pauseSel + 2) % 3; A.sfx('move'); }
      else if (ev.action === 'down') { this.pauseSel = (this.pauseSel + 1) % 3; A.sfx('move'); }
      else if (ev.action === 'back' && !ev.repeat) this.resumeCountdown();
      else if ((ev.action === 'ok' || ev.code === 'Space') && !ev.repeat) {
        if (this.pauseSel === 0) { this.resumeCountdown(); return; }
        A.sfx('ok');
        if (this.pauseSel === 1) RX.main.go('game', { song: this.song, diff: this.diff, opts: Object.assign({}, this.opts, { retry: true }) }, 'curtain');
        else RX.main.go('songselect', {}, 'curtain');
      }
    }
    resumeCountdown() { this.countdown = 1.5; A.sfx('ok'); A.say('here_we_go', 2); }
    blur() { if ((this.phase === 'intro' || this.phase === 'play') && !this.paused) this.pause(); }

    // ---------------------------------------------------------------- update
    update(dt, now) {
      if (this.paused) {
        if (this.countdown > 0) {
          this.countdown -= dt;
          if (this.countdown <= 0) {
            this.countdown = 0;
            this.paused = false;
            this.clock.resume();
            if (this.t >= this.song.mvOffset * -1 && this.videoStarted) RX.bga.play();
            // re-sync held keys; an active hold whose key was let go during the pause counts as released now
            for (let l = 0; l < 8; l++) this.pressed[l] = RX.input.laneHeld(l);
            for (const n of this.active) if (!this.auto && n.rel < 0 && !RX.input.laneHeld(n.lane)) n.rel = this.t;
          }
        }
        return;
      }
      this.clock.update(now);
      const t = this.songTimeAt(now);
      this.t = t;
      // announcer during the lead-in: "Are you ready?" ... "Let's go!" (retry: "Do your best!")
      if (this.voiceStage === 0 && t >= -LEAD + 0.3) { this.voiceStage = 1; A.say(this.opts.retry ? 'ganbatte' : 'are_you_ready', 2); }
      else if (this.voiceStage === 1 && t >= -0.6) { this.voiceStage = 2; A.say('lets_go', 2); }
      if (this.phase === 'intro' && t >= this.firstT - 0.5) this.phase = 'play';
      // video
      if (this.song.mv && RX.settings.bga > 0) {
        const vt = t + this.song.mvOffset;
        if (!this.videoStarted && vt >= 0 && this.clock.state !== 'lead') { this.videoStarted = true; RX.bga.play(); }
        if (this.videoStarted && this.phase !== 'ended') {
          if (!this.mvClock) this.mvClock = (perf) => this.songTimeAt(perf) + this.song.mvOffset;
          RX.bga.sync(vt, this.mvClock);
        }
      }
      if (this.phase === 'intro' || this.phase === 'play') {
        if (this.auto) this.autoplay(t, dt);
        this.missCheck(t);
        this.holdCheck(t);
        if (this.burst && t >= this.burst.endT) this.burst = null;
        if (!this.voiceReady && this.gauge >= 100 && !this.burst) { this.voiceReady = true; A.say('burst_ready', 2); }
        if (this.gauge < 100) this.voiceReady = false;
        // danger
        if (this.life < 25 && !this.danger) {
          this.danger = true;
          if (t - this.dangerVoiceT > 25) { this.dangerVoiceT = t; A.say('dont_give_up', 2); }
        } else if (this.life > 40 && this.danger) {
          this.danger = false;
          if (t - this.recoverVoiceT > 25) { this.recoverVoiceT = t; A.say('keep_it_up', 1); }
        }
        if (this.life <= 0 && this.opts.fail && !this.auto) this.fail();
        else if (t >= this.endT) this.clear();
      } else if (this.phase === 'ended') {
        if (now >= this.endAt) {
          const res = this.result();
          RX.main.go('results', { game: this, res }, 'iris');
          this.phase = 'done';
        }
      }
      G.updateParts(dt);
      if (this.banner && !this.banner.hold && t - this.banner.t0 > 1.6) this.banner = null;
    }
    autoplay(t, dt) {
      for (let l = 0; l < 8; l++) {
        const L = this.byLane[l];
        let i = this.ptr[l];
        while (i < L.length && L[i].state !== 0) i++;
        this.ptr[l] = i;
        const n = L[i];
        if (n && t >= n.t) {
          this.pressed[l] = true;
          this.flash[l] = t;
          this.judge(n, 0, 0);
          this.autoRelease[l] = n.hold ? n.endT : t + 0.07;
        }
        if (this.pressed[l] && t > this.autoRelease[l]) {
          let holding = false;
          for (const h of this.active) if (h.lane === l) holding = true;
          if (!holding) this.pressed[l] = false;
        }
      }
      if (this.gauge >= 100 && !this.burst) {
        // autoplay fires the burst exactly on the next beat
        const tm = this.song.timing;
        const nb = Math.ceil(tm.beatOf(t));
        if (tm.timeOf(nb) - t < Math.max(0.02, (dt || 0) * 1.2)) this.trigger(tm.timeOf(nb));
      }
    }
    missCheck(t) {
      const lim = this.win.bad;
      for (let l = 0; l < 8; l++) {
        const L = this.byLane[l];
        let i = this.ptr[l];
        while (i < L.length) {
          const n = L[i];
          if (n.state !== 0) { i++; continue; }
          if (t - n.t > lim) { this.judge(n, 4, t - n.t); i++; continue; }
          break;
        }
        this.ptr[l] = i;
      }
    }
    holdCheck(t) {
      for (let k = this.active.length - 1; k >= 0; k--) {
        const n = this.active[k];
        if (t >= n.endT) { this.endHold(n, true); continue; }
        if (this.auto) continue;
        if (n.rel >= 0) {
          if (n.endT - n.rel <= 0.15) continue;        // released in the final grace window: still OK at the end
          if (t - n.rel > 0.18) this.endHold(n, false);
        }
      }
    }
    fail() {
      if (this.phase === 'ended') return;
      this.failed = true;
      this.phase = 'ended';
      this.endAt = performance.now() + 3600;
      A.fadeTo(0, 1.4);
      A.sfx('fail');
      A.say('stage_failed', 3);
      this.banner = { text: 'STAGE BREAK', sub: null, t0: this.t, col: '#ff4a6a', hold: true };
      RX.bga.fadeOut(1.4);
    }
    clear() {
      if (this.phase === 'ended') return;
      this.cleared = true;
      this.phase = 'ended';
      this.endAt = performance.now() + 3400;
      A.fadeTo(0, 1.6);
      RX.bga.fadeOut(1.6);
      const ap = this.counts[1] + this.counts[2] + this.counts[3] + this.counts[4] + this.hng === 0;
      const fc = this.counts[3] + this.counts[4] + this.hng === 0;
      if (ap) { this.banner = { text: 'ALL PERFECT', sub: null, t0: this.t, col: '#ff2bd6', hold: true, rainbow: true }; A.say('all_perfect', 3); }
      else if (fc) { this.banner = { text: 'FULL COMBO', sub: null, t0: this.t, col: '#ffd23f', hold: true, rainbow: true }; A.say('full_combo', 3); }
      else { this.banner = { text: 'STAGE CLEAR', sub: null, t0: this.t, col: '#19e6ff', hold: true }; A.say('stage_clear', 3); }
      A.sfx('clear');
    }
    result() {
      const acc = this.total ? (this.base / 1e6) * 100 : 0;
      const ap = this.counts[1] + this.counts[2] + this.counts[3] + this.counts[4] + this.hng === 0 && !this.failed;
      const fc = this.counts[3] + this.counts[4] + this.hng === 0 && !this.failed;
      let grade;
      if (this.failed) grade = 'F';
      else if (ap) grade = 'SSS';
      else if (acc >= 98) grade = 'SS';
      else if (acc >= 95) grade = 'S';
      else if (acc >= 90) grade = 'A';
      else if (acc >= 80) grade = 'B';
      else if (acc >= 70) grade = 'C';
      else grade = 'D';
      const mods = [this.opts.mod === 1 ? 'MIRROR' : this.opts.mod === 2 ? 'RANDOM' : '', 'x' + this.opts.speed.toFixed(2).replace(/0$/, '')].filter(Boolean).join(' ');
      return {
        score: Math.round(this.base + this.bonus), base: Math.round(this.base), bonus: Math.round(this.bonus), acc: Math.floor(acc * 100 + 1e-6) / 100, grade,
        combo: this.maxCombo, p: this.counts[0], g: this.counts[1], go: this.counts[2], b: this.counts[3], m: this.counts[4],
        hok: this.hok, hng: this.hng, fc, ap, cleared: !this.failed, date: RX.dateStr(), mods, bursts: this.bursts, just: this.justBursts,
      };
    }

    // ---------------------------------------------------------------- rendering
    render() {
      const c = G.c, e = G.e, t = this.t;
      const tm = this.song.timing;
      const beatF = tm.beatOf(t);
      const beatPulse = Math.exp(-((beatF - Math.floor(beatF)) * 60 / tm.bpmAt(beatF)) / 0.12);
      const inBurst = this.burst && t < this.burst.endT;
      // lane backdrop
      for (let p = 0; p < 2; p++) {
        const [x, w] = PADS[p];
        const gr = c.createLinearGradient(0, 0, 0, H);
        gr.addColorStop(0, 'rgba(2,1,10,0.30)');
        gr.addColorStop(0.7, 'rgba(2,1,10,0.62)');
        gr.addColorStop(1, 'rgba(2,1,10,0.80)');
        c.fillStyle = gr;
        c.fillRect(x, 0, w, H);
        const edge = inBurst ? '#ffd23f' : HAND[p];
        G.vline(c, x - 1, 0, H, edge);
        G.vline(c, x + w, 0, H, edge);
        e.globalAlpha = 0.45 + 0.4 * beatPulse;
        G.vline(e, x - 1, 0, H, edge);
        G.vline(e, x + w, 0, H, edge);
        e.globalAlpha = 1;
        for (let k = 1; k < 4; k++) G.vline(c, x + k * 38, 0, H, 'rgba(140,150,255,0.10)');
      }
      // beat & bar lines
      const vis = (RY + 40) / this.vel;
      const b0 = Math.ceil(tm.beatOf(t - 0.1));
      const b1 = Math.floor(tm.beatOf(t + vis));
      for (let b = b0; b <= b1; b++) {
        const y = Math.round(RY - (tm.timeOf(b) - t) * this.vel);
        const bar = b % 4 === 0;
        const col = bar ? 'rgba(180,190,255,0.22)' : 'rgba(150,160,255,0.08)';
        for (const [x, w] of PADS) G.hline(c, x, x + w - 1, y, col);
      }
      // key-press lane flashes
      for (let l = 0; l < 8; l++) {
        const a = this.pressed[l] ? 0.55 : Math.max(0, 0.55 - (t - this.flash[l]) * 4);
        if (a > 0.01) {
          const gr = c.createLinearGradient(0, RY - 150, 0, RY + 20);
          const hc = l < 4 ? '25,230,255' : '255,43,214';
          gr.addColorStop(0, 'rgba(' + hc + ',0)');
          gr.addColorStop(1, 'rgba(' + hc + ',' + (0.45 * a).toFixed(3) + ')');
          c.fillStyle = gr;
          c.fillRect(LX[l] - 18, RY - 150, 37, 170);
        }
      }
      // receptors
      for (let l = 0; l < 8; l++) {
        const pressed = this.pressed[l];
        G.note(c, pressed ? 6 : 5, RX.LANE_DIR[l], LX[l], RY);
        if (pressed) G.note(e, 6, RX.LANE_DIR[l], LX[l], RY, 0.8);
        else if (beatPulse > 0.05) G.note(e, 5, RX.LANE_DIR[l], LX[l], RY, beatPulse * 0.5);
      }
      // holds then taps
      const tMax = t + vis;
      for (let l = 0; l < 8; l++) {
        const L = this.byLane[l];
        for (let i = Math.max(0, this.ptr[l] - 8); i < L.length; i++) {
          const n = L[i];
          if (n.t > tMax) break;
          if (!n.hold || n.hstate === 2) continue;
          if (n.endT < t - 0.3) continue;
          this.drawHold(n, t);
        }
      }
      for (let l = 0; l < 8; l++) {
        const L = this.byLane[l];
        for (let i = Math.max(0, this.ptr[l] - 4); i < L.length; i++) {
          const n = L[i];
          if (n.t > tMax) break;
          if (n.state === 1) continue;
          const y = RY - (n.t - t) * this.vel;
          if (y > H + 20) continue;
          const a = n.state === 2 ? 0.35 : 1;
          G.note(c, n.q, RX.LANE_DIR[l], LX[l], y, a);
          if (n.state === 0) G.note(e, n.q, RX.LANE_DIR[l], LX[l], y, 0.32);
        }
      }
      // explosions & zaps
      for (let k = this.fx.length - 1; k >= 0; k--) {
        const f = this.fx[k];
        const age = t - f.t0;
        if (f.zap) {
          if (age > 0.12) { this.fx.splice(k, 1); continue; }
          this.drawZap(f, 1 - age / 0.12);
          continue;
        }
        const fr = Math.floor(age / 0.032);
        if (fr > 7 || age < 0) { this.fx.splice(k, 1); continue; }
        G.burst(c, f.row, fr, LX[f.lane], RY, f.scale);
        G.burst(e, f.row, fr, LX[f.lane], RY, f.scale);
      }
      G.drawParts();
      if (this.burst) this.drawBurstFx(t, inBurst);
      // lane cover
      this.drawCover();
      // receptor floating texts
      for (let k = this.texts.length - 1; k >= 0; k--) {
        const x = this.texts[k];
        const age = t - x.t0;
        if (age > 0.5) { this.texts.splice(k, 1); continue; }
        G.text(c, x.s, x.x, RY - 34 - age * 30, { s: 1, color: x.col, outline: '#05030c', align: 'center', alpha: 1 - age * 2 });
      }
      this.drawHUD(t, beatPulse, inBurst);
      if (this.paused) this.drawPause();
    }
    drawHold(n, t) {
      const c = G.c, e = G.e;
      const x = LX[n.lane];
      let yHead = RY - (n.t - t) * this.vel;
      const yTail = RY - (n.endT - t) * this.vel;
      if (n.hstate === 1) yHead = Math.min(yHead, RY);
      if (yHead < yTail) return;
      const top = Math.max(-20, Math.round(yTail));
      const bot = Math.min(H + 20, Math.round(yHead));
      const dead = n.hstate === 3 || n.state === 2;
      const col = dead ? '#4a4660' : QCOL[n.q];
      const active = n.hstate === 1 && n.rel < 0;
      c.globalAlpha = dead ? 0.6 : 0.85;
      G.rect(c, x - 11, top, 22, bot - top, dead ? '#1c1a28' : '#0a0618');
      G.rect(c, x - 9, top, 18, bot - top, col);
      c.globalAlpha = dead ? 0.5 : 0.55;
      G.rect(c, x - 6, top, 12, bot - top, '#05030c');
      c.globalAlpha = 1;
      G.rect(c, x - 1, top, 2, bot - top, dead ? '#6a6688' : '#ffffff');
      if (!dead) {
        e.globalAlpha = active ? 0.9 : 0.45;
        G.rect(e, x - 2, top, 4, bot - top, col);
        e.globalAlpha = 1;
      }
      // tail cap
      G.rect(c, x - 9, top - 3, 18, 3, col);
      G.rect(c, x - 7, top - 5, 14, 2, col);
      G.rect(c, x - 9, top, 18, 1, '#ffffff');
      if (n.hstate === 1) {
        G.note(c, n.q, RX.LANE_DIR[n.lane], x, RY);
        if (active) {
          G.note(e, n.q, RX.LANE_DIR[n.lane], x, RY, 0.9);
          if (Math.random() < 0.5) G.spark(x + (Math.random() - 0.5) * 14, RY - 8, (Math.random() - 0.5) * 60, -60 - Math.random() * 90, 0.3, QCOL[n.q], 1, 60);
        }
      }
    }
    // MAX BURST: shockwave + flash when it fires, electricity crawling along the pad edges while it lasts
    drawBurstFx(t, inBurst) {
      const c = G.c, e = G.e;
      const age = t - this.burst.t0;
      if (age >= 0 && age < 0.6) {
        const k = age / 0.6;
        const R = 24 + RX.ease.out(k) * 420;
        c.globalAlpha = 1 - k;
        G.circle(c, W / 2, 600, R, '#fff6c0', false);
        G.circle(c, W / 2, 600, R * 0.8, '#ffd23f', false);
        c.globalAlpha = 1;
        e.globalAlpha = 1 - k;
        G.circle(e, W / 2, 600, R, '#ffd23f', false);
        e.globalAlpha = 1;
        if (RX.settings.flashes && age < 0.18) {
          e.globalAlpha = 0.45 * (1 - age / 0.18);
          G.rect(e, 0, 0, W, H, this.burst.just ? '#fff2a0' : '#ffd23f');
          e.globalAlpha = 1;
        }
      }
      if (!inBurst) return;
      const r = RX.rng(((Math.floor(t * 24) + 1) * 2654435761) >>> 0);
      for (const [x, w] of PADS) {
        for (const ex of [x - 1, x + w]) {
          if (r() > 0.6) continue;
          let y = r() * (H - 120) + 50, px = ex;
          const seg = (24 + r() * 60) / 5;
          c.globalAlpha = 0.85;
          for (let k = 0; k < 5; k++) {
            const nx = ex + (r() - 0.5) * 9, ny = y + seg;
            G.line(c, px, y, nx, ny, '#fff6c0');
            G.line(e, px, y, nx, ny, '#ffd23f', 2);
            px = nx;
            y = ny;
          }
          c.globalAlpha = 1;
        }
      }
    }
    drawZap(f, a) {
      const r = RX.rng(f.seed);
      const x0 = LX[f.a], x1 = LX[f.b];
      let px = x0, py = RY;
      const n = 8;
      const c = G.c, e = G.e;
      c.globalAlpha = a;
      for (let i = 1; i <= n; i++) {
        const u = i / n;
        const nx = x0 + (x1 - x0) * u + (i < n ? (r() - 0.5) * 18 : 0);
        const ny = RY - Math.sin(u * Math.PI) * 26 + (i < n ? (r() - 0.5) * 12 : 0);
        G.line(c, px, py, nx, ny, '#fff6c0');
        G.line(e, px, py, nx, ny, '#ffd23f', 2);
        px = nx; py = ny;
      }
      c.globalAlpha = 1;
    }
    drawCover() {
      const cv = RX.settings.cover;
      if (!cv) return;
      const c = G.c;
      const frac = cv === 1 ? 0.25 : cv === 2 ? 0.4 : 0.25;
      for (const [x, w] of PADS) {
        if (cv === 3) {
          const y0 = Math.round(RY - 40 - (RY - 40) * frac);
          G.rect(c, x, y0, w, RY - 40 - y0, '#0a0718');
          G.hline(c, x, x + w - 1, y0, '#ff2bd6');
        } else {
          const y1 = Math.round(RY * frac);
          G.rect(c, x, 0, w, y1, '#0a0718');
          for (let y = 4; y < y1; y += 8) G.hline(c, x + 2, x + w - 3, y, 'rgba(120,110,200,0.12)');
          G.hline(c, x, x + w - 1, y1, '#19e6ff');
          G.hline(G.e, x, x + w - 1, y1, '#19e6ff');
        }
      }
    }
    drawHUD(t, beatPulse, inBurst) {
      const c = G.c, e = G.e;
      // ---- top: title, life bar, score
      G.rect(c, 0, 0, W, 50, 'rgba(3,2,12,0.88)');
      G.hline(c, 0, W, 50, 'rgba(140,150,255,0.35)');
      const dcol = RX.DIFF_COLORS[this.diff];
      G.text(c, RX.DIFF_NAMES[this.diff] + ' ' + this.level, 8, 5, { s: 1, color: dcol, outline: '#05030c', glow: dcol });
      let title = this.song.title.toUpperCase();
      if (title.length > 34) title = title.slice(0, 33) + '~';
      G.text(c, title, W - 8, 5, { s: 1, color: '#d8dcff', align: 'right' });
      // life bar
      const lx = 8, ly = 16, lw = W - 16, lh = 10;
      G.rect(c, lx - 1, ly - 1, lw + 2, lh + 2, '#05030c');
      G.frame(c, lx - 2, ly - 2, lw + 4, lh + 4, this.danger ? '#ff3a5a' : '#6a70b0');
      const fw = Math.round(lw * this.life / 100);
      const segs = Math.floor(fw / 4);
      for (let s = 0; s < segs; s++) {
        const u = s / (lw / 4);
        const colr = this.life < 25 ? '#ff3a5a' : u < 0.3 ? '#ff6a3a' : u < 0.6 ? '#ffd23f' : u < 0.85 ? '#46ff9a' : '#19e6ff';
        G.rect(c, lx + s * 4, ly, 3, lh, colr);
        G.rect(c, lx + s * 4, ly, 3, 2, 'rgba(255,255,255,0.45)');
      }
      e.globalAlpha = this.danger ? 0.5 + 0.5 * Math.abs(Math.sin(t * 6)) : 0.35;
      G.rect(e, lx, ly, fw, lh, this.danger ? '#ff3a5a' : '#46ffb0');
      e.globalAlpha = 1;
      // score & accuracy
      const score = Math.round(this.base + this.bonus);
      G.text(c, RX.pad(score, 7), W - 8, 31, { s: 2, color: ['#ffffff', '#c8d8ff'], outline: '#05030c', align: 'right' });
      const judged = this.counts.reduce((a, b) => a + b, 0) + this.hok + this.hng;
      const accNow = judged ? (this.base / (this.unit * judged)) * 100 : 100;
      G.text(c, accNow.toFixed(2) + '%', 8, 35, { s: 1, color: '#b8c0ff' });
      if (this.auto) G.text(c, 'AUTO PLAY', W / 2, 35, { s: 1, color: '#ffd23f', align: 'center', glow: '#ffd23f', alpha: 0.6 + 0.4 * Math.sin(t * 4) });
      // ---- judgement + combo
      if (this.jdisp) {
        const age = t - this.jdisp.t0;
        if (age < 0.6) {
          const j = this.jdisp.j;
          const y = 236 - (age < 0.05 ? (0.05 - age) * 60 : 0);
          const a = age > 0.45 ? 1 - (age - 0.45) / 0.15 : 1;
          G.text(c, JNAME[j], W / 2, y, { s: 3, color: JCOL[j], outline: '#05030c', align: 'center', alpha: a, glow: JCOL[j][2], glowAlpha: 0.8 });
          if (this.jdisp.fs && RX.settings.fastslow) G.text(c, this.jdisp.fs, W / 2, y + 26, { s: 1, color: this.jdisp.fs === 'FAST' ? '#7fd8ff' : '#ff9a7a', align: 'center', alpha: a });
        }
      }
      if (this.combo >= 4) {
        const age = t - this.comboT;
        const bump = age < 0.08 ? Math.round((0.08 - age) * 50) : 0;
        const cc = inBurst ? ['#fffbe0', '#ffd23f', '#ff8a2a'] : this.combo >= 100 ? ['#ffffff', '#ffe28a', '#ffb02a'] : ['#ffffff', '#c8f4ff', '#6ac8ff'];
        G.text(c, String(this.combo), W / 2, 272 - bump, { s: 5, color: cc, outline: '#05030c', ow: 2, align: 'center', glow: cc[2], glowAlpha: 0.45 });
        G.text(c, 'COMBO', W / 2, 310, { s: 1, color: '#d8dcff', outline: '#05030c', align: 'center' });
      }
      // ---- MAX gauge (bottom)
      const gx = 26, gy = 596, gw = 308, gh = 8;
      const shake = t - this.gaugeShake < 0.25 ? Math.round(Math.sin((t - this.gaugeShake) * 80) * 2) : 0;
      G.rect(c, gx - 2 + shake, gy - 2, gw + 4, gh + 4, '#05030c');
      G.frame(c, gx - 2 + shake, gy - 2, gw + 4, gh + 4, inBurst ? '#ffd23f' : '#6a70b0');
      let gfill;
      if (inBurst) gfill = 1 - (t - this.burst.t0) / Math.max(0.01, this.burst.endT - this.burst.t0);
      else gfill = this.gauge / 100;
      gfill = RX.clamp(gfill, 0, 1);
      const full = !inBurst && this.gauge >= 100;
      const gc = c.createLinearGradient(gx, 0, gx + gw, 0);
      gc.addColorStop(0, '#ff2bd6');
      gc.addColorStop(0.6, '#ffd23f');
      gc.addColorStop(1, '#ffffff');
      c.fillStyle = gc;
      c.fillRect(gx + shake, gy, Math.round(gw * gfill), gh);
      if (full || inBurst) {
        e.globalAlpha = full ? 0.5 + 0.5 * Math.abs(Math.sin(t * 8)) : 0.8;
        e.fillStyle = '#ffd23f';
        e.fillRect(gx, gy, Math.round(gw * gfill), gh);
        e.globalAlpha = 1;
      }
      G.text(c, 'MAX', gx, gy - 11, { s: 1, color: '#ffd23f', outline: '#05030c' });
      if (full) G.text(c, 'PRESS SPACE!', W / 2, gy - 12, { s: 1, color: ['#ffffff', '#ffd23f'], outline: '#05030c', align: 'center', alpha: 0.5 + 0.5 * Math.abs(Math.sin(t * 6)), glow: '#ffd23f' });
      else if (inBurst) G.text(c, this.burst.just ? 'JUST BURST x1.5' : 'MAX BURST x1.5', W / 2, gy - 12, { s: 1, color: ['#fffbe0', '#ffd23f'], outline: '#05030c', align: 'center', glow: '#ffd23f' });
      // ---- progress
      const prog = RX.clamp(t / this.endT, 0, 1);
      G.rect(c, 0, H - 4, W, 4, 'rgba(3,2,12,0.8)');
      G.rect(c, 0, H - 3, Math.round(W * prog), 2, '#19e6ff');
      G.rect(e, 0, H - 3, Math.round(W * prog), 2, '#19e6ff');
      // key labels under the receptors at the start of the song
      if (t < 2.0) {
        const ka = t < 1.2 ? 1 : RX.clamp((2.0 - t) / 0.8, 0, 1);
        for (let l = 0; l < 8; l++) G.text(c, RX.LANE_KEYS[l], LX[l], RY + 21, { s: 1, color: l < 4 ? '#b8fbff' : '#ffc0f0', outline: '#05030c', align: 'center', alpha: ka });
      }
      // ---- danger vignette
      if (this.danger && this.phase !== 'ended') {
        const a = 0.25 + 0.2 * Math.abs(Math.sin(t * 5));
        e.globalAlpha = a;
        G.rect(e, 0, 0, 4, H, '#ff2a4a');
        G.rect(e, W - 4, 0, 4, H, '#ff2a4a');
        e.globalAlpha = 1;
      }
      // ---- intro: title card + READY / GO
      if (t < 0.4) {
        const a = RX.clamp((0.4 - t) / 0.4, 0, 1) * RX.clamp((t + LEAD) / 0.3, 0, 1);
        if (t < -0.9) {
          G.panel(c, 30, 140, 300, 74, { fill: 'rgba(5,3,16,0.85)', corner: RX.DIFF_COLORS[this.diff] });
          G.text(c, this.song.title.length > 28 ? this.song.title.slice(0, 27) + '~' : this.song.title, W / 2, 154, { s: 1, color: '#ffffff', align: 'center' });
          G.text(c, this.song.artist, W / 2, 168, { s: 1, color: '#b8c0ff', align: 'center' });
          G.text(c, RX.DIFF_NAMES[this.diff] + '  LV.' + this.level, W / 2, 186, { s: 2, color: ['#ffffff', RX.DIFF_COLORS[this.diff]], outline: '#05030c', align: 'center', glow: RX.DIFF_COLORS[this.diff] });
        } else if (t < -0.25) {
          G.text(c, 'READY', W / 2, 200, { s: 5, color: ['#ffffff', '#b8fbff', '#19d0ff'], outline: '#05030c', ow: 2, align: 'center', glow: '#19e6ff', alpha: 0.6 + 0.4 * Math.abs(Math.sin(t * 9)) });
        } else {
          const u = (t + 0.25) / 0.65;
          G.text(c, 'GO!', W / 2, 196 - u * 10, { s: 6, color: ['#ffffff', '#ffe28a', '#ff8a2a'], outline: '#05030c', ow: 2, align: 'center', glow: '#ffd23f', alpha: a });
        }
      }
      // ---- banners
      if (this.banner) {
        const b = this.banner;
        const age = t - b.t0;
        const dur = b.hold ? 99 : 1.4;
        if (age < dur) {
          const ina = RX.clamp(age / 0.15, 0, 1);
          const outa = b.hold ? 1 : RX.clamp((dur - age) / 0.3, 0, 1);
          const a = ina * outa;
          const y = b.small ? 150 : 180;
          const bh = b.small ? 26 : 44;
          const slide = (1 - RX.ease.out(ina)) * W;
          c.globalAlpha = a * 0.85;
          G.rect(c, -slide, y, W, bh, 'rgba(5,3,16,0.85)');
          c.globalAlpha = 1;
          G.hline(c, -slide, W - slide, y, b.col);
          G.hline(c, -slide, W - slide, y + bh - 1, b.col);
          e.globalAlpha = a;
          G.hline(e, -slide, W - slide, y, b.col);
          G.hline(e, -slide, W - slide, y + bh - 1, b.col);
          e.globalAlpha = 1;
          const cols = b.rainbow ? ['#ffffff', '#ffd23f', '#ff2bd6'] : ['#ffffff', b.col];
          G.text(c, b.text, W / 2 + slide, y + (b.small ? 6 : 8), { s: b.small ? 2 : 3, color: cols, outline: '#05030c', align: 'center', glow: b.col, alpha: a });
          if (b.sub) G.text(c, b.sub, W / 2 + slide, y + 32, { s: 1, color: '#fff2c0', align: 'center', alpha: a });
        }
      }
    }
    drawPause() {
      const c = G.c;
      G.rect(c, 0, 0, W, H, 'rgba(2,1,8,0.72)');
      G.dimGlow(0.75);
      if (this.countdown > 0) {
        const n = Math.ceil(this.countdown / 0.5);
        G.text(c, String(n), W / 2, 260, { s: 8, color: ['#ffffff', '#b8fbff', '#19d0ff'], outline: '#05030c', ow: 2, align: 'center', glow: '#19e6ff' });
        return;
      }
      G.e.clearRect(70, 200, 220, 170);
      G.panel(c, 70, 200, 220, 170, { corner: '#ff2bd6', fill: 'rgba(6,4,20,0.95)' });
      G.text(c, 'PAUSE', W / 2, 216, { s: 3, color: ['#ffffff', '#ffc0f0'], outline: '#05030c', align: 'center', glow: '#ff2bd6' });
      const items = ['RESUME', 'RESTART', 'QUIT TO SONG SELECT'];
      items.forEach((s, i) => {
        const sel = i === this.pauseSel;
        const y = 266 + i * 30;
        if (sel) { G.rect(c, 84, y - 6, 192, 19, 'rgba(25,230,255,0.18)'); G.text(c, '▶', 92, y, { color: '#19e6ff', glow: '#19e6ff' }); }
        G.text(c, s, W / 2, y, { s: 1, color: sel ? '#ffffff' : '#9aa0d0', align: 'center' });
      });
      G.text(c, '▲▼ SELECT   ENTER OK   ESC RESUME', W / 2, 352, { s: 1, color: '#7a80b0', align: 'center' });
    }
  }
  RX.Game = Game;
  RX.GAME_LAYOUT = { RY, LX, PADS };
})(window.RX);
