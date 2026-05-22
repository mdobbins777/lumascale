---
note_type: software
area: 02_Software
status: active
tags:
  - lumascale
  - software
  - testing-and-verification
---

## Verified Commands

```bash
.venv/bin/python -m py_compile main.py music_debugger.py led_adapters.py
.venv/bin/python renderer_smoke_test.py
.venv/bin/python main.py --help
.venv/bin/python main.py
.venv/bin/python main.py --demo
```

No command adjustment was needed: all listed files exist in the current repo.

Additional verified commands:

```bash
.venv/bin/python main.py --midi midi/twinkle-twinkle-little-star.mid
.venv/bin/python main.py --midi midi/twinkle-twinkle-little-star.mid --no-audio
.venv/bin/python main.py --midi midi/twinkle-twinkle-little-star.mid --audio-mode midi
.venv/bin/python main.py --midi midi/twinkle-twinkle-little-star.mid --audio-mode score
.venv/bin/python main.py --keyboard
.venv/bin/python main.py --visualizer rings
.venv/bin/python main.py --visualizer spiral_ring
.venv/bin/python main.py --visualizer spiral
.venv/bin/python main.py --visualizer leds
.venv/bin/python main.py --visualizer led2
.venv/bin/python main.py --midi midi/twinkle-twinkle-little-star.mid --music-debugger
.venv/bin/python main.py --midi midi/twinkle-twinkle-little-star.mid --led-adapter mock
.venv/bin/python main.py --map-imported-songs
.venv/bin/python music_debugger.py --help
.venv/bin/python music_debugger.py --self-test --duration 5
```

## Current Verification Results

- `py_compile` passed for `main.py`, `music_debugger.py`, and `led_adapters.py`.
- `main.py --help` printed the verified CLI options.
- `music_debugger.py --help` printed debugger options.
- `renderer_smoke_test.py` passed and rendered six generated MIDI fixtures.
- In this environment, the renderer smoke test produced both legacy synth WAVs and Score SND WAVs, so MuseScore was available for the smoke run.

## What To Run By Change Type

- Source-only Python change: `py_compile`.
- MIDI loader, renderer, or audio controls: `renderer_smoke_test.py`.
- CLI flags: `main.py --help`.
- Debugger parser: `music_debugger.py --help`.
- Visualizer behavior: manually run the relevant `--visualizer` mode.
- LED adapter scaffold: run with `--led-adapter mock` and a MIDI file.

## Generated Test Artifacts

These are runtime/generated and should not be committed:

- `.lumascale_audio/`
- `midi/test_fixtures/`
- `library/`
- `.lumascale_playlists.json`

## Open Questions

- What automated coverage should be added for playlist and library behavior?
- Can visualizer geometry be tested without brittle screenshots?
- Should smoke tests run Score SND conditionally, as they do now, or mock MuseScore fallback?
