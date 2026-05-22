---
note_type: codex
area: 05_Codex
status: active
tags:
  - lumascale
  - codex
  - task-backlog
---

## Purpose

Track practical future tasks grounded in the current roadmap and repo.

## Current Backlog

- Add automated tests around playlist persistence.
- Add automated tests around library search and library deletion behavior.
- Add tests around `build_visual_event_plan`.
- Add tests around MIDI pitch, octave, velocity, and non-drum extraction.
- Add renderer fallback tests for `SCORE SND` unavailable or failed.
- Improve balanced note planning on messy MIDI files.
- Improve repeated-note visual clarity without harsh flashing.
- Improve deterministic visual maps for dropped songs.
- Improve debugger diagnostics for note timing and velocity.
- Prototype a real `LEDAdapter` target after hardware controller choice.
- Add safe brightness caps and nighttime profiles for hardware.
- Create a 10-20 LED WLED or ESP32 bench test before full hardware integration.
- Create a spiral strip bend test and update CAD if the inner radius is too tight.
- Create a simple wiring diagram for ESP32, 5V power, level shifter, resistor, capacitor, fuse, and LED strip.
- Decide whether first `LEDAdapter` talks to WLED over network or to custom ESP32 firmware over serial/network.
- Package as a desktop app.
- Add onboarding and setup checks.
- Add user-friendly logs and diagnostics.

## Not Backlog Unless Explicitly Requested

- Reintroducing removed YouTube/import/review pipeline features.
- Adding `MIDI SND 2`.
- Making MuseScore required.
- Committing generated audio or local MIDI libraries.

## Next Actions

- Pick one small test task before broad refactors.
- Keep each task tied to a verification command.
