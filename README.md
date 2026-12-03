# Kinetic Lyrics

**Animated-lyrics music videos (kinetic typography, 9:16) from an mp3 and a lyrics file.**

[Polski](README.pl.md) · ![status: work in progress](https://img.shields.io/badge/status-work%20in%20progress-orange) · ![license: MIT](https://img.shields.io/badge/license-MIT-blue)

![Four example videos made with this project](docs/preview.gif)

You give it a song and its lyrics. It finds when every single word is sung (to ~20 ms), lets you fix the
timings by ear in a browser editor, and then you build an animated page where words appear exactly on the
beat. The page renders to a 1080×1920 MP4 ready for TikTok, Reels, Shorts or a full music video.

> 🚧 **This project is under active development.** Things change, the engine grows with every new song, and
> some docs and code comments are still in Polish. Issues and ideas are welcome.

## How it works

```
song.mp3 + text.txt
      │
      ▼  sync_lyrics.py      vocals separated (Demucs) → speech recognition (Parakeet)
      │                      → forced alignment (wav2vec2 MMS_FA) → start/end of every word
      ▼
timings.json / timings.js    ← fix anything by ear in editor.html
      │
      ▼  kinetic.html        scenes written on the shared engine (engine/kinetic.js)
      │
      ▼  render.js           headless Chrome draws every frame → ffmpeg
      ▼
song.mp4  (1080×1920, 30/60 fps, H.264 + AAC)
```

- **Word timing, not line timing.** Every word has its own start and end, plus beats and beat strength,
  so animations can hit consonants and drums, not just lines.
- **Nothing is hard-coded.** Animations read times from `timings.js` (`T(line, word)`), so after you fix a word
  in the editor the video follows automatically.
- **Frame-exact rendering.** Each frame is a pure function of time (`renderAt(t)`), so the MP4 is identical
  to what you see in the browser, without dropped frames, and can be drawn in several tabs in parallel.
- **No npm packages.** Node talks to Chrome over the DevTools protocol with its built-in WebSocket.

## Requirements

| | |
|---|---|
| Python 3.10+ | `pip install -r requirements.txt` (PyTorch on CPU is enough) |
| Node.js 22+ | for `render.js` (uses the built-in WebSocket) |
| ffmpeg | in `PATH` |
| Google Chrome or Edge | for the editor and for rendering. Found automatically on Windows / macOS / Linux, or set `CHROME_PATH` |

Models download on first run: Parakeet (~520 MB, into `models/`) and MMS_FA (~1.2 GB, into the torch cache).
Developed and tested on Windows; other systems should work but are less tested.

## Quick start

```bash
git clone https://github.com/boryspimpek/kinetic-lyrics.git
cd kinetic-lyrics
pip install -r requirements.txt
```

**1. Add a song.** Create a folder `songs/my_song/` with the mp3 and `text.txt` (one lyric line per row,
lines starting with `#` are comments). Optionally add `scenario.txt` with your idea for the video.

**2. Sync the lyrics.**

```bash
cd "songs/my_song"
python ../../sync_lyrics.py "My Song.mp3" text.txt
```

This writes `My Song_timings.json`, `timings.js` and a cached `My Song_vocals.wav`.
Words the script is unsure about get a `check` flag.

**3. Fix timings (optional).** Open `editor.html` in Chrome or Edge → *Open song folder* → listen and adjust
→ `Ctrl+S`. You see the waveform and word blocks; useful keys: `Space` play, `←/→` previous/next word,
`N` next word to check, `A/D` and `Z/C` move start/end by 10 ms, `T` tap a start while playing,
`M` mix ↔ vocals only. Your first save keeps a `*.backup.json`, and later runs of `sync_lyrics.py` will not
overwrite hand-edited timings without `--force`.

**4. Build the animation.** Create `songs/my_song/kinetic.html` on the engine. See
[engine/README.md](engine/README.md) for the API and
[songs/carbon_debs/kinetic_v2.html](songs/carbon_debs/kinetic_v2.html) for a complete example. Open the page
in a browser to preview it with sound.

**5. Render to MP4.** From the repository root:

```bash
node render.js "songs/my_song/kinetic.html"                    # whole song, 30 fps
node render.js "songs/my_song/kinetic.html" --from 10 --to 14  # quick test of a fragment
node render.js "songs/my_song/kinetic.html" --fps 60 --out out.mp4
```

## Making animations with Claude Code

The scenes are code, and this project is built to be written together with an AI assistant. The repo includes
a [Claude Code](https://claude.com/claude-code) skill in [.claude/skills/kinetic/](.claude/skills/kinetic/SKILL.md):
open the repository in Claude Code and run

```
/kinetic songs/my_song
```

It reads the lyrics and timings and asks what you want: just the lyrics, a story, or something else. If you have
no `scenario.txt`, it proposes its own scenario, refines it with you and only then starts building.
Every video can take a different approach; the ones made so far:

- **lyric video:** the words are the show, one line per scene (*Carbon-Based Debts*),
- **story video:** a stick-figure hero in a neon-drawn city, recurring singing shots, a concert finale (*No Plan, No Brakes*),
- **one continuous world:** no cuts, the camera follows the hero through a world that slowly assembles itself (*Pure Absurdity*).

It builds the page on the engine in parts and checks it with headless screenshots. You watch the result and ask for changes.

## Checks

| Command | What it does |
|---|---|
| `python engine/safecheck.py <page>` | lists words that go under the TikTok / Reels / Shorts interface |
| `python engine/deadcheck.py <mp4>` | finds stretches longer than 4 s where nothing visibly changes |
| `python engine/sheet.py <page> 12.5 13 14` | contact sheet of chosen frames, for a quick look at a scene |
| `python engine/regress.py` | after an engine change: compares frames of finished songs with saved baselines (`--update` creates them) |

## Repository layout

```
sync_lyrics.py      word timings: Demucs → Parakeet → CTC alignment → word ends → onset snapping
editor.html         timing editor (works from file://, Chrome/Edge)
render.js           page → MP4
engine/             animation engine (kinetic.js, kinetic.css, API in README.md) and check scripts
songs/<song>/       mp3, text.txt, scenario.txt, timings, kinetic*.html
.claude/skills/     the /kinetic skill for Claude Code
archive/            old scripts, not used
```

## Example songs

The `songs/` folder contains finished examples: *Carbon-Based Debts*, *Future Built*, *No Plan, No Brakes*,
*Pure Absurdity* and *Silver Rabbit*. They are here to show what the engine can do and to serve as templates.
The audio and lyrics are **not** covered by the MIT license; please do not reuse them in your own videos.

## License

Code and documentation: [MIT](LICENSE). Example songs in `songs/`: all rights reserved.
