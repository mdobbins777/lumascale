---
note_type: hardware
area: 03_Hardware
status: needs-research
tags:
  - lumascale
  - hardware
  - bom
---

## Purpose

Track bill-of-materials decisions only after parts are selected.

## Current Facts

- No physical parts are committed as final product selections in the repo.
- Current hardware implementation is a software scaffold.
- Current previews imply RGBW LEDs and future wall-powered halo lighting.
- The current MVP CAD models practical candidate envelopes for the LED2 puck: addressable LED layer, ESP32 Feather-size controller, 74AHCT125-style level shifter, fused 5V power distribution, bulk capacitor, wiring, diffuser, enclosure, rear electronics cover, and recessed 5.5/2.1 mm DC input.
- The CAD LED holes are 8.5 mm and now follow a one-strip spiral path.
- The spiral path has 61 LED centers with roughly 16.9 mm average pitch, close to a 60 LED/m addressable strip.

## Candidate Categories

- LED elements: 61 total addressable pixels on one 5V strip or equivalent flexible/cuttable assembly.
- LED strip/pixel routing: one continuous spiral path from the bottom power entry inward to the center pulse LED.
- Controller: ESP32 Feather V2-size board or equivalent ESP32 board that fits the rear rails.
- Data level shifting: 74AHCT125-style 3V-to-5V data buffer.
- Data protection: 300-500 ohm resistor near the first pixel.
- Power conditioning: 500-1000 uF electrolytic capacitor across LED 5V/GND near power entry.
- Power supply: 5V supply with current capacity chosen after setting software/hardware brightness caps.
- Wiring and connectors: common ground, 5V/GND injection as needed, and low-voltage strain relief.
- Power input: round panel-mount 5.5/2.1 mm DC jack or equivalent low-voltage connector, mounted in the bottom power tunnel.
- Diffuser: frosted acrylic, printed translucent disk, or other soft diffuser.
- Enclosure: opaque printed puck body, retaining ring, removable rear service cover, tabletop stand.
- Mounting hardware: M3 screws for retaining ring, zip ties or small screws for controller.
- Thermal management: verify temperature under worst permitted brightness, not theoretical full-white abuse.
- Safety components: fuse or current limiting, enclosed strain relief, brightness caps, no battery unless explicitly redesigned.

## Beginner Starter BOM

Buy for a bench test first, not the final puck.

- ESP32 development board or ESP32 Feather-size board.
- 1 meter 5V addressable LED strip, about 60 LED/m, WS2812B/SK6812-style.
- 5V DC power supply for testing, with enough current for low-brightness testing.
- Recessed or panel-mount 5.5/2.1 mm DC jack.
- 74AHCT125-style level shifter or Adafruit Pixel Shifter-style no-solder level shifter.
- 300-500 ohm resistor for the LED data line.
- 500-1000 uF electrolytic capacitor across LED 5V/GND near power entry.
- Inline fuse holder or fused power distribution option.
- Breadboard or PermaProto-style board for the first wiring version.
- Wires in red, black, and a third color for data.
- Terminal blocks, Wago-style lever connectors, heat shrink, zip ties, and cable strain relief.
- Multimeter.
- Small soldering kit if not using a maker space electronics bench.
- Frosted acrylic or translucent diffuser sample.
- PLA or PETG for enclosure test prints.

Do not buy yet:

- Custom PCB.
- Full production quantity LEDs.
- Battery pack.
- Custom injection-molded or commercial enclosure.
- Mains AC components inside the puck.

## Candidate Part References

- Adafruit NeoPixel Diffused 8mm Through-Hole LED, Product ID 1734: useful diffuser/body reference for the current 8.5 mm LED holes.
- Adafruit NeoPixel 60 LED/m strip, Product IDs such as 2507 or 1138: useful electrical and pitch reference for the one-strip spiral.
- Adafruit ESP32 Feather V2, Product ID 5400: controller envelope modeled in CAD.
- Adafruit 74AHCT125, Product ID 1787: level-shifter envelope and 3V-to-5V data role modeled in CAD.
- Adafruit round panel-mount 5.5/2.1 mm DC jack extension cable, Product ID 5607: power input envelope modeled in CAD.
- Adafruit NeoPixel Uberguide: source for capacitor, resistor, common-ground, and connection-order best practices.

## Open Questions

- Which exact 60 LED/m-class strip has the best bend behavior for the inner spiral?
- What brightness cap and max current budget are acceptable for supervised kid-safe use?
- What controller firmware should receive frames from the Python app first?
- What enclosure/diffuser material keeps the output soft?

## Next Actions

- Bench-test one controller, one level shifter, and one short LED chain before wiring the puck.
- Measure current draw at the intended brightness cap.
- Test-fit one real LED strip section and one diffuser material before printing a full enclosure.
- Convert candidates into exact purchase lines only after the bench test works.
