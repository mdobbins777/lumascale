# LumaScale Phase 1

LumaScale Phase 1 is a local Python visual MVP for a calm musical light language. It uses the computer screen only: no Spotify, no audio analysis, and no hardware connection yet. MIDI mode can also play a simple synthesized version of the MIDI notes through your computer speakers.

## Project Docs

Start here if you are giving this repo to ChatGPT or another collaborator:

- `docs/PROJECT_CONTEXT.md` explains the product intent, current behavior, file map, and design taste.
- `docs/ARCHITECTURE.md` explains the major runtime modules and data flow.
- `docs/ROADMAP.md` captures likely next phases.
- `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, and `CHANGELOG.md` provide standard project context.

## Visual Language

Twelve equal vertical zones fill the window from left to right:

| Position | Note | Color |
| --- | --- | --- |
| 1 | C | Red |
| 2 | C#/Db | Red-orange |
| 3 | D | Orange |
| 4 | D#/Eb | Amber |
| 5 | E | Yellow |
| 6 | F | Green |
| 7 | F#/Gb | Green-cyan |
| 8 | G | Cyan |
| 9 | G#/Ab | Cyan-blue |
| 10 | A | Blue |
| 11 | A#/Bb | Blue-violet |
| 12 | B | Violet |

Octave controls brightness:

| Octave | Brightness |
| --- | --- |
| 2 | Very dark |
| 3 | Dark |
| 4 | Medium |
| 5 | Bright |
| 6+ | Brightest |

The active note zone softly glows, and previous notes fade out slowly. The note/color/position mapping lives in one dictionary named `NOTE_MAP` in `main.py`.

## Drop-File App

Start the application:

```bash
python main.py
```

You can also be explicit:

```bash
python main.py --app
```

The app opens with a collapsible playlist panel on the left. Drag `.mid` or `.midi` files onto the window to add them to the currently selected playlist. You can drop one file, multiple selected files, or a folder containing MIDI files.

Click the `PLAYLISTS` and `LIBRARY` headers to collapse or expand those sections. Each playlist has its own disclosure arrow; open it to see that playlist's songs as a submenu. Click a song row to select it without interrupting the song that is already playing, then use the main Play button or that row's hover Play button to start the selected song. Hover over a playlist song to reveal a small Play button on the right, and click the track `X` to remove that track from the playlist without deleting the MIDI file from your computer. Click the `+` button to create another playlist. Double-click a playlist name to rename it, or click the playlist `X` and confirm to delete it. Playlists and the searchable song library are saved locally in `.lumascale_playlists.json`, so they are available the next time you open the app.

Dropped MIDI files are automatically added to the `LIBRARY` section. Type in the library search box to filter saved songs, use the search `X` to clear it, then drag a library song onto a playlist row or an open playlist song submenu to add it to that playlist. A yellow `ADD` indicator appears on valid drop targets. Library songs can also be selected and played from their hover Play button.

The transport menu at the top of the panel has previous, back 10 seconds, play/resume, pause, stop, forward 10 seconds, next, melody-only, autoplay, and clear buttons. Turn on `MEL` to hear and visualize only the detected melody line for a clearer music-box lullaby feel. The time readout below the transport controls shows elapsed time and total song time. When autoplay is on, LumaScale continues through the selected playlist.

The `MIDI` / `KEYS` button switches between MIDI playlist playback and manual keyboard mode. In keyboard mode, use `A W S E D F T G Y H U J` to play notes yourself. The audio button opens a small renderer picker with two options: `MIDI SND` keeps the legacy simple MIDI sound, and `MIDI SND 2` uses the newer role-aware MIDI-to-lullaby renderer. If a song is already playing, switching renderers restarts the current song so the sound and visuals stay aligned.

The `IMPORT` button opens the YouTube import and review panel. Converted MIDI files stay in pending review until you approve one candidate.

The `BRIGHTNESS` slider boosts the note colors and glow strength with one control. Drag it right when you want the colors to really pop, or use the Up/Down arrow keys for small adjustments.

Keyboard mode still uses a simple internal tone for manual note testing, but playlist playback is now selected at the renderer level instead of exposing individual instrument patches.

A thin glowing yellow progress bar appears along the bottom of the visual area while a MIDI song plays.

Use the mouse wheel inside the left panel to scroll longer playlist or song lists.

Playlist controls:

| Key | Action |
| --- | --- |
| Space | Play/resume current song, or pause if playing |
| Right arrow or N | Next MIDI file |
| Left arrow or P | Previous MIDI file |
| . | Forward 10 seconds |
| , | Back 10 seconds |
| Return or R | Restart current MIDI file |
| Tab | Switch MIDI / keyboard mode |
| M | Cycle `MIDI SND` / `MIDI SND 2` |
| F2 | Rename selected playlist |
| Backspace or Delete | Clear playlist |
| Esc | Quit |

On Mac, you can double-click `launch_lumascale.command` after setup.

## Setup on Mac

```bash
brew install ffmpeg
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

For the full stems-to-MIDI pipeline, create the supported Python 3.12 audio environment too:

```bash
python3.12 -m venv .venv-pipeline
.venv-pipeline/bin/python -m pip install --upgrade pip setuptools wheel
.venv-pipeline/bin/python -m pip install -r requirements.txt
```

For YouTube search, create a `.env` file in this folder:

```bash
YOUTUBE_API_KEY=your_youtube_data_api_key_here
```

Run the app:

```bash
python main.py
```

## Setup on Windows

In PowerShell:

```powershell
winget install Gyan.FFmpeg
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

For the full stems-to-MIDI pipeline, create a Python 3.12 audio environment too:

```powershell
py -3.12 -m venv .venv-pipeline
.\.venv-pipeline\Scripts\python -m pip install --upgrade pip setuptools wheel
.\.venv-pipeline\Scripts\python -m pip install -r requirements.txt
```

Run the app:

```powershell
python main.py
```

If PowerShell blocks activation, run PowerShell as your user and allow local scripts:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Then activate the virtual environment again.

## Demo Mode

Demo mode plays a built-in visual melody based on "Twinkle Twinkle Little Star":

```bash
python main.py --demo
```

Demo mode moves by itself. No audio plays in demo mode. Each visual note lasts about 0.65 seconds. Most notes use octave 4, with a few octave 5 notes so brightness differences are visible.

## MIDI Mode

Drop files or folders onto the app window, place MIDI files in the optional `midi/` folder, or pass any MIDI file path:

```bash
python main.py --midi midi/example.mid
```

The included test file can be run with:

```bash
python main.py --midi midi/twinkle-twinkle-little-star.mid
```

MIDI mode uses `pretty_midi` to read note starts. Phase 1 now supports all 12 chromatic pitch classes, including sharp/flat zones. If multiple notes start at the same time, multiple zones glow together.

The main app has two visualizer layouts. Use the `BARS` / `RING` button in the sidebar, or start directly in ring mode:

```bash
python main.py --visualizer rings
```

Ring mode keeps the chromatic keyboard order around the circle, including sharps/flats, and stacks octaves from low inside to high outside.

When a MIDI file is loaded or dropped into the library, LumaScale creates a deterministic visual map in `library/visual_maps/`. This precomputed map preserves every unique 60 FPS frame + note-color zone, combines duplicate same-zone hits inside one frame into a stronger pulse, and marks a likely melody line so those notes glow brighter than accompaniment. To backfill maps for songs already in the library or import folders:

```bash
python main.py --map-imported-songs
```

MIDI mode also plays a quiet synthesized version of the MIDI file. To see the visualization without audio:

```bash
python main.py --midi midi/twinkle-twinkle-little-star.mid --no-audio
```

`MIDI SND` is the legacy simple renderer. It uses the same melody model to lift likely melody notes and quiet accompaniment, so the tune sits in front. The `MEL` toggle goes further by removing accompaniment from both the visualizer and synthesized MIDI sound.

```bash
python main.py --midi midi/twinkle-twinkle-little-star.mid --audio-mode midi
```

`MIDI SND 2` is the upgraded role-aware MIDI-to-lullaby renderer. It classifies melody, bass, harmony, accompaniment, percussion, and texture roles; simplifies dense arrangements; reshapes durations and velocities; humanizes timing; renders internal layers; and applies a gentle mix/EQ/reverb chain.

```bash
python main.py --midi midi/twinkle-twinkle-little-star.mid --audio-mode midi2
```

To print a developer report for the new renderer:

```bash
python main.py --midi-render-debug midi/twinkle-twinkle-little-star.mid
```

The report includes original and simplified note counts, role classification, removed-note reasons, polyphony before/after, duration and velocity summaries, sustain-pedal usage, mud-risk estimates, and internal layer assignments.

To generate local MIDI fixtures for renderer testing:

```bash
python midi_test_fixtures.py
```

## Music Debugger

Open a separate note debugger window when you want to compare incoming note hits against the main light board:

```bash
python main.py --midi midi/twinkle-twinkle-little-star.mid --music-debugger
```

Inside the app, use the `DBG` button near the transport controls to open or close the debugger. MIDI playback appears as a simple falling-note piano roll when the main app is in `BARS` mode. Switch the main app to `RING` mode and the debugger mirrors that layout, showing low octaves inside and high octaves outside. Recent hits show timestamp, octave, velocity, source, and melody marker.

## Keyboard Test Mode

Keyboard mode previews Phase 2 button behavior:

```bash
python main.py --keyboard
```

Press these keys:

| Key | Note |
| --- | --- |
| A | C |
| W | C#/Db |
| S | D |
| E | D#/Eb |
| D | E |
| F | F |
| T | F#/Gb |
| G | G |
| Y | G#/Ab |
| H | A |
| U | A#/Bb |
| J | B |

Hold a key to keep that note softly lit. Release it and the glow fades.

If the lights are moving without you pressing anything, you are probably in demo or MIDI mode. Use `--keyboard` when you want the computer keyboard to control the lights.

## YouTube To MIDI Review Queue

The import pipeline is:

```text
YouTube search
-> select video
-> extract audio with yt-dlp
-> convert to WAV with ffmpeg
-> separate stems with Demucs
-> convert vocals/other stems with Basic Pitch
-> create lullaby-clean MIDI candidates
-> analyze and score candidates
-> pending review
-> approve one candidate into the library
```

Open the app and click `IMPORT`. Search YouTube, choose a result, then click `CONV`. The conversion runs in a background thread and writes progress to:

```text
imports/pending/<song-name>/reports/pipeline.log
```

Converted files are not added to the main library automatically. They stay under `imports/pending/` until you approve one candidate from the `REVIEW` tab. Approving copies the MIDI into `library/midi/`, updates `library/index.json`, and adds it to the active playlist only when `ADD PLAY` is enabled. Rejecting an import moves it to `imports/rejected/` without deleting the files.

The main app can run from `.venv` while Demucs and Basic Pitch run from `.venv-pipeline`. LumaScale finds `.venv-pipeline` automatically, or you can override it with `LUMASCALE_PIPELINE_VENV` / `LUMASCALE_PIPELINE_PYTHON`.

Command-line helpers:

```bash
python main.py --youtube-search "wild world cat stevens"
python main.py --youtube-import "https://youtube.com/watch?v=..."
python main.py --review-imports
python main.py --process-imports
```

Use `--include-bass` with `--youtube-import` or `--process-imports` to also try `bass.wav`. Drums are intentionally skipped for MIDI generation.

The pending folder layout is:

```text
imports/
  pending/
    <safe_song_name>/
      source/
        source_audio.mp3
        source_audio.wav
        youtube_metadata.json
      stems/
        vocals.wav
        drums.wav
        bass.wav
        other.wav
      midi_candidates/
        vocals.mid
        vocals_lullaby_clean.mid
        other.mid
        other_lullaby_clean.mid
        combined_melody.mid
      reports/
        vocals_report.json
        other_report.json
        combined_report.json
        import_summary.json
        pipeline.log
  approved/
  rejected/
```

If Demucs fails, LumaScale falls back to full-audio Basic Pitch conversion and keeps the import pending for review. If one stem fails, the pipeline continues with the other stems. You are responsible for rights and permissions for any YouTube source you process.

## Smart LED Scaffold

Phase 1 still does not connect to real lights, but the app now has an LED adapter interface in `led_adapters.py`. The visual engine sends every frame as note, pitch class, color, and intensity data.

Use the mock adapter to see the future LED frame stream in the terminal:

```bash
python main.py --midi midi/twinkle-twinkle-little-star.mid --led-adapter mock
```

The default adapter is `none`, which keeps everything local to the screen.

## Extra Options

Run fullscreen:

```bash
python main.py --app --fullscreen
```

Use night mode for a lower brightness cap and softer cyan/blue:

```bash
python main.py --demo --night
```

Close the window or press `Esc` to exit.
