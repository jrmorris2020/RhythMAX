# Diagnose MV sync in-game: signed error of the presented video frame vs the song clock.
#   [RX_SONG=<song id>] python3 mvsync.py <url> <seconds> [diff]
import asyncio, os, sys, json, statistics
from playwright.async_api import async_playwright
URL, DUR = sys.argv[1], float(sys.argv[2])
DIFF = sys.argv[3] if len(sys.argv) > 3 else 'normal'
SONG = os.environ.get('RX_SONG', 'youkai_mountain')  # song id to play: RX_SONG=draculas_castle python3 ...
NAV = {'easy': ['ArrowUp'], 'normal': [], 'hard': ['ArrowDown'], 'lunatic': ['ArrowDown', 'ArrowDown']}

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True)
        ctx = await b.new_context(viewport={'width': 540, 'height': 960})
        pg = await ctx.new_page()
        logs = []
        pg.on('pageerror', lambda e: logs.append(f'[pageerror] {e}'))
        await pg.goto(URL)
        await pg.wait_for_function('RX.main.loading && RX.main.loading.done', timeout=30000)
        async def key(k, wait=350):
            await pg.keyboard.press(k); await pg.wait_for_timeout(wait)
        for k in ['Enter', 'Enter', 'Enter', 'Enter']:
            await key(k, 900)
        await pg.evaluate(f"RX.ui.diff = 'normal'; RX.ui.song = '{SONG}'")
        await key('Escape', 900); await key('Enter', 900)
        for k in NAV[DIFF]:
            await key(k, 300)
        await key('Enter', 500); await key('ArrowUp', 150)
        if not await pg.evaluate('RX.settings.auto'):
            await key('ArrowRight', 150)
        await key('ArrowDown', 150); await key('Enter', 100)
        await pg.wait_for_function("RX.main.screen && RX.main.screen.name === 'game'", timeout=5000)
        await pg.evaluate('''() => {
            window.__f = []; window.__c = [];
            const v = RX.gfx.video;
            const cb = (now, md) => {
                const s = RX.main.screen;
                if (s && s.game && !v.paused) {
                    const g = s.game;
                    window.__f.push([g.songTimeAt(md.expectedDisplayTime), md.mediaTime, md.presentedFrames, v.playbackRate]);
                }
                v.requestVideoFrameCallback(cb);
            };
            v.requestVideoFrameCallback(cb);
            window.__iv = setInterval(() => {
                const s = RX.main.screen; if (!s || !s.game || v.paused) return;
                const q = v.getVideoPlaybackQuality ? v.getVideoPlaybackQuality() : {};
                window.__c.push([s.game.songTimeAt(performance.now()), v.currentTime, q.droppedVideoFrames || 0, q.totalVideoFrames || 0]);
            }, 100);
        }''')
        await pg.wait_for_function(f'RX.main.screen.game && RX.main.screen.game.t >= {DUR}', timeout=int(DUR * 1000 + 30000), polling=200)
        print('controller:', await pg.evaluate("({rvfc: RX.bga.rvfc, measuredFrames: RX.bga.errN, smoothedErrMs: Math.round(RX.bga.err * 10000) / 10})"))
        f = await pg.evaluate('window.__f'); c = await pg.evaluate('window.__c')
        def stats(name, errs):
            errs = [e * 1000 for e in errs]
            a = [abs(e) for e in errs]
            print(f'{name}: n={len(errs)} mean {statistics.mean(errs):+.1f} ms  median {statistics.median(errs):+.1f}  '
                  f'mean|e| {statistics.mean(a):.1f}  p95|e| {sorted(a)[int(len(a)*0.95)]:.1f}  max|e| {max(a):.1f}')
        # skip the first 3 s after the video starts (start-up convergence)
        stats('presented frame (rVFC)  mediaTime - songTime', [m - s for s, m, n, r in f if s > 3])
        stats('currentTime             currentTime - songTime', [ct - s for s, ct, d, tot in c if s > 3])
        print('dropped frames', c[-1][2], 'of', c[-1][3], ' presented', f[-1][2] if f else 0)
        rates = sorted(set(round(r, 3) for s, m, n, r in f))
        print('playbackRates seen', rates[:12], '...' if len(rates) > 12 else '')
        json.dump({'f': f, 'c': c}, open('/tmp/mvsync_last.json', 'w'))
        for l in logs: print(l)
        await b.close()
asyncio.run(main())
