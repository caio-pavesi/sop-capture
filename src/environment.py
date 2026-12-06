"""
Environment information stored at the top of ``events.json``.
"""

import ctypes
import platform
import sys
from typing import Any

from screenshots import Screenshotter


def ensure_dpi_aware() -> bool:
    """Makes the process DPI aware so mouse coordinates match screenshot pixels.

    Must run before any listener or screenshot backend is created.
    """
    if sys.platform != "win32":
        return True
    try:
        # 2 = PROCESS_PER_MONITOR_DPI_AWARE
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return True
    except (OSError, AttributeError):
        # Already set (access denied) or the call is unsupported; try the legacy API
        pass
    try:
        return bool(ctypes.windll.user32.SetProcessDPIAware())
    except (AttributeError, OSError):
        return False


def _scale_factor(screenshotter: Screenshotter, monitor_width: int) -> float:
    if sys.platform == "win32":
        try:
            return round(ctypes.windll.user32.GetDpiForSystem() / 96, 2)
        except (AttributeError, OSError):
            pass
    # macOS reports logical sizes while images are in physical pixels
    return round(screenshotter.capture().width / monitor_width, 2)


def collect_environment(
    screenshotter: Screenshotter, monitor_index: int, dpi_aware: bool
) -> dict[str, Any]:
    monitors = screenshotter.monitors()
    capture_monitor = next((m for m in monitors if m["index"] == monitor_index), None)
    if capture_monitor is None:
        raise ValueError(
            f"Monitor {monitor_index} not found; {len(monitors)} monitor(s) detected."
        )
    return {
        "os": {
            "name": platform.system(),
            "version": f"{platform.release()} {platform.version()}",
            "machine": platform.machine(),
        },
        "python_version": platform.python_version(),
        "dpi_aware": dpi_aware,
        "capture_monitor": {
            "index": capture_monitor["index"],
            "left": capture_monitor["left"],
            "top": capture_monitor["top"],
            "width": capture_monitor["width"],
            "height": capture_monitor["height"],
            "scale_factor": _scale_factor(screenshotter, int(capture_monitor["width"])),
        },
        "monitors": monitors,
    }
