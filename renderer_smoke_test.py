"""Small renderer smoke test for LumaScale MIDI audio.

Run:
    python renderer_smoke_test.py
"""

from __future__ import annotations

from pathlib import Path

import main
from midi_lullaby_renderer import render_midi_lullaby_audio
from midi_test_fixtures import FIXTURE_DIR, main as generate_fixtures


def main_test() -> int:
    if not FIXTURE_DIR.exists() or not any(FIXTURE_DIR.glob("*.mid")):
        generate_fixtures()

    assert main.AUDIO_MODES == ("midi", "midi2"), main.AUDIO_MODES
    fixtures = sorted(FIXTURE_DIR.glob("*.mid"))
    for path in fixtures:
        loaded = main.load_midi_events(path)
        legacy = main.make_midi_audio_file(
            loaded.midi_data,
            path,
            loaded.length + main.DEMO_REST_SECONDS,
            sharpness=1.0,
            tempo=1.0,
            melody_only=False,
        )
        assert legacy is not None and legacy.path.exists(), path
        upgraded = render_midi_lullaby_audio(
            loaded.midi_data,
            path,
            main.AUDIO_CACHE_DIR,
            loaded.length + main.DEMO_REST_SECONDS,
            sharpness=1.0,
            tempo=1.0,
            melody_only=False,
        )
        report = upgraded.report
        assert upgraded.output_path.exists(), upgraded.output_path
        assert int(report["simplified_note_count"]) > 0, path
        assert int(report["max_polyphony_after"]) <= int(report["max_polyphony_before"]), path
        print(
            f"{path.name}: "
            f"{report['original_midi_note_count']} -> {report['simplified_note_count']} notes, "
            f"poly {report['max_polyphony_before']} -> {report['max_polyphony_after']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main_test())
