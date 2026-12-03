# Assembles the distributable RhythMAX folder from the sources.
#   python3 tools/assemble.py <out_dir>
import json
import os
import shutil
import subprocess
import sys

RX = '/home/claude/rx'
BUILD = RX + '/build'
SONG_SRC = '/mnt/user-data/uploads/3ead0706-DS_Hatates_ThemeThe_Youkai_MountainMysterious_Mountain.m4a'
MV_SRC = '/home/claude/mv540/out/mv.mp4'   # 540x960 video-only copy of the MV for in-game use
VOICE_SRC = RX + '/voice_out'
CHARTS = RX + '/charts'

out = os.path.abspath(sys.argv[1])
if os.path.exists(out):
    shutil.rmtree(out)
os.makedirs(out)

# ---------------------------------------------------------------- engine + top level files
shutil.copytree(BUILD + '/engine', out + '/engine')
for f in ['RhythMAX.html', 'server.py', 'Start RhythMAX (Windows).bat', 'Start RhythMAX (Mac).command', 'README.txt']:
    if os.path.exists(BUILD + '/' + f):
        shutil.copy2(BUILD + '/' + f, out + '/' + f)

# ---------------------------------------------------------------- songs
SID = 'youkai_mountain'
sdir = out + '/songs/' + SID
os.makedirs(sdir)
with open(out + '/songs/index.js', 'w', newline='\n') as f:
    f.write('''// RhythMAX song list.
// Each entry is the name of a folder inside songs/ that contains a song.js file.
// To add a song: copy a song folder, edit its song.js and charts, then add the folder name here.
RhythMAX.songIndex([
  '%s',
]);
''' % SID)

DIFFS = [('easy', 3), ('normal', 6), ('hard', 10), ('lunatic', 14)]
song_js = '''// RhythMAX song definition. Times are in seconds, positions in beats.
RhythMAX.song({
  id: '%s',  // must match the folder name
  title: 'The Youkai Mountain ~ Mysterious Mountain',
  subtitle: "Hatate Himekaidou's Theme (Double Spoiler)",
  artist: 'ZUN',
  credits: 'Music: ZUN (Team Shanghai Alice) / Double Spoiler',
  category: ['TOUHOU'],           // channels shown in CHANNEL select
  bpm: 168,                       // used for sorting and display
  bpmDisplay: '168',
  timing: {
    offset: 0.046,                // seconds from the start of the audio file to beat 0
    bpms: [[0, 168]],             // [beat, bpm] pairs (add more for tempo changes)
    stops: [],                    // [beat, seconds] pairs
  },
  audio: 'audio.m4a',             // any format the browser can play (m4a/aac, mp3, ogg)
  mv: 'mv.mp4',                   // background music video (optional; delete the line for none)
  mvOffset: 0,                    // seconds added to the song time to get the video time
  jacket: 'jacket.png',           // song-select picture (square)
  preview: { start: 51.475, length: 15 },  // song-select preview loop (seconds)
  end: 166,                       // song is cleared at this time (seconds)
  charts: {
%s
  },
});
''' % (SID, '\n'.join("    %-8s { file: '%s.chart.js', level: %d }," % (d + ':', d, lv) for d, lv in DIFFS))
open(sdir + '/song.js', 'w', newline='\n').write(song_js)


def num(x):
    return str(int(x)) if float(x).is_integer() else repr(float(x))


totals = {}
for d, lv in DIFFS:
    notes = json.load(open(CHARTS + '/' + d + '.json'))
    notes = sorted(notes, key=lambda n: (n[0], n[1]))
    lines = []
    bar = None
    for slot, lane, hold in notes:
        beat = slot / 4
        b = int(beat // 4)
        if b != bar:
            bar = b
            lines.append('    // bar %d' % (b + 1))
        lines.append('    [%s, %d, %s],' % (num(beat), lane, num(hold / 4)))
    holds = sum(1 for n in notes if n[2] > 0)
    totals[d] = (len(notes), holds)
    body = '''// RhythMAX chart: %s / %s (level %d) - %d notes, %d holds.
// Each note is [beat, lane, hold]:
//   beat - position in beats (beat 0 = song.js timing.offset; 0.25 = a 16th note)
//   lane - 0 1 2 3 = left pad  (A S D F  = left down up right)
//          4 5 6 7 = right pad (J K L ;  = left down up right)
//   hold - length in beats for a hold arrow, 0 for a tap
RhythMAX.chart('%s', '%s', {
  notes: [
%s
  ],
});
''' % (SID, d.upper(), lv, len(notes), holds, SID, d, '\n'.join(lines))
    open(sdir + '/' + d + '.chart.js', 'w', newline='\n').write(body)

shutil.copy2(SONG_SRC, sdir + '/audio.m4a')
shutil.copy2(MV_SRC, sdir + '/mv.mp4')
shutil.copy2(BUILD + '/jacket.png', sdir + '/jacket.png')

# ---------------------------------------------------------------- voice
vdir = out + '/voice'
os.makedirs(vdir)
lines = json.load(open(VOICE_SRC + '/lines.json'))
for l in lines:
    shutil.copy2(VOICE_SRC + '/' + l['file'], vdir + '/' + l['file'])
manifest = [{'id': l['id'], 'file': l['file'], 'text': l['text'], 'en': l['en'], 'dur': l['dur']} for l in lines]
js = '// RhythMAX announcer voice lines. The game plays these by id; replace an mp3 to change a line.\n'
js += 'RhythMAX.voiceLines([\n'
for m in manifest:
    js += '  ' + json.dumps(m, ensure_ascii=False) + ',\n'
js += ']);\n'
open(vdir + '/lines.js', 'w', encoding='utf-8', newline='\n').write(js)
txt = 'RhythMAX announcer - voice lines\r\n' + '=' * 72 + '\r\n'
for m in manifest:
    txt += '%-16s %-22s %s\r\n%-16s %-22s %s\r\n\r\n' % (m['id'], m['file'], m['en'], '', '', m['text'])
open(vdir + '/lines.txt', 'w', encoding='utf-8-sig', newline='').write(txt)

# ---------------------------------------------------------------- scores folder with one .txt per song
os.makedirs(out + '/scores')
node = r'''
global.window = { localStorage: undefined };
global.RX = {}; window.RX = RX;
require(process.argv[1] + '/engine/js/core.js');
require(process.argv[1] + '/engine/js/scores.js');
const song = { id: process.argv[2], title: process.argv[3], artist: process.argv[4], charts: JSON.parse(process.argv[5]) };
process.stdout.write(RX.scores.formatTxt(song));
'''
charts = {d: {'level': lv} for d, lv in DIFFS}
txt = subprocess.check_output(['node', '-e', node, out, SID, 'The Youkai Mountain ~ Mysterious Mountain', 'ZUN', json.dumps(charts)])
open(out + '/scores/' + SID + '.txt', 'wb').write(txt)

print('assembled', out)
for d, (n, h) in totals.items():
    print('  %-8s %4d notes %3d holds' % (d, n, h))
