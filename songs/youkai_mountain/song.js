// RhythMAX song definition. Times are in seconds, positions in beats.
RhythMAX.song({
  id: 'youkai_mountain',  // must match the folder name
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
    easy:    { file: 'easy.chart.js', level: 3 },
    normal:  { file: 'normal.chart.js', level: 6 },
    hard:    { file: 'hard.chart.js', level: 10 },
    lunatic: { file: 'lunatic.chart.js', level: 14 },
  },
});
