# Contributing

LumaScale is an early local prototype. Keep changes small, readable, and easy
to test.

## Development Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

For the YouTube-to-MIDI pipeline, use Python 3.12 or 3.11 for the pipeline
environment:

```bash
python3.12 -m venv .venv-pipeline
.venv-pipeline/bin/python -m pip install --upgrade pip setuptools wheel
.venv-pipeline/bin/python -m pip install -r requirements.txt
```

## Before Submitting Changes

Run the lightweight checks:

```bash
.venv/bin/python -m py_compile main.py music_debugger.py midi_lullaby_renderer.py
.venv/bin/python renderer_smoke_test.py
```

Do not commit generated audio, imported YouTube files, `.env`, local playlists,
virtual environments, or personal MIDI libraries.
