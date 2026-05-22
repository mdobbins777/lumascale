---
note_type: product
area: 01_Product
status: active
tags:
  - lumascale
  - product
  - safety-and-parent-trust
---

## Purpose

Keep safety and trust requirements visible before the project adds hardware, packaging, or stronger product claims.

## Current Facts

- Repo docs require calm, readable, nursery-safe behavior.
- Current app includes `--night`, brightness controls, smoothing, and soft fades.
- Roadmap Phase 3 includes safe brightness caps and nighttime profiles.
- No sourced infant safety or LED safety research has been added to the repo yet.

## Decisions Made

- Avoid strobing, harsh flashes, rapid hard cuts, chaotic MIDI spam, and unsafe brightness behavior.
- Treat safety as a product requirement, not a visual polish pass.

## Open Questions

- What brightness limits are appropriate for the first physical prototype?
- Should there be a hard global brightness cap independent of UI state?
- How should night mode differ from normal mode on real LEDs?
- What sourced safety references should be used before making public claims?

## Next Actions

- Add sourced research to `06_Research/Infant_Safety.md` and `06_Research/LED_Safety.md`.
- Translate research into implementation requirements.
- Add tests or assertions for brightness caps once hardware behavior exists.
