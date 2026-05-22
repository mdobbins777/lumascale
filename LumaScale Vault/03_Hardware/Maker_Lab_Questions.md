---
note_type: hardware
area: 03_Hardware
status: planning
tags:
  - lumascale
  - hardware
  - maker-lab-questions
---

## Purpose

Prepare practical questions for fabrication, prototyping, or maker-lab help.

## Current Facts

- The repo now has CAD for a 210 mm LED2 MVP puck in `hardware/cad/`.
- The current physical MVP direction is a 61-pixel one-strip spiral, not five separate LED rings.
- The assembled puck has a diffuser, rear service cover, recessed 5.5/2.1 mm DC input, and hidden electronics.
- The exploded CAD shows the LED spiral, controller, power path, diffuser, rear cover, and optional stand.
- Hardware output from the Python app is still scaffolded, not complete.

## Questions

### Chicago Public Library Maker Lab

- Can the 210 mm puck body be printed on the available Bambu P1S machines?
- Should the body be printed as one part or split into easier pieces?
- What material is best for the opaque body: PLA, PETG, or something else available there?
- Can the diffuser disk be laser cut from frosted acrylic or another approved material?
- What are the current print time, material, reservation, and file-prep limits?
- Do they prefer STEP, STL, 3MF, SVG, or another file format for each machine?

### Pumping Station: One

- Is the 5V LED wiring plan safe for a beginner?
- Should the first build use WLED before connecting to the LumaScale app?
- Where should the fuse, capacitor, level shifter, and 300-500 ohm data resistor go physically?
- Can the chosen 60 LED/m strip bend around the inner spiral?
- How should the DC jack and LED strip wires be strain-relieved?
- What should be measured with a multimeter before first power-up?

### mHUB Or Paid Prototype Help

- Is this a good candidate for membership/training, a short consult, or hired fabrication?
- Can someone review the CAD for printability and serviceability?
- Can someone review power, heat, and enclosure safety before a full build?
- Is there a low-cost way to make a nicer diffuser sample?

## Next Actions

- Bring the exploded CAD link and `Chicago_MVP_Build_Plan.md` to CPL Maker Lab or PS1.
- Ask for power, heat, diffuser, bend-radius, and strain-relief advice before buying full quantities.
- Build a 10-20 LED bench test before wiring all 61 pixels.
- Build a small spiral bend test before printing the full enclosure.
