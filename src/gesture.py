"""
Click vs. drag detection.

A press followed by a release is a click, unless the pointer moved further than
the drag threshold while the button was held, in which case it is a drag.
"""

import math
from dataclasses import dataclass

from models import Point


@dataclass(frozen=True)
class Click:
    button: str
    position: Point


@dataclass(frozen=True)
class Drag:
    button: str
    start: Point
    end: Point | None  # None when the drag was interrupted before release


@dataclass
class _Press:
    origin: Point
    dragging: bool = False


class GestureDetector:
    def __init__(self, drag_threshold_px: int) -> None:
        self._threshold = drag_threshold_px
        self._presses: dict[str, _Press] = {}

    def is_dragging(self, button: str) -> bool:
        press = self._presses.get(button)
        return press is not None and press.dragging

    def on_press(self, button: str, position: Point) -> None:
        self._presses[button] = _Press(origin=position)

    def on_move(self, position: Point) -> None:
        for press in self._presses.values():
            if (
                not press.dragging
                and self._distance(press.origin, position) > self._threshold
            ):
                press.dragging = True

    def on_release(self, button: str, position: Point) -> Click | Drag | None:
        press = self._presses.pop(button, None)
        if press is None:
            return None
        if press.dragging or self._distance(press.origin, position) > self._threshold:
            return Drag(button, press.origin, position)
        return Click(button, press.origin)

    def interrupt(self) -> list[Drag]:
        """Drops pending presses, returning the ones that were already drags."""
        drags = [
            Drag(button, press.origin, None)
            for button, press in self._presses.items()
            if press.dragging
        ]
        self._presses.clear()
        return drags

    @staticmethod
    def _distance(a: Point, b: Point) -> float:
        return math.hypot(a.x - b.x, a.y - b.y)
