---
note_type: hardware
area: 03_Hardware
status: planning
tags:
  - lumascale
  - hardware
  - hardware-prototype
---

## Purpose

Capture the verified hardware direction without pretending that hardware is already complete.

## Current Facts

- Hardware support is scaffolded, not complete.
- `led_adapters.py` defines the adapter boundary.
- `main.py` can send frame data through `build_led_frame`.
- Default adapter is `none`.
- Mock adapter is available through `--led-adapter mock`.
- Roadmap Phase 3 includes real local smart light controller connection, wall-powered halo lighting, note-even LED output, brightness caps, and nighttime profiles.
- First CAD MVP direction now uses the low-complexity `LED2` count: 61 lights total on a one-strip physical spiral that starts near the bottom power entry and ends at the center pulse LED.
- CAD source: `hardware/cad/lumascale_mvp_led2_puck.py`.
- Assembled STEP: `hardware/cad/lumascale_mvp_led2_puck.step`.
- Exploded review STEP: `hardware/cad/lumascale_mvp_led2_exploded.step`.
- Printable/review 3MF: `hardware/cad/lumascale_mvp_led2_exploded.3mf`.
- The CAD now includes a visible MVP electronics stack in exploded view: 61 addressable spiral LED positions, one continuous strip-route placeholder, 8 mm diffused LED bodies, ESP32 Feather-size controller, 74AHCT125-style level shifter, fused 5V power distribution, bulk capacitor, data/power harness, and round 5.5/2.1 mm DC input.
- The assembled CAD now hides the electronics behind a removable rear service cover with screw holes, a preserved keyhole hanger, and a bottom power tunnel.
- The plug-in interface is a recessed bottom 5.5/2.1 mm DC barrel socket.
- The LED strip geometry is now a one-strip spiral routing placeholder with roughly 60 LED/m spacing; real strip bend radius still needs a test fit.

## Decisions Made

- Keep the screen app working without hardware.
- Keep LED output behind adapter interfaces.
- Preserve note, pitch class, color, and intensity in LED frame data.
- Use `LED2` as the first physical MVP layout before attempting the 1,449 LED preview.
- Model practical MVP electronics in CAD before picking a custom PCB or commercial enclosure.
- Keep the normal-use view enclosed: electronics are inspectable in the exploded model, but hidden in the assembled puck.
- Prefer the one-strip spiral for MVP assembly unless a real strip test shows the inner radius is too tight.

## Open Questions

- Which exact LED strip should be built first, and can it bend cleanly around the inner spiral?
- Which LED controller firmware path should be targeted first?
- What power and thermal constraints apply?
- What brightness cap belongs in hardware?
- What enclosure and diffuser can make the output soft enough?

## Next Actions

- Follow `LumaScale Vault/03_Hardware/Chicago_MVP_Build_Plan.md` for a novice-friendly local build path.
- Test-fit one real 60 LED/m-class strip against the spiral path before printing the full body.
- Choose a first controller target and protocol for `LEDAdapter`.
- Build a short spiral bench test before wiring all 61 pixels.
- Define brightness limits before building a full physical ring.
