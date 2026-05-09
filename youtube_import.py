"""YouTube -> stems -> MIDI -> review queue pipeline for LumaScale."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Callable

from midi_analysis import analyze_midi_candidate, write_candidate_report
from midi_cleaning import clean_lullaby_midi, create_combined_melody
from midi_conversion import BasicPitchError, run_basic_pitch
from review_queue import PENDING_DIR, ensure_review_dirs
from stem_separation import DemucsError, run_demucs


ProgressCallback = Callable[[str], None]


def safe_song_name(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9._ -]+", "", value).strip().lower()
    value = re.sub(r"[\s_-]+", "-", value)
    return value[:72] or "youtube-import"


def unique_import_dir(title: str) -> Path:
    ensure_review_dirs()
    base = PENDING_DIR / safe_song_name(title)
    if not base.exists():
        return base
    for index in range(2, 1000):
        candidate = PENDING_DIR / f"{base.name}-{index}"
        if not candidate.exists():
            return candidate
    raise RuntimeError("Could not create a unique pending import folder.")


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2))


class PipelineLogger:
    def __init__(self, path: Path, progress: ProgressCallback | None = None) -> None:
        self.path = path
        self.progress = progress
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def __call__(self, message: str) -> None:
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        with self.path.open("a") as handle:
            handle.write(f"[{timestamp}] {message}\n")
        if self.progress is not None:
            self.progress(message)


def run_command(command: list[str], log: PipelineLogger, label: str) -> subprocess.CompletedProcess[str]:
    log(label)
    completed = subprocess.run(command, capture_output=True, text=True)
    if completed.stdout:
        log(completed.stdout.strip())
    if completed.stderr:
        log(completed.stderr.strip())
    return completed


def download_youtube_audio(video_url: str, source_dir: Path, metadata: dict[str, object], log: PipelineLogger) -> Path:
    """Download source audio with yt-dlp.

    The user is responsible for rights and permissions for any source processed.
    """

    source_dir.mkdir(parents=True, exist_ok=True)
    output_template = source_dir / "source_audio.%(ext)s"
    metadata_path = source_dir / "youtube_metadata.json"
    command = [
        "yt-dlp",
        "--no-playlist",
        "--extract-audio",
        "--audio-format",
        "mp3",
        "--audio-quality",
        "0",
        "--write-info-json",
        "--output",
        str(output_template),
        video_url,
    ]
    completed = run_command(command, log, "Downloading audio")
    if completed.returncode != 0:
        write_json(metadata_path, metadata)
        raise RuntimeError("yt-dlp failed. Check the URL, network connection, and yt-dlp install.")

    mp3_path = source_dir / "source_audio.mp3"
    if not mp3_path.exists():
        matches = sorted(source_dir.glob("source_audio.*"))
        audio_matches = [path for path in matches if path.suffix.lower() not in {".json", ".part"}]
        if not audio_matches:
            raise RuntimeError("yt-dlp finished but no source audio was created.")
        audio_matches[0].rename(mp3_path)

    info_matches = sorted(source_dir.glob("source_audio.info.json"))
    if info_matches:
        try:
            info_data = json.loads(info_matches[0].read_text())
            metadata.update(
                {
                    "title": metadata.get("title") or info_data.get("title", ""),
                    "channel_title": metadata.get("channel_title") or info_data.get("channel", ""),
                    "video_url": metadata.get("video_url") or info_data.get("webpage_url", video_url),
                    "webpage_url": info_data.get("webpage_url", video_url),
                    "duration": metadata.get("duration") or info_data.get("duration_string", ""),
                }
            )
        except (OSError, json.JSONDecodeError):
            pass
    write_json(metadata_path, metadata)
    return mp3_path


def convert_to_wav(source_audio: Path, output_wav: Path, log: PipelineLogger) -> Path:
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    command = [
        "ffmpeg",
        "-y",
        "-i",
        str(source_audio),
        "-ac",
        "2",
        "-ar",
        "44100",
        str(output_wav),
    ]
    completed = run_command(command, log, "Converting to WAV")
    if completed.returncode != 0 or not output_wav.exists():
        raise RuntimeError("ffmpeg failed. Install ffmpeg and make sure it is available on PATH.")
    return output_wav


def process_pending_import(
    import_dir: Path,
    include_bass: bool = False,
    use_stems: bool = True,
    progress: ProgressCallback | None = None,
) -> dict[str, object]:
    """Process an import folder that already has source/source_audio.wav."""

    import_dir = Path(import_dir)
    source_dir = import_dir / "source"
    stems_dir = import_dir / "stems"
    midi_dir = import_dir / "midi_candidates"
    reports_dir = import_dir / "reports"
    log = PipelineLogger(reports_dir / "pipeline.log", progress)
    metadata_path = source_dir / "youtube_metadata.json"
    metadata = {}
    if metadata_path.exists():
        try:
            metadata = json.loads(metadata_path.read_text())
        except json.JSONDecodeError:
            metadata = {}

    source_wav = source_dir / "source_audio.wav"
    if not source_wav.exists():
        raise RuntimeError(f"Pending import is missing {source_wav}")

    stems: dict[str, Path] = {}
    fallback_to_full_audio = False
    if use_stems:
        try:
            log("Separating stems")
            stems = run_demucs(source_wav, stems_dir)
        except DemucsError as exc:
            log(f"Demucs failed, fallback available: {exc}")
            fallback_to_full_audio = True
            stems = {"full_audio": source_wav}
    else:
        log("Skipping stems (full song mode)")
        stems = {"full_audio": source_wav}

    stem_plan = ["vocals", "other"]
    if include_bass:
        stem_plan.append("bass")
    if fallback_to_full_audio or not use_stems:
        stem_plan = ["full_audio"]

    candidate_paths: list[tuple[Path, str]] = []
    for stem_name in stem_plan:
        input_wav = stems.get(stem_name)
        if input_wav is None or not input_wav.exists():
            continue
        try:
            log(f"Converting {stem_name} to MIDI")
            raw_midi = run_basic_pitch(input_wav, midi_dir, f"{stem_name}.mid")
            candidate_paths.append((raw_midi, stem_name))
            log(f"Cleaning {stem_name} MIDI")
            clean_midi = midi_dir / f"{stem_name}_lullaby_clean.mid"
            clean_lullaby_midi(raw_midi, clean_midi)
            candidate_paths.append((clean_midi, stem_name))
        except (BasicPitchError, RuntimeError, ValueError) as exc:
            log(f"Basic Pitch failed for {stem_name}: {exc}")
            continue

    clean_candidates = [path for path, _ in candidate_paths if "lullaby_clean" in path.stem]
    combined = create_combined_melody(clean_candidates, midi_dir / "combined_melody.mid")
    if combined is not None:
        candidate_paths.append((combined, "combined"))

    reports: list[dict[str, object]] = []
    log("Analyzing candidates")
    for midi_path, stem_name in candidate_paths:
        try:
            report = analyze_midi_candidate(midi_path, stem_name)
            reports.append(report)
            report_name = midi_path.stem.replace("_lullaby_clean", "") + "_report.json"
            write_candidate_report(report, reports_dir / report_name)
        except (RuntimeError, ValueError, OSError) as exc:
            log(f"Could not analyze {midi_path.name}: {exc}")

    reports.sort(key=lambda item: float(item.get("lullaby_suitability_score", 0)), reverse=True)
    status = "Ready for review" if reports else "No good candidate found"
    summary = {
        "status": status,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "import_dir": str(import_dir),
        "youtube_metadata": metadata,
        "fallback_to_full_audio": fallback_to_full_audio,
        "include_bass": include_bass,
        "use_stems": use_stems,
        "candidates": reports,
    }
    write_json(reports_dir / "import_summary.json", summary)
    log(status)
    return summary


def import_youtube_to_review(
    video_url: str,
    metadata: dict[str, object] | None = None,
    include_bass: bool = False,
    use_stems: bool = True,
    progress: ProgressCallback | None = None,
) -> dict[str, object]:
    """Download, separate, convert, clean, analyze, and leave import pending."""

    metadata = dict(metadata or {})
    metadata.setdefault("video_url", video_url)
    title = str(metadata.get("title") or metadata.get("video_id") or "youtube-import")
    import_dir = unique_import_dir(title)
    source_dir = import_dir / "source"
    reports_dir = import_dir / "reports"
    log = PipelineLogger(reports_dir / "pipeline.log", progress)
    import_dir.mkdir(parents=True, exist_ok=True)

    write_json(source_dir / "youtube_metadata.json", metadata)
    try:
        log("Downloading audio")
        source_audio = download_youtube_audio(video_url, source_dir, metadata, log)
        log("Converting to WAV")
        convert_to_wav(source_audio, source_dir / "source_audio.wav", log)
        return process_pending_import(
            import_dir,
            include_bass=include_bass,
            use_stems=use_stems,
            progress=progress,
        )
    except Exception as exc:
        summary = {
            "status": "Failed, fallback available" if (source_dir / "source_audio.wav").exists() else "Failed",
            "error": str(exc),
            "import_dir": str(import_dir),
            "youtube_metadata": metadata,
            "use_stems": use_stems,
            "candidates": [],
        }
        write_json(reports_dir / "import_summary.json", summary)
        log(f"Failed: {exc}")
        return summary
