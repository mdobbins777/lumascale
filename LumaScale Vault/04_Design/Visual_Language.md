---
note_type: design
area: 04_Design
status: active
tags:
  - lumascale
  - design
  - visual-language
---

## Purpose

Define the design feel and behavior of LumaScale visuals.

## Current Facts

- Note identity maps to color.
- Note position maps to a stable location.
- Octave maps to brightness or layer.
- Velocity maps to glow strength.
- Tempo maps to a soft center pulse.
- Night mode caps brightness and softens blue/cyan notes.

## Design Principles

- Stable mapping over spectacle.
- Soft bloom over sharp flashes.
- Fades over hard cuts.
- Gentle rhythm over strobe.
- Musical clarity over chaotic density.

## Current Visual Behaviors

- Active notes glow strongly but softly.
- Previous notes fade.
- Resting notes keep a low tint to teach mapping.
- Ring and spiral modes show note family connections across octaves.
- Center pulse communicates beat without becoming a flashing warning light.

## Open Questions

- What is the ideal idle brightness for hardware?
- How should dense MIDI files be simplified visually?
- Should every visual mode be equally parent-facing, or are some developer previews?

## Next Actions

- Use screenshots to compare readability across modes.
- Keep visual changes tied to the canonical mapping.
