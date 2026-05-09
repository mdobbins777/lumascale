"""Generate small MIDI fixtures for checking LumaScale renderers.

Run:
    python midi_test_fixtures.py
"""

from __future__ import annotations

from pathlib import Path


FIXTURE_DIR = Path(__file__).resolve().parent / "midi" / "test_fixtures"


def add_notes(instrument: object, pitches: list[int], start: float, duration: float, velocity: int = 84) -> None:
    import pretty_midi

    for pitch in pitches:
        instrument.notes.append(
            pretty_midi.Note(
                velocity=velocity,
                pitch=pitch,
                start=start,
                end=start + duration,
            )
        )


def write_simple_melody(path: Path) -> None:
    import pretty_midi

    midi = pretty_midi.PrettyMIDI(initial_tempo=88)
    melody = pretty_midi.Instrument(program=0, name="melody")
    for index, pitch in enumerate([60, 60, 67, 67, 69, 69, 67, 65, 65, 64, 64, 62, 62, 60]):
        add_notes(melody, [pitch], index * 0.55, 0.42, 86 if index in {0, 4, 7} else 76)
    midi.instruments.append(melody)
    midi.write(str(path))


def write_piano_chords(path: Path) -> None:
    import pretty_midi

    midi = pretty_midi.PrettyMIDI(initial_tempo=76)
    right = pretty_midi.Instrument(program=0, name="right hand melody")
    left = pretty_midi.Instrument(program=0, name="left hand chords")
    melody = [64, 67, 69, 71, 72, 71, 69, 67]
    chords = [[48, 55, 60, 64], [43, 55, 59, 62], [45, 52, 57, 60], [41, 53, 57, 60]]
    for index, pitch in enumerate(melody):
        add_notes(right, [pitch], index * 0.6, 0.50, 86)
    for index in range(8):
        add_notes(left, chords[index % len(chords)], index * 0.6, 0.56, 66)
    midi.instruments.extend([right, left])
    midi.write(str(path))


def write_dense_pop(path: Path) -> None:
    import pretty_midi

    midi = pretty_midi.PrettyMIDI(initial_tempo=112)
    lead = pretty_midi.Instrument(program=80, name="lead synth melody")
    keys = pretty_midi.Instrument(program=4, name="busy keys")
    bass = pretty_midi.Instrument(program=33, name="bass")
    drums = pretty_midi.Instrument(program=0, is_drum=True, name="drums")
    for index, pitch in enumerate([72, 74, 76, 79, 76, 74, 72, 71] * 2):
        add_notes(lead, [pitch], index * 0.28, 0.24, 92)
    for index in range(32):
        root = [48, 45, 41, 43][(index // 8) % 4]
        add_notes(keys, [root + 12, root + 16, root + 19, root + 24], index * 0.14, 0.18, 62)
        if index % 4 == 0:
            add_notes(bass, [root], index * 0.14, 0.34, 72)
        add_notes(drums, [36 if index % 4 == 0 else 42], index * 0.14, 0.05, 70)
    midi.instruments.extend([lead, keys, bass, drums])
    midi.write(str(path))


def write_classical_arpeggio(path: Path) -> None:
    import pretty_midi

    midi = pretty_midi.PrettyMIDI(initial_tempo=92)
    melody = pretty_midi.Instrument(program=40, name="violin melody")
    arp = pretty_midi.Instrument(program=0, name="arpeggio accompaniment")
    for index, pitch in enumerate([76, 74, 72, 71, 69, 67, 69, 72]):
        add_notes(melody, [pitch], index * 0.5, 0.42, 82)
    pattern = [48, 55, 60, 64, 60, 55]
    for index in range(48):
        add_notes(arp, [pattern[index % len(pattern)]], index * 0.083, 0.10, 54)
    midi.instruments.extend([melody, arp])
    midi.write(str(path))


def write_melody_with_accompaniment(path: Path) -> None:
    import pretty_midi

    midi = pretty_midi.PrettyMIDI(initial_tempo=84)
    melody = pretty_midi.Instrument(program=73, name="flute melody")
    guitar = pretty_midi.Instrument(program=24, name="guitar accompaniment")
    bass = pretty_midi.Instrument(program=32, name="soft bass")
    for index, pitch in enumerate([67, 69, 71, 72, 74, 72, 71, 69, 67]):
        add_notes(melody, [pitch], index * 0.48, 0.42, 84)
    for index in range(18):
        root = [48, 45, 50][(index // 6) % 3]
        add_notes(guitar, [root + 12, root + 19], index * 0.24, 0.18, 56)
        if index % 2 == 0:
            add_notes(bass, [root], index * 0.24, 0.30, 54)
    midi.instruments.extend([melody, guitar, bass])
    midi.write(str(path))


def write_sustain_and_bad_metadata(path: Path) -> None:
    import pretty_midi

    midi = pretty_midi.PrettyMIDI(initial_tempo=72)
    track = pretty_midi.Instrument(program=0, name="")
    track.control_changes.append(pretty_midi.ControlChange(number=64, value=127, time=0.0))
    track.control_changes.append(pretty_midi.ControlChange(number=64, value=0, time=3.0))
    for index in range(8):
        add_notes(track, [52, 55, 59, 64], index * 0.42, 1.2, 74)
    midi.instruments.append(track)
    midi.write(str(path))


def main() -> int:
    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    writers = {
        "simple_melody.mid": write_simple_melody,
        "piano_chord_song.mid": write_piano_chords,
        "dense_pop_with_drums.mid": write_dense_pop,
        "classical_arpeggio.mid": write_classical_arpeggio,
        "melody_with_accompaniment.mid": write_melody_with_accompaniment,
        "sustain_bad_metadata.mid": write_sustain_and_bad_metadata,
    }
    for filename, writer in writers.items():
        path = FIXTURE_DIR / filename
        writer(path)
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
