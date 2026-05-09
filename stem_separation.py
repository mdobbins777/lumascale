"""Demucs stem separation wrapper for LumaScale imports."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from pipeline_runtime import pipeline_executable, pipeline_python


STEM_NAMES = ("vocals", "drums", "bass", "other")


class DemucsError(RuntimeError):
    pass


def run_demucs(input_wav: Path, output_dir: Path) -> dict[str, Path]:
    """Run Demucs and normalize stems into vocals/drums/bass/other WAV files."""

    input_wav = Path(input_wav)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    if not input_wav.exists():
        raise DemucsError(f"Input WAV not found: {input_wav}")

    with tempfile.TemporaryDirectory(prefix="lumascale_demucs_") as temp_name:
        temp_dir = Path(temp_name)
        demucs_executable = pipeline_executable("demucs")
        if demucs_executable:
            command = [demucs_executable, "--out", str(temp_dir), str(input_wav)]
        else:
            command = [pipeline_python(), "-m", "demucs", "--out", str(temp_dir), str(input_wav)]
        completed = subprocess.run(command, capture_output=True, text=True)
        if completed.returncode != 0:
            message = completed.stderr.strip() or completed.stdout.strip()
            raise DemucsError(message or "Demucs stem separation failed.")

        stems: dict[str, Path] = {}
        for stem_name in STEM_NAMES:
            matches = list(temp_dir.rglob(f"{stem_name}.wav"))
            if not matches:
                raise DemucsError(f"Demucs did not create {stem_name}.wav")
            destination = output_dir / f"{stem_name}.wav"
            shutil.copy2(matches[0], destination)
            stems[stem_name] = destination
        return stems
