---
note_type: software
area: 02_Software
status: active
tags:
  - lumascale
  - software
  - visualizers
---

## Purpose

Document the current visualizer modes and their verified constraints.

## Current Facts

`main.py` defines:

```python
VISUAL_MODES = ("bars", "rings", "spiral_ring", "spiral", "leds", "led2")
```

Current button cycle:

- `BARS`
- `RING`
- `SPRL RING`
- `SPRL LED`
- `LED`
- `LED2`

## Mode Notes

- `bars`: horizontal zones, one per chromatic note.
- `rings`: chromatic keyboard order around a circle; octaves 2 through 6 are concentric layers.
- `spiral_ring`: large readable ring-style cells on one continuous chromatic spiral.
- `spiral`: small LED-style cells on the same continuous chromatic spiral.
- `leds`: note-even RGBW hardware preview, 1,449 total LEDs across 17 rings.
- `led2`: low-complexity hardware preview with 1 white BPM LED and 60 note/octave LEDs.

## Shared Behavior

- `NOTE_MAP` controls color, labels, pitch class, and position.
- `RING_OCTAVES = (2, 3, 4, 5, 6)`.
- Lower octaves are inner layers.
- Higher octaves are outer layers.
- The center is a soft BPM pulse in ring, spiral, and LED-style modes.
- Family glow can connect the same note across octaves while preserving exact active octave cells.

## Safety Constraints

- Use fades and glows, not hard flashes.
- Keep brightness bounded by current brightness and night-mode behavior.
- Preserve deterministic mapping.
- Avoid melody-specific visual hacks unless explicitly requested.

## Next Actions

- Add visualizer regression checks for mode existence and key geometry.
- Consider screenshot or pixel checks only if they can remain stable.
- Keep debugger mirror modes aligned with main visualizer modes.
