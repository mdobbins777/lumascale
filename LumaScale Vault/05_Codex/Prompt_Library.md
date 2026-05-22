---
note_type: codex
area: 05_Codex
status: active
tags:
  - lumascale
  - codex
  - prompt-library
---

## Purpose

Reusable prompts for Codex and ChatGPT work on LumaScale.

## 1. Debugging A Repo Issue

```text
You are working in the LumaScale repo. First read README.md, docs/PROJECT_CONTEXT.md, docs/ARCHITECTURE.md, docs/ROADMAP.md, and LumaScale Vault/00_Context/CONTEXT.md. Use rg --files and rg to verify current files and relevant functions before editing. Debug this issue: [describe issue]. Preserve playlist, library, playback, visualizer, debugger, keyboard, and current audio renderer behavior unless the fix requires a scoped change. Do not reintroduce removed pipeline files. Run the narrowest useful checks and do not commit.
```

## 2. Adding A Small UI Feature

```text
You are adding a small UI feature to the LumaScale pygame app. Read the current context notes and inspect main.py around UIState, draw_sidebar, handle_app_mouse_down, and run_visualizer. Keep the UI calm, compact, and consistent with the existing sidebar. Preserve current playlist, library, playback, visualizer, debugger, and keyboard behavior. Add only the smallest needed state and tests/checks. Run py_compile and main.py --help if CLI behavior changes. Do not commit.
```

## 3. Changing Visualizer Behavior Safely

```text
You are changing LumaScale visualizer behavior. Verify NOTE_MAP, VISUAL_MODES, RING_OCTAVES, draw_frame, and the specific draw_* visualizer functions with rg before editing. Preserve deterministic note identity, fixed chromatic position, octave layering, velocity glow, and soft tempo pulse. Avoid strobing, harsh flashes, rapid hard cuts, and chaotic MIDI spam. Keep debugger mirror behavior aligned when relevant. Run py_compile and manually launch the affected visualizer mode if possible. Do not commit.
```

## 4. Improving Audio Rendering Without Breaking Legacy Renderer

```text
You are improving LumaScale audio rendering. Verify AUDIO_MODES, make_midi_audio_file, make_score_audio_file, prepare_midi_for_audio, apply_bass_shelf, and renderer_smoke_test.py. Preserve MIDI SND as the legacy local renderer and keep SCORE SND optional with fallback to MIDI SND. Do not add or document MIDI SND 2 unless it exists in the repo. Keep generated audio in .lumascale_audio/ and out of Git. Run py_compile and renderer_smoke_test.py. Do not commit.
```

## 5. Working On MIDI Parsing Playback Visual Mapping

```text
You are working on MIDI parsing, playback, or visual mapping in LumaScale. Inspect NOTE_MAP, VisualNoteEvent, MidiLoadResult, load_midi_events, build_visual_event_plan, ensure_visual_map_for_midi, update_midi_mode, and debugger message functions. Preserve non-drum note extraction, deterministic mapping, 60 FPS visual planning, velocity-to-glow behavior, and octave layers. Do not add melody-specific hacks without an explicit request. Run py_compile and renderer_smoke_test.py for risky changes. Do not commit.
```

## 6. Working On Hardware Scaffold Or LED Adapters

```text
You are working on the LumaScale hardware scaffold. Inspect led_adapters.py, build_led_frame, LED visualizer constants, --led-adapter, and --led-host. Keep the app usable with no hardware connected. Preserve NullLEDAdapter and MockLEDAdapter behavior. Do not hard-code a real controller path without a clear adapter boundary. Keep brightness and nursery-safe constraints in mind. Run py_compile and a mock adapter command with a MIDI file when possible. Do not commit.
```

## 7. Updating The Vault After A Code Change

```text
Update the LumaScale Vault after a code change. First use rg --files and rg to verify the current source facts. Update only notes affected by the change, especially 00_Context/CONTEXT.md, CODEX_RULES.md, DECISIONS.md, OPEN_QUESTIONS.md, and relevant 02_Software notes. Do not invent future features. If a feature was removed, document it as removed only when confirmed by repo files, docs, or changelog. Do not commit.
```
