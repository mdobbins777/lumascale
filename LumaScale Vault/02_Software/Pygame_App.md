---
note_type: software
area: 02_Software
status: active
tags:
  - lumascale
  - software
  - pygame-app
---

## Purpose

Document the current user-facing pygame app behavior.

## Current Facts

- Main entry point: `main.py`.
- Default launch without a mode flag sets `args.app = True`.
- Window title starts as `LumaScale Phase 1 - Drop a MIDI file`.
- Supported modes are app, demo, MIDI, and keyboard. The parser rejects combining them.
- App mode has a collapsible left sidebar.
- Sidebar includes transport controls, debugger toggle, autoplay, clear, MIDI/KEYS mode, visualizer mode, audio mode, and sliders.
- Sliders: `BRIGHTNESS`, `SENSITIVITY`, `SHARPNESS`, `TEMPO`, `BASS`.
- The bottom visual area shows a thin progress bar during MIDI playback.

## Verified Playlist And Library Behavior

- Users can drop MIDI files or folders.
- Dropped files are added to library and current playlist.
- Library items can be searched.
- Library songs can be dragged onto playlist rows.
- Multiple playlists are supported.
- Playlists can be renamed with `F2` or double-click behavior in the UI.
- Playlist state is saved in `.lumascale_playlists.json`.

## Verified Keyboard Behavior

| Key | Note |
| --- | --- |
| A | C |
| W | C#/Db |
| S | D |
| E | D#/Eb |
| D | E |
| F | F |
| T | F#/Gb |
| G | G |
| Y | G#/Ab |
| H | A |
| U | A#/Bb |
| J | B |

## Verified App Shortcuts

- Space: play/resume or pause.
- Right arrow or `N`: next.
- Left arrow or `P`: previous.
- `.`: forward 10 seconds.
- `,`: back 10 seconds.
- Return or `R`: restart.
- Tab: MIDI/keyboard mode.
- `F2`: rename selected playlist.
- Backspace/Delete: clear playlist.
- Up/Down: brightness adjustment.
- Esc: quit.

## Open Questions

- What app behavior needs automated tests first?
- Should UI state persist beyond playlists?
- What is the right packaged-app onboarding flow?
