---
note_type: hardware
area: 03_Hardware
status: planning
tags:
  - lumascale
  - hardware
  - esp32-and-control
---

## Purpose

Track controller decisions for the future LED adapter.

## Current Facts

- No real controller integration exists in the repo.
- `led_adapters.py` exposes a generic adapter interface.
- CLI supports `--led-adapter {none,mock}` and optional `--led-host`.
- `--led-host` is described as an optional host or identifier for a future smart LED bridge.

## Possible Direction

The first real controller should be chosen only after deciding the physical LED layout, frame rate, protocol, power plan, and brightness cap requirements.

## Open Questions

- Is the first controller local USB, Wi-Fi, or another local protocol?
- Does the app push full frames or higher-level note events?
- Where should brightness caps live: app, controller, or both?
- How much latency is acceptable between MIDI event and LED update?

## Next Actions

- Define the adapter payload for a real controller.
- Add a test adapter before hardware-specific code.
- Keep the app usable when the controller is missing.
