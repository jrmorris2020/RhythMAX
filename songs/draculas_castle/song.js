// RhythMAX song definition. Times are in seconds, positions in beats.
RhythMAX.song({
  id: 'draculas_castle',  // must match the folder name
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
    easy:    { file: 'easy.chart.js', level: 3 },
    normal:  { file: 'normal.chart.js', level: 6 },
    hard:    { file: 'hard.chart.js', level: 10 },
    lunatic: { file: 'lunatic.chart.js', level: 14 },
  },
});
