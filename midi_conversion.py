"""Audio-to-MIDI conversion helpers for LumaScale imports."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
from pathlib import Path

from pipeline_runtime import pipeline_executable, pipeline_python


class BasicPitchError(RuntimeError):
    pass


def basic_pitch_model_args() -> list[str]:
    serialization = os.getenv("LUMASCALE_BASIC_PITCH_MODEL_SERIALIZATION", "").strip()
    if not serialization and platform.system() == "Darwin":
        serialization = "coreml"
    if serialization:
        return ["--model-serialization", serialization]
    return []


def run_basic_pitch(input_wav: Path, output_midi_dir: Path, output_name: str | None = None) -> Path:
    """Run Basic Pitch against a WAV file and return the generated MIDI path."""

    input_wav = Path(input_wav)
    output_midi_dir = Path(output_midi_dir)
    output_midi_dir.mkdir(parents=True, exist_ok=True)
    if not input_wav.exists():
        raise BasicPitchError(f"Input WAV not found: {input_wav}")

    before = {path.resolve() for path in output_midi_dir.glob("*.mid")}
    executable = pipeline_executable("basic-pitch")
    if executable:
        command = [executable, *basic_pitch_model_args(), "--save-midi", str(output_midi_dir), str(input_wav)]
    else:
        command = [
            pipeline_python(),
            "-m",
            "basic_pitch.predict",
            *basic_pitch_model_args(),
            "--save-midi",
            str(output_midi_dir),
            str(input_wav),
        ]

    completed = subprocess.run(command, capture_output=True, text=True)
    if completed.returncode != 0:
        message = completed.stderr.strip() or completed.stdout.strip()
        raise BasicPitchError(message or "Basic Pitch MIDI conversion failed.")

    generated = [
        path
        for path in output_midi_dir.glob("*.mid")
        if path.resolve() not in before
    ]
    if not generated:
        generated = sorted(output_midi_dir.glob("*.mid"), key=lambda path: path.stat().st_mtime, reverse=True)
    if not generated:
        raise BasicPitchError("Basic Pitch finished but no MIDI file was created.")

    midi_path = generated[0]
    if output_name:
        destination = output_midi_dir / output_name
        if midi_path.resolve() != destination.resolve():
            shutil.move(str(midi_path), destination)
        midi_path = destination
    return midi_path
