"""
pynput wrapper. Callbacks only stamp the event and hand it over; all slow work
(screenshots, window lookups, disk) happens in the recorder's worker thread.
"""

import time
from collections.abc import Callable
from datetime import datetime

from pynput import keyboard, mouse

from models import KeyEvent, MouseButtonEvent, MouseMoveEvent, Point, RawEvent

_KNOWN_BUTTONS = {"left", "middle", "right"}


def describe_key(key: keyboard.Key | keyboard.KeyCode | None) -> tuple[str, str | None]:
    """Returns the (name, char) pair stored for a key."""
    if isinstance(key, keyboard.Key):
        return key.name, None
    if key is None:
        return "unknown", None
    char = key.char
    if char is not None and len(char) == 1 and char.isprintable():
        return char.lower(), char
    # Control characters (e.g. ctrl+c) and dead keys: fall back to the virtual key code
    vk = key.vk
    if vk is not None and (0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A):
        return chr(vk).lower(), None
    return (f"vk_{vk}" if vk is not None else "unknown"), None


class InputListener:
    """Global keyboard and mouse listener with a toggle hotkey.

    The key that completes the hotkey is not forwarded, so it never reaches the
    recording. Mouse moves are only forwarded while a button is held, since
    they are only needed to detect drags.
    """

    def __init__(
        self,
        sink: Callable[[RawEvent], None],
        on_toggle: Callable[[], None],
        hotkey: str,
    ) -> None:
        self._sink = sink
        self._on_toggle = on_toggle
        self._hotkey = keyboard.HotKey(keyboard.HotKey.parse(hotkey), self._toggle)
        self._triggered = False
        self._suppressed: set[object] = set()
        self._buttons_down = 0
        self._keyboard = keyboard.Listener(
            on_press=self._on_press, on_release=self._on_release
        )
        self._mouse = mouse.Listener(on_move=self._on_move, on_click=self._on_click)

    def start(self) -> None:
        self._keyboard.start()
        self._mouse.start()

    def stop(self) -> None:
        self._keyboard.stop()
        self._mouse.stop()

    def _toggle(self) -> None:
        self._triggered = True
        self._on_toggle()

    @staticmethod
    def _now() -> tuple[datetime, float]:
        return datetime.now().astimezone(), time.monotonic()

    def _on_press(self, key: keyboard.Key | keyboard.KeyCode | None) -> None:
        wall, mono = self._now()
        self._triggered = False
        if key is not None:
            self._hotkey.press(self._keyboard.canonical(key))
        if self._triggered:
            self._suppressed.add(key)
            return
        name, char = describe_key(key)
        self._sink(KeyEvent(True, name, char, wall, mono))

    def _on_release(self, key: keyboard.Key | keyboard.KeyCode | None) -> None:
        wall, mono = self._now()
        if key is not None:
            self._hotkey.release(self._keyboard.canonical(key))
        if key in self._suppressed:
            self._suppressed.discard(key)
            return
        name, char = describe_key(key)
        self._sink(KeyEvent(False, name, char, wall, mono))

    def _on_click(self, x: int, y: int, button: mouse.Button, pressed: bool) -> None:
        wall, mono = self._now()
        self._buttons_down = max(0, self._buttons_down + (1 if pressed else -1))
        name = button.name if button.name in _KNOWN_BUTTONS else "unknown"
        self._sink(MouseButtonEvent(pressed, name, Point(int(x), int(y)), wall, mono))

    def _on_move(self, x: int, y: int) -> None:
        if self._buttons_down:
            wall, mono = self._now()
            self._sink(MouseMoveEvent(Point(int(x), int(y)), wall, mono))
