---
note_type: context
area: 00_Context
status: active
tags:
  - lumascale
  - context
  - project-brief
---

## Purpose

Keep a short, current brief of what LumaScale is and what must stay true as the project changes.

## Current Facts

- LumaScale is a local Python and pygame prototype for a calm musical light language.
- MIDI notes become color, position, brightness/layer, and glow.
- The current MVP uses the computer screen as the light surface.
- MIDI playback can also generate quiet local audio through `MIDI SND` or optional MuseScore-backed `SCORE SND`.
- Hardware is not connected yet; `led_adapters.py` is the scaffold.

## Product Promise

LumaScale should help a child and parent see music as a stable, readable language:

- notes keep their colors
- pitch positions stay fixed
- octaves feel like layers
- rhythm becomes a soft pulse
- the room stays calm

## Non-Negotiables

- Do not break playlist, library, playback, debugger, keyboard, or existing visualizer behavior without an explicit request.
- Do not reintroduce removed YouTube/import/review pipeline code.
- Do not replace the legacy `MIDI SND` renderer when adding or improving audio.
- Do not commit generated audio, generated MIDI, runtime libraries, local playlists, virtualenvs, or secrets.

## Near-Term Direction

- Improve MIDI playback and visual clarity.
- Keep repeated notes distinct without harsh flashing.
- Add focused tests around visual mapping, playlists, library behavior, and renderer regressions.
- Use the LED adapter boundary for hardware experiments.
