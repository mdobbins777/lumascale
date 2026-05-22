---
note_type: codex
area: 05_Codex
status: active
tags:
  - lumascale
  - codex
  - debugging-log
---

## Purpose

Keep a short record of useful debugging and verification runs.

## Current Entries

### Vault Creation Verification

Commands run:

```bash
.venv/bin/python -m py_compile main.py music_debugger.py led_adapters.py
.venv/bin/python main.py --help
.venv/bin/python music_debugger.py --help
.venv/bin/python renderer_smoke_test.py
```

Results:

- `py_compile` passed.
- `main.py --help` showed current app CLI flags.
- `music_debugger.py --help` showed debugger CLI flags.
- `renderer_smoke_test.py` passed on six generated MIDI fixtures.
- The smoke test rendered both legacy synth WAVs and Score SND WAVs in this environment.

## Notes

- Renderer smoke test creates ignored generated artifacts in `.lumascale_audio/` and `midi/test_fixtures/`.
- Keep those generated artifacts out of commits.

## Next Actions

- Add future debugging notes here only when they help future work.
