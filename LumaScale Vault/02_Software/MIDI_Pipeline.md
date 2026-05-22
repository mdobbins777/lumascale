---
note_type: software
area: 02_Software
status: active
tags:
  - lumascale
  - software
  - midi-pipeline
---

## Purpose

Document how MIDI files become visual events and optional audio.

## Current Facts

- MIDI parsing uses `pretty_midi`.
- `load_midi_events` skips drum instruments.
- Each supported note becomes a `VisualNoteEvent`.
- MIDI pitch maps to a 12-note chromatic `NOTE_MAP` entry.
- Octave is derived from MIDI pitch.
- Velocity is clamped from 1 to 127.
- Duration is preserved for debugger/timeline use.
- Events are sorted by start time.
- Empty supported note lists raise `ValueError`.

## Deterministic Visual Maps

- `VISUAL_MAP_DIR = library/visual_maps`.
- `VISUAL_MAP_VERSION = chromatic-12-v3-balanced-60fps`.
- `midi_file_fingerprint` hashes MIDI bytes.
- `safe_visual_map_stem` creates a stable filename stem.
- `ensure_visual_map_for_midi` loads or creates a map.
- `build_visual_event_plan` buckets events at 60 FPS.
- Same-zone repeats inside one frame are combined into a stronger pulse.
- Different note zones are preserved.

## CLI Maintenance

`--map-imported-songs` precomputes deterministic maps for existing library and MIDI paths found by the app. It is a current maintenance command, not the old removed YouTube/import/review pipeline.

## Open Questions

- Should visual maps remain ignored runtime cache or become a formal debug artifact?
- How should messy MIDI files be simplified while preserving song identity?
- Should drummer/percussion information ever affect tempo pulse without mapping to note colors?

## Next Actions

- Add unit tests for pitch-to-note, octave, event planning, and visual map fingerprint behavior.
- Keep visual maps deterministic when changing note planning.
