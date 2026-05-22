---
note_type: context
area: 00_Context
status: active
tags:
  - lumascale
  - context
  - decisions
---

## Purpose

Record durable product and engineering decisions so the project does not re-litigate them accidentally.

## Decisions Made

- LumaScale Phase 1 is a local Python and pygame prototype.
- MIDI is the current musical input path.
- The visual mapping is deterministic and centered on `NOTE_MAP` in `main.py`.
- Note identity maps to color.
- Pitch class and position map to a stable visual zone.
- Octave maps to brightness, ring layer, spiral layer, or LED layer.
- Velocity maps to glow strength.
- Tempo maps to a soft center pulse.
- The app keeps the legacy `MIDI SND` renderer.
- The app adds optional `SCORE SND` through local MuseScore and falls back to `MIDI SND`.
- Current visualizer modes are `bars`, `rings`, `spiral_ring`, `spiral`, `leds`, and `led2`.
- Hardware is behind `LEDAdapter` and is not complete.
- Generated runtime files stay out of Git.
- First physical MVP CAD direction is the `LED2` layout: 61 lights total, one center BPM LED plus five 12-note octave rings.
- The first CAD concept is a 210 mm light puck with an LED carrier, translucent diffuser disk, retaining ring, basic controller rails, cable exit, keyhole hanger, and optional tabletop stand.
- The 1,449 LED preview remains a future/high-complexity concept, not the first physical build target.

## Removed Or Non-Current

- `CHANGELOG.md` says the experimental import pipeline and second MIDI renderer were removed.
- `rg --files` does not show current YouTube/import/review pipeline source files.
- Do not treat deleted files such as `youtube_import.py`, `review_queue.py`, or old MIDI pipeline modules as current implementation.

## Open Decisions

- Exact physical LED part choice for the LED2 MVP.
- First real LED controller/protocol.
- Brightness cap policy for nursery and night use.
- Scope of automated tests before hardware work.
- Whether visual maps remain cache-only or become a formal debugging artifact.
