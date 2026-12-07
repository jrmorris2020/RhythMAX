==============================================================================
  RhythMAX  v1.1.0          - electric 8-arrow rhythm action for your keyboard -
==============================================================================

START PLAYING
-------------
  1. Unzip the whole RhythMAX folder somewhere (Desktop, Documents...).
  2. Double-click  RhythMAX.html  - it opens in your web browser.
     Chrome or Edge are recommended (Firefox works, without score-file linking).
  3. Press any key, then ENTER. Press F11 for full screen.

  No install, no internet connection needed.

  Optional: "Start RhythMAX (Windows).bat" / "Start RhythMAX (Mac).command"
  start a tiny local server if Python 3 is installed, so high-score .txt files
  are written without linking a folder (see HIGH SCORES). Without Python they
  simply open RhythMAX.html.


CONTROLS
--------
  Left pad      A  S  D  F     =  LEFT  DOWN  UP  RIGHT
  Right pad     J  K  L  ;     =  LEFT  DOWN  UP  RIGHT
  SPACE         MAX BURST (when the MAX gauge at the bottom is full)
  ESC           pause during a song (resume / restart / quit)

  Menus         ARROW KEYS move, ENTER confirms, ESC goes back
  Song select   LEFT/RIGHT song, UP/DOWN difficulty, TAB sort,
                F add/remove favorite, ENTER opens the READY panel
                (note speed, mirror/random, auto play)
  Results       ENTER continue, R retry, L save scores as .txt files


HOW TO PLAY
-----------
  Arrows fall toward the receptors at the bottom. Press the matching key as
  each arrow reaches its receptor. Hold arrows: keep the key down until the
  tail has passed.

  Timing  PERFECT +-42 ms, GREAT +-84 ms, GOOD +-126 ms, BAD +-168 ms, then MISS.
          BAD, MISS and a dropped hold break your combo.
  Life    The bar at the top. Misses drain it; if it empties: STAGE BREAK
          (can be turned off in OPTIONS).
  Ranks   SSS = all perfect, SS 98%+, S 95%+, A 90%+, B 80%+, C 70%+, D.

  MAX BURST (space bar)
    Good hits charge the MAX gauge. When it is full, press SPACE: every note
    scores x1.5 for 16 beats. Press it exactly ON THE BEAT for a JUST BURST,
    which lasts 24 beats. The bonus is added on top of your 1,000,000 base.

  Arrow colors show the rhythm: red 1/4, blue 1/8, purple 1/12, yellow 1/16.


MODES
-----
  ARCADE       channel select (ALL TUNES / categories / FAVORITES) -> song
               select -> play -> results
  RANKING      your top 10 per song and difficulty
  OPTIONS      note speed, audio offset + calibration, judgement, stage break,
               lane cover, MV brightness, FAST/SLOW, assist clap, flash and
               glow effects, announcer on/off, volumes, score files
  HOW TO PLAY  the rules, in game
  EXIT         stops the music


HIGH SCORES  (scores/<song>.txt)
-----------
  Every play is saved inside the browser right away. To ALSO keep them as
  text files in the  scores  folder (one .txt per song):

  Chrome / Edge:  OPTIONS -> LINK SCORE FOLDER (or press L on a results
                  screen) and choose this RhythMAX folder. Done - the file
                  scores/<song>.txt is rewritten after every play. In later
                  sessions the browser may ask once more for permission
                  (press any key on the first screen, then click Allow).
  With Python:    start the game with one of the "Start RhythMAX" files;
                  scores are written automatically.
  Other browsers: OPTIONS -> DOWNLOAD SCORE FILES and move the .txt files
                  into the scores folder.

  The .txt files are readable tables. Their last line (#RXDATA) lets the game
  read scores back, e.g. after clearing the browser or on another computer.


IF SOMETHING FEELS OFF
----------------------
  "Could not load its game files"?  You opened RhythMAX.html from inside the
                          .zip. Extract (unzip) the whole folder first, then
                          open RhythMAX.html from the extracted folder.
  Every hit early/late?   OPTIONS -> CALIBRATE OFFSET (tap along to clicks),
                          or adjust AUDIO OFFSET (+ if you are always late).
  Arrows too fast/slow?   NOTE SPEED in OPTIONS or in the READY panel.
  Choppy on a slow PC?    OPTIONS -> GLOW EFFECTS LOW or OFF, and/or
                          MV BRIGHTNESS 0% (turns the in-game video off).
  Flashing bothers you?   OPTIONS -> FLASH EFFECTS OFF.
  No sound?               Press a key on the first screen (browsers only
                          allow sound after you interact with the page).


FILES  (everything is meant to be swapped or extended)
-----
  RhythMAX.html                 start the game
  engine/                       game code (js), graphics (img), page style
  songs/index.js                list of song folders
  songs/youkai_mountain/
      song.js                   title, artist, BPM/timing, files, levels
      audio.m4a                 the music
      mv.mp4                    the music video shown behind the arrows
      jacket.png                song-select picture
      easy.chart.js ...         the four beatmaps: Easy 3, Normal 6,
      lunatic.chart.js          Hard 10, Lunatic 14
  songs/draculas_castle/        the same set: audio.mp3, mv.mp4, jacket.png,
                                song.js (two tempos: 136.1 BPM, then 132.15
                                from bar 48) and four beatmaps (3/6/10/14)
  voice/                        the announcer: one mp3 per line,
                                lines.js (ids used by the game), lines.txt
  scores/                       one high-score .txt per song
  server.py                     optional local server (Python 3)


ADDING A SONG
-------------
  1. Copy songs/youkai_mountain to a new folder, e.g. songs/my_song
     (lowercase letters, digits, _ and - only).
  2. Put your music in it (m4a, mp3 or ogg) and a square jacket.png.
     The music video is optional: replace mv.mp4 (an H.264 .mp4; 540x960 is
     plenty - it plays muted behind the arrows and follows the music by
     itself), or delete the  mv:  line in song.js to play without one.
  3. Edit song.js: id (= folder name), title, artist, category, bpm,
     timing.offset (seconds from the start of the audio to beat 0),
     preview start, end time, and the chart levels.
  4. Write the charts: each line in a .chart.js file is [beat, lane, hold]
       beat  position in beats (0.5 = an 8th note, 0.25 = a 16th)
       lane  0-3 = A S D F, 4-7 = J K L ;   (left, down, up, right)
       hold  length in beats for a hold arrow, 0 for a normal arrow
  5. Add 'my_song' to songs/index.js. Its scores/my_song.txt is created the
     first time scores are saved to the folder.

  Tempo changes and stops are supported: timing.bpms = [[beat, bpm], ...],
  timing.stops = [[beat, seconds], ...].


CREDITS
-------
  Music        "The Youkai Mountain ~ Mysterious Mountain" (Hatate Himekaidou's
               theme, Double Spoiler) by ZUN / Team Shanghai Alice.
               Touhou Project is (c) Team Shanghai Alice.
               "Dracula's Castle" (Castlevania: Symphony of the Night) by
               Michiru Yamane. Castlevania is (c) Konami.
               RhythMAX is a free, non-commercial fan-made demo.
  Announcer    synthesized with Kokoro-82M (Apache-2.0), voice "jf_tebukuro".
  Everything else (game, music video, charts, pixel art, sound effects)
               was made for RhythMAX.
