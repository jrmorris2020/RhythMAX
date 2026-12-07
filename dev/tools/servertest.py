# Server mode: score .txt written by server.py, restored into a fresh browser profile; media seeking; OPFS folder write path.
#   [RX_SONG=<song id>] python3 servertest.py <root of the served copy> <out dir>   (writes a test score into <root>/scores)
import asyncio, sys, json, os
from playwright.async_api import async_playwright

URL = os.environ.get('RX_URL', 'http://127.0.0.1:8168/RhythMAX.html')
ROOT = sys.argv[1]
OUT = sys.argv[2]
SONG = os.environ.get('RX_SONG', 'youkai_mountain')  # song whose score file is written and restored

ENTRY = '''{score: 987654, base: 950000, bonus: 37654, acc: 95.12, grade: 'S', combo: 321, p: 400, g: 30, go: 10, b: 3, m: 5,
            hok: 12, hng: 2, fc: false, ap: false, cleared: true, date: '2026-12-03 12:00', mods: 'x3.5', bursts: 2, just: 1}'''


async def main():
    ok = True

    def check(c, msg):
        nonlocal ok
        print(('PASS ' if c else 'FAIL ') + msg)
        ok = ok and c

    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True)
        logs = []
        # ---- profile 1: detect server, add a score, check the file on disk
        ctx = await b.new_context(viewport={'width': 540, 'height': 960})
        pg = await ctx.new_page()
        pg.on('console', lambda m: logs.append(f'[{m.type}] {m.text}'))
        pg.on('pageerror', lambda e: logs.append(f'[pageerror] {e}'))
        await pg.goto(URL)
        await pg.wait_for_function('RX.main.loading && RX.main.loading.done', timeout=30000)
        check(await pg.evaluate('RX.scores.server') is True, 'server detected')
        await pg.evaluate(f"RX.scores.add(RX.data.byId['{SONG}'], 'hard', {ENTRY})")
        await pg.wait_for_timeout(800)
        txt = open(os.path.join(ROOT, 'scores', f'{SONG}.txt'), encoding='utf-8').read()
        check('987,654' in txt and '#RXDATA' in txt and '"score":987654' in txt, f'score written to scores/{SONG}.txt')
        print('\n'.join(txt.splitlines()[:16]))
        # media seeking works over http (the title screen previews the first song in songs/index.js from its chorus)
        await pg.keyboard.press('Enter')
        await pg.wait_for_timeout(1500)
        ct = await pg.evaluate('RX.audio.el.currentTime')
        check(51.0 < ct < 60.0, f'preview audio seeked to chorus ({ct:.2f}s)')
        vt = await pg.evaluate('RX.gfx.video.currentTime')
        check(50.5 < vt < 60.5, f'menu video synced to preview ({vt:.2f}s)')
        await ctx.close()

        # ---- profile 2: empty browser storage -> scores restored from the server file
        ctx = await b.new_context(viewport={'width': 540, 'height': 960})
        pg = await ctx.new_page()
        pg.on('pageerror', lambda e: logs.append(f'[pageerror] {e}'))
        await pg.goto(URL)
        await pg.wait_for_function('RX.main.loading && RX.main.loading.done', timeout=30000)
        best = await pg.evaluate(f"RX.scores.best('{SONG}', 'hard')")
        check(best is not None and best['score'] == 987654, 'scores restored from the .txt in a fresh browser')
        # ---- folder path (File System Access) exercised with the origin-private file system
        r = await pg.evaluate('''async (SONG) => {
            const root = await navigator.storage.getDirectory();
            RX.scores.dir = await root.getDirectoryHandle('scores', { create: true });
            RX.scores.server = false;
            const ok = await RX.scores.writeTxt(RX.data.byId[SONG]);
            const f = await (await RX.scores.dir.getFileHandle(SONG + '.txt')).getFile();
            const text = await f.text();
            return { ok, mode: RX.scores.mode(), has: text.includes('987,654'), parsed: !!RX.scores.parseTxt(text) };
        }''', SONG)
        check(r['ok'] and r['mode'] == 'FOLDER' and r['has'] and r['parsed'], f'folder write path works ({r})')
        await ctx.close()
        await b.close()
        for l in logs:
            print(l)
    print('ALL OK' if ok else 'SOME CHECKS FAILED')

asyncio.run(main())
