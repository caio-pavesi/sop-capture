"""
Active window lookup (title and process name) for Windows, macOS and Linux.

Every provider returns ``None`` when the information is unavailable instead of
raising, so a failing lookup never interrupts a recording.
"""

import ctypes
import subprocess
import sys
import time
from pathlib import Path
from typing import Protocol

from models import WindowInfo


class WindowProvider(Protocol):
    def get(self, max_age: float = 0.0) -> WindowInfo | None: ...


def _windows_active_window() -> WindowInfo | None:
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowThreadProcessId.argtypes = [
        wintypes.HWND,
        ctypes.POINTER(wintypes.DWORD),
    ]
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.LPWSTR,
        ctypes.POINTER(wintypes.DWORD),
    ]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return None

    length = user32.GetWindowTextLengthW(hwnd)
    buffer = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buffer, length + 1)
    title = buffer.value

    process = None
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    handle = kernel32.OpenProcess(0x1000, False, pid.value)  # QUERY_LIMITED_INFORMATION
    if handle:
        try:
            size = wintypes.DWORD(1024)
            path = ctypes.create_unicode_buffer(size.value)
            if kernel32.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size)):
                process = Path(path.value).name
        finally:
            kernel32.CloseHandle(handle)

    return WindowInfo(title=title or None, process=process)


def _run(command: list[str]) -> str | None:
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=2, check=True
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() or None


def _macos_active_window() -> WindowInfo | None:
    process = _run(
        [
            "osascript",
            "-e",
            'tell application "System Events" to get name of first '
            "application process whose frontmost is true",
        ]
    )
    if process is None:
        return None
    title = _run(
        [
            "osascript",
            "-e",
            'tell application "System Events" to get name of front window of '
            "(first application process whose frontmost is true)",
        ]
    )
    return WindowInfo(title=title, process=process)


def _linux_active_window() -> WindowInfo | None:
    title = _run(["xdotool", "getactivewindow", "getwindowname"])
    pid = _run(["xdotool", "getactivewindow", "getwindowpid"])
    process = None
    if pid is not None:
        try:
            process = Path(f"/proc/{pid}/comm").read_text().strip() or None
        except OSError:
            process = None
    if title is None and process is None:
        return None
    return WindowInfo(title=title, process=process)


def _platform_lookup():
    if sys.platform == "win32":
        return _windows_active_window
    if sys.platform == "darwin":
        return _macos_active_window
    return _linux_active_window


class ActiveWindowProvider:
    """Looks up the active window, optionally reusing a recent result.

    Key events use a short ``max_age`` so slow lookups (osascript, xdotool)
    do not delay the worker for every keystroke.
    """

    def __init__(self) -> None:
        self._lookup = _platform_lookup()
        self._cached: WindowInfo | None = None
        self._cached_at = float("-inf")

    def get(self, max_age: float = 0.0) -> WindowInfo | None:
        now = time.monotonic()
        if max_age > 0 and now - self._cached_at <= max_age:
            return self._cached
        try:
            self._cached = self._lookup()
        except Exception:
            self._cached = None
        self._cached_at = time.monotonic()
        return self._cached
