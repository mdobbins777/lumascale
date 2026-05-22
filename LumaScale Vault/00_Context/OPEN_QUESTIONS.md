---
note_type: context
area: 00_Context
status: active
tags:
  - lumascale
  - context
  - open-questions
---

## Purpose

Track unanswered questions that affect product direction, safety, engineering, and hardware.

## Product

- What age range is the first target: infant room ambience, toddler music recognition, early kid music learning, or all of these in sequence?
- What does a parent need to trust before placing LumaScale in a nursery?
- What should the first demo story be for a non-technical parent?

## Software

- What automated tests should cover playlist and library persistence?
- What tests should verify visualizer mode behavior without relying on screenshots?
- Should deterministic visual maps be exposed in the UI or remain local implementation detail?
- How should messy MIDI files be simplified without hiding musically important notes?

## Audio

- How far should `SCORE SND` improve playback while preserving `MIDI SND`?
- Should renderer cache invalidation include every slider that changes audio?
- What is the desired behavior when MuseScore is installed but fails on one file?

## Hardware

- Which exact 60 LED/m-class strip should be physically prototyped first for the 61-pixel spiral?
- Can the selected LED strip bend cleanly around the current inner spiral radius?
- What controller should implement the first real `LEDAdapter`?
- What power supply, enclosure, diffuser, and thermal plan are safe enough to prototype?
- What brightness limits should be enforced in hardware, not only UI?
- Which Chicago resource should be used first: CPL Maker Lab, Pumping Station: One, mHUB, or paid prototype help?

## Research

- What sourced guidance should inform infant-safe lighting and brightness?
- What sourced guidance should inform LED flicker and eye comfort?
- What music education claims are safe and supportable?
- What market and competitor research is needed before product positioning?
