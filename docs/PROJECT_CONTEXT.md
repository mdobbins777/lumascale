# LumaScale Project Context

This document is written for future AI assistants and collaborators who need a
fast mental model of the app.

## Product Intent

LumaScale is a local Python prototype for a nursery-safe musical light language.
It teaches this mapping:

- note identity maps to color
- note position maps to a stable zone, ring wedge, spiral step, or physical LED angle
- octave maps to brightness, ring layer, spiral distance, and LED ring band
- note velocity maps to glow strength
- tempo maps to a soft center pulse

The product should feel calm, readable, and musical. Avoid flashing, harsh
brightness, and chaotic motion.

## Current User Experience

The app is launched with:

```bash
python main.py
```

The user can:

- drop MIDI files into the app
- build and edit multiple playlists
- search the local library
- play, pause, stop, seek, skip, and autoplay songs
- switch between bar, ring, spiral ring, spiral LED, and note-even LED ring visualizers
- use keyboard mode to manually trigger notes
- open a music debugger window

## Core Files

| File | Purpose |
| --- | --- |
| `main.py` | Main pygame app, UI, playback, visualization, and CLI entry points |
| `music_debugger.py` | Separate debugger window for note timing, piano roll, ring view, LED view, and diagnostic stream |
| `led_adapters.py` | Smart LED adapter interface and mock LED output |
| `renderer_smoke_test.py` | Lightweight MIDI/audio regression checks |
| `midi_test_fixtures.py` | Generates local MIDI fixtures for smoke testing |

## Visual Model

`NOTE_MAP` in `main.py` is the canonical note/color/position mapping. It
contains all 12 chromatic notes.

Visualizer modes:

- `bars`: horizontal layout with 12 note zones
- `rings`: circular chromatic keyboard order, with inner rings for lower
  octaves and outer rings for higher octaves
- `spiral_ring`: large ring-style cells on one continuous chromatic spiral
- `spiral`: small LED-style cells on the same continuous chromatic spiral
- `leds`: note-even RGBW ring preview for future hardware work
- `led2`: low-complexity RGBW preview with 1 BPM LED plus 1 LED per
  note/octave cell

Important visual behavior:

- active notes should glow strongly but softly
- repeated notes should feel distinct and bouncy
- previous notes fade rather than hard-cut
- notes are rendered consistently without melody-specific boosts
- ring, spiral ring, spiral LED, and LED modes include a fuzzy note-family glow across octaves while
  preserving the exact active octave cell
- the ring center is a soft white BPM pulse, not a text label

## Audio Model

The app currently has two user-facing MIDI audio renderers:

- `MIDI SND`: simple local synthesized MIDI sound
- `SCORE SND`: optional MuseScore-backed SoundFont render for clearer imported
  MIDI playback

The BASS slider raises or lowers low-register note velocity and applies a broad
low-frequency shelf to rendered WAV output.

Keyboard mode and clickable visual cells use the same internal soft tone family
for quick note previews.

## Generated Local Data

These paths are local runtime state and should not be committed:

- `.venv/`
- `.lumascale_audio/`
- `.lumascale_playlists.json`
- `library/`
- `midi/test_fixtures/`

The only committed MIDI file is the small demo sample:

- `midi/twinkle-twinkle-little-star.mid`

## Hardware Direction

Real smart light support is scaffolded, not complete. `led_adapters.py` defines
the future adapter boundary. The current app should continue to work without any
hardware connected.

## Quality Checks

Useful checks:

```bash
.venv/bin/python -m py_compile main.py music_debugger.py
.venv/bin/python renderer_smoke_test.py
```

## Product Taste

When changing UI or visuals, bias toward:

- calm
- soft
- clear note identity
- readable note identity
- nursery-safe brightness
- less UI clutter
- no strobing
- no harsh audio

When changing audio, prioritize:

- recognizable song structure
- crisp note starts
- controlled sustain
- balanced note dynamics without automatic melody isolation
