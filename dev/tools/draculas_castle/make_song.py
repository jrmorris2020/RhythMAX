"""Assemble songs/draculas_castle from the chart sources, the song, the in-game MV and the jacket.

    python3 make_song.py SONG.mp3 MV.mp4
        SONG.mp3  the original track (DraculaCastle_SotN.mp3, 113.3 s)
        MV.mp4    the in-game music video (dev/mv/draculas_castle: MV_SCALE=2 python3 render.py)

Writes song.js, the four .chart.js files, audio.mp3, mv.mp4 and jacket.png (via jacket.py) into
songs/draculas_castle, the empty high-score table scores/draculas_castle.txt, and adds the folder to
songs/index.js.

The audio is cut, without re-encoding, at 104.9 s: the track's hard cut is at 104.12 s, and the rip then
restarts the loop at 105.32 s, which the stage-clear fade would otherwise let through. The MP3 frames are
copied untouched, so the audio decodes sample-for-sample like the original (same timing).
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
CH = os.path.join(ROOT, 'dev', 'charts', 'draculas_castle')
SID = 'draculas_castle'
SDIR = os.path.join(ROOT, 'songs', SID)
DIFFS = [('easy', 3), ('normal', 6), ('hard', 10), ('lunatic', 14)]
TITLE, ARTIST = "Dracula's Castle", 'Michiru Yamane'
AUDIO_CUT = 104.9

song_src, mv_src = sys.argv[1], sys.argv[2]
os.makedirs(SDIR, exist_ok=True)

song_js = '''// RhythMAX song definition. Times are in seconds, positions in beats.
RhythMAX.song({
  id: '%s',  // must match the folder name
  title: "Dracula's Castle",
  subtitle: 'Castlevania: Symphony of the Night',
  artist: 'Michiru Yamane',
  credits: 'Music: Michiru Yamane (Konami) / Castlevania: SotN',
  category: ['CASTLEVANIA'],      // channels shown in CHANNEL select
  bpm: 136,                       // used for sorting and display
  bpmDisplay: '132-136',
  timing: {
    offset: 0.7654,               // seconds from the start of the audio file to beat 0
    bpms: [[0, 136.1069], [188, 132.1528]],  // the bridge (bar 48, 83.64 s) is a little slower
    stops: [],                    // [beat, seconds] pairs
  },
  audio: 'audio.mp3',             // the track up to its hard cut (104.12 s), losslessly trimmed at 104.9 s
  mv: 'mv.mp4',                   // background music video (optional; delete the line for none)
  mvOffset: 0,                    // seconds added to the song time to get the video time
  jacket: 'jacket.png',           // song-select picture (square)
  preview: { start: 28.979, length: 15 },  // song-select preview loop: the main theme (bar 17)
  end: 104.2,                     // the music cuts out at 104.12 s (the stage clears 1 s after the last arrow)
  charts: {
%s
  },
});
''' % (SID, '\n'.join("    %-8s { file: '%s.chart.js', level: %d }," % (d + ':', d, lv) for d, lv in DIFFS))
open(os.path.join(SDIR, 'song.js'), 'w', newline='\n').write(song_js)


def num(x):
    return str(int(x)) if float(x).is_integer() else repr(float(x))


totals = {}
for d, lv in DIFFS:
    notes = sorted(json.load(open(os.path.join(CH, d + '.json'))), key=lambda n: (n[0], n[1]))
    lines = []
    bar = None
    for slot, lane, hold in notes:
        beat = slot / 4
        b = int(beat // 4)
        if b != bar:
            bar = b
            lines.append('    // bar %d%s' % (b + 1, '  (132.15 BPM from here)' if b == 47 else ''))
        lines.append('    [%s, %d, %s],' % (num(beat), lane, num(hold / 4)))
    holds = sum(1 for n in notes if n[2] > 0)
    totals[d] = (len(notes), holds)
    body = '''// RhythMAX chart: %s / %s (level %d) - %d notes, %d holds.
// Each note is [beat, lane, hold]:
//   beat - position in beats (beat 0 = song.js timing.offset; 0.25 = a 16th note)
//          the tempo changes at beat 188 (bar 48), see song.js timing.bpms
//   lane - 0 1 2 3 = left pad  (A S D F  = left down up right)
//          4 5 6 7 = right pad (J K L ;  = left down up right)
//   hold - length in beats for a hold arrow, 0 for a tap
RhythMAX.chart('%s', '%s', {
  notes: [
%s
  ],
});
''' % (SID, d.upper(), lv, len(notes), holds, SID, d, '\n'.join(lines))
    open(os.path.join(SDIR, d + '.chart.js'), 'w', newline='\n').write(body)

# audio: lossless cut (MP3 frames copied as they are)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', song_src, '-map', '0:a', '-c', 'copy', '-t', str(AUDIO_CUT),
                os.path.join(SDIR, 'audio.mp3')], check=True)
if os.path.abspath(mv_src) != os.path.abspath(os.path.join(SDIR, 'mv.mp4')):
    shutil.copy2(mv_src, os.path.join(SDIR, 'mv.mp4'))
subprocess.run([sys.executable, os.path.join(HERE, 'jacket.py'), os.path.join(SDIR, 'jacket.png')], check=True)

# empty high-score table, written by the game's own formatter
node = r'''
global.window = { localStorage: undefined };
global.RX = {}; window.RX = RX;
require(process.argv[1] + '/engine/js/core.js');
require(process.argv[1] + '/engine/js/scores.js');
const song = { id: process.argv[2], title: process.argv[3], artist: process.argv[4], charts: JSON.parse(process.argv[5]) };
process.stdout.write(RX.scores.formatTxt(song));
'''
charts = {d: {'level': lv} for d, lv in DIFFS}
txt = subprocess.check_output(['node', '-e', node, ROOT, SID, TITLE, ARTIST, json.dumps(charts)])
open(os.path.join(ROOT, 'scores', SID + '.txt'), 'wb').write(txt)

# song list
idx = os.path.join(ROOT, 'songs', 'index.js')
s = open(idx).read()
if "'%s'" % SID not in s:
    s = s.replace("\n]);", "\n  '%s',\n]);" % SID, 1)
    open(idx, 'w', newline='\n').write(s)

print('assembled', SDIR)
for d, (n, h) in totals.items():
    print('  %-8s %4d notes %3d holds' % (d, n, h))
