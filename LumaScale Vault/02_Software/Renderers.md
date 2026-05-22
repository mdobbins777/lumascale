---
note_type: software
area: 02_Software
status: active
tags:
  - lumascale
  - software
  - renderers
---

## Purpose

Document current MIDI/audio renderers and constraints.

## Current Facts

`main.py` defines:

```python
AUDIO_MODES = ("midi", "score")
```

User-facing labels:

- `MIDI SND`
- `SCORE SND`

`renderer_smoke_test.py` asserts:

```python
main.AUDIO_MODES == ("midi", "score")
```

## MIDI SND

- Legacy local renderer.
- Uses `pretty_midi` synthesis.
- Uses `numpy`.
- Writes WAV files to `.lumascale_audio/`.
- Uses `AUDIO_SAMPLE_RATE = 22050`.
- Uses `AUDIO_VOLUME = 0.28`.
- Uses `AUDIO_FADE_SECONDS = 0.025`.
- Applies sharpness, tempo, and bass controls through `prepare_midi_for_audio`.
- Applies a broad bass shelf with `apply_bass_shelf`.

## SCORE SND

- Optional MuseScore-backed renderer.
- Uses local command-line MuseScore if available.
- Uses `MuseScore Basic` sound profile.
- Checks `LUMASCALE_MUSESCORE`.
- Checks common macOS MuseScore app paths and PATH names.
- Converts output to PCM16 WAV when needed.
- Applies bass post-processing to rendered WAV output.
- Falls back to `MIDI SND` when unavailable or failed.

## Current Constraints

- Preserve `MIDI SND`.
- Do not document `MIDI SND 2`; it is absent.
- Do not make MuseScore required.
- Keep generated audio out of Git.
- Be careful changing cache filenames because slider settings are encoded in output names.

## Next Actions

- Add tests for fallback behavior.
- Add tests for cache invalidation if renderer settings expand.
- Keep audio changes small and compare with `renderer_smoke_test.py`.
