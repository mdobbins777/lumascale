---
note_type: software
area: 02_Software
status: active
tags:
  - lumascale
  - software
  - architecture
---

## Purpose

Summarize the current software architecture verified from source and docs.

## Current Facts

`docs/ARCHITECTURE.md` describes the app as a local pygame runtime with support modules for MIDI playback, deterministic note visualization, debugger window, playlists, and future LED output.

Runtime layers:

- `main.py`: UI state, pygame event loop, MIDI loading, deterministic visual mapping, playlists, library, local audio playback, visualizer drawing, debugger messages.
- `music_debugger.py`: optional second pygame window, piano roll, ring/spiral/LED debugger views, recent note stream, EQ meter, diagnostic stream.
- `led_adapters.py`: future hardware boundary.

## Verified Data Flow

```text
MIDI file
-> pretty_midi parse
-> non-drum note event extraction
-> balanced visual event planning
-> optional deterministic visual map
-> MIDI SND legacy audio
-> optional SCORE SND MuseScore/SoundFont audio
-> pygame render loop
-> optional debugger messages
-> optional LED adapter frames
```

## Verified Key Classes

- `ZoneState`
- `VisualNoteEvent`
- `MidiLoadResult`
- `ActiveMidiPlayback`
- `Playlist`
- `PlaylistLibrary`
- `UIState`
- `AudioPlayer`
- `MusicDebuggerClient`
- `LEDZone`
- `LEDFrame`
- `LEDAdapter`
- `NullLEDAdapter`
- `MockLEDAdapter`

## Verified Key Functions

- `parse_args`
- `load_playlist_library`
- `save_playlist_library`
- `load_midi_events`
- `build_visual_event_plan`
- `ensure_visual_map_for_midi`
- `write_visual_map`
- `make_midi_audio_file`
- `make_score_audio_file`
- `prepare_midi_for_audio`
- `apply_bass_shelf`
- `find_musescore_executable`
- `draw_frame`
- `draw_ring_visualizer`
- `draw_spiral_ring_visualizer`
- `draw_spiral_visualizer`
- `draw_led_ring_visualizer`
- `draw_led2_visualizer`
- `build_led_frame`
- `create_led_adapter`
- `run_visualizer`
- `run_map_imported_songs_cli`

## Decisions Made

- Keep generated audio and local libraries out of Git.
- Keep smart LED support behind adapter interfaces.
- Preserve `MIDI SND` when adding sound paths.

## Next Actions

- Add tests around playlist and library persistence.
- Add narrow tests around visual event planning.
- Keep this note updated when files split or new modules are added.
