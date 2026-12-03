# RhythMAX — developer sources

These are the scripts and data used to build the game in the repository root. They were run in the original build workspace, and the paths at the top of each script point there. Adjust them to your checkout before re-running anything.

## Song timing (The Youkai Mountain ~ Mysterious Mountain)

- 168 BPM, constant. Beat 0 is at 0.046 s, measured from the hi-hat sixteenth-note grid to about ±3 ms.
- Bars start on beats ≡ 0 (mod 4). The loop is 208 beats long, and the fade-out runs from about 161 s to 170.8 s.
- Every chart note sits on that sixteenth grid. `tools/chartcheck.py` and the tests verify it.

## Folders

| Path | Contents |
|---|---|
| `tools/assemble.py` | builds the distributable folder from `build/` sources, `charts/*.json`, voice output and the MV |
| `tools/chartgen.py`, `lead.py`, `melody*.py`, `features.py` | chart generation from the lead melody and onset features, on a 16th grid |
| `tools/chartcheck.py`, `chartviz.py` | chart validation and plots |
| `tools/voices.py`, `voices_add.py`, `tts_lib.py` | announcer lines. Kokoro TTS (voice `jf_tebukuro`) reads katakana English, a Japanese speech recogniser checks each line, then a light reverb and loudness pass is applied. |
| `tools/smoke.py`, `flow.py`, `fullrun.py`, `bottest.py`, `servertest.py`, `perf.py`, `mvsync.py` | headless-Chrome tests: boot, menu flow, full autoplay runs with sync sampling, timing bots, server mode, MV sync on presented frames |
| `charts/*.json` | chart sources as `[sixteenth_slot, lane, hold_sixteenths]` |
| `mv/youkai_mountain/` | the music-video renderer (Python + numpy + OpenCV). It draws a 270×480 pixel canvas, upscales it, adds bloom, and encodes H.264 at 30 fps. Every frame is a pure function of song time, so beat-synced elements land on the beat grid. `SCALE = 4` in `core.py` gives the 1080×1920 master. The in-game `mv.mp4` is rendered with `SCALE = 2` (540×960) and has no audio track, because the game plays the song itself. |

## Adding a song

See "ADDING A SONG" in the root `README.txt`. In short, copy a song folder, edit `song.js`, write four `*.chart.js` files, and add the folder name to `songs/index.js`.
