---
note_type: context
area: 00_Context
status: active
tags:
  - lumascale
  - context
  - codex-rules
---

## Verified Commands

```bash
.venv/bin/python -m py_compile main.py music_debugger.py led_adapters.py
.venv/bin/python renderer_smoke_test.py
.venv/bin/python main.py --help
.venv/bin/python main.py
.venv/bin/python main.py --demo
```

No adjustment was needed for the requested command list: `main.py`, `music_debugger.py`, `led_adapters.py`, and `renderer_smoke_test.py` are present.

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

## Purpose

Give Codex and ChatGPT hard project rules for working in this repo.

## Current Facts

- Current repo root: `/Users/michaeldobbins/Desktop/LumaScale/build-a-local-python-mvp-called`
- Current remote: `https://github.com/mdobbins777/lumascale.git`
- Main code is in `main.py`.
- The music debugger is in `music_debugger.py`.
- LED adapter scaffold is in `led_adapters.py`.
- Smoke tests are in `renderer_smoke_test.py`.
- Test MIDI fixture generator is in `midi_test_fixtures.py`.

## Rules For Any Code Change

- Read `README.md`, `docs/PROJECT_CONTEXT.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md` before broad changes.
- Use `rg --files` and `rg` to verify current files, functions, modes, and commands.
- Do not invent modules, commands, constraints, visual modes, audio modes, or product features.
- Preserve playlist, library, playback, visualizer, debugger, and keyboard behavior unless explicitly asked to change it.
- Preserve the current audio renderer behavior.
- Keep `MIDI SND` as the legacy local renderer.
- Treat `SCORE SND` as optional and fallback-capable.
- Do not document or reintroduce `MIDI SND 2`; it is not present in the current repo.
- Do not reintroduce removed experimental import pipeline files or YouTube/review pipeline behavior unless explicitly requested.
- Keep changes small, readable, and easy to test.

## Safety And Product Taste

- Bias toward calm, soft, clear, readable, nursery-safe visuals.
- Avoid strobing, harsh flashes, rapid hard cuts, chaotic MIDI spam, nightclub visuals, and unsafe brightness behavior.
- Respect night mode and brightness caps.
- Repeated notes should feel distinct but not aggressive.

## Generated Files And Secrets

Do not commit:

- `.venv/`
- `.venv-pipeline/`
- `.env`
- `.env.*`
- `.lumascale_audio/`
- `.lumascale_playlists.json`
- `imports/`
- `library/`
- `midi/test_fixtures/`
- generated audio
- generated MIDI

If `.env` exists or is discussed, secrets such as API keys must not be committed.

## Before Finishing A Change

- Run the narrowest useful checks.
- For source-only Python changes, start with `py_compile`.
- For renderer or MIDI changes, run `renderer_smoke_test.py`.
- For CLI changes, run `main.py --help`.
- For visualizer changes, manually launch the relevant mode when possible.
- Update this vault after meaningful code, roadmap, product, or hardware decisions.
