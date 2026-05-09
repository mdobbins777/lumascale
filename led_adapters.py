"""
LED adapter scaffold for LumaScale.

Phase 1 does not connect to hardware. This file defines the shape of that
future integration so the visual engine can send note/color/intensity frames
without knowing whether the destination is the screen, a mock logger, or a
real smart LED bridge later.
"""

from __future__ import annotations

import time
from dataclasses import dataclass


Color = tuple[int, int, int]


@dataclass(frozen=True)
class LEDZone:
    note: str
    pitch_class: int
    color: Color
    intensity: float


@dataclass(frozen=True)
class LEDFrame:
    timestamp: float
    zones: list[LEDZone]


class LEDAdapter:
    """Base adapter interface for future smart LED integrations."""

    def connect(self) -> None:
        pass

    def send_frame(self, frame: LEDFrame) -> None:
        pass

    def shutdown(self) -> None:
        pass


class NullLEDAdapter(LEDAdapter):
    """Default no-op adapter. Screen visualization is still active."""


class MockLEDAdapter(LEDAdapter):
    """
    Console logger for testing the LED pipeline.

    This intentionally throttles output so the 60 FPS render loop does not
    flood the terminal.
    """

    def __init__(self, host: str | None = None) -> None:
        self.host = host or "mock"
        self.last_print = 0.0

    def connect(self) -> None:
        print(f"LED mock connected: {self.host}")

    def send_frame(self, frame: LEDFrame) -> None:
        now = time.monotonic()
        if now - self.last_print < 0.50:
            return
        self.last_print = now

        active = [
            f"{zone.note}:{zone.intensity:.2f}"
            for zone in frame.zones
            if zone.intensity > 0.05
        ]
        if active:
            print("LED mock frame:", ", ".join(active))

    def shutdown(self) -> None:
        print("LED mock disconnected")


def create_led_adapter(kind: str, host: str | None = None) -> LEDAdapter:
    """Factory kept tiny until a real smart LED provider is chosen."""

    if kind == "mock":
        return MockLEDAdapter(host)
    return NullLEDAdapter()
