---
note_type: hardware
area: 03_Hardware
status: planning
tags:
  - lumascale
  - hardware
  - chicago
  - mvp-build
  - beginner
---

## Purpose

Give a novice-friendly Chicago build path for turning the current LumaScale LED2 spiral CAD into a supervised physical MVP.

## Current Facts

- The current MVP CAD is a 210 mm plug-in puck with a diffuser, rear service cover, recessed DC power input, and a 61-pixel spiral LED path.
- The physical LED path is intended to be one continuous 5V addressable strip route, not five separate rings.
- The spiral has roughly 16.9 mm average LED spacing, close to 60 LED/m strip pitch.
- The hardware adapter is still software scaffolding; the first build should prove LEDs, power, diffuser, and enclosure before trying to make it production-like.
- This is for supervised indoor MVP play, not unsupervised nursery use.

## Recommended Chicago Path

### Path A: Lowest-Cost Learning Path

Use this first unless there is a strong reason to pay for help.

1. Use Chicago Public Library Maker Lab for first fabrication conversations, 3D printing, and laser-cut diffuser tests.
2. Use Pumping Station: One for electronics community help, soldering advice, power checks, and LED controller questions.
3. Buy commodity parts online or from Micro Center Chicago when local pickup helps.
4. Build a bench LED test before printing the full puck.

Why this path fits:

- It lets a beginner learn without committing to a custom PCB.
- It separates the hardest risks: electronics first, diffuser second, enclosure third.
- It keeps the project reversible if the spiral bend radius or diffuser is wrong.

### Path B: Guided Prototype Path

Use this if the project feels too hard after the bench test.

1. Book a tour or ask about membership/training at mHUB.
2. Bring the CAD files, this vault, and the exploded STEP.
3. Ask for help with electronics safety, enclosure print strategy, diffuser material, and cable strain relief.

Why this path fits:

- mHUB has labs for electronics, 3D printing, laser cutting, plastics, woodworking, and staff training/technical assistance.
- It is better for a serious hardware prototype than for a one-evening hobby test.

### Path C: Paid Help Path

Use this if the goal is “make me a working prototype” rather than “teach me to build it.”

1. Ask a local 3D print/prototype shop to print the enclosure and rear cover from the STEP/STL/3MF.
2. Ask an electronics prototyping shop only after the bench wiring works.
3. Avoid custom PCB design until the LED strip, power, diffuser, and software mapping have all been tested.

Why this path fits:

- It saves time but costs more.
- It is easy to overpay too early if the basic LED/diffuser idea has not been validated.

## Beginner Build Sequence

### Stage 1: One-Strip Bench Test

Goal: make LEDs turn on safely on the table.

Parts to gather:

- ESP32 development board or ESP32 Feather-size board.
- 5V addressable LED strip, about 60 LED/m, at least 1 meter.
- 5V power supply sized for testing with brightness limited.
- 74AHCT125-style level shifter or Adafruit Pixel Shifter-style no-solder level shifter.
- 300-500 ohm data resistor.
- 500-1000 uF capacitor across LED 5V/GND.
- Wires, terminal blocks, heat shrink, tape, and a multimeter.

What to do:

- Start with 10-20 LEDs, not all 61.
- Use WLED or a tiny ESP32 test sketch first; do not start with full LumaScale integration.
- Confirm common ground between controller and LED power.
- Confirm data direction arrows on the strip.
- Set a low brightness limit before testing.
- Touch-test for heat after 5, 15, and 30 minutes.

Done when:

- LEDs are stable, no flicker, no hot wires, no hot power supply, and brightness is comfortable through a temporary diffuser.

### Stage 2: Spiral Fit Test

Goal: prove the strip can physically follow the CAD spiral.

What to make:

- A paper template or cheap flat print of the spiral path.
- A small printed or laser-cut partial carrier sample with the tightest inner curve.

What to check:

- Can the strip bend around the inner spiral without lifting?
- Do solder pads and cut marks land in awkward places?
- Does the strip adhesive hold on printed plastic?
- Is the diffuser soft enough, or are there harsh points?

Done when:

- The real strip can sit on the spiral path without fighting the material.

### Stage 3: Enclosure Test

Goal: print/cut only enough enclosure to learn.

What to make:

- One small section of the puck wall plus diffuser stack.
- One rear-cover screw hole sample.
- One power-port tunnel sample.

What to check:

- Does the diffuser fit without rattling?
- Can M3 screws bite or pass cleanly?
- Does the DC jack fit?
- Does the rear cover hide electronics without pinching wires?

Done when:

- Fit issues are known before spending time on a full print.

### Stage 4: Full Physical MVP

Goal: assemble the first supervised demo puck.

Order of operations:

- Print the carrier base and rear cover.
- Cut or print the diffuser disk.
- Mount the LED strip along the spiral.
- Install the DC jack, fuse/current limiting, capacitor, level shifter, controller, and strain relief.
- Test with WLED or basic firmware.
- Only then connect to LumaScale's `LEDAdapter` path.

Done when:

- The puck can run a soft, low-brightness demo for 30 minutes without heat, flicker, exposed conductors, or harsh flashes.

## Chicago Places To Try First

### Chicago Public Library Maker Lab

Best for:

- Beginner-friendly fabrication.
- 3D printing the enclosure.
- Laser-cut diffuser disk tests.
- Learning design tools and machine limits.

Why it matters:

- The Maker Lab is free and publicly accessible.
- Current equipment listed by CPL includes Bambu P1S 3D printers with 9.8 inch build areas and Full Spectrum laser cutters with 20 inch x 12 inch beds.
- The 210 mm puck fits within the listed 3D printer build area.

First ask:

- Can I print a 210 mm circular electronics enclosure in parts or as one body?
- What material should I use for a soft translucent diffuser?
- Can I laser cut a frosted acrylic diffuser disk?
- What are the current print time, material, reservation, and file-prep limits?

Bring:

- `hardware/cad/lumascale_mvp_led2_puck.step`
- `hardware/cad/lumascale_mvp_led2_exploded.step`
- `hardware/cad/lumascale_mvp_led2_exploded.3mf`
- `hardware/cad/lumascale_mvp_led2_puck_iso.png`
- `hardware/cad/lumascale_mvp_led2_exploded_iso.png`

### Pumping Station: One

Best for:

- Electronics help from people who build things.
- Soldering, multimeter, power, LED strip, and ESP32 questions.
- Finding someone who can sanity-check the wiring before power-up.

Why it matters:

- PS1 lists an electronics lab and public Tuesday open houses.
- Its electronics wiki lists soldering irons, oscilloscopes, multimeters, and power supplies.

First ask:

- Is this 5V LED wiring plan sane for a beginner?
- Where should the fuse, capacitor, level shifter, and data resistor physically go?
- How should I strain-relieve the DC jack and strip wires?
- Is the inner spiral bend radius realistic for the strip I bought?

Bring:

- A printed one-page wiring sketch.
- The LED strip datasheet or product page.
- ESP32 board product page.
- Power supply label/specs.
- The exploded CAD link.

### mHUB

Best for:

- More serious prototype help.
- Training, shop access, and technical assistance.
- A path from maker prototype toward product development.

Why it matters:

- mHUB lists electronics, 3D printing, laser cutting, plastics, software testing, woodworking, and staff technical assistance.

First ask:

- Is this project a good fit for membership, a short consult, or hired fabrication?
- Can someone review the CAD for printability and serviceability?
- Can someone review power and thermal risk before a full enclosure build?

### Micro Center Chicago

Best for:

- Local pickup of ESP32/Raspberry Pi-style maker parts, wiring, power supplies, LED strips, soldering supplies, and 3D printer materials when available.

First ask:

- Do you have 5V addressable WS2812B/SK6812-style strip at about 60 LED/m?
- Do you have ESP32 boards, 5V power supplies, heat shrink, terminal blocks, and a multimeter?
- Do you have PLA/PETG filament appropriate for a prototype enclosure?

## Paid Local Help To Research Later

Use these only after the bench LED test works.

- Concept Parts Studio: Chicago 3D printing service for prototypes and functional parts.
- Stolatis Fabrication: Chicago fabrication shop with 3D modeling, prototypes, short-run production, and 3D printing.
- MagSOL Labs: Chicago hardware engineering, electronics/PCBA, mechanical design, prototype development, and testing.
- Ampel Inc.: Chicago-area quick-turn prototype PCB fabrication.
- BESTProto: Illinois PCB prototyping and electronics assembly.
- uFab: Chicago PCB/prototyping help.

## Questions To Ask Any Helper

- I am a beginner; what is the safest first test?
- Should this be 5V only, or should any part use USB power?
- What fuse or current limit should I use for a 61-pixel LED strip?
- Can the chosen LED strip bend around the inner spiral?
- How should wires be strain-relieved so kids cannot pull them loose?
- What diffuser material makes LEDs soft without hiding the pattern completely?
- What part should be removable for repair?
- What should I measure after 30 minutes of use?

## Safety Notes

- Do not test with children nearby until the electronics are enclosed and low-brightness behavior is verified.
- Do not run full-white brightness as a normal mode.
- Do not leave the prototype unattended.
- Keep all mains AC outside the puck; use a listed external 5V DC power supply.
- Add fuse/current limiting before calling the build usable.
- Cover exposed conductors and secure the rear cover.
- Add software brightness caps before connecting to real child-facing demos.

## Source Links

- Chicago Public Library Maker Lab: https://www.chipublib.org/maker-lab/
- CPL Maker Lab equipment: https://cplmakerlab.github.io/equipment
- CPL Maker Lab materials: https://cplmakerlab.github.io/materials
- Pumping Station: One: https://pumpingstationone.org/
- PS1 Electronics wiki: https://wiki.pumpingstationone.org/wiki/Category%3AElectronics
- mHUB prototyping lab: https://mhub.org/prototyping-lab
- Micro Center Chicago: https://www.microcenter.com/site/stores/chicago.aspx
- WLED getting started: https://kno.wled.ge/basics/getting-started/
- Adafruit NeoPixel power guidance: https://learn.adafruit.com/adafruit-neopixel-uberguide/powering-neopixels
- Adafruit NeoPixel level shifting: https://learn.adafruit.com/neopixel-levelshifter
- Concept Parts Studio: https://conceptpartsstudio.com/
- Stolatis Fabrication: https://www.stolatisfab.com/
- MagSOL Labs: https://magsollabs.com/
- Ampel Inc.: https://ampelinc.com/
- BESTProto: https://bestproto.net/about/
- uFab: https://u-fab.co/about/

## Next Actions

- Print this note and bring it to CPL Maker Lab or PS1.
- Buy only enough parts for a 10-20 LED bench test first.
- Create a simple wiring diagram before buying the full 61-pixel strip.
- Create a small spiral bend test before printing the full enclosure.
