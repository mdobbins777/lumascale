"""Small smoke test for LumaScale MIDI loading and audio renderers.

Run:
    python renderer_smoke_test.py
"""

from __future__ import annotations

from pathlib import Path

import main
from midi_test_fixtures import FIXTURE_DIR, main as generate_fixtures


def main_test() -> int:
    if not FIXTURE_DIR.exists() or not any(FIXTURE_DIR.glob("*.mid")):
        generate_fixtures()

    assert main.AUDIO_MODES == ("midi", "score"), main.AUDIO_MODES
    has_score_renderer = main.find_musescore_executable() is not None
    fixtures = sorted(FIXTURE_DIR.glob("*.mid"))
    for path in fixtures:
        loaded = main.load_midi_events(path)
        legacy = main.make_midi_audio_file(
            loaded.midi_data,
            path,
            loaded.length + main.DEMO_REST_SECONDS,
            sharpness=1.0,
            tempo=1.0,
            audio_mode="midi",
            bass=1.0,
        )
        assert legacy is not None and legacy.path.exists(), path
        rendered = [legacy.path.name]
        if has_score_renderer:
            score = main.make_midi_audio_file(
                loaded.midi_data,
                path,
                loaded.length + main.DEMO_REST_SECONDS,
                sharpness=1.0,
                tempo=1.0,
                audio_mode="score",
                bass=1.4,
            )
            assert score is not None and score.path.exists(), path
            rendered.append(score.path.name)
        print(f"{path.name}: {len(loaded.events)} visual events, audio {', '.join(rendered)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main_test())
