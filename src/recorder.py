"""
Recorder: turns raw input events into steps and writes the session.

The OS hook threads only call ``submit``; a single worker thread consumes the
queue, so events are processed in order and slow work never blocks the hooks.
"""

import logging
import queue
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from environment import collect_environment
from gesture import Click, Drag, GestureDetector
from models import (
    DragStep,
    Image,
    KeyEvent,
    KeyStep,
    MouseButtonEvent,
    MouseClickStep,
    MouseMoveEvent,
    RawEvent,
    WindowInfo,
)
from screenshots import Screenshotter
from storage import SessionWriter
from window_info import WindowProvider

log = logging.getLogger(__name__)

# Key lookups may reuse a window result this recent (seconds)
KEY_WINDOW_MAX_AGE = 0.5


@dataclass(frozen=True)
class _Start:
    wall: datetime
    mono: float


@dataclass(frozen=True)
class _Stop:
    reason: str
    wall: datetime
    mono: float


@dataclass(frozen=True)
class _Shutdown:
    pass


@dataclass
class _Press:
    event: MouseButtonEvent
    image: Image
    window: WindowInfo | None


@dataclass
class _Session:
    writer: SessionWriter
    start_wall: datetime
    start_mono: float
    step: int = 0
    keys_down: set[str] = field(default_factory=set)
    presses: dict[str, _Press] = field(default_factory=dict)

    def next_step(self) -> int:
        self.step += 1
        return self.step


def hotkey_key_names(hotkey: str) -> set[str]:
    """Key names making up a hotkey spec such as ``<ctrl>+<shift>+<f9>``."""
    return {part.strip("<>").lower() for part in hotkey.split("+")}


class Recorder:
    def __init__(
        self,
        *,
        output_dir: Path,
        screenshotter: Screenshotter,
        window_provider: WindowProvider,
        monitor_index: int,
        drag_threshold_px: int,
        toggle_hotkey: str,
        app_version: str,
        schema_version: int,
        dpi_aware: bool = True,
        flush_interval: float = 2.0,
        notify: Callable[[str], None] = lambda message: None,
    ) -> None:
        self._output_dir = output_dir
        self._screenshotter = screenshotter
        self._windows = window_provider
        self._monitor_index = monitor_index
        self._drag_threshold = drag_threshold_px
        self._hotkey = toggle_hotkey
        self._hotkey_names = hotkey_key_names(toggle_hotkey)
        self._app_version = app_version
        self._schema_version = schema_version
        self._dpi_aware = dpi_aware
        self._flush_interval = flush_interval
        self._notify = notify

        self._queue: queue.Queue[RawEvent | _Start | _Stop | _Shutdown] = queue.Queue()
        self._recording = False
        self._lock = threading.Lock()
        self._gestures = GestureDetector(drag_threshold_px)
        self._session: _Session | None = None
        self._worker = threading.Thread(target=self._run, name="recorder", daemon=True)
        self._worker.start()

    @property
    def recording(self) -> bool:
        return self._recording

    # --- Public API (called from any thread) ---

    def submit(self, event: RawEvent) -> None:
        if self._recording:
            self._queue.put(event)

    def start_session(self) -> bool:
        with self._lock:
            if self._recording:
                return False
            self._recording = True
        self._queue.put(_Start(datetime.now().astimezone(), time.monotonic()))
        return True

    def stop_session(self, reason: str) -> bool:
        with self._lock:
            if not self._recording:
                return False
            self._recording = False
        self._queue.put(_Stop(reason, datetime.now().astimezone(), time.monotonic()))
        return True

    def toggle(self) -> None:
        if not self.start_session():
            self.stop_session("hotkey")

    def shutdown(self, reason: str = "keyboard_interrupt") -> None:
        """Stops any active session, waits for pending work and ends the worker."""
        self.stop_session(reason)
        self._queue.put(_Shutdown())
        self._worker.join()

    # --- Worker thread ---

    def _run(self) -> None:
        while True:
            try:
                item = self._queue.get(timeout=self._flush_interval)
            except queue.Empty:
                self._flush_if_due()
                continue
            if isinstance(item, _Shutdown):
                return
            try:
                self._dispatch(item)
            except Exception:
                log.exception("Failed to process %s", type(item).__name__)
            self._flush_if_due()

    def _flush_if_due(self) -> None:
        if self._session is not None:
            try:
                self._session.writer.flush_if_due(self._flush_interval)
            except OSError:
                log.exception("Failed to write events.json")

    def _dispatch(self, item: RawEvent | _Start | _Stop) -> None:
        if isinstance(item, _Start):
            self._begin(item)
        elif isinstance(item, _Stop):
            self._finish(item)
        elif self._session is None or item.mono < self._session.start_mono:
            return
        elif isinstance(item, KeyEvent):
            self._on_key(self._session, item)
        elif isinstance(item, MouseMoveEvent):
            self._gestures.on_move(item.position)
        elif item.pressed:
            self._on_press(self._session, item)
        else:
            self._on_release(self._session, item)

    def _begin(self, start: _Start) -> None:
        try:
            environment = collect_environment(
                self._screenshotter, self._monitor_index, self._dpi_aware
            )
            writer = SessionWriter.create(
                self._output_dir,
                start.wall,
                {
                    "schema_version": self._schema_version,
                    "app_version": self._app_version,
                    "environment": environment,
                    "capture_settings": self._capture_settings(),
                },
            )
        except Exception:
            self._recording = False
            self._notify("Could not start the session; see the log for details.")
            raise
        self._gestures = GestureDetector(self._drag_threshold)
        self._session = _Session(writer, start.wall, start.mono)
        self._notify(f"Recording started: {writer.folder}")

    def _capture_settings(self) -> dict[str, Any]:
        return {
            "toggle_hotkey": self._hotkey,
            "drag_threshold_px": self._drag_threshold,
            "screenshot_on": ["click", "drag_start", "drag_end"],
            "screenshot_format": "png",
        }

    def _finish(self, stop: _Stop) -> None:
        session = self._session
        if session is None:
            return
        try:
            self._save_interrupted_drags(session)
            if stop.reason == "hotkey":
                self._drop_trailing_hotkey_keys(session)
        finally:
            self._session = None
            session.writer.close(stop.wall, stop.mono - session.start_mono, stop.reason)
        self._notify(
            f"Recording stopped ({stop.reason}): {len(session.writer.steps)} steps "
            f"saved to {session.writer.folder}"
        )

    def _drop_trailing_hotkey_keys(self, session: _Session) -> None:
        """Removes the modifier presses that were part of the stop hotkey."""
        steps = session.writer.steps
        while steps and steps[-1]["type"] == "key_down":
            name = steps[-1]["input"]["name"]
            if name.split("_")[0] not in self._hotkey_names:
                break
            session.writer.pop_step()

    # --- Input handling ---

    def _elapsed(self, session: _Session, mono: float) -> float:
        return mono - session.start_mono

    def _on_key(self, session: _Session, event: KeyEvent) -> None:
        keys_down = session.keys_down
        if event.pressed:
            if event.name in keys_down:  # OS auto-repeat
                return
            keys_down.add(event.name)
        else:
            # Release of a key pressed before the session started (e.g. the hotkey)
            if event.name not in keys_down:
                return
            keys_down.discard(event.name)
        session.writer.add_step(
            KeyStep(
                step=session.next_step(),
                pressed=event.pressed,
                name=event.name,
                char=event.char,
                wall=event.wall,
                elapsed_seconds=self._elapsed(session, event.mono),
                window=self._windows.get(max_age=KEY_WINDOW_MAX_AGE),
            )
        )

    def _on_press(self, session: _Session, event: MouseButtonEvent) -> None:
        self._gestures.on_press(event.button, event.position)
        session.presses[event.button] = _Press(
            event, self._screenshotter.capture(), self._windows.get()
        )

    def _on_release(self, session: _Session, event: MouseButtonEvent) -> None:
        press = session.presses.pop(event.button, None)
        result = self._gestures.on_release(event.button, event.position)
        if press is None or result is None:
            return
        if isinstance(result, Click):
            self._save_click(session, press, result)
        else:
            self._save_drag(session, press, result, event)

    def _save_click(self, session: _Session, press: _Press, click: Click) -> None:
        writer = session.writer
        step = session.next_step()
        name = f"{step:04d}_click.png"
        self._screenshotter.save(
            press.image, writer.screenshot_path(name), click.position
        )
        writer.add_step(
            MouseClickStep(
                step=step,
                button=click.button,
                wall=press.event.wall,
                elapsed_seconds=self._elapsed(session, press.event.mono),
                position=click.position,
                screenshot=writer.screenshot_ref(name),
                window=press.window,
            )
        )

    def _save_drag(
        self,
        session: _Session,
        press: _Press,
        drag: Drag,
        release: MouseButtonEvent,
    ) -> None:
        writer = session.writer
        step = session.next_step()
        start_name = f"{step:04d}_drag_start.png"
        end_name = f"{step:04d}_drag_end.png"
        self._screenshotter.save(
            press.image, writer.screenshot_path(start_name), drag.start
        )
        self._screenshotter.save(
            self._screenshotter.capture(), writer.screenshot_path(end_name), drag.end
        )
        writer.add_step(
            DragStep(
                step=step,
                button=drag.button,
                wall=press.event.wall,
                elapsed_seconds=self._elapsed(session, press.event.mono),
                ended_at=release.wall,
                duration_seconds=release.mono - press.event.mono,
                start=drag.start,
                end=drag.end,
                screenshot_start=writer.screenshot_ref(start_name),
                screenshot_end=writer.screenshot_ref(end_name),
                window_start=press.window,
                window_end=self._windows.get(),
            )
        )

    def _save_interrupted_drags(self, session: _Session) -> None:
        writer = session.writer
        for drag in self._gestures.interrupt():
            press = session.presses.get(drag.button)
            if press is None:
                continue
            step = session.next_step()
            name = f"{step:04d}_drag_start.png"
            self._screenshotter.save(
                press.image, writer.screenshot_path(name), drag.start
            )
            writer.add_step(
                DragStep(
                    step=step,
                    button=drag.button,
                    wall=press.event.wall,
                    elapsed_seconds=self._elapsed(session, press.event.mono),
                    ended_at=None,
                    duration_seconds=None,
                    start=drag.start,
                    end=None,
                    screenshot_start=writer.screenshot_ref(name),
                    screenshot_end=None,
                    window_start=press.window,
                    window_end=None,
                    interrupted=True,
                )
            )
        session.presses.clear()
