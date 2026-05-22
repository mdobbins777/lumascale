# Architecture

LumaScale is currently a local pygame app with supporting modules for MIDI
playback, deterministic note visualization, the debugger window, playlists, and
future LED output.

## Runtime Layers

```text
main.py
  -> UI state and pygame event loop
  -> MIDI loading and deterministic visual mapping
  -> playlist, library, and local audio playback
  -> bar, ring, spiral, and LED visualizer drawing
  -> debugger process messages

music_debugger.py
  -> optional second pygame window
  -> falling-note piano roll
  -> ring, spiral, and LED debugger views
  -> recent note stream, EQ meter, and diagnostic stream mode

led_adapters.py
  -> future hardware boundary
```

## Data Flow For MIDI Playback

```text
MIDI file
-> pretty_midi parse
-> note event extraction
-> balanced note event planning
-> optional deterministic visual map
-> MIDI SND legacy audio
-> optional SCORE SND MuseScore/SoundFont audio
-> pygame render loop
-> optional debugger messages
-> optional LED adapter frames
```

## Important Boundaries

- Keep the app focused on local MIDI files.
- Keep generated audio and local libraries out of Git.
- Keep smart LED support behind adapter interfaces.
- Preserve `MIDI SND` as the legacy audio renderer when adding new sound paths.
