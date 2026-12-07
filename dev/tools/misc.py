# Pause/resume, restart, quit, stage break, retry, and the remaining menu screens.
import asyncio, os, sys, json
from playwright.async_api import async_playwright

URL, OUT = sys.argv[1], sys.argv[2]
SONG = os.environ.get('RX_SONG', 'youkai_mountain')  # song id to play: RX_SONG=draculas_castle python3 ...

STATE = '''() => { const s = RX.main.screen; const g = s && s.game; const A = RX.audio; const now = performance.now();
  return g ? {scr: s.name, t: +g.t.toFixed(4), clock: +g.clock.time(now).toFixed(4), el: +A.el.currentTime.toFixed(4), state: g.clock.state,
              elPaused: A.el.paused, paused: g.paused, phase: g.phase, vidPaused: RX.gfx.video.paused, life: g.life, retry: !!g.opts.retry, diff: g.diff}
           : {scr: s && s.name}; }'''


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
        ok = True

        def check(cond, msg):
            nonlocal ok
            print(('PASS ' if cond else 'FAIL ') + msg)
            ok = ok and cond

        async def key(k, wait=350):
            await pg.keyboard.press(k)
            await pg.wait_for_timeout(wait)

        async def st():
            return await pg.evaluate(STATE)

        async def wait_t(x):
            await pg.wait_for_function(f'RX.main.screen.game && RX.main.screen.game.t >= {x}', timeout=60000, polling=10)

        for k in ['Enter', 'Enter', 'Enter', 'Enter']:
            await key(k, 900)
        await pg.evaluate(f"RX.ui.diff = 'normal'; RX.ui.song = '{SONG}'")
        await key('Escape', 900)
        await key('Enter', 900)
        await key('ArrowUp', 300)  # easy
        await key('Enter', 500)
        await key('ArrowUp', 150)
        await key('ArrowRight', 150)  # auto on
        await key('ArrowDown', 150)
        await key('Enter', 100)
        await pg.wait_for_function("RX.main.screen && RX.main.screen.name === 'game'", timeout=5000)

        # ---- pause during lead-in
        await wait_t(-2.0)
        await key('Escape', 50)
        a = await st()
        await pg.wait_for_timeout(1500)
        b1 = await st()
        check(a['paused'] and abs(b1['t'] - a['t']) < 0.002, f"lead-in pause freezes time ({a['t']} -> {b1['t']})")
        await pg.screenshot(path=f'{OUT}/m01_pause_menu.png')
        await key('Enter', 600)
        await pg.screenshot(path=f'{OUT}/m02_countdown.png')
        await pg.wait_for_function('!RX.main.screen.game.paused', timeout=5000, polling=10)
        c0 = await st()
        await pg.wait_for_timeout(500)
        c1 = await st()
        check(abs((c1['t'] - c0['t']) - 0.5) < 0.08 and c1['state'] == 'lead' and c1['elPaused'], f"lead-in continues after resume ({c0['t']} -> {c1['t']}, {c1['state']})")
        await wait_t(1.5)
        d = await st()
        check(d['state'] == 'playing' and abs(d['clock'] - d['el']) < 0.03, f"audio starts on time after lead-in resume (clock {d['clock']} el {d['el']})")

        # ---- pause mid-song
        await wait_t(8.0)
        await key('Escape', 50)
        e0 = await st()
        await pg.wait_for_timeout(1200)
        e1 = await st()
        check(e1['elPaused'] and e1['vidPaused'] and abs(e1['t'] - e0['t']) < 0.002, f"mid-song pause stops audio+video (t {e0['t']} -> {e1['t']})")
        await key('Enter', 50)
        await pg.wait_for_function('!RX.main.screen.game.paused', timeout=5000, polling=10)
        f0 = await st()
        check(abs(f0['t'] - e1['t']) < 0.06, f"resume continues from paused position ({e1['t']} -> {f0['t']})")
        await pg.wait_for_timeout(1500)
        f1 = await st()
        check(f1['state'] == 'playing' and not f1['elPaused'] and abs(f1['clock'] - f1['el']) < 0.03 and not f1['vidPaused'], f"after resume clock tracks audio (clock {f1['clock']} el {f1['el']})")

        # ---- pause -> restart
        await key('Escape', 300)
        await key('ArrowDown', 200)
        await key('Enter', 900)
        g0 = await st()
        check(g0['scr'] == 'game' and g0['retry'] and g0['t'] < -1.5, f"restart from pause ({g0})")
        # ---- pause -> quit
        await wait_t(-1.0)
        await key('Escape', 300)
        await key('ArrowDown', 200)
        await key('ArrowDown', 200)
        await key('Enter', 1200)
        h = await st()
        check(h['scr'] == 'songselect' and await pg.evaluate('RX.audio.mode') == 'preview', f"quit to song select with preview music ({h}, mode {await pg.evaluate('RX.audio.mode')})")

        # ---- stage break on Lunatic with no input
        await key('ArrowDown', 300)
        await key('ArrowDown', 300)
        await key('ArrowDown', 300)
        await key('Enter', 500)
        await key('ArrowUp', 150)
        await key('ArrowRight', 150)  # auto off
        await key('ArrowDown', 150)
        check(not await pg.evaluate('RX.settings.auto'), 'auto turned off')
        await key('Enter', 100)
        await pg.wait_for_function("RX.main.screen && RX.main.screen.name === 'game'", timeout=5000)
        await pg.wait_for_function("RX.main.screen.game && RX.main.screen.game.phase === 'ended'", timeout=60000, polling=50)
        await pg.wait_for_timeout(700)
        await pg.screenshot(path=f'{OUT}/m03_stage_break.png')
        i0 = await st()
        check(i0['life'] == 0, f"life empty at stage break (t {i0['t']})")
        await pg.wait_for_function("RX.main.screen && RX.main.screen.name === 'results'", timeout=10000, polling=50)
        await pg.wait_for_timeout(4200)
        await pg.screenshot(path=f'{OUT}/m04_results_fail.png')
        r = await pg.evaluate('RX.main.screen.res')
        check(r['grade'] == 'F' and r['cleared'] is False, f"failed result is F ({r['grade']}, miss {r['m']})")
        # ---- retry from results
        await key('KeyR', 900)
        j = await st()
        check(j['scr'] == 'game' and j['retry'] and j['diff'] == 'lunatic', f"retry from results ({j['scr']}, retry {j['retry']})")
        await wait_t(-1.0)
        await key('Escape', 300)
        await key('ArrowDown', 200)
        await key('ArrowDown', 200)
        await key('Enter', 1200)
        await key('Escape', 900)   # song select -> channel
        await key('Escape', 900)   # channel -> mode
        check(await pg.evaluate("RX.main.screen.name") == 'mode', 'back to mode select')

        # ---- ranking
        await key('ArrowDown', 300)
        await key('Enter', 900)
        await key('ArrowDown', 300)  # normal? (ranking starts at last diff)
        await pg.screenshot(path=f'{OUT}/m05_ranking.png')
        await key('Escape', 900)
        # ---- options
        await key('ArrowDown', 300)
        await key('Enter', 900)
        await pg.screenshot(path=f'{OUT}/m06_options.png')
        sp0 = await pg.evaluate('RX.settings.speed')
        await key('ArrowRight', 200)
        sp1 = await pg.evaluate('RX.settings.speed')
        check(abs(sp1 - sp0 - 0.25) < 1e-9, f'speed +0.25 ({sp0} -> {sp1})')
        await key('ArrowLeft', 200)
        stored = await pg.evaluate("JSON.parse(localStorage.getItem('rhythmax.settings.v1')).speed")
        check(stored == sp0, f'settings persisted ({stored})')
        # calibrate
        await key('ArrowDown', 200)
        await key('ArrowDown', 200)
        await key('Enter', 1200)
        check(await pg.evaluate("RX.main.screen.name") == 'calibrate', 'calibrate screen')
        # tap along: schedule exact taps 30 ms late relative to the clicks
        await pg.evaluate('''() => { const s = RX.main.screen; }''')
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=f'{OUT}/m07_calibrate.png')
        await key('Escape', 900)
        await key('Escape', 900)
        # how to play pages
        await key('ArrowDown', 300)
        await key('Enter', 900)
        await pg.screenshot(path=f'{OUT}/m08_howto1.png')
        await key('ArrowRight', 400)
        await pg.screenshot(path=f'{OUT}/m09_howto2.png')
        await key('ArrowRight', 400)
        await pg.screenshot(path=f'{OUT}/m10_howto3.png')
        await key('Escape', 900)
        # exit
        await key('ArrowDown', 300)
        await key('Enter', 1500)
        await pg.wait_for_timeout(1600)
        await pg.screenshot(path=f'{OUT}/m11_goodbye.png')
        check(await pg.evaluate("RX.main.screen.name") == 'goodbye', 'goodbye screen')
        await key('Enter', 1200)
        check(await pg.evaluate("RX.main.screen.name") == 'title', 'back to title')
        print('ALL OK' if ok else 'SOME CHECKS FAILED')
        for l in logs:
            print(l)
        await b.close()

asyncio.run(main())
