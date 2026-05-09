# Security

This is a local prototype, not a hosted service.

## Secrets

Keep credentials out of Git:

- Do not commit `.env`.
- Use `.env.example` for placeholder environment variable names.
- Rotate any API key that was accidentally committed or shared.

## Local Files

The app can process local MIDI files and YouTube-derived audio during review
workflows. Generated imports, reviewed candidates, audio cache files, and local
library files are intentionally ignored by Git.

## Reporting

For now, report security issues directly to the project owner.
