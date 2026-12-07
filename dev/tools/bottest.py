# Plays a chart with an in-page bot (exact timestamps) and checks every judgement count.
#   [RX_SONG=<song id>] python3 bottest.py <url> <out dir> <diff>
import asyncio, os, sys, json
from playwright.async_api import async_playwright

URL, OUT, DIFF = sys.argv[1], sys.argv[2], sys.argv[3]
SONG = os.environ.get('RX_SONG', 'youkai_mountain')  # song id to play: RX_SONG=draculas_castle python3 ...
NAV = {'easy': ['ArrowUp'], 'normal': [], 'hard': ['ArrowDown'], 'lunatic': ['ArrowDown', 'ArrowDown']}

BOT = r'''
(() => {
  const g = RX.main.screen.game;
  const notes = g.notes;
  // plan: pick notes with room around them in their lane for late hits / misses
  const byLane = {};
  notes.forEach((n, i) => { (byLane[n.lane] = byLane[n.lane] || []).push(n); });
  const gapAfter = new Map(), gapBefore = new Map();
  for (const L of Object.values(byLane)) L.forEach((n, k) => {
    gapAfter.set(n, k + 1 < L.length ? L[k + 1].t - n.endT : 99);
    gapBefore.set(n, k > 0 ? n.t - L[k - 1].endT : 99);
  });
  const plan = [];
  const expect = { p: 0, g: 0, go: 0, b: 0, m: 0, hok: 0, hng: 0 };
  let holdNG = false, k = 0;
  for (const n of notes) {
    k++;
    let off = 0, kind = 'p';
    const roomy = gapAfter.get(n) > 0.45 && gapBefore.get(n) > 0.45;
    if (!n.hold && roomy && k % 29 === 0) kind = 'm';
    else if (!n.hold && roomy && k % 17 === 0) { off = 0.105; kind = 'go'; }
    else if (!n.hold && roomy && k % 11 === 0) { off = -0.140; kind = 'b'; }
    else if (k % 7 === 0) { off = 0.062; kind = 'g'; }
    else if (k % 5 === 0) { off = -0.020; kind = 'p'; }
    let rel = n.hold ? n.endT + 0.03 : n.t + off + 0.05;
    if (n.hold && !holdNG && n.endT - n.t > 0.8) { holdNG = true; rel = n.t + (n.endT - n.t) / 2; n.__ng = true; }
    expect[kind]++;
    if (n.hold) { if (kind === 'm') expect.hng++; else if (n.__ng) expect.hng++; else expect.hok++; }
    if (kind !== 'm') plan.push({ n, at: n.t + off, rel });
  }
  window.__expect = expect;
  window.__planned = plan.length;
  const now0 = performance.now();
  const perfOf = (st) => { const now = performance.now(); return now + (st - g.songTimeAt(now)) * 1000; };
  let idx = 0;
  const pending = [];
  // schedule each event a little ahead of time; it carries its exact timestamp
  window.__botIv = setInterval(() => {
    if (RX.main.screen.game !== g || g.phase === 'ended' || g.phase === 'done') { clearInterval(window.__botIv); return; }
    if (g.paused) return;
    const st = g.songTimeAt(performance.now());
    while (idx < plan.length && plan[idx].at < st + 0.25) {
      const e = plan[idx++];
      const tDown = perfOf(e.at), tUp = perfOf(e.rel);
      const code = RX.LANE_CODES[e.n.lane];
      setTimeout(() => RX.main.key({ type: 'down', code, key: '', lane: e.n.lane, action: null, repeat: false, t: tDown }), Math.max(0, tDown - performance.now() + 1));
      setTimeout(() => { RX.input.held.delete(code); RX.main.key({ type: 'up', code, lane: e.n.lane, action: null, repeat: false, t: tUp }); }, Math.max(0, tUp - performance.now() + 1));
      // held state for hold logic (laneHeld)
      setTimeout(() => RX.input.held.add(code), Math.max(0, tDown - performance.now()));
    }
    // MAX BURST exactly on a beat when the gauge is full
    if (g.gauge >= 100 && !g.burst && !window.__burstArmed) {
      window.__burstArmed = true;
      const tm = g.song.timing;
      const nb = Math.ceil(tm.beatOf(st + 0.1));
      const tb = perfOf(tm.timeOf(nb));
      setTimeout(() => { RX.main.key({ type: 'down', code: 'Space', key: ' ', lane: -1, action: 'space', repeat: false, t: tb }); window.__burstArmed = false; }, Math.max(0, tb - performance.now() + 1));
    }
  }, 30);
})();
'''


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True)
        ctx = await b.new_context(viewport={'width': 540, 'height': 960})
        pg = await ctx.new_page()
        logs = []
        pg.on('console', lambda m: logs.append(f'[{m.type}] {m.text}'))
        pg.on('pageerror', lambda e: logs.append(f'[pageerror] {e}'))
        await pg.goto(URL)
        await pg.wait_for_function('RX.main.loading && RX.main.loading.done', timeout=30000)

        async def key(k, wait=350):
            await pg.keyboard.press(k)
            await pg.wait_for_timeout(wait)

        for k in ['Enter', 'Enter', 'Enter', 'Enter']:
            await key(k, 900)
        await pg.evaluate(f"RX.ui.diff = 'normal'; RX.ui.song = '{SONG}'")
        await key('Escape', 900)
        await key('Enter', 900)
        for k in NAV[DIFF]:
            await key(k, 300)
        await key('Enter', 500)
        assert not await pg.evaluate('RX.settings.auto')
        await key('Enter', 100)
        await pg.wait_for_function("RX.main.screen && RX.main.screen.name === 'game'", timeout=5000)
        assert await pg.evaluate('[RX.main.screen.game.song.id, RX.main.screen.game.diff]') == [SONG, DIFF], 'wrong song or difficulty selected'
        await pg.wait_for_timeout(300)
        await pg.evaluate(BOT)
        print('planned presses', await pg.evaluate('window.__planned'), 'expect', await pg.evaluate('window.__expect'))
        await pg.wait_for_function("RX.main.screen && RX.main.screen.name === 'results'", timeout=240000, polling=250)
        await pg.wait_for_timeout(4500)
        await pg.screenshot(path=f'{OUT}/bot_{SONG}_{DIFF}_results.png')
        res = await pg.evaluate('''() => { const s = RX.main.screen; return {res: s.res, saved: s.saved, mode: RX.scores.mode(), stored: RX.scores.list(s.played.song.id, s.played.diff).length}; }''')
        exp = await pg.evaluate('window.__expect')
        r = res['res']
        got = {'p': r['p'], 'g': r['g'], 'go': r['go'], 'b': r['b'], 'm': r['m'], 'hok': r['hok'], 'hng': r['hng']}
        print('expected', exp)
        print('got     ', got)
        print('MATCH' if exp == got else 'MISMATCH')
        print(json.dumps(res))
        for l in logs:
            print(l)
        await b.close()

asyncio.run(main())
