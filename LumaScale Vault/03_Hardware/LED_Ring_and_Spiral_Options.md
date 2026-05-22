---
note_type: hardware
area: 03_Hardware
status: planning
tags:
  - lumascale
  - hardware
  - led-ring-and-spiral-options
---

## Purpose

Track current visual hardware previews and candidate physical directions.

## Current Facts

`main.py` has two hardware preview modes:

- `leds`: note-even RGBW ring preview.
- `led2`: simple 61 LED preview.

`leds` current constants:

- `LED_NOTE_ROWS_PER_OCTAVE = 3`
- `LED_RING_COUNTS = (1, 8, 12, 24, 36, ..., 180)`
- `LED_TOTAL_COUNT = 1449`
- Two innermost rings are BPM-only.
- 15 note rings are divided across 5 octave bands.
- Every note ring is divisible by 12.

`led2` current constants:

- `LED2_TOTAL_COUNT = 1 + 12 * len(RING_OCTAVES)`
- With current octaves 2 through 6, total is 61 LEDs.
- One center white LED is for BPM.
- One LED per note/octave cell.

## Options

- Full note-even ring: closest to current `leds` preview but high LED count.
- LED2 screen ring: lower software complexity, but five separate physical rings make assembly harder.
- LED2 physical spiral: same 61-pixel count, easier one-strip assembly, and still mappable to notes/octaves in software.

## MVP Direction

- Use the `LED2` count for the first physical MVP.
- Current CAD assumes a 210 mm puck, 8.5 mm LED holes, and one continuous 61-pixel spiral strip route that starts near the bottom power entry and ends at the center pulse LED.
- The physical spiral is an assembly choice; note/octave meaning should be mapped onto physical strip indices in firmware or `LEDAdapter`.
- Use the full 1,449 LED note-even preview later only if the 61-light prototype proves fun, readable, and safe.

## Open Questions

- Is 1,449 LEDs too complex for the first prototype?
- Is 61 LEDs enough to communicate the product idea after a real LED/diffuser test?
- Should the physical object prioritize learnability, softness, cost, or manufacturability first?

## Next Actions

- Test print or drill a small sample with a real 60 LED/m-class strip before printing the whole LED2 carrier.
- Estimate power and brightness for both layouts before buying parts.
