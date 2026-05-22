# LumaScale Phase 1

LumaScale Phase 1 is a local Python visual MVP for a calm musical light
language. It uses the computer screen for now: no Spotify, no audio analysis,
and no hardware connection yet. MIDI mode can also play a
simple synthesized version of MIDI notes through your computer speakers.

## Project Docs

- `docs/PROJECT_CONTEXT.md` explains the product intent, current behavior, file
  map, and design taste.
- `docs/ARCHITECTURE.md` explains the major runtime modules and data flow.
- `docs/ROADMAP.md` captures likely next phases.

## Visual Language

The canonical mapping lives in `NOTE_MAP` inside `main.py`.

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

Active notes glow, previous notes fade, and velocity affects how strongly notes
pop.

## Setup On Mac

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Run the app:

```bash
python main.py
```

## Setup On Windows

In PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

If PowerShell blocks activation, run PowerShell as your user and allow local
scripts:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## Drop-File App

Start the application:

```bash
python main.py
```

The app opens with a collapsible playlist panel on the left. Drag `.mid` or
`.midi` files onto the window to add them to the currently selected playlist.
You can drop one file, multiple selected files, or a folder containing MIDI
files.

Dropped MIDI files are automatically added to the `LIBRARY` section. Type in the
library search box to filter saved songs, use the search `X` to clear it, then
drag a library song onto a playlist row or open playlist submenu to add it.

The transport menu has previous, back 10 seconds, play/resume, pause, stop,
forward 10 seconds, next, autoplay, and clear buttons. The readout shows elapsed
time and total song time.

The `MIDI` / `KEYS` button switches between MIDI playlist playback and manual
keyboard mode. The audio button cycles between `MIDI SND` and `SCORE SND`.

The visual cells are also playable. Click any bar cell to trigger that note, or
click a ring/LED cell to trigger that note and octave. These preview tones do
not stop the song that is currently playing.

The `BRIGHTNESS`, `SENSITIVITY`, `SHARPNESS`, `TEMPO`, and `BASS` sliders tune the
visual/audio feel. A thin glowing yellow progress bar appears along the bottom
of the visual area while a MIDI song plays.

## Playlist Controls

| Key | Action |
| --- | --- |
| Space | Play/resume current song, or pause if playing |
| Right arrow or N | Next MIDI file |
| Left arrow or P | Previous MIDI file |
| . | Forward 10 seconds |
| , | Back 10 seconds |
| Return or R | Restart current MIDI file |
| Tab | Switch MIDI / keyboard mode |
| F2 | Rename selected playlist |
| Backspace or Delete | Clear playlist |
| Esc | Quit |

On Mac, you can double-click `launch_lumascale.command` after setup.

## Demo Mode

Demo mode plays a built-in visual melody based on "Twinkle Twinkle Little Star":

```bash
python main.py --demo
```

Demo mode moves by itself. No audio plays in demo mode.

## MIDI Mode

Drop files or folders onto the app window, place MIDI files in the optional
`midi/` folder, or pass any MIDI file path:

```bash
python main.py --midi midi/example.mid
```

The included test file can be run with:

```bash
python main.py --midi midi/twinkle-twinkle-little-star.mid
```

MIDI mode uses `pretty_midi` to read note starts. LumaScale supports all 12
chromatic pitch classes, including sharp/flat zones. If multiple notes start at
the same time, multiple zones glow together.

MIDI mode also plays a quiet synthesized version of the MIDI file. To see the
visualization without audio:

```bash
python main.py --midi midi/twinkle-twinkle-little-star.mid --no-audio
```

`MIDI SND` is the legacy local renderer. `SCORE SND` uses the local MuseScore
command-line renderer when MuseScore is installed, giving MIDI files a clearer
SoundFont-backed instrument sound. If MuseScore is unavailable, LumaScale falls
back to `MIDI SND`.

On Mac, LumaScale auto-detects `/Applications/MuseScore 4.app/Contents/MacOS/mscore`.
You can point it at another MuseScore binary with `LUMASCALE_MUSESCORE=/path/to/mscore`.

You can also start directly in either audio mode:

```bash
python main.py --midi midi/example.mid --audio-mode midi
python main.py --midi midi/example.mid --audio-mode score
```

## Visualizer Modes

Use the sidebar visual button to cycle `BARS`, `RING`, `SPRL RING`, `SPRL LED`,
`LED`, and `LED2`, or start directly in one mode:

```bash
python main.py --visualizer rings
python main.py --visualizer spiral_ring
python main.py --visualizer spiral
python main.py --visualizer leds
python main.py --visualizer led2
```

Ring mode keeps the chromatic keyboard order around the circle, including
sharps/flats, and stacks octaves from low inside to high outside.

SPRL RING uses large ring-style cells arranged along one continuous chromatic
spiral, so octave wraparounds such as `B5` to `C6` appear as neighboring cells
instead of a hard jump.

SPRL LED uses the same continuous spiral idea as small node/LED cells.

LED mode previews a note-even physical RGBW ring target: 1,449 pixels across 17
concentric rings. The center LED and first 8-LED inner ring are reserved for the
BPM pulse. The 15 note rings use `12, 24, 36...180`, giving each of the 5 octave
bands 3 physical rows and keeping every note ring divisible by 12.

LED2 mode is the low-complexity hardware preview: 61 LEDs total. It uses one
white center LED for the BPM pulse, then one LED for each note/octave cell
across 12 notes and 5 octaves.

When a MIDI file is loaded or dropped into the library, LumaScale creates a
deterministic visual map in `library/visual_maps/`. To backfill maps for songs
already in the library:

```bash
python main.py --map-imported-songs
```

## Music Debugger

Open a separate note debugger window when you want to compare incoming note hits
against the main light board:

```bash
python main.py --midi midi/twinkle-twinkle-little-star.mid --music-debugger
```

Inside the app, use the `DBG` button near the transport controls to open or
close the debugger. MIDI playback appears as a falling-note piano roll when the
main app is in `BARS` mode. Switch the main app to `RING`, `SPRL RING`,
`SPRL LED`, or `LED` mode and the debugger mirrors that layout.

Press `T` or click `TRACE` inside the debugger to switch to a minimalist
diagnostic stream mode.

## Keyboard Test Mode

Keyboard mode previews button behavior:

```bash
python main.py --keyboard
```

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

## Smart LED Scaffold

Phase 1 still does not connect to real lights, but the app has an LED adapter
interface in `led_adapters.py`. The visual engine sends every frame as note,
pitch class, color, and intensity data.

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
