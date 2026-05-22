---
note_type: product
area: 01_Product
status: active
tags:
  - lumascale
  - product
  - user-journey-infant-to-kid
---

## Purpose

Sketch the product progression from calming nursery visualizer to a recognizable music-learning object.

## Current Facts

- The current app supports local MIDI playback, keyboard mode, playlist/library management, and multiple visualizer modes.
- The mapping is stable enough to support learning over time.
- No child-specific onboarding flow exists in the repo.

## Journey Hypothesis

- Infant: soft ambient musical light that feels safe and consistent.
- Toddler: repeated songs make note colors and positions familiar.
- Young kid: keyboard mode and clickable cells become playful note discovery.
- Later: hardware form factor can turn the mapping into a room object.

## Decisions Made

- Keep note identity stable.
- Keep pitch position stable.
- Use octave as brightness/layer rather than a separate color system.

## Open Questions

- Which age range drives the first product prototype?
- Should parent controls be separate from child interaction?
- What UI should exist if this becomes a packaged desktop or hardware product?

## Next Actions

- Define one concrete first-use journey.
- Test whether the visual language is understandable without explanation.
- Avoid adding educational claims before research.
