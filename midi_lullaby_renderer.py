"""Role-aware MIDI-to-lullaby renderer for LumaScale's ``midi snd 2`` mode.

This module intentionally does not replace the legacy renderer in ``main.py``.
It builds a separate pipeline:

MIDI notes -> normalized note model -> role detection -> lullaby arrangement
-> layered additive rendering -> mix/EQ/reverb -> WAV + debug report.
"""

from __future__ import annotations

import bisect
import json
import math
import random
import wave
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


SAMPLE_RATE = 44100
DEFAULT_PRESET = "soft_clear_lullaby"


@dataclass(frozen=True)
class LullabyPreset:
    name: str
    max_polyphony: int
    max_harmony_notes: int
    melody_duration_scale: tuple[float, float]
    harmony_duration_scale: tuple[float, float]
    bass_duration_scale: tuple[float, float]
    accompaniment_duration_scale: tuple[float, float]
    pad_duration_scale: tuple[float, float]
    melody_velocity: tuple[int, int]
    harmony_velocity: tuple[int, int]
    bass_velocity: tuple[int, int]
    accompaniment_velocity: tuple[int, int]
    pad_velocity: tuple[int, int]
    timing_ms: dict[str, float]
    velocity_jitter: dict[str, int]
    duration_jitter: dict[str, float]
    roll_ms: tuple[float, float]
    pad_amount: float
    reverb_wet: float
    reverb_predelay: float
    reverb_decay: float
    air: float
    mud_cut: float
    output_peak: float


PRESETS: dict[str, LullabyPreset] = {
    "soft_clear_lullaby": LullabyPreset(
        name="Soft Clear Lullaby",
        max_polyphony=5,
        max_harmony_notes=2,
        melody_duration_scale=(0.78, 0.95),
        harmony_duration_scale=(0.45, 0.68),
        bass_duration_scale=(0.35, 0.58),
        accompaniment_duration_scale=(0.36, 0.62),
        pad_duration_scale=(0.55, 0.85),
        melody_velocity=(58, 88),
        harmony_velocity=(34, 58),
        bass_velocity=(30, 52),
        accompaniment_velocity=(28, 54),
        pad_velocity=(18, 38),
        timing_ms={"melody": 6, "bass": 5, "harmony": 12, "accompaniment": 15, "sustained_pad": 18},
        velocity_jitter={"melody": 5, "bass": 4, "harmony": 6, "accompaniment": 8, "sustained_pad": 4},
        duration_jitter={"melody": 0.04, "bass": 0.05, "harmony": 0.08, "accompaniment": 0.10, "sustained_pad": 0.05},
        roll_ms=(8, 24),
        pad_amount=0.10,
        reverb_wet=0.16,
        reverb_predelay=0.040,
        reverb_decay=2.1,
        air=0.08,
        mud_cut=0.24,
        output_peak=0.36,
    ),
    "dreamy_lullaby": LullabyPreset(
        name="Dreamy Lullaby",
        max_polyphony=4,
        max_harmony_notes=2,
        melody_duration_scale=(0.82, 0.98),
        harmony_duration_scale=(0.42, 0.62),
        bass_duration_scale=(0.34, 0.52),
        accompaniment_duration_scale=(0.34, 0.56),
        pad_duration_scale=(0.70, 1.00),
        melody_velocity=(54, 82),
        harmony_velocity=(28, 50),
        bass_velocity=(26, 46),
        accompaniment_velocity=(24, 46),
        pad_velocity=(16, 36),
        timing_ms={"melody": 8, "bass": 6, "harmony": 16, "accompaniment": 18, "sustained_pad": 18},
        velocity_jitter={"melody": 5, "bass": 4, "harmony": 6, "accompaniment": 8, "sustained_pad": 4},
        duration_jitter={"melody": 0.05, "bass": 0.05, "harmony": 0.09, "accompaniment": 0.11, "sustained_pad": 0.05},
        roll_ms=(12, 30),
        pad_amount=0.22,
        reverb_wet=0.25,
        reverb_predelay=0.052,
        reverb_decay=3.0,
        air=0.06,
        mud_cut=0.30,
        output_peak=0.34,
    ),
    "music_box_minimal": LullabyPreset(
        name="Music Box Minimal",
        max_polyphony=3,
        max_harmony_notes=1,
        melody_duration_scale=(0.68, 0.84),
        harmony_duration_scale=(0.32, 0.48),
        bass_duration_scale=(0.28, 0.42),
        accompaniment_duration_scale=(0.30, 0.48),
        pad_duration_scale=(0.35, 0.55),
        melody_velocity=(56, 84),
        harmony_velocity=(26, 46),
        bass_velocity=(24, 42),
        accompaniment_velocity=(24, 48),
        pad_velocity=(12, 26),
        timing_ms={"melody": 5, "bass": 4, "harmony": 10, "accompaniment": 12, "sustained_pad": 12},
        velocity_jitter={"melody": 4, "bass": 3, "harmony": 5, "accompaniment": 6, "sustained_pad": 3},
        duration_jitter={"melody": 0.03, "bass": 0.04, "harmony": 0.07, "accompaniment": 0.08, "sustained_pad": 0.04},
        roll_ms=(8, 18),
        pad_amount=0.00,
        reverb_wet=0.10,
        reverb_predelay=0.030,
        reverb_decay=1.8,
        air=0.10,
        mud_cut=0.32,
        output_peak=0.34,
    ),
    "warm_felt": LullabyPreset(
        name="Warm Felt",
        max_polyphony=5,
        max_harmony_notes=2,
        melody_duration_scale=(0.82, 0.95),
        harmony_duration_scale=(0.50, 0.74),
        bass_duration_scale=(0.40, 0.64),
        accompaniment_duration_scale=(0.42, 0.68),
        pad_duration_scale=(0.60, 0.90),
        melody_velocity=(54, 80),
        harmony_velocity=(32, 56),
        bass_velocity=(30, 54),
        accompaniment_velocity=(28, 52),
        pad_velocity=(18, 40),
        timing_ms={"melody": 8, "bass": 5, "harmony": 13, "accompaniment": 15, "sustained_pad": 16},
        velocity_jitter={"melody": 5, "bass": 4, "harmony": 6, "accompaniment": 7, "sustained_pad": 4},
        duration_jitter={"melody": 0.04, "bass": 0.05, "harmony": 0.08, "accompaniment": 0.09, "sustained_pad": 0.05},
        roll_ms=(10, 26),
        pad_amount=0.10,
        reverb_wet=0.14,
        reverb_predelay=0.045,
        reverb_decay=2.2,
        air=0.03,
        mud_cut=0.28,
        output_peak=0.35,
    ),
}


@dataclass
class NormalizedMidiNote:
    id: int
    pitch: int
    pitch_class: int
    octave: int
    start: float
    duration: float
    velocity: int
    channel: int
    track: int
    program: int
    instrument_name: str
    is_drum: bool
    measure: int
    beat: float
    beat_in_measure: float
    tempo_bpm: float
    sustain_active: bool
    density: int = 0
    polyphony: int = 0
    role: str = "unclassified"
    removed_reason: str = ""


@dataclass
class ArrangedNote:
    source_id: int
    pitch: int
    start: float
    duration: float
    velocity: int
    role: str
    track: int
    layer_hint: str
    pan: float


@dataclass
class LullabyRenderResult:
    output_path: Path
    report_path: Path
    duration: float
    report: dict[str, object]


def _tempo_data(midi_data: object) -> tuple[list[float], list[float]]:
    try:
        times, tempi = midi_data.get_tempo_changes()
    except Exception:
        return [0.0], [120.0]
    times_list = [float(value) for value in times] or [0.0]
    tempi_list = [float(value) for value in tempi] or [120.0]
    return times_list, tempi_list


def _tempo_at(times: list[float], tempi: list[float], seconds: float) -> float:
    index = max(0, bisect.bisect_right(times, seconds) - 1)
    return tempi[min(index, len(tempi) - 1)]


def _beat_grid(midi_data: object, length: float, tempo: float) -> list[float]:
    try:
        beats = [float(value) for value in midi_data.get_beats()]
    except Exception:
        beats = []
    if beats:
        return beats
    beat_seconds = 60.0 / max(1.0, tempo)
    count = max(1, int(math.ceil(length / beat_seconds)) + 2)
    return [index * beat_seconds for index in range(count)]


def _sustain_intervals(instrument: object) -> list[tuple[float, float]]:
    control_changes = sorted(
        getattr(instrument, "control_changes", []),
        key=lambda event: float(getattr(event, "time", 0.0)),
    )
    intervals: list[tuple[float, float]] = []
    start: float | None = None
    for event in control_changes:
        if int(getattr(event, "number", -1)) != 64:
            continue
        time = float(getattr(event, "time", 0.0))
        value = int(getattr(event, "value", 0))
        if value >= 64 and start is None:
            start = time
        elif value < 64 and start is not None:
            intervals.append((start, time))
            start = None
    if start is not None:
        intervals.append((start, float("inf")))
    return intervals


def _interval_contains(intervals: list[tuple[float, float]], start: float, end: float) -> bool:
    for interval_start, interval_end in intervals:
        if interval_end < start:
            continue
        if interval_start > end:
            return False
        return True
    return False


def normalize_midi(midi_data: object) -> tuple[list[NormalizedMidiNote], dict[str, object]]:
    """Convert PrettyMIDI data into a clean note representation."""

    length = float(midi_data.get_end_time()) if hasattr(midi_data, "get_end_time") else 0.0
    tempo_times, tempi = _tempo_data(midi_data)
    default_tempo = tempi[0] if tempi else 120.0
    beats = _beat_grid(midi_data, length, default_tempo)
    notes: list[NormalizedMidiNote] = []
    sustain_events = 0
    note_id = 0

    for track_index, instrument in enumerate(getattr(midi_data, "instruments", [])):
        intervals = _sustain_intervals(instrument)
        sustain_events += len(intervals)
        instrument_name = str(getattr(instrument, "name", "") or "").strip()
        program = int(getattr(instrument, "program", 0) or 0)
        is_drum = bool(getattr(instrument, "is_drum", False))
        for midi_note in getattr(instrument, "notes", []):
            start = max(0.0, float(getattr(midi_note, "start", 0.0)))
            end = max(start, float(getattr(midi_note, "end", start)))
            pitch = int(getattr(midi_note, "pitch", 60))
            beat_index = max(0, bisect.bisect_right(beats, start) - 1)
            next_beat = beats[min(beat_index + 1, len(beats) - 1)] if len(beats) > 1 else start + 0.5
            beat_fraction = 0.0
            if next_beat > beats[beat_index]:
                beat_fraction = (start - beats[beat_index]) / (next_beat - beats[beat_index])
            beat_position = beat_index + beat_fraction
            notes.append(
                NormalizedMidiNote(
                    id=note_id,
                    pitch=pitch,
                    pitch_class=pitch % 12,
                    octave=pitch // 12 - 1,
                    start=start,
                    duration=max(0.0, end - start),
                    velocity=max(1, min(127, int(getattr(midi_note, "velocity", 96)))),
                    channel=9 if is_drum else -1,
                    track=track_index,
                    program=program,
                    instrument_name=instrument_name,
                    is_drum=is_drum,
                    measure=(beat_index // 4) + 1,
                    beat=beat_position,
                    beat_in_measure=(beat_position % 4.0),
                    tempo_bpm=_tempo_at(tempo_times, tempi, start),
                    sustain_active=_interval_contains(intervals, start, end),
                )
            )
            note_id += 1

    notes.sort(key=lambda note: (note.start, note.pitch, note.track))
    starts = sorted(note.start for note in notes)
    ends = sorted(note.start + note.duration for note in notes)
    for note in notes:
        note.density = bisect.bisect_right(starts, note.start + 0.5) - bisect.bisect_left(starts, note.start - 0.5)
        note.polyphony = bisect.bisect_right(starts, note.start + 0.025) - bisect.bisect_left(ends, note.start)

    metadata = {
        "length_seconds": length,
        "tempo_map": [{"time": time, "bpm": bpm} for time, bpm in zip(tempo_times, tempi)],
        "sustain_pedal_intervals": sustain_events,
        "track_count": len(getattr(midi_data, "instruments", [])),
    }
    return notes, metadata


def _instrument_hint(note: NormalizedMidiNote) -> str:
    name = note.instrument_name.lower()
    program = note.program
    if note.is_drum:
        return "percussion"
    if any(word in name for word in ("bass", "left")) or 32 <= program <= 39:
        return "bass"
    if any(word in name for word in ("melody", "lead", "vocal", "voice", "right", "solo", "flute", "violin", "sax", "trumpet")):
        return "melody"
    if any(word in name for word in ("pad", "strings", "choir")) or 48 <= program <= 55 or 88 <= program <= 95:
        return "sustained_pad"
    if any(word in name for word in ("guitar", "harp", "pluck", "arp")) or 24 <= program <= 31 or program == 46:
        return "accompaniment"
    return "harmony"


def _group_by_onset(notes: Iterable[NormalizedMidiNote], tolerance: float = 0.075) -> list[list[NormalizedMidiNote]]:
    groups: list[list[NormalizedMidiNote]] = []
    current: list[NormalizedMidiNote] = []
    group_start = 0.0
    for note in sorted(notes, key=lambda item: (item.start, item.pitch)):
        if not current or note.start - group_start <= tolerance:
            if not current:
                group_start = note.start
            current.append(note)
            continue
        groups.append(current)
        current = [note]
        group_start = note.start
    if current:
        groups.append(current)
    return groups


def detect_roles(notes: list[NormalizedMidiNote]) -> None:
    """Classify notes by likely musical function."""

    previous_melody_pitch: int | None = None
    previous_melody_start: float | None = None
    for group in _group_by_onset([note for note in notes if not note.is_drum]):
        if not group:
            continue

        def melody_score(note: NormalizedMidiNote) -> float:
            hint = _instrument_hint(note)
            score = note.pitch * 1.3 + note.velocity * 0.22 + min(note.duration, 1.4) * 15.0
            if hint == "melody":
                score += 28.0
            if hint == "bass":
                score -= 36.0
            if note.pitch < 52:
                score -= 18.0
            if previous_melody_pitch is not None:
                leap = abs(note.pitch - previous_melody_pitch)
                score -= max(0, leap - 7) * 1.1
            if previous_melody_start is not None and note.start - previous_melody_start > 2.4:
                score -= 4.0
            return score

        melody = max(group, key=melody_score)
        low_candidates = [note for note in group if note.pitch <= 59 or _instrument_hint(note) == "bass"]
        bass = min(low_candidates, key=lambda note: note.pitch) if low_candidates else None
        for note in group:
            hint = _instrument_hint(note)
            if note.is_drum:
                note.role = "percussion"
            elif note.id == melody.id:
                note.role = "melody"
            elif bass is not None and note.id == bass.id and note.pitch <= melody.pitch - 7:
                note.role = "bass"
            elif hint == "sustained_pad" and note.duration > 1.2 and note.density <= 7:
                note.role = "sustained_pad"
            elif note.duration < 0.12 and note.density >= 9:
                note.role = "decorative"
            elif hint == "accompaniment" or (note.duration < 0.35 and note.density >= 6):
                note.role = "accompaniment"
            elif len(group) >= 3:
                note.role = "harmony"
            else:
                note.role = "harmony"

        previous_melody_pitch = melody.pitch
        previous_melody_start = melody.start

    for note in notes:
        if note.is_drum:
            note.role = "percussion"
        elif note.role == "unclassified":
            note.role = _instrument_hint(note)


def _duration_scale_for_role(role: str, preset: LullabyPreset, density: int) -> float:
    ranges = {
        "melody": preset.melody_duration_scale,
        "bass": preset.bass_duration_scale,
        "harmony": preset.harmony_duration_scale,
        "accompaniment": preset.accompaniment_duration_scale,
        "sustained_pad": preset.pad_duration_scale,
    }
    low, high = ranges.get(role, preset.accompaniment_duration_scale)
    density_amount = max(0.0, min(1.0, (density - 3) / 12.0))
    return high - (high - low) * density_amount


def _velocity_for_role(note: NormalizedMidiNote, role: str, preset: LullabyPreset, rng: random.Random) -> int:
    ranges = {
        "melody": preset.melody_velocity,
        "bass": preset.bass_velocity,
        "harmony": preset.harmony_velocity,
        "accompaniment": preset.accompaniment_velocity,
        "sustained_pad": preset.pad_velocity,
    }
    low, high = ranges.get(role, preset.accompaniment_velocity)
    raw = note.velocity / 127.0
    shaped = low + (high - low) * (raw ** 0.72)
    if note.beat_in_measure < 0.18:
        shaped += 4 if role == "melody" else 2
    if role == "melody" and note.pitch >= 72:
        shaped += 2
    if note.pitch > 84:
        shaped -= 7
    if 50 <= note.pitch <= 66 and role in {"harmony", "accompaniment", "sustained_pad"}:
        shaped -= 5
    jitter = preset.velocity_jitter.get(role, 5)
    shaped += rng.randint(-jitter, jitter)
    return max(1, min(110, round(shaped)))


def _register_adjust(note: NormalizedMidiNote, role: str) -> int | None:
    pitch = note.pitch
    if role == "percussion" or role == "decorative":
        return None
    if role == "melody":
        while pitch < 55:
            pitch += 12
        while pitch > 88:
            pitch -= 12
        return pitch
    if role == "bass":
        while pitch < 36:
            pitch += 12
        while pitch > 60:
            pitch -= 12
        return pitch
    if role in {"harmony", "accompaniment", "sustained_pad"}:
        if pitch < 50:
            pitch += 12
        if pitch > 84:
            pitch -= 12
        if pitch < 48:
            return None
    return pitch


def _role_priority(role: str) -> int:
    return {
        "melody": 0,
        "bass": 1,
        "harmony": 2,
        "accompaniment": 3,
        "sustained_pad": 4,
        "decorative": 5,
        "percussion": 6,
    }.get(role, 5)


def _final_polyphony_guard(
    arranged: list[ArrangedNote],
    max_polyphony: int,
    removed: dict[int, str],
) -> list[ArrangedNote]:
    """Prevent long background notes from rebuilding a muddy overlap cloud."""

    guarded: list[ArrangedNote] = []
    active: list[ArrangedNote] = []
    for note in sorted(arranged, key=lambda item: (item.start, _role_priority(item.role), item.pitch)):
        active = [item for item in active if item.start + item.duration > note.start]
        active.append(note)
        guarded.append(note)
        if len(active) <= max_polyphony:
            continue

        removable = sorted(
            active,
            key=lambda item: (
                _role_priority(item.role),
                -item.velocity,
                item.duration,
            ),
            reverse=True,
        )
        victim = next((item for item in removable if item.role != "melody"), removable[0])
        if victim is note:
            removed[note.source_id] = "final_polyphony_guard"
            active.remove(note)
            guarded.pop()
            continue

        new_duration = max(0.045, note.start - victim.start - 0.012)
        if new_duration <= 0.055:
            removed[victim.source_id] = "final_polyphony_guard"
            if victim in guarded:
                guarded.remove(victim)
            active.remove(victim)
        else:
            victim.duration = min(victim.duration, new_duration)
            active = [item for item in active if item.start + item.duration > note.start]

    return sorted(guarded, key=lambda item: (item.start, _role_priority(item.role), item.pitch))


def arrange_lullaby(
    notes: list[NormalizedMidiNote],
    preset: LullabyPreset,
    melody_only: bool,
    seed: int,
) -> tuple[list[ArrangedNote], dict[int, str]]:
    """Thin and reshape raw MIDI notes into a deliberate lullaby arrangement."""

    rng = random.Random(seed)
    arranged: list[ArrangedNote] = []
    removed: dict[int, str] = {}
    seen: set[tuple[int, int]] = set()

    for group in _group_by_onset(notes):
        playable = [note for note in group if not note.is_drum and note.role not in {"percussion", "decorative"}]
        if melody_only:
            playable = [note for note in playable if note.role == "melody"]
        if not playable:
            for note in group:
                removed[note.id] = "percussion_or_decorative"
            continue

        melody_notes = [note for note in playable if note.role == "melody"]
        bass_notes = sorted([note for note in playable if note.role == "bass"], key=lambda note: note.pitch)
        harmony_notes = [note for note in playable if note.role == "harmony"]
        accompaniment_notes = [note for note in playable if note.role == "accompaniment"]
        pad_notes = [note for note in playable if note.role == "sustained_pad" and preset.pad_amount > 0]

        keep: list[NormalizedMidiNote] = []
        keep.extend(melody_notes[:1])
        if not melody_only and bass_notes:
            keep.append(bass_notes[0])

        if not melody_only:
            harmony_pool = sorted(
                harmony_notes + accompaniment_notes,
                key=lambda note: (
                    abs(note.pitch - 64),
                    -note.velocity,
                    note.pitch,
                ),
            )
            used_pitch_classes = {note.pitch_class for note in keep}
            harmony_kept = 0
            for note in harmony_pool:
                if harmony_kept >= preset.max_harmony_notes:
                    removed[note.id] = "harmony_polyphony_cap"
                    continue
                if note.pitch_class in used_pitch_classes and note.role != "accompaniment":
                    removed[note.id] = "duplicate_pitch_class"
                    continue
                keep.append(note)
                used_pitch_classes.add(note.pitch_class)
                harmony_kept += 1
            if pad_notes and len(keep) < preset.max_polyphony and pad_notes[0].density <= 5:
                keep.append(pad_notes[0])

        keep = sorted(keep, key=lambda note: (_role_priority(note.role), note.pitch))
        if len(keep) > preset.max_polyphony:
            for note in keep[preset.max_polyphony:]:
                removed[note.id] = "max_polyphony_cap"
            keep = keep[:preset.max_polyphony]

        non_melody_roll_index = 0
        for note in keep:
            pitch = _register_adjust(note, note.role)
            if pitch is None:
                removed[note.id] = "register_filter"
                continue
            bucket_key = (round(note.start / 0.02), pitch)
            if bucket_key in seen:
                removed[note.id] = "duplicate_note"
                continue
            seen.add(bucket_key)

            duration_scale = _duration_scale_for_role(note.role, preset, note.density)
            duration = max(0.055, note.duration * duration_scale)
            if note.sustain_active:
                duration *= 0.72
            if note.role == "melody":
                duration = min(duration, 1.35)
            elif note.role == "bass":
                duration = min(duration, 0.72)
            elif note.role == "sustained_pad":
                duration = min(duration, 1.65)
            else:
                duration = min(duration, 0.82)

            duration *= 1.0 + rng.uniform(
                -preset.duration_jitter.get(note.role, 0.06),
                preset.duration_jitter.get(note.role, 0.06),
            )
            timing_ms = preset.timing_ms.get(note.role, 10.0)
            jitter = rng.uniform(-timing_ms, timing_ms) / 1000.0
            start = max(0.0, note.start + jitter)
            if note.role not in {"melody", "bass"}:
                roll_low, roll_high = preset.roll_ms
                start += (roll_low + (roll_high - roll_low) * rng.random()) * non_melody_roll_index / 1000.0
                non_melody_roll_index += 1

            velocity = _velocity_for_role(note, note.role, preset, rng)
            pan = 0.0
            if note.role not in {"melody", "bass"}:
                pan = max(-0.48, min(0.48, ((note.track % 5) - 2) * 0.10 + rng.uniform(-0.08, 0.08)))
            arranged.append(
                ArrangedNote(
                    source_id=note.id,
                    pitch=pitch,
                    start=start,
                    duration=max(0.045, duration),
                    velocity=velocity,
                    role=note.role,
                    track=note.track,
                    layer_hint="role_layers",
                    pan=pan,
                )
            )

        keep_ids = {note.id for note in keep}
        for note in group:
            if note.id not in keep_ids and note.id not in removed:
                removed[note.id] = "arrangement_thinning"

    arranged = _final_polyphony_guard(arranged, preset.max_polyphony, removed)
    return arranged, removed


def _frequency(pitch: int) -> float:
    return 440.0 * (2.0 ** ((pitch - 69) / 12.0))


def _envelope(np: object, timeline: object, duration: float, attack: float, decay: float, sustain: float, release: float) -> object:
    env = (sustain + (1.0 - sustain) * np.exp(-timeline * decay)).astype(np.float32)
    attack_samples = max(1, min(len(env), round(attack * SAMPLE_RATE)))
    env[:attack_samples] *= np.linspace(0.0, 1.0, attack_samples, dtype=np.float32)
    note_samples = max(1, min(len(env), round(max(0.035, duration) * SAMPLE_RATE)))
    if note_samples < len(env):
        release_samples = len(env) - note_samples
        env[note_samples:] *= np.linspace(1.0, 0.0, release_samples, dtype=np.float32) ** 1.6
    return env


def _layer_audio(np: object, note: ArrangedNote, layer: str, preset: LullabyPreset) -> object:
    freq = _frequency(note.pitch)
    velocity = note.velocity / 127.0
    role = note.role

    if layer == "attack":
        total = min(0.18, note.duration) + 0.025
        attack = 0.002 if role == "melody" else 0.004
        decay = 12.0
        sustain = 0.01
        release = 0.035
        partials = ((1.0, 0.70), (2.0, 0.28), (3.01, 0.10), (4.98, 0.035))
        gain = 0.26 if role == "melody" else 0.12
    elif layer == "bass_body":
        total = note.duration + 0.16
        attack = 0.012
        decay = 2.0
        sustain = 0.12
        release = 0.16
        partials = ((1.0, 0.86), (2.0, 0.18), (3.0, 0.04))
        gain = 0.28
    elif layer == "pad_body":
        total = note.duration + 0.35
        attack = 0.075
        decay = 0.9
        sustain = 0.36
        release = 0.34
        partials = ((1.0, 0.74), (2.0, 0.15), (3.0, 0.04))
        gain = 0.11 * preset.pad_amount
    elif layer == "pluck_body":
        total = note.duration + 0.13
        attack = 0.006
        decay = 4.2
        sustain = 0.04
        release = 0.13
        partials = ((1.0, 0.78), (2.0, 0.22), (3.0, 0.075))
        gain = 0.20
    else:
        total = note.duration + 0.20
        attack = 0.010 if role == "melody" else 0.018
        decay = 2.3
        sustain = 0.12 if role == "melody" else 0.07
        release = 0.20
        partials = ((1.0, 0.84), (2.0, 0.22), (3.0, 0.07))
        gain = 0.36 if role == "melody" else 0.19

    if freq > 1400:
        gain *= 0.72
    if 150 <= freq <= 500 and role != "melody":
        gain *= 0.72

    sample_count = max(1, round(total * SAMPLE_RATE))
    timeline = np.arange(sample_count, dtype=np.float32) / SAMPLE_RATE
    phase = 2.0 * np.pi * freq * timeline
    tone = np.zeros(sample_count, dtype=np.float32)
    norm = 0.0
    for multiple, amount in partials:
        tone += float(amount) * np.sin(phase * float(multiple))
        norm += abs(float(amount))
    if layer in {"body", "pad_body"}:
        tone += 0.035 * np.sin(phase * 1.003)
        norm += 0.035
    if norm > 0:
        tone /= norm
    env = _envelope(np, timeline, note.duration, attack, decay, sustain, release)
    return tone * env * gain * (0.25 + 0.85 * (velocity ** 1.2))


def _mix_mono_to_stereo(stereo: object, mono: object, start_sample: int, pan: float, gain: float = 1.0) -> None:
    if start_sample >= len(stereo):
        return
    frames = min(len(mono), len(stereo) - start_sample)
    if frames <= 0:
        return
    pan = max(-0.7, min(0.7, pan))
    left = math.sqrt(0.5 * (1.0 - pan))
    right = math.sqrt(0.5 * (1.0 + pan))
    stereo[start_sample:start_sample + frames, 0] += mono[:frames] * left * gain
    stereo[start_sample:start_sample + frames, 1] += mono[:frames] * right * gain


def _render_layers(np: object, arranged: list[ArrangedNote], length: float, preset: LullabyPreset) -> tuple[object, object, Counter]:
    sample_count = max(1, round((length + 3.0) * SAMPLE_RATE))
    dry = np.zeros((sample_count, 2), dtype=np.float32)
    send = np.zeros((sample_count, 2), dtype=np.float32)
    layer_counts: Counter = Counter()

    for note in arranged:
        start_sample = round(note.start * SAMPLE_RATE)
        if note.role == "melody":
            layers = [("attack", 1.0, 0.18), ("body", 1.0, 0.20)]
        elif note.role == "bass":
            layers = [("bass_body", 0.85, 0.06)]
        elif note.role == "harmony":
            layers = [("body", 0.55, 0.12)]
        elif note.role == "sustained_pad":
            layers = [("pad_body", 0.80, 0.26)]
        else:
            layers = [("pluck_body", 0.62, 0.10), ("body", 0.26, 0.05)]

        for layer, dry_gain, send_gain in layers:
            audio = _layer_audio(np, note, layer, preset)
            _mix_mono_to_stereo(dry, audio, start_sample, note.pan, dry_gain)
            if send_gain > 0:
                _mix_mono_to_stereo(send, audio, start_sample, note.pan, send_gain)
            layer_counts[f"{note.role}:{layer}"] += 1

    return dry, send, layer_counts


def _one_pole_lowpass(np: object, audio: object, cutoff: float) -> object:
    if len(audio) == 0:
        return audio
    dt = 1.0 / SAMPLE_RATE
    rc = 1.0 / (2.0 * math.pi * cutoff)
    alpha = dt / (rc + dt)
    out = np.zeros_like(audio)
    out[0] = audio[0]
    for index in range(1, len(audio)):
        out[index] = out[index - 1] + alpha * (audio[index] - out[index - 1])
    return out


def _one_pole_highpass(np: object, audio: object, cutoff: float) -> object:
    if len(audio) == 0:
        return audio
    dt = 1.0 / SAMPLE_RATE
    rc = 1.0 / (2.0 * math.pi * cutoff)
    alpha = rc / (rc + dt)
    out = np.zeros_like(audio)
    out[0] = audio[0]
    for index in range(1, len(audio)):
        out[index] = alpha * (out[index - 1] + audio[index] - audio[index - 1])
    return out


def _apply_mix_processing(np: object, dry: object, send: object, preset: LullabyPreset) -> object:
    dry = _one_pole_highpass(np, dry, 72.0)
    low_500 = _one_pole_lowpass(np, dry, 500.0)
    low_180 = _one_pole_lowpass(np, dry, 180.0)
    mud_band = low_500 - low_180
    dry = dry - mud_band * preset.mud_cut

    if preset.air > 0:
        edge = np.zeros_like(dry)
        edge[1:] = dry[1:] - dry[:-1]
        dry = dry + edge * preset.air

    predelay = round(preset.reverb_predelay * SAMPLE_RATE)
    reverb = np.zeros_like(dry)
    filtered_send = _one_pole_highpass(np, send, 320.0)
    filtered_send = _one_pole_lowpass(np, filtered_send, 7800.0)
    delays = (0.113, 0.179, 0.263, 0.347, 0.421)
    for index, delay in enumerate(delays):
        delay_samples = predelay + round(delay * SAMPLE_RATE)
        if delay_samples >= len(reverb):
            continue
        gain = preset.reverb_wet * (0.56 ** index) * (preset.reverb_decay / 2.3)
        reverb[delay_samples:, 0] += filtered_send[:-delay_samples, 1] * gain
        reverb[delay_samples:, 1] += filtered_send[:-delay_samples, 0] * gain

    mix = dry + reverb
    mix = _one_pole_highpass(np, mix, 64.0)
    mix = _one_pole_lowpass(np, mix, 10500.0)
    drive = 1.10
    mix = np.tanh(mix * drive) / np.tanh(drive)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= preset.output_peak / peak
    fade_samples = round(0.035 * SAMPLE_RATE)
    if len(mix) > fade_samples:
        mix[:fade_samples] *= np.linspace(0.0, 1.0, fade_samples, dtype=np.float32)[:, None]
        mix[-fade_samples:] *= np.linspace(1.0, 0.0, fade_samples, dtype=np.float32)[:, None]
    return np.clip(mix, -0.98, 0.98)


def _polyphony(notes: Iterable[object]) -> int:
    events: list[tuple[float, int]] = []
    for note in notes:
        events.append((float(note.start), 1))
        events.append((float(note.start + note.duration), -1))
    active = 0
    maximum = 0
    for _, delta in sorted(events):
        active += delta
        maximum = max(maximum, active)
    return maximum


def _avg_duration(notes: Iterable[object]) -> float:
    values = [float(note.duration) for note in notes]
    return sum(values) / len(values) if values else 0.0


def _velocity_stats(notes: Iterable[object]) -> dict[str, float]:
    values = sorted(float(note.velocity) for note in notes)
    if not values:
        return {"min": 0, "median": 0, "max": 0, "average": 0}
    return {
        "min": values[0],
        "median": values[len(values) // 2],
        "max": values[-1],
        "average": sum(values) / len(values),
    }


def _mud_risk(notes: list[NormalizedMidiNote]) -> float:
    if not notes:
        return 0.0
    low_mid_notes = [note for note in notes if 48 <= note.pitch <= 72 and note.duration > 0.45]
    dense = [note for note in notes if note.density >= 9]
    sustain = [note for note in notes if note.sustain_active]
    return min(
        100.0,
        _polyphony(notes) * 5.0
        + len(low_mid_notes) / max(1, len(notes)) * 35.0
        + len(dense) / max(1, len(notes)) * 28.0
        + len(sustain) / max(1, len(notes)) * 22.0,
    )


def _build_report(
    source_path: Path,
    preset: LullabyPreset,
    metadata: dict[str, object],
    normalized: list[NormalizedMidiNote],
    arranged: list[ArrangedNote],
    removed: dict[int, str],
    layer_counts: Counter,
    output_path: Path,
) -> dict[str, object]:
    role_counts = Counter(note.role for note in normalized)
    arranged_role_counts = Counter(note.role for note in arranged)
    removed_reasons = Counter(removed.values())
    melody_ids = [note.id for note in normalized if note.role == "melody"]
    return {
        "renderer": "midi snd 2",
        "preset": preset.name,
        "source": str(source_path),
        "output_path": str(output_path),
        "original_midi_note_count": len(normalized),
        "simplified_note_count": len(arranged),
        "removed_note_count": len(removed),
        "removed_reasons": dict(removed_reasons),
        "role_classification_summary": dict(role_counts),
        "arranged_role_summary": dict(arranged_role_counts),
        "detected_melody_note_count": len(melody_ids),
        "detected_melody_note_ids_preview": melody_ids[:80],
        "max_polyphony_before": _polyphony(normalized),
        "max_polyphony_after": _polyphony(arranged),
        "average_note_duration_before": _avg_duration(normalized),
        "average_note_duration_after": _avg_duration(arranged),
        "velocity_distribution_before": _velocity_stats(normalized),
        "velocity_distribution_after": _velocity_stats(arranged),
        "detected_sustain_pedal_usage": metadata.get("sustain_pedal_intervals", 0),
        "estimated_mud_risk_score_before": _mud_risk(normalized),
        "estimated_mud_risk_score_after": _mud_risk([
            NormalizedMidiNote(
                id=note.source_id,
                pitch=note.pitch,
                pitch_class=note.pitch % 12,
                octave=note.pitch // 12 - 1,
                start=note.start,
                duration=note.duration,
                velocity=note.velocity,
                channel=-1,
                track=note.track,
                program=0,
                instrument_name="arranged",
                is_drum=False,
                measure=0,
                beat=0.0,
                beat_in_measure=0.0,
                tempo_bpm=120.0,
                sustain_active=False,
                role=note.role,
            )
            for note in arranged
        ]),
        "final_internal_layer_assignments": dict(layer_counts),
        "tempo_map": metadata.get("tempo_map", []),
        "track_count": metadata.get("track_count", 0),
    }


def render_midi_lullaby_audio(
    midi_data: object,
    source_path: Path,
    output_dir: Path,
    loop_length: float,
    sharpness: float = 1.0,
    tempo: float = 1.0,
    melody_only: bool = False,
    preset_name: str = DEFAULT_PRESET,
    write_audio: bool = True,
) -> LullabyRenderResult:
    """Render a MIDI file through the role-aware lullaby arrangement pipeline."""

    try:
        import numpy as np
    except ImportError as exc:
        raise RuntimeError("numpy is required for midi snd 2 rendering.") from exc

    preset = PRESETS.get(preset_name, PRESETS[DEFAULT_PRESET])
    normalized, metadata = normalize_midi(midi_data)
    if not normalized:
        raise ValueError("No playable MIDI notes found for midi snd 2.")
    detect_roles(normalized)
    seed = abs(hash((str(source_path), preset.name, round(sharpness * 100), melody_only))) % (2**32)
    arranged, removed = arrange_lullaby(normalized, preset, melody_only, seed)
    if not arranged:
        raise ValueError("No notes survived the midi snd 2 arrangement pass.")

    output_dir.mkdir(parents=True, exist_ok=True)
    safe_preset = preset_name.replace("_", "-")
    sharpness_pct = round(max(0.0, min(2.0, sharpness)) * 100)
    tempo_pct = round(max(0.1, tempo) * 100)
    mode_suffix = "melody-only" if melody_only else "full"
    output_path = output_dir / f"{source_path.stem}-synth-midi-snd2-{safe_preset}-{mode_suffix}-sh{sharpness_pct}-t{tempo_pct}.wav"
    report_path = output_dir / f"{source_path.stem}-midi-snd2-{safe_preset}-{mode_suffix}-report.json"

    layer_counts: Counter = Counter()
    duration = max(loop_length / max(0.1, tempo), max(note.start + note.duration for note in arranged) + 2.0)
    if write_audio:
        scaled = [
            ArrangedNote(
                source_id=note.source_id,
                pitch=note.pitch,
                start=note.start / max(0.1, tempo),
                duration=note.duration / max(0.1, tempo),
                velocity=note.velocity,
                role=note.role,
                track=note.track,
                layer_hint=note.layer_hint,
                pan=note.pan,
            )
            for note in arranged
        ]
        dry, send, layer_counts = _render_layers(np, scaled, duration, preset)
        mix = _apply_mix_processing(np, dry, send, preset)
        samples = np.ascontiguousarray(mix * 32767, dtype=np.int16)
        with wave.open(str(output_path), "wb") as wav_file:
            wav_file.setnchannels(2)
            wav_file.setsampwidth(2)
            wav_file.setframerate(SAMPLE_RATE)
            wav_file.writeframes(samples.tobytes())
        duration = len(mix) / SAMPLE_RATE
    else:
        for note in arranged:
            if note.role == "melody":
                layer_counts.update(["melody:attack", "melody:body"])
            elif note.role == "bass":
                layer_counts.update(["bass:bass_body"])
            elif note.role == "sustained_pad":
                layer_counts.update(["sustained_pad:pad_body"])
            elif note.role == "harmony":
                layer_counts.update(["harmony:body"])
            else:
                layer_counts.update(["accompaniment:pluck_body", "accompaniment:body"])

    report = _build_report(source_path, preset, metadata, normalized, arranged, removed, layer_counts, output_path)
    report["preset_details"] = asdict(preset)
    try:
        report_path.write_text(json.dumps(report, indent=2))
    except OSError:
        pass

    return LullabyRenderResult(output_path=output_path, report_path=report_path, duration=duration, report=report)
