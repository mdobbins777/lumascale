# LumaScale Project Context

This document is written for future AI assistants and collaborators who need a
fast mental model of the app.

## Product Intent

LumaScale is a local Python prototype for a nursery-safe musical light language.
It teaches this mapping:

- note identity maps to color
- note position maps to a stable zone or ring wedge
- octave maps to brightness and ring layer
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
- switch between bar and ring visualizers
- use keyboard mode to manually trigger notes
- open a music debugger window
- import YouTube audio into a pending MIDI review queue
- approve one generated MIDI candidate into the local library

## Core Files

| File | Purpose |
| --- | --- |
| `main.py` | Main pygame app, UI, playback, visualization, CLI entry points |
| `music_debugger.py` | Separate debugger window for note timing, piano roll, and ring view |
| `midi_lullaby_renderer.py` | Upgraded `MIDI SND 2` role-aware MIDI-to-lullaby renderer |
| `led_adapters.py` | Smart LED adapter interface and mock LED output |
| `youtube_search.py` | YouTube Data API search helper |
| `youtube_import.py` | YouTube audio import and conversion orchestration |
| `stem_separation.py` | Demucs stem separation wrapper |
| `midi_conversion.py` | Basic Pitch MIDI conversion wrapper |
| `midi_cleaning.py` | Lullaby-oriented MIDI cleanup |
| `midi_analysis.py` | MIDI candidate scoring and warnings |
| `review_queue.py` | Pending, approved, and rejected import management |
| `pipeline_runtime.py` | External pipeline Python/runtime helpers |
| `renderer_smoke_test.py` | Lightweight renderer regression checks |
| `midi_test_fixtures.py` | Generates local MIDI fixtures for renderer testing |

## Visual Model

`NOTE_MAP` in `main.py` is the canonical note/color/position mapping. It
contains all 12 chromatic notes.

Visualizer modes:

- `bars`: horizontal layout with 12 note zones
- `rings`: circular chromatic keyboard order, with inner rings for lower
  octaves and outer rings for higher octaves

Important visual behavior:

- active notes should glow strongly but softly
- repeated notes should feel distinct and bouncy
- previous notes fade rather than hard-cut
- melody notes are boosted relative to accompaniment
- ring mode includes a fuzzy note-family glow across octaves while preserving
  the exact active octave cell
- the ring center is a warm yellow BPM pulse, not a text label

## Audio Model

The app intentionally keeps two MIDI audio renderers:

- `MIDI SND`: legacy simple synthesized MIDI sound
- `MIDI SND 2`: role-aware lullaby renderer

`MIDI SND 2` should not be treated as just an instrument patch. It parses MIDI,
classifies note roles, simplifies dense arrangements, shapes durations and
velocities, humanizes timing, layers sound design internally, and applies a
gentle mix chain.

Do not remove `MIDI SND`; it is needed for A/B comparison.

## Generated Local Data

These paths are local runtime state and should not be committed:

- `.env`
- `.venv/`
- `.venv-pipeline/`
- `.lumascale_audio/`
- `.lumascale_playlists.json`
- `imports/`
- `library/`
- `midi/test_fixtures/`

The only committed MIDI file is the small demo sample:

- `midi/twinkle-twinkle-little-star.mid`

## YouTube Pipeline

The import flow is intentionally review-gated:

```text
YouTube search
-> select video
-> yt-dlp audio extraction
-> ffmpeg WAV conversion
-> Demucs stem separation
-> Basic Pitch MIDI conversion
-> lullaby MIDI cleaning
-> candidate analysis and ranking
-> pending review
-> approve one candidate into library or reject import
```

Never auto-add generated MIDI candidates to the main library.

## Hardware Direction

Real smart light support is scaffolded, not complete. `led_adapters.py` defines
the future adapter boundary. The current app should continue to work without any
hardware connected.

## Quality Checks

Useful checks:

```bash
.venv/bin/python -m py_compile main.py music_debugger.py midi_lullaby_renderer.py
.venv/bin/python renderer_smoke_test.py
```

For renderer diagnostics:

```bash
python main.py --midi-render-debug midi/twinkle-twinkle-little-star.mid
```

## Product Taste

When changing UI or visuals, bias toward:

- calm
- soft
- clear note identity
- readable melody
- nursery-safe brightness
- less UI clutter
- no strobing
- no harsh audio

When changing audio, prioritize:

- recognizable melody
- crisp note starts
- controlled sustain
- low-mid cleanup
- melody louder than accompaniment
- gentle but not muddy reverb
