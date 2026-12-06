"""
Data models: raw input events coming from the listeners and the serialized
steps written to ``events.json`` (see ``schemas/events.schema.json``).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class Point:
    x: int
    y: int

    def to_dict(self) -> dict[str, int]:
        return {"x": self.x, "y": self.y}


@dataclass(frozen=True)
class WindowInfo:
    title: str | None
    process: str | None

    def to_dict(self) -> dict[str, str | None]:
        return {"title": self.title, "process": self.process}


@dataclass(frozen=True)
class Image:
    """Raw RGB screenshot held in memory until it is given a step number."""

    width: int
    height: int
    rgb: bytes


# --- Raw input events (stamped inside the OS hook callback) ---


@dataclass(frozen=True)
class KeyEvent:
    pressed: bool
    name: str
    char: str | None
    wall: datetime
    mono: float


@dataclass(frozen=True)
class MouseButtonEvent:
    pressed: bool
    button: str
    position: Point
    wall: datetime
    mono: float


@dataclass(frozen=True)
class MouseMoveEvent:
    position: Point
    wall: datetime
    mono: float


RawEvent = KeyEvent | MouseButtonEvent | MouseMoveEvent


# --- Steps serialized to events.json ---


def _optional(value: Any) -> dict[str, Any] | None:
    return None if value is None else value.to_dict()


def _timestamp(value: datetime) -> str:
    return value.isoformat(timespec="milliseconds")


@dataclass(frozen=True)
class KeyStep:
    step: int
    pressed: bool
    name: str
    char: str | None
    wall: datetime
    elapsed_seconds: float
    window: WindowInfo | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "step": self.step,
            "type": "key_down" if self.pressed else "key_up",
            "timestamp": _timestamp(self.wall),
            "elapsed_seconds": round(self.elapsed_seconds, 3),
            "input": {"device": "keyboard", "name": self.name, "char": self.char},
            "window": _optional(self.window),
        }


@dataclass(frozen=True)
class MouseClickStep:
    step: int
    button: str
    wall: datetime
    elapsed_seconds: float
    position: Point
    screenshot: str
    window: WindowInfo | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "step": self.step,
            "type": "mouse_click",
            "timestamp": _timestamp(self.wall),
            "elapsed_seconds": round(self.elapsed_seconds, 3),
            "input": {"device": "mouse", "name": self.button},
            "position": self.position.to_dict(),
            "screenshot": self.screenshot,
            "window": _optional(self.window),
        }


@dataclass(frozen=True)
class DragStep:
    """A drag; timestamp/elapsed refer to the press. ``end`` values are None if interrupted."""

    step: int
    button: str
    wall: datetime
    elapsed_seconds: float
    ended_at: datetime | None
    duration_seconds: float | None
    start: Point
    end: Point | None
    screenshot_start: str
    screenshot_end: str | None
    window_start: WindowInfo | None
    window_end: WindowInfo | None
    interrupted: bool = False

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "step": self.step,
            "type": "drag",
            "timestamp": _timestamp(self.wall),
            "elapsed_seconds": round(self.elapsed_seconds, 3),
            "ended_at": None if self.ended_at is None else _timestamp(self.ended_at),
            "duration_seconds": (
                None
                if self.duration_seconds is None
                else round(self.duration_seconds, 3)
            ),
            "input": {"device": "mouse", "name": self.button},
            "position": {"start": self.start.to_dict(), "end": _optional(self.end)},
            "screenshot": {
                "start": self.screenshot_start,
                "end": self.screenshot_end,
            },
            "window": {
                "start": _optional(self.window_start),
                "end": _optional(self.window_end),
            },
        }
        if self.interrupted:
            data["interrupted"] = True
        return data


Step = KeyStep | MouseClickStep | DragStep
