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

## Before Submitting Changes

Run the lightweight checks:

```bash
.venv/bin/python -m py_compile main.py music_debugger.py
.venv/bin/python renderer_smoke_test.py
```

Do not commit generated audio, local playlists, virtual environments, or
personal MIDI libraries.
