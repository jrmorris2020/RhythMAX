# Menu flow + short autoplay test with screenshots.
import asyncio, sys, json
from playwright.async_api import async_playwright

URL = sys.argv[1]
OUT = sys.argv[2]
MODE = sys.argv[3] if len(sys.argv) > 3 else 'menus'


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

        async def shot(name, wait=0):
            if wait:
                await pg.wait_for_timeout(wait)
            await pg.screenshot(path=f'{OUT}/{name}.png')

        async def scr():
            return await pg.evaluate('RX.main.screen && RX.main.screen.name')

        await key('Enter', 900)
        print('after boot:', await scr())
        await shot('02_title', 1600)
        await key('Enter', 900)
        print('after title:', await scr())
        await shot('03_mode')
        await key('Enter', 900)
        print('after mode:', await scr())
        await shot('04_channel')
        await key('ArrowRight', 500)
        await shot('04b_channel_cat')
        await key('ArrowLeft', 500)
        await key('Enter', 900)
        print('after channel:', await scr())
        await shot('05_songselect', 700)
        await key('ArrowDown', 400)
        await key('ArrowDown', 400)
        await key('Tab', 300)
        await key('KeyF', 300)
        await shot('06_songselect_hard_sorted_fav')
        await key('KeyF', 300)
        await key('ArrowUp', 400)
        await key('Enter', 600)
        await shot('07_ready_panel')
        # turn AUTO on: rows SPEED, NOTE MOD, AUTO, START (cursor starts on START)
        await key('ArrowUp', 200)
        await key('ArrowRight', 200)
        st = await pg.evaluate('RX.settings.auto')
        print('auto:', st)
        await key('ArrowDown', 200)
        await shot('07b_ready_auto')
        await key('Enter', 100)
        await pg.wait_for_function("RX.main.screen && RX.main.screen.name === 'game'", timeout=5000)
        print('in game')
        await shot('08_game_intro', 600)
        info = []
        for target, name in [(-1.5, '09_ready'), (-0.1, '10_go'), (3.0, '11_play_3s'), (9.0, '12_play_9s'), (16.0, '13_play_16s')]:
            await pg.wait_for_function(f'RX.main.screen.game && RX.main.screen.game.t >= {target}', timeout=60000, polling=10)
            await shot(name)
            info.append(await pg.evaluate('''() => { const g = RX.main.screen.game; const A = RX.audio; const now = performance.now();
                return {t: g.t.toFixed(3), clock: g.clock.time(now).toFixed(3), el: A.el.currentTime.toFixed(3), state: g.clock.state, paused: A.el.paused,
                        vid: RX.gfx.video.currentTime.toFixed(3), vidPaused: RX.gfx.video.paused, combo: g.combo, counts: g.counts.join(','), gauge: g.gauge.toFixed(1)}; }'''))
        for i in info:
            print(i)
        for l in logs:
            print(l)
        await b.close()

asyncio.run(main())
