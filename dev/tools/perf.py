# Measures JS time per frame (update + render) during a dense chart section.
import asyncio, sys, json
from playwright.async_api import async_playwright

URL = sys.argv[1]


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True)
        ctx = await b.new_context(viewport={'width': 1080 * 9 // 16, 'height': 1080})
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(URL)
        await pg.wait_for_function('RX.main.loading && RX.main.loading.done', timeout=30000)
        await pg.keyboard.press('Enter')
        await pg.wait_for_timeout(1500)
        # start a Lunatic autoplay directly at the dense chorus by seeking the lead-in clock
        await pg.evaluate('''() => {
          RX.settings.auto = 1;
          const song = RX.data.byId.youkai_mountain;
          RX.main.go('game', { song, diff: 'lunatic', opts: { speed: 3, mod: 0, auto: true, fail: true, offset: 0 } });
        }''')
        await pg.wait_for_timeout(300)
        await pg.evaluate('''() => {
          const scr = RX.main.screen; const g = scr.game;
          window.__ft = [];
          const u = scr.update.bind(scr), r = scr.render.bind(scr);
          scr.update = (dt, now) => { const a = performance.now(); u(dt, now); window.__ft.push(['u', performance.now() - a]); };
          scr.render = (now) => { const a = performance.now(); r(now); window.__ft.push(['r', performance.now() - a]); };
          let last = performance.now(); window.__raf = [];
          const loop = () => { const n = performance.now(); window.__raf.push(n - last); last = n; if (window.__raf.length < 100000) requestAnimationFrame(loop); };
          requestAnimationFrame(loop);
        }''')
        await pg.wait_for_function('RX.main.screen.game.t > 20', timeout=60000)
        # jump to the chorus (densest part): restart the clock there
        await pg.evaluate('''() => { const g = RX.main.screen.game; window.__ft = []; window.__raf = []; }''')
        await pg.wait_for_timeout(8000)
        res = await pg.evaluate('''() => {
          const u = window.__ft.filter(x => x[0] === 'u').map(x => x[1]).sort((a, b) => a - b);
          const r = window.__ft.filter(x => x[0] === 'r').map(x => x[1]).sort((a, b) => a - b);
          const f = window.__raf.slice().sort((a, b) => a - b);
          const q = (L, p) => L.length ? +L[Math.min(L.length - 1, Math.floor(L.length * p))].toFixed(2) : null;
          return { frames: f.length, raf_med: q(f, 0.5), raf_p95: q(f, 0.95), upd_med: q(u, 0.5), upd_p95: q(u, 0.95), rend_med: q(r, 0.5), rend_p95: q(r, 0.95), rend_max: q(r, 0.999),
                   t: RX.main.screen.game.t, combo: RX.main.screen.game.combo, glyphs: 0 };
        }''')
        print(json.dumps(res))
        print(errs)
        await b.close()

asyncio.run(main())
