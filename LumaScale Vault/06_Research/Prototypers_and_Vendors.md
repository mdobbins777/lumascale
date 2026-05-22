---
note_type: research
area: 06_Research
status: needs-research
tags:
  - lumascale
  - research
  - prototypers-and-vendors
---

## Purpose

Track sourced prototyping help, fabrication options, and vendors.

## Current Facts

- No vendors are selected in the repo.
- No BOM is finalized.
- Hardware direction is still prototype-stage.
- Current physical MVP direction is a 61-pixel spiral LED puck with a printed enclosure, diffuser disk, ESP32-class controller, 5V addressable strip, rear service cover, and recessed DC input.
- For a novice in Chicago, use local learning/fabrication resources before paying for custom engineering.

## Chicago Learning And Fabrication Resources

### Chicago Public Library Maker Lab

- Role: first stop for low-cost fabrication learning.
- Use for: 3D printing enclosure samples, laser-cut diffuser tests, basic design/file-prep help.
- Verified facts checked 2026-05-22: CPL describes the Maker Lab as free and publicly accessible at Harold Washington Library Center; listed equipment includes Bambu P1S 3D printers and Full Spectrum laser cutters.
- Links:
  - https://www.chipublib.org/maker-lab/
  - https://cplmakerlab.github.io/equipment
  - https://cplmakerlab.github.io/materials

### Pumping Station: One

- Role: community electronics and maker help.
- Use for: soldering guidance, multimeter checks, power-supply sanity checks, LED strip bend/assembly advice.
- Verified facts checked 2026-05-22: PS1 lists public Tuesday open houses; its electronics wiki lists soldering irons, oscilloscopes, multimeters, and power supplies in the electronics lab.
- Links:
  - https://pumpingstationone.org/
  - https://wiki.pumpingstationone.org/wiki/Category%3AElectronics

### mHUB

- Role: more serious prototyping facility and hardware community.
- Use for: guided shop access, technical assistance, electronics lab, 3D printing, laser cutting, plastics, and product-development support.
- Verified facts checked 2026-05-22: mHUB lists a Chicago prototyping facility accessible through membership or accelerator participation, with electronics, 3D printing, laser cutting, plastics, woodworking, software testing, and staff technical assistance.
- Link: https://mhub.org/prototyping-lab

### Micro Center Chicago

- Role: local source for maker electronics, ESP32-class boards, LED strip supplies, soldering tools, 3D printing material, and quick replacement parts when in stock.
- Use for: parts pickup after confirming exact items online.
- Link: https://www.microcenter.com/site/stores/chicago.aspx

## Paid Prototype And Vendor Candidates

These are research candidates, not selections.

- Concept Parts Studio: Chicago 3D printing service for custom prototypes, functional engineering parts, and enclosures. Link: https://conceptpartsstudio.com/
- Stolatis Fabrication: Chicago fabrication shop listing 3D modeling, engineering/prototypes, short-run production, and 3D printing. Link: https://www.stolatisfab.com/
- MagSOL Labs: Chicago hardware engineering, mechanical design, electronics/PCBA, prototype development, and testing. Link: https://magsollabs.com/
- Ampel Inc.: Chicago-area quick-turn prototype PCB fabrication. Link: https://ampelinc.com/
- BESTProto: Illinois PCB prototyping and electronics assembly. Link: https://bestproto.net/about/
- uFab: Chicago PCB and prototyping help. Link: https://u-fab.co/about/

## Online Technical References

- WLED getting started: useful for proving an ESP32 can control a WS2812B/SK6812-style strip before LumaScale integration. Link: https://kno.wled.ge/basics/getting-started/
- Adafruit NeoPixel power guidance: useful for power, level shifting, and 5V NeoPixel behavior. Link: https://learn.adafruit.com/adafruit-neopixel-uberguide/powering-neopixels
- Adafruit NeoPixel level shifting: useful for ESP32/3.3V controller to 5V LED data translation. Link: https://learn.adafruit.com/neopixel-levelshifter

## Research Questions

- Who can help with LED prototyping and enclosure iteration?
- Which vendors can supply the chosen LED type?
- Which vendors can fabricate diffuser/enclosure samples?
- What lead times and minimum order quantities matter?
- Which local path is most beginner-friendly for a first powered LED prototype?
- Which local path can check wiring before first power-up?

## Source Requirements

- Record vendor links, dates checked, part numbers, costs, and constraints.
- Do not assume availability without checking.
- Keep personal contacts and sensitive details out of public commits if needed.

## Next Actions

- Use `LumaScale Vault/03_Hardware/Chicago_MVP_Build_Plan.md` as the first build plan.
- Contact or visit CPL Maker Lab for fabrication constraints.
- Attend a PS1 open house or electronics event with the wiring plan.
- Research paid vendors only after a 10-20 LED bench test works.
