---
note_type: hardware
area: hardware_cad
status: draft
tags:
  - lumascale
  - hardware
  - cad
  - led2
  - mvp
---

## Purpose

Physical MVP CAD for a LumaScale LED2 light puck that can entertain kids with the same 61-light layout used by the current `LED2` pygame visualizer.

## CAD Brief

- Model: LumaScale LED2 MVP light puck kit.
- Units: millimeters.
- Primary source: `hardware/cad/lumascale_mvp_led2_puck.py`.
- Primary output: `hardware/cad/lumascale_mvp_led2_puck.step`.
- Review output: `hardware/cad/lumascale_mvp_led2_exploded.step`.
- Printable sidecar: `hardware/cad/lumascale_mvp_led2_exploded.3mf`.
- Review snapshots: `hardware/cad/lumascale_mvp_led2_puck_iso.png` and `hardware/cad/lumascale_mvp_led2_exploded_iso.png`.
- Coordinate convention: center of puck in XY, front/diffuser toward +Z, electronics/wiring toward -Z.
- Overall puck target: about 210 mm diameter.
- LED layout: one continuous 61-pixel spiral strip route that starts near the bottom power entry and ends at the center pulse LED.
- LED assumption: 60 LED/m-class 5V addressable strip or equivalent flexible/cuttable strip assembly; CAD hole diameter is 8.5 mm.
- LED layer now modeled: single spiral strip backing, 61 diffused LED bodies, and visible solder pads.
- Front: translucent diffuser disk captured by a screw-retained front ring.
- Back: controller rails, zip-tie slots, rear service cover, bottom power tunnel, basic keyhole hanger, and electronics placeholders.
- Electronics now modeled: ESP32 Feather-size controller, 74AHCT125-style level shifter, fused 5V distribution board, bulk capacitor, low-voltage wiring, and round 5.5/2.1 mm DC power input.
- Plug-in interface: recessed bottom 5.5/2.1 mm DC barrel socket with visible center pin and rear-cover power tunnel.
- Electronics hiding: removable rear cover hides boards/wires during normal use while keeping access for MVP debugging.
- Accessory: simple tabletop cradle stand for shelf/dresser use, shown in the exploded review layout rather than the main assembled puck.

## Electronics Included

The CAD includes working-scale placeholders for the MVP electronics:

- LED layer: 61 addressable pixels, shown as one continuous spiral strip route.
- LED bodies: 8 mm diffused addressable LEDs aligned with the spiral 8.5 mm holes.
- Controller: ESP32 Feather V2-size envelope, modeled at 52.3 mm x 22.8 mm x 7.2 mm.
- Data level shifting: 74AHCT125-style 3V-to-5V data buffer near the controller.
- Data protection: resistor is represented in the wiring intent and should be placed near the first pixel during real wiring.
- Power conditioning: fused 5V distribution board and a 1000 uF-class bulk capacitor placeholder.
- Power input: recessed round panel-mount 5.5/2.1 mm DC barrel jack at the bottom power tunnel.
- Harness: red 5V, black ground, and orange data paths are visible in the model.
- Cover: removable rear electronics cover with service screw holes and a preserved wall-hanger keyhole.

Important fit note: the physical layout is now a one-strip spiral, not five separate rings. The 61 LED centers average about 16.9 mm apart, which is close to 60 LED/m strip spacing. Before printing the full body, test the actual strip bend radius, adhesive behavior, and diffuser brightness.

## MVP Build Intent

This is not a commercial enclosure. It is a maker prototype meant to be easy to print, drill, wire, and revise.

Suggested build path:

- Print the carrier base and retaining ring in opaque plastic.
- Cut or print the diffuser disk from frosted/translucent material.
- Use one 61-pixel addressable strip path where possible; start near the bottom power entry and wind inward.
- Treat the final center pixel as the soft BPM/center pulse in software mapping.
- Use a 5V supply sized for the firmware brightness cap, not for reckless full-white use.
- Add a common ground between the 5V LED power supply and the controller.
- Put a 300-500 ohm data resistor near the first pixel and a 500-1000 uF capacitor across LED 5V/GND near power entry.
- Use the LumaScale `LED2` count, but map note/octave meaning onto physical spiral indices in firmware or `LEDAdapter`.
- Keep brightness low and use night-safe behavior while testing with children.

## Assumptions

- The first useful physical prototype should follow `LED2`, not the 1,449 LED preview.
- A 210 mm puck is large enough for a readable 61-pixel spiral with about 60 LED/m spacing.
- The electronics are MVP placeholders, not a finished PCB or certified wiring layout.
- ESP32 Feather V2 is a good fit target for the controller envelope, but other ESP32 boards can work if they fit and drive the selected LED protocol.
- The model assumes low-voltage 5V LED power and supervised indoor use.
- The rear cover is an MVP service cover, not a sealed or certified child-proof enclosure.
- This design is for supervised indoor MVP play, not unsupervised nursery deployment.

## Source References

- Adafruit NeoPixel 8 mm through-hole LED, Product ID 1734: 8 mm base diameter, 11 mm LED height, 5V chainable NeoPixel behavior.
- Adafruit NeoPixel 60 LED/m strip examples: 5V addressable LED strip behavior, 16.7 mm segment pitch, and high full-white current draw.
- Adafruit ESP32 Feather V2, Product ID 5400: 52.3 mm x 22.8 mm x 7.2 mm product envelope.
- Adafruit 74AHCT125, Product ID 1787: 3V-to-5V data level shifting use case and 20 mm x 6 mm x 3 mm package envelope.
- Adafruit NeoPixel Uberguide best practices: common ground, data resistor, bulk capacitor, and connection-order guidance.
- Adafruit round panel-mount 5.5/2.1 mm DC jack, Product ID 5607: 30 mm flange and 23 mm threaded body.

## Next Actions

- Refresh the CAD Explorer view at `http://127.0.0.1:4178/?file=hardware/cad/lumascale_mvp_led2_exploded.3mf`.
- Use the exploded STEP/3MF to verify LED layer and electronics placement before printing.
- Test-fit one real LED before printing the whole carrier.
- Confirm the final LED strip form factor and bend radius against the printed spiral path.
- Pick the first real controller firmware path and update `led_adapters.py` only after the hardware protocol is clear.
- Add hard brightness caps before treating this as anything more than a supervised prototype.
