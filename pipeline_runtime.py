"""Runtime discovery for the LumaScale audio pipeline environment."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent
PIPELINE_VENV_NAMES = (".venv-pipeline", ".venv312", ".venv311")


def venv_bin_dir(venv_path: Path) -> Path:
    return venv_path / ("Scripts" if os.name == "nt" else "bin")


def configured_pipeline_venv() -> Path | None:
    value = os.getenv("LUMASCALE_PIPELINE_VENV", "").strip()
    if not value:
        return None
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = ROOT_DIR / path
    return path


def pipeline_venv() -> Path | None:
    candidates = []
    configured = configured_pipeline_venv()
    if configured is not None:
        candidates.append(configured)
    candidates.extend(ROOT_DIR / name for name in PIPELINE_VENV_NAMES)
    for candidate in candidates:
        python_path = venv_bin_dir(candidate) / ("python.exe" if os.name == "nt" else "python")
        if python_path.exists():
            return candidate
    return None


def pipeline_python() -> str:
    configured = os.getenv("LUMASCALE_PIPELINE_PYTHON", "").strip()
    if configured:
        return configured
    venv = pipeline_venv()
    if venv is not None:
        return str(venv_bin_dir(venv) / ("python.exe" if os.name == "nt" else "python"))
    return sys.executable


def pipeline_executable(name: str) -> str | None:
    configured = os.getenv(f"LUMASCALE_{name.upper().replace('-', '_')}", "").strip()
    if configured:
        return configured
    venv = pipeline_venv()
    executable_name = f"{name}.exe" if os.name == "nt" else name
    if venv is not None:
        candidate = venv_bin_dir(venv) / executable_name
        if candidate.exists():
            return str(candidate)
    return shutil.which(name)

