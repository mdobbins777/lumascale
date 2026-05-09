# Architecture

LumaScale is currently a single-process pygame app with supporting modules for
MIDI analysis, audio rendering, YouTube import, review queues, and future LED
output.

## Runtime Layers

```text
main.py
  -> UI state and pygame event loop
  -> MIDI loading and deterministic visual mapping
  -> playback controls and local audio playback
  -> visualizer drawing
  -> debugger process messages

music_debugger.py
  -> optional second pygame window
  -> falling-note piano roll
  -> ring debugger
  -> recent note stream

midi_lullaby_renderer.py
  -> normalized MIDI representation
  -> role detection
  -> arrangement simplification
  -> layered synthesis
  -> mix and debug report

youtube_import.py
  -> pending import folder creation
  -> yt-dlp / ffmpeg / Demucs / Basic Pitch orchestration
  -> MIDI cleaning and analysis
  -> review status updates

review_queue.py
  -> pending / approved / rejected imports
  -> approval metadata and library updates

led_adapters.py
  -> future hardware boundary
```

## Data Flow For MIDI Playback

```text
MIDI file
-> pretty_midi parse
-> note event extraction
-> melody candidate scoring
-> optional deterministic visual map
-> renderer selection
   -> MIDI SND legacy audio
   -> MIDI SND 2 lullaby renderer
-> pygame render loop
-> optional debugger messages
-> optional LED adapter frames
```

## Data Flow For YouTube Import

```text
YouTube search result
-> pending import folder
-> source audio download
-> WAV conversion
-> stems
-> MIDI candidates
-> cleaned MIDI candidates
-> candidate reports
-> review queue
-> approve one candidate into local library
```

## Important Boundaries

- Keep user-facing renderer choices simple: `MIDI SND` and `MIDI SND 2`.
- Keep generated imports and local libraries out of Git.
- Keep smart LED support behind adapter interfaces.
- Preserve the old renderer when improving the new one.
- Treat YouTube imports as pending until explicitly approved.
