"""
Red border around the monitor being captured, shown while recording.

Four thin frameless always-on-top windows (one per edge) are used because that
works on every OS Tk supports. On Windows they are also click-through, never take
focus and are excluded from screen captures, so they neither disturb the process
being recorded nor show up in the screenshots.
"""

import ctypes
import sys
from typing import Protocol

BORDER_COLOR = "#ff0000"
BORDER_THICKNESS_PX = 4

_GWL_EXSTYLE = -20
_WS_EX_TRANSPARENT = 0x20
_WS_EX_TOOLWINDOW = 0x80
_WS_EX_NOACTIVATE = 0x08000000
_WDA_EXCLUDEFROMCAPTURE = 0x11


class Overlay(Protocol):
    def set_visible(self, visible: bool) -> None: ...

    def pump(self) -> None: ...

    def close(self) -> None: ...


class NullOverlay:
    """Used when the border is disabled or Tk is unavailable."""

    def set_visible(self, visible: bool) -> None:
        pass

    def pump(self) -> None:
        pass

    def close(self) -> None:
        pass


def edge_rects(
    left: int, top: int, width: int, height: int, thickness: int
) -> list[tuple[int, int, int, int]]:
    """(x, y, width, height) of the top, bottom, left and right edge strips."""
    return [
        (left, top, width, thickness),
        (left, top + height - thickness, width, thickness),
        (left, top, thickness, height),
        (left + width - thickness, top, thickness, height),
    ]


def _configure_windows_window(hwnd: int, exclude_from_capture: bool) -> None:
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongW.restype = ctypes.c_long
    user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
    user32.SetWindowDisplayAffinity.argtypes = [wintypes.HWND, wintypes.DWORD]

    style = user32.GetWindowLongW(hwnd, _GWL_EXSTYLE)
    style |= _WS_EX_TRANSPARENT | _WS_EX_TOOLWINDOW | _WS_EX_NOACTIVATE
    user32.SetWindowLongW(hwnd, _GWL_EXSTYLE, style)
    if exclude_from_capture:
        user32.SetWindowDisplayAffinity(hwnd, _WDA_EXCLUDEFROMCAPTURE)


class BorderOverlay:
    """Must be created and used from the main thread (Tk requirement)."""

    def __init__(
        self,
        left: int,
        top: int,
        width: int,
        height: int,
        thickness: int = BORDER_THICKNESS_PX,
        color: str = BORDER_COLOR,
        exclude_from_capture: bool = True,
    ) -> None:
        import tkinter

        self._root = tkinter.Tk()
        self._root.withdraw()
        self._edges = []
        for x, y, w, h in edge_rects(left, top, width, height, thickness):
            edge = tkinter.Toplevel(self._root, background=color)
            edge.overrideredirect(True)
            edge.geometry(f"{w}x{h}+{x}+{y}")
            if sys.platform == "win32":
                edge.update_idletasks()
                hwnd = (
                    ctypes.windll.user32.GetParent(edge.winfo_id()) or edge.winfo_id()
                )
                _configure_windows_window(hwnd, exclude_from_capture)
            edge.withdraw()
            self._edges.append(edge)
        self._visible = False

    def set_visible(self, visible: bool) -> None:
        if visible == self._visible:
            return
        self._visible = visible
        for edge in self._edges:
            if visible:
                edge.deiconify()
                edge.attributes("-topmost", True)
            else:
                edge.withdraw()

    def pump(self) -> None:
        self._root.update()

    def close(self) -> None:
        self._root.destroy()


def create_overlay(
    left: int, top: int, width: int, height: int, enabled: bool = True
) -> Overlay:
    """Returns the border overlay, or a no-op one if disabled or Tk is missing."""
    if not enabled:
        return NullOverlay()
    try:
        return BorderOverlay(left, top, width, height)
    except (
        Exception
    ) as error:  # ImportError without python3-tk, TclError without a display
        print(f"Capture border disabled: {error}")
        return NullOverlay()
