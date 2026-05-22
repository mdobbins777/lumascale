"""
Separate LumaScale note debugger window.

The main app owns the primary pygame display, so this helper runs in its own
process. It receives newline-delimited JSON events on stdin and shows a simple
Synthesia-style note view: colored bars fall toward a piano keyboard, and the
matching key flashes when the main visualizer receives the note hit.
"""

from __future__ import annotations

import argparse
import json
import math
import queue
import sys
import threading
import time
from dataclasses import dataclass, field

import pygame

try:
    from main import NOTE_MAP, NOTE_ORDER, draw_text, text_width
except Exception:
    NOTE_MAP = {}
    NOTE_ORDER = []

    def text_width(text: str, scale: int = 2) -> int:
        return len(text) * 6 * scale

    def draw_text(
        screen: pygame.Surface,
        text: str,
        pos: tuple[int, int],
        color: tuple[int, int, int],
        scale: int = 2,
        max_width: int | None = None,
    ) -> None:
        return


WINDOW_SIZE = (980, 560)
FPS = 60
MAX_EVENTS = 9
PIANO_LOW = 21
PIANO_HIGH = 108
LOOKAHEAD_SECONDS = 4.2
PAST_SECONDS = 0.35
WHITE_PITCH_CLASSES = {0, 2, 4, 5, 7, 9, 11}
BLACK_PITCH_CLASSES = {1, 3, 6, 8, 10}
LED_NOTE_ROWS_PER_OCTAVE = 3
LED_NOTE_RING_COUNTS = tuple(12 * index for index in range(1, 16))
LED_RING_COUNTS = (1, 8, *LED_NOTE_RING_COUNTS)
LED_TOTAL_COUNT = sum(LED_RING_COUNTS)
LED_BPM_RING_INDICES = (0, 1)
LED_NOTE_RING_INDICES = tuple(range(2, len(LED_RING_COUNTS)))
LED2_TOTAL_COUNT = 1 + 12 * 5


@dataclass
class NoteLane:
    note: str
    labels: list[str]
    color: tuple[int, int, int]
    flash: float = 0.0


@dataclass
class TimelineNote:
    start: float
    duration: float
    note: str
    labels: list[str]
    octave: int
    pitch: int
    velocity: int


@dataclass
class DebugEvent:
    elapsed: float
    note: str
    label: str
    octave: int
    pitch: int
    velocity: int
    source: str
    wall_time: float = field(default_factory=time.monotonic)


@dataclass
class DebugState:
    lanes: list[NoteLane]
    events: list[DebugEvent] = field(default_factory=list)
    timeline: list[TimelineNote] = field(default_factory=list)
    key_flashes: dict[int, tuple[float, tuple[int, int, int], int]] = field(default_factory=dict)
    eq_levels: dict[str, float] = field(default_factory=dict)
    eq_peaks: dict[str, float] = field(default_factory=dict)
    playback_elapsed: float = 0.0
    playback_length: float = 0.0
    bpm: float = 0.0
    effective_bpm: float = 0.0
    playing: bool = False
    display_mode: str = "piano"
    ring_octaves: list[int] = field(default_factory=lambda: [2, 3, 4, 5, 6])
    title: str = "Waiting for LumaScale"
    status: str = "Open a MIDI file or press keys in LumaScale"
    timeline_truncated: bool = False
    diagnostic_stream: bool = False


def default_note_config() -> list[dict[str, object]]:
    return [
        {
            "note": note,
            "labels": list(NOTE_MAP[note]["labels"]),
            "color": list(NOTE_MAP[note]["color"]),
        }
        for note in NOTE_ORDER
    ]


def build_lanes(config: list[dict[str, object]] | None = None) -> list[NoteLane]:
    items = config or default_note_config()
    lanes: list[NoteLane] = []
    for item in items:
        note = str(item.get("note", ""))
        labels = item.get("labels", [note])
        color = item.get("color", [180, 190, 210])
        if not isinstance(labels, list):
            labels = [note]
        if not isinstance(color, list) or len(color) < 3:
            color = [180, 190, 210]
        lanes.append(
            NoteLane(
                note=note,
                labels=[str(label) for label in labels],
                color=(int(color[0]), int(color[1]), int(color[2])),
            )
        )
    return lanes


def lane_for_note(state: DebugState, note: str) -> NoteLane | None:
    return next((lane for lane in state.lanes if lane.note == note), None)


def note_color(state: DebugState, note: str) -> tuple[int, int, int]:
    lane = lane_for_note(state, note)
    return lane.color if lane is not None else (218, 225, 238)


def note_labels(state: DebugState, note: str) -> list[str]:
    lane = lane_for_note(state, note)
    return lane.labels if lane is not None else [note]


def pitch_class_for_note(note: str) -> int:
    details = NOTE_MAP.get(note)
    if isinstance(details, dict):
        return int(details.get("pitch_class", 0))
    return 0


def pitch_from_note_octave(note: str, octave: int) -> int:
    return (octave + 1) * 12 + pitch_class_for_note(note)


def read_stdin(messages: queue.Queue) -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            messages.put(json.loads(line))
        except json.JSONDecodeError:
            messages.put({"type": "status", "message": "Bad debugger message"})
    messages.put({"type": "status", "message": "Main app stream closed"})


def blend(
    base: tuple[int, int, int],
    color: tuple[int, int, int],
    amount: float,
) -> tuple[int, int, int]:
    amount = max(0.0, min(1.0, amount))
    return tuple(round(base[i] + (color[i] - base[i]) * amount) for i in range(3))


def diagnostic_stream_button_rect(screen: pygame.Surface) -> pygame.Rect:
    return pygame.Rect(max(610, screen.get_width() - 244), 14, 70, 24)


def draw_debugger_toggle_button(
    screen: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    active: bool,
) -> None:
    fill = (18, 44, 38) if active else (18, 22, 32)
    border = (88, 206, 159) if active else (58, 68, 88)
    text = (157, 244, 203) if active else (174, 184, 204)
    pygame.draw.rect(screen, fill, rect, border_radius=6)
    pygame.draw.rect(screen, border, rect, width=1, border_radius=6)
    draw_text(
        screen,
        label,
        (rect.centerx - text_width(label, 1) // 2, rect.centery - 5),
        text,
        scale=1,
        max_width=rect.width - 8,
    )


def format_seconds(seconds: float) -> str:
    seconds = max(0.0, seconds)
    minutes = int(seconds // 60)
    remaining = int(seconds % 60)
    return f"{minutes:02d}:{remaining:02d}"


def metronome_pulse_amount(elapsed: float, bpm: float, playing: bool) -> float:
    if bpm <= 0:
        return 0.0
    beat_phase = (elapsed * max(20.0, bpm) / 60.0) % 1.0
    smooth_wave = max(0.0, 0.5 + 0.5 * math.cos(math.tau * beat_phase))
    pulse = smooth_wave ** 1.35
    return pulse if playing else pulse * 0.28


def velocity_amount(velocity: int) -> float:
    return max(0.0, min(1.0, velocity / 127.0))


def velocity_strength(velocity: int) -> float:
    amount = velocity_amount(velocity)
    return 0.24 + 0.76 * (amount ** 1.35)


def parse_timeline_note(item: object, state: DebugState) -> TimelineNote | None:
    if not isinstance(item, dict):
        return None
    note = str(item.get("note", ""))
    if not note:
        return None
    try:
        start = max(0.0, float(item.get("start", 0.0)))
        duration = max(0.08, float(item.get("duration", 0.16)))
        octave = int(item.get("octave", 4))
        pitch = int(item.get("pitch", pitch_from_note_octave(note, octave)))
        velocity = max(1, min(127, int(item.get("velocity", 96))))
    except (TypeError, ValueError):
        return None
    labels = item.get("labels", note_labels(state, note))
    if not isinstance(labels, list):
        labels = note_labels(state, note)
    return TimelineNote(
        start=start,
        duration=duration,
        note=note,
        labels=[str(label) for label in labels],
        octave=octave,
        pitch=pitch,
        velocity=velocity,
    )


def handle_message(state: DebugState, message: dict[str, object]) -> None:
    message_type = str(message.get("type", ""))

    if message_type == "config":
        notes = message.get("notes")
        if isinstance(notes, list):
            state.lanes = build_lanes(notes)
            state.status = "Configured"
        else:
            state.status = "Config missing notes"
        return

    if message_type == "timeline":
        state.title = str(message.get("title", "Untitled MIDI"))
        try:
            state.playback_length = max(0.0, float(message.get("length", 0.0)))
        except (TypeError, ValueError):
            state.playback_length = 0.0
        try:
            state.bpm = max(0.0, float(message.get("bpm", 0.0)))
        except (TypeError, ValueError):
            state.bpm = 0.0
        try:
            state.effective_bpm = max(0.0, float(message.get("effective_bpm", state.bpm)))
        except (TypeError, ValueError):
            state.effective_bpm = state.bpm
        notes = message.get("events", [])
        if isinstance(notes, list):
            state.timeline = [
                note for note in (parse_timeline_note(item, state) for item in notes) if note is not None
            ]
        state.timeline_truncated = bool(message.get("truncated", False))
        state.playback_elapsed = 0.0
        state.status = f"Loaded {len(state.timeline)} visual notes"
        return

    if message_type == "position":
        try:
            state.playback_elapsed = max(0.0, float(message.get("elapsed", 0.0)))
        except (TypeError, ValueError):
            pass
        state.playing = bool(message.get("playing", False))
        title = str(message.get("title", ""))
        if title:
            state.title = title
        try:
            state.bpm = max(0.0, float(message.get("bpm", state.bpm)))
        except (TypeError, ValueError):
            pass
        try:
            state.effective_bpm = max(0.0, float(message.get("effective_bpm", state.effective_bpm or state.bpm)))
        except (TypeError, ValueError):
            pass
        return

    if message_type == "clear":
        state.timeline = []
        state.key_flashes.clear()
        state.eq_levels.clear()
        state.eq_peaks.clear()
        state.playback_elapsed = 0.0
        state.playing = False
        state.status = str(message.get("message", "Stopped"))
        return

    if message_type == "status":
        state.status = str(message.get("message", ""))
        return

    if message_type == "display_mode":
        mode = str(message.get("mode", "piano"))
        state.display_mode = mode if mode in {"rings", "spiral_ring", "spiral", "leds", "led2"} else "piano"
        octaves = message.get("octaves")
        if isinstance(octaves, list):
            parsed_octaves: list[int] = []
            for octave in octaves:
                try:
                    parsed_octaves.append(int(octave))
                except (TypeError, ValueError):
                    pass
            if parsed_octaves:
                state.ring_octaves = parsed_octaves
        state.status = {
            "rings": "Ring debugger",
            "spiral_ring": "Spiral ring debugger",
            "spiral": "Spiral LED debugger",
            "leds": f"{LED_TOTAL_COUNT} LED debugger",
            "led2": f"{LED2_TOTAL_COUNT} LED debugger",
        }.get(state.display_mode, "Piano debugger")
        return

    if message_type != "note":
        return

    note = str(message.get("note", ""))
    lane = lane_for_note(state, note)
    if lane is None:
        state.status = f"Unknown note: {note}"
        return

    try:
        velocity = max(1, min(127, int(message.get("velocity", 96))))
    except (TypeError, ValueError):
        velocity = 96
    try:
        octave = int(message.get("octave", 4))
    except (TypeError, ValueError):
        octave = 4
    try:
        elapsed = float(message.get("elapsed", state.playback_elapsed))
    except (TypeError, ValueError):
        elapsed = state.playback_elapsed
    try:
        pitch = int(message.get("pitch", pitch_from_note_octave(note, octave)))
    except (TypeError, ValueError):
        pitch = pitch_from_note_octave(note, octave)

    strength = velocity_strength(velocity)
    lane.flash = max(lane.flash, strength)
    state.key_flashes[pitch] = (strength, lane.color, velocity)
    current_level = state.eq_levels.get(note, 0.0)
    note_energy = max(strength, velocity_amount(velocity))
    state.eq_levels[note] = max(current_level * 0.70, note_energy)
    state.eq_peaks[note] = max(state.eq_peaks.get(note, 0.0), state.eq_levels[note])

    labels = message.get("labels", lane.labels)
    label = lane.labels[0] if lane.labels else note
    if isinstance(labels, list) and labels:
        label = str(labels[0])
    state.events.insert(
        0,
        DebugEvent(
            elapsed=elapsed,
            note=note,
            label=label,
            octave=octave,
            pitch=pitch,
            velocity=velocity,
            source=str(message.get("source", "midi")),
        ),
    )
    del state.events[MAX_EVENTS:]
    state.status = f"Hit {label}{octave}"


def keyboard_rects(keyboard_rect: pygame.Rect) -> dict[int, pygame.Rect]:
    white_pitches = [
        pitch
        for pitch in range(PIANO_LOW, PIANO_HIGH + 1)
        if pitch % 12 in WHITE_PITCH_CLASSES
    ]
    white_width = keyboard_rect.width / len(white_pitches)
    rects: dict[int, pygame.Rect] = {}

    for index, pitch in enumerate(white_pitches):
        left = keyboard_rect.left + round(index * white_width)
        right = keyboard_rect.left + round((index + 1) * white_width)
        rects[pitch] = pygame.Rect(left, keyboard_rect.top, max(1, right - left), keyboard_rect.height)

    black_width = max(6, round(white_width * 0.62))
    black_height = round(keyboard_rect.height * 0.62)
    for pitch in range(PIANO_LOW, PIANO_HIGH + 1):
        if pitch % 12 not in BLACK_PITCH_CLASSES:
            continue
        previous_white = pitch - 1
        if previous_white not in rects:
            continue
        center_x = rects[previous_white].right
        rects[pitch] = pygame.Rect(
            round(center_x - black_width / 2),
            keyboard_rect.top,
            black_width,
            black_height,
        )

    return rects


def rect_for_pitch(rects: dict[int, pygame.Rect], pitch: int) -> pygame.Rect | None:
    pitch = max(PIANO_LOW, min(PIANO_HIGH, pitch))
    return rects.get(pitch)


def draw_glow_rect(
    screen: pygame.Surface,
    rect: pygame.Rect,
    color: tuple[int, int, int],
    flash: float,
    radius: int = 8,
) -> None:
    if flash <= 0.01:
        return
    glow_surface = pygame.Surface((rect.width + 40, rect.height + 40), pygame.SRCALPHA)
    center_rect = pygame.Rect(20, 20, rect.width, rect.height)
    for expand, alpha in ((28, 18), (16, 34), (6, 62)):
        glow_rect = center_rect.inflate(expand, expand)
        pygame.draw.rect(
            glow_surface,
            (*color, round(alpha * flash)),
            glow_rect,
            border_radius=radius + expand // 3,
        )
    screen.blit(glow_surface, (rect.x - 20, rect.y - 20))


def draw_note_highway(
    screen: pygame.Surface,
    state: DebugState,
    rects: dict[int, pygame.Rect],
    highway_rect: pygame.Rect,
    hit_y: int,
) -> None:
    line_color = (83, 91, 112)
    grid_color = (30, 35, 47)
    height = hit_y - highway_rect.top
    if height <= 0:
        return

    for octave in range(1, 9):
        pitch = (octave + 1) * 12
        key_rect = rect_for_pitch(rects, pitch)
        if key_rect is None:
            continue
        pygame.draw.line(
            screen,
            grid_color,
            (key_rect.left, highway_rect.top),
            (key_rect.left, hit_y),
            1,
        )

    pygame.draw.line(screen, line_color, (highway_rect.left, hit_y), (highway_rect.right, hit_y), 2)

    elapsed = state.playback_elapsed
    visible_notes = [
        note
        for note in state.timeline
        if note.start <= elapsed + LOOKAHEAD_SECONDS
        and note.start + note.duration >= elapsed - PAST_SECONDS
    ]
    visible_notes.sort(key=lambda note: (note.start, note.pitch))

    for note in visible_notes:
        key_rect = rect_for_pitch(rects, note.pitch)
        if key_rect is None:
            continue
        color = note_color(state, note.note)
        front_y = hit_y - ((note.start - elapsed) / LOOKAHEAD_SECONDS) * height
        tail_y = hit_y - ((note.start + note.duration - elapsed) / LOOKAHEAD_SECONDS) * height
        top = max(highway_rect.top, round(min(front_y, tail_y)))
        bottom = min(hit_y, round(max(front_y, tail_y)))
        if note.start <= elapsed <= note.start + note.duration:
            bottom = hit_y
        if bottom < highway_rect.top or top > hit_y:
            continue
        bar_height = max(10, bottom - top)
        width = max(8, key_rect.width - 3)
        x = key_rect.centerx - width // 2
        bar_rect = pygame.Rect(x, top, width, bar_height)
        velocity = velocity_amount(note.velocity)
        strength = velocity_strength(note.velocity)
        draw_glow_rect(screen, bar_rect, color, strength * 0.6, radius=7)
        fill_alpha = 0.50 + 0.28 * strength
        fill = blend((16, 18, 24), color, fill_alpha)
        pygame.draw.rect(screen, fill, bar_rect, border_radius=7)
        stripe_width = max(2, round(bar_rect.width * (0.14 + 0.22 * velocity)))
        stripe_rect = pygame.Rect(bar_rect.right - stripe_width, bar_rect.top + 2, stripe_width, max(4, bar_rect.height - 4))
        stripe_color = blend(color, (255, 248, 216), 0.26 + 0.38 * velocity)
        pygame.draw.rect(screen, stripe_color, stripe_rect, border_radius=6)
        if note.start <= elapsed <= note.start + max(0.05, note.duration):
            head_radius = max(4, round(5 + 12 * velocity))
            head = pygame.Surface((head_radius * 4, head_radius * 4), pygame.SRCALPHA)
            for factor, alpha in ((1.8, 18), (1.15, 38), (0.55, 82)):
                pygame.draw.circle(
                    head,
                    (*stripe_color, round(alpha * strength)),
                    (head.get_width() // 2, head.get_height() // 2),
                    max(1, round(head_radius * factor)),
                )
            screen.blit(head, (bar_rect.centerx - head.get_width() // 2, hit_y - head.get_height() // 2))


def draw_key_note_marker(
    screen: pygame.Surface,
    state: DebugState,
    rect: pygame.Rect,
    pitch: int,
    active_amount: float,
    is_black: bool,
) -> None:
    note, octave = pitch_note_and_octave(pitch)
    if note is None:
        return

    color = note_color(state, note)
    labels = note_labels(state, note)
    label = labels[0] if labels else note
    if is_black:
        marker_rect = pygame.Rect(rect.left + 1, rect.bottom - 16, max(1, rect.width - 2), 15)
        fill = blend((8, 11, 17), color, 0.58 + 0.30 * active_amount)
        text_color = blend(color, (255, 248, 220), 0.70 + 0.20 * active_amount)
        pygame.draw.rect(screen, fill, marker_rect, border_radius=3)
        draw_text(
            screen,
            label,
            (marker_rect.centerx - text_width(label, 1) // 2, marker_rect.top + 4),
            text_color,
            scale=1,
            max_width=marker_rect.width,
        )
        return

    marker_height = max(14, round(rect.height * 0.17))
    marker_rect = pygame.Rect(rect.left + 1, rect.bottom - marker_height - 1, max(1, rect.width - 2), marker_height)
    fill = blend((24, 29, 39), color, 0.66 + 0.25 * active_amount)
    text_color = blend(color, (255, 250, 228), 0.74 + 0.18 * active_amount)
    pygame.draw.rect(screen, fill, marker_rect, border_radius=3)
    draw_text(
        screen,
        label,
        (marker_rect.centerx - text_width(label, 1) // 2, marker_rect.centery - 4),
        text_color,
        scale=1,
        max_width=marker_rect.width,
    )
    if label == "C":
        octave_label = str(octave)
        draw_text(
            screen,
            octave_label,
            (rect.centerx - text_width(octave_label, 1) // 2, marker_rect.top - 13),
            (64, 70, 84),
            scale=1,
            max_width=rect.width,
        )


def draw_keyboard(
    screen: pygame.Surface,
    state: DebugState,
    keyboard_rect: pygame.Rect,
    rects: dict[int, pygame.Rect],
) -> None:
    border = (56, 62, 78)
    white_base = (178, 184, 204)
    black_base = (10, 12, 18)

    for pitch in range(PIANO_LOW, PIANO_HIGH + 1):
        if pitch % 12 not in WHITE_PITCH_CLASSES:
            continue
        rect = rects[pitch]
        flash = state.key_flashes.get(pitch)
        fill = white_base
        meter_rect: pygame.Rect | None = None
        meter_color: tuple[int, int, int] | None = None
        if flash is not None:
            amount, color, velocity = flash
            velocity_fill = velocity_amount(velocity)
            fill = blend(white_base, color, min(0.86, amount))
            draw_glow_rect(screen, rect.inflate(-2, -2), color, amount * 0.5, radius=4)
            meter_height = max(3, round(rect.height * (0.12 + 0.48 * velocity_fill) * amount))
            meter_rect = pygame.Rect(rect.left + 3, rect.bottom - meter_height - 3, max(2, rect.width - 6), meter_height)
            meter_color = blend(color, (255, 248, 216), 0.26)
        pygame.draw.rect(screen, fill, rect)
        if meter_rect is not None and meter_color is not None:
            pygame.draw.rect(screen, meter_color, meter_rect, border_radius=3)
        draw_key_note_marker(screen, state, rect, pitch, flash[0] if flash is not None else 0.0, False)
        pygame.draw.rect(screen, border, rect, width=1)

    for pitch in range(PIANO_LOW, PIANO_HIGH + 1):
        if pitch % 12 not in BLACK_PITCH_CLASSES or pitch not in rects:
            continue
        rect = rects[pitch]
        flash = state.key_flashes.get(pitch)
        fill = black_base
        meter_rect = None
        meter_color = None
        if flash is not None:
            amount, color, velocity = flash
            velocity_fill = velocity_amount(velocity)
            fill = blend(black_base, color, min(0.72, amount))
            draw_glow_rect(screen, rect.inflate(-1, -1), color, amount * 0.45, radius=4)
            meter_height = max(2, round(rect.height * (0.14 + 0.48 * velocity_fill) * amount))
            meter_rect = pygame.Rect(rect.left + 2, rect.bottom - meter_height - 2, max(2, rect.width - 4), meter_height)
            meter_color = blend(color, (255, 248, 216), 0.34)
        pygame.draw.rect(screen, fill, rect, border_radius=2)
        if meter_rect is not None and meter_color is not None:
            pygame.draw.rect(screen, meter_color, meter_rect, border_radius=2)
        draw_key_note_marker(screen, state, rect, pitch, flash[0] if flash is not None else 0.0, True)
        pygame.draw.rect(screen, (3, 5, 9), rect, width=1, border_radius=2)

    pygame.draw.rect(screen, (77, 84, 104), keyboard_rect, width=2)


def draw_recent_events(screen: pygame.Surface, state: DebugState, panel_rect: pygame.Rect) -> None:
    primary = (218, 225, 238)
    muted = (132, 142, 164)
    pygame.draw.rect(screen, (11, 14, 21), panel_rect, border_radius=8)
    pygame.draw.rect(screen, (44, 51, 66), panel_rect, width=1, border_radius=8)
    draw_text(screen, "HITS", (panel_rect.x + 10, panel_rect.y + 10), primary, scale=1)
    draw_text(screen, "VEL", (panel_rect.right - 66, panel_rect.y + 10), muted, scale=1)

    for index, event in enumerate(state.events):
        y = panel_rect.y + 32 + index * 18
        line = f"{format_seconds(event.elapsed)} {event.label}{event.octave} V{event.velocity:03d}"
        color = muted
        velocity = velocity_amount(event.velocity)
        meter_rect = pygame.Rect(panel_rect.right - 70, y + 2, 52, 8)
        pygame.draw.rect(screen, (24, 29, 40), meter_rect, border_radius=4)
        fill_rect = meter_rect.copy()
        fill_rect.width = max(2, round(meter_rect.width * velocity))
        pygame.draw.rect(screen, blend(note_color(state, event.note), (255, 248, 216), 0.22), fill_rect, border_radius=4)
        draw_text(screen, line, (panel_rect.x + 10, y), color, scale=1, max_width=panel_rect.width - 88)


def draw_equalizer(screen: pygame.Surface, state: DebugState, panel_rect: pygame.Rect) -> None:
    """Draw a MIDI-note energy meter for the debugger."""

    primary = (218, 225, 238)
    muted = (132, 142, 164)
    pygame.draw.rect(screen, (11, 14, 21), panel_rect, border_radius=8)
    pygame.draw.rect(screen, (44, 51, 66), panel_rect, width=1, border_radius=8)
    draw_text(screen, "EQ", (panel_rect.x + 10, panel_rect.y + 10), primary, scale=1)
    draw_text(screen, "NOTE ENERGY", (panel_rect.right - 112, panel_rect.y + 10), muted, scale=1, max_width=98)

    if not state.lanes:
        return

    chart_rect = pygame.Rect(
        panel_rect.left + 12,
        panel_rect.top + 34,
        panel_rect.width - 24,
        panel_rect.height - 50,
    )
    pygame.draw.rect(screen, (6, 8, 13), chart_rect, border_radius=6)

    gap = 5
    band_count = len(state.lanes)
    band_width = max(7, (chart_rect.width - gap * (band_count - 1)) // max(1, band_count))
    baseline = chart_rect.bottom - 16
    max_bar_height = max(16, chart_rect.height - 24)

    for index, lane in enumerate(state.lanes):
        x = chart_rect.left + index * (band_width + gap)
        bar_slot = pygame.Rect(x, chart_rect.top + 6, band_width, max_bar_height)
        level = max(0.0, min(1.0, state.eq_levels.get(lane.note, 0.0)))
        peak = max(level, min(1.0, state.eq_peaks.get(lane.note, 0.0)))
        height = round(max_bar_height * (level ** 0.78))
        base_color = blend((18, 22, 31), lane.color, 0.20)
        fill_color = blend(lane.color, (255, 248, 216), 0.12 + 0.30 * level)

        pygame.draw.rect(screen, base_color, bar_slot, border_radius=4)
        if height > 0:
            fill_rect = pygame.Rect(bar_slot.left, baseline - height, bar_slot.width, height)
            glow_surface = pygame.Surface((fill_rect.width + 28, fill_rect.height + 28), pygame.SRCALPHA)
            glow_center = pygame.Rect(14, 14, fill_rect.width, fill_rect.height)
            for expand, alpha in ((11, 18), (5, 34)):
                glow_rect = glow_center.inflate(expand, expand)
                pygame.draw.rect(glow_surface, (*lane.color, round(alpha * level)), glow_rect, border_radius=5)
            screen.blit(glow_surface, (fill_rect.left - 14, fill_rect.top - 14))
            pygame.draw.rect(screen, fill_color, fill_rect, border_radius=4)

        peak_y = baseline - round(max_bar_height * (peak ** 0.78))
        pygame.draw.line(
            screen,
            blend(fill_color, (255, 248, 216), 0.45),
            (bar_slot.left, peak_y),
            (bar_slot.right, peak_y),
            1,
        )

        label = lane.labels[0] if lane.labels else lane.note
        draw_text(
            screen,
            label,
            (bar_slot.centerx - text_width(label, 1) // 2, chart_rect.bottom - 12),
            muted,
            scale=1,
            max_width=bar_slot.width + 8,
        )


def diagnostic_token(column: int, row: int, frame: int) -> str:
    alphabet = "0123456789ABCDEF"
    seed = (column + 3) * 97 + (row + 11) * 53 + frame * 29
    return "".join(alphabet[(seed >> shift) & 15] for shift in (0, 4, 8))


def diagnostic_stream_line(index: int, state: DebugState) -> str:
    bpm = state.effective_bpm or state.bpm
    mode = state.display_mode.upper()
    active_count = len(state.key_flashes)
    event_count = len(state.timeline)
    recent = state.events[index % len(state.events)] if state.events else None
    note_label = f"{recent.label}{recent.octave}" if recent is not None else "IDLE"
    velocity = recent.velocity if recent is not None else 0
    pitch = recent.pitch if recent is not None else 0
    packet = diagnostic_token(index, active_count, int(state.playback_elapsed * 10))
    templates = (
        f"LUMA TRACE FRAME {index:06d} MODE {mode} CLOCK {format_seconds(state.playback_elapsed)}",
        f"MIDI BUS READ PITCH {pitch:03d} NOTE {note_label} VELOCITY {velocity:03d}",
        f"COLOR MAP RESOLVE NOTE {note_label} PACKET {packet}",
        f"VISUAL ROUTE ACTIVE {active_count:02d} EVENTS {event_count:04d} BPM {round(bpm) if bpm > 0 else 0:03d}",
        f"RGBW BUFFER WRITE PIXELS {LED_TOTAL_COUNT:04d} CHECK {packet}",
        f"AUDIO CLOCK SYNC {format_seconds(state.playback_elapsed)} STATUS {'RUN' if state.playing else 'WAIT'}",
        f"GLASS LED DECAY PASS {index % 12:02d} INTENSITY {min(99, active_count * 11):02d} PCT",
        f"NOTE REGION WASH UPDATE SECTOR {note_label} ALPHA {min(99, 7 + active_count * 8):02d}",
    )
    return templates[index % len(templates)]


def draw_diagnostic_stream_mode(screen: pygame.Surface, state: DebugState) -> None:
    """Draw a full-screen minimalist terminal-style diagnostic mode."""

    width, height = screen.get_size()
    now = time.monotonic()
    frame = int(now * 9)
    bpm = state.effective_bpm or state.bpm
    screen.fill((2, 5, 5))

    primary = (139, 245, 191)
    muted = (66, 136, 108)
    dim = (31, 70, 57)
    draw_text(screen, "LUMASCALE DIAGNOSTIC STREAM", (18, 18), primary, scale=2, max_width=480)
    draw_text(
        screen,
        f"T TO RETURN   BPM {round(bpm) if bpm > 0 else 0:03d}   MODE {state.display_mode.upper()}",
        (18, 45),
        muted,
        scale=1,
        max_width=560,
    )
    draw_debugger_toggle_button(screen, diagnostic_stream_button_rect(screen), "TRACE", True)
    pygame.draw.line(screen, dim, (18, 68), (width - 18, 68), 1)

    row_height = 15
    top = 82
    visible_rows = max(1, (height - top - 24) // row_height)
    first_index = max(0, frame - visible_rows + 1)
    for row in range(visible_rows):
        line_index = first_index + row
        line = diagnostic_stream_line(line_index, state)
        age = row / max(1, visible_rows - 1)
        color = blend(dim, primary, 0.34 + 0.54 * age)
        prefix = f"{line_index:06d}  "
        y = top + row * row_height
        draw_text(screen, prefix, (18, y), muted, scale=1, max_width=76)
        draw_text(screen, line, (92, y), color, scale=1, max_width=width - 118)

    cursor_on = int(now * 2) % 2 == 0
    if cursor_on:
        pygame.draw.rect(screen, primary, pygame.Rect(92, height - 20, 8, 9))


def draw_header(screen: pygame.Surface, state: DebugState) -> None:
    primary = (228, 233, 244)
    muted = (132, 142, 164)
    title = state.title or "LumaScale Music Debugger"
    draw_text(screen, title, (18, 18), primary, scale=2, max_width=620)
    elapsed = format_seconds(state.playback_elapsed)
    total = format_seconds(state.playback_length) if state.playback_length else "--:--"
    status = "PLAYING" if state.playing else "PAUSED/WAITING"
    if state.timeline_truncated:
        status += "  TRUNCATED"
    draw_text(screen, f"{elapsed} / {total}  {status}", (18, 45), muted, scale=1, max_width=460)
    draw_text(screen, state.status, (470, 45), muted, scale=1, max_width=480)
    draw_debugger_toggle_button(screen, diagnostic_stream_button_rect(screen), "TRACE", state.diagnostic_stream)
    bpm = state.effective_bpm or state.bpm
    bpm_label = f"{round(bpm)} BPM" if bpm > 0 else "-- BPM"
    pulse = metronome_pulse_amount(state.playback_elapsed, bpm, state.playing)
    bulb_center = (screen.get_width() - 74, 37)
    warm = (232, 246, 255)
    hot = (255, 255, 255)
    bulb_glow = 0.42 + pulse * 0.52
    for radius, alpha in ((34, 14), (26, 26), (17, 48), (10, 74)):
        pygame.draw.circle(screen, (*warm, round(alpha * bulb_glow)), bulb_center, radius)
    pygame.draw.circle(screen, blend((52, 64, 78), warm, 0.38 + 0.38 * pulse), bulb_center, round(12 + 2 * pulse))
    pygame.draw.circle(screen, blend(warm, hot, 0.34 + 0.30 * pulse), bulb_center, 6)
    draw_text(
        screen,
        bpm_label,
        (screen.get_width() - 154, 45),
        (218, 225, 238),
        scale=1,
        max_width=72,
    )


def draw_note_color_legend(screen: pygame.Surface, state: DebugState, rect: pygame.Rect) -> None:
    if not state.lanes:
        return
    gap = 5
    lane_width = max(24, (rect.width - gap * (len(state.lanes) - 1)) // len(state.lanes))
    for index, lane in enumerate(state.lanes):
        lane_rect = pygame.Rect(rect.x + index * (lane_width + gap), rect.y, lane_width, rect.height)
        fill = blend((13, 16, 23), lane.color, 0.18 + lane.flash * 0.55)
        pygame.draw.rect(screen, fill, lane_rect, border_radius=5)
        pygame.draw.rect(screen, (45, 52, 68), lane_rect, width=1, border_radius=5)
        label = lane.labels[0] if lane.labels else lane.note
        draw_text(
            screen,
            label,
            (lane_rect.centerx - text_width(label, 1) // 2, lane_rect.y + 8),
            (218, 225, 238),
            scale=1,
            max_width=lane_rect.width - 4,
        )


def annular_sector_points(
    center: tuple[int, int],
    inner_radius: float,
    outer_radius: float,
    start_angle: float,
    end_angle: float,
    steps: int = 18,
) -> list[tuple[int, int]]:
    cx, cy = center
    points: list[tuple[int, int]] = []
    for index in range(steps + 1):
        angle = start_angle + (end_angle - start_angle) * (index / steps)
        points.append((round(cx + math.cos(angle) * outer_radius), round(cy + math.sin(angle) * outer_radius)))
    for index in range(steps, -1, -1):
        angle = start_angle + (end_angle - start_angle) * (index / steps)
        points.append((round(cx + math.cos(angle) * inner_radius), round(cy + math.sin(angle) * inner_radius)))
    return points


def note_position(note: str) -> int:
    details = NOTE_MAP.get(note)
    if isinstance(details, dict):
        return int(details.get("position", 0))
    try:
        return NOTE_ORDER.index(note)
    except ValueError:
        return 0


def ring_note_angles(note: str) -> tuple[float, float]:
    sector = (math.tau / max(1, len(NOTE_ORDER))) * 0.92
    center_angle = -math.pi / 2 + note_position(note) * (math.tau / max(1, len(NOTE_ORDER)))
    return center_angle - sector / 2, center_angle + sector / 2


def pitch_note_and_octave(pitch: int) -> tuple[str | None, int]:
    note = None
    for candidate in NOTE_ORDER:
        if pitch_class_for_note(candidate) == pitch % 12:
            note = candidate
            break
    return note, pitch // 12 - 1


def draw_debug_ring_segment(
    surface: pygame.Surface,
    center: tuple[int, int],
    note: str,
    inner_radius: float,
    outer_radius: float,
    amount: float,
    color: tuple[int, int, int],
    velocity: int,
) -> None:
    start_angle, end_angle = ring_note_angles(note)
    points = annular_sector_points(center, inner_radius, outer_radius, start_angle, end_angle, steps=20)
    is_accidental = len(static_note_labels(note)) > 1
    base_alpha = 36 if not is_accidental else 27
    fill_color = color if not is_accidental else blend(color, (8, 10, 15), 0.20)
    if amount > 0.02:
        for expand, alpha in ((20, 12), (12, 22), (5, 34)):
            glow_points = annular_sector_points(
                center,
                max(2, inner_radius - expand * 0.25),
                outer_radius + expand,
                start_angle,
                end_angle,
                steps=18,
            )
            pygame.draw.polygon(surface, (*color, round(alpha * amount)), glow_points)
    pygame.draw.polygon(surface, (*fill_color, max(base_alpha, round(246 * (amount ** 0.6)))), points)
    if amount > 0.10:
        solid_color = blend(color, (255, 248, 224), 0.04 + 0.08 * amount)
        solid_points = annular_sector_points(
            center,
            inner_radius + max(1.0, (outer_radius - inner_radius) * 0.025),
            outer_radius - max(1.0, (outer_radius - inner_radius) * 0.025),
            start_angle + 0.010,
            end_angle - 0.010,
            steps=18,
        )
        pygame.draw.polygon(surface, (*solid_color, round(224 * (amount ** 0.65))), solid_points)
    if amount > 0.05:
        velocity_fill = velocity_amount(velocity)
        ring_depth = outer_radius - inner_radius
        velocity_inner = inner_radius + ring_depth * (0.48 - 0.34 * velocity_fill)
        velocity_outer = outer_radius - max(1.0, ring_depth * 0.08)
        velocity_points = annular_sector_points(
            center,
            velocity_inner,
            velocity_outer,
            start_angle + 0.020,
            end_angle - 0.020,
            steps=18,
        )
        velocity_color = blend(color, (255, 248, 216), 0.20 + 0.40 * velocity_fill)
        pygame.draw.polygon(surface, (*velocity_color, round(72 + 138 * velocity_fill * amount)), velocity_points)
    border_color = (14, 18, 26, 96) if amount > 0.08 else (90, 100, 124, 52)
    pygame.draw.lines(surface, border_color, True, points, 1)


def draw_debug_metronome_core(
    screen: pygame.Surface,
    center: tuple[int, int],
    radius: float,
    state: DebugState,
) -> None:
    """Fill the debugger ring center with the same BPM pulse idea."""

    bpm = state.effective_bpm or state.bpm
    pulse = metronome_pulse_amount(state.playback_elapsed, bpm, state.playing)
    well_radius = max(24, round(radius - 8))
    glow_radius = round(well_radius * (2.05 + 0.34 * pulse))
    warm = (232, 246, 255)
    hot = (255, 255, 255)
    ember = (52, 64, 78)
    glow_strength = max(0.0, min(1.0, (0.42 if bpm > 0 else 0.13) + pulse * 0.52))

    glow = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    for amount, alpha in ((1.18, 16), (0.86, 30), (0.58, 52), (0.34, 72)):
        pygame.draw.circle(glow, (*warm, round(alpha * glow_strength)), center, max(1, round(glow_radius * amount)))
    screen.blit(glow, (0, 0))

    pygame.draw.circle(screen, (8, 11, 18), center, well_radius + 5)
    pygame.draw.circle(screen, (62, 74, 92), center, well_radius + 5, width=1)
    core_radius = round(well_radius * (0.80 + 0.13 * pulse))
    pygame.draw.circle(screen, blend(ember, warm, 0.34 + 0.50 * glow_strength), center, core_radius)
    pygame.draw.circle(screen, blend(warm, hot, 0.34 + 0.30 * pulse), center, max(5, round(core_radius * (0.40 + 0.06 * pulse))))
    pygame.draw.circle(screen, hot, center, max(2, round(core_radius * 0.13)))
    pygame.draw.circle(screen, (116, 130, 148), center, core_radius, width=1)


def static_note_labels(note: str) -> list[str]:
    details = NOTE_MAP.get(note)
    if isinstance(details, dict):
        labels = details.get("labels", [note])
        if isinstance(labels, tuple):
            return [str(label) for label in labels]
        if isinstance(labels, list):
                return [str(label) for label in labels]
    return [note]


def debug_led_layout(screen: pygame.Surface) -> tuple[tuple[int, int], float, float]:
    width, height = screen.get_size()
    center = (width // 2 - 72, height // 2 + 20)
    max_radius = max(96, min(width - 310, height - 110) * 0.46)
    first_note_radius = max(20, max_radius * 0.13)
    ring_spacing = (max_radius - first_note_radius) / max(1, len(LED_RING_COUNTS) - 2)
    return center, max_radius, ring_spacing


def debug_led2_layout(screen: pygame.Surface) -> tuple[tuple[int, int], float, float, float]:
    width, height = screen.get_size()
    center = (width // 2 - 72, height // 2 + 20)
    max_radius = max(90, min(width - 310, height - 110) * 0.46)
    inner_radius = max(34, max_radius * 0.22)
    ring_width = max(12, (max_radius - inner_radius - 4 * (len(LED_NOTE_RING_INDICES) - 1)) / 5)
    first_radius = inner_radius + ring_width * 0.54
    ring_step = max(18.0, (max_radius - first_radius) / max(1, 4))
    return center, max_radius, first_radius, ring_step


def debug_spiral_layout(screen: pygame.Surface, state: DebugState) -> tuple[tuple[int, int], float, float, float, float]:
    width, height = screen.get_size()
    center = (width // 2 - 72, height // 2 + 20)
    max_radius = max(90, min(width - 310, height - 110) * 0.46)
    octaves = state.ring_octaves or [2, 3, 4, 5, 6]
    total_cells = max(1, len(octaves) * max(1, len(NOTE_ORDER)))
    start_radius = max(64.0, max_radius * 0.26)
    end_radius = max(start_radius + 80.0, max_radius * 0.91)
    radius_step = (end_radius - start_radius) / max(1, total_cells - 1)
    cell_radius = max(8.0, min(19.0, radius_step * 1.42))
    return center, start_radius, radius_step, end_radius, cell_radius


def debug_spiral_pitch_index(note: str, octave: int, state: DebugState) -> int:
    octaves = state.ring_octaves or [2, 3, 4, 5, 6]
    octave = max(min(octaves), min(max(octaves), octave))
    return octaves.index(octave) * max(1, len(NOTE_ORDER)) + note_position(note)


def debug_spiral_cell_position(
    note: str,
    octave: int,
    state: DebugState,
    center: tuple[int, int],
    start_radius: float,
    radius_step: float,
) -> tuple[tuple[int, int], float, float, int]:
    pitch_index = debug_spiral_pitch_index(note, octave, state)
    angle = -math.pi / 2 + pitch_index * (math.tau / max(1, len(NOTE_ORDER)))
    radius = start_radius + pitch_index * radius_step
    point = (round(center[0] + math.cos(angle) * radius), round(center[1] + math.sin(angle) * radius))
    return point, angle, radius, pitch_index


def debug_spiral_cell_angles(note: str, octave: int, state: DebugState, scale: float = 0.88) -> tuple[float, float]:
    pitch_index = debug_spiral_pitch_index(note, octave, state)
    step = math.tau / max(1, len(NOTE_ORDER))
    sector = step * scale
    center_angle = -math.pi / 2 + pitch_index * step
    return center_angle - sector / 2, center_angle + sector / 2


def debug_spiral_ring_cell_depth(radius_step: float) -> float:
    return max(18.0, min(36.0, radius_step * 9.4))


def debug_led_ring_radius(ring_index: int, max_radius: float, ring_spacing: float) -> float:
    if ring_index <= 0:
        return 0.0
    first_note_radius = max(20, max_radius * 0.13)
    return first_note_radius + (ring_index - 1) * ring_spacing


def debug_led_rings_for_octave(octave: int, state: DebugState) -> tuple[int, ...]:
    octaves = state.ring_octaves or [2, 3, 4, 5, 6]
    octave = max(min(octaves), min(max(octaves), octave))
    octave_index = octaves.index(octave)
    start = round(octave_index * len(LED_NOTE_RING_INDICES) / len(octaves))
    end = round((octave_index + 1) * len(LED_NOTE_RING_INDICES) / len(octaves))
    rings = LED_NOTE_RING_INDICES[start:end]
    if rings:
        return rings
    fallback = min(len(LED_NOTE_RING_INDICES) - 1, max(0, start))
    return (LED_NOTE_RING_INDICES[fallback],)


def debug_led_octave_for_ring_index(ring_index: int, state: DebugState) -> int | None:
    for octave in state.ring_octaves:
        if ring_index in debug_led_rings_for_octave(octave, state):
            return octave
    return None


def debug_note_from_angle(dx: float, dy: float) -> str | None:
    if not NOTE_ORDER:
        return None
    step = math.tau / len(NOTE_ORDER)
    normalized_angle = (math.atan2(dy, dx) + math.pi / 2) % math.tau
    note_index = round(normalized_angle / step) % len(NOTE_ORDER)
    return NOTE_ORDER[note_index]


def draw_debug_led_package(
    screen: pygame.Surface,
    glow_surface: pygame.Surface | None,
    center: tuple[int, int],
    size: int,
    color: tuple[int, int, int],
    amount: float,
) -> None:
    amount = max(0.0, min(1.0, amount))
    glow_amount = max(amount, 0.028)
    active_amount = max(0.0, min(1.0, amount))
    is_idle = amount <= 0.015
    if glow_surface is not None and is_idle:
        for radius, alpha in ((size * 1.55, 1), (size * 1.00, 2)):
            pygame.draw.circle(glow_surface, (*color, alpha), center, max(1, round(radius)))
    elif glow_surface is not None and glow_amount > 0.015:
        bloom = glow_amount ** 0.95
        max_radius = size * (1.18 + 1.08 * glow_amount)
        steps = 14
        for step in range(steps, 0, -1):
            edge = step / steps
            radius = max(1, round(max_radius * edge))
            falloff = (1.0 - edge) ** 2.15
            alpha = round((1 + 210 * falloff) * bloom)
            if alpha <= 0:
                continue
            glow_color = blend(color, (255, 248, 224), 0.12 + 0.58 * (1.0 - edge) * glow_amount)
            pygame.draw.circle(glow_surface, (*glow_color, min(215, alpha)), center, radius)

    package_rect = pygame.Rect(0, 0, size, size)
    package_rect.center = center
    powered = active_amount ** 0.60
    base_color = (54, 61, 63) if is_idle else (126, 129, 122)
    base = blend(base_color, color, 0.028 if is_idle else 0.105 + 0.55 * powered)
    pygame.draw.rect(screen, base, package_rect, border_radius=max(2, size // 4))
    pygame.draw.rect(screen, (36, 42, 43) if is_idle else (52, 56, 53), package_rect, width=1, border_radius=max(2, size // 4))

    pad_color = (68, 72, 70) if is_idle else (168, 136, 78)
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
    pygame.draw.rect(
        screen,
        blend((83, 91, 88) if is_idle else (176, 169, 138), color, 0.045 if is_idle else 0.135 + 0.78 * powered),
        diode_rect,
        border_radius=max(1, diode_size // 3),
    )
    if amount > 0.06:
        hot_rect = diode_rect.inflate(-max(1, diode_size // 3), -max(1, diode_size // 3))
        pygame.draw.rect(
            screen,
            blend(color, (255, 250, 224), 0.62 + 0.28 * active_amount),
            hot_rect,
            border_radius=2,
        )
        pygame.draw.circle(
            screen,
            blend(color, (255, 255, 238), 0.84),
            (center[0] - max(1, size // 8), center[1] - max(1, size // 8)),
            max(1, round(size * (0.11 + 0.07 * active_amount))),
        )


def draw_debug_led_note_region_wash(
    surface: pygame.Surface,
    state: DebugState,
    center: tuple[int, int],
    max_radius: float,
    ring_spacing: float,
) -> None:
    """Draw the faint resting note-color regions for the LED debugger."""

    first_note_ring = LED_NOTE_RING_INDICES[0] if LED_NOTE_RING_INDICES else 1
    inner_radius = max(8.0, debug_led_ring_radius(first_note_ring, max_radius, ring_spacing) - ring_spacing * 0.62)
    outer_radius = max_radius + ring_spacing * 0.42
    separator_inner = inner_radius + ring_spacing * 0.15
    separator_outer = outer_radius - ring_spacing * 0.10

    for note in NOTE_ORDER:
        base_color = note_color(state, note)
        family_amount = 0.0
        for octave in state.ring_octaves:
            flash = state.key_flashes.get(pitch_from_note_octave(note, octave))
            if flash is not None:
                family_amount = max(family_amount, flash[0])
        start_angle, end_angle = ring_note_angles(note)
        active_amount = min(1.0, family_amount)
        if active_amount > 0.02:
            active_alpha = round(14 + 28 * (active_amount ** 0.70))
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
        pygame.draw.polygon(surface, (*base_color, 1 + round(5 * (active_amount ** 0.70))), points)

        mid_angle = (start_angle + end_angle) / 2
        start = (
            round(center[0] + math.cos(mid_angle) * separator_inner),
            round(center[1] + math.sin(mid_angle) * separator_inner),
        )
        end = (
            round(center[0] + math.cos(mid_angle) * separator_outer),
            round(center[1] + math.sin(mid_angle) * separator_outer),
        )
        pygame.draw.line(surface, (*base_color, 1), start, end, 1)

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
        pygame.draw.line(surface, (188, 198, 216, 3), start, end, 1)


def draw_led_ring_debugger(screen: pygame.Surface, state: DebugState) -> None:
    center, max_radius, ring_spacing = debug_led_layout(screen)
    glow_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)

    pygame.draw.circle(screen, (4, 5, 6), center, round(max_radius + ring_spacing * 0.50))
    region_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    draw_debug_led_note_region_wash(region_surface, state, center, max_radius, ring_spacing)
    screen.blit(region_surface, (0, 0))

    for ring_index in range(1, len(LED_RING_COUNTS)):
        radius = debug_led_ring_radius(ring_index, max_radius, ring_spacing)
        pygame.draw.circle(screen, (20, 24, 22), center, round(radius), width=1)

    pixel_specs: list[tuple[tuple[int, int], int, tuple[int, int, int], float]] = []
    bpm = state.effective_bpm or state.bpm
    pulse = metronome_pulse_amount(state.playback_elapsed, bpm, state.playing)
    pixel_specs.append((center, max(9, round(ring_spacing * 0.36)), (232, 246, 255), 0.18 + 0.82 * pulse))

    for ring_index, led_count in enumerate(LED_RING_COUNTS):
        if ring_index == 0:
            continue
        radius = debug_led_ring_radius(ring_index, max_radius, ring_spacing)
        circumference_slot = math.tau * radius / max(1, led_count)
        led_size = max(5, min(15, round(min(ring_spacing * 0.42, circumference_slot * 0.46))))

        if ring_index in LED_BPM_RING_INDICES:
            for led_index in range(led_count):
                angle = -math.pi / 2 + led_index * math.tau / led_count
                x = round(center[0] + math.cos(angle) * radius)
                y = round(center[1] + math.sin(angle) * radius)
                pixel_specs.append(((x, y), led_size, (232, 246, 255), 0.18 + 0.82 * pulse))
            continue

        octave = debug_led_octave_for_ring_index(ring_index, state)
        for led_index in range(led_count):
            angle = -math.pi / 2 + led_index * math.tau / led_count
            x = round(center[0] + math.cos(angle) * radius)
            y = round(center[1] + math.sin(angle) * radius)
            note = debug_note_from_angle(math.cos(angle), math.sin(angle))
            if note is None or octave is None:
                pixel_specs.append(((x, y), led_size, (180, 182, 174), 0.0))
                continue
            exact_flash = state.key_flashes.get(pitch_from_note_octave(note, octave))
            exact_amount = exact_flash[0] if exact_flash is not None else 0.0
            family_amount = 0.0
            for family_octave in state.ring_octaves:
                flash = state.key_flashes.get(pitch_from_note_octave(note, family_octave))
                if flash is not None:
                    family_amount = max(family_amount, flash[0])
            family_visual = max(0.0, min(0.014, family_amount * 0.010))
            exact_visual = 0.0
            if exact_amount > 0.001:
                exact_visual = max(0.0, min(1.0, exact_amount ** 0.72))
            amount = max(family_visual, exact_visual)
            pixel_specs.append(((x, y), led_size, note_color(state, note), amount))

    for pixel_center, pixel_size, color, amount in pixel_specs:
        draw_debug_led_package(screen, glow_surface, pixel_center, pixel_size, color, amount)
    screen.blit(glow_surface, (0, 0))
    for pixel_center, pixel_size, color, amount in pixel_specs:
        draw_debug_led_package(screen, None, pixel_center, pixel_size, color, amount)

    muted = (132, 142, 164)
    primary = (218, 225, 238)
    label_radius = max_radius + 23
    for note in NOTE_ORDER:
        start_angle, end_angle = ring_note_angles(note)
        angle = (start_angle + end_angle) / 2
        labels = note_labels(state, note)
        label = labels[0] if len(labels) == 1 else "/".join(labels)
        scale = 1 if len(labels) > 1 else 2
        x = round(center[0] + math.cos(angle) * label_radius - text_width(label, scale) / 2)
        y = round(center[1] + math.sin(angle) * label_radius - 5 * scale)
        draw_text(screen, label, (x, y), primary, scale=scale, max_width=70)
    draw_text(screen, f"{LED_TOTAL_COUNT} RGBW", (center[0] - 42, center[1] + round(max_radius * 0.55)), muted, scale=1, max_width=96)
    draw_recent_events(screen, state, pygame.Rect(screen.get_width() - 272, 84, 254, 196))
    draw_equalizer(screen, state, pygame.Rect(screen.get_width() - 272, 292, 254, 138))


def draw_led2_debugger(screen: pygame.Surface, state: DebugState) -> None:
    """Draw the simple one-LED-per-note/octave-cell debugger."""

    center, max_radius, first_radius, ring_step = debug_led2_layout(screen)
    glow_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    pygame.draw.circle(screen, (4, 5, 6), center, round(max_radius + ring_step * 0.26))

    region_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    inner_radius = max(8.0, first_radius - ring_step * 0.44)
    outer_radius = first_radius + (len(state.ring_octaves) - 1) * ring_step + ring_step * 0.44
    for note in NOTE_ORDER:
        base_color = note_color(state, note)
        family_amount = 0.0
        for octave in state.ring_octaves:
            flash = state.key_flashes.get(pitch_from_note_octave(note, octave))
            if flash is not None:
                family_amount = max(family_amount, flash[0])
        start_angle, end_angle = ring_note_angles(note)
        if family_amount > 0.02:
            active_alpha = round(14 + 28 * (family_amount ** 0.70))
            glow_points = annular_sector_points(
                center,
                max(4.0, inner_radius - ring_step * 0.12),
                outer_radius + ring_step * 0.18,
                start_angle + 0.008,
                end_angle - 0.008,
                steps=28,
            )
            pygame.draw.polygon(region_surface, (*base_color, round(active_alpha * 0.72)), glow_points)
        points = annular_sector_points(center, inner_radius, outer_radius, start_angle + 0.014, end_angle - 0.014, steps=28)
        pygame.draw.polygon(region_surface, (*base_color, 1 + round(5 * (family_amount ** 0.70))), points)
    screen.blit(region_surface, (0, 0))

    for octave_index, _octave in enumerate(state.ring_octaves):
        pygame.draw.circle(screen, (20, 24, 22), center, round(first_radius + octave_index * ring_step), width=1)

    bpm = state.effective_bpm or state.bpm
    pulse = metronome_pulse_amount(state.playback_elapsed, bpm, state.playing)
    pixel_specs: list[tuple[tuple[int, int], int, tuple[int, int, int], float]] = [
        (center, max(18, round(ring_step * 0.38)), (245, 246, 238), 0.18 + 0.82 * pulse)
    ]
    led_size = max(10, min(24, round(ring_step * 0.34)))
    for octave_index, octave in enumerate(state.ring_octaves):
        radius = first_radius + octave_index * ring_step
        for note in NOTE_ORDER:
            angle = -math.pi / 2 + note_position(note) * math.tau / len(NOTE_ORDER)
            x = round(center[0] + math.cos(angle) * radius)
            y = round(center[1] + math.sin(angle) * radius)
            exact_flash = state.key_flashes.get(pitch_from_note_octave(note, octave))
            exact_amount = exact_flash[0] if exact_flash is not None else 0.0
            family_amount = 0.0
            for family_octave in state.ring_octaves:
                flash = state.key_flashes.get(pitch_from_note_octave(note, family_octave))
                if flash is not None:
                    family_amount = max(family_amount, flash[0])
            family_visual = max(0.0, min(0.014, family_amount * 0.010))
            exact_visual = max(0.0, min(1.0, exact_amount ** 0.72)) if exact_amount > 0.001 else 0.0
            pixel_specs.append(((x, y), led_size, note_color(state, note), max(family_visual, exact_visual)))

    for pixel_center, pixel_size, color, amount in pixel_specs:
        draw_debug_led_package(screen, glow_surface, pixel_center, pixel_size, color, amount)
    screen.blit(glow_surface, (0, 0))
    for pixel_center, pixel_size, color, amount in pixel_specs:
        draw_debug_led_package(screen, None, pixel_center, pixel_size, color, amount)

    muted = (132, 142, 164)
    primary = (218, 225, 238)
    label_radius = outer_radius + 24
    for note in NOTE_ORDER:
        start_angle, end_angle = ring_note_angles(note)
        angle = (start_angle + end_angle) / 2
        labels = note_labels(state, note)
        label = labels[0] if len(labels) == 1 else "/".join(labels)
        scale = 1 if len(labels) > 1 else 2
        x = round(center[0] + math.cos(angle) * label_radius - text_width(label, scale) / 2)
        y = round(center[1] + math.sin(angle) * label_radius - 5 * scale)
        draw_text(screen, label, (x, y), primary, scale=scale, max_width=70)
    for octave_index, octave in enumerate(state.ring_octaves):
        radius = first_radius + octave_index * ring_step
        draw_text(screen, f"O{octave}", (round(center[0] - 12), round(center[1] - radius - 4)), muted, scale=1)
    draw_text(screen, f"{LED2_TOTAL_COUNT} RGBW", (center[0] - 42, center[1] + round(outer_radius * 0.58)), muted, scale=1, max_width=96)
    draw_recent_events(screen, state, pygame.Rect(screen.get_width() - 272, 84, 254, 196))
    draw_equalizer(screen, state, pygame.Rect(screen.get_width() - 272, 292, 254, 138))


def draw_debug_spiral_ring_cell(
    surface: pygame.Surface,
    state: DebugState,
    center: tuple[int, int],
    note: str,
    octave: int,
    start_radius: float,
    radius_step: float,
    cell_depth: float,
    amount: float,
    color: tuple[int, int, int],
    velocity: int,
) -> None:
    _point, _angle, radius, _index = debug_spiral_cell_position(note, octave, state, center, start_radius, radius_step)
    inner_radius = max(8.0, radius - cell_depth * 0.50)
    outer_radius = radius + cell_depth * 0.50
    start_angle, end_angle = debug_spiral_cell_angles(note, octave, state, scale=0.86)
    points = annular_sector_points(center, inner_radius, outer_radius, start_angle, end_angle, steps=20)
    is_accidental = len(static_note_labels(note)) > 1
    base_alpha = 34 if not is_accidental else 26
    fill_color = color if not is_accidental else blend(color, (8, 10, 15), 0.20)

    if amount > 0.02:
        for expand, alpha in ((cell_depth * 0.72, 10), (cell_depth * 0.42, 20), (cell_depth * 0.18, 34)):
            glow_points = annular_sector_points(
                center,
                max(4.0, inner_radius - expand * 0.28),
                outer_radius + expand,
                start_angle - 0.006,
                end_angle + 0.006,
                steps=20,
            )
            pygame.draw.polygon(surface, (*color, round(alpha * amount)), glow_points)

    pygame.draw.polygon(surface, (*fill_color, max(base_alpha, round(246 * (amount ** 0.6)))), points)
    if amount > 0.10:
        solid_points = annular_sector_points(
            center,
            inner_radius + max(1.0, cell_depth * 0.035),
            outer_radius - max(1.0, cell_depth * 0.035),
            start_angle + 0.010,
            end_angle - 0.010,
            steps=18,
        )
        pygame.draw.polygon(surface, (*blend(color, (255, 248, 224), 0.04 + 0.08 * amount), 255), solid_points)
    if amount > 0.05:
        velocity_fill = velocity_amount(velocity)
        velocity_inner = inner_radius + cell_depth * (0.48 - 0.34 * velocity_fill)
        velocity_points = annular_sector_points(
            center,
            velocity_inner,
            outer_radius - max(1.0, cell_depth * 0.08),
            start_angle + 0.018,
            end_angle - 0.018,
            steps=18,
        )
        pygame.draw.polygon(surface, (*blend(color, (255, 248, 216), 0.20 + 0.40 * velocity_fill), round(72 + 138 * velocity_fill * amount)), velocity_points)

    pygame.draw.lines(surface, (14, 18, 26, 110) if amount > 0.08 else (90, 100, 124, 52), True, points, 1)


def draw_spiral_ring_debugger(screen: pygame.Surface, state: DebugState) -> None:
    """Draw the debugger as big ring-style cells arranged on a spiral."""

    center, start_radius, radius_step, end_radius, _cell_radius = debug_spiral_layout(screen, state)
    cell_depth = debug_spiral_ring_cell_depth(radius_step)
    surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    trail_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    pygame.draw.circle(screen, (4, 6, 10), center, round(end_radius + cell_depth * 1.42))

    def flash_amount(note: str, octave: int) -> tuple[float, tuple[int, int, int], int]:
        flash = state.key_flashes.get(pitch_from_note_octave(note, octave))
        if flash is None:
            return 0.0, note_color(state, note), 0
        return flash

    path_points: list[tuple[int, int]] = []
    for octave in state.ring_octaves:
        for note in NOTE_ORDER:
            path_points.append(debug_spiral_cell_position(note, octave, state, center, start_radius, radius_step)[0])
    for start, end in zip(path_points, path_points[1:]):
        pygame.draw.line(trail_surface, (120, 130, 156, 18), start, end, max(1, round(cell_depth * 0.08)))

    for note in NOTE_ORDER:
        color = note_color(state, note)
        family_amount = 0.0
        family_points: list[tuple[int, int]] = []
        for octave in state.ring_octaves:
            amount, _color, _velocity = flash_amount(note, octave)
            family_amount = max(family_amount, amount)
            family_points.append(debug_spiral_cell_position(note, octave, state, center, start_radius, radius_step)[0])
        pygame.draw.lines(
            trail_surface,
            (*color, 10 + round(30 * (family_amount ** 0.64))),
            False,
            family_points,
            max(1, round(cell_depth * 0.20)),
        )

    screen.blit(trail_surface, (0, 0))

    for octave in state.ring_octaves:
        for note in NOTE_ORDER:
            amount, color, velocity = flash_amount(note, octave)
            draw_debug_spiral_ring_cell(surface, state, center, note, octave, start_radius, radius_step, cell_depth, amount, color, velocity)
    screen.blit(surface, (0, 0))

    muted = (132, 142, 164)
    primary = (218, 225, 238)
    for octave in state.ring_octaves:
        point, _angle, _radius, _index = debug_spiral_cell_position("C", octave, state, center, start_radius, radius_step)
        draw_text(screen, f"O{octave}", (point[0] + round(cell_depth * 0.35), point[1] - 5), muted, scale=1, max_width=36)

    label_radius = end_radius + cell_depth * 1.62
    for note in NOTE_ORDER:
        angle = -math.pi / 2 + note_position(note) * (math.tau / max(1, len(NOTE_ORDER)))
        labels = note_labels(state, note)
        label = labels[0] if len(labels) == 1 else "/".join(labels)
        scale = 1 if len(labels) > 1 else 2
        x = round(center[0] + math.cos(angle) * label_radius - text_width(label, scale) / 2)
        y = round(center[1] + math.sin(angle) * label_radius - 5 * scale)
        draw_text(screen, label, (x, y), primary, scale=scale, max_width=70)

    draw_debug_metronome_core(screen, center, start_radius * 0.66, state)
    draw_recent_events(screen, state, pygame.Rect(screen.get_width() - 272, 84, 254, 196))
    draw_equalizer(screen, state, pygame.Rect(screen.get_width() - 272, 292, 254, 138))


def draw_spiral_debugger(screen: pygame.Surface, state: DebugState) -> None:
    """Draw the debugger as one continuous chromatic spiral."""

    center, start_radius, radius_step, end_radius, cell_radius = debug_spiral_layout(screen, state)
    glow_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    trail_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    pygame.draw.circle(screen, (4, 6, 10), center, round(end_radius + cell_radius * 2.8))

    def flash_amount(note: str, octave: int) -> tuple[float, tuple[int, int, int], int]:
        flash = state.key_flashes.get(pitch_from_note_octave(note, octave))
        if flash is None:
            return 0.0, note_color(state, note), 0
        return flash

    ordered_cells: list[tuple[str, int, tuple[int, int], float, tuple[int, int, int], int]] = []
    path_points: list[tuple[int, int]] = []
    for octave in state.ring_octaves:
        for note in NOTE_ORDER:
            point, _angle, _radius, _index = debug_spiral_cell_position(note, octave, state, center, start_radius, radius_step)
            amount, color, velocity = flash_amount(note, octave)
            ordered_cells.append((note, octave, point, amount, color, velocity))
            path_points.append(point)

    for segment_index in range(len(path_points) - 1):
        color = blend(note_color(state, ordered_cells[segment_index][0]), note_color(state, ordered_cells[segment_index + 1][0]), 0.45)
        pygame.draw.line(trail_surface, (*color, 16), path_points[segment_index], path_points[segment_index + 1], 2)

    for note in NOTE_ORDER:
        color = note_color(state, note)
        family_amount = 0.0
        family_points: list[tuple[int, int]] = []
        for octave in state.ring_octaves:
            amount, _color, _velocity = flash_amount(note, octave)
            family_amount = max(family_amount, amount)
            family_points.append(debug_spiral_cell_position(note, octave, state, center, start_radius, radius_step)[0])
        if len(family_points) > 1:
            pygame.draw.lines(trail_surface, (*color, 10 + round(26 * (family_amount ** 0.64))), False, family_points, max(1, round(cell_radius * 0.34)))
            if family_amount > 0.02:
                pygame.draw.lines(
                    glow_surface,
                    (*color, round(42 * (family_amount ** 0.70))),
                    False,
                    family_points,
                    max(3, round(cell_radius * 1.05)),
                )

    screen.blit(trail_surface, (0, 0))

    for note, octave, point, amount, color, velocity in ordered_cells:
        family_amount = 0.0
        for family_octave in state.ring_octaves:
            family_flash, _color, _velocity = flash_amount(note, family_octave)
            family_amount = max(family_amount, family_flash)
        exact_amount = max(0.0, min(1.0, amount ** 0.68)) if amount > 0.001 else 0.0
        family_visual = max(0.0, min(0.10, family_amount * 0.065))
        visual_amount = max(family_visual, exact_amount)
        if visual_amount > 0.015:
            bloom = visual_amount ** 0.74
            for radius_scale, alpha in ((4.1, 18), (2.7, 34), (1.55, 60)):
                pygame.draw.circle(glow_surface, (*color, round(alpha * bloom)), point, max(1, round(cell_radius * radius_scale)))

        fill = blend((12, 15, 22), color, 0.12 + visual_amount * 0.78)
        if exact_amount > 0.05:
            fill = blend(fill, (255, 248, 226), min(0.22, 0.04 + exact_amount * 0.16))
        pygame.draw.circle(screen, fill, point, round(cell_radius))
        pygame.draw.circle(screen, blend((58, 66, 82), color, 0.18 + 0.52 * visual_amount), point, round(cell_radius), width=1)
        if exact_amount > 0.08:
            hot_radius = max(2, round(cell_radius * (0.30 + 0.25 * exact_amount)))
            velocity_mix = 0.44 + 0.36 * velocity_amount(velocity)
            pygame.draw.circle(screen, blend(color, (255, 255, 238), velocity_mix), point, hot_radius)

    screen.blit(glow_surface, (0, 0))

    muted = (132, 142, 164)
    primary = (218, 225, 238)
    for octave in state.ring_octaves:
        point, _angle, _radius, _index = debug_spiral_cell_position("C", octave, state, center, start_radius, radius_step)
        draw_text(screen, f"O{octave}", (point[0] + round(cell_radius * 1.25), point[1] - 5), muted, scale=1, max_width=36)

    label_radius = end_radius + cell_radius * 3.2
    for note in NOTE_ORDER:
        angle = -math.pi / 2 + note_position(note) * (math.tau / max(1, len(NOTE_ORDER)))
        labels = note_labels(state, note)
        label = labels[0] if len(labels) == 1 else "/".join(labels)
        scale = 1 if len(labels) > 1 else 2
        x = round(center[0] + math.cos(angle) * label_radius - text_width(label, scale) / 2)
        y = round(center[1] + math.sin(angle) * label_radius - 5 * scale)
        draw_text(screen, label, (x, y), primary, scale=scale, max_width=70)

    draw_debug_metronome_core(screen, center, start_radius * 0.66, state)
    draw_recent_events(screen, state, pygame.Rect(screen.get_width() - 272, 84, 254, 196))
    draw_equalizer(screen, state, pygame.Rect(screen.get_width() - 272, 292, 254, 138))


def draw_ring_debugger(screen: pygame.Surface, state: DebugState) -> None:
    width, height = screen.get_size()
    center = (width // 2 - 72, height // 2 + 20)
    max_radius = max(90, min(width - 310, height - 110) * 0.46)
    ring_gap = max(4, max_radius * 0.018)
    inner_radius = max(34, max_radius * 0.22)
    ring_width = max(12, (max_radius - inner_radius - ring_gap * (len(state.ring_octaves) - 1)) / len(state.ring_octaves))
    surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)

    active_by_pitch = state.key_flashes
    for octave_index, octave in enumerate(state.ring_octaves):
        ring_inner = inner_radius + octave_index * (ring_width + ring_gap)
        ring_outer = ring_inner + ring_width
        for note in NOTE_ORDER:
            pitch = pitch_from_note_octave(note, octave)
            flash = active_by_pitch.get(pitch)
            if flash is None:
                amount, color, velocity = 0.0, note_color(state, note), 0
            else:
                amount, color, velocity = flash
            draw_debug_ring_segment(surface, center, note, ring_inner, ring_outer, amount, color, velocity)

    screen.blit(surface, (0, 0))

    muted = (132, 142, 164)
    primary = (218, 225, 238)
    for octave_index, octave in enumerate(state.ring_octaves):
        ring_inner = inner_radius + octave_index * (ring_width + ring_gap)
        label_radius = ring_inner + ring_width / 2
        draw_text(screen, f"O{octave}", (round(center[0] - 12), round(center[1] - label_radius - 4)), muted, scale=1)

    label_radius = max_radius + 23
    for note in NOTE_ORDER:
        start_angle, end_angle = ring_note_angles(note)
        angle = (start_angle + end_angle) / 2
        labels = note_labels(state, note)
        label = labels[0] if len(labels) == 1 else "/".join(labels)
        scale = 1 if len(labels) > 1 else 2
        x = round(center[0] + math.cos(angle) * label_radius - text_width(label, scale) / 2)
        y = round(center[1] + math.sin(angle) * label_radius - 5 * scale)
        draw_text(screen, label, (x, y), primary, scale=scale, max_width=70)

    draw_debug_metronome_core(screen, center, inner_radius, state)
    draw_recent_events(screen, state, pygame.Rect(width - 272, 84, 254, 196))
    draw_equalizer(screen, state, pygame.Rect(width - 272, 292, 254, 138))


def draw_debugger(screen: pygame.Surface, state: DebugState) -> None:
    width, height = screen.get_size()
    screen.fill((3, 4, 7))

    if state.diagnostic_stream:
        draw_diagnostic_stream_mode(screen, state)
        return

    if state.display_mode == "rings":
        draw_ring_debugger(screen, state)
    elif state.display_mode == "spiral_ring":
        draw_spiral_ring_debugger(screen, state)
    elif state.display_mode == "spiral":
        draw_spiral_debugger(screen, state)
    elif state.display_mode == "leds":
        draw_led_ring_debugger(screen, state)
    elif state.display_mode == "led2":
        draw_led2_debugger(screen, state)
    else:
        keyboard_rect = pygame.Rect(18, height - 118, width - 36, 100)
        rects = keyboard_rects(keyboard_rect)
        hit_y = keyboard_rect.top - 10
        highway_rect = pygame.Rect(18, 76, width - 36, max(80, hit_y - 76))

        pygame.draw.rect(screen, (5, 7, 11), highway_rect)
        draw_note_highway(screen, state, rects, highway_rect, hit_y)
        draw_keyboard(screen, state, keyboard_rect, rects)

        draw_recent_events(screen, state, pygame.Rect(width - 272, 84, 254, 196))
        draw_equalizer(screen, state, pygame.Rect(width - 272, 292, 254, 138))

    draw_header(screen, state)


def decay_state(state: DebugState, dt: float) -> None:
    for lane in state.lanes:
        lane.flash = max(0.0, lane.flash - dt * 1.9)

    expired: list[int] = []
    for pitch, (amount, color, velocity) in state.key_flashes.items():
        amount = max(0.0, amount - dt * 2.15)
        if amount <= 0.02:
            expired.append(pitch)
        else:
            state.key_flashes[pitch] = (amount, color, velocity)
    for pitch in expired:
        del state.key_flashes[pitch]

    for note in list(state.eq_levels):
        state.eq_levels[note] = max(0.0, state.eq_levels[note] - dt * 1.45)
        if state.eq_levels[note] <= 0.01:
            del state.eq_levels[note]

    for note in list(state.eq_peaks):
        floor = state.eq_levels.get(note, 0.0)
        state.eq_peaks[note] = max(floor, state.eq_peaks[note] - dt * 0.55)
        if state.eq_peaks[note] <= 0.01 and note not in state.eq_levels:
            del state.eq_peaks[note]


def seed_self_test_timeline(state: DebugState) -> None:
    notes = ["C", "D", "E", "G", "A", "G", "E", "D"]
    timeline: list[TimelineNote] = []
    for index, note in enumerate(notes * 4):
        octave = 4 + (1 if index % 7 in {3, 4} else 0)
        timeline.append(
            TimelineNote(
                start=index * 0.42,
                duration=0.28 if index % 5 else 0.82,
                note=note,
                labels=note_labels(state, note),
                octave=octave,
                pitch=pitch_from_note_octave(note, octave),
                velocity=38 + (index * 19) % 88,
            )
        )
    state.timeline = timeline
    state.playback_length = timeline[-1].start + 1.0
    state.bpm = 120.0
    state.effective_bpm = 120.0
    state.title = "Debugger Self Test"
    state.status = "Self-test piano roll"
    state.playing = True


def run_debugger(self_test: bool = False, duration: float | None = None) -> int:
    pygame.init()
    screen = pygame.display.set_mode(WINDOW_SIZE, pygame.RESIZABLE)
    pygame.display.set_caption("LumaScale Music Debugger")
    clock = pygame.time.Clock()

    messages: queue.Queue = queue.Queue()
    if not self_test:
        threading.Thread(target=read_stdin, args=(messages,), daemon=True).start()

    state = DebugState(lanes=build_lanes())
    start_time = time.monotonic()
    next_test_hit = 0.0
    test_index = 0
    if self_test:
        seed_self_test_timeline(state)

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_t:
                state.diagnostic_stream = not state.diagnostic_stream
                state.status = "Diagnostic stream on" if state.diagnostic_stream else "Diagnostic stream off"
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if diagnostic_stream_button_rect(screen).collidepoint(event.pos):
                    state.diagnostic_stream = not state.diagnostic_stream
                    state.status = "Diagnostic stream on" if state.diagnostic_stream else "Diagnostic stream off"

        if self_test:
            state.playback_elapsed = (time.monotonic() - start_time) % max(1.0, state.playback_length)
            if time.monotonic() >= next_test_hit:
                if state.timeline:
                    note = state.timeline[test_index % len(state.timeline)]
                    handle_message(
                        state,
                        {
                            "type": "note",
                            "elapsed": state.playback_elapsed,
                            "note": note.note,
                            "labels": note.labels,
                            "octave": note.octave,
                            "pitch": note.pitch,
                            "velocity": note.velocity,
                            "source": "self-test",
                        },
                    )
                    test_index += 1
                next_test_hit = time.monotonic() + 0.24

        while True:
            try:
                message = messages.get_nowait()
            except queue.Empty:
                break
            handle_message(state, message)

        decay_state(state, dt)
        draw_debugger(screen, state)
        pygame.display.flip()

        if duration is not None and time.monotonic() - start_time >= duration:
            running = False

    pygame.quit()
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="LumaScale separate music debugger window")
    parser.add_argument("--self-test", action="store_true", help="play fake note hits for smoke testing")
    parser.add_argument("--duration", type=float, help="close after N seconds")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    return run_debugger(self_test=args.self_test, duration=args.duration)


if __name__ == "__main__":
    raise SystemExit(main())
