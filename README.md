# RhythMAX

Electric 8-arrow keyboard rhythm game in the style of Pump It Up's double mode. It is vertical (9:16), with 32-bit-style pixel art and neon glow. It runs straight from the folder in Chrome or Edge, with no install and no internet connection.

## Play

1. Get the files. Use the green **Code → Download ZIP** button or `git clone`. Every file is plain git, with no Git LFS, and the largest is the 83 MB music video.
2. Extract the whole folder if you downloaded the zip, then open `RhythMAX.html`.
3. Press any key, then ENTER.

| Keys | Action |
|---|---|
| `A` `S` `D` `F` | left pad: ← ↓ ↑ → |
| `J` `K` `L` `;` | right pad: ← ↓ ↑ → |
| `SPACE` | MAX BURST, once the gauge is full. Press it on the beat for a JUST BURST. |
| `ESC` | pause |
| Arrows, `ENTER`, `ESC`, `TAB`, `F` | menus: move, confirm, back, sort, favourite |

`README.txt` is the full player guide. It covers options, calibration, high-score files and how to add songs.

## Repository layout

```
RhythMAX.html            start page (plain scripts, works from file://)
engine/                  game code (js), sprites (img), page style
songs/index.js           list of song folders
songs/youkai_mountain/   song.js (metadata + timing), audio.m4a, mv.mp4 (540×960, video only), jacket.png, 4 charts
songs/draculas_castle/   the same set (audio.mp3; two tempos: 136.1 BPM, then 132.15 BPM from bar 48)
voice/                   announcer lines (mp3) + lines.js / lines.txt
scores/                  one high-score .txt per song
server.py                optional local server (writes score files without linking a folder)
dev/                     build sources: chart data and generators, voice generator, MV renderer, tests
```

## Credits

The music is "The Youkai Mountain ~ Mysterious Mountain" by ZUN (Team Shanghai Alice), from Double Spoiler, and "Dracula's Castle" by Michiru Yamane, from Castlevania: Symphony of the Night. Touhou Project is © Team Shanghai Alice; Castlevania is © Konami. RhythMAX is a free, non-commercial fan-made demo. The announcer was synthesized with Kokoro-82M (Apache-2.0), using the voice "jf_tebukuro".
