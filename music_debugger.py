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


@dataclass
class NoteLane:
    note: str
    labels: list[str]
    color: tuple[int, int, int]
    flash: float = 0.0
    melody_flash: float = 0.0


@dataclass
class TimelineNote:
    start: float
    duration: float
    note: str
    labels: list[str]
    octave: int
    pitch: int
    velocity: int
    is_melody: bool


@dataclass
class DebugEvent:
    elapsed: float
    note: str
    label: str
    octave: int
    pitch: int
    velocity: int
    source: str
    is_melody: bool
    wall_time: float = field(default_factory=time.monotonic)


@dataclass
class DebugState:
    lanes: list[NoteLane]
    events: list[DebugEvent] = field(default_factory=list)
    timeline: list[TimelineNote] = field(default_factory=list)
    key_flashes: dict[int, tuple[float, tuple[int, int, int], bool]] = field(default_factory=dict)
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
        is_melody=bool(item.get("is_melody", False)),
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
        state.playback_elapsed = 0.0
        state.playing = False
        state.status = str(message.get("message", "Stopped"))
        return

    if message_type == "status":
        state.status = str(message.get("message", ""))
        return

    if message_type == "display_mode":
        mode = str(message.get("mode", "piano"))
        state.display_mode = "rings" if mode == "rings" else "piano"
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
        state.status = "Ring debugger" if state.display_mode == "rings" else "Piano debugger"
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

    strength = 0.35 + 0.65 * (velocity / 127.0)
    lane.flash = max(lane.flash, strength)
    is_melody = bool(message.get("is_melody", False))
    if is_melody:
        lane.melody_flash = 1.0
    state.key_flashes[pitch] = (strength, lane.color, is_melody)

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
            is_melody=is_melody,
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
        strength = 0.35 + 0.65 * (note.velocity / 127.0)
        draw_glow_rect(screen, bar_rect, color, strength * 0.6, radius=7)
        fill_alpha = 0.50 + 0.28 * strength
        fill = blend((16, 18, 24), color, fill_alpha)
        pygame.draw.rect(screen, fill, bar_rect, border_radius=7)
        if note.is_melody:
            pygame.draw.rect(screen, (248, 226, 132), bar_rect, width=1, border_radius=7)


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
        if flash is not None:
            amount, color, _ = flash
            fill = blend(white_base, color, min(0.86, amount))
            draw_glow_rect(screen, rect.inflate(-2, -2), color, amount * 0.5, radius=4)
        pygame.draw.rect(screen, fill, rect)
        pygame.draw.rect(screen, border, rect, width=1)
        if pitch % 12 == 0:
            label = f"C{pitch // 12 - 1}"
            draw_text(screen, label, (rect.x + 2, rect.bottom - 16), (61, 67, 82), scale=1, max_width=32)

    for pitch in range(PIANO_LOW, PIANO_HIGH + 1):
        if pitch % 12 not in BLACK_PITCH_CLASSES or pitch not in rects:
            continue
        rect = rects[pitch]
        flash = state.key_flashes.get(pitch)
        fill = black_base
        if flash is not None:
            amount, color, _ = flash
            fill = blend(black_base, color, min(0.72, amount))
            draw_glow_rect(screen, rect.inflate(-1, -1), color, amount * 0.45, radius=4)
        pygame.draw.rect(screen, fill, rect, border_radius=2)
        pygame.draw.rect(screen, (3, 5, 9), rect, width=1, border_radius=2)

    pygame.draw.rect(screen, (77, 84, 104), keyboard_rect, width=2)


def draw_recent_events(screen: pygame.Surface, state: DebugState, panel_rect: pygame.Rect) -> None:
    primary = (218, 225, 238)
    muted = (132, 142, 164)
    pygame.draw.rect(screen, (11, 14, 21), panel_rect, border_radius=8)
    pygame.draw.rect(screen, (44, 51, 66), panel_rect, width=1, border_radius=8)
    draw_text(screen, "HITS", (panel_rect.x + 10, panel_rect.y + 10), primary, scale=1)

    for index, event in enumerate(state.events):
        y = panel_rect.y + 32 + index * 18
        prefix = "MEL" if event.is_melody else "   "
        line = f"{format_seconds(event.elapsed)} {event.label}{event.octave} V{event.velocity:03d} {prefix}"
        color = (248, 226, 132) if event.is_melody else muted
        draw_text(screen, line, (panel_rect.x + 10, y), color, scale=1, max_width=panel_rect.width - 20)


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
    bpm = state.effective_bpm or state.bpm
    bpm_label = f"{round(bpm)} BPM" if bpm > 0 else "-- BPM"
    pulse = metronome_pulse_amount(state.playback_elapsed, bpm, state.playing)
    bulb_center = (screen.get_width() - 74, 37)
    warm = (255, 215, 86)
    hot = (255, 248, 202)
    bulb_glow = 0.34 + pulse * 0.46
    for radius, alpha in ((30, 18), (21, 32), (12, 58)):
        pygame.draw.circle(screen, (*warm, round(alpha * bulb_glow)), bulb_center, radius)
    pygame.draw.circle(screen, blend((82, 58, 24), warm, 0.38 + 0.38 * pulse), bulb_center, round(12 + 2 * pulse))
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
        if lane.melody_flash > 0.02:
            pygame.draw.rect(screen, (248, 226, 132), lane_rect, width=1, border_radius=5)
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
    is_melody: bool,
    color: tuple[int, int, int],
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
    border_color = (14, 18, 26, 96) if amount > 0.08 else (90, 100, 124, 52)
    pygame.draw.lines(surface, border_color, True, points, 1)
    if is_melody and amount > 0.03:
        pygame.draw.lines(surface, (248, 226, 132, round(180 * amount)), True, points, 2)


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
    glow_radius = round(well_radius * (1.82 + 0.28 * pulse))
    warm = (255, 215, 86)
    hot = (255, 248, 202)
    ember = (86, 60, 24)
    glow_strength = max(0.0, min(1.0, (0.34 if bpm > 0 else 0.10) + pulse * 0.46))

    glow = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    for amount, alpha in ((1.0, 22), (0.70, 40), (0.45, 58)):
        pygame.draw.circle(glow, (*warm, round(alpha * glow_strength)), center, max(1, round(glow_radius * amount)))
    screen.blit(glow, (0, 0))

    pygame.draw.circle(screen, (8, 11, 18), center, well_radius + 5)
    pygame.draw.circle(screen, (48, 57, 76), center, well_radius + 5, width=1)
    core_radius = round(well_radius * (0.80 + 0.13 * pulse))
    pygame.draw.circle(screen, blend(ember, warm, 0.34 + 0.50 * glow_strength), center, core_radius)
    pygame.draw.circle(screen, blend(warm, hot, 0.34 + 0.30 * pulse), center, max(5, round(core_radius * (0.40 + 0.06 * pulse))))
    pygame.draw.circle(screen, hot, center, max(2, round(core_radius * 0.13)))
    pygame.draw.circle(screen, (96, 84, 52), center, core_radius, width=1)


def static_note_labels(note: str) -> list[str]:
    details = NOTE_MAP.get(note)
    if isinstance(details, dict):
        labels = details.get("labels", [note])
        if isinstance(labels, tuple):
            return [str(label) for label in labels]
        if isinstance(labels, list):
            return [str(label) for label in labels]
    return [note]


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
                amount, color, is_melody = 0.0, note_color(state, note), False
            else:
                amount, color, is_melody = flash
            draw_debug_ring_segment(surface, center, note, ring_inner, ring_outer, amount, is_melody, color)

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


def draw_debugger(screen: pygame.Surface, state: DebugState) -> None:
    width, height = screen.get_size()
    screen.fill((3, 4, 7))
    draw_header(screen, state)

    if state.display_mode == "rings":
        draw_ring_debugger(screen, state)
        return

    keyboard_rect = pygame.Rect(18, height - 110, width - 36, 88)
    rects = keyboard_rects(keyboard_rect)
    hit_y = keyboard_rect.top - 10
    highway_rect = pygame.Rect(18, 76, width - 36, max(80, hit_y - 76))

    pygame.draw.rect(screen, (5, 7, 11), highway_rect)
    draw_note_highway(screen, state, rects, highway_rect, hit_y)
    draw_keyboard(screen, state, keyboard_rect, rects)

    legend_width = min(560, width - 36)
    draw_note_color_legend(screen, state, pygame.Rect(18, height - 20, legend_width, 14))
    draw_recent_events(screen, state, pygame.Rect(width - 272, 84, 254, 196))


def decay_state(state: DebugState, dt: float) -> None:
    for lane in state.lanes:
        lane.flash = max(0.0, lane.flash - dt * 1.9)
        lane.melody_flash = max(0.0, lane.melody_flash - dt * 1.35)

    expired: list[int] = []
    for pitch, (amount, color, is_melody) in state.key_flashes.items():
        amount = max(0.0, amount - dt * 2.15)
        if amount <= 0.02:
            expired.append(pitch)
        else:
            state.key_flashes[pitch] = (amount, color, is_melody)
    for pitch in expired:
        del state.key_flashes[pitch]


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
                velocity=96 + (index % 24),
                is_melody=index % 2 == 0,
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
                            "is_melody": note.is_melody,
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
