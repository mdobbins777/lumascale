"""MIDI candidate analysis and scoring for LumaScale review."""

from __future__ import annotations

import json
import statistics
from pathlib import Path


BABY_COMFORT_MIN = 48
BABY_COMFORT_MAX = 76


def _load_pretty_midi():
    try:
        import pretty_midi
    except ImportError as exc:
        raise RuntimeError("Install pretty_midi before analyzing MIDI files.") from exc
    return pretty_midi


def _simultaneous_counts(notes: list[object]) -> list[int]:
    counts = []
    for note in notes:
        counts.append(sum(1 for other in notes if other.start <= note.start < other.end))
    return counts or [0]


def analyze_midi_candidate(path: Path, stem_used: str = "") -> dict[str, object]:
    """Calculate quality metrics and a lullaby suitability score."""

    pretty_midi = _load_pretty_midi()
    midi = pretty_midi.PrettyMIDI(str(path))
    notes = [
        note
        for instrument in midi.instruments
        if not instrument.is_drum
        for note in instrument.notes
    ]
    duration = max(midi.get_end_time(), 0.01)
    total_notes = len(notes)
    pitches = [note.pitch for note in notes]
    velocities = [note.velocity for note in notes]
    note_durations = [max(0.0, note.end - note.start) for note in notes]
    simultaneous = _simultaneous_counts(notes)

    notes_per_second = total_notes / duration
    pitch_min = min(pitches) if pitches else 0
    pitch_max = max(pitches) if pitches else 0
    pitch_range = pitch_max - pitch_min if pitches else 0
    short_percent = (
        sum(1 for value in note_durations if value < 0.10) / total_notes * 100.0
        if total_notes
        else 0.0
    )
    comfort_percent = (
        sum(1 for pitch in pitches if BABY_COMFORT_MIN <= pitch <= BABY_COMFORT_MAX) / total_notes * 100.0
        if total_notes
        else 0.0
    )
    avg_simultaneous = sum(simultaneous) / len(simultaneous)
    max_simultaneous = max(simultaneous)

    score = 100.0
    if notes_per_second > 4:
        score -= (notes_per_second - 4) * 7
    if notes_per_second > 8:
        score -= (notes_per_second - 8) * 12
    if pitch_range > 28:
        score -= (pitch_range - 28) * 1.4
    if pitch_max > 84:
        score -= (pitch_max - 84) * 2.5
    score -= short_percent * 0.45
    if max_simultaneous > 3:
        score -= (max_simultaneous - 3) * 7
    if avg_simultaneous > 1.8:
        score -= (avg_simultaneous - 1.8) * 11
    score += comfort_percent * 0.18
    if 0.7 <= avg_simultaneous <= 1.8 and 0.4 <= notes_per_second <= 4.0:
        score += 10
    if stem_used == "vocals":
        score += 5
    if stem_used == "other":
        score += 3
    if "clean" in path.stem:
        score += 7

    score = max(0.0, min(100.0, score))
    melody_simplicity_score = max(
        0.0,
        min(100.0, 100.0 - notes_per_second * 6 - max(0, max_simultaneous - 1) * 10 - short_percent * 0.25),
    )

    warnings: list[str] = []
    if total_notes == 0:
        warnings.append("no notes")
    if notes_per_second > 8:
        warnings.append("too dense")
    elif notes_per_second > 4:
        warnings.append("dense")
    if pitch_max > 84:
        warnings.append("too high")
    if short_percent > 20:
        warnings.append("noisy")
    if total_notes and notes_per_second < 0.25:
        warnings.append("sparse")
    if score >= 72:
        warnings.append("good melody candidate")

    return {
        "candidate_filename": Path(path).name,
        "candidate_path": str(Path(path)),
        "stem_used": stem_used,
        "total_notes": total_notes,
        "duration_seconds": duration,
        "notes_per_second": notes_per_second,
        "pitch_min": pitch_min,
        "pitch_max": pitch_max,
        "pitch_range": pitch_range,
        "average_velocity": statistics.fmean(velocities) if velocities else 0.0,
        "median_velocity": statistics.median(velocities) if velocities else 0.0,
        "percent_short_notes_under_100ms": short_percent,
        "max_simultaneous_notes": max_simultaneous,
        "average_simultaneous_notes": avg_simultaneous,
        "percent_notes_in_baby_comfort_range": comfort_percent,
        "melody_simplicity_score": melody_simplicity_score,
        "lullaby_suitability_score": score,
        "warnings": warnings,
    }


def write_candidate_report(report: dict[str, object], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2))

