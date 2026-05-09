"""Lullaby-oriented MIDI cleanup for LumaScale import candidates."""

from __future__ import annotations

from pathlib import Path


MIN_NOTE_SECONDS = 0.08
QUANTIZE_SECONDS = 0.025
COMFORT_MIN_PITCH = 48
COMFORT_MAX_PITCH = 76
VELOCITY_CAP = 64
VELOCITY_FLOOR = 30


def _load_pretty_midi():
    try:
        import pretty_midi
    except ImportError as exc:
        raise RuntimeError("Install pretty_midi before cleaning MIDI files.") from exc
    return pretty_midi


def _transpose_into_comfort_range(notes: list[object]) -> int:
    if not notes:
        return 0
    pitches = sorted(note.pitch for note in notes)
    median_pitch = pitches[len(pitches) // 2]
    shift = 0
    while median_pitch + shift < 55:
        shift += 12
    while median_pitch + shift > 69:
        shift -= 12
    return shift


def clean_lullaby_midi(input_midi: Path, output_midi: Path) -> Path:
    """Create a softer, less ornamental MIDI candidate for review."""

    pretty_midi = _load_pretty_midi()
    midi = pretty_midi.PrettyMIDI(str(input_midi))
    output_midi = Path(output_midi)
    output_midi.parent.mkdir(parents=True, exist_ok=True)

    all_notes = [note for instrument in midi.instruments for note in instrument.notes]
    shift = _transpose_into_comfort_range(all_notes)
    total_duration = max(0.01, midi.get_end_time())
    density = len(all_notes) / total_duration

    for instrument in midi.instruments:
        cleaned_notes = []
        instrument.notes.sort(key=lambda note: (note.start, note.pitch))
        last_kept_by_pitch: dict[int, float] = {}
        for note in instrument.notes:
            duration = note.end - note.start
            if duration < MIN_NOTE_SECONDS:
                continue
            note.start = round(note.start / QUANTIZE_SECONDS) * QUANTIZE_SECONDS
            note.end = max(note.start + MIN_NOTE_SECONDS, round(note.end / QUANTIZE_SECONDS) * QUANTIZE_SECONDS)
            note.velocity = max(VELOCITY_FLOOR, min(VELOCITY_CAP, round(note.velocity * 0.72)))
            note.pitch = max(36, min(84, note.pitch + shift))

            # Dense transcriptions often include decorative repeated taps.
            last_pitch_time = last_kept_by_pitch.get(note.pitch)
            if density > 8.0 and last_pitch_time is not None and note.start - last_pitch_time < 0.14:
                continue
            if density > 12.0 and len(cleaned_notes) % 3 == 2 and duration < 0.14:
                continue

            cleaned_notes.append(note)
            last_kept_by_pitch[note.pitch] = note.start
        instrument.notes = cleaned_notes

    midi.write(str(output_midi))
    return output_midi


def create_combined_melody(candidate_midis: list[Path], output_midi: Path) -> Path | None:
    """Merge the top line from several cleaned candidates into one gentle melody."""

    if not candidate_midis:
        return None
    pretty_midi = _load_pretty_midi()
    combined = pretty_midi.PrettyMIDI()
    melody = pretty_midi.Instrument(program=pretty_midi.instrument_name_to_program("Celesta"))

    collected = []
    for path in candidate_midis:
        try:
            midi = pretty_midi.PrettyMIDI(str(path))
        except Exception:
            continue
        for instrument in midi.instruments:
            collected.extend(note for note in instrument.notes if not instrument.is_drum)

    if not collected:
        return None
    buckets: dict[float, object] = {}
    for note in sorted(collected, key=lambda item: (round(item.start / 0.05) * 0.05, -item.pitch)):
        key = round(note.start / 0.05) * 0.05
        if key not in buckets:
            buckets[key] = note

    for note in buckets.values():
        melody.notes.append(
            pretty_midi.Note(
                velocity=max(VELOCITY_FLOOR, min(VELOCITY_CAP, note.velocity)),
                pitch=max(36, min(84, note.pitch)),
                start=note.start,
                end=max(note.start + MIN_NOTE_SECONDS, note.end),
            )
        )
    combined.instruments.append(melody)
    output_midi.parent.mkdir(parents=True, exist_ok=True)
    combined.write(str(output_midi))
    return output_midi

