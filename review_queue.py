"""Pending review queue for YouTube-derived MIDI imports."""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent
IMPORTS_DIR = ROOT_DIR / "imports"
PENDING_DIR = IMPORTS_DIR / "pending"
APPROVED_IMPORTS_DIR = IMPORTS_DIR / "approved"
REJECTED_IMPORTS_DIR = IMPORTS_DIR / "rejected"
LIBRARY_DIR = ROOT_DIR / "library"
LIBRARY_MIDI_DIR = LIBRARY_DIR / "midi"
LIBRARY_INDEX = LIBRARY_DIR / "index.json"


def ensure_review_dirs() -> None:
    for path in (PENDING_DIR, APPROVED_IMPORTS_DIR, REJECTED_IMPORTS_DIR, LIBRARY_MIDI_DIR):
        path.mkdir(parents=True, exist_ok=True)


def atomic_write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(path.suffix + ".tmp")
    temp_path.write_text(json.dumps(data, indent=2))
    temp_path.replace(path)


def load_json(path: Path, default: object) -> object:
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return default


def list_pending_imports() -> list[dict[str, object]]:
    ensure_review_dirs()
    imports: list[dict[str, object]] = []
    for import_dir in sorted(PENDING_DIR.iterdir(), key=lambda path: path.stat().st_mtime, reverse=True):
        if not import_dir.is_dir():
            continue
        summary = load_import_summary(import_dir)
        imports.append({"import_dir": str(import_dir), "summary": summary})
    return imports


def load_import_summary(import_dir: Path) -> dict[str, object]:
    summary_path = Path(import_dir) / "reports" / "import_summary.json"
    summary = load_json(summary_path, {})
    if isinstance(summary, dict):
        summary.setdefault("import_dir", str(import_dir))
        summary.setdefault("candidates", [])
        return summary
    return {"import_dir": str(import_dir), "candidates": []}


def _unique_destination(path: Path) -> Path:
    if not path.exists():
        return path
    stem = path.stem
    suffix = path.suffix
    for index in range(2, 1000):
        candidate = path.with_name(f"{stem}-{index}{suffix}")
        if not candidate.exists():
            return candidate
    raise RuntimeError(f"Could not create unique destination for {path.name}")


def _move_import(import_dir: Path, destination_parent: Path) -> Path:
    destination_parent.mkdir(parents=True, exist_ok=True)
    destination = _unique_destination(destination_parent / import_dir.name)
    shutil.move(str(import_dir), destination)
    return destination


def approve_candidate(
    import_dir: Path,
    candidate_path: Path,
    add_to_active_playlist: bool = False,
) -> dict[str, object]:
    """Copy one approved candidate to library/midi and archive the import."""

    ensure_review_dirs()
    import_dir = Path(import_dir)
    candidate_path = Path(candidate_path)
    if not candidate_path.exists():
        raise FileNotFoundError(f"Candidate MIDI not found: {candidate_path}")

    summary = load_import_summary(import_dir)
    metadata = summary.get("youtube_metadata", {}) if isinstance(summary, dict) else {}
    reports = summary.get("candidates", []) if isinstance(summary, dict) else []
    report = next(
        (
            item
            for item in reports
            if Path(str(item.get("candidate_path", ""))).resolve() == candidate_path.resolve()
        ),
        {},
    )

    approved_midi = _unique_destination(LIBRARY_MIDI_DIR / candidate_path.name)
    shutil.copy2(candidate_path, approved_midi)

    index = load_json(LIBRARY_INDEX, {"tracks": []})
    if not isinstance(index, dict):
        index = {"tracks": []}
    tracks = index.setdefault("tracks", [])
    if not isinstance(tracks, list):
        index["tracks"] = []
        tracks = index["tracks"]

    track_metadata = {
        "title": metadata.get("title") or candidate_path.stem,
        "source_url": metadata.get("video_url") or metadata.get("webpage_url") or "",
        "source_type": "youtube",
        "source_channel": metadata.get("channel_title") or metadata.get("channelTitle") or "",
        "stem_used": report.get("stem_used", ""),
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "quality_score": report.get("lullaby_suitability_score", 0),
        "note_color_mapping_version": "chromatic-12-v1",
        "approved_candidate_filename": candidate_path.name,
        "library_midi_path": str(approved_midi),
        "add_to_active_playlist_requested": add_to_active_playlist,
    }
    tracks.append(track_metadata)
    atomic_write_json(LIBRARY_INDEX, index)

    approved_import_dir = _move_import(import_dir, APPROVED_IMPORTS_DIR)
    track_metadata["approved_import_dir"] = str(approved_import_dir)
    return track_metadata


def reject_candidate(import_dir: Path, candidate_path: Path) -> dict[str, object]:
    """Mark one candidate as rejected while keeping files for inspection."""

    import_dir = Path(import_dir)
    candidate_path = Path(candidate_path)
    summary = load_import_summary(import_dir)
    candidates = summary.get("candidates", [])
    if isinstance(candidates, list):
        for candidate in candidates:
            if Path(str(candidate.get("candidate_path", ""))).resolve() == candidate_path.resolve():
                candidate["rejected"] = True
                candidate.setdefault("warnings", [])
                if isinstance(candidate["warnings"], list) and "rejected" not in candidate["warnings"]:
                    candidate["warnings"].append("rejected")
    atomic_write_json(import_dir / "reports" / "import_summary.json", summary)
    return summary


def reject_import(import_dir: Path) -> Path:
    """Move a pending import to rejected without deleting source files."""

    ensure_review_dirs()
    return _move_import(Path(import_dir), REJECTED_IMPORTS_DIR)
