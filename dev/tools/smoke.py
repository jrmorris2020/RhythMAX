import asyncio, sys, json, time
from playwright.async_api import async_playwright

URL = sys.argv[1]
OUT = sys.argv[2]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True)
        pg = await b.new_page(viewport={'width': 540, 'height': 960})
        logs = []
        pg.on('console', lambda m: logs.append(f'[{m.type}] {m.text}'))
        pg.on('pageerror', lambda e: logs.append(f'[pageerror] {e}'))
        await pg.goto(URL)
        await pg.wait_for_function('window.RX && RX.main && RX.main.loading && RX.main.loading.done', timeout=30000)
        print(await pg.evaluate('''() => ({songs: RX.data.songs.map(s=>s.id), errors: RX.data.errors, voices: Object.keys(RX.audio.voices).length,
            canH264: document.createElement('video').canPlayType('video/mp4; codecs="avc1.640028"'),
            canAAC: document.createElement('audio').canPlayType('audio/mp4; codecs="mp4a.40.2"'),
            imgs: Object.keys(RX.gfx.img)})'''))
        await pg.wait_for_timeout(500)
        await pg.screenshot(path=OUT + '/01_boot.png')
        for l in logs: print(l)
        await b.close()

asyncio.run(main())
