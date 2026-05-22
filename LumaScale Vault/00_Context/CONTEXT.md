---
note_type: context
area: 00_Context
status: active
tags:
  - lumascale
  - context
---

## Purpose

This is the durable project brain for LumaScale. Use it as the first stop for Codex, ChatGPT, and future collaborators before changing the app.

This note is grounded in the current repository files, especially `README.md`, `docs/PROJECT_CONTEXT.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, and verified `rg` searches through the Python source.

Machine-readable context for GitHub/ChatGPT semantic search lives in:

- `LumaScale Vault/00_Context/CHATGPT_CONTEXT.yml`
- `LumaScale Vault/00_Context/SEMANTIC_INDEX.yml`

Beginner Chicago hardware build context lives in:

- `LumaScale Vault/03_Hardware/Chicago_MVP_Build_Plan.md`

## Current Facts

- Product: LumaScale is a local Python and pygame application that visualizes MIDI as a calm, deterministic musical light language.
- Product feel: soft, glowy, readable, musical, and nursery-safe.
- Repository URL: `https://github.com/mdobbins777/lumascale`
- Preferred local folder checked first: `/Users/michaeldobbins/Desktop/lumascale`
- Actual verified git root: `/Users/michaeldobbins/Desktop/LumaScale/build-a-local-python-mvp-called`
- Verified remote: `origin https://github.com/mdobbins777/lumascale.git`
- Current implementation is local only: no Spotify, no audio analysis, and no complete hardware connection.

## Verified Core Files

Current files verified with `rg --files`:

- `README.md`
- `docs/PROJECT_CONTEXT.md`
- `docs/ARCHITECTURE.md`
- `docs/ROADMAP.md`
- `main.py`
- `music_debugger.py`
- `led_adapters.py`
- `renderer_smoke_test.py`
- `midi_test_fixtures.py`
- `requirements.txt`
- `launch_lumascale.command`
- `midi/twinkle-twinkle-little-star.mid`
- `CHANGELOG.md`
- `CONTRIBUTING.md`
- `SECURITY.md`
- `LICENSE`
- `CODE_OF_CONDUCT.md`

Do not list deleted or absent modules as current source files. `CHANGELOG.md` confirms the experimental import pipeline and second MIDI renderer were removed.

## Current Core App Behavior

- Launch defaults to app mode when no mode flag is passed.
- Users can drag `.mid` and `.midi` files or folders into the app.
- The app supports multiple named playlists, local library search, playlist rename, playlist delete, track delete, autoplay, play/pause/stop, seek, previous, and next.
- Keyboard mode maps `A/W/S/E/D/F/T/G/Y/H/U/J` to the 12 chromatic notes.
- Visual cells are clickable. Bar cells trigger a note at octave 4. Ring, spiral, and LED cells trigger note plus octave.
- The `DBG` button or `--music-debugger` opens the separate debugger window.
- The app saves local playlist state to `.lumascale_playlists.json`.
- Dropped or loaded MIDI files can create deterministic visual maps in `library/visual_maps/`.

## Verified Mapping Rules

Canonical mapping: `NOTE_MAP` in `main.py`.

| Position | Note Labels | Internal Note | Pitch Class | Keyboard Key | RGB |
| --- | --- | --- | --- | --- | --- |
| 1 | C | `C` | 0 | A | `(255, 72, 84)` |
| 2 | C#/Db | `C_SHARP` | 1 | W | `(255, 106, 70)` |
| 3 | D | `D` | 2 | S | `(255, 142, 58)` |
| 4 | D#/Eb | `D_SHARP` | 3 | E | `(255, 184, 72)` |
| 5 | E | `E` | 4 | D | `(255, 220, 88)` |
| 6 | F | `F` | 5 | F | `(88, 214, 141)` |
| 7 | F#/Gb | `F_SHARP` | 6 | T | `(78, 212, 183)` |
| 8 | G | `G` | 7 | G | `(84, 211, 224)` |
| 9 | G#/Ab | `G_SHARP` | 8 | Y | `(82, 184, 240)` |
| 10 | A | `A` | 9 | H | `(96, 151, 255)` |
| 11 | A#/Bb | `A_SHARP` | 10 | U | `(136, 129, 255)` |
| 12 | B | `B` | 11 | J | `(180, 112, 255)` |

Core mapping:

- Note identity maps to color.
- Pitch class and note position map to stable visual zones.
- Octave maps to brightness, ring layer, spiral distance, or LED layer.
- Velocity maps to glow strength.
- Tempo and beat map to a soft center pulse.
- Active notes glow; prior notes fade.
- Repeated same-zone notes inside a 60 FPS frame are combined into a stronger pulse by `build_visual_event_plan`.
- Drums are skipped by `load_midi_events`.

## Verified Visualizer Modes

`main.py` defines:

```python
VISUAL_MODES = ("bars", "rings", "spiral_ring", "spiral", "leds", "led2")
```

Sidebar button labels:

- `bars` -> `BARS`
- `rings` -> `RING`
- `spiral_ring` -> `SPRL RING`
- `spiral` -> `SPRL LED`
- `leds` -> `LED`
- `led2` -> `LED2`

Verified behavior:

- `bars`: 12 horizontal note zones.
- `rings`: circular chromatic keyboard order, lower octaves inside and higher octaves outside.
- `spiral_ring`: large ring-style cells on one continuous chromatic spiral.
- `spiral`: small LED-style cells on the same continuous chromatic spiral.
- `leds`: note-even RGBW hardware preview, 1,449 LEDs across 17 rings.
- `led2`: low-complexity hardware preview, 61 LEDs total.

## Verified Audio Renderer Constraints

`main.py` defines:

```python
AUDIO_MODES = ("midi", "score")
NATIVE_AUDIO_MODES = ()
```

User-facing labels:

- `midi` -> `MIDI SND`
- `score` -> `SCORE SND`

Current behavior:

- `MIDI SND` is the legacy local renderer.
- `SCORE SND` tries a local MuseScore command-line render with `MuseScore Basic`.
- If MuseScore is missing or rendering fails, `SCORE SND` falls back to `MIDI SND`.
- `MIDI SND 2` is not present in the current repo and must not be documented as current.
- `make_midi_audio_file` is the main audio entry point.
- `make_score_audio_file` handles the MuseScore path.
- `prepare_midi_for_audio` applies sharpness, tempo, and bass before rendering.
- `apply_bass_shelf` applies a broad low-frequency shelf to rendered WAV output.
- Audio cache path is `.lumascale_audio/`.
- Current sample rate is `22050`.
- Current audio volume constant is `0.28`.
- Current audio fade is `0.025` seconds.
- `LUMASCALE_MUSESCORE` can point at a MuseScore binary.
- On macOS, the code checks `/Applications/MuseScore 4.app/Contents/MacOS/mscore` plus other MuseScore paths and PATH names.

## Verified CLI Commands

Main app parser options verified by `.venv/bin/python main.py --help`:

- `--app`
- `--demo`
- `--midi MIDI`
- `--keyboard`
- `--fullscreen`
- `--night`
- `--no-audio`
- `--music-debugger`
- `--audio-mode {midi,score}`
- `--visualizer {bars,rings,spiral_ring,spiral,leds,led2}`
- `--led-adapter {none,mock}`
- `--led-host LED_HOST`
- `--map-imported-songs`

Debugger parser options verified by `.venv/bin/python music_debugger.py --help`:

- `--self-test`
- `--duration DURATION`

## Verified Hardware Prototype Direction

- Real smart light support is scaffolded, not complete.
- `led_adapters.py` defines `LEDZone`, `LEDFrame`, `LEDAdapter`, `NullLEDAdapter`, `MockLEDAdapter`, and `create_led_adapter`.
- Default adapter is `none`, which uses `NullLEDAdapter`.
- `--led-adapter mock` prints throttled frame data to the terminal.
- `build_led_frame` converts screen note state into note, pitch class, color, and intensity zones.
- Roadmap Phase 3 calls for connecting the LED adapter to a real local smart light controller, prototyping wall-powered halo lighting, connecting the note-even LED ring preview to physical output, and adding safe brightness caps/nighttime profiles.
- Current CAD MVP uses the `LED2` count physically as a 61-pixel one-strip spiral puck with diffuser, rear service cover, recessed 5.5/2.1 mm DC input, and hidden electronics.
- Recommended novice Chicago path: bench-test 10-20 LEDs first, test the real strip against the spiral, use Chicago Public Library Maker Lab for fabrication/diffuser help, use Pumping Station: One for electronics sanity checks, and use mHUB or paid shops only after the basic prototype works.

## Nursery-Safe Constraints

Preserve the product feel:

- Calm, soft, readable, musical.
- No strobing.
- No harsh flashes.
- No rapid hard cuts.
- No chaotic MIDI spam.
- No nightclub visuals.
- No unsafe brightness behavior.
- Prefer fading, smoothing, capped brightness, and night mode behavior.

## Generated And Local-Only Data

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
- local personal MIDI libraries

If `.env` is used, never commit secrets such as API keys.

## Current Roadmap

From `docs/ROADMAP.md`:

- Phase 1: local visual prototype with stable note/color/octave mapping, MIDI playback, keyboard mode, playlist and library management, visualizer modes, music debugger, and local generated audio.
- Phase 2: better MIDI playback and visual clarity, especially messy MIDI files, repeated notes, deterministic visual maps, debugger diagnostics.
- Phase 3: hardware prototype with real local LED controller, wall-powered halo lighting, note-even LED physical output, brightness caps, and nighttime profiles.
- Phase 4: productization with desktop packaging, onboarding/setup checks, friendly logs, diagnostics, and automated tests.

## Open Questions

- Which exact 60 LED/m-class strip should become the first real physical LED spiral?
- Which smart LED controller and protocol should `LEDAdapter` target first?
- What exact brightness caps and night profiles are appropriate for nursery use?
- What tests should be added first around playlists, library behavior, visual mapping, and renderer regressions?
- Should deterministic visual maps be treated as cache-only runtime data or as inspectable artifacts for debugging?
- What product claims can be made safely after sourced research on infant safety, LED safety, and music education?

## Verification Commands

```bash
.venv/bin/python -m py_compile main.py music_debugger.py led_adapters.py
.venv/bin/python renderer_smoke_test.py
.venv/bin/python main.py --help
.venv/bin/python main.py
.venv/bin/python main.py --demo
```

Additional verified parser commands:

```bash
.venv/bin/python main.py --midi midi/twinkle-twinkle-little-star.mid
.venv/bin/python main.py --midi midi/twinkle-twinkle-little-star.mid --no-audio
.venv/bin/python main.py --midi midi/twinkle-twinkle-little-star.mid --audio-mode midi
.venv/bin/python main.py --midi midi/twinkle-twinkle-little-star.mid --audio-mode score
.venv/bin/python main.py --visualizer rings
.venv/bin/python main.py --visualizer spiral_ring
.venv/bin/python main.py --visualizer spiral
.venv/bin/python main.py --visualizer leds
.venv/bin/python main.py --visualizer led2
.venv/bin/python main.py --keyboard
.venv/bin/python main.py --map-imported-songs
.venv/bin/python main.py --midi midi/twinkle-twinkle-little-star.mid --music-debugger
.venv/bin/python main.py --midi midi/twinkle-twinkle-little-star.mid --led-adapter mock
.venv/bin/python music_debugger.py --help
.venv/bin/python music_debugger.py --self-test --duration 5
```
