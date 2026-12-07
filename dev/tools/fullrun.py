# Full autoplay run of one chart; checks sync, judgements, clear, results; screenshots along the way.
#   [RX_SONG=<song id>] python3 fullrun.py <url> <out dir> <diff> [screenshot times]
import asyncio, os, sys, json
from playwright.async_api import async_playwright

URL, OUT, DIFF = sys.argv[1], sys.argv[2], sys.argv[3]
SHOTS = [float(x) for x in (sys.argv[4].split(',') if len(sys.argv) > 4 and sys.argv[4] else [])]
SONG = os.environ.get('RX_SONG', 'youkai_mountain')  # song id to play: RX_SONG=draculas_castle python3 ...

NAV = {'easy': ['ArrowUp'], 'normal': [], 'hard': ['ArrowDown'], 'lunatic': ['ArrowDown', 'ArrowDown']}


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
        await pg.evaluate('''() => {
            window.__said = [];
            const orig = RX.audio.say;
            RX.audio.say = function (id, pri) {
                const r = orig.apply(this, arguments);
                const s = RX.main.screen;
                window.__said.push([id, r, s && s.game ? Math.round(s.game.t * 100) / 100 : null, s && s.game ? s.game.combo : null]);
                return r;
            };
        }''')

        async def key(k, wait=350):
            await pg.keyboard.press(k)
            await pg.wait_for_timeout(wait)

        for k in ['Enter', 'Enter', 'Enter', 'Enter']:
            await key(k, 900)
        assert await pg.evaluate("RX.main.screen.name") == 'songselect'
        # reset difficulty to normal first and pick the song
        await pg.evaluate(f"RX.ui.diff = 'normal'; RX.ui.song = '{SONG}'")
        await key('Escape', 900)
        await key('Enter', 900)
        for k in NAV[DIFF]:
            await key(k, 300)
        await key('Enter', 500)
        await key('ArrowUp', 150)
        if not await pg.evaluate('RX.settings.auto'):
            await key('ArrowRight', 150)
        await key('ArrowDown', 150)
        await key('Enter', 100)
        await pg.wait_for_function("RX.main.screen && RX.main.screen.name === 'game'", timeout=5000)
        info = await pg.evaluate('''() => { const g = RX.main.screen.game, tm = g.song.timing;
            return {song: g.song.id, diff: g.diff, auto: g.auto, notes: g.notes.length, holds: g.holds, endT: +g.endT.toFixed(3),
                    tempo: tm.seg.map((x) => [x.b, x.bpm, +x.t.toFixed(4)]), last: +Math.max(...g.notes.map(n => n.endT)).toFixed(3)}; }''')
        print('playing', json.dumps(info))
        assert info['song'] == SONG and info['diff'] == DIFF, 'wrong song or difficulty selected'
        # in-page sync sampler
        await pg.evaluate('''() => {
            window.__sync = []; window.__burst = [];
            const tick = () => {
                const s = RX.main.screen; if (!s || !s.game) return;
                const g = s.game, A = RX.audio, now = performance.now();
                if (g.clock.state === 'playing' && !A.el.paused) window.__sync.push([g.clock.time(now), A.el.currentTime, RX.gfx.video.currentTime]);
                if (g.burst && (!window.__burst.length || window.__burst[window.__burst.length-1][0] !== g.burst.t0)) window.__burst.push([g.burst.t0, g.burst.just, g.burst.len]);
            };
            window.__iv = setInterval(tick, 250);
        }''')
        # capture the first MAX BURST as it fires and while it lasts
        await pg.wait_for_function('RX.main.screen.game && RX.main.screen.game.burst && RX.main.screen.game.t - RX.main.screen.game.burst.t0 > 0.06', timeout=120000, polling=5)
        await pg.screenshot(path=f'{OUT}/{DIFF}_burst_fire.png')
        await pg.wait_for_function('RX.main.screen.game.burst && RX.main.screen.game.t - RX.main.screen.game.burst.t0 > 1.5', timeout=20000, polling=20)
        await pg.screenshot(path=f'{OUT}/{DIFF}_burst_active.png')
        for i, ts in enumerate(SHOTS):
            await pg.wait_for_function(f'RX.main.screen.game && RX.main.screen.game.t >= {ts}', timeout=200000, polling=20)
            await pg.screenshot(path=f'{OUT}/{DIFF}_{i:02d}_{int(ts)}s.png')
        # the clear banner, then the results
        await pg.wait_for_function("RX.main.screen.game && RX.main.screen.game.phase === 'ended'", timeout=240000, polling=50)
        await pg.wait_for_timeout(2400)
        await pg.screenshot(path=f'{OUT}/{DIFF}_clear.png')
        await pg.wait_for_function("RX.main.screen && RX.main.screen.name === 'results'", timeout=240000, polling=200)
        await pg.wait_for_timeout(4500)
        await pg.screenshot(path=f'{OUT}/{DIFF}_results.png')
        res = await pg.evaluate('''() => { const s = RX.main.screen; const g = s.played; return {res: s.res, saved: s.saved, total: g.notes.length, holds: g.holds, endT: g.endT, life: g.life}; }''')
        print(json.dumps(res))
        r = res['res']
        if info['auto']:  # autoplay must be flawless: every note PERFECT, every hold kept, combo = notes + holds
            ok = r['cleared'] and r['p'] == res['total'] and r['g'] + r['go'] + r['b'] + r['m'] == 0 and r['hok'] == res['holds'] and r['hng'] == 0 and r['combo'] == res['total'] + res['holds']
            print('RESULT', 'PASS' if ok else 'FAIL', SONG, DIFF)
        sync = await pg.evaluate('window.__sync')
        bursts = await pg.evaluate('window.__burst')
        errs = [abs(a - b) for a, b, v in sync]
        verrs = [abs(a - v) for a, b, v in sync]
        print('sync samples', len(sync), 'clock-audio max %.1f ms, mean %.1f ms' % (max(errs) * 1000, sum(errs) / len(errs) * 1000))
        print('clock-video max %.1f ms, mean %.1f ms, >60ms: %d' % (max(verrs) * 1000, sum(verrs) / len(verrs) * 1000, sum(1 for x in verrs if x > 0.06)))
        print('bursts', bursts)
        said = await pg.evaluate('window.__said')
        print('voice', json.dumps(said))
        for l in logs:
            print(l)
        await b.close()

asyncio.run(main())
