---
note_type: design
area: 04_Design
status: active
tags:
  - lumascale
  - design
  - note-color-position-map
---

## Purpose

Keep the canonical note map easy to inspect outside the code.

## Current Facts

Canonical source: `NOTE_MAP` in `main.py`.

| Position | Labels | Internal Note | Pitch Class | Key | Color |
| --- | --- | --- | --- | --- | --- |
| 1 | C | `C` | 0 | A | Red `(255, 72, 84)` |
| 2 | C#/Db | `C_SHARP` | 1 | W | Red-orange `(255, 106, 70)` |
| 3 | D | `D` | 2 | S | Orange `(255, 142, 58)` |
| 4 | D#/Eb | `D_SHARP` | 3 | E | Amber `(255, 184, 72)` |
| 5 | E | `E` | 4 | D | Yellow `(255, 220, 88)` |
| 6 | F | `F` | 5 | F | Green `(88, 214, 141)` |
| 7 | F#/Gb | `F_SHARP` | 6 | T | Green-cyan `(78, 212, 183)` |
| 8 | G | `G` | 7 | G | Cyan `(84, 211, 224)` |
| 9 | G#/Ab | `G_SHARP` | 8 | Y | Cyan-blue `(82, 184, 240)` |
| 10 | A | `A` | 9 | H | Blue `(96, 151, 255)` |
| 11 | A#/Bb | `A_SHARP` | 10 | U | Blue-violet `(136, 129, 255)` |
| 12 | B | `B` | 11 | J | Violet `(180, 112, 255)` |

## Rules

- Accidentals use one shared enharmonic zone.
- The chromatic order is used across bars, rings, spiral, and LED previews.
- Changing `NOTE_MAP` affects keyboard mapping, labels, colors, visualizers, and debugger config.

## Open Questions

- Should hardware label note names physically?
- Should colors be adjusted for real LED color rendering while preserving identity?
