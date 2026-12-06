"""
Screenshot backend. Captures one monitor (the primary one by default) with mss.
"""

import threading
from pathlib import Path
from typing import Protocol

import mss
from PIL import Image as PILImage
from PIL import ImageDraw

from models import Image, Point


class Screenshotter(Protocol):
    def monitors(self) -> list[dict[str, int | bool]]: ...

    def capture(self) -> Image: ...

    def save(self, image: Image, path: Path, marker: Point | None = None) -> None:
        """Saves the image as PNG, circling ``marker`` (absolute screen position)."""
        ...


class MssScreenshotter:
    """mss handles are bound to the thread that created them, so keep one per thread."""

    def __init__(
        self,
        monitor_index: int = 1,
        marker_radius_px: int = 30,
        marker_width_px: int = 6,
    ) -> None:
        self._monitor_index = monitor_index
        self._marker_radius = marker_radius_px
        self._marker_width = marker_width_px
        self._local = threading.local()

    @property
    def monitor_index(self) -> int:
        return self._monitor_index

    def _sct(self) -> mss.base.MSSBase:
        sct = getattr(self._local, "sct", None)
        if sct is None:
            sct = mss.MSS()
            self._local.sct = sct
        return sct

    def monitors(self) -> list[dict[str, int | bool]]:
        # sct.monitors[0] is the virtual desktop; real monitors start at 1, primary first
        return [
            {
                "index": index,
                "left": monitor["left"],
                "top": monitor["top"],
                "width": monitor["width"],
                "height": monitor["height"],
                "primary": index == 1,
            }
            for index, monitor in enumerate(self._sct().monitors[1:], start=1)
        ]

    def capture(self) -> Image:
        sct = self._sct()
        shot = sct.grab(sct.monitors[self._monitor_index])
        return Image(width=shot.width, height=shot.height, rgb=bytes(shot.rgb))

    def save(self, image: Image, path: Path, marker: Point | None = None) -> None:
        picture = PILImage.frombytes("RGB", (image.width, image.height), image.rgb)
        if marker is not None:
            self._draw_marker(picture, marker)
        picture.save(path, format="PNG")

    def _draw_marker(self, picture: PILImage.Image, marker: Point) -> None:
        monitor = self._sct().monitors[self._monitor_index]
        # Image pixels can differ from screen coordinates (e.g. macOS Retina)
        scale = picture.width / monitor["width"]
        x = (marker.x - monitor["left"]) * scale
        y = (marker.y - monitor["top"]) * scale
        radius = self._marker_radius * scale
        ImageDraw.Draw(picture).ellipse(
            (x - radius, y - radius, x + radius, y + radius),
            outline=(255, 0, 0),
            width=max(1, round(self._marker_width * scale)),
        )
