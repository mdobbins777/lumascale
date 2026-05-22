"""
LumaScale Phase 1

A calm, local pygame visual prototype that teaches a simple musical
visual language:

    note position -> fixed screen zone
    note name     -> fixed color
    octave        -> brightness

No streaming, smart lights, or hardware are used in this phase.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import time
import wave
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import pygame

from led_adapters import LEDFrame, LEDZone, create_led_adapter


WINDOW_SIZE = (1200, 500)
FPS = 60
DEMO_NOTE_SECONDS = 0.65
DEMO_REST_SECONDS = 1.25
VISUAL_EVENT_BUCKET_SECONDS = 1.0 / FPS
AUDIO_SAMPLE_RATE = 22050
AUDIO_VOLUME = 0.28
AUDIO_FADE_SECONDS = 0.025
KEYBOARD_TONE_SECONDS = 0.55
APP_TONE_SECONDS = 0.22
APP_TONE_RELEASE_SECONDS = 0.045
APP_TONE_HARMONIC = 0.34
APP_TONE_VOLUME = 0.13
AUDIO_CACHE_DIR = Path(__file__).resolve().parent / ".lumascale_audio"
PLAYLIST_BAR_HEIGHT = 36
PLAYLISTS_FILE = Path(__file__).resolve().parent / ".lumascale_playlists.json"
VISUAL_MAP_DIR = Path(__file__).resolve().parent / "library" / "visual_maps"
VISUAL_MAP_VERSION = "chromatic-12-v3-balanced-60fps"
SIDEBAR_OPEN_WIDTH = 320
SIDEBAR_CLOSED_WIDTH = 44
APP_TONE_OCTAVES = range(2, 7)
AUDIO_MODES = ("midi", "score")
NATIVE_AUDIO_MODES: tuple[str, ...] = ()
AUDIO_MODE_LABELS = {
    "midi": "midi snd",
    "score": "score snd",
}
AUDIO_MODE_BUTTON_LABELS = {
    "midi": "MIDI SND",
    "score": "SCORE SND",
}
MUSESCORE_APP_PATH = Path("/Applications/MuseScore 4.app/Contents/MacOS/mscore")
BASS_MIN = 0.50
BASS_MAX = 2.50
VISUAL_MODES = ("bars", "rings", "spiral_ring", "spiral", "leds", "led2")
RING_OCTAVES = (2, 3, 4, 5, 6)
# Target hardware preview layout: the two innermost rings are BPM-only, and
# every note ring is divisible by 12 so chromatic note regions are even.
LED_NOTE_ROWS_PER_OCTAVE = 3
LED_NOTE_RING_COUNTS = tuple(12 * index for index in range(1, len(RING_OCTAVES) * LED_NOTE_ROWS_PER_OCTAVE + 1))
LED_RING_COUNTS = (1, 8, *LED_NOTE_RING_COUNTS)
LED_BPM_RING_INDICES = (0, 1)
LED_NOTE_RING_INDICES = tuple(range(2, len(LED_RING_COUNTS)))
LED_TOTAL_COUNT = sum(LED_RING_COUNTS)
LED2_TOTAL_COUNT = 1 + 12 * len(RING_OCTAVES)
BRIGHTNESS_MIN = 0.60
BRIGHTNESS_MAX = 2.75
SENSITIVITY_MIN = 0.45
SENSITIVITY_MAX = 1.80
SHARPNESS_MIN = 0.40
SHARPNESS_MAX = 1.80
TEMPO_MIN = 0.50
TEMPO_MAX = 1.50
PULSE_ATTACK_SPEED = 38.0
PULSE_RELEASE_SPEED = 16.0
PULSE_DECAY_SPEED = 15.0
SUSTAIN_DECAY_SPEED = 3.2
SUSTAIN_SMOOTH_SPEED = 9.0

# This is the main LumaScale mapping. Change notes, colors, positions, MIDI
# pitch classes, labels, or keyboard preview keys here and the rest of the app
# follows. Accidentals use one zone with both sharp and flat enharmonic labels.
NOTE_MAP = {
    "C": {
        "position": 0,
        "color": (255, 72, 84),
        "pitch_class": 0,
        "key": "a",
        "labels": ("C",),
    },
    "C_SHARP": {
        "position": 1,
        "color": (255, 106, 70),
        "pitch_class": 1,
        "key": "w",
        "labels": ("C#", "Db"),
    },
    "D": {
        "position": 2,
        "color": (255, 142, 58),
        "pitch_class": 2,
        "key": "s",
        "labels": ("D",),
    },
    "D_SHARP": {
        "position": 3,
        "color": (255, 184, 72),
        "pitch_class": 3,
        "key": "e",
        "labels": ("D#", "Eb"),
    },
    "E": {
        "position": 4,
        "color": (255, 220, 88),
        "pitch_class": 4,
        "key": "d",
        "labels": ("E",),
    },
    "F": {
        "position": 5,
        "color": (88, 214, 141),
        "pitch_class": 5,
        "key": "f",
        "labels": ("F",),
    },
    "F_SHARP": {
        "position": 6,
        "color": (78, 212, 183),
        "pitch_class": 6,
        "key": "t",
        "labels": ("F#", "Gb"),
    },
    "G": {
        "position": 7,
        "color": (84, 211, 224),
        "pitch_class": 7,
        "key": "g",
        "labels": ("G",),
    },
    "G_SHARP": {
        "position": 8,
        "color": (82, 184, 240),
        "pitch_class": 8,
        "key": "y",
        "labels": ("G#", "Ab"),
    },
    "A": {
        "position": 9,
        "color": (96, 151, 255),
        "pitch_class": 9,
        "key": "h",
        "labels": ("A",),
    },
    "A_SHARP": {
        "position": 10,
        "color": (136, 129, 255),
        "pitch_class": 10,
        "key": "u",
        "labels": ("A#", "Bb"),
    },
    "B": {
        "position": 11,
        "color": (180, 112, 255),
        "pitch_class": 11,
        "key": "j",
        "labels": ("B",),
    },
}

NOTE_ORDER = sorted(NOTE_MAP, key=lambda note: NOTE_MAP[note]["position"])
NATURAL_NOTE_NAMES = tuple(note for note in NOTE_ORDER if len(NOTE_MAP[note]["labels"]) == 1)
ACCIDENTAL_NOTE_NAMES = tuple(note for note in NOTE_ORDER if len(NOTE_MAP[note]["labels"]) > 1)
PITCH_CLASS_TO_NOTE = {
    details["pitch_class"]: note for note, details in NOTE_MAP.items()
}
KEY_TO_NOTE = {details["key"]: note for note, details in NOTE_MAP.items()}
NOTE_TO_KEY_CODE = {
    note: ord(details["key"]) for note, details in NOTE_MAP.items()
}

TWINKLE_SEQUENCE = (
    "C C G G A A G "
    "F F E E D D C "
    "G G F F E E D "
    "G G F F E E D "
    "C C G G A A G "
    "F F E E D D C"
).split()

BACKGROUND = (8, 10, 16)
NIGHT_BACKGROUND = (4, 6, 10)
DIVIDER_COLOR = (29, 33, 43)
LABEL_COLOR = (204, 207, 216)

LABEL_STROKES = {
    "A": (((1, 4), (2, 0)), ((2, 0), (3, 4)), ((1.4, 2.4), (2.6, 2.4))),
    "B": (
        ((1, 0), (1, 4)),
        ((1, 0), (2.45, 0)),
        ((2.45, 0), (3, 0.6)),
        ((3, 0.6), (3, 1.55)),
        ((3, 1.55), (2.45, 2)),
        ((1, 2), (2.45, 2)),
        ((2.45, 2), (3, 2.45)),
        ((3, 2.45), (3, 3.4)),
        ((3, 3.4), (2.45, 4)),
        ((2.45, 4), (1, 4)),
    ),
    "C": (((3, 0.35), (2.35, 0)), ((2.35, 0), (1.15, 0)), ((1.15, 0), (0.5, 0.75)), ((0.5, 0.75), (0.5, 3.25)), ((0.5, 3.25), (1.15, 4)), ((1.15, 4), (2.35, 4)), ((2.35, 4), (3, 3.65))),
    "D": (((1, 0), (1, 4)), ((1, 0), (2.25, 0)), ((2.25, 0), (3, 0.75)), ((3, 0.75), (3, 3.25)), ((3, 3.25), (2.25, 4)), ((2.25, 4), (1, 4))),
    "E": (((1, 0), (1, 4)), ((1, 0), (3, 0)), ((1, 2), (2.75, 2)), ((1, 4), (3, 4))),
    "F": (((1, 0), (1, 4)), ((1, 0), (3, 0)), ((1, 2), (2.65, 2))),
    "G": (((3, 0.45), (2.35, 0)), ((2.35, 0), (1.15, 0)), ((1.15, 0), (0.5, 0.75)), ((0.5, 0.75), (0.5, 3.25)), ((0.5, 3.25), (1.15, 4)), ((1.15, 4), (2.5, 4)), ((2.5, 4), (3, 3.5)), ((3, 3.5), (3, 2.35)), ((3, 2.35), (2.1, 2.35))),
    "#": (((0.8, 0), (0.8, 4)), ((2.2, 0), (2.2, 4)), ((0.3, 1.25), (2.7, 1.25)), ((0.3, 2.75), (2.7, 2.75))),
    "b": (((0.8, 0), (0.8, 4)), ((0.8, 2), (2.15, 2)), ((2.15, 2), (2.7, 2.55)), ((2.7, 2.55), (2.7, 3.45)), ((2.7, 3.45), (2.15, 4)), ((2.15, 4), (0.8, 4))),
}

LABEL_ADVANCE = {
    "A": 4.0,
    "B": 4.0,
    "C": 4.0,
    "D": 4.0,
    "E": 4.0,
    "F": 4.0,
    "G": 4.0,
    "#": 3.1,
    "b": 3.2,
}

PIXEL_FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10011", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "10000", "11110", "00001", "00001", "11110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    " ": ("000", "000", "000", "000", "000", "000", "000"),
    ".": ("0", "0", "0", "0", "0", "0", "1"),
    "-": ("000", "000", "000", "111", "000", "000", "000"),
    "_": ("000", "000", "000", "000", "000", "000", "111"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    ":": ("0", "1", "0", "0", "0", "1", "0"),
    "+": ("000", "010", "010", "111", "010", "010", "000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
}


@dataclass
class ZoneState:
    """Current and target glow values for one note zone."""

    intensity: float = 0.0
    target: float = 0.0
    pulse: float = 0.0
    pulse_target: float = 0.0
    pulse_attack_speed: float = PULSE_ATTACK_SPEED
    pulse_release_speed: float = PULSE_RELEASE_SPEED
    pulse_decay_speed: float = PULSE_DECAY_SPEED
    sustain_decay_speed: float = SUSTAIN_DECAY_SPEED
    sustain_smooth_speed: float = SUSTAIN_SMOOTH_SPEED


@dataclass(frozen=True)
class VisualNoteEvent:
    """A single note event used by demo and MIDI modes."""

    start: float
    note: str
    octave: int
    velocity: int = 96
    duration: float = 0.0


@dataclass(frozen=True)
class MidiLoadResult:
    """Parsed MIDI data used by the visualizer and the simple synth."""

    events: list[VisualNoteEvent]
    length: float
    midi_data: object
    bpm: float = 120.0


@dataclass
class ActiveMidiPlayback:
    """Runtime state for the currently loaded MIDI file."""

    source_path: Path
    events: list[VisualNoteEvent]
    length: float
    start_ticks: int
    audio_player: AudioPlayer | None = None
    tempo: float = 1.0
    bpm: float = 120.0
    next_index: int = 0
    last_playback_time: float | None = None
    paused: bool = False
    pause_elapsed: float = 0.0


@dataclass
class Playlist:
    """Ordered list of MIDI files queued inside the app."""

    name: str = "Playlist 1"
    items: list[Path] = field(default_factory=list)
    current_index: int = -1

    def add_many(self, paths: list[Path]) -> int:
        first_new_index = len(self.items)
        self.items.extend(paths)
        return first_new_index

    def has_current(self) -> bool:
        return 0 <= self.current_index < len(self.items)

    def clear(self) -> None:
        self.items.clear()
        self.current_index = -1


@dataclass
class PlaylistLibrary:
    """Multiple named playlists for the app session."""

    playlists: list[Playlist] = field(default_factory=lambda: [Playlist()])
    selected_index: int = 0
    library_items: list[Path] = field(default_factory=list)

    def selected(self) -> Playlist:
        if not self.playlists:
            self.playlists.append(Playlist())
            self.selected_index = 0
        self.selected_index = max(0, min(self.selected_index, len(self.playlists) - 1))
        return self.playlists[self.selected_index]

    def add_playlist(self) -> Playlist:
        playlist = Playlist(name=f"Playlist {len(self.playlists) + 1}")
        self.playlists.append(playlist)
        self.selected_index = len(self.playlists) - 1
        return playlist

    def delete_selected(self) -> Playlist:
        if len(self.playlists) <= 1:
            self.selected().clear()
            self.selected().name = "Playlist 1"
            self.selected_index = 0
            return self.selected()

        del self.playlists[self.selected_index]
        self.selected_index = max(0, min(self.selected_index, len(self.playlists) - 1))
        return self.selected()

    def add_to_library(self, paths: list[Path]) -> None:
        seen = {str(path) for path in self.library_items}
        for path in paths:
            path_key = str(path)
            if path_key not in seen:
                self.library_items.append(path)
                seen.add(path_key)
        self.library_items.sort(key=lambda path: path.stem.lower())


@dataclass
class UIState:
    """Mutable UI geometry and app preferences."""

    sidebar_open: bool = True
    autoplay: bool = True
    input_mode: str = "midi"
    audio_mode: str = "midi"
    visual_mode: str = "bars"
    music_debugger_open: bool = False
    brightness: float = 1.0
    sensitivity: float = 1.0
    tone_sharpness: float = 1.0
    tempo: float = 1.0
    bass: float = 1.0
    dragging_brightness: bool = False
    dragging_sensitivity: bool = False
    dragging_sharpness: bool = False
    dragging_tempo: bool = False
    dragging_bass: bool = False
    playlists_open: bool = True
    library_open: bool = True
    expanded_playlist_indices: set[int] = field(default_factory=lambda: {0})
    renaming_playlist: bool = False
    rename_buffer: str = ""
    playlist_scroll: int = 0
    song_scroll: int = 0
    library_scroll: int = 0
    playlist_area_top: int = 0
    playlist_area_bottom: int = 0
    library_area_top: int = 0
    library_search: str = ""
    library_search_active: bool = False
    selected_library_path: Path | None = None
    dragging_library_path: Path | None = None
    dragging_library_label: str = ""
    pending_delete_playlist_index: int | None = None
    pending_delete_playlist_track: tuple[int, int] | None = None
    pending_delete_library_path: Path | None = None
    last_playlist_click_index: int | None = None
    last_playlist_click_ticks: int = 0
    button_rects: dict[str, pygame.Rect] = field(default_factory=dict)
    playlist_toggle_rects: list[tuple[int, pygame.Rect]] = field(default_factory=list)
    playlist_row_rects: list[tuple[int, pygame.Rect]] = field(default_factory=list)
    playlist_delete_rects: list[tuple[int, pygame.Rect]] = field(default_factory=list)
    song_row_rects: list[tuple[int, int, pygame.Rect]] = field(default_factory=list)
    song_delete_rects: list[tuple[int, int, pygame.Rect]] = field(default_factory=list)
    song_play_rects: list[tuple[int, int, pygame.Rect]] = field(default_factory=list)
    library_row_rects: list[tuple[Path, pygame.Rect]] = field(default_factory=list)
    library_play_rects: list[tuple[Path, pygame.Rect]] = field(default_factory=list)
    library_delete_rects: list[tuple[Path, pygame.Rect]] = field(default_factory=list)


@dataclass
class AudioPlayer:
    """Small cross-platform wrapper for playing a synthesized WAV file."""

    path: Path
    duration: float
    process: subprocess.Popen | None = None
    started_at: float = 0.0
    play_duration: float = 0.0

    def start(self, offset: float = 0.0) -> None:
        self.stop()
        offset = max(0.0, min(offset, max(0.0, self.duration - 0.02)))
        play_path = self.path
        self.play_duration = max(0.0, self.duration - offset)
        if offset > 0.02:
            play_path, self.play_duration = self._segment_from_offset(offset)
        self.started_at = time.monotonic()

        if sys.platform == "darwin":
            self.process = subprocess.Popen(
                ["afplay", str(play_path)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return

        if sys.platform.startswith("win"):
            import winsound

            winsound.PlaySound(str(play_path), winsound.SND_FILENAME | winsound.SND_ASYNC)
            return

        player = next((name for name in ("paplay", "aplay") if shutil.which(name)), None)
        if player is None:
            print("Audio playback is unavailable: install paplay or aplay, or use --no-audio.", file=sys.stderr)
            return

        self.process = subprocess.Popen(
            [player, str(play_path)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def _segment_from_offset(self, offset: float) -> tuple[Path, float]:
        """Create a cached WAV segment so resume/seek can restart audio in sync."""

        start_ms = round(offset * 1000)
        output_path = AUDIO_CACHE_DIR / f"{self.path.stem}-from-{start_ms}ms.wav"
        if output_path.exists():
            return output_path, max(0.0, self.duration - offset)

        try:
            with wave.open(str(self.path), "rb") as source:
                frame_rate = source.getframerate()
                start_frame = min(source.getnframes(), round(offset * frame_rate))
                source.setpos(start_frame)
                frames = source.readframes(source.getnframes() - start_frame)
                with wave.open(str(output_path), "wb") as target:
                    target.setnchannels(source.getnchannels())
                    target.setsampwidth(source.getsampwidth())
                    target.setframerate(frame_rate)
                    target.writeframes(frames)
        except wave.Error:
            return self.path, self.duration

        return output_path, max(0.0, self.duration - offset)

    def is_running(self) -> bool:
        if sys.platform.startswith("win"):
            return time.monotonic() - self.started_at < self.play_duration
        return self.process is not None and self.process.poll() is None

    def stop(self) -> None:
        if sys.platform.startswith("win"):
            try:
                import winsound

                winsound.PlaySound(None, winsound.SND_PURGE)
            except RuntimeError:
                pass
            return

        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=0.35)
            except subprocess.TimeoutExpired:
                self.process.kill()
        self.process = None


class MusicDebuggerClient:
    """Launch and stream note hits to the separate debugger window."""

    def __init__(self) -> None:
        self.process: subprocess.Popen | None = None

    def is_running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def start(self) -> bool:
        if self.is_running():
            return True

        debugger_path = Path(__file__).resolve().with_name("music_debugger.py")
        try:
            self.process = subprocess.Popen(
                [sys.executable, str(debugger_path)],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                text=True,
                bufsize=1,
            )
        except OSError as exc:
            print(f"Could not open music debugger: {exc}", file=sys.stderr)
            self.process = None
            return False

        self.send({"type": "config", "notes": music_debugger_note_config()})
        return self.is_running()

    def send(self, payload: dict[str, object]) -> None:
        if not self.is_running() or self.process is None or self.process.stdin is None:
            return
        try:
            self.process.stdin.write(json.dumps(payload) + "\n")
            self.process.stdin.flush()
        except (BrokenPipeError, OSError):
            self.stop()

    def stop(self) -> None:
        if self.process is None:
            return
        if self.process.stdin is not None:
            try:
                self.process.stdin.close()
            except OSError:
                pass
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=0.35)
            except subprocess.TimeoutExpired:
                self.process.kill()
        self.process = None


def music_debugger_note_config() -> list[dict[str, object]]:
    """Return the centralized note mapping in debugger-friendly JSON shape."""

    return [
        {
            "note": note,
            "labels": list(NOTE_MAP[note]["labels"]),
            "color": list(NOTE_MAP[note]["color"]),
        }
        for note in NOTE_ORDER
    ]


def send_music_debugger_display_mode(
    debugger: MusicDebuggerClient,
    visual_mode: str,
) -> None:
    """Tell the debugger to mirror the main visualizer layout mode."""

    if not debugger.is_running():
        return
    debugger_mode = visual_mode if visual_mode in {"rings", "spiral_ring", "spiral", "leds", "led2"} else "piano"
    debugger.send(
        {
            "type": "display_mode",
            "mode": debugger_mode,
            "octaves": list(RING_OCTAVES),
        }
    )


def send_music_debugger_event(
    debugger: MusicDebuggerClient,
    event: VisualNoteEvent,
    elapsed: float,
    source: str,
) -> None:
    """Mirror one visual note trigger into the optional debugger window."""

    if not debugger.is_running():
        return
    debugger.send(
        {
            "type": "note",
            "elapsed": elapsed,
            "note": event.note,
            "labels": list(NOTE_MAP[event.note]["labels"]),
            "octave": event.octave,
            "pitch": visual_event_pitch(event),
            "velocity": event.velocity,
            "duration": event.duration,
            "source": source,
        }
    )


def send_music_debugger_timeline(
    debugger: MusicDebuggerClient,
    playback: ActiveMidiPlayback | None,
) -> None:
    """Send the current song's planned visual events for the falling-note view."""

    if playback is None or not debugger.is_running():
        return

    max_events = 15000
    visible_events = playback.events[:max_events]
    debugger.send(
        {
            "type": "timeline",
            "title": playback.source_path.stem,
            "length": playback.length,
            "tempo": playback.tempo,
            "bpm": playback.bpm,
            "effective_bpm": playback.bpm * clamp_tempo(playback.tempo),
            "truncated": len(playback.events) > max_events,
            "events": [
                {
                    "start": event.start,
                    "duration": max(0.08, event.duration),
                    "note": event.note,
                    "labels": list(NOTE_MAP[event.note]["labels"]),
                    "octave": event.octave,
                    "pitch": visual_event_pitch(event),
                    "velocity": event.velocity,
                }
                for event in visible_events
            ],
        }
    )


def send_music_debugger_position(
    debugger: MusicDebuggerClient,
    playback: ActiveMidiPlayback | None,
) -> None:
    """Keep the debugger piano roll aligned with the main visualizer clock."""

    if playback is None or not debugger.is_running():
        return
    elapsed = min(playback.length, playback_elapsed(playback) or 0.0)
    debugger.send(
        {
            "type": "position",
            "elapsed": elapsed,
            "playing": not playback.paused,
            "title": playback.source_path.stem,
            "bpm": playback.bpm,
            "effective_bpm": playback.bpm * clamp_tempo(playback.tempo),
        }
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="LumaScale Phase 1: calm note/color/octave visualization."
    )
    parser.add_argument(
        "--app",
        action="store_true",
        help="open the drop-file app and wait for MIDI files",
    )
    parser.add_argument("--demo", action="store_true", help="play the built-in Twinkle demo")
    parser.add_argument("--midi", type=Path, help="visualize chromatic notes from a MIDI file")
    parser.add_argument(
        "--keyboard",
        action="store_true",
        help="press A/W/S/E/D/F/T/G/Y/H/U/J to preview chromatic notes",
    )
    parser.add_argument("--fullscreen", action="store_true", help="run fullscreen")
    parser.add_argument(
        "--night",
        action="store_true",
        help="cap brightness and soften blue/cyan notes for darker rooms",
    )
    parser.add_argument(
        "--no-audio",
        action="store_true",
        help="mute synthesized audio in MIDI and keyboard modes",
    )
    parser.add_argument(
        "--music-debugger",
        action="store_true",
        help="open a separate note debugger window while visualizing",
    )
    parser.add_argument(
        "--audio-mode",
        choices=AUDIO_MODES,
        default="midi",
        help="choose MIDI audio renderer",
    )
    parser.add_argument(
        "--visualizer",
        choices=VISUAL_MODES,
        default="bars",
        help="choose bars, ring, spiral ring, spiral LED, or an LED preview",
    )
    parser.add_argument(
        "--led-adapter",
        choices=("none", "mock"),
        default="none",
        help="send visualization frames to a future LED adapter scaffold",
    )
    parser.add_argument(
        "--led-host",
        help="optional host or identifier for a future smart LED bridge",
    )
    parser.add_argument(
        "--map-imported-songs",
        action="store_true",
        help="precompute deterministic visual maps for existing library and imported MIDI files",
    )

    args = parser.parse_args()
    cli_actions = sum(bool(value) for value in (args.map_imported_songs,))
    selected_modes = sum(bool(value) for value in (args.app, args.demo, args.midi, args.keyboard))
    if cli_actions > 1:
        parser.error("choose only one maintenance command at a time")
    if cli_actions and selected_modes:
        parser.error("maintenance commands cannot be combined with app/demo/MIDI/keyboard modes")
    if selected_modes > 1:
        parser.error("choose only one mode: --app, --demo, --midi, or --keyboard")
    if selected_modes == 0 and cli_actions == 0:
        args.app = True
    return args


def load_playlist_library() -> PlaylistLibrary:
    """Load saved playlists if present; missing files are kept visible."""

    approved_library_paths: list[Path] = []
    library_index = Path(__file__).resolve().parent / "library" / "index.json"
    if library_index.exists():
        try:
            library_data = json.loads(library_index.read_text())
            approved_library_paths = [
                Path(str(track.get("library_midi_path")))
                for track in library_data.get("tracks", [])
                if isinstance(track, dict) and track.get("library_midi_path")
            ]
        except (OSError, json.JSONDecodeError):
            approved_library_paths = []

    if not PLAYLISTS_FILE.exists():
        library = PlaylistLibrary()
        library.add_to_library(approved_library_paths)
        return library

    try:
        data = json.loads(PLAYLISTS_FILE.read_text())
    except (OSError, json.JSONDecodeError):
        library = PlaylistLibrary()
        library.add_to_library(approved_library_paths)
        return library

    playlists: list[Playlist] = []
    library_paths = [Path(path) for path in data.get("library_items", [])]
    library_paths.extend(approved_library_paths)
    for index, playlist_data in enumerate(data.get("playlists", []), start=1):
        paths = [Path(path) for path in playlist_data.get("items", [])]
        library_paths.extend(paths)
        try:
            current_index = int(playlist_data.get("current_index", -1))
        except (TypeError, ValueError):
            current_index = -1
        if not 0 <= current_index < len(paths):
            current_index = -1
        playlists.append(
            Playlist(
                name=playlist_data.get("name") or f"Playlist {index}",
                items=paths,
                current_index=current_index,
            )
        )

    library = PlaylistLibrary(playlists=playlists or [Playlist()])
    library.add_to_library(library_paths)
    try:
        library.selected_index = int(data.get("selected_index", 0))
    except (TypeError, ValueError):
        library.selected_index = 0
    library.selected()
    return library


def save_playlist_library(library: PlaylistLibrary) -> None:
    """Persist playlist names, selected playlist, and queued MIDI paths."""

    data = {
        "selected_index": library.selected_index,
        "library_items": [str(path) for path in library.library_items],
        "playlists": [
            {
                "name": playlist.name,
                "items": [str(path) for path in playlist.items],
                "current_index": playlist.current_index,
            }
            for playlist in library.playlists
        ],
    }
    try:
        PLAYLISTS_FILE.write_text(json.dumps(data, indent=2))
    except OSError as exc:
        print(f"Could not save playlists: {exc}", file=sys.stderr)


def remove_track_from_library_index(path: Path) -> bool:
    """Remove one track from library/index.json, if present."""

    index_path = Path(__file__).resolve().parent / "library" / "index.json"
    try:
        index = json.loads(index_path.read_text()) if index_path.exists() else {"tracks": []}
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(index, dict):
        return False
    tracks = index.get("tracks", [])
    if not isinstance(tracks, list):
        return False

    target = str(Path(path).resolve())
    new_tracks = [
        track
        for track in tracks
        if not (
            isinstance(track, dict)
            and str(Path(str(track.get("library_midi_path", ""))).resolve()) == target
        )
    ]
    if len(new_tracks) == len(tracks):
        return False
    index["tracks"] = new_tracks
    try:
        index_path.parent.mkdir(parents=True, exist_ok=True)
        index_path.write_text(json.dumps(index, indent=2))
    except OSError:
        return False
    return True


def update_library_visual_map_metadata(path: Path, map_path: Path) -> None:
    """Record the deterministic visual map path for an approved library track."""

    index_path = Path(__file__).resolve().parent / "library" / "index.json"
    try:
        index = json.loads(index_path.read_text()) if index_path.exists() else {"tracks": []}
    except (OSError, json.JSONDecodeError):
        return
    if not isinstance(index, dict):
        return
    tracks = index.get("tracks", [])
    if not isinstance(tracks, list):
        return

    target = str(Path(path).resolve())
    updated = False
    for track in tracks:
        if not isinstance(track, dict):
            continue
        track_path = Path(str(track.get("library_midi_path", "")))
        if str(track_path.resolve()) != target:
            continue
        track["visual_map_path"] = str(map_path)
        track["visual_map_version"] = VISUAL_MAP_VERSION
        updated = True

    if not updated:
        return
    try:
        index_path.write_text(json.dumps(index, indent=2))
    except OSError as exc:
        print(f"Could not update library visual map metadata: {exc}", file=sys.stderr)


def delete_library_track(
    library: PlaylistLibrary,
    path: Path,
    ui: UIState,
    states: dict[str, ZoneState],
    active_midi: ActiveMidiPlayback | None,
) -> ActiveMidiPlayback | None:
    """Remove a MIDI path from the app library and any playlists.

    Does not delete the MIDI file on disk.
    """

    path = Path(path)
    library.library_items = [item for item in library.library_items if item.resolve() != path.resolve()]
    for playlist in library.playlists:
        playlist.items = [item for item in playlist.items if item.resolve() != path.resolve()]
        if playlist.current_index >= len(playlist.items):
            playlist.current_index = max(-1, len(playlist.items) - 1)

    if ui.selected_library_path is not None and ui.selected_library_path.resolve() == path.resolve():
        ui.selected_library_path = None

    if active_midi is not None and active_midi.source_path.resolve() == path.resolve():
        stop_playlist_playback(library.selected(), states, active_midi)
        active_midi = None

    removed = remove_track_from_library_index(path)
    save_playlist_library(library)
    ui.library_scroll = 0
    ui.library_search_active = False
    ui.library_search = ui.library_search
    update_playlist_caption(library.selected(), active_midi, "Removed from library" if removed else "Removed from library list")
    return active_midi


def octave_to_intensity(octave: int, note: str, night: bool) -> float:
    """Convert octave to a gentle brightness value from 0.0 to 1.0."""

    if octave <= 2:
        intensity = 0.20
    elif octave == 3:
        intensity = 0.36
    elif octave == 4:
        intensity = 0.58
    elif octave == 5:
        intensity = 0.80
    else:
        intensity = 1.00

    if night:
        intensity = min(intensity, 0.58)
        if note in {"G", "G_SHARP", "A", "A_SHARP"}:
            intensity *= 0.82

    return intensity


def apply_brightness_settings(intensity: float, ui: UIState | None) -> float:
    """Apply the single user brightness slider to a raw intensity value."""

    if ui is None:
        return max(0.0, min(1.0, intensity))

    boosted = intensity * ui.brightness
    return max(0.0, min(1.65, boosted))


def velocity_to_strength(velocity: int) -> float:
    """Map MIDI velocity into visual strength, preserving hard-hit accents."""

    amount = max(1, min(127, velocity)) / 127.0
    return 0.18 + 0.87 * (amount ** 1.35)


def visible_zone_intensity(state: ZoneState) -> float:
    """Combine slow glow and onset pulse into one visible brightness value."""

    return max(0.0, min(1.0, state.intensity * 0.68 + state.pulse * 1.34))


def clamp_brightness(value: float) -> float:
    return max(BRIGHTNESS_MIN, min(BRIGHTNESS_MAX, value))


def clamp_sensitivity(value: float) -> float:
    return max(SENSITIVITY_MIN, min(SENSITIVITY_MAX, value))


def clamp_sharpness(value: float) -> float:
    return max(SHARPNESS_MIN, min(SHARPNESS_MAX, value))


def clamp_tempo(value: float) -> float:
    return max(TEMPO_MIN, min(TEMPO_MAX, value))


def clamp_bass(value: float) -> float:
    return max(BASS_MIN, min(BASS_MAX, value))


def brightness_to_slider_amount(brightness: float) -> float:
    brightness = clamp_brightness(brightness)
    return (brightness - BRIGHTNESS_MIN) / (BRIGHTNESS_MAX - BRIGHTNESS_MIN)


def sensitivity_to_slider_amount(sensitivity: float) -> float:
    sensitivity = clamp_sensitivity(sensitivity)
    return (sensitivity - SENSITIVITY_MIN) / (SENSITIVITY_MAX - SENSITIVITY_MIN)


def sharpness_to_slider_amount(sharpness: float) -> float:
    sharpness = clamp_sharpness(sharpness)
    return (sharpness - SHARPNESS_MIN) / (SHARPNESS_MAX - SHARPNESS_MIN)


def tempo_to_slider_amount(tempo: float) -> float:
    tempo = clamp_tempo(tempo)
    return (tempo - TEMPO_MIN) / (TEMPO_MAX - TEMPO_MIN)


def bass_to_slider_amount(bass: float) -> float:
    bass = clamp_bass(bass)
    return (bass - BASS_MIN) / (BASS_MAX - BASS_MIN)


def set_brightness_from_slider(ui: UIState, mouse_x: int, slider_rect: pygame.Rect) -> None:
    amount = (mouse_x - slider_rect.left) / max(1, slider_rect.width)
    amount = max(0.0, min(1.0, amount))
    ui.brightness = BRIGHTNESS_MIN + amount * (BRIGHTNESS_MAX - BRIGHTNESS_MIN)


def set_sensitivity_from_slider(ui: UIState, mouse_x: int, slider_rect: pygame.Rect) -> None:
    amount = (mouse_x - slider_rect.left) / max(1, slider_rect.width)
    amount = max(0.0, min(1.0, amount))
    ui.sensitivity = SENSITIVITY_MIN + amount * (SENSITIVITY_MAX - SENSITIVITY_MIN)


def set_sharpness_from_slider(ui: UIState, mouse_x: int, slider_rect: pygame.Rect) -> None:
    amount = (mouse_x - slider_rect.left) / max(1, slider_rect.width)
    amount = max(0.0, min(1.0, amount))
    ui.tone_sharpness = SHARPNESS_MIN + amount * (SHARPNESS_MAX - SHARPNESS_MIN)


def set_tempo_from_slider(ui: UIState, mouse_x: int, slider_rect: pygame.Rect) -> None:
    amount = (mouse_x - slider_rect.left) / max(1, slider_rect.width)
    amount = max(0.0, min(1.0, amount))
    ui.tempo = TEMPO_MIN + amount * (TEMPO_MAX - TEMPO_MIN)


def set_bass_from_slider(ui: UIState, mouse_x: int, slider_rect: pygame.Rect) -> None:
    amount = (mouse_x - slider_rect.left) / max(1, slider_rect.width)
    amount = max(0.0, min(1.0, amount))
    ui.bass = BASS_MIN + amount * (BASS_MAX - BASS_MIN)


def midi_pitch_to_note(pitch: int) -> str | None:
    """Convert any MIDI pitch to a chromatic LumaScale note zone."""

    return PITCH_CLASS_TO_NOTE.get(pitch % 12)


def midi_pitch_to_octave(pitch: int) -> int:
    """MIDI note 60 is C4, so octave is pitch // 12 - 1."""

    return pitch // 12 - 1


def visual_event_pitch(event: VisualNoteEvent) -> int:
    """Rebuild an approximate MIDI pitch from the visual note mapping."""

    return (event.octave + 1) * 12 + NOTE_MAP[event.note]["pitch_class"]


def build_visual_event_plan(events: list[VisualNoteEvent]) -> list[VisualNoteEvent]:
    """
    Precompute a deterministic visual plan from raw MIDI note starts.

    The screen can only show one brightness value per note zone per frame, so
    same-zone repeats inside a 60 FPS frame are combined into one stronger
    pulse. Different note zones are preserved without melody detection or
    melody-specific boosts.
    """

    if not events:
        return []

    buckets: dict[int, list[tuple[int, VisualNoteEvent]]] = {}
    for index, event in enumerate(events):
        bucket = round(event.start / VISUAL_EVENT_BUCKET_SECONDS)
        buckets.setdefault(bucket, []).append((index, event))

    planned_events: list[VisualNoteEvent] = []
    for bucket_events in buckets.values():
        group_start = min(event.start for _, event in bucket_events)
        by_note: dict[str, tuple[int, VisualNoteEvent]] = {}
        counts: dict[str, int] = {}

        for index, event in bucket_events:
            counts[event.note] = counts.get(event.note, 0) + 1
            previous_pair = by_note.get(event.note)
            if previous_pair is None:
                by_note[event.note] = (index, event)
                continue
            previous_index, previous = previous_pair
            if (event.velocity, visual_event_pitch(event)) > (previous.velocity, visual_event_pitch(previous)):
                by_note[event.note] = (index, event)

        for index, event in sorted(by_note.values(), key=lambda item: visual_event_pitch(item[1])):
            repeat_boost = 10 * (counts.get(event.note, 1) - 1)
            velocity = max(1, min(127, event.velocity + repeat_boost))
            planned_events.append(
                VisualNoteEvent(
                    start=group_start,
                    note=event.note,
                    octave=event.octave,
                    velocity=velocity,
                    duration=event.duration,
                )
            )

    planned_events.sort(key=lambda event: (event.start, visual_event_pitch(event)))
    return planned_events


def visual_event_to_dict(event: VisualNoteEvent) -> dict[str, object]:
    return {
        "start": round(event.start, 6),
        "note": event.note,
        "octave": event.octave,
        "velocity": event.velocity,
        "duration": round(event.duration, 6),
    }


def visual_event_from_dict(data: object) -> VisualNoteEvent | None:
    if not isinstance(data, dict):
        return None
    note = str(data.get("note", ""))
    if note not in NOTE_MAP:
        return None
    try:
        start = max(0.0, float(data.get("start", 0.0)))
        octave = int(data.get("octave", 4))
        velocity = int(data.get("velocity", 96))
        duration = max(0.0, float(data.get("duration", 0.0)))
    except (TypeError, ValueError):
        return None
    return VisualNoteEvent(
        start=start,
        note=note,
        octave=octave,
        velocity=max(1, min(127, velocity)),
        duration=duration,
    )


def midi_file_fingerprint(path: Path) -> str:
    """Hash MIDI bytes so cached visual maps update when the song changes."""

    digest = hashlib.sha1()
    with path.open("rb") as midi_file:
        for chunk in iter(lambda: midi_file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_visual_map_stem(path: Path) -> str:
    allowed = []
    for char in path.stem.lower():
        allowed.append(char if char.isalnum() else "-")
    stem = "".join(allowed).strip("-")
    while "--" in stem:
        stem = stem.replace("--", "-")
    return stem[:80] or "song"


def visual_map_path_for_midi(path: Path, fingerprint: str | None = None) -> Path:
    fingerprint = fingerprint or midi_file_fingerprint(path)
    return VISUAL_MAP_DIR / f"{safe_visual_map_stem(path)}-{fingerprint[:12]}.json"


def load_visual_map(path: Path, fingerprint: str) -> list[VisualNoteEvent] | None:
    map_path = visual_map_path_for_midi(path, fingerprint)
    if not map_path.exists():
        return None
    try:
        data = json.loads(map_path.read_text())
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    if data.get("version") != VISUAL_MAP_VERSION or data.get("source_sha1") != fingerprint:
        return None
    events_data = data.get("events", [])
    if not isinstance(events_data, list):
        return None
    events = [event for event in (visual_event_from_dict(item) for item in events_data) if event is not None]
    if not events:
        return None
    return events


def write_visual_map(
    path: Path,
    fingerprint: str,
    raw_events: list[VisualNoteEvent],
    visual_events: list[VisualNoteEvent],
    midi_length: float,
) -> Path:
    map_path = visual_map_path_for_midi(path, fingerprint)
    map_path.parent.mkdir(parents=True, exist_ok=True)
    raw_frame_note_pairs = {
        (round(event.start / VISUAL_EVENT_BUCKET_SECONDS), event.note)
        for event in raw_events
    }
    data = {
        "version": VISUAL_MAP_VERSION,
        "source_path": str(path.resolve()),
        "source_sha1": fingerprint,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "fps": FPS,
        "bucket_seconds": VISUAL_EVENT_BUCKET_SECONDS,
        "note_color_mapping_version": "chromatic-12-v1",
        "raw_event_count": len(raw_events),
        "visual_event_count": len(visual_events),
        "unique_frame_note_zone_count": len(raw_frame_note_pairs),
        "duration_seconds": midi_length,
        "events": [visual_event_to_dict(event) for event in visual_events],
    }
    temp_path = map_path.with_suffix(map_path.suffix + ".tmp")
    temp_path.write_text(json.dumps(data, indent=2))
    temp_path.replace(map_path)
    return map_path


def ensure_visual_map_for_midi(
    path: Path,
    midi_result: MidiLoadResult | None = None,
    force: bool = False,
) -> tuple[list[VisualNoteEvent], Path]:
    """Load or create the deterministic visual plan for one MIDI file."""

    path = Path(path)
    fingerprint = midi_file_fingerprint(path)
    if not force:
        cached_events = load_visual_map(path, fingerprint)
        if cached_events is not None:
            return cached_events, visual_map_path_for_midi(path, fingerprint)

    midi_result = midi_result or load_midi_events(path)
    visual_events = build_visual_event_plan(midi_result.events)
    map_path = write_visual_map(path, fingerprint, midi_result.events, visual_events, midi_result.length)
    return visual_events, map_path


def build_demo_events() -> list[VisualNoteEvent]:
    events: list[VisualNoteEvent] = []
    for index, note in enumerate(TWINKLE_SEQUENCE):
        # Most notes sit at octave 4. A few G/A notes are octave 5 so the
        # brightness rule is visible without feeling flashy.
        octave = 5 if note in {"G", "A"} and index % 3 != 0 else 4
        velocity = 108 if index % 7 in {0, 4} else 92
        events.append(VisualNoteEvent(index * DEMO_NOTE_SECONDS, note, octave, velocity))
    return events


def midi_primary_bpm(midi_data: object) -> float:
    """Return a stable representative BPM for UI metronome feedback."""

    try:
        _, tempi = midi_data.get_tempo_changes()
    except Exception:
        return 120.0

    clean_tempi: list[float] = []
    for tempo in tempi:
        try:
            value = float(tempo)
        except (TypeError, ValueError):
            continue
        if 20.0 <= value <= 260.0:
            clean_tempi.append(value)
    return clean_tempi[0] if clean_tempi else 120.0


def load_midi_events(path: Path) -> MidiLoadResult:
    """Load chromatic note starts from a MIDI file using pretty_midi."""

    if not path.exists():
        raise FileNotFoundError(f"MIDI file not found: {path}")

    try:
        import pretty_midi
    except ImportError as exc:
        raise RuntimeError(
            "pretty_midi is required for MIDI mode. Run: python -m pip install -r requirements.txt"
        ) from exc

    midi_data = pretty_midi.PrettyMIDI(str(path))
    events: list[VisualNoteEvent] = []

    for instrument in midi_data.instruments:
        if instrument.is_drum:
            continue
        for midi_note in instrument.notes:
            note = midi_pitch_to_note(midi_note.pitch)
            if note is None:
                continue
            events.append(
                VisualNoteEvent(
                    start=max(0.0, float(midi_note.start)),
                    note=note,
                    octave=midi_pitch_to_octave(midi_note.pitch),
                    velocity=int(max(1, min(127, midi_note.velocity))),
                    duration=max(0.0, float(midi_note.end) - float(midi_note.start)),
                )
            )

    events.sort(key=lambda event: event.start)
    if not events:
        raise ValueError(
            "No supported MIDI note events were found in this file."
        )

    end_time = max(float(midi_data.get_end_time()), events[-1].start + 1.0)
    return MidiLoadResult(
        events=events,
        length=end_time,
        midi_data=midi_data,
        bpm=midi_primary_bpm(midi_data),
    )


def midi_pitch_to_frequency_value(pitch: int) -> float:
    """Return equal-tempered frequency for a raw MIDI pitch."""

    return 440.0 * (2.0 ** ((pitch - 69) / 12.0))


def bass_velocity_multiplier(pitch: int, bass: float) -> float:
    """Scale low-register MIDI velocities from the BASS slider."""

    bass = clamp_bass(bass)
    depth = max(0.0, min(1.0, (64 - pitch) / 24.0))
    return 1.0 + (bass - 1.0) * depth


def prepare_midi_for_audio(
    midi_data: object,
    sharpness: float,
    tempo: float,
    bass: float,
) -> object:
    """Copy MIDI and apply LumaScale playback controls before rendering."""

    amount = sharpness_amount(sharpness)
    crisp = amount ** 1.35
    tempo = clamp_tempo(tempo)
    midi_for_audio = copy.deepcopy(midi_data)
    duration_scale = 1.0 - 0.48 * crisp
    for instrument in getattr(midi_for_audio, "instruments", []):
        is_drum = getattr(instrument, "is_drum", False)
        adjusted_notes = []
        for midi_note in getattr(instrument, "notes", []):
            note_start = float(midi_note.start)
            duration = max(0.02, float(midi_note.end) - note_start)
            adjusted_duration = duration
            if not is_drum:
                pitch = int(getattr(midi_note, "pitch", 60))
                multiplier = bass_velocity_multiplier(pitch, bass)
                midi_note.velocity = int(max(1, min(127, round(float(midi_note.velocity) * multiplier))))
                new_duration = max(0.045, duration * duration_scale)
                adjusted_duration = min(duration, new_duration)
            midi_note.start = note_start / tempo
            midi_note.end = (note_start + adjusted_duration) / tempo
            adjusted_notes.append(midi_note)
        instrument.notes = adjusted_notes
    return midi_for_audio


def apply_bass_shelf(np: object, stereo: object, bass: float, sample_rate: int) -> object:
    """Apply a broad low-frequency shelf so bass lines can be heard."""

    bass = clamp_bass(bass)
    if abs(bass - 1.0) < 0.01 or len(stereo) == 0:
        return stereo

    spectrum = np.fft.rfft(stereo, axis=0)
    frequencies = np.fft.rfftfreq(len(stereo), d=1.0 / sample_rate)
    shelf = 1.0 / (1.0 + (frequencies / 280.0) ** 4)
    gain = 1.0 + (bass - 1.0) * 0.95 * shelf
    processed = np.fft.irfft(spectrum * gain[:, None], n=len(stereo), axis=0).astype(np.float32)
    peak = float(np.max(np.abs(processed))) if len(processed) else 0.0
    if peak > 0.96:
        processed *= 0.96 / peak
    return processed


def find_musescore_executable() -> Path | None:
    """Find a local MuseScore CLI binary for higher-quality MIDI rendering."""

    env_path = os.environ.get("LUMASCALE_MUSESCORE")
    candidates = [
        Path(env_path).expanduser() if env_path else None,
        MUSESCORE_APP_PATH,
        Path("/Applications/MuseScore 3.app/Contents/MacOS/mscore"),
        Path("/Applications/MuseScore.app/Contents/MacOS/mscore"),
    ]
    for name in ("mscore", "musescore", "musescore4"):
        found = shutil.which(name)
        if found:
            candidates.append(Path(found))
    for candidate in candidates:
        if candidate is not None and candidate.exists():
            return candidate
    return None


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as wav_file:
        return wav_file.getnframes() / max(1, wav_file.getframerate())


def ensure_pcm16_wav(path: Path) -> bool:
    """Convert renderer WAV output to 16-bit PCM so seeking and bass EQ work."""

    try:
        with wave.open(str(path), "rb") as wav_file:
            if wav_file.getsampwidth() == 2 and wav_file.getcomptype() == "NONE":
                return True
    except wave.Error:
        pass

    converted = path.with_name(f"{path.stem}-pcm16.wav")
    afconvert = shutil.which("afconvert")
    if afconvert:
        command = [afconvert, str(path), str(converted), "-f", "WAVE", "-d", "LEI16"]
    else:
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            return False
        command = [ffmpeg, "-y", "-i", str(path), "-acodec", "pcm_s16le", str(converted)]

    completed = subprocess.run(
        command,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if completed.returncode != 0 or not converted.exists():
        return False
    os.replace(converted, path)
    return True


def post_process_wav_bass(path: Path, bass: float) -> float:
    """Apply the BASS slider to an existing 16-bit WAV and return duration."""

    if not ensure_pcm16_wav(path):
        return 0.0
    if abs(clamp_bass(bass) - 1.0) < 0.01:
        return wav_duration(path)

    try:
        import numpy as np
    except ImportError:
        return wav_duration(path)

    with wave.open(str(path), "rb") as wav_file:
        channels = wav_file.getnchannels()
        sample_width = wav_file.getsampwidth()
        sample_rate = wav_file.getframerate()
        frames = wav_file.readframes(wav_file.getnframes())

    if sample_width != 2 or channels not in {1, 2}:
        return wav_duration(path)

    samples = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    if channels == 1:
        stereo = np.column_stack((samples, samples))
    else:
        stereo = samples.reshape(-1, channels)

    processed = apply_bass_shelf(np, stereo, bass, sample_rate)
    output = np.ascontiguousarray(processed * 32767, dtype=np.int16)
    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(2)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(output.tobytes())
    return len(processed) / sample_rate


def make_score_audio_file(
    midi_data: object,
    source_path: Path,
    loop_length: float,
    sharpness: float,
    tempo: float = 1.0,
    bass: float = 1.0,
) -> AudioPlayer | None:
    """Render MIDI with local MuseScore when available."""

    mscore = find_musescore_executable()
    if mscore is None:
        print("MuseScore was not found. Falling back to MIDI SND.", file=sys.stderr)
        return None

    AUDIO_CACHE_DIR.mkdir(exist_ok=True)
    sharpness_pct = round(clamp_sharpness(sharpness) * 100)
    tempo_pct = round(clamp_tempo(tempo) * 100)
    bass_pct = round(clamp_bass(bass) * 100)
    try:
        fingerprint = midi_file_fingerprint(source_path)[:8]
    except OSError:
        fingerprint = "runtime"
    stem = f"{source_path.stem}-{fingerprint}-score-sh{sharpness_pct}-t{tempo_pct}-b{bass_pct}"
    midi_path = AUDIO_CACHE_DIR / f"{stem}.mid"
    output_path = AUDIO_CACHE_DIR / f"{stem}.wav"
    if output_path.exists() and output_path.stat().st_size > 44:
        if ensure_pcm16_wav(output_path):
            return AudioPlayer(path=output_path, duration=wav_duration(output_path))
        return AudioPlayer(path=output_path, duration=max(0.0, loop_length / clamp_tempo(tempo)))

    midi_for_audio = prepare_midi_for_audio(midi_data, sharpness, tempo, bass)
    try:
        midi_for_audio.write(str(midi_path))
    except Exception as exc:
        print(f"Could not prepare MIDI for Score SND: {exc}", file=sys.stderr)
        return None

    env = os.environ.copy()
    env.setdefault("LC_ALL", "en_US.UTF-8")
    env.setdefault("LANG", "en_US.UTF-8")
    command = [
        str(mscore),
        "-f",
        "--sound-profile",
        "MuseScore Basic",
        "-o",
        str(output_path),
        str(midi_path),
    ]
    try:
        completed = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            text=True,
            timeout=120,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"Could not run Score SND renderer: {exc}", file=sys.stderr)
        return None

    if completed.returncode != 0 or not output_path.exists():
        message = (completed.stderr or completed.stdout or "unknown error").strip().splitlines()
        print(f"Score SND render failed: {' / '.join(message[-3:])}", file=sys.stderr)
        return None

    duration = post_process_wav_bass(output_path, bass)
    if duration <= 0:
        duration = max(0.0, loop_length / clamp_tempo(tempo))
    return AudioPlayer(path=output_path, duration=duration)


def make_midi_audio_file(
    midi_data: object,
    source_path: Path,
    loop_length: float,
    sharpness: float,
    tempo: float = 1.0,
    audio_mode: str = "midi",
    bass: float = 1.0,
) -> AudioPlayer | None:
    """
    Synthesize MIDI into a gentle sine-wave WAV file.

    This is intentionally simple: it lets you hear the MIDI notes without
    needing a soundfont, external synthesizer, or hardware MIDI setup.
    """

    if audio_mode == "score":
        score_player = make_score_audio_file(midi_data, source_path, loop_length, sharpness, tempo, bass)
        if score_player is not None:
            return score_player

    try:
        import numpy as np
    except ImportError:
        print("numpy is required for MIDI audio and should install with pretty_midi.", file=sys.stderr)
        return None

    tempo = clamp_tempo(tempo)
    amount = sharpness_amount(sharpness)
    crisp = amount ** 1.35
    midi_for_audio = prepare_midi_for_audio(midi_data, sharpness, tempo, bass)

    harmonic = 0.04 + 0.42 * crisp

    def wave_shape(phase: object) -> object:
        tone = np.sin(phase)
        tone += harmonic * np.sin(phase * 2.0)
        tone += (harmonic * 0.24) * np.sin(phase * 3.0)
        return tone / (1.0 + harmonic * 1.24)

    audio = midi_for_audio.synthesize(fs=AUDIO_SAMPLE_RATE, wave=wave_shape)
    if len(audio) == 0:
        return None

    mono = np.asarray(audio, dtype=np.float32)
    max_amplitude = float(np.max(np.abs(mono)))
    if max_amplitude > 0:
        mono = (mono / max_amplitude) * AUDIO_VOLUME

    fade_samples = max(1, round(AUDIO_FADE_SECONDS * AUDIO_SAMPLE_RATE))
    if len(mono) > fade_samples:
        mono[:fade_samples] *= np.linspace(0.0, 1.0, fade_samples, dtype=np.float32)
        mono[-fade_samples:] *= np.linspace(1.0, 0.0, fade_samples, dtype=np.float32)

    sample_count = max(len(mono), round((loop_length / tempo) * AUDIO_SAMPLE_RATE))
    padded = np.zeros(sample_count, dtype=np.float32)
    padded[: len(mono)] = mono

    stereo = np.column_stack((padded, padded))
    stereo = apply_bass_shelf(np, stereo, bass, AUDIO_SAMPLE_RATE)
    samples = np.ascontiguousarray(stereo * 32767, dtype=np.int16)

    AUDIO_CACHE_DIR.mkdir(exist_ok=True)
    sharpness_pct = round(clamp_sharpness(sharpness) * 100)
    tempo_pct = round(tempo * 100)
    bass_pct = round(clamp_bass(bass) * 100)
    mode_suffix = "full"
    output_path = AUDIO_CACHE_DIR / (
        f"{source_path.stem}-synth-{mode_suffix}-sh{sharpness_pct}-t{tempo_pct}-b{bass_pct}.wav"
    )
    with wave.open(str(output_path), "wb") as wav_file:
        wav_file.setnchannels(2)
        wav_file.setsampwidth(2)
        wav_file.setframerate(AUDIO_SAMPLE_RATE)
        wav_file.writeframes(samples.tobytes())

    return AudioPlayer(path=output_path, duration=sample_count / AUDIO_SAMPLE_RATE)


def note_to_frequency(note: str, octave: int = 4) -> float:
    """Return equal-tempered frequency for a LumaScale note at the given octave."""

    midi_pitch = (octave + 1) * 12 + NOTE_MAP[note]["pitch_class"]
    return 440.0 * (2.0 ** ((midi_pitch - 69) / 12.0))


def sharpness_amount(sharpness: float) -> float:
    sharpness = clamp_sharpness(sharpness)
    return (sharpness - SHARPNESS_MIN) / (SHARPNESS_MAX - SHARPNESS_MIN)


def is_native_audio_mode(audio_mode: str) -> bool:
    return audio_mode in NATIVE_AUDIO_MODES


def native_instrument_for_audio_mode(audio_mode: str) -> str:
    # Keyboard mode still uses an internal soft tone, but the UI no longer
    # exposes individual patches as sound choices.
    return "bells"


def audio_mode_button_label(audio_mode: str) -> str:
    return AUDIO_MODE_BUTTON_LABELS.get(audio_mode, audio_mode.upper())


def tone_cache_key(
    note: str,
    octave: int,
    night: bool,
    sharpness: float,
    instrument: str = "bells",
) -> tuple[str, int, bool, int, str]:
    return (note, octave, night, round(clamp_sharpness(sharpness) * 100), instrument)


def app_tone_profile(sharpness: float, instrument: str = "bells") -> tuple[float, float, float, float]:
    amount = sharpness_amount(sharpness)
    crisp = amount ** 1.35
    profiles = {
        "bells": (0.72, 0.34, 0.008, 0.004, 0.44, 0.30, 0.62),
        "celesta": (0.64, 0.26, 0.018, 0.010, 0.36, 0.22, 0.48),
        "glockenspiel": (0.46, 0.22, 0.006, 0.003, 0.26, 0.18, 0.86),
        "harp": (0.76, 0.28, 0.012, 0.006, 0.46, 0.24, 0.32),
        "glass": (0.92, 0.26, 0.045, 0.020, 0.58, 0.26, 0.22),
        "soft_piano": (0.62, 0.24, 0.012, 0.005, 0.34, 0.20, 0.38),
    }
    base_duration, duration_cut, base_attack, attack_cut, base_release, release_cut, harmonic_base = profiles.get(
        instrument,
        profiles["bells"],
    )
    duration = base_duration - duration_cut * crisp
    attack = max(0.002, base_attack - attack_cut * crisp)
    release = max(0.035, base_release - release_cut * crisp)
    harmonic = harmonic_base * (0.55 + 0.65 * crisp)
    return duration, attack, release, harmonic


def keyboard_tone_profile(sharpness: float, instrument: str = "bells") -> tuple[float, float, float, float]:
    duration, attack, release, harmonic = app_tone_profile(sharpness, instrument)
    return duration + 0.18, attack, release + 0.08, harmonic


def make_app_tone_file(
    note: str,
    octave: int,
    night: bool,
    duration: float,
    attack: float,
    release: float,
    harmonic: float,
    volume: float,
    instrument: str = "bells",
) -> AudioPlayer | None:
    """Create one soft LumaScale tone WAV for a note and native instrument."""

    try:
        import numpy as np
    except ImportError:
        print("numpy is required for app tones and should install with pretty_midi.", file=sys.stderr)
        return None

    sample_count = round(duration * AUDIO_SAMPLE_RATE)
    timeline = np.linspace(0.0, duration, sample_count, endpoint=False, dtype=np.float32)
    frequency = note_to_frequency(note, octave)

    phase = 2.0 * np.pi * frequency * timeline
    if instrument == "celesta":
        decay = np.exp(-timeline * 3.0)
        shimmer = 1.0 + 0.018 * np.sin(2.0 * np.pi * 5.4 * timeline)
        tone = (
            0.82 * np.sin(phase * shimmer)
            + harmonic * 0.45 * np.sin(phase * 2.0)
            + harmonic * 0.18 * np.sin(phase * 3.01)
        ) * decay
    elif instrument == "glockenspiel":
        decay = np.exp(-timeline * 6.3)
        tone = (
            0.64 * np.sin(phase)
            + harmonic * 0.82 * np.sin(phase * 2.42)
            + harmonic * 0.44 * np.sin(phase * 3.78)
            + harmonic * 0.18 * np.sin(phase * 5.31)
        ) * decay
    elif instrument == "harp":
        decay = np.exp(-timeline * 3.8)
        pluck = np.sin(phase + 0.22 * np.sin(phase * 2.0))
        tone = (
            0.84 * pluck
            + harmonic * 0.30 * np.sin(phase * 2.0)
            + harmonic * 0.12 * np.sin(phase * 3.0)
        ) * decay
    elif instrument == "glass":
        decay = np.exp(-timeline * 1.8)
        shimmer = 1.0 + 0.010 * np.sin(2.0 * np.pi * 3.2 * timeline)
        tone = (
            0.90 * np.sin(phase * shimmer)
            + harmonic * 0.20 * np.sin(phase * 2.0)
            + harmonic * 0.10 * np.sin(phase * 2.98)
        ) * decay
    elif instrument == "soft_piano":
        decay = np.exp(-timeline * 4.4)
        tone = (
            0.78 * np.sin(phase)
            + harmonic * 0.42 * np.sin(phase * 2.0)
            + harmonic * 0.16 * np.sin(phase * 3.0)
            - harmonic * 0.08 * np.sin(phase * 4.0)
        ) * decay
    else:
        decay = np.exp(-timeline * 3.2)
        tone = (
            0.70 * np.sin(phase)
            + harmonic * 0.58 * np.sin(phase * 2.01)
            + harmonic * 0.30 * np.sin(phase * 3.11)
            + harmonic * 0.12 * np.sin(phase * 4.72)
        ) * decay

    max_tone = float(np.max(np.abs(tone))) if len(tone) else 0.0
    if max_tone > 0:
        tone = tone / max_tone

    envelope = np.ones(sample_count, dtype=np.float32)
    fade_samples = max(1, round(attack * AUDIO_SAMPLE_RATE))
    release_samples = max(fade_samples, round(release * AUDIO_SAMPLE_RATE))
    envelope[:fade_samples] = np.linspace(0.0, 1.0, fade_samples, dtype=np.float32)
    envelope[-release_samples:] = np.linspace(1.0, 0.0, release_samples, dtype=np.float32)

    mono = tone * envelope * volume
    stereo = np.column_stack((mono, mono))
    samples = np.ascontiguousarray(stereo * 32767, dtype=np.int16)

    AUDIO_CACHE_DIR.mkdir(exist_ok=True)
    suffix = "night" if night else "day"
    safe_note = note.lower().replace("_", "-")
    duration_ms = round(duration * 1000)
    attack_ms = round(attack * 1000)
    release_ms = round(release * 1000)
    harmonic_pct = round(harmonic * 100)
    volume_pct = round(volume * 100)
    instrument_safe = instrument.replace("_", "-")
    output_path = AUDIO_CACHE_DIR / (
        f"tone-{instrument_safe}-{safe_note}{octave}-{suffix}-{duration_ms}ms-"
        f"a{attack_ms}-r{release_ms}-h{harmonic_pct}-v{volume_pct}.wav"
    )
    with wave.open(str(output_path), "wb") as wav_file:
        wav_file.setnchannels(2)
        wav_file.setsampwidth(2)
        wav_file.setframerate(AUDIO_SAMPLE_RATE)
        wav_file.writeframes(samples.tobytes())

    return AudioPlayer(path=output_path, duration=duration)


def make_keyboard_tone_file(
    note: str,
    night: bool,
    sharpness: float,
    instrument: str = "bells",
) -> AudioPlayer | None:
    """Create one soft tone WAV for a keyboard preview note."""

    volume = 0.16 if night else 0.22
    duration, attack, release, harmonic = keyboard_tone_profile(sharpness, instrument)
    return make_app_tone_file(note, 4, night, duration, attack, release, harmonic, volume, instrument)


def make_keyboard_tones(
    night: bool,
    sharpness: float,
    instrument: str = "bells",
) -> dict[tuple[str, int, bool, int, str], AudioPlayer]:
    """Build short note sounds for keyboard mode."""

    tones: dict[tuple[str, int, bool, int, str], AudioPlayer] = {}
    for note in NOTE_ORDER:
        key = tone_cache_key(note, 4, night, sharpness, instrument)
        tone = make_keyboard_tone_file(note, night, sharpness, instrument)
        if tone is not None:
            tones[key] = tone
    return tones


def app_tone_octave(octave: int) -> int:
    """Clamp MIDI octaves to the small tone bank we pre-render for the app."""

    return max(min(APP_TONE_OCTAVES), min(max(APP_TONE_OCTAVES), octave))


def ring_octave(octave: int) -> int:
    """Clamp any played octave into the visible ring stack."""

    return max(min(RING_OCTAVES), min(max(RING_OCTAVES), octave))


def trigger_note(
    states: dict[str, ZoneState],
    note: str,
    octave: int,
    night: bool,
    ui: UIState | None = None,
    velocity: int = 96,
    octave_states: dict[tuple[str, int], ZoneState] | None = None,
) -> None:
    strength = velocity_to_strength(velocity)
    sensitivity = clamp_sensitivity(ui.sensitivity) if ui is not None else 1.0
    sensitivity_amount = (sensitivity - SENSITIVITY_MIN) / (SENSITIVITY_MAX - SENSITIVITY_MIN)
    bounce = sensitivity_amount ** 1.65
    pulse_response = 0.30 + 1.95 * bounce
    sustain_response = 0.70 - 0.26 * bounce
    pulse_floor = 0.64 - 0.58 * bounce
    intensity = apply_brightness_settings(octave_to_intensity(octave, note, night) * strength, ui)
    state = states[note]
    state.pulse_attack_speed = 8.0 + 54.0 * bounce
    state.pulse_release_speed = 3.2 + 23.0 * bounce
    state.pulse_decay_speed = 4.0 + 20.0 * bounce
    state.sustain_decay_speed = 1.0 + 3.8 * bounce
    state.sustain_smooth_speed = 3.0 + 10.5 * bounce
    state.target = max(state.target, intensity * sustain_response)
    state.pulse = min(state.pulse, intensity * pulse_floor)
    state.pulse_target = max(state.pulse_target, intensity * pulse_response)

    if octave_states is None:
        return
    ring_state = octave_states.get((note, ring_octave(octave)))
    if ring_state is None:
        return
    ring_state.pulse_attack_speed = state.pulse_attack_speed
    ring_state.pulse_release_speed = state.pulse_release_speed
    ring_state.pulse_decay_speed = state.pulse_decay_speed
    ring_state.sustain_decay_speed = state.sustain_decay_speed
    ring_state.sustain_smooth_speed = state.sustain_smooth_speed
    ring_state.target = max(ring_state.target, intensity * sustain_response)
    ring_state.pulse = min(ring_state.pulse, intensity * pulse_floor)
    ring_state.pulse_target = max(ring_state.pulse_target, intensity * pulse_response)


def update_glows(states: dict[str, ZoneState], dt: float) -> None:
    """Fade sustained glow and ease note-on pulses toward them."""

    for state in states.values():
        target_decay = math.exp(-state.sustain_decay_speed * dt)
        pulse_target_decay = math.exp(-state.pulse_decay_speed * dt)
        sustain_smoothing = 1.0 - math.exp(-state.sustain_smooth_speed * dt)
        state.target *= target_decay
        state.intensity += (state.target - state.intensity) * sustain_smoothing
        state.pulse_target *= pulse_target_decay

        pulse_speed = state.pulse_attack_speed if state.pulse_target > state.pulse else state.pulse_release_speed
        pulse_smoothing = 1.0 - math.exp(-pulse_speed * dt)
        state.pulse += (state.pulse_target - state.pulse) * pulse_smoothing

        if state.target < 0.003:
            state.target = 0.0
        if state.intensity < 0.003:
            state.intensity = 0.0
        if state.pulse_target < 0.003:
            state.pulse_target = 0.0
        if state.pulse < 0.003:
            state.pulse = 0.0


def blend_color(a: tuple[int, int, int], b: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    amount = max(0.0, min(1.0, amount))
    return tuple(round(a[index] + (b[index] - a[index]) * amount) for index in range(3))


def soften_color_for_night(note: str, color: tuple[int, int, int], night: bool) -> tuple[int, int, int]:
    if not night:
        return color
    if note in {"G", "G_SHARP"}:
        return (round(color[0] * 0.84), round(color[1] * 0.86), round(color[2] * 0.78))
    if note in {"A", "A_SHARP"}:
        return (round(color[0] * 0.82), round(color[1] * 0.82), round(color[2] * 0.74))
    return tuple(round(channel * 0.90) for channel in color)


def build_led_frame(states: dict[str, ZoneState], night: bool) -> LEDFrame:
    """Convert current screen state into a hardware-agnostic LED frame."""

    zones: list[LEDZone] = []
    for note in NOTE_ORDER:
        details = NOTE_MAP[note]
        color = soften_color_for_night(note, details["color"], night)
        zones.append(
            LEDZone(
                note="/".join(details["labels"]),
                pitch_class=details["pitch_class"],
                color=color,
                intensity=visible_zone_intensity(states[note]),
            )
        )
    return LEDFrame(timestamp=time.time(), zones=zones)


def draw_zone(
    screen: pygame.Surface,
    rect: pygame.Rect,
    note: str,
    intensity: float,
    night: bool,
    brightness: float = 1.0,
) -> None:
    background = NIGHT_BACKGROUND if night else BACKGROUND
    base_color = soften_color_for_night(note, NOTE_MAP[note]["color"], night)
    brightness = clamp_brightness(brightness)
    brightness_extra = max(0.0, brightness - 1.0)
    room_safety = 0.72 if night else 1.0
    visual_intensity = max(
        0.0,
        min(1.0, intensity * (1.18 + brightness * 0.62) * room_safety),
    )
    glow_strength = max(
        0.0,
        min(1.0, visual_intensity * (1.0 + brightness_extra * 0.55)),
    )

    # A low permanent tint teaches the note/color mapping even when inactive.
    resting_mix = (0.075 if not night else 0.04) + 0.035 * brightness_extra
    edge_glow = glow_strength ** 1.45
    active_mix = min(0.76, (0.30 + 0.24 * brightness_extra) * edge_glow)
    resting_tint = blend_color(background, base_color, resting_mix)
    active_tint = blend_color(resting_tint, base_color, active_mix)
    pygame.draw.rect(screen, active_tint, rect)

    if intensity > 0:
        glow_surface = pygame.Surface(rect.size, pygame.SRCALPHA)
        center_width = max(1, rect.width)
        center_height = max(1, rect.height - 86)

        # Layered translucent shapes create a soft LED bloom without hard cuts.
        halo_alpha = round((26 + 18 * brightness_extra) * edge_glow)
        pygame.draw.rect(
            glow_surface,
            (*base_color, min(120, halo_alpha)),
            pygame.Rect(0, 0, center_width, rect.height),
        )

        for layer in range(12):
            t = layer / 11
            inset_x = round(center_width * (0.02 + t * 0.30))
            inset_y = round(8 + t * 70)
            glow_rect = pygame.Rect(
                inset_x,
                inset_y,
                max(1, center_width - inset_x * 2),
                max(1, center_height - inset_y),
            )
            alpha = round(
                (18 + 196 * (t ** 2.20))
                * glow_strength
                * (1.0 + 0.48 * brightness_extra)
            )
            pygame.draw.rect(
                glow_surface,
                (*base_color, min(235, alpha)),
                glow_rect,
                border_radius=max(24, round(center_width * 0.18)),
            )

        core_width = max(1, round(center_width * (0.34 + 0.07 * min(1.0, brightness_extra))))
        core_height = max(1, center_height - 58)
        core_rect = pygame.Rect(0, 0, core_width, core_height)
        core_rect.center = (center_width // 2, rect.height // 2 - 10)
        core_alpha = round((156 + 120 * min(1.0, brightness_extra)) * glow_strength)
        pygame.draw.rect(
            glow_surface,
            (*base_color, min(245, core_alpha)),
            core_rect,
            border_radius=max(28, round(core_width * 0.30)),
        )

        hot_color = blend_color(base_color, (255, 252, 230), 0.18 + 0.12 * glow_strength)
        hot_width = max(1, round(core_width * 0.52))
        hot_rect = pygame.Rect(0, 0, hot_width, max(1, core_height - 52))
        hot_rect.center = (center_width // 2, rect.height // 2 - 10)
        hot_alpha = round((98 + 64 * min(1.0, brightness_extra)) * glow_strength)
        pygame.draw.rect(
            glow_surface,
            (*hot_color, min(160, hot_alpha)),
            hot_rect,
            border_radius=max(22, round(hot_width * 0.38)),
        )

        screen.blit(glow_surface, rect.topleft)

    draw_note_label(screen, note, (rect.centerx, rect.bottom - 30))


def annular_sector_points(
    center: tuple[int, int],
    inner_radius: float,
    outer_radius: float,
    start_angle: float,
    end_angle: float,
    steps: int = 18,
) -> list[tuple[int, int]]:
    """Build a clockwise annular sector polygon for the ring visualizer."""

    cx, cy = center
    points: list[tuple[int, int]] = []
    for index in range(steps + 1):
        angle = start_angle + (end_angle - start_angle) * (index / steps)
        points.append(
            (
                round(cx + math.cos(angle) * outer_radius),
                round(cy + math.sin(angle) * outer_radius),
            )
        )
    for index in range(steps, -1, -1):
        angle = start_angle + (end_angle - start_angle) * (index / steps)
        points.append(
            (
                round(cx + math.cos(angle) * inner_radius),
                round(cy + math.sin(angle) * inner_radius),
            )
        )
    return points


def ring_note_angles(note: str) -> tuple[float, float]:
    """Map chromatic keyboard order clockwise around the ring, C at top."""

    sector = (math.tau / len(NOTE_ORDER)) * 0.92
    center_angle = -math.pi / 2 + NOTE_MAP[note]["position"] * (math.tau / len(NOTE_ORDER))
    return center_angle - sector / 2, center_angle + sector / 2


def ring_layout_geometry(
    screen_size: tuple[int, int],
    ui: UIState | None,
) -> tuple[pygame.Rect, tuple[int, int], float, float, float, float]:
    """Return the shared ring geometry used by drawing and click hit-testing."""

    width, height = screen_size
    left_offset = sidebar_width(ui)
    visual_rect = pygame.Rect(left_offset, 0, max(1, width - left_offset), height)
    center = (
        visual_rect.left + visual_rect.width // 2,
        visual_rect.top + visual_rect.height // 2 - 2,
    )
    max_radius = max(80, min(visual_rect.width, visual_rect.height) * 0.44)
    ring_gap = max(4, max_radius * 0.018)
    inner_radius = max(34, max_radius * 0.22)
    ring_width = max(12, (max_radius - inner_radius - ring_gap * (len(RING_OCTAVES) - 1)) / len(RING_OCTAVES))
    return visual_rect, center, max_radius, ring_gap, inner_radius, ring_width


def spiral_pitch_index(note: str, octave: int) -> int:
    """Return a continuous chromatic index where B5 sits next to C6."""

    clamped_octave = ring_octave(octave)
    octave_index = RING_OCTAVES.index(clamped_octave)
    return octave_index * len(NOTE_ORDER) + NOTE_MAP[note]["position"]


def spiral_layout_geometry(
    screen_size: tuple[int, int],
    ui: UIState | None,
) -> tuple[pygame.Rect, tuple[int, int], float, float, float, float]:
    """Return geometry for a continuous octave spiral visualizer."""

    visual_rect, center, max_radius, _ring_gap, inner_radius, _ring_width = ring_layout_geometry(screen_size, ui)
    total_cells = len(RING_OCTAVES) * len(NOTE_ORDER)
    start_radius = max(64.0, inner_radius * 1.18, max_radius * 0.26)
    end_radius = max(start_radius + 80.0, max_radius * 0.91)
    radius_step = (end_radius - start_radius) / max(1, total_cells - 1)
    cell_radius = max(8.0, min(19.0, radius_step * 1.42))
    return visual_rect, center, start_radius, radius_step, end_radius, cell_radius


def spiral_cell_position(
    note: str,
    octave: int,
    center: tuple[int, int],
    start_radius: float,
    radius_step: float,
) -> tuple[tuple[int, int], float, float, int]:
    """Map one note/octave cell onto the chromatic spiral path."""

    pitch_index = spiral_pitch_index(note, octave)
    angle = -math.pi / 2 + pitch_index * (math.tau / len(NOTE_ORDER))
    radius = start_radius + pitch_index * radius_step
    point = (
        round(center[0] + math.cos(angle) * radius),
        round(center[1] + math.sin(angle) * radius),
    )
    return point, angle, radius, pitch_index


def spiral_cell_angles(note: str, octave: int, scale: float = 0.88) -> tuple[float, float]:
    """Return the angular span for one semitone cell along the spiral."""

    pitch_index = spiral_pitch_index(note, octave)
    step = math.tau / len(NOTE_ORDER)
    sector = step * scale
    center_angle = -math.pi / 2 + pitch_index * step
    return center_angle - sector / 2, center_angle + sector / 2


def spiral_ring_cell_depth(radius_step: float) -> float:
    """Choose a large readable cell depth while keeping octaves visually distinct."""

    return max(18.0, min(36.0, radius_step * 9.4))


def led_ring_layout_geometry(
    screen_size: tuple[int, int],
    ui: UIState | None,
) -> tuple[pygame.Rect, tuple[int, int], float, float]:
    """Return geometry for the note-even, 17-ring RGBW hardware preview."""

    width, height = screen_size
    left_offset = sidebar_width(ui)
    visual_rect = pygame.Rect(left_offset, 0, max(1, width - left_offset), height)
    center = (
        visual_rect.left + visual_rect.width // 2,
        visual_rect.top + visual_rect.height // 2 - 2,
    )
    max_radius = max(90, min(visual_rect.width, visual_rect.height) * 0.44)
    first_note_radius = max(20, max_radius * 0.13)
    ring_spacing = (max_radius - first_note_radius) / max(1, len(LED_RING_COUNTS) - 2)
    return visual_rect, center, max_radius, ring_spacing


def led_ring_radius(ring_index: int, max_radius: float, ring_spacing: float) -> float:
    """Map physical LED ring index to screen radius."""

    if ring_index <= 0:
        return 0.0
    first_note_radius = max(20, max_radius * 0.13)
    return first_note_radius + (ring_index - 1) * ring_spacing


def led2_layout_geometry(
    screen_size: tuple[int, int],
    ui: UIState | None,
) -> tuple[pygame.Rect, tuple[int, int], float, float, float]:
    """Return geometry for the simple 1 BPM + 60 note/octave LED preview."""

    visual_rect, center, max_radius, ring_gap, inner_radius, ring_width = ring_layout_geometry(screen_size, ui)
    cell_radius = inner_radius + ring_width * 0.54
    ring_step = ring_width + ring_gap
    return visual_rect, center, max_radius, cell_radius, ring_step


def led_rings_for_octave(octave: int) -> tuple[int, ...]:
    """Spread each visible octave across three physical note rings."""

    octave = ring_octave(octave)
    octave_index = RING_OCTAVES.index(octave)
    start = round(octave_index * len(LED_NOTE_RING_INDICES) / len(RING_OCTAVES))
    end = round((octave_index + 1) * len(LED_NOTE_RING_INDICES) / len(RING_OCTAVES))
    rings = LED_NOTE_RING_INDICES[start:end]
    if rings:
        return rings
    fallback = min(len(LED_NOTE_RING_INDICES) - 1, max(0, start))
    return (LED_NOTE_RING_INDICES[fallback],)


def led_octave_for_ring_index(ring_index: int) -> int | None:
    """Return the octave band represented by a physical LED ring."""

    for octave in RING_OCTAVES:
        if ring_index in led_rings_for_octave(octave):
            return octave
    return None


def note_from_visual_angle(dx: float, dy: float, require_sector: bool) -> str | None:
    """Map a point angle to the same chromatic positions as the ring visualizer."""

    step = math.tau / len(NOTE_ORDER)
    sector_width = step * 0.92
    normalized_angle = (math.atan2(dy, dx) + math.pi / 2) % math.tau
    note_index = round(normalized_angle / step) % len(NOTE_ORDER)
    if require_sector:
        note_center = note_index * step
        angle_delta = ((normalized_angle - note_center + math.pi) % math.tau) - math.pi
        if abs(angle_delta) > sector_width / 2:
            return None
    return NOTE_ORDER[note_index]


def visual_cell_at(
    pos: tuple[int, int],
    screen_size: tuple[int, int],
    ui: UIState,
) -> tuple[str, int] | None:
    """Return the note and octave represented by a clicked visual cell."""

    visual_rect, center, _, ring_gap, inner_radius, ring_width = ring_layout_geometry(screen_size, ui)
    if not visual_rect.collidepoint(pos):
        return None

    if ui.visual_mode == "bars":
        zone_width = visual_rect.width / len(NOTE_ORDER)
        note_index = int((pos[0] - visual_rect.left) / max(1.0, zone_width))
        note_index = max(0, min(len(NOTE_ORDER) - 1, note_index))
        return NOTE_ORDER[note_index], 4

    if ui.visual_mode == "spiral_ring":
        _, spiral_center, start_radius, radius_step, _end_radius, cell_radius = spiral_layout_geometry(screen_size, ui)
        cell_depth = spiral_ring_cell_depth(radius_step)
        dx = pos[0] - spiral_center[0]
        dy = pos[1] - spiral_center[1]
        distance = math.hypot(dx, dy)
        click_angle = math.atan2(dy, dx)
        sector_half_width = (math.tau / len(NOTE_ORDER)) * 0.86 / 2
        closest_cell: tuple[str, int] | None = None
        closest_score = float("inf")
        for octave in RING_OCTAVES:
            for note in NOTE_ORDER:
                _point, center_angle, radius, _index = spiral_cell_position(note, octave, spiral_center, start_radius, radius_step)
                angle_delta = ((click_angle - center_angle + math.pi) % math.tau) - math.pi
                radial_delta = abs(distance - radius)
                if abs(angle_delta) <= sector_half_width and radial_delta <= cell_depth * 0.58:
                    return note, octave
                score = radial_delta + abs(angle_delta) * max(radius, 1.0)
                if score < closest_score:
                    closest_score = score
                    closest_cell = (note, octave)
        if closest_cell is None or closest_score > max(28.0, cell_depth * 1.95):
            return None
        return closest_cell

    if ui.visual_mode == "spiral":
        _, spiral_center, start_radius, radius_step, _end_radius, cell_radius = spiral_layout_geometry(screen_size, ui)
        hit_radius = cell_radius
        closest_cell: tuple[str, int] | None = None
        closest_distance = float("inf")
        for octave in RING_OCTAVES:
            for note in NOTE_ORDER:
                point, _angle, _radius, _index = spiral_cell_position(note, octave, spiral_center, start_radius, radius_step)
                distance = math.hypot(pos[0] - point[0], pos[1] - point[1])
                if distance < closest_distance:
                    closest_distance = distance
                    closest_cell = (note, octave)
        if closest_cell is None or closest_distance > max(18.0, hit_radius * 1.85):
            return None
        return closest_cell

    if ui.visual_mode == "led2":
        _, led_center, _, first_radius, ring_step = led2_layout_geometry(screen_size, ui)
        dx = pos[0] - led_center[0]
        dy = pos[1] - led_center[1]
        distance = math.hypot(dx, dy)
        clicked_octave: int | None = None
        nearest_delta = float("inf")
        for octave_index, octave in enumerate(RING_OCTAVES):
            radius = first_radius + octave_index * ring_step
            delta = abs(distance - radius)
            if delta < nearest_delta:
                nearest_delta = delta
                clicked_octave = octave
        if clicked_octave is None or nearest_delta > max(16.0, ring_step * 0.26):
            return None
        note = note_from_visual_angle(dx, dy, require_sector=False)
        if note is None:
            return None
        return note, clicked_octave

    if ui.visual_mode == "leds":
        _, led_center, max_radius, ring_spacing = led_ring_layout_geometry(screen_size, ui)
        dx = pos[0] - led_center[0]
        dy = pos[1] - led_center[1]
        distance = math.hypot(dx, dy)
        nearest_ring: int | None = None
        nearest_delta = float("inf")
        for ring_index in LED_NOTE_RING_INDICES:
            radius = led_ring_radius(ring_index, max_radius, ring_spacing)
            delta = abs(distance - radius)
            if delta < nearest_delta:
                nearest_delta = delta
                nearest_ring = ring_index
        if nearest_ring is None or nearest_delta > max(12.0, ring_spacing * 0.40):
            return None
        octave = led_octave_for_ring_index(nearest_ring)
        note = note_from_visual_angle(dx, dy, require_sector=False)
        if octave is None or note is None:
            return None
        return note, octave

    dx = pos[0] - center[0]
    dy = pos[1] - center[1]
    distance = math.hypot(dx, dy)
    clicked_octave: int | None = None
    for octave_index, octave in enumerate(RING_OCTAVES):
        ring_inner = inner_radius + octave_index * (ring_width + ring_gap)
        ring_outer = ring_inner + ring_width
        if ring_inner <= distance <= ring_outer:
            clicked_octave = octave
            break
    if clicked_octave is None:
        return None

    note = note_from_visual_angle(dx, dy, require_sector=True)
    if note is None:
        return None
    return note, clicked_octave


def draw_ring_segment(
    surface: pygame.Surface,
    center: tuple[int, int],
    note: str,
    inner_radius: float,
    outer_radius: float,
    intensity: float,
    night: bool,
    brightness: float,
) -> None:
    base_color = soften_color_for_night(note, NOTE_MAP[note]["color"], night)
    brightness = clamp_brightness(brightness)
    brightness_extra = max(0.0, brightness - 1.0)
    visual_intensity = max(0.0, min(1.0, intensity * (0.68 + brightness * 0.16)))
    glow_strength = max(0.0, min(1.0, visual_intensity * (1.0 + brightness_extra * 0.20)))
    is_accidental = note in ACCIDENTAL_NOTE_NAMES
    resting_alpha = 32 if not night else 22
    resting_alpha += 8 if not is_accidental else 2
    start_angle, end_angle = ring_note_angles(note)
    fill_points = annular_sector_points(center, inner_radius, outer_radius, start_angle, end_angle, steps=20)

    # Use the debugger's ring color model here: the active cell itself becomes
    # solid, and glow/border are secondary accents.
    if glow_strength > 0.02:
        for expand, alpha in ((20, 12), (12, 22), (5, 34)):
            glow_points = annular_sector_points(
                center,
                max(2, inner_radius - expand * 0.25),
                outer_radius + expand,
                start_angle,
                end_angle,
                steps=18,
            )
            pygame.draw.polygon(
                surface,
                (*base_color, round(alpha * glow_strength)),
                glow_points,
            )

    if glow_strength > 0.015:
        active_amount = glow_strength ** 0.72
        dim_amount = 0.64 if not is_accidental else 0.72
        dim_color = blend_color(base_color, (10, 12, 18), dim_amount)
        fill_color = blend_color(dim_color, base_color, 0.20 + 0.80 * active_amount)
        if glow_strength > 0.72:
            fill_color = blend_color(fill_color, (255, 248, 224), 0.08 * glow_strength)
        fill_alpha = 255
    else:
        fill_color = base_color if not is_accidental else blend_color(base_color, (16, 18, 24), 0.18)
        fill_alpha = resting_alpha
    pygame.draw.polygon(surface, (*fill_color, fill_alpha), fill_points)

    if glow_strength > 0.10:
        solid_color = blend_color(fill_color, (255, 248, 224), 0.04 + 0.08 * glow_strength)
        solid_points = annular_sector_points(
            center,
            inner_radius + max(1.0, (outer_radius - inner_radius) * 0.025),
            outer_radius - max(1.0, (outer_radius - inner_radius) * 0.025),
            start_angle + 0.010,
            end_angle - 0.010,
            steps=18,
        )
        pygame.draw.polygon(surface, (*solid_color, 255), solid_points)

    border_color = (18, 22, 31, 96) if glow_strength > 0.08 else (96, 105, 128, 46)
    pygame.draw.lines(surface, border_color, True, fill_points, 1)


def draw_ring_note_family_glow(
    surface: pygame.Surface,
    center: tuple[int, int],
    note: str,
    inner_radius: float,
    outer_radius: float,
    intensity: float,
    night: bool,
    brightness: float,
) -> None:
    """Draw a soft all-octave aura for the active note name."""

    if intensity <= 0.012:
        return

    base_color = soften_color_for_night(note, NOTE_MAP[note]["color"], night)
    brightness = clamp_brightness(brightness)
    glow_strength = max(0.0, min(1.0, intensity * (0.70 + brightness * 0.20)))
    start_angle, end_angle = ring_note_angles(note)
    sector_mid = (start_angle + end_angle) / 2
    sector_width = end_angle - start_angle

    # Wide, low-alpha passes read as a fuzzy halo around the full note wedge.
    for expand, angle_pad, alpha in (
        (36, 0.052, 12),
        (23, 0.036, 20),
        (10, 0.020, 30),
    ):
        points = annular_sector_points(
            center,
            max(2, inner_radius - expand * 0.18),
            outer_radius + expand,
            sector_mid - sector_width / 2 - angle_pad,
            sector_mid + sector_width / 2 + angle_pad,
            steps=26,
        )
        pygame.draw.polygon(
            surface,
            (*base_color, round(alpha * glow_strength)),
            points,
        )

    # A very light center wash ties the octave cells together without replacing
    # the exact active octave cell.
    wash_points = annular_sector_points(
        center,
        inner_radius,
        outer_radius,
        start_angle + 0.010,
        end_angle - 0.010,
        steps=24,
    )
    pygame.draw.polygon(
        surface,
        (*blend_color(base_color, (255, 248, 224), 0.05), round(28 * glow_strength)),
        wash_points,
    )


def metronome_pulse_amount(elapsed: float | None, bpm: float | None, playing: bool) -> float:
    """Return a rounded beat pulse that breathes instead of flashing."""

    if bpm is None or elapsed is None or bpm <= 0:
        return 0.0
    beat_phase = (elapsed * max(20.0, bpm) / 60.0) % 1.0
    smooth_wave = max(0.0, 0.5 + 0.5 * math.cos(math.tau * beat_phase))
    pulse = smooth_wave ** 1.35
    if not playing:
        pulse *= 0.24
    return max(0.0, min(1.0, pulse))


def draw_metronome_bulb(
    screen: pygame.Surface,
    center: tuple[int, int],
    radius: float,
    active_midi: ActiveMidiPlayback | None,
    night: bool,
) -> None:
    """Draw a soft white center well pulsing at the current song BPM."""

    bpm = active_midi.bpm * clamp_tempo(active_midi.tempo) if active_midi is not None else None
    elapsed = playback_elapsed(active_midi) if active_midi is not None else None
    playing = active_midi is not None and not active_midi.paused
    pulse = metronome_pulse_amount(elapsed, bpm, playing)

    well_radius = max(24, round(radius - 8))
    glow_radius = round(well_radius * (2.05 + 0.34 * pulse))
    warm = (232, 246, 255) if not night else (168, 192, 210)
    hot = (255, 255, 255) if not night else (228, 242, 255)
    ember = (52, 64, 78) if not night else (28, 38, 50)
    base_glow = 0.42 if active_midi is not None else 0.13
    glow_strength = max(0.0, min(1.0, base_glow + pulse * 0.52))

    glow_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    for amount, alpha in ((1.18, 16), (0.86, 30), (0.58, 52), (0.34, 72)):
        pygame.draw.circle(
            glow_surface,
            (*warm, round(alpha * glow_strength)),
            center,
            max(1, round(glow_radius * amount)),
        )
    screen.blit(glow_surface, (0, 0))

    shell = (10, 13, 20) if not night else (5, 8, 13)
    shell_border = (62, 74, 92) if not night else (40, 52, 68)
    pygame.draw.circle(screen, shell, center, well_radius + 5)
    pygame.draw.circle(screen, shell_border, center, well_radius + 5, width=1)

    core_radius = round(well_radius * (0.80 + 0.13 * pulse))
    fill_color = blend_color(ember, warm, 0.34 + 0.50 * glow_strength)
    pygame.draw.circle(screen, fill_color, center, core_radius)
    pygame.draw.circle(
        screen,
        blend_color(warm, hot, 0.34 + 0.30 * pulse),
        center,
        max(5, round(core_radius * (0.40 + 0.06 * pulse))),
    )
    pygame.draw.circle(screen, hot, center, max(2, round(core_radius * 0.13)))
    pygame.draw.circle(screen, (116, 130, 148) if not night else (76, 94, 112), center, core_radius, width=1)


def draw_spiral_visualizer(
    screen: pygame.Surface,
    octave_states: dict[tuple[str, int], ZoneState],
    night: bool,
    ui: UIState | None,
    active_midi: ActiveMidiPlayback | None = None,
) -> None:
    """Draw a chromatic LED-style spiral where every semitone stays adjacent."""

    brightness = clamp_brightness(ui.brightness if ui is not None else 1.0)
    _visual_rect, center, start_radius, radius_step, end_radius, cell_radius = spiral_layout_geometry(screen.get_size(), ui)
    brightness_extra = max(0.0, brightness - 1.0)
    glow_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    trail_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)

    board_radius = round(end_radius + cell_radius * 2.8)
    pygame.draw.circle(screen, (7, 9, 14) if not night else (3, 5, 9), center, board_radius)

    def cell_amount(note: str, octave: int) -> float:
        state = octave_states.get((note, octave))
        return visible_zone_intensity(state) if state is not None else 0.0

    path_points: list[tuple[int, int]] = []
    ordered_cells: list[tuple[str, int, tuple[int, int], float]] = []
    for octave in RING_OCTAVES:
        for note in NOTE_ORDER:
            point, _angle, _radius, _index = spiral_cell_position(note, octave, center, start_radius, radius_step)
            ordered_cells.append((note, octave, point, cell_amount(note, octave)))
            path_points.append(point)

    for segment_index in range(len(path_points) - 1):
        note = ordered_cells[segment_index][0]
        next_note = ordered_cells[segment_index + 1][0]
        color = blend_color(NOTE_MAP[note]["color"], NOTE_MAP[next_note]["color"], 0.45)
        pygame.draw.line(trail_surface, (*color, 18 if not night else 12), path_points[segment_index], path_points[segment_index + 1], 2)

    for note in NOTE_ORDER:
        base_color = soften_color_for_night(note, NOTE_MAP[note]["color"], night)
        family_amount = max(cell_amount(note, octave) for octave in RING_OCTAVES)
        family_points = [
            spiral_cell_position(note, octave, center, start_radius, radius_step)[0]
            for octave in RING_OCTAVES
        ]
        if len(family_points) > 1:
            idle_alpha = 10 if not night else 7
            active_alpha = round((26 + 34 * brightness_extra) * (family_amount ** 0.64))
            pygame.draw.lines(trail_surface, (*base_color, idle_alpha + active_alpha), False, family_points, max(1, round(cell_radius * 0.34)))
            if family_amount > 0.02:
                pygame.draw.lines(
                    glow_surface,
                    (*base_color, round(42 * (family_amount ** 0.70))),
                    False,
                    family_points,
                    max(3, round(cell_radius * 1.05)),
                )

    screen.blit(trail_surface, (0, 0))

    for note, octave, point, amount in ordered_cells:
        base_color = soften_color_for_night(note, NOTE_MAP[note]["color"], night)
        family_amount = max(cell_amount(note, family_octave) for family_octave in RING_OCTAVES)
        exact_amount = 0.0
        if amount > 0.001:
            exact_amount = max(0.0, min(1.0, (amount * (0.96 + brightness * 0.34)) ** 0.68))
        family_visual = max(0.0, min(0.10, family_amount * 0.065))
        visual_amount = max(family_visual, exact_amount)

        if visual_amount > 0.015:
            bloom = visual_amount ** 0.74
            for radius_scale, alpha in ((4.1, 18), (2.7, 34), (1.55, 60)):
                pygame.draw.circle(
                    glow_surface,
                    (*base_color, round(alpha * bloom)),
                    point,
                    max(1, round(cell_radius * radius_scale)),
                )

        idle_mix = 0.12 if not night else 0.075
        fill = blend_color((12, 15, 22), base_color, idle_mix + visual_amount * 0.78)
        if exact_amount > 0.05:
            fill = blend_color(fill, (255, 248, 226), min(0.22, 0.04 + exact_amount * 0.16))
        pygame.draw.circle(screen, fill, point, round(cell_radius))
        border_mix = 0.18 + 0.52 * visual_amount
        pygame.draw.circle(screen, blend_color((58, 66, 82), base_color, border_mix), point, round(cell_radius), width=1)
        if exact_amount > 0.08:
            hot_radius = max(2, round(cell_radius * (0.30 + 0.25 * exact_amount)))
            pygame.draw.circle(screen, blend_color(base_color, (255, 255, 238), 0.56), point, hot_radius)

    screen.blit(glow_surface, (0, 0))

    text_muted = (132, 142, 164) if not night else (83, 94, 120)
    text_primary = (204, 212, 228) if not night else (151, 161, 184)
    for octave in RING_OCTAVES:
        point, _angle, _radius, _index = spiral_cell_position("C", octave, center, start_radius, radius_step)
        label = f"O{octave}"
        draw_text(screen, label, (point[0] + round(cell_radius * 1.25), point[1] - 5), text_muted, scale=1, max_width=36)

    label_radius = end_radius + cell_radius * 3.2
    for note in NOTE_ORDER:
        angle = -math.pi / 2 + NOTE_MAP[note]["position"] * (math.tau / len(NOTE_ORDER))
        label = "/".join(NOTE_MAP[note]["labels"])
        scale = 1 if note in ACCIDENTAL_NOTE_NAMES else 2
        label_x = round(center[0] + math.cos(angle) * label_radius - text_width(label, scale) / 2)
        label_y = round(center[1] + math.sin(angle) * label_radius - 5 * scale)
        draw_text(screen, label, (label_x, label_y), text_primary, scale=scale, max_width=70)

    draw_metronome_bulb(screen, center, start_radius * 0.66, active_midi, night)


def draw_spiral_ring_cell(
    surface: pygame.Surface,
    center: tuple[int, int],
    note: str,
    octave: int,
    start_radius: float,
    radius_step: float,
    cell_depth: float,
    intensity: float,
    night: bool,
    brightness: float,
) -> None:
    """Draw one large ring-style cell on the continuous chromatic spiral."""

    base_color = soften_color_for_night(note, NOTE_MAP[note]["color"], night)
    brightness = clamp_brightness(brightness)
    brightness_extra = max(0.0, brightness - 1.0)
    visual_intensity = max(0.0, min(1.0, intensity * (0.68 + brightness * 0.16)))
    glow_strength = max(0.0, min(1.0, visual_intensity * (1.0 + brightness_extra * 0.20)))
    _point, _angle, radius, _index = spiral_cell_position(note, octave, center, start_radius, radius_step)
    inner_radius = max(8.0, radius - cell_depth * 0.50)
    outer_radius = radius + cell_depth * 0.50
    start_angle, end_angle = spiral_cell_angles(note, octave, scale=0.86)
    points = annular_sector_points(center, inner_radius, outer_radius, start_angle, end_angle, steps=20)
    is_accidental = note in ACCIDENTAL_NOTE_NAMES
    resting_alpha = 28 if not night else 20
    resting_alpha += 8 if not is_accidental else 2

    if glow_strength > 0.02:
        for expand, alpha in ((cell_depth * 0.72, 10), (cell_depth * 0.42, 20), (cell_depth * 0.18, 34)):
            glow_points = annular_sector_points(
                center,
                max(4.0, inner_radius - expand * 0.28),
                outer_radius + expand,
                start_angle - 0.006,
                end_angle + 0.006,
                steps=20,
            )
            pygame.draw.polygon(surface, (*base_color, round(alpha * glow_strength)), glow_points)

    if glow_strength > 0.015:
        active_amount = glow_strength ** 0.72
        dim_color = blend_color(base_color, (10, 12, 18), 0.64 if not is_accidental else 0.72)
        fill_color = blend_color(dim_color, base_color, 0.20 + 0.80 * active_amount)
        if glow_strength > 0.72:
            fill_color = blend_color(fill_color, (255, 248, 224), 0.08 * glow_strength)
        fill_alpha = 255
    else:
        fill_color = base_color if not is_accidental else blend_color(base_color, (16, 18, 24), 0.18)
        fill_alpha = resting_alpha
    pygame.draw.polygon(surface, (*fill_color, fill_alpha), points)

    if glow_strength > 0.10:
        solid_points = annular_sector_points(
            center,
            inner_radius + max(1.0, cell_depth * 0.035),
            outer_radius - max(1.0, cell_depth * 0.035),
            start_angle + 0.010,
            end_angle - 0.010,
            steps=18,
        )
        pygame.draw.polygon(surface, (*blend_color(fill_color, (255, 248, 224), 0.04 + 0.08 * glow_strength), 255), solid_points)

    border = (13, 17, 24, 110) if glow_strength > 0.08 else (86, 96, 120, 48)
    pygame.draw.lines(surface, border, True, points, 1)


def draw_spiral_ring_visualizer(
    screen: pygame.Surface,
    octave_states: dict[tuple[str, int], ZoneState],
    night: bool,
    ui: UIState | None,
    active_midi: ActiveMidiPlayback | None = None,
) -> None:
    """Draw large filled cells in a continuous chromatic spiral."""

    brightness = clamp_brightness(ui.brightness if ui is not None else 1.0)
    _visual_rect, center, start_radius, radius_step, end_radius, _cell_radius = spiral_layout_geometry(screen.get_size(), ui)
    cell_depth = spiral_ring_cell_depth(radius_step)
    board_radius = round(end_radius + cell_depth * 1.42)
    screen_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    trail_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    pygame.draw.circle(screen, (7, 9, 14) if not night else (3, 5, 9), center, board_radius)

    def cell_amount(note: str, octave: int) -> float:
        state = octave_states.get((note, octave))
        return visible_zone_intensity(state) if state is not None else 0.0

    path_points: list[tuple[int, int]] = []
    for octave in RING_OCTAVES:
        for note in NOTE_ORDER:
            path_points.append(spiral_cell_position(note, octave, center, start_radius, radius_step)[0])
    for start, end in zip(path_points, path_points[1:]):
        pygame.draw.line(trail_surface, (120, 130, 156, 20 if not night else 13), start, end, max(1, round(cell_depth * 0.08)))

    for note in NOTE_ORDER:
        base_color = soften_color_for_night(note, NOTE_MAP[note]["color"], night)
        family_amount = max(cell_amount(note, octave) for octave in RING_OCTAVES)
        family_points = [
            spiral_cell_position(note, octave, center, start_radius, radius_step)[0]
            for octave in RING_OCTAVES
        ]
        pygame.draw.lines(
            trail_surface,
            (*base_color, 10 + round(30 * (family_amount ** 0.64))),
            False,
            family_points,
            max(1, round(cell_depth * 0.20)),
        )

    screen.blit(trail_surface, (0, 0))

    for octave in RING_OCTAVES:
        for note in NOTE_ORDER:
            draw_spiral_ring_cell(
                screen_surface,
                center,
                note,
                octave,
                start_radius,
                radius_step,
                cell_depth,
                cell_amount(note, octave),
                night,
                brightness,
            )
    screen.blit(screen_surface, (0, 0))

    text_muted = (132, 142, 164) if not night else (83, 94, 120)
    text_primary = (204, 212, 228) if not night else (151, 161, 184)
    for octave in RING_OCTAVES:
        point, _angle, _radius, _index = spiral_cell_position("C", octave, center, start_radius, radius_step)
        draw_text(screen, f"O{octave}", (point[0] + round(cell_depth * 0.35), point[1] - 5), text_muted, scale=1, max_width=36)

    label_radius = end_radius + cell_depth * 1.62
    for note in NOTE_ORDER:
        angle = -math.pi / 2 + NOTE_MAP[note]["position"] * (math.tau / len(NOTE_ORDER))
        label = "/".join(NOTE_MAP[note]["labels"])
        scale = 1 if note in ACCIDENTAL_NOTE_NAMES else 2
        label_x = round(center[0] + math.cos(angle) * label_radius - text_width(label, scale) / 2)
        label_y = round(center[1] + math.sin(angle) * label_radius - 5 * scale)
        draw_text(screen, label, (label_x, label_y), text_primary, scale=scale, max_width=70)

    draw_metronome_bulb(screen, center, start_radius * 0.66, active_midi, night)


def draw_ring_visualizer(
    screen: pygame.Surface,
    octave_states: dict[tuple[str, int], ZoneState],
    night: bool,
    ui: UIState | None,
    active_midi: ActiveMidiPlayback | None = None,
) -> None:
    """Draw chromatic note sectors with lower octaves inside and higher outside."""

    brightness = ui.brightness if ui is not None else 1.0
    _, center, max_radius, ring_gap, inner_radius, ring_width = ring_layout_geometry(screen.get_size(), ui)

    family_underlay_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    glow_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    outer_ring_radius = inner_radius + (len(RING_OCTAVES) - 1) * (ring_width + ring_gap) + ring_width
    family_overlay_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    for note in NOTE_ORDER:
        family_intensity = max(
            visible_zone_intensity(octave_states.get((note, octave)))
            for octave in RING_OCTAVES
        )
        draw_ring_note_family_glow(
            family_underlay_surface,
            center,
            note,
            inner_radius,
            outer_ring_radius,
            family_intensity,
            night,
            brightness,
        )

    for octave_index, octave in enumerate(RING_OCTAVES):
        ring_inner = inner_radius + octave_index * (ring_width + ring_gap)
        ring_outer = ring_inner + ring_width
        for note in NOTE_ORDER:
            state = octave_states.get((note, octave))
            intensity = visible_zone_intensity(state) if state is not None else 0.0
            draw_ring_segment(
                glow_surface,
                center,
                note,
                ring_inner,
                ring_outer,
                intensity,
                night,
                brightness,
            )

    for note in NOTE_ORDER:
        family_intensity = max(
            visible_zone_intensity(octave_states.get((note, octave)))
            for octave in RING_OCTAVES
        )
        draw_ring_note_family_glow(
            family_overlay_surface,
            center,
            note,
            inner_radius,
            outer_ring_radius,
            family_intensity * 0.30,
            night,
            brightness,
        )

    screen.blit(family_underlay_surface, (0, 0))
    screen.blit(glow_surface, (0, 0))
    screen.blit(family_overlay_surface, (0, 0))

    text_muted = (111, 121, 146) if not night else (77, 86, 110)
    text_primary = (204, 212, 228) if not night else (151, 161, 184)
    for octave_index, octave in enumerate(RING_OCTAVES):
        ring_inner = inner_radius + octave_index * (ring_width + ring_gap)
        label_radius = ring_inner + ring_width / 2
        draw_text(
            screen,
            f"O{octave}",
            (round(center[0] - 12), round(center[1] - label_radius - 4)),
            text_muted,
            scale=1,
        )

    label_radius = max_radius + 22
    for note in NOTE_ORDER:
        start_angle, end_angle = ring_note_angles(note)
        angle = (start_angle + end_angle) / 2
        label = "/".join(NOTE_MAP[note]["labels"])
        scale = 1 if note in ACCIDENTAL_NOTE_NAMES else 2
        label_x = round(center[0] + math.cos(angle) * label_radius - text_width(label, scale) / 2)
        label_y = round(center[1] + math.sin(angle) * label_radius - 5 * scale)
        draw_text(screen, label, (label_x, label_y), text_primary, scale=scale, max_width=70)

    draw_metronome_bulb(screen, center, inner_radius, active_midi, night)


def draw_led_package(
    screen: pygame.Surface,
    glow_surface: pygame.Surface | None,
    center: tuple[int, int],
    size: int,
    color: tuple[int, int, int],
    intensity: float,
    night: bool,
) -> None:
    """Draw one RGBW package from the LED hardware preview."""

    intensity = max(0.0, min(1.0, intensity))
    resting_glow = 0.030 if not night else 0.020
    glow_amount = max(intensity, resting_glow)
    active_amount = max(0.0, min(1.0, intensity))
    is_idle = intensity <= 0.015
    if glow_surface is not None and is_idle:
        # Idle LEDs get a tiny color halo so the note regions are visible
        # before they are struck, without becoming filled wedges.
        for radius, alpha in ((size * 1.55, 1), (size * 1.00, 2)):
            pygame.draw.circle(
                glow_surface,
                (*color, alpha if not night else 1),
                center,
                max(1, round(radius)),
            )
    elif glow_surface is not None and glow_amount > 0.015:
        # Real LEDs bloom with a bright core and a long, low-alpha falloff.
        # Many faint rings look softer than a few large filled circles.
        bloom = glow_amount ** 0.95
        max_radius = size * (1.18 + 1.08 * glow_amount)
        max_alpha = 230 if not night else 150
        steps = 14
        for step in range(steps, 0, -1):
            edge = step / steps
            radius = max(1, round(max_radius * edge))
            falloff = (1.0 - edge) ** 2.15
            alpha = round((1 + max_alpha * falloff) * bloom)
            if alpha <= 0:
                continue
            glow_color = blend_color(color, (255, 248, 224), 0.12 + 0.58 * (1.0 - edge) * glow_amount)
            pygame.draw.circle(
                glow_surface,
                (*glow_color, min(230, alpha)),
                center,
                radius,
            )

    if is_idle:
        package_base = (112, 121, 119) if not night else (54, 61, 63)
    else:
        package_base = (198, 197, 184) if not night else (126, 129, 122)
    powered = active_amount ** 0.60
    package_mix = 0.028 if is_idle else 0.105 + 0.55 * powered
    package_lit = blend_color(package_base, color, package_mix)
    package_rect = pygame.Rect(0, 0, size, size)
    package_rect.center = center
    pygame.draw.rect(screen, package_lit, package_rect, border_radius=max(2, size // 4))
    border_color = (37, 43, 43) if is_idle else (56, 59, 55)
    pygame.draw.rect(screen, border_color, package_rect, width=1, border_radius=max(2, size // 4))

    if is_idle:
        pad_color = (112, 112, 103) if not night else (68, 72, 70)
    else:
        pad_color = (216, 181, 104) if not night else (154, 126, 75)
    pad_width = max(1, size // 5)
    pygame.draw.rect(
        screen,
        pad_color,
        pygame.Rect(package_rect.left + 1, package_rect.centery - pad_width // 2, max(1, size // 4), pad_width),
        border_radius=1,
    )
    pygame.draw.rect(
        screen,
        pad_color,
        pygame.Rect(package_rect.right - max(1, size // 4) - 1, package_rect.centery - pad_width // 2, max(1, size // 4), pad_width),
        border_radius=1,
    )

    diode_size = max(2, round(size * (0.34 + 0.24 * powered)))
    diode_rect = pygame.Rect(0, 0, diode_size, diode_size)
    diode_rect.center = center
    if is_idle:
        diode_base = (154, 164, 158) if not night else (83, 91, 88)
    else:
        diode_base = (238, 232, 204) if not night else (174, 166, 135)
    diode_mix = 0.045 if is_idle else 0.135 + 0.78 * powered
    diode_color = blend_color(diode_base, color, diode_mix)
    pygame.draw.rect(screen, diode_color, diode_rect, border_radius=max(1, diode_size // 3))
    if intensity > 0.06:
        hot_rect = diode_rect.inflate(-max(1, diode_size // 3), -max(1, diode_size // 3))
        pygame.draw.rect(
            screen,
            blend_color(color, (255, 250, 224), 0.62 + 0.28 * active_amount),
            hot_rect,
            border_radius=2,
        )
        sparkle_radius = max(1, round(size * (0.11 + 0.07 * active_amount)))
        pygame.draw.circle(
            screen,
            blend_color(color, (255, 255, 238), 0.84),
            (center[0] - max(1, size // 8), center[1] - max(1, size // 8)),
            sparkle_radius,
        )


def draw_led_metronome_pixel(
    screen: pygame.Surface,
    glow_surface: pygame.Surface | None,
    center: tuple[int, int],
    size: int,
    active_midi: ActiveMidiPlayback | None,
    night: bool,
) -> None:
    """Draw one physical LED that belongs to the BPM pulse group."""

    bpm = active_midi.bpm * clamp_tempo(active_midi.tempo) if active_midi is not None else None
    elapsed = playback_elapsed(active_midi) if active_midi is not None else None
    playing = active_midi is not None and not active_midi.paused
    pulse = metronome_pulse_amount(elapsed, bpm, playing)
    warm = (232, 246, 255) if not night else (168, 192, 210)
    intensity = 0.20 + 0.80 * pulse if active_midi is not None else 0.12
    draw_led_package(screen, glow_surface, center, size, warm, intensity, night)


def draw_led_note_region_wash(
    surface: pygame.Surface,
    center: tuple[int, int],
    max_radius: float,
    ring_spacing: float,
    octave_states: dict[tuple[str, int], ZoneState],
    night: bool,
) -> None:
    """Draw a faint always-on color map behind the hardware LED pixels."""

    first_note_ring = LED_NOTE_RING_INDICES[0] if LED_NOTE_RING_INDICES else 1
    inner_radius = max(8.0, led_ring_radius(first_note_ring, max_radius, ring_spacing) - ring_spacing * 0.62)
    outer_radius = max_radius + ring_spacing * 0.42
    separator_inner = inner_radius + ring_spacing * 0.15
    separator_outer = outer_radius - ring_spacing * 0.10
    resting_alpha = 1 if not night else 1
    separator_alpha = 4 if not night else 3

    for note in NOTE_ORDER:
        base_color = soften_color_for_night(note, NOTE_MAP[note]["color"], night)
        family_intensity = max(
            visible_zone_intensity(octave_states.get((note, octave)))
            for octave in RING_OCTAVES
        )
        start_angle, end_angle = ring_note_angles(note)
        active_amount = min(1.0, family_intensity)
        if active_amount > 0.02:
            active_alpha = round((14 if not night else 9) + (28 if not night else 18) * (active_amount ** 0.70))
            for expand, alpha_scale in (
                (ring_spacing * 1.15, 0.32),
                (ring_spacing * 0.55, 0.58),
                (0.0, 0.92),
            ):
                glow_points = annular_sector_points(
                    center,
                    max(4.0, inner_radius - expand * 0.18),
                    outer_radius + expand,
                    start_angle + 0.008,
                    end_angle - 0.008,
                    steps=28,
                )
                pygame.draw.polygon(surface, (*base_color, round(active_alpha * alpha_scale)), glow_points)

        points = annular_sector_points(
            center,
            inner_radius,
            outer_radius,
            start_angle + 0.014,
            end_angle - 0.014,
            steps=28,
        )
        alpha = resting_alpha + round(5 * (active_amount ** 0.70))
        pygame.draw.polygon(surface, (*base_color, alpha), points)

        # A tiny centerline tint helps each region read without becoming a
        # filled wedge.
        mid_angle = (start_angle + end_angle) / 2
        start = (
            round(center[0] + math.cos(mid_angle) * separator_inner),
            round(center[1] + math.sin(mid_angle) * separator_inner),
        )
        end = (
            round(center[0] + math.cos(mid_angle) * separator_outer),
            round(center[1] + math.sin(mid_angle) * separator_outer),
        )
        pygame.draw.line(surface, (*base_color, round(separator_alpha * 0.25)), start, end, 1)

    for boundary_index in range(len(NOTE_ORDER)):
        boundary_angle = -math.pi / 2 + (boundary_index + 0.5) * (math.tau / len(NOTE_ORDER))
        start = (
            round(center[0] + math.cos(boundary_angle) * separator_inner),
            round(center[1] + math.sin(boundary_angle) * separator_inner),
        )
        end = (
            round(center[0] + math.cos(boundary_angle) * separator_outer),
            round(center[1] + math.sin(boundary_angle) * separator_outer),
        )
        pygame.draw.line(surface, (188, 198, 216, separator_alpha), start, end, 1)


def draw_led_ring_visualizer(
    screen: pygame.Surface,
    octave_states: dict[tuple[str, int], ZoneState],
    night: bool,
    ui: UIState | None,
    active_midi: ActiveMidiPlayback | None = None,
) -> None:
    """Draw a note-even, 17-ring SK6812-style hardware preview."""

    brightness = clamp_brightness(ui.brightness if ui is not None else 1.0)
    _, center, max_radius, ring_spacing = led_ring_layout_geometry(screen.get_size(), ui)
    glow_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)

    board_color = (7, 8, 9) if not night else (3, 4, 6)
    trace_color = (24, 28, 25) if not night else (16, 19, 18)
    pygame.draw.circle(screen, board_color, center, round(max_radius + ring_spacing * 0.50))

    region_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    draw_led_note_region_wash(region_surface, center, max_radius, ring_spacing, octave_states, night)
    screen.blit(region_surface, (0, 0))

    for ring_index in range(1, len(LED_RING_COUNTS)):
        radius = led_ring_radius(ring_index, max_radius, ring_spacing)
        pygame.draw.circle(screen, trace_color, center, round(radius), width=1)

    label_radius = max_radius + 22
    text_primary = (204, 212, 228) if not night else (151, 161, 184)
    for note in NOTE_ORDER:
        start_angle, end_angle = ring_note_angles(note)
        angle = (start_angle + end_angle) / 2
        label = "/".join(NOTE_MAP[note]["labels"])
        scale = 1 if note in ACCIDENTAL_NOTE_NAMES else 2
        label_x = round(center[0] + math.cos(angle) * label_radius - text_width(label, scale) / 2)
        label_y = round(center[1] + math.sin(angle) * label_radius - 5 * scale)
        draw_text(screen, label, (label_x, label_y), text_primary, scale=scale, max_width=70)

    pixel_specs: list[tuple[tuple[int, int], int, tuple[int, int, int], float]] = []
    center_size = max(9, round(ring_spacing * 0.36))
    pixel_specs.append((center, center_size, (232, 246, 255) if not night else (168, 192, 210), -1.0))

    for ring_index, led_count in enumerate(LED_RING_COUNTS):
        if ring_index == 0:
            continue
        radius = led_ring_radius(ring_index, max_radius, ring_spacing)
        circumference_slot = math.tau * radius / max(1, led_count)
        led_size = max(5, min(15, round(min(ring_spacing * 0.42, circumference_slot * 0.46))))

        if ring_index in LED_BPM_RING_INDICES:
            for led_index in range(led_count):
                angle = -math.pi / 2 + led_index * math.tau / led_count
                x = round(center[0] + math.cos(angle) * radius)
                y = round(center[1] + math.sin(angle) * radius)
                pixel_specs.append(((x, y), led_size, (232, 246, 255) if not night else (168, 192, 210), -1.0))
            continue

        octave = led_octave_for_ring_index(ring_index)
        for led_index in range(led_count):
            angle = -math.pi / 2 + led_index * math.tau / led_count
            x = round(center[0] + math.cos(angle) * radius)
            y = round(center[1] + math.sin(angle) * radius)
            note = note_from_visual_angle(math.cos(angle), math.sin(angle), require_sector=False)
            if note is None or octave is None:
                pixel_specs.append(((x, y), led_size, (180, 182, 174), 0.0))
                continue
            exact = visible_zone_intensity(octave_states.get((note, octave)))
            family = max(visible_zone_intensity(octave_states.get((note, family_octave))) for family_octave in RING_OCTAVES)
            base_color = soften_color_for_night(note, NOTE_MAP[note]["color"], night)
            family_visual = max(0.0, min(0.014, family * 0.010))
            exact_visual = 0.0
            if exact > 0.001:
                hit_scale = 1.12 + brightness * 0.46
                exact_visual = max(0.0, min(1.0, (exact * hit_scale) ** 0.72))
            visual_intensity = max(family_visual, exact_visual)
            pixel_specs.append(((x, y), led_size, base_color, visual_intensity))

    for pixel_center, pixel_size, color, intensity in pixel_specs:
        if intensity < 0:
            draw_led_metronome_pixel(screen, glow_surface, pixel_center, pixel_size, active_midi, night)
        else:
            draw_led_package(screen, glow_surface, pixel_center, pixel_size, color, intensity, night)

    screen.blit(glow_surface, (0, 0))
    for pixel_center, pixel_size, color, intensity in pixel_specs:
        if intensity < 0:
            draw_led_metronome_pixel(screen, None, pixel_center, pixel_size, active_midi, night)
        else:
            draw_led_package(screen, None, pixel_center, pixel_size, color, intensity, night)


def draw_led2_visualizer(
    screen: pygame.Surface,
    octave_states: dict[tuple[str, int], ZoneState],
    night: bool,
    ui: UIState | None,
    active_midi: ActiveMidiPlayback | None = None,
) -> None:
    """Draw a simplified hardware preview: 1 white BPM LED + 60 note LEDs."""

    brightness = clamp_brightness(ui.brightness if ui is not None else 1.0)
    _, center, max_radius, first_radius, ring_step = led2_layout_geometry(screen.get_size(), ui)
    glow_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    board_color = (7, 8, 9) if not night else (3, 4, 6)
    trace_color = (24, 28, 25) if not night else (16, 19, 18)
    pygame.draw.circle(screen, board_color, center, round(max_radius + ring_step * 0.26))

    region_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    ring_spacing = max(4.0, ring_step)
    inner_radius = max(8.0, first_radius - ring_step * 0.44)
    outer_radius = first_radius + (len(RING_OCTAVES) - 1) * ring_step + ring_step * 0.44
    for note in NOTE_ORDER:
        base_color = soften_color_for_night(note, NOTE_MAP[note]["color"], night)
        family = max(visible_zone_intensity(octave_states.get((note, octave))) for octave in RING_OCTAVES)
        start_angle, end_angle = ring_note_angles(note)
        alpha = 1 + round(5 * (family ** 0.70))
        if family > 0.02:
            active_alpha = round((14 if not night else 9) + (28 if not night else 18) * (family ** 0.70))
            glow_points = annular_sector_points(
                center,
                max(4.0, inner_radius - ring_spacing * 0.12),
                outer_radius + ring_spacing * 0.18,
                start_angle + 0.008,
                end_angle - 0.008,
                steps=28,
            )
            pygame.draw.polygon(region_surface, (*base_color, round(active_alpha * 0.72)), glow_points)
        points = annular_sector_points(center, inner_radius, outer_radius, start_angle + 0.014, end_angle - 0.014, steps=28)
        pygame.draw.polygon(region_surface, (*base_color, alpha), points)
    screen.blit(region_surface, (0, 0))

    for octave_index, _octave in enumerate(RING_OCTAVES):
        radius = first_radius + octave_index * ring_step
        pygame.draw.circle(screen, trace_color, center, round(radius), width=1)

    label_radius = outer_radius + 24
    text_primary = (204, 212, 228) if not night else (151, 161, 184)
    for note in NOTE_ORDER:
        start_angle, end_angle = ring_note_angles(note)
        angle = (start_angle + end_angle) / 2
        label = "/".join(NOTE_MAP[note]["labels"])
        scale = 1 if note in ACCIDENTAL_NOTE_NAMES else 2
        label_x = round(center[0] + math.cos(angle) * label_radius - text_width(label, scale) / 2)
        label_y = round(center[1] + math.sin(angle) * label_radius - 5 * scale)
        draw_text(screen, label, (label_x, label_y), text_primary, scale=scale, max_width=70)

    muted = (132, 142, 164)
    for octave_index, octave in enumerate(RING_OCTAVES):
        radius = first_radius + octave_index * ring_step
        draw_text(screen, f"O{octave}", (round(center[0] - 12), round(center[1] - radius - 4)), muted, scale=1)

    pixel_specs: list[tuple[tuple[int, int], int, tuple[int, int, int], float]] = []
    bpm_size = max(18, round(ring_step * 0.38))
    pixel_specs.append((center, bpm_size, (245, 246, 238) if not night else (198, 202, 196), -1.0))
    led_size = max(10, min(24, round(ring_step * 0.34)))
    for octave_index, octave in enumerate(RING_OCTAVES):
        radius = first_radius + octave_index * ring_step
        for note in NOTE_ORDER:
            angle = -math.pi / 2 + NOTE_MAP[note]["position"] * math.tau / len(NOTE_ORDER)
            x = round(center[0] + math.cos(angle) * radius)
            y = round(center[1] + math.sin(angle) * radius)
            exact = visible_zone_intensity(octave_states.get((note, octave)))
            family = max(visible_zone_intensity(octave_states.get((note, family_octave))) for family_octave in RING_OCTAVES)
            family_visual = max(0.0, min(0.014, family * 0.010))
            exact_visual = 0.0
            if exact > 0.001:
                hit_scale = 1.12 + brightness * 0.46
                exact_visual = max(0.0, min(1.0, (exact * hit_scale) ** 0.72))
            pixel_specs.append(((x, y), led_size, soften_color_for_night(note, NOTE_MAP[note]["color"], night), max(family_visual, exact_visual)))

    for pixel_center, pixel_size, color, intensity in pixel_specs:
        if intensity < 0:
            draw_led_metronome_pixel(screen, glow_surface, pixel_center, pixel_size, active_midi, night)
        else:
            draw_led_package(screen, glow_surface, pixel_center, pixel_size, color, intensity, night)
    screen.blit(glow_surface, (0, 0))
    for pixel_center, pixel_size, color, intensity in pixel_specs:
        if intensity < 0:
            draw_led_metronome_pixel(screen, None, pixel_center, pixel_size, active_midi, night)
        else:
            draw_led_package(screen, None, pixel_center, pixel_size, color, intensity, night)

    draw_text(screen, f"{LED2_TOTAL_COUNT} RGBW", (center[0] - 44, round(center[1] + outer_radius * 0.58)), muted, scale=1, max_width=100)


def draw_note_label(screen: pygame.Surface, note: str, center: tuple[int, int]) -> None:
    """Draw simple note labels without pygame.font, which may be unavailable."""

    labels = NOTE_MAP[note]["labels"]
    if len(labels) == 1:
        draw_label_text(screen, labels[0], center, scale=6.2)
        return

    draw_label_text(screen, labels[0], (center[0], center[1] - 9), scale=4.1)
    draw_label_text(screen, labels[1], (center[0], center[1] + 9), scale=4.1)


def draw_label_text(
    screen: pygame.Surface,
    text: str,
    center: tuple[int, int],
    scale: float,
) -> None:
    """Draw a short note label from tiny vector strokes."""

    gap = 0.35 * scale
    text_width = sum(LABEL_ADVANCE[char] * scale for char in text)
    text_width += max(0, len(text) - 1) * gap
    cursor_x = center[0] - text_width / 2
    origin_y = center[1] - 2.0 * scale
    stroke_width = max(1, round(scale * 0.45))

    for char in text:
        draw_label_symbol(screen, char, (cursor_x, origin_y), scale, stroke_width)
        cursor_x += LABEL_ADVANCE[char] * scale + gap


def draw_label_symbol(
    screen: pygame.Surface,
    char: str,
    origin: tuple[float, float],
    scale: float,
    stroke_width: int,
) -> None:
    """Draw one vector label symbol."""

    for start, end in LABEL_STROKES[char]:
        start_pos = (
            round(origin[0] + start[0] * scale),
            round(origin[1] + start[1] * scale),
        )
        end_pos = (
            round(origin[0] + end[0] * scale),
            round(origin[1] + end[1] * scale),
        )
        pygame.draw.line(screen, LABEL_COLOR, start_pos, end_pos, stroke_width)


def text_width(text: str, scale: int = 2) -> int:
    width = 0
    for char in text.upper():
        pattern = PIXEL_FONT.get(char, PIXEL_FONT["?"])
        width += (len(pattern[0]) + 1) * scale
    return max(0, width - scale)


def fit_text(text: str, max_width: int, scale: int = 2) -> str:
    text = text.upper()
    if text_width(text, scale) <= max_width:
        return text

    ellipsis = ".."
    while text and text_width(text + ellipsis, scale) > max_width:
        text = text[:-1]
    return (text + ellipsis) if text else ellipsis


def draw_text(
    screen: pygame.Surface,
    text: str,
    pos: tuple[int, int],
    color: tuple[int, int, int],
    scale: int = 2,
    max_width: int | None = None,
) -> None:
    """Draw small UI text using the built-in pixel font."""

    if max_width is not None:
        text = fit_text(text, max_width, scale)

    x, y = pos
    for char in text.upper():
        pattern = PIXEL_FONT.get(char, PIXEL_FONT["?"])
        for row_index, row in enumerate(pattern):
            for column_index, pixel in enumerate(row):
                if pixel == "1":
                    pygame.draw.rect(
                        screen,
                        color,
                        pygame.Rect(
                            x + column_index * scale,
                            y + row_index * scale,
                            scale,
                            scale,
                        ),
                    )
        x += (len(pattern[0]) + 1) * scale


def draw_icon_button(
    screen: pygame.Surface,
    rect: pygame.Rect,
    action: str,
    active: bool,
    night: bool,
) -> None:
    fill = (31, 37, 50) if not active else (54, 68, 92)
    border = (91, 101, 124) if not active else (129, 172, 235)
    pygame.draw.rect(screen, fill, rect, border_radius=7)
    pygame.draw.rect(screen, border, rect, width=1, border_radius=7)
    cx, cy = rect.center
    icon = (206, 214, 230) if not night else (164, 174, 194)

    if action == "play":
        points = [(cx - 5, cy - 8), (cx - 5, cy + 8), (cx + 8, cy)]
        pygame.draw.polygon(screen, icon, points)
    elif action == "pause":
        pygame.draw.rect(screen, icon, pygame.Rect(cx - 7, cy - 8, 4, 16))
        pygame.draw.rect(screen, icon, pygame.Rect(cx + 3, cy - 8, 4, 16))
    elif action == "stop":
        pygame.draw.rect(screen, icon, pygame.Rect(cx - 6, cy - 6, 12, 12))
    elif action == "seek_forward":
        pygame.draw.polygon(screen, icon, [(cx - 7, cy - 8), (cx - 7, cy + 8), (cx + 2, cy)])
        pygame.draw.polygon(screen, icon, [(cx + 1, cy - 8), (cx + 1, cy + 8), (cx + 10, cy)])
    elif action == "seek_back":
        pygame.draw.polygon(screen, icon, [(cx + 7, cy - 8), (cx + 7, cy + 8), (cx - 2, cy)])
        pygame.draw.polygon(screen, icon, [(cx - 1, cy - 8), (cx - 1, cy + 8), (cx - 10, cy)])
    elif action == "next":
        pygame.draw.polygon(screen, icon, [(cx - 7, cy - 8), (cx - 7, cy + 8), (cx + 4, cy)])
        pygame.draw.rect(screen, icon, pygame.Rect(cx + 7, cy - 9, 3, 18))
    elif action == "prev":
        pygame.draw.rect(screen, icon, pygame.Rect(cx - 10, cy - 9, 3, 18))
        pygame.draw.polygon(screen, icon, [(cx + 7, cy - 8), (cx + 7, cy + 8), (cx - 4, cy)])
    elif action == "toggle":
        for offset in (-6, 0, 6):
            pygame.draw.line(screen, icon, (cx - 8, cy + offset), (cx + 8, cy + offset), 2)
    elif action == "new":
        pygame.draw.line(screen, icon, (cx - 7, cy), (cx + 7, cy), 2)
        pygame.draw.line(screen, icon, (cx, cy - 7), (cx, cy + 7), 2)
    elif action == "auto":
        draw_text(screen, "A", (cx - 4, cy - 7), icon, scale=2)
    elif action == "clear":
        pygame.draw.line(screen, icon, (cx - 7, cy - 7), (cx + 7, cy + 7), 2)
        pygame.draw.line(screen, icon, (cx + 7, cy - 7), (cx - 7, cy + 7), 2)


def draw_text_button(
    screen: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    active: bool,
    night: bool,
) -> None:
    fill = (31, 37, 50) if not active else (54, 68, 92)
    border = (91, 101, 124) if not active else (129, 172, 235)
    text = (206, 214, 230) if not night else (164, 174, 194)
    pygame.draw.rect(screen, fill, rect, border_radius=7)
    pygame.draw.rect(screen, border, rect, width=1, border_radius=7)
    label_width = text_width(label, scale=1)
    draw_text(
        screen,
        label,
        (rect.centerx - label_width // 2, rect.centery - 4),
        text,
        scale=1,
    )


def draw_setting_slider(
    screen: pygame.Surface,
    ui: UIState,
    action: str,
    label: str,
    value_label: str,
    amount: float,
    y: int,
    fill_color: tuple[int, int, int],
    night: bool,
    text_muted: tuple[int, int, int],
    text_primary: tuple[int, int, int],
) -> pygame.Rect:
    """Draw a compact polished sidebar slider and register its hit target."""

    amount = max(0.0, min(1.0, amount))
    track_rect = pygame.Rect(18, y + 20, 252, 8)
    hit_rect = track_rect.inflate(12, 20)
    ui.button_rects[action] = hit_rect

    draw_text(screen, label, (18, y), text_muted, scale=1, max_width=170)
    draw_text(screen, value_label, (226, y), text_primary, scale=1, max_width=70)

    shell = track_rect.inflate(5, 5)
    shell_color = (17, 21, 31) if not night else (9, 13, 21)
    track_color = (47, 54, 68) if not night else (25, 31, 44)
    border_color = (76, 86, 108) if not night else (45, 54, 72)
    pygame.draw.rect(screen, shell_color, shell, border_radius=8)
    pygame.draw.rect(screen, border_color, shell, width=1, border_radius=8)
    pygame.draw.rect(screen, track_color, track_rect, border_radius=4)

    fill_rect = track_rect.copy()
    fill_rect.width = max(2, round(track_rect.width * amount))
    glow_surface = pygame.Surface((fill_rect.width + 18, track_rect.height + 18), pygame.SRCALPHA)
    pygame.draw.rect(glow_surface, (*fill_color, 44 if not night else 30), glow_surface.get_rect(), border_radius=10)
    screen.blit(glow_surface, (fill_rect.left - 9, fill_rect.top - 9))
    pygame.draw.rect(screen, fill_color, fill_rect, border_radius=4)

    knob_x = track_rect.left + round(track_rect.width * amount)
    knob_shadow = (8, 11, 18) if not night else (2, 4, 8)
    knob_color = (244, 246, 240) if not night else (216, 214, 190)
    pygame.draw.circle(screen, knob_shadow, (knob_x + 1, track_rect.centery + 1), 9)
    pygame.draw.circle(screen, knob_color, (knob_x, track_rect.centery), 8)
    pygame.draw.circle(screen, fill_color, (knob_x, track_rect.centery), 8, 2)
    return hit_rect


def draw_caret(
    screen: pygame.Surface,
    rect: pygame.Rect,
    expanded: bool,
    color: tuple[int, int, int],
) -> None:
    """Draw a small disclosure caret."""

    cx, cy = rect.center
    if expanded:
        points = [(cx - 6, cy - 3), (cx + 6, cy - 3), (cx, cy + 5)]
    else:
        points = [(cx - 3, cy - 6), (cx - 3, cy + 6), (cx + 5, cy)]
    pygame.draw.polygon(screen, color, points)


def format_time(seconds: float | None) -> str:
    if seconds is None or seconds < 0:
        return "--:--"
    total_seconds = round(seconds)
    minutes = total_seconds // 60
    remaining_seconds = total_seconds % 60
    return f"{minutes:02d}:{remaining_seconds:02d}"


def playback_elapsed(active_midi: ActiveMidiPlayback | None) -> float | None:
    if active_midi is None:
        return None
    if active_midi.paused:
        return max(0.0, active_midi.pause_elapsed)
    return max(
        0.0,
        ((pygame.time.get_ticks() - active_midi.start_ticks) / 1000.0)
        * clamp_tempo(active_midi.tempo),
    )


def pixel_safe_text(text: str, fallback: str = "UNTITLED") -> str:
    """Keep UI labels inside the tiny built-in pixel font."""

    replacements = {
        "&": " AND ",
        "'": "",
        "`": "",
        "’": "",
        "‘": "",
        "“": "",
        "”": "",
        "–": "-",
        "—": "-",
        "(": " ",
        ")": " ",
        "[": " ",
        "]": " ",
        ",": " ",
    }
    clean = text
    for source, replacement in replacements.items():
        clean = clean.replace(source, replacement)

    allowed = set(PIXEL_FONT.keys())
    chars = [char.upper() if char.upper() in allowed else " " for char in clean]
    squashed = " ".join("".join(chars).split())
    return squashed or fallback


def artist_song_from_path(path: Path | None) -> tuple[str, str]:
    """Parse common 'Artist - Song.mid' filenames for the now-playing display."""

    if path is None:
        return "NO ARTIST", "SELECT SONG"

    stem = path.stem.replace("_", " ").strip()
    for separator in (" - ", " -- "):
        if separator in stem:
            artist, song = stem.split(separator, 1)
            return (
                pixel_safe_text(artist, "UNKNOWN"),
                pixel_safe_text(song, "UNTITLED"),
            )
    return "UNKNOWN", pixel_safe_text(stem, "UNTITLED")


def draw_now_playing_screen(
    screen: pygame.Surface,
    rect: pygame.Rect,
    active_midi: ActiveMidiPlayback | None,
    night: bool,
) -> None:
    """Draw the compact artist/song screen above the transport controls."""

    active = active_midi is not None
    fill = (17, 23, 34) if not night else (8, 12, 20)
    border = (82, 94, 118) if active else (48, 56, 74)
    text_primary = (220, 226, 238) if active else (132, 142, 164)
    text_muted = (142, 153, 176) if active else (82, 94, 118)
    progress_track = (37, 44, 59) if not night else (24, 30, 43)
    progress_fill = (245, 222, 126) if active else (74, 84, 106)

    pygame.draw.rect(screen, fill, rect, border_radius=7)
    pygame.draw.rect(screen, border, rect, width=1, border_radius=7)

    artist, song = artist_song_from_path(active_midi.source_path if active else None)
    draw_text(
        screen,
        f"{artist} - {song}",
        (rect.left + 8, rect.top + 6),
        text_primary,
        scale=1,
        max_width=rect.width - 16,
    )

    elapsed = playback_elapsed(active_midi)
    elapsed_label = format_time(min(elapsed, active_midi.length) if active_midi else None)
    total_label = format_time(active_midi.length if active_midi else None)
    draw_text(
        screen,
        f"{elapsed_label} / {total_label}",
        (rect.left + 8, rect.top + 21),
        text_muted,
        scale=1,
        max_width=rect.width - 16,
    )

    bar_rect = pygame.Rect(rect.left + 8, rect.bottom - 7, rect.width - 16, 3)
    pygame.draw.rect(screen, progress_track, bar_rect, border_radius=2)
    if active_midi is not None and active_midi.length > 0:
        progress = min(1.0, max(0.0, (elapsed or 0.0) / active_midi.length))
        fill_rect = bar_rect.copy()
        fill_rect.width = max(1, round(bar_rect.width * progress))
        pygame.draw.rect(screen, progress_fill, fill_rect, border_radius=2)


def audio_offset_for_elapsed(active_midi: ActiveMidiPlayback, elapsed: float) -> float:
    """Convert visual-song time into rendered WAV time for tempo-scaled audio."""

    return max(0.0, elapsed / clamp_tempo(active_midi.tempo))


def preserve_elapsed_at_tempo(
    active_midi: ActiveMidiPlayback | None,
    tempo: float,
) -> None:
    """Change tempo without jumping to a different visual song position."""

    if active_midi is None:
        return
    elapsed = min(active_midi.length, playback_elapsed(active_midi) or 0.0)
    active_midi.tempo = clamp_tempo(tempo)
    active_midi.next_index = event_index_after(active_midi.events, elapsed)
    active_midi.last_playback_time = elapsed
    if active_midi.paused:
        active_midi.pause_elapsed = elapsed
    else:
        active_midi.start_ticks = pygame.time.get_ticks() - round(
            audio_offset_for_elapsed(active_midi, elapsed) * 1000
        )


def sidebar_width(ui: UIState | None) -> int:
    if ui is None:
        return 0
    return SIDEBAR_OPEN_WIDTH if ui.sidebar_open else SIDEBAR_CLOSED_WIDTH


def draw_sidebar(
    screen: pygame.Surface,
    library: PlaylistLibrary,
    ui: UIState,
    active_midi: ActiveMidiPlayback | None,
    night: bool,
) -> None:
    """Draw the left navigation, playlists, songs, and transport controls."""

    ui.button_rects.clear()
    ui.playlist_toggle_rects.clear()
    ui.playlist_row_rects.clear()
    ui.playlist_delete_rects.clear()
    ui.song_row_rects.clear()
    ui.song_delete_rects.clear()
    ui.song_play_rects.clear()
    ui.library_row_rects.clear()
    ui.library_play_rects.clear()
    ui.library_delete_rects.clear()

    width = sidebar_width(ui)
    height = screen.get_height()
    panel_bg = (12, 15, 22) if not night else (6, 8, 14)
    panel_border = (42, 48, 62) if not night else (28, 34, 46)
    screen.fill(panel_bg, pygame.Rect(0, 0, width, height))
    pygame.draw.line(screen, panel_border, (width - 1, 0), (width - 1, height), 1)

    toggle_rect = pygame.Rect(8, 10, 28, 28)
    ui.button_rects["toggle"] = toggle_rect
    draw_icon_button(screen, toggle_rect, "toggle", False, night)

    if not ui.sidebar_open:
        return

    text_primary = (214, 221, 235)
    text_muted = (132, 142, 164)
    highlight = (42, 56, 78)

    draw_now_playing_screen(
        screen,
        pygame.Rect(50, 8, width - 64, 40),
        active_midi,
        night,
    )

    controls_y = 54
    control_specs = [
        ("prev", 14),
        ("seek_back", 54),
        ("play", 94),
        ("pause", 134),
        ("stop", 174),
        ("seek_forward", 214),
        ("next", 254),
    ]
    for action, x in control_specs:
        rect = pygame.Rect(x, controls_y, 34, 30)
        ui.button_rects[action] = rect
        active = action == "pause" and active_midi is not None and active_midi.paused
        draw_icon_button(screen, rect, action, active, night)

    elapsed = playback_elapsed(active_midi)
    elapsed_label = format_time(min(elapsed, active_midi.length) if active_midi else None)
    total_label = format_time(active_midi.length if active_midi else None)
    draw_text(
        screen,
        f"{elapsed_label} / {total_label}",
        (14, controls_y + 39),
        text_muted,
        scale=1,
        max_width=130,
    )
    debugger_rect = pygame.Rect(146, controls_y + 36, 34, 20)
    auto_rect = pygame.Rect(184, controls_y + 36, 42, 20)
    clear_rect = pygame.Rect(230, controls_y + 36, 34, 20)
    ui.button_rects["music_debugger"] = debugger_rect
    ui.button_rects["auto"] = auto_rect
    ui.button_rects["clear"] = clear_rect
    draw_text_button(screen, debugger_rect, "DBG", ui.music_debugger_open, night)
    draw_text_button(screen, auto_rect, "AUTO", ui.autoplay, night)
    draw_text_button(screen, clear_rect, "CLR", False, night)

    mode_y = 113
    mode_rect = pygame.Rect(14, mode_y, 54, 26)
    visual_rect = pygame.Rect(76, mode_y, 58, 26)
    audio_rect = pygame.Rect(142, mode_y, 86, 26)
    ui.button_rects["mode"] = mode_rect
    ui.button_rects["visual_mode"] = visual_rect
    ui.button_rects["audio_mode"] = audio_rect
    draw_text_button(screen, mode_rect, "KEYS" if ui.input_mode == "keyboard" else "MIDI", ui.input_mode == "keyboard", night)
    draw_text_button(screen, visual_rect, visual_mode_button_label(ui.visual_mode), ui.visual_mode != "bars", night)
    draw_text_button(screen, audio_rect, audio_mode_button_label(ui.audio_mode), False, night)

    slider_y = 150
    slider_gap = 38
    draw_setting_slider(
        screen,
        ui,
        "brightness_slider",
        "BRIGHTNESS",
        f"{round(ui.brightness * 100)}%",
        brightness_to_slider_amount(ui.brightness),
        slider_y,
        (245, 222, 126) if not night else (184, 154, 78),
        night,
        text_muted,
        text_primary,
    )
    slider_y += slider_gap
    draw_setting_slider(
        screen,
        ui,
        "sensitivity_slider",
        "SENSITIVITY",
        f"{round(ui.sensitivity * 100)}%",
        sensitivity_to_slider_amount(ui.sensitivity),
        slider_y,
        (129, 172, 235) if not night else (94, 124, 174),
        night,
        text_muted,
        text_primary,
    )
    slider_y += slider_gap
    draw_setting_slider(
        screen,
        ui,
        "sharpness_slider",
        "SHARPNESS",
        f"{round(ui.tone_sharpness * 100)}%",
        sharpness_to_slider_amount(ui.tone_sharpness),
        slider_y,
        (156, 224, 202) if not night else (92, 156, 142),
        night,
        text_muted,
        text_primary,
    )
    slider_y += slider_gap
    draw_setting_slider(
        screen,
        ui,
        "tempo_slider",
        "TEMPO",
        f"{round(ui.tempo * 100)}%",
        tempo_to_slider_amount(ui.tempo),
        slider_y,
        (213, 159, 245) if not night else (133, 93, 166),
        night,
        text_muted,
        text_primary,
    )
    slider_y += slider_gap
    draw_setting_slider(
        screen,
        ui,
        "bass_slider",
        "BASS",
        f"{round(ui.bass * 100)}%",
        bass_to_slider_amount(ui.bass),
        slider_y,
        (116, 202, 255) if not night else (73, 135, 184),
        night,
        text_muted,
        text_primary,
    )

    mouse_pos = pygame.mouse.get_pos()
    playlist_header_y = slider_y + 43
    ui.playlist_area_top = playlist_header_y
    playlist_header_rect = pygame.Rect(12, playlist_header_y - 5, width - 70, 30)
    ui.button_rects["toggle_playlists"] = playlist_header_rect
    draw_caret(screen, pygame.Rect(14, playlist_header_y - 1, 18, 20), ui.playlists_open, text_muted)
    draw_text(screen, "PLAYLISTS", (38, playlist_header_y), text_muted, scale=2)
    new_rect = pygame.Rect(width - 45, playlist_header_y - 7, 28, 25)
    ui.button_rects["new_playlist"] = new_rect
    draw_icon_button(screen, new_rect, "new", False, night)

    y = playlist_header_y + 30
    row_height = 25
    song_height = 25

    if ui.playlists_open:
        max_playlist_rows = min(len(library.playlists), 5)
        max_playlist_scroll = max(0, len(library.playlists) - max_playlist_rows)
        if library.selected_index < ui.playlist_scroll:
            ui.playlist_scroll = library.selected_index
        elif library.selected_index >= ui.playlist_scroll + max_playlist_rows:
            ui.playlist_scroll = library.selected_index - max_playlist_rows + 1
        ui.playlist_scroll = max(0, min(ui.playlist_scroll, max_playlist_scroll))
        visible_playlists = library.playlists[ui.playlist_scroll:ui.playlist_scroll + max_playlist_rows]
        for index, playlist in enumerate(visible_playlists, start=ui.playlist_scroll):
            row_rect = pygame.Rect(12, y, width - 24, row_height)
            toggle_rect = pygame.Rect(row_rect.left + 5, row_rect.top + 3, 18, row_rect.height - 6)
            delete_rect = pygame.Rect(row_rect.right - 23, row_rect.top + 4, 18, row_rect.height - 8)
            ui.playlist_row_rects.append((index, row_rect))
            ui.playlist_toggle_rects.append((index, toggle_rect))
            ui.playlist_delete_rects.append((index, delete_rect))
            expanded = index in ui.expanded_playlist_indices
            drop_here = (
                ui.dragging_library_path is not None
                and row_rect.collidepoint(mouse_pos)
            )
            if index == library.selected_index:
                pygame.draw.rect(screen, highlight, row_rect, border_radius=7)
            elif drop_here:
                pygame.draw.rect(screen, (36, 53, 72), row_rect, border_radius=7)
            else:
                pygame.draw.rect(screen, (15, 19, 28), row_rect, border_radius=7)
            if drop_here:
                pygame.draw.rect(screen, (245, 222, 126), row_rect, width=2, border_radius=7)
            draw_caret(screen, toggle_rect, expanded, text_primary)
            if index == library.selected_index and ui.renaming_playlist:
                cursor = "_" if (pygame.time.get_ticks() // 450) % 2 == 0 else ""
                name = f"{ui.rename_buffer}{cursor}"
            else:
                name = f"{playlist.name}  {len(playlist.items)}"
            draw_text(screen, name, (row_rect.left + 28, row_rect.top + 7), text_primary, scale=1, max_width=row_rect.width - 70)
            if drop_here:
                draw_text(screen, "ADD", (row_rect.right - 64, row_rect.top + 7), (245, 222, 126), scale=1)
            pygame.draw.line(screen, text_muted, (delete_rect.left + 5, delete_rect.top + 4), (delete_rect.right - 5, delete_rect.bottom - 4), 2)
            pygame.draw.line(screen, text_muted, (delete_rect.right - 5, delete_rect.top + 4), (delete_rect.left + 5, delete_rect.bottom - 4), 2)
            y += row_height + 4

            if not expanded:
                continue

            max_song_rows = min(6, len(playlist.items))
            song_start_index = ui.song_scroll if index == library.selected_index else 0
            if index == library.selected_index:
                ui.song_scroll = max(0, min(ui.song_scroll, max(0, len(playlist.items) - max_song_rows)))
                song_start_index = ui.song_scroll
            for song_index in range(song_start_index, min(len(playlist.items), song_start_index + max_song_rows)):
                path = playlist.items[song_index]
                row_rect = pygame.Rect(35, y, width - 47, song_height)
                hovered = row_rect.collidepoint(mouse_pos)
                selected_song = (
                    ui.selected_library_path is None
                    and index == library.selected_index
                    and song_index == playlist.current_index
                )
                playing_song = active_midi is not None and active_midi.source_path == path
                drop_here = (
                    ui.dragging_library_path is not None
                    and row_rect.collidepoint(mouse_pos)
                )
                delete_rect = pygame.Rect(row_rect.right - 23, row_rect.top + 4, 18, row_rect.height - 8)
                play_rect = pygame.Rect(row_rect.right - 47, row_rect.top + 4, 18, row_rect.height - 8)
                ui.song_row_rects.append((index, song_index, row_rect))
                ui.song_delete_rects.append((index, song_index, delete_rect))
                if hovered:
                    ui.song_play_rects.append((index, song_index, play_rect))
                if selected_song or playing_song:
                    row_color = highlight if selected_song else (30, 42, 59)
                    pygame.draw.rect(screen, row_color, row_rect, border_radius=7)
                    if playing_song and active_midi.length > 0:
                        elapsed = playback_elapsed(active_midi) or 0.0
                        progress = max(0.0, min(1.0, elapsed / active_midi.length))
                        progress_rect = row_rect.copy()
                        progress_rect.width = max(1, round(row_rect.width * progress))
                        pygame.draw.rect(screen, (44, 82, 122), progress_rect, border_radius=7)
                elif drop_here:
                    pygame.draw.rect(screen, (36, 53, 72), row_rect, border_radius=7)
                else:
                    pygame.draw.rect(screen, (19, 24, 35), row_rect, border_radius=7)
                if drop_here:
                    pygame.draw.rect(screen, (245, 222, 126), row_rect, width=2, border_radius=7)
                label_color = text_primary if path.exists() else (192, 111, 111)
                draw_text(screen, path.stem, (row_rect.left + 8, row_rect.top + 7), label_color, scale=1, max_width=row_rect.width - 64)
                if drop_here:
                    draw_text(screen, "ADD", (row_rect.right - 76, row_rect.top + 7), (245, 222, 126), scale=1)
                if hovered:
                    draw_icon_button(screen, play_rect, "play", False, night)
                pygame.draw.rect(screen, (34, 39, 52), delete_rect, border_radius=5)
                pygame.draw.rect(screen, (82, 91, 110), delete_rect, width=1, border_radius=5)
                pygame.draw.line(screen, text_muted, (delete_rect.left + 5, delete_rect.top + 4), (delete_rect.right - 5, delete_rect.bottom - 4), 2)
                pygame.draw.line(screen, text_muted, (delete_rect.right - 5, delete_rect.top + 4), (delete_rect.left + 5, delete_rect.bottom - 4), 2)
                y += song_height + 4

    ui.playlist_area_bottom = y
    library_y = y + 8
    ui.library_area_top = library_y
    library_header_rect = pygame.Rect(12, library_y - 5, width - 24, 30)
    ui.button_rects["toggle_library"] = library_header_rect
    draw_caret(screen, pygame.Rect(14, library_y - 1, 18, 20), ui.library_open, text_muted)
    draw_text(screen, "LIBRARY", (38, library_y), text_muted, scale=2)
    draw_text(screen, str(len(library.library_items)), (width - 58, library_y + 5), text_muted, scale=1, max_width=40)

    if ui.library_open:
        search_rect = pygame.Rect(14, library_y + 28, width - 28, 24)
        clear_search_rect = pygame.Rect(search_rect.right - 24, search_rect.top + 4, 18, search_rect.height - 8)
        if ui.library_search:
            ui.button_rects["library_search_clear"] = clear_search_rect
        ui.button_rects["library_search"] = search_rect
        search_fill = (25, 31, 43) if not ui.library_search_active else (34, 43, 61)
        pygame.draw.rect(screen, search_fill, search_rect, border_radius=7)
        pygame.draw.rect(screen, (73, 82, 101), search_rect, width=1, border_radius=7)
        search_text_width = search_rect.width - (38 if ui.library_search else 16)
        if ui.library_search:
            visible_search = fit_text(ui.library_search, search_text_width, scale=1)
            draw_text(
                screen,
                visible_search,
                (search_rect.left + 8, search_rect.top + 8),
                text_primary,
                scale=1,
                max_width=search_text_width,
            )
        else:
            visible_search = ""
            draw_text(screen, "SEARCH", (search_rect.left + 8, search_rect.top + 8), text_muted, scale=1)
        if ui.library_search_active and (pygame.time.get_ticks() // 500) % 2 == 0:
            cursor_x = search_rect.left + 8 + min(text_width(visible_search, scale=1), search_text_width)
            cursor_x = min(cursor_x + 2, search_rect.right - (30 if ui.library_search else 10))
            pygame.draw.line(
                screen,
                text_primary,
                (cursor_x, search_rect.top + 6),
                (cursor_x, search_rect.bottom - 6),
                1,
            )
        if ui.library_search:
            pygame.draw.line(screen, text_muted, (clear_search_rect.left + 5, clear_search_rect.top + 4), (clear_search_rect.right - 5, clear_search_rect.bottom - 4), 2)
            pygame.draw.line(screen, text_muted, (clear_search_rect.right - 5, clear_search_rect.top + 4), (clear_search_rect.left + 5, clear_search_rect.bottom - 4), 2)

        filtered_items = filtered_library_items(library, ui.library_search)
        y = library_y + 58
        max_library_rows = max(0, (height - y - 14) // (song_height + 4))
        max_library_scroll = max(0, len(filtered_items) - max_library_rows)
        ui.library_scroll = max(0, min(ui.library_scroll, max_library_scroll))
        for offset in range(min(len(filtered_items), max_library_rows)):
            path = filtered_items[ui.library_scroll + offset]
            row_rect = pygame.Rect(12, y, width - 24, song_height)
            hovered = row_rect.collidepoint(mouse_pos)
            selected_library = ui.selected_library_path == path
            playing_library = active_midi is not None and active_midi.source_path == path
            play_rect = pygame.Rect(row_rect.right - 29, row_rect.top + 4, 18, row_rect.height - 8)
            delete_rect = pygame.Rect(row_rect.right - 53, row_rect.top + 4, 18, row_rect.height - 8)
            ui.library_row_rects.append((path, row_rect))
            if hovered:
                ui.library_play_rects.append((path, play_rect))
                ui.library_delete_rects.append((path, delete_rect))
            if selected_library or playing_library:
                row_color = highlight if selected_library else (30, 42, 59)
                pygame.draw.rect(screen, row_color, row_rect, border_radius=7)
                if playing_library and active_midi.length > 0:
                    elapsed = playback_elapsed(active_midi) or 0.0
                    progress = max(0.0, min(1.0, elapsed / active_midi.length))
                    progress_rect = row_rect.copy()
                    progress_rect.width = max(1, round(row_rect.width * progress))
                    pygame.draw.rect(screen, (44, 82, 122), progress_rect, border_radius=7)
            else:
                pygame.draw.rect(screen, (19, 24, 35), row_rect, border_radius=7)
            label_color = text_primary if path.exists() else (192, 111, 111)
            draw_text(screen, path.stem, (row_rect.left + 8, row_rect.top + 7), label_color, scale=1, max_width=row_rect.width - 64)
            if hovered:
                pygame.draw.rect(screen, (34, 39, 52), delete_rect, border_radius=5)
                pygame.draw.rect(screen, (82, 91, 110), delete_rect, width=1, border_radius=5)
                pygame.draw.line(
                    screen,
                    text_muted,
                    (delete_rect.left + 5, delete_rect.top + 4),
                    (delete_rect.right - 5, delete_rect.bottom - 4),
                    2,
                )
                pygame.draw.line(
                    screen,
                    text_muted,
                    (delete_rect.right - 5, delete_rect.top + 4),
                    (delete_rect.left + 5, delete_rect.bottom - 4),
                    2,
                )
                draw_icon_button(screen, play_rect, "play", False, night)
            y += song_height + 4

    if ui.dragging_library_path is not None:
        mouse_x, mouse_y = pygame.mouse.get_pos()
        drag_rect = pygame.Rect(mouse_x + 10, mouse_y + 8, 150, 24)
        pygame.draw.rect(screen, (49, 63, 88), drag_rect, border_radius=7)
        pygame.draw.rect(screen, (129, 172, 235), drag_rect, width=1, border_radius=7)
        draw_text(screen, ui.dragging_library_label, (drag_rect.left + 8, drag_rect.top + 8), text_primary, scale=1, max_width=drag_rect.width - 16)

    if ui.pending_delete_playlist_index is not None and 0 <= ui.pending_delete_playlist_index < len(library.playlists):
        dialog_rect = pygame.Rect(22, 188, width - 44, 94)
        pygame.draw.rect(screen, (18, 23, 33), dialog_rect, border_radius=8)
        pygame.draw.rect(screen, (98, 108, 130), dialog_rect, width=1, border_radius=8)
        playlist_name = library.playlists[ui.pending_delete_playlist_index].name
        draw_text(screen, "DELETE PLAYLIST?", (dialog_rect.left + 12, dialog_rect.top + 12), text_primary, scale=1)
        draw_text(screen, playlist_name, (dialog_rect.left + 12, dialog_rect.top + 34), text_muted, scale=1, max_width=dialog_rect.width - 24)
        no_rect = pygame.Rect(dialog_rect.left + 12, dialog_rect.bottom - 32, 66, 22)
        yes_rect = pygame.Rect(dialog_rect.right - 78, dialog_rect.bottom - 32, 66, 22)
        ui.button_rects["confirm_delete_no"] = no_rect
        ui.button_rects["confirm_delete_yes"] = yes_rect
        draw_text_button(screen, no_rect, "KEEP", False, night)
        draw_text_button(screen, yes_rect, "DELETE", False, night)
    elif ui.pending_delete_playlist_track is not None or ui.pending_delete_library_path is not None:
        dialog_rect = pygame.Rect(22, 188, width - 44, 104)
        pygame.draw.rect(screen, (18, 23, 33), dialog_rect, border_radius=8)
        pygame.draw.rect(screen, (98, 108, 130), dialog_rect, width=1, border_radius=8)

        title = "DELETE TRACK?"
        subtitle = ""
        if ui.pending_delete_playlist_track is not None:
            playlist_index, song_index = ui.pending_delete_playlist_track
            if 0 <= playlist_index < len(library.playlists):
                playlist = library.playlists[playlist_index]
                title = "DELETE FROM PLAYLIST?"
                if 0 <= song_index < len(playlist.items):
                    subtitle = playlist.items[song_index].stem
        elif ui.pending_delete_library_path is not None:
            title = "REMOVE FROM LIBRARY?"
            subtitle = ui.pending_delete_library_path.stem

        draw_text(screen, title, (dialog_rect.left + 12, dialog_rect.top + 12), text_primary, scale=1)
        if subtitle:
            draw_text(screen, subtitle, (dialog_rect.left + 12, dialog_rect.top + 34), text_muted, scale=1, max_width=dialog_rect.width - 24)
        draw_text(screen, "This will not delete the file.", (dialog_rect.left + 12, dialog_rect.top + 56), text_muted, scale=1, max_width=dialog_rect.width - 24)

        no_rect = pygame.Rect(dialog_rect.left + 12, dialog_rect.bottom - 32, 66, 22)
        yes_rect = pygame.Rect(dialog_rect.right - 78, dialog_rect.bottom - 32, 66, 22)
        ui.button_rects["confirm_track_no"] = no_rect
        ui.button_rects["confirm_track_yes"] = yes_rect
        draw_text_button(screen, no_rect, "KEEP", False, night)
        draw_text_button(screen, yes_rect, "DELETE", False, night)


def draw_drop_hint(screen: pygame.Surface, night: bool) -> None:
    """Draw a small file-drop cue without relying on pygame.font."""

    width, _ = screen.get_size()
    color = (92, 98, 112) if not night else (58, 64, 78)
    tray_rect = pygame.Rect(0, 0, 132, 18)
    tray_rect.center = (width // 2, 20)
    pygame.draw.rect(screen, color, tray_rect, width=1, border_radius=7)
    pygame.draw.line(screen, color, (width // 2, 8), (width // 2, 23), 2)
    pygame.draw.line(screen, color, (width // 2, 23), (width // 2 - 7, 16), 2)
    pygame.draw.line(screen, color, (width // 2, 23), (width // 2 + 7, 16), 2)


def draw_playlist_bar(
    screen: pygame.Surface,
    playlist: Playlist | None,
    active_midi: ActiveMidiPlayback | None,
    night: bool,
) -> None:
    """Draw a quiet playlist rail: each block is one queued MIDI file."""

    if playlist is None:
        return

    if not playlist.items:
        draw_drop_hint(screen, night)
        return

    width, _ = screen.get_size()
    margin = 14
    top = 10
    bar_rect = pygame.Rect(margin, top, max(1, width - margin * 2), PLAYLIST_BAR_HEIGHT)
    overlay = pygame.Surface(bar_rect.size, pygame.SRCALPHA)
    pygame.draw.rect(overlay, (10, 12, 18, 164), overlay.get_rect(), border_radius=9)
    screen.blit(overlay, bar_rect.topleft)

    visible_count = min(len(playlist.items), 30)
    start_index = 0
    if len(playlist.items) > visible_count and playlist.current_index >= 0:
        half_window = visible_count // 2
        start_index = max(0, playlist.current_index - half_window)
        start_index = min(start_index, len(playlist.items) - visible_count)

    gap = 4
    total_gap = gap * (visible_count - 1)
    pill_width = max(6, (bar_rect.width - 20 - total_gap) / visible_count)
    pill_height = 14
    y = bar_rect.centery - pill_height // 2
    x = bar_rect.left + 10

    for offset in range(visible_count):
        item_index = start_index + offset
        item_rect = pygame.Rect(round(x), y, round(pill_width), pill_height)

        if item_index == playlist.current_index:
            base = (214, 220, 232)
            pygame.draw.rect(screen, base, item_rect, border_radius=5)
            if active_midi is not None and active_midi.length > 0:
                elapsed = playback_elapsed(active_midi) or 0.0
                progress = max(0.0, min(1.0, elapsed / active_midi.length))
                progress_rect = item_rect.copy()
                progress_rect.width = max(1, round(item_rect.width * progress))
                pygame.draw.rect(screen, (106, 181, 255), progress_rect, border_radius=5)
        elif item_index < playlist.current_index:
            pygame.draw.rect(screen, (62, 68, 82), item_rect, border_radius=5)
        else:
            pygame.draw.rect(screen, (34, 39, 52), item_rect, border_radius=5)
            pygame.draw.rect(screen, (73, 80, 96), item_rect, width=1, border_radius=5)

        x += pill_width + gap


def draw_song_progress_bar(
    screen: pygame.Surface,
    active_midi: ActiveMidiPlayback | None,
    ui: UIState | None,
    night: bool,
) -> None:
    """Draw a thin warm progress glow across the visual area."""

    if active_midi is None or active_midi.length <= 0:
        return

    elapsed = playback_elapsed(active_midi)
    if elapsed is None:
        return

    progress = max(0.0, min(1.0, elapsed / active_midi.length))
    if progress <= 0:
        return

    left = sidebar_width(ui)
    width = screen.get_width() - left
    if width <= 0:
        return

    y = screen.get_height() - 8
    bar_width = round(width * progress)
    glow_color = (255, 218, 86) if not night else (210, 172, 58)
    glow = pygame.Surface((width, 12), pygame.SRCALPHA)
    pygame.draw.rect(glow, (*glow_color, 36), pygame.Rect(0, 0, bar_width, 12), border_radius=6)
    pygame.draw.rect(glow, (*glow_color, 126), pygame.Rect(0, 4, bar_width, 3), border_radius=2)
    pygame.draw.rect(glow, (*glow_color, 220), pygame.Rect(0, 5, bar_width, 1))
    screen.blit(glow, (left, y))


def draw_frame(
    screen: pygame.Surface,
    states: dict[str, ZoneState],
    octave_states: dict[tuple[str, int], ZoneState],
    night: bool,
    library: PlaylistLibrary | None = None,
    ui: UIState | None = None,
    active_midi: ActiveMidiPlayback | None = None,
    visual_mode: str = "bars",
) -> None:
    screen.fill(NIGHT_BACKGROUND if night else BACKGROUND)
    width, height = screen.get_size()
    left_offset = sidebar_width(ui)
    visual_width = max(1, width - left_offset)
    zone_width = visual_width / len(NOTE_ORDER)
    brightness = ui.brightness if ui is not None else 1.0

    selected_visual_mode = ui.visual_mode if ui is not None else visual_mode
    if selected_visual_mode == "rings":
        draw_ring_visualizer(screen, octave_states, night, ui, active_midi)
    elif selected_visual_mode == "spiral_ring":
        draw_spiral_ring_visualizer(screen, octave_states, night, ui, active_midi)
    elif selected_visual_mode == "spiral":
        draw_spiral_visualizer(screen, octave_states, night, ui, active_midi)
    elif selected_visual_mode == "leds":
        draw_led_ring_visualizer(screen, octave_states, night, ui, active_midi)
    elif selected_visual_mode == "led2":
        draw_led2_visualizer(screen, octave_states, night, ui, active_midi)
    else:
        for index, note in enumerate(NOTE_ORDER):
            left = left_offset + round(index * zone_width)
            right = left_offset + round((index + 1) * zone_width)
            rect = pygame.Rect(left, 0, right - left, height)
            draw_zone(screen, rect, note, visible_zone_intensity(states[note]), night, brightness)
            if index > 0:
                pygame.draw.line(screen, DIVIDER_COLOR, (left, 0), (left, height), 1)

    if library is not None and ui is not None:
        draw_sidebar(screen, library, ui, active_midi, night)
    draw_song_progress_bar(screen, active_midi, ui, night)
    pygame.display.flip()


def update_demo_mode(
    elapsed: float,
    events: list[VisualNoteEvent],
    states: dict[str, ZoneState],
    last_slot: int | None,
    night: bool,
    ui: UIState | None = None,
    octave_states: dict[tuple[str, int], ZoneState] | None = None,
) -> int | None:
    cycle_length = len(events) * DEMO_NOTE_SECONDS + DEMO_REST_SECONDS
    cycle_time = elapsed % cycle_length

    if cycle_time >= len(events) * DEMO_NOTE_SECONDS:
        return None

    slot = int(cycle_time // DEMO_NOTE_SECONDS)
    if slot != last_slot:
        event = events[slot]
        trigger_note(
            states,
            event.note,
            event.octave,
            night,
            ui,
            event.velocity,
            octave_states,
        )
    return slot


def update_midi_mode(
    elapsed: float,
    events: list[VisualNoteEvent],
    midi_length: float,
    states: dict[str, ZoneState],
    next_index: int,
    last_playback_time: float | None,
    night: bool,
    ui: UIState | None = None,
    octave_states: dict[tuple[str, int], ZoneState] | None = None,
) -> tuple[int, float | None, bool, list[VisualNoteEvent]]:
    triggered_events: list[VisualNoteEvent] = []
    playlist_item_end = midi_length + DEMO_REST_SECONDS
    if elapsed > playlist_item_end:
        return next_index, None, True, triggered_events

    playback_time = min(elapsed, midi_length)

    if last_playback_time is not None and playback_time < last_playback_time:
        next_index = 0

    while next_index < len(events) and events[next_index].start <= playback_time:
        event = events[next_index]
        trigger_note(
            states,
            event.note,
            event.octave,
            night,
            ui,
            event.velocity,
            octave_states,
        )
        triggered_events.append(event)
        next_index += 1

    return next_index, playback_time, False, triggered_events


def pressed_keyboard_notes() -> Iterable[str]:
    pressed = pygame.key.get_pressed()
    for note, key_code in NOTE_TO_KEY_CODE.items():
        if pressed[key_code]:
            yield note


def handle_keyboard_mode(
    states: dict[str, ZoneState],
    tones: dict[tuple[str, int, bool, int, str], AudioPlayer],
    previously_pressed: set[str],
    night: bool,
    ui: UIState | None = None,
    octave_states: dict[tuple[str, int], ZoneState] | None = None,
) -> set[str]:
    """Light notes continuously, but play tone once per key press."""

    current_pressed = set(pressed_keyboard_notes())
    sharpness = ui.tone_sharpness if ui is not None else 1.0
    instrument = native_instrument_for_audio_mode(ui.audio_mode if ui is not None else "bells")
    for note in current_pressed:
        trigger_note(states, note, 4, night, ui, 112, octave_states)
        if note not in previously_pressed:
            key = tone_cache_key(note, 4, night, sharpness, instrument)
            if key not in tones:
                tone = make_keyboard_tone_file(note, night, sharpness, instrument)
                if tone is not None:
                    tones[key] = tone
            tone = tones.get(key)
            if tone is not None:
                tone.start()
    return current_pressed


def play_midi_app_tones(
    events: list[VisualNoteEvent],
    tone_bank: dict[tuple[str, int, bool, int, str], AudioPlayer],
    night: bool,
    sharpness: float,
    audio_mode: str,
) -> None:
    """Play clear native tones for the strongest current MIDI hit."""

    if not events:
        return

    selected_event = max(
        events,
        key=lambda event: (
            event.velocity,
            event.octave,
            NOTE_MAP[event.note]["pitch_class"],
        ),
    )
    instrument = native_instrument_for_audio_mode(audio_mode)
    amount = sharpness_amount(sharpness)
    volume = APP_TONE_VOLUME * (0.82 if night else 1.0) * (1.0 - 0.22 * amount)
    octave = app_tone_octave(selected_event.octave)
    key = tone_cache_key(selected_event.note, octave, night, sharpness, instrument)
    if key not in tone_bank:
        duration, attack, release, harmonic = app_tone_profile(sharpness, instrument)
        tone = make_app_tone_file(
            selected_event.note,
            octave,
            night,
            duration,
            attack,
            release,
            harmonic,
            volume,
            instrument,
        )
        if tone is not None:
            tone_bank[key] = tone
    tone = tone_bank.get(key)
    if tone is not None:
        if amount > 0.25:
            for other_key, other_tone in tone_bank.items():
                if other_key != key and other_tone.is_running():
                    other_tone.stop()
        tone.start()


def warm_app_tone_cache(
    events: list[VisualNoteEvent],
    tone_bank: dict[tuple[str, int, bool, int, str], AudioPlayer],
    night: bool,
    sharpness: float,
    audio_mode: str,
) -> None:
    """Pre-render note tones so app-tone playback starts cleanly."""

    instrument = native_instrument_for_audio_mode(audio_mode)
    amount = sharpness_amount(sharpness)
    volume = APP_TONE_VOLUME * (0.82 if night else 1.0) * (1.0 - 0.22 * amount)
    duration, attack, release, harmonic = app_tone_profile(sharpness, instrument)
    for event in events:
        octave = app_tone_octave(event.octave)
        key = tone_cache_key(event.note, octave, night, sharpness, instrument)
        if key not in tone_bank:
            tone = make_app_tone_file(
                event.note,
                octave,
                night,
                duration,
                attack,
                release,
                harmonic,
                volume,
                instrument,
            )
            if tone is not None:
                tone_bank[key] = tone


def play_cell_tone(
    note: str,
    octave: int,
    tone_bank: dict[tuple[str, int, bool, int, str], AudioPlayer],
    night: bool,
    sharpness: float,
    audio_mode: str,
) -> None:
    """Play a short pad tone for a clicked visual cell without touching song audio."""

    instrument = native_instrument_for_audio_mode(audio_mode)
    tone_octave = app_tone_octave(octave)
    key = tone_cache_key(note, tone_octave, night, sharpness, instrument)
    if key not in tone_bank:
        duration, attack, release, harmonic = app_tone_profile(sharpness, instrument)
        tone = make_app_tone_file(
            note,
            tone_octave,
            night,
            duration,
            attack,
            release,
            harmonic,
            APP_TONE_VOLUME * (0.84 if night else 1.0),
            instrument,
        )
        if tone is not None:
            tone_bank[key] = tone
    tone = tone_bank.get(key)
    if tone is not None:
        tone.start()


def reset_states(states: dict[str, ZoneState]) -> None:
    """Clear all current glow values before loading a new song."""

    for state in states.values():
        state.intensity = 0.0
        state.target = 0.0
        state.pulse = 0.0
        state.pulse_target = 0.0
        state.pulse_attack_speed = PULSE_ATTACK_SPEED
        state.pulse_release_speed = PULSE_RELEASE_SPEED
        state.pulse_decay_speed = PULSE_DECAY_SPEED
        state.sustain_decay_speed = SUSTAIN_DECAY_SPEED
        state.sustain_smooth_speed = SUSTAIN_SMOOTH_SPEED


def is_midi_file(path: Path) -> bool:
    return path.suffix.lower() in {".mid", ".midi"}


def collect_midi_paths(path: Path) -> list[Path]:
    """Return MIDI files from a dropped file or folder."""

    if path.is_dir():
        midi_paths = [
            child
            for child in path.rglob("*")
            if child.is_file() and is_midi_file(child)
        ]
        return sorted(midi_paths, key=lambda child: child.name.lower())

    if path.is_file() and is_midi_file(path):
        return [path]

    return []


def filtered_library_items(library: PlaylistLibrary, query: str) -> list[Path]:
    """Return saved library songs matching the current search text."""

    clean_query = query.strip().lower()
    if not clean_query:
        return library.library_items
    return [
        path
        for path in library.library_items
        if clean_query in path.stem.lower() or clean_query in path.name.lower()
    ]


def add_track_to_playlist(playlist: Playlist, path: Path) -> int:
    """Add one library track to a playlist and return its new index."""

    playlist.items.append(path)
    if playlist.current_index < 0:
        playlist.current_index = len(playlist.items) - 1
    return len(playlist.items) - 1


def update_playlist_caption(
    playlist: Playlist,
    active_midi: ActiveMidiPlayback | None,
    status: str | None = None,
) -> None:
    """Use the window title for details this pygame build cannot draw as text."""

    if status:
        pygame.display.set_caption(f"LumaScale Phase 1 - {status}")
        return

    if active_midi is not None and playlist.has_current():
        pygame.display.set_caption(
            f"LumaScale Phase 1 - {playlist.name} - {playlist.current_index + 1}/{len(playlist.items)} "
            f"{active_midi.source_path.name}"
        )
    elif playlist.items:
        pygame.display.set_caption(
            f"LumaScale Phase 1 - {playlist.name} ready ({len(playlist.items)} files)"
        )
    else:
        pygame.display.set_caption(f"LumaScale Phase 1 - Drop MIDI files into {playlist.name}")


def start_midi_playback(
    path: Path,
    states: dict[str, ZoneState],
    previous_playback: ActiveMidiPlayback | None,
    no_audio: bool,
    audio_mode: str,
    sharpness: float = 1.0,
    tempo: float = 1.0,
    bass: float = 1.0,
) -> ActiveMidiPlayback:
    """Load a MIDI file, restart visual state, and begin optional audio."""

    midi_result = load_midi_events(path)

    if previous_playback is not None and previous_playback.audio_player is not None:
        previous_playback.audio_player.stop()

    reset_states(states)
    visual_events, _ = ensure_visual_map_for_midi(path, midi_result)

    audio_player = None
    if not no_audio:
        audio_player = make_midi_audio_file(
            midi_result.midi_data,
            path,
            midi_result.length + DEMO_REST_SECONDS,
            sharpness,
            tempo,
            audio_mode,
            bass,
        )

    playback = ActiveMidiPlayback(
        source_path=path,
        events=visual_events,
        length=midi_result.length,
        start_ticks=pygame.time.get_ticks(),
        audio_player=audio_player,
        tempo=clamp_tempo(tempo),
        bpm=midi_result.bpm,
    )
    if playback.audio_player is not None:
        playback.audio_player.start()

    pygame.display.set_caption(f"LumaScale Phase 1 - {path.name}")
    return playback


def start_playlist_item(
    playlist: Playlist,
    index: int,
    states: dict[str, ZoneState],
    previous_playback: ActiveMidiPlayback | None,
    no_audio: bool,
    audio_mode: str,
    sharpness: float = 1.0,
    tempo: float = 1.0,
    bass: float = 1.0,
) -> ActiveMidiPlayback | None:
    """Start a playlist item by index."""

    if not 0 <= index < len(playlist.items):
        return previous_playback

    playback = start_midi_playback(
        playlist.items[index],
        states,
        previous_playback,
        no_audio,
        audio_mode,
        sharpness,
        tempo,
        bass,
    )
    playlist.current_index = index
    update_playlist_caption(playlist, playback)
    return playback


def playlist_current_path(playlist: Playlist) -> Path | None:
    """Return the playlist's selected path without changing playback."""

    if not playlist.has_current():
        return playlist.items[0] if playlist.items else None
    return playlist.items[playlist.current_index]


def active_matches_path(active_midi: ActiveMidiPlayback | None, path: Path | None) -> bool:
    return active_midi is not None and path is not None and active_midi.source_path == path


def start_library_item(
    path: Path,
    states: dict[str, ZoneState],
    previous_playback: ActiveMidiPlayback | None,
    no_audio: bool,
    audio_mode: str,
    sharpness: float = 1.0,
    tempo: float = 1.0,
    bass: float = 1.0,
) -> ActiveMidiPlayback | None:
    """Start a library item without adding it to a playlist."""

    return start_midi_playback(path, states, previous_playback, no_audio, audio_mode, sharpness, tempo, bass)


def play_or_resume_selected_item(
    library: PlaylistLibrary,
    ui: UIState,
    states: dict[str, ZoneState],
    active_midi: ActiveMidiPlayback | None,
    no_audio: bool,
) -> ActiveMidiPlayback | None:
    """Play the selected library song or playlist song."""

    playlist = library.selected()
    selected_library_path = ui.selected_library_path
    if selected_library_path is not None:
        if active_matches_path(active_midi, selected_library_path):
            if active_midi is not None and active_midi.paused:
                return resume_playlist_playback(playlist, active_midi)
            return active_midi
        return start_library_item(
            selected_library_path,
            states,
            active_midi,
            no_audio,
            ui.audio_mode,
            ui.tone_sharpness,
            ui.tempo,
            ui.bass,
        )

    selected_playlist_path = playlist_current_path(playlist)
    if selected_playlist_path is None:
        return active_midi
    if active_matches_path(active_midi, selected_playlist_path):
        if active_midi is not None and active_midi.paused:
            return resume_playlist_playback(playlist, active_midi)
        return active_midi

    index = playlist.current_index if playlist.has_current() else 0
    return start_playlist_item(
        playlist,
        index,
        states,
        active_midi,
        no_audio,
        ui.audio_mode,
        ui.tone_sharpness,
        ui.tempo,
        ui.bass,
    )


def prepare_app_tones_for_playback(
    playback: ActiveMidiPlayback | None,
    tone_bank: dict[tuple[str, int, bool, int, str], AudioPlayer],
    audio_mode: str,
    no_audio: bool,
    night: bool,
    sharpness: float,
) -> None:
    """Warm the native tone cache when app-tone MIDI playback starts."""

    if playback is None or not is_native_audio_mode(audio_mode) or no_audio:
        return
    warm_app_tone_cache(playback.events, tone_bank, night, sharpness, audio_mode)


def stop_active_playback(active_midi: ActiveMidiPlayback | None) -> None:
    if active_midi is not None and active_midi.audio_player is not None:
        active_midi.audio_player.stop()


def start_next_playlist_item(
    playlist: Playlist,
    states: dict[str, ZoneState],
    active_midi: ActiveMidiPlayback | None,
    no_audio: bool,
    audio_mode: str,
    sharpness: float = 1.0,
    tempo: float = 1.0,
    bass: float = 1.0,
) -> ActiveMidiPlayback | None:
    """Advance to the next queued MIDI file, or stop at the end."""

    next_index = playlist.current_index + 1
    while next_index < len(playlist.items):
        try:
            return start_playlist_item(
                playlist,
                next_index,
                states,
                active_midi,
                no_audio,
                audio_mode,
                sharpness,
                tempo,
                bass,
            )
        except (FileNotFoundError, RuntimeError, ValueError) as exc:
            print(f"Skipping playlist item: {exc}", file=sys.stderr)
            playlist.current_index = next_index
            next_index += 1

    stop_active_playback(active_midi)
    reset_states(states)
    update_playlist_caption(playlist, None)
    return None


def start_previous_playlist_item(
    playlist: Playlist,
    states: dict[str, ZoneState],
    active_midi: ActiveMidiPlayback | None,
    no_audio: bool,
    audio_mode: str,
    sharpness: float = 1.0,
    tempo: float = 1.0,
    bass: float = 1.0,
) -> ActiveMidiPlayback | None:
    """Move back one playlist item, or restart the current first item."""

    if not playlist.items:
        return active_midi

    previous_index = max(0, playlist.current_index - 1)
    if playlist.current_index < 0:
        previous_index = 0
    try:
        return start_playlist_item(
            playlist,
            previous_index,
            states,
            active_midi,
            no_audio,
            audio_mode,
            sharpness,
            tempo,
            bass,
        )
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        print(f"Could not start previous playlist item: {exc}", file=sys.stderr)
        update_playlist_caption(playlist, active_midi, "Could not load MIDI")
        return active_midi


def restart_playlist_item(
    playlist: Playlist,
    states: dict[str, ZoneState],
    active_midi: ActiveMidiPlayback | None,
    no_audio: bool,
    audio_mode: str,
    sharpness: float = 1.0,
    tempo: float = 1.0,
    bass: float = 1.0,
) -> ActiveMidiPlayback | None:
    """Restart the current item, or start the first queued item."""

    if not playlist.items:
        return active_midi

    index = playlist.current_index if playlist.has_current() else 0
    try:
        return start_playlist_item(
            playlist,
            index,
            states,
            active_midi,
            no_audio,
            audio_mode,
            sharpness,
            tempo,
            bass,
        )
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        print(f"Could not restart playlist item: {exc}", file=sys.stderr)
        update_playlist_caption(playlist, active_midi, "Could not load MIDI")
        return active_midi


def play_or_resume_playlist_item(
    playlist: Playlist,
    states: dict[str, ZoneState],
    active_midi: ActiveMidiPlayback | None,
    no_audio: bool,
    audio_mode: str,
    sharpness: float = 1.0,
    tempo: float = 1.0,
    bass: float = 1.0,
) -> ActiveMidiPlayback | None:
    """Start the selected song, or resume it when paused."""

    if active_midi is not None and active_midi.paused:
        return resume_playlist_playback(playlist, active_midi)
    if active_midi is None:
        return restart_playlist_item(
            playlist,
            states,
            active_midi,
            no_audio,
            audio_mode,
            sharpness,
            tempo,
            bass,
        )
    return active_midi


def clear_playlist(
    playlist: Playlist,
    states: dict[str, ZoneState],
    active_midi: ActiveMidiPlayback | None,
) -> None:
    """Clear the queue and stop playback."""

    stop_active_playback(active_midi)
    playlist.clear()
    reset_states(states)
    update_playlist_caption(playlist, None)


def stop_playlist_playback(
    playlist: Playlist,
    states: dict[str, ZoneState],
    active_midi: ActiveMidiPlayback | None,
) -> None:
    """Stop audio and visual playback, keeping the playlist selection."""

    stop_active_playback(active_midi)
    reset_states(states)
    update_playlist_caption(playlist, None, "Stopped")


def event_index_after(events: list[VisualNoteEvent], elapsed: float) -> int:
    """Find the first MIDI event after the requested playback time."""

    index = 0
    while index < len(events) and events[index].start <= elapsed:
        index += 1
    return index


def pause_playlist_playback(
    playlist: Playlist,
    active_midi: ActiveMidiPlayback | None,
) -> None:
    """Pause playback without clearing the selected song."""

    if active_midi is None or active_midi.paused:
        return
    active_midi.pause_elapsed = min(active_midi.length, playback_elapsed(active_midi) or 0.0)
    active_midi.paused = True
    stop_active_playback(active_midi)
    update_playlist_caption(playlist, active_midi, "Paused")


def resume_playlist_playback(
    playlist: Playlist,
    active_midi: ActiveMidiPlayback | None,
) -> ActiveMidiPlayback | None:
    """Resume paused playback at the current song position."""

    if active_midi is None:
        return None
    elapsed = min(active_midi.length, active_midi.pause_elapsed)
    active_midi.start_ticks = pygame.time.get_ticks() - round(
        audio_offset_for_elapsed(active_midi, elapsed) * 1000
    )
    active_midi.next_index = event_index_after(active_midi.events, elapsed)
    active_midi.last_playback_time = elapsed
    active_midi.paused = False
    if active_midi.audio_player is not None:
        active_midi.audio_player.start(audio_offset_for_elapsed(active_midi, elapsed))
    update_playlist_caption(playlist, active_midi)
    return active_midi


def seek_playlist_playback(
    playlist: Playlist,
    states: dict[str, ZoneState],
    active_midi: ActiveMidiPlayback | None,
    seconds: float,
) -> ActiveMidiPlayback | None:
    """Move within the current song by a number of seconds."""

    if active_midi is None:
        return None

    current = playback_elapsed(active_midi) or 0.0
    elapsed = max(0.0, min(active_midi.length, current + seconds))
    reset_states(states)
    active_midi.next_index = event_index_after(active_midi.events, elapsed)
    active_midi.last_playback_time = elapsed

    if active_midi.paused:
        active_midi.pause_elapsed = elapsed
    else:
        active_midi.start_ticks = pygame.time.get_ticks() - round(
            audio_offset_for_elapsed(active_midi, elapsed) * 1000
        )
        if active_midi.audio_player is not None:
            active_midi.audio_player.start(audio_offset_for_elapsed(active_midi, elapsed))

    update_playlist_caption(playlist, active_midi, f"Seek {format_time(elapsed)}")
    return active_midi


def refresh_midi_sound_settings(
    active_midi: ActiveMidiPlayback | None,
    sharpness: float,
    tempo: float,
    bass: float,
    no_audio: bool,
    audio_mode: str = "midi",
) -> None:
    """Rebuild the current whole-MIDI synth audio after tone setting changes."""

    if active_midi is None:
        return
    elapsed = min(active_midi.length, playback_elapsed(active_midi) or 0.0)
    active_midi.tempo = clamp_tempo(tempo)
    active_midi.next_index = event_index_after(active_midi.events, elapsed)
    active_midi.last_playback_time = elapsed
    if active_midi.paused:
        active_midi.pause_elapsed = elapsed
    else:
        active_midi.start_ticks = pygame.time.get_ticks() - round(
            audio_offset_for_elapsed(active_midi, elapsed) * 1000
        )
    if no_audio:
        return
    if active_midi.audio_player is not None:
        active_midi.audio_player.stop()
    try:
        midi_result = load_midi_events(active_midi.source_path)
        active_midi.audio_player = make_midi_audio_file(
            midi_result.midi_data,
            active_midi.source_path,
            active_midi.length + DEMO_REST_SECONDS,
            sharpness,
            active_midi.tempo,
            audio_mode,
            bass,
        )
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        print(f"Could not update MIDI sound settings: {exc}", file=sys.stderr)
        active_midi.audio_player = None
        return

    if active_midi.paused or active_midi.audio_player is None:
        return
    active_midi.audio_player.start(audio_offset_for_elapsed(active_midi, elapsed))


def begin_playlist_rename(ui: UIState, playlist: Playlist) -> None:
    ui.renaming_playlist = True
    ui.rename_buffer = playlist.name


def commit_playlist_rename(ui: UIState, playlist: Playlist) -> None:
    new_name = ui.rename_buffer.strip() or playlist.name
    playlist.name = new_name[:28]
    ui.renaming_playlist = False
    ui.rename_buffer = ""
    update_playlist_caption(playlist, None, f"Renamed {playlist.name}")


def cancel_playlist_rename(ui: UIState) -> None:
    ui.renaming_playlist = False
    ui.rename_buffer = ""


def delete_playlist_at(
    library: PlaylistLibrary,
    index: int,
    ui: UIState,
    states: dict[str, ZoneState],
    active_midi: ActiveMidiPlayback | None,
) -> ActiveMidiPlayback | None:
    """Delete a playlist after confirmation, preserving unrelated playback."""

    if not 0 <= index < len(library.playlists):
        ui.pending_delete_playlist_index = None
        return active_midi

    playlist_to_delete = library.playlists[index]
    should_stop = active_midi is not None and active_midi.source_path in playlist_to_delete.items
    if should_stop:
        stop_active_playback(active_midi)
        reset_states(states)
        active_midi = None

    del library.playlists[index]
    if not library.playlists:
        library.add_playlist()

    if library.selected_index >= len(library.playlists):
        library.selected_index = len(library.playlists) - 1
    elif library.selected_index > index:
        library.selected_index -= 1
    elif library.selected_index == index:
        library.selected_index = max(0, min(index, len(library.playlists) - 1))

    shifted_expanded: set[int] = set()
    for expanded_index in ui.expanded_playlist_indices:
        if expanded_index == index:
            continue
        shifted_expanded.add(expanded_index - 1 if expanded_index > index else expanded_index)
    shifted_expanded.add(library.selected_index)
    ui.expanded_playlist_indices = shifted_expanded
    ui.song_scroll = 0
    ui.playlist_scroll = min(ui.playlist_scroll, max(0, len(library.playlists) - 1))
    ui.pending_delete_playlist_index = None
    ui.selected_library_path = None
    cancel_playlist_rename(ui)
    update_playlist_caption(library.selected(), active_midi, "Playlist deleted")
    return active_midi


def delete_selected_playlist(
    library: PlaylistLibrary,
    ui: UIState,
    states: dict[str, ZoneState],
    active_midi: ActiveMidiPlayback | None,
) -> ActiveMidiPlayback | None:
    return delete_playlist_at(library, library.selected_index, ui, states, active_midi)


def delete_playlist_track(
    playlist: Playlist,
    index: int,
    ui: UIState,
    states: dict[str, ZoneState],
    active_midi: ActiveMidiPlayback | None,
) -> ActiveMidiPlayback | None:
    """Remove one MIDI file from the playlist without deleting it from disk."""

    if not 0 <= index < len(playlist.items):
        return active_midi

    deleted_path = playlist.items[index]
    deleting_current = index == playlist.current_index
    deleting_active = active_midi is not None and active_midi.source_path == deleted_path
    deleting_before_current = 0 <= playlist.current_index and index < playlist.current_index
    del playlist.items[index]

    if not playlist.items:
        if deleting_active:
            stop_active_playback(active_midi)
            reset_states(states)
            active_midi = None
        playlist.current_index = -1
        ui.song_scroll = 0
        update_playlist_caption(playlist, active_midi, "Track removed")
        return active_midi

    if deleting_active:
        stop_active_playback(active_midi)
        playlist.current_index = min(index, len(playlist.items) - 1)
        reset_states(states)
        update_playlist_caption(playlist, None, "Track removed")
        return None

    if deleting_current:
        playlist.current_index = min(index, len(playlist.items) - 1)
        update_playlist_caption(playlist, active_midi, "Track removed")
        return active_midi

    if deleting_before_current:
        playlist.current_index -= 1
    elif playlist.current_index >= len(playlist.items):
        playlist.current_index = len(playlist.items) - 1

    max_scroll = max(0, len(playlist.items) - 1)
    ui.song_scroll = min(ui.song_scroll, max_scroll)
    update_playlist_caption(playlist, active_midi, "Track removed")
    return active_midi


def audio_mode_label(audio_mode: str) -> str:
    return AUDIO_MODE_LABELS.get(audio_mode, audio_mode.replace("_", " "))


def next_audio_mode(audio_mode: str) -> str:
    try:
        index = AUDIO_MODES.index(audio_mode)
    except ValueError:
        return AUDIO_MODES[0]
    return AUDIO_MODES[(index + 1) % len(AUDIO_MODES)]


def visual_mode_button_label(visual_mode: str) -> str:
    return {
        "bars": "BARS",
        "rings": "RING",
        "spiral_ring": "SPRL RING",
        "spiral": "SPRL LED",
        "leds": "LED",
        "led2": "LED2",
    }.get(visual_mode, "BARS")


def next_visual_mode(visual_mode: str) -> str:
    try:
        index = VISUAL_MODES.index(visual_mode)
    except ValueError:
        return VISUAL_MODES[0]
    return VISUAL_MODES[(index + 1) % len(VISUAL_MODES)]


def visual_mode_caption(visual_mode: str) -> str:
    return {
        "bars": "Bar visualizer",
        "rings": "Ring visualizer",
        "spiral_ring": "Spiral ring visualizer",
        "spiral": "Spiral LED visualizer",
        "leds": f"{LED_TOTAL_COUNT} LED note-even preview",
        "led2": f"{LED2_TOTAL_COUNT} LED cell preview",
    }.get(visual_mode, "Bar visualizer")


def adjust_brightness(ui: UIState, amount: float) -> None:
    """Nudge the single brightness slider."""

    ui.brightness = clamp_brightness(ui.brightness + amount)


def switch_input_mode(
    ui: UIState,
    states: dict[str, ZoneState],
    active_midi: ActiveMidiPlayback | None,
    keyboard_tones: dict[tuple[str, int, bool, int, str], AudioPlayer],
    no_audio: bool,
    night: bool,
) -> tuple[str, ActiveMidiPlayback | None]:
    """Toggle between playlist MIDI playback and manual keyboard notes."""

    if ui.input_mode == "midi":
        stop_active_playback(active_midi)
        reset_states(states)
        if not keyboard_tones and not no_audio:
            keyboard_tones.update(
                make_keyboard_tones(
                    night,
                    ui.tone_sharpness,
                    native_instrument_for_audio_mode(ui.audio_mode),
                )
            )
        ui.input_mode = "keyboard"
        pygame.display.set_caption("LumaScale Phase 1 - Keyboard Mode")
        return ui.input_mode, None

    for tone in keyboard_tones.values():
        tone.stop()
    reset_states(states)
    ui.input_mode = "midi"
    return ui.input_mode, active_midi


def handle_playlist_rename_event(event: pygame.event.Event, ui: UIState, playlist: Playlist) -> bool:
    """Return True when a keyboard event was consumed by rename editing."""

    if not ui.renaming_playlist:
        return False

    if event.type == pygame.TEXTINPUT:
        text = "".join(char for char in event.text if char.isalnum() or char in " -_")
        ui.rename_buffer = (ui.rename_buffer + text)[:28]
        return True

    if event.type == pygame.KEYDOWN:
        if event.key == pygame.K_RETURN:
            commit_playlist_rename(ui, playlist)
            return True
        if event.key == pygame.K_ESCAPE:
            cancel_playlist_rename(ui)
            return True
        if event.key == pygame.K_BACKSPACE:
            ui.rename_buffer = ui.rename_buffer[:-1]
            return True

    return False


def handle_library_search_event(event: pygame.event.Event, ui: UIState) -> bool:
    """Return True when keyboard input edits the library search box."""

    if not ui.library_search_active:
        return False

    if event.type == pygame.TEXTINPUT:
        text = "".join(char for char in event.text if char.isalnum() or char in " -_().")
        ui.library_search = (ui.library_search + text)[:32]
        ui.library_scroll = 0
        return True

    if event.type == pygame.KEYDOWN:
        if event.key == pygame.K_ESCAPE:
            ui.library_search_active = False
            return True
        if event.key == pygame.K_RETURN:
            ui.library_search_active = False
            return True
        if event.key == pygame.K_BACKSPACE:
            ui.library_search = ui.library_search[:-1]
            ui.library_scroll = 0
            return True
        if event.key == pygame.K_DELETE:
            ui.library_search = ""
            ui.library_scroll = 0
            return True
        # Keep transport shortcuts from firing while search has focus.
        return True

    return False


def handle_app_mouse_down(
    pos: tuple[int, int],
    screen_size: tuple[int, int],
    library: PlaylistLibrary,
    ui: UIState,
    states: dict[str, ZoneState],
    octave_states: dict[tuple[str, int], ZoneState],
    active_midi: ActiveMidiPlayback | None,
    no_audio: bool,
    keyboard_tones: dict[tuple[str, int, bool, int, str], AudioPlayer],
    night: bool,
    music_debugger: MusicDebuggerClient | None = None,
) -> ActiveMidiPlayback | None:
    """Handle left-sidebar controls and row selection."""

    playlist = library.selected()

    if ui.pending_delete_playlist_index is not None:
        yes_rect = ui.button_rects.get("confirm_delete_yes")
        no_rect = ui.button_rects.get("confirm_delete_no")
        if yes_rect is not None and yes_rect.collidepoint(pos):
            return delete_playlist_at(
                library,
                ui.pending_delete_playlist_index,
                ui,
                states,
                active_midi,
            )
        if no_rect is not None and no_rect.collidepoint(pos):
            ui.pending_delete_playlist_index = None
        return active_midi

    if ui.pending_delete_playlist_track is not None or ui.pending_delete_library_path is not None:
        yes_rect = ui.button_rects.get("confirm_track_yes")
        no_rect = ui.button_rects.get("confirm_track_no")
        if yes_rect is not None and yes_rect.collidepoint(pos):
            if ui.pending_delete_playlist_track is not None:
                playlist_index, song_index = ui.pending_delete_playlist_track
                ui.pending_delete_playlist_track = None
                return delete_playlist_track(
                    library.playlists[playlist_index],
                    song_index,
                    ui,
                    states,
                    active_midi,
                )
            if ui.pending_delete_library_path is not None:
                path = ui.pending_delete_library_path
                ui.pending_delete_library_path = None
                return delete_library_track(library, path, ui, states, active_midi)
        if no_rect is not None and no_rect.collidepoint(pos):
            ui.pending_delete_playlist_track = None
            ui.pending_delete_library_path = None
        return active_midi

    clicked_buttons = [
        (rect.width * rect.height, -order, action, rect)
        for order, (action, rect) in enumerate(ui.button_rects.items())
        if rect.collidepoint(pos)
    ]
    clicked_buttons.sort()

    for _, _, action, rect in clicked_buttons:
        if action == "toggle":
            ui.sidebar_open = not ui.sidebar_open
            return active_midi
        if action == "play":
            ui.input_mode = "midi"
            return play_or_resume_selected_item(library, ui, states, active_midi, no_audio)
        if action == "pause":
            pause_playlist_playback(playlist, active_midi)
            return active_midi
        if action == "stop":
            stop_playlist_playback(playlist, states, active_midi)
            return None
        if action == "seek_forward":
            return seek_playlist_playback(playlist, states, active_midi, 10.0)
        if action == "seek_back":
            return seek_playlist_playback(playlist, states, active_midi, -10.0)
        if action == "next":
            ui.input_mode = "midi"
            return start_next_playlist_item(
                playlist,
                states,
                active_midi,
                no_audio,
                ui.audio_mode,
                ui.tone_sharpness,
                ui.tempo,
                ui.bass,
            )
        if action == "prev":
            ui.input_mode = "midi"
            return start_previous_playlist_item(
                playlist,
                states,
                active_midi,
                no_audio,
                ui.audio_mode,
                ui.tone_sharpness,
                ui.tempo,
                ui.bass,
            )
        if action == "music_debugger":
            if music_debugger is None:
                ui.music_debugger_open = False
                return active_midi
            if music_debugger.is_running():
                music_debugger.stop()
                ui.music_debugger_open = False
                update_playlist_caption(playlist, active_midi, "Debugger closed")
            else:
                ui.music_debugger_open = music_debugger.start()
                if ui.music_debugger_open:
                    send_music_debugger_display_mode(music_debugger, ui.visual_mode)
                    send_music_debugger_timeline(music_debugger, active_midi)
                update_playlist_caption(
                    playlist,
                    active_midi,
                    "Debugger open" if ui.music_debugger_open else "Debugger failed",
                )
            return active_midi
        if action == "auto":
            ui.autoplay = not ui.autoplay
            update_playlist_caption(playlist, active_midi, "Autoplay on" if ui.autoplay else "Autoplay off")
            return active_midi
        if action == "clear":
            clear_playlist(playlist, states, active_midi)
            return None
        if action == "mode":
            _, active_midi = switch_input_mode(
                ui, states, active_midi, keyboard_tones, no_audio, night
            )
            return active_midi
        if action == "visual_mode":
            ui.visual_mode = next_visual_mode(ui.visual_mode)
            if music_debugger is not None:
                send_music_debugger_display_mode(music_debugger, ui.visual_mode)
            update_playlist_caption(playlist, active_midi, visual_mode_caption(ui.visual_mode))
            return active_midi
        if action == "audio_mode":
            ui.audio_mode = next_audio_mode(ui.audio_mode)
            refresh_midi_sound_settings(
                active_midi,
                ui.tone_sharpness,
                ui.tempo,
                ui.bass,
                no_audio,
                ui.audio_mode,
            )
            update_playlist_caption(playlist, active_midi, f"Audio: {audio_mode_label(ui.audio_mode)}")
            return active_midi
        if action == "brightness_slider":
            slider_rect = ui.button_rects["brightness_slider"]
            set_brightness_from_slider(ui, pos[0], slider_rect)
            ui.dragging_brightness = True
            update_playlist_caption(playlist, active_midi, "Brightness updated")
            return active_midi
        if action == "sensitivity_slider":
            slider_rect = ui.button_rects["sensitivity_slider"]
            set_sensitivity_from_slider(ui, pos[0], slider_rect)
            ui.dragging_sensitivity = True
            update_playlist_caption(playlist, active_midi, "Sensitivity updated")
            return active_midi
        if action == "sharpness_slider":
            slider_rect = ui.button_rects["sharpness_slider"]
            set_sharpness_from_slider(ui, pos[0], slider_rect)
            ui.dragging_sharpness = True
            update_playlist_caption(playlist, active_midi, "Tone sharpness updated")
            return active_midi
        if action == "tempo_slider":
            slider_rect = ui.button_rects["tempo_slider"]
            set_tempo_from_slider(ui, pos[0], slider_rect)
            ui.dragging_tempo = True
            update_playlist_caption(playlist, active_midi, "Tempo updated")
            return active_midi
        if action == "bass_slider":
            slider_rect = ui.button_rects["bass_slider"]
            set_bass_from_slider(ui, pos[0], slider_rect)
            ui.dragging_bass = True
            update_playlist_caption(playlist, active_midi, "Bass updated")
            return active_midi
        if action == "toggle_playlists":
            ui.playlists_open = not ui.playlists_open
            return active_midi
        if action == "toggle_library":
            ui.library_open = not ui.library_open
            ui.library_search_active = False
            return active_midi
        if action == "library_search":
            ui.library_search_active = True
            return active_midi
        if action == "library_search_clear":
            ui.library_search = ""
            ui.library_scroll = 0
            ui.library_search_active = True
            return active_midi
        if action == "new_playlist":
            library.add_playlist()
            ui.selected_library_path = None
            ui.expanded_playlist_indices.add(library.selected_index)
            ui.playlist_scroll = max(0, library.selected_index - 4)
            ui.song_scroll = 0
            update_playlist_caption(library.selected(), active_midi)
            return active_midi

    for index, rect in ui.playlist_delete_rects:
        if rect.collidepoint(pos):
            library.selected_index = index
            ui.selected_library_path = None
            ui.pending_delete_playlist_index = index
            cancel_playlist_rename(ui)
            return active_midi

    for index, rect in ui.playlist_toggle_rects:
        if rect.collidepoint(pos):
            if index in ui.expanded_playlist_indices:
                ui.expanded_playlist_indices.remove(index)
            else:
                ui.expanded_playlist_indices.add(index)
            return active_midi

    for index, rect in ui.playlist_row_rects:
        if rect.collidepoint(pos):
            now_ticks = pygame.time.get_ticks()
            double_click = (
                ui.last_playlist_click_index == index
                and now_ticks - ui.last_playlist_click_ticks <= 450
            )
            library.selected_index = index
            ui.selected_library_path = None
            ui.expanded_playlist_indices.add(index)
            ui.song_scroll = 0
            if double_click:
                begin_playlist_rename(ui, library.playlists[index])
                ui.last_playlist_click_index = None
                ui.last_playlist_click_ticks = 0
            else:
                cancel_playlist_rename(ui)
                ui.last_playlist_click_index = index
                ui.last_playlist_click_ticks = now_ticks
                update_playlist_caption(library.selected(), active_midi)
            return active_midi

    for playlist_index, song_index, rect in ui.song_play_rects:
        if rect.collidepoint(pos):
            ui.input_mode = "midi"
            library.selected_index = playlist_index
            ui.selected_library_path = None
            ui.expanded_playlist_indices.add(playlist_index)
            return start_playlist_item(
                library.playlists[playlist_index],
                song_index,
                states,
                active_midi,
                no_audio,
                ui.audio_mode,
                ui.tone_sharpness,
                ui.tempo,
                ui.bass,
            )

    for playlist_index, song_index, rect in ui.song_delete_rects:
        if rect.collidepoint(pos):
            ui.pending_delete_playlist_track = (playlist_index, song_index)
            ui.pending_delete_library_path = None
            return active_midi

    for path, rect in ui.library_delete_rects:
        if rect.collidepoint(pos):
            ui.pending_delete_library_path = path
            ui.pending_delete_playlist_track = None
            return active_midi

    for playlist_index, song_index, rect in ui.song_row_rects:
        if rect.collidepoint(pos):
            ui.input_mode = "midi"
            selected_playlist = library.playlists[playlist_index]
            library.selected_index = playlist_index
            ui.selected_library_path = None
            selected_playlist.current_index = song_index
            ui.expanded_playlist_indices.add(playlist_index)
            update_playlist_caption(selected_playlist, active_midi)
            return active_midi

    for path, rect in ui.library_play_rects:
        if rect.collidepoint(pos):
            ui.input_mode = "midi"
            ui.selected_library_path = path
            cancel_playlist_rename(ui)
            return start_library_item(
                path,
                states,
                active_midi,
                no_audio,
                ui.audio_mode,
                ui.tone_sharpness,
                ui.tempo,
                ui.bass,
            )

    for path, rect in ui.library_row_rects:
        if rect.collidepoint(pos):
            ui.input_mode = "midi"
            ui.selected_library_path = path
            cancel_playlist_rename(ui)
            update_playlist_caption(playlist, active_midi, f"Selected {path.stem}")
            ui.dragging_library_path = path
            ui.dragging_library_label = path.stem
            return active_midi

    clicked_cell = visual_cell_at(pos, screen_size, ui)
    if clicked_cell is not None:
        note, octave = clicked_cell
        trigger_note(states, note, octave, night, ui, 124, octave_states)
        if not no_audio:
            play_cell_tone(note, octave, keyboard_tones, night, ui.tone_sharpness, ui.audio_mode)
        if music_debugger is not None and music_debugger.is_running():
            send_music_debugger_event(
                music_debugger,
                VisualNoteEvent(0.0, note, octave, 124, APP_TONE_SECONDS),
                playback_elapsed(active_midi) or 0.0,
                "cell",
            )
        update_playlist_caption(playlist, active_midi, f"Played {'/'.join(NOTE_MAP[note]['labels'])}{octave}")
        return active_midi

    return active_midi


def handle_app_mouse_up(
    pos: tuple[int, int],
    library: PlaylistLibrary,
    ui: UIState,
    active_midi: ActiveMidiPlayback | None,
) -> None:
    """Drop a dragged library song into a playlist."""

    if ui.dragging_library_path is None:
        return

    drop_path = ui.dragging_library_path
    target_playlist: Playlist | None = None
    for playlist_index, rect in ui.playlist_row_rects:
        if rect.collidepoint(pos):
            target_playlist = library.playlists[playlist_index]
            break

    if target_playlist is None:
        for playlist_index, _, rect in ui.song_row_rects:
            if rect.collidepoint(pos):
                target_playlist = library.playlists[playlist_index]
                break

    if target_playlist is None:
        ui.dragging_library_path = None
        ui.dragging_library_label = ""
        return

    add_track_to_playlist(target_playlist, drop_path)
    target_index = library.playlists.index(target_playlist)
    library.selected_index = target_index
    ui.selected_library_path = None
    ui.expanded_playlist_indices.add(target_index)
    update_playlist_caption(target_playlist, active_midi, f"Added {drop_path.stem}")
    ui.dragging_library_path = None
    ui.dragging_library_label = ""


def run_visualizer(args: argparse.Namespace) -> int:
    demo_events = build_demo_events()

    pygame.init()
    pygame.display.set_caption("LumaScale Phase 1 - Drop a MIDI file")

    flags = pygame.FULLSCREEN if args.fullscreen else pygame.RESIZABLE
    size = (0, 0) if args.fullscreen else WINDOW_SIZE
    screen = pygame.display.set_mode(size, flags)
    clock = pygame.time.Clock()
    states = {note: ZoneState() for note in NOTE_ORDER}
    octave_states = {
        (note, octave): ZoneState()
        for note in NOTE_ORDER
        for octave in RING_OCTAVES
    }
    active_midi: ActiveMidiPlayback | None = None
    library = load_playlist_library()
    ui = UIState(audio_mode=args.audio_mode, visual_mode=args.visualizer)
    music_debugger = MusicDebuggerClient()
    if args.music_debugger:
        ui.music_debugger_open = music_debugger.start()
        send_music_debugger_display_mode(music_debugger, ui.visual_mode)
    ui.expanded_playlist_indices = {library.selected_index}
    keyboard_tones: dict[tuple[str, int, bool, int, str], AudioPlayer] = {}
    midi_tones: dict[tuple[str, int, bool, int, str], AudioPlayer] = {}
    led_adapter = create_led_adapter(args.led_adapter, args.led_host)
    led_adapter.connect()

    if args.midi:
        library = PlaylistLibrary(playlists=[Playlist(name="Command Line")])
        library.selected().add_many([args.midi])
        library.add_to_library([args.midi])
        active_midi = start_playlist_item(
            library.selected(),
            0,
            states,
            None,
            args.no_audio,
            ui.audio_mode,
            ui.tone_sharpness,
            ui.tempo,
            ui.bass,
        )
    elif args.demo:
        pygame.display.set_caption("LumaScale Phase 1 - Demo")
    elif args.keyboard:
        pygame.display.set_caption("LumaScale Phase 1 - Keyboard")
    else:
        update_playlist_caption(library.selected(), None)

    if args.keyboard and not args.no_audio:
        keyboard_tones = make_keyboard_tones(
            args.night,
            ui.tone_sharpness,
            native_instrument_for_audio_mode(ui.audio_mode),
        )

    demo_start_ticks = pygame.time.get_ticks()
    last_demo_slot: int | None = None
    pressed_notes: set[str] = set()
    warmed_playback_id: int | None = None
    debugger_timeline_id: int | None = None
    last_debugger_position_ticks = 0
    last_ring_playback_id: int | None = id(active_midi) if active_midi is not None else None
    running = True

    try:
        while running:
            dt = clock.tick(FPS) / 1000.0
            now_ticks = pygame.time.get_ticks()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif (
                    not args.demo
                    and not args.keyboard
                    and handle_playlist_rename_event(event, ui, library.selected())
                ):
                    save_playlist_library(library)
                elif (
                    not args.demo
                    and not args.keyboard
                    and handle_library_search_event(event, ui)
                ):
                    pass
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    running = False
                elif event.type == pygame.KEYDOWN and not args.demo and not args.keyboard:
                    playlist = library.selected()
                    if event.key in {pygame.K_RIGHT, pygame.K_n}:
                        ui.input_mode = "midi"
                        active_midi = start_next_playlist_item(
                            playlist,
                            states,
                            active_midi,
                            args.no_audio,
                            ui.audio_mode,
                            ui.tone_sharpness,
                            ui.tempo,
                            ui.bass,
                        )
                    elif event.key in {pygame.K_LEFT, pygame.K_p}:
                        ui.input_mode = "midi"
                        active_midi = start_previous_playlist_item(
                            playlist,
                            states,
                            active_midi,
                            args.no_audio,
                            ui.audio_mode,
                            ui.tone_sharpness,
                            ui.tempo,
                            ui.bass,
                        )
                    elif event.key in {pygame.K_RETURN, pygame.K_r}:
                        ui.input_mode = "midi"
                        active_midi = restart_playlist_item(
                            playlist,
                            states,
                            active_midi,
                            args.no_audio,
                            ui.audio_mode,
                            ui.tone_sharpness,
                            ui.tempo,
                            ui.bass,
                        )
                    elif event.key == pygame.K_SPACE:
                        if ui.input_mode == "keyboard":
                            _, active_midi = switch_input_mode(
                                ui,
                                states,
                                active_midi,
                                keyboard_tones,
                                args.no_audio,
                                args.night,
                            )
                        elif active_midi is None:
                            ui.input_mode = "midi"
                            active_midi = play_or_resume_selected_item(
                                library, ui, states, active_midi, args.no_audio
                            )
                        elif active_midi.paused:
                            active_midi = resume_playlist_playback(playlist, active_midi)
                        else:
                            pause_playlist_playback(playlist, active_midi)
                    elif event.key in {pygame.K_BACKSPACE, pygame.K_DELETE}:
                        clear_playlist(playlist, states, active_midi)
                        active_midi = None
                    elif event.key == pygame.K_F2:
                        begin_playlist_rename(ui, playlist)
                    elif event.key == pygame.K_TAB:
                        _, active_midi = switch_input_mode(
                            ui,
                            states,
                            active_midi,
                            keyboard_tones,
                            args.no_audio,
                            args.night,
                        )
                    elif event.key == pygame.K_UP:
                        adjust_brightness(ui, 0.05)
                        update_playlist_caption(playlist, active_midi, "Brightness up")
                    elif event.key == pygame.K_DOWN:
                        adjust_brightness(ui, -0.05)
                        update_playlist_caption(playlist, active_midi, "Brightness down")
                    elif event.key == pygame.K_PERIOD:
                        active_midi = seek_playlist_playback(playlist, states, active_midi, 10.0)
                    elif event.key == pygame.K_COMMA:
                        active_midi = seek_playlist_playback(playlist, states, active_midi, -10.0)
                    save_playlist_library(library)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not args.demo and not args.keyboard:
                    active_midi = handle_app_mouse_down(
                        event.pos,
                        screen.get_size(),
                        library,
                        ui,
                        states,
                        octave_states,
                        active_midi,
                        args.no_audio,
                        keyboard_tones,
                        args.night,
                        music_debugger,
                    )
                    save_playlist_library(library)
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and not args.demo and not args.keyboard:
                    was_dragging_sharpness = ui.dragging_sharpness
                    was_dragging_tempo = ui.dragging_tempo
                    was_dragging_bass = ui.dragging_bass
                    ui.dragging_brightness = False
                    ui.dragging_sensitivity = False
                    ui.dragging_sharpness = False
                    ui.dragging_tempo = False
                    ui.dragging_bass = False
                    if was_dragging_sharpness or was_dragging_tempo or was_dragging_bass:
                        refresh_midi_sound_settings(
                            active_midi,
                            ui.tone_sharpness,
                            ui.tempo,
                            ui.bass,
                            args.no_audio,
                            ui.audio_mode,
                        )
                    handle_app_mouse_up(event.pos, library, ui, active_midi)
                    save_playlist_library(library)
                elif event.type == pygame.MOUSEMOTION and ui.dragging_brightness and not args.demo and not args.keyboard:
                    slider_rect = ui.button_rects.get("brightness_slider")
                    if slider_rect is not None:
                        set_brightness_from_slider(ui, event.pos[0], slider_rect)
                elif event.type == pygame.MOUSEMOTION and ui.dragging_sensitivity and not args.demo and not args.keyboard:
                    slider_rect = ui.button_rects.get("sensitivity_slider")
                    if slider_rect is not None:
                        set_sensitivity_from_slider(ui, event.pos[0], slider_rect)
                elif event.type == pygame.MOUSEMOTION and ui.dragging_sharpness and not args.demo and not args.keyboard:
                    slider_rect = ui.button_rects.get("sharpness_slider")
                    if slider_rect is not None:
                        set_sharpness_from_slider(ui, event.pos[0], slider_rect)
                elif event.type == pygame.MOUSEMOTION and ui.dragging_tempo and not args.demo and not args.keyboard:
                    slider_rect = ui.button_rects.get("tempo_slider")
                    if slider_rect is not None:
                        set_tempo_from_slider(ui, event.pos[0], slider_rect)
                elif event.type == pygame.MOUSEMOTION and ui.dragging_bass and not args.demo and not args.keyboard:
                    slider_rect = ui.button_rects.get("bass_slider")
                    if slider_rect is not None:
                        set_bass_from_slider(ui, event.pos[0], slider_rect)
                elif event.type == pygame.MOUSEWHEEL and not args.demo and not args.keyboard:
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    if ui.sidebar_open and mouse_x < SIDEBAR_OPEN_WIDTH:
                        if mouse_y < ui.playlist_area_bottom:
                            ui.playlist_scroll = max(0, ui.playlist_scroll - event.y)
                        elif mouse_y < ui.library_area_top:
                            ui.song_scroll = max(0, ui.song_scroll - event.y)
                        else:
                            ui.library_scroll = max(0, ui.library_scroll - event.y)
                elif event.type == pygame.DROPFILE and not args.demo and not args.keyboard:
                    dropped_path = Path(event.file)
                    midi_paths = collect_midi_paths(dropped_path)
                    if not midi_paths:
                        print(f"Ignoring non-MIDI file: {dropped_path}", file=sys.stderr)
                        update_playlist_caption(library.selected(), active_midi, "Drop MIDI files")
                        continue

                    playlist = library.selected()
                    library.add_to_library(midi_paths)
                    mapped_count, failed_count = precompute_visual_maps_for_paths(midi_paths)
                    first_new_index = playlist.add_many(midi_paths)
                    print(f"Queued {len(midi_paths)} MIDI file(s). Playlist has {len(playlist.items)}.")
                    if playlist.current_index < 0:
                        playlist.current_index = first_new_index
                    if failed_count:
                        update_playlist_caption(playlist, active_midi, f"Mapped {mapped_count}, {failed_count} failed")
                    else:
                        update_playlist_caption(playlist, active_midi)
                    save_playlist_library(library)

            current_ring_playback_id = id(active_midi) if active_midi is not None else None
            if current_ring_playback_id != last_ring_playback_id:
                reset_states(octave_states)
                last_ring_playback_id = current_ring_playback_id

            if ui.music_debugger_open and not music_debugger.is_running():
                ui.music_debugger_open = False
                debugger_timeline_id = None

            if music_debugger.is_running() and active_midi is not None:
                if id(active_midi) != debugger_timeline_id:
                    send_music_debugger_timeline(music_debugger, active_midi)
                    debugger_timeline_id = id(active_midi)
                if now_ticks - last_debugger_position_ticks >= 66:
                    send_music_debugger_position(music_debugger, active_midi)
                    last_debugger_position_ticks = now_ticks
            elif music_debugger.is_running() and active_midi is None and debugger_timeline_id is not None:
                music_debugger.send({"type": "clear", "message": "Stopped"})
                debugger_timeline_id = None

            if (
                active_midi is not None
                and is_native_audio_mode(ui.audio_mode)
                and not args.no_audio
                and id(active_midi) != warmed_playback_id
            ):
                prepare_app_tones_for_playback(
                    active_midi,
                    midi_tones,
                    ui.audio_mode,
                    args.no_audio,
                    args.night,
                    ui.tone_sharpness,
                )
                warmed_playback_id = id(active_midi)

            if args.keyboard or (not args.demo and not args.keyboard and ui.input_mode == "keyboard"):
                previous_pressed_notes = set(pressed_notes)
                pressed_notes = handle_keyboard_mode(
                    states, keyboard_tones, pressed_notes, args.night, ui, octave_states
                )
                if music_debugger.is_running():
                    for note in sorted(pressed_notes - previous_pressed_notes):
                        send_music_debugger_event(
                            music_debugger,
                            VisualNoteEvent(0.0, note, 4, 112, KEYBOARD_TONE_SECONDS),
                            0.0,
                            "keyboard",
                        )
            elif active_midi is not None and ui.input_mode == "midi" and not active_midi.paused:
                elapsed = playback_elapsed(active_midi) or 0.0
                (
                    active_midi.next_index,
                    active_midi.last_playback_time,
                    playlist_item_finished,
                    triggered_events,
                ) = update_midi_mode(
                    elapsed,
                    active_midi.events,
                    active_midi.length,
                    states,
                    active_midi.next_index,
                    active_midi.last_playback_time,
                    args.night,
                    ui,
                    octave_states,
                )
                if music_debugger.is_running():
                    for note_event in triggered_events:
                        send_music_debugger_event(
                            music_debugger,
                            note_event,
                            elapsed,
                            "midi",
                        )
                if triggered_events and is_native_audio_mode(ui.audio_mode) and not args.no_audio:
                    play_midi_app_tones(
                        triggered_events,
                        midi_tones,
                        args.night,
                        ui.tone_sharpness,
                        ui.audio_mode,
                    )
                if playlist_item_finished:
                    playlist = library.selected()
                    should_autoplay = (
                        ui.autoplay
                        and ui.selected_library_path is None
                        and active_matches_path(active_midi, playlist_current_path(playlist))
                    )
                    if should_autoplay:
                        active_midi = start_next_playlist_item(
                            playlist,
                            states,
                            active_midi,
                            args.no_audio,
                            ui.audio_mode,
                            ui.tone_sharpness,
                            ui.tempo,
                            ui.bass,
                        )
                    else:
                        stop_playlist_playback(playlist, states, active_midi)
                        active_midi = None
                    save_playlist_library(library)
            elif args.demo:
                elapsed = (now_ticks - demo_start_ticks) / 1000.0
                previous_demo_slot = last_demo_slot
                last_demo_slot = update_demo_mode(
                    elapsed, demo_events, states, last_demo_slot, args.night, ui, octave_states
                )
                if (
                    music_debugger.is_running()
                    and last_demo_slot is not None
                    and last_demo_slot != previous_demo_slot
                ):
                    send_music_debugger_event(
                        music_debugger,
                        demo_events[last_demo_slot],
                        elapsed,
                        "demo",
                    )

            update_glows(states, dt)
            update_glows(octave_states, dt)
            led_adapter.send_frame(build_led_frame(states, args.night))
            draw_frame(
                screen,
                states,
                octave_states,
                args.night,
                library if not args.demo and not args.keyboard else None,
                ui if not args.demo and not args.keyboard else None,
                active_midi,
                ui.visual_mode,
            )
    finally:
        if active_midi is not None and active_midi.audio_player is not None:
            active_midi.audio_player.stop()
        for tone in keyboard_tones.values():
            tone.stop()
        for tone in midi_tones.values():
            tone.stop()
        if not args.demo and not args.keyboard and not args.midi:
            save_playlist_library(library)
        music_debugger.stop()
        led_adapter.shutdown()
        pygame.quit()
    return 0


def collect_existing_imported_midi_paths() -> list[Path]:
    """Find MIDI files already known to the app or stored in import folders."""

    root = Path(__file__).resolve().parent
    paths: set[Path] = set()

    for folder in (
        root / "library" / "midi",
        root / "midi",
    ):
        if not folder.exists():
            continue
        for suffix in ("*.mid", "*.midi"):
            paths.update(path for path in folder.rglob(suffix) if path.is_file())

    library_index = root / "library" / "index.json"
    try:
        index = json.loads(library_index.read_text()) if library_index.exists() else {}
    except (OSError, json.JSONDecodeError):
        index = {}
    if isinstance(index, dict):
        tracks = index.get("tracks", [])
        if isinstance(tracks, list):
            for track in tracks:
                if isinstance(track, dict) and track.get("library_midi_path"):
                    paths.add(Path(str(track["library_midi_path"])))

    if PLAYLISTS_FILE.exists():
        try:
            playlist_data = json.loads(PLAYLISTS_FILE.read_text())
        except (OSError, json.JSONDecodeError):
            playlist_data = {}
        if isinstance(playlist_data, dict):
            for item in playlist_data.get("library_items", []):
                paths.add(Path(str(item)))
            for playlist in playlist_data.get("playlists", []):
                if not isinstance(playlist, dict):
                    continue
                for item in playlist.get("items", []):
                    paths.add(Path(str(item)))

    return sorted(
        path
        for path in paths
        if path.exists() and path.is_file() and path.suffix.lower() in {".mid", ".midi"}
    )


def run_map_imported_songs_cli() -> int:
    midi_paths = collect_existing_imported_midi_paths()
    if not midi_paths:
        print("No imported MIDI files found to map.")
        return 0

    mapped = 0
    failed = 0
    for midi_path in midi_paths:
        try:
            _, map_path = ensure_visual_map_for_midi(midi_path, force=True)
            update_library_visual_map_metadata(midi_path, map_path)
            print(f"Mapped {midi_path} -> {map_path}")
            mapped += 1
        except (FileNotFoundError, RuntimeError, ValueError, OSError) as exc:
            print(f"Could not map {midi_path}: {exc}", file=sys.stderr)
            failed += 1

    print(f"Visual map backfill complete: {mapped} mapped, {failed} failed.")
    return 1 if failed else 0


def precompute_visual_maps_for_paths(paths: list[Path]) -> tuple[int, int]:
    mapped = 0
    failed = 0
    for midi_path in paths:
        try:
            _, map_path = ensure_visual_map_for_midi(midi_path, force=True)
            update_library_visual_map_metadata(midi_path, map_path)
            mapped += 1
        except (FileNotFoundError, RuntimeError, ValueError, OSError) as exc:
            print(f"Could not map dropped MIDI {midi_path}: {exc}", file=sys.stderr)
            failed += 1
    return mapped, failed


def main() -> int:
    args = parse_args()
    try:
        if args.map_imported_songs:
            return run_map_imported_songs_cli()
        return run_visualizer(args)
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
