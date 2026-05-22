---
note_type: product
area: 01_Product
status: active
tags:
  - lumascale
  - product
  - licensing-and-rights
---

## Purpose

Keep rights constraints clear for code, MIDI files, audio rendering, and future distribution.

## Current Facts

- `LICENSE` says copyright 2026 Michael Dobbins.
- `LICENSE` says all rights reserved.
- The repo is shared for project context, prototyping, and review.
- No permission is granted to copy, modify, distribute, sublicense, or use commercially without prior written permission.
- The current committed MIDI sample is `midi/twinkle-twinkle-little-star.mid`.
- Generated audio and local MIDI libraries should not be committed.

## Decisions Made

- Keep local personal MIDI files out of Git.
- Keep generated audio out of Git.
- Treat `.env` secrets as non-committable.

## Open Questions

- What MIDI files can be distributed with a packaged app?
- What rights apply to rendered audio from user-provided MIDI?
- What license should future open-source or commercial releases use, if any?
- What attribution or license obligations come from dependencies?

## Next Actions

- Before adding new demo songs, verify rights.
- Before packaging, review dependency licenses.
- Keep licensing notes separate from product marketing claims.
