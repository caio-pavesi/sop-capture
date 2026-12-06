import json
import time
from datetime import datetime
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

import settings
from models import (
    Image,
    KeyEvent,
    MouseButtonEvent,
    MouseMoveEvent,
    Point,
    WindowInfo,
)
from recorder import Recorder, hotkey_key_names

SCHEMA = json.loads(
    (settings.BASE_DIR / "schemas" / "events.schema.json").read_text(encoding="utf-8")
)
WINDOW = WindowInfo("Book1 - Excel", "EXCEL.EXE")


class FakeScreenshotter:
    def __init__(self) -> None:
        self.markers: list[Point | None] = []

    def monitors(self) -> list[dict[str, int | bool]]:
        return [
            {
                "index": 1,
                "left": 0,
                "top": 0,
                "width": 100,
                "height": 50,
                "primary": True,
            }
        ]

    def capture(self) -> Image:
        return Image(width=100, height=50, rgb=b"\x00" * 100 * 50 * 3)

    def save(self, image: Image, path: Path, marker: Point | None = None) -> None:
        path.write_bytes(b"png")
        self.markers.append(marker)


class FakeWindows:
    def get(self, max_age: float = 0.0) -> WindowInfo | None:
        return WINDOW


def make_recorder(
    output_dir: Path,
    hotkey: str = "<ctrl>+<shift>+<f9>",
    screenshotter: FakeScreenshotter | None = None,
) -> Recorder:
    return Recorder(
        output_dir=output_dir,
        screenshotter=screenshotter or FakeScreenshotter(),
        window_provider=FakeWindows(),
        monitor_index=1,
        drag_threshold_px=5,
        toggle_hotkey=hotkey,
        app_version="test",
        schema_version=1,
        flush_interval=0.05,
    )


def key(name: str, pressed: bool, char: str | None = None) -> KeyEvent:
    return KeyEvent(pressed, name, char, datetime.now().astimezone(), time.monotonic())


def button(pressed: bool, x: int, y: int, name: str = "left") -> MouseButtonEvent:
    return MouseButtonEvent(
        pressed, name, Point(x, y), datetime.now().astimezone(), time.monotonic()
    )


def move(x: int, y: int) -> MouseMoveEvent:
    return MouseMoveEvent(Point(x, y), datetime.now().astimezone(), time.monotonic())


def load_session(output_dir: Path) -> tuple[Path, dict]:
    (folder,) = list(output_dir.iterdir())
    document = json.loads((folder / "events.json").read_text(encoding="utf-8"))
    return folder, document


def test_records_clicks_drags_and_keys_following_the_schema(tmp_path: Path) -> None:
    screenshotter = FakeScreenshotter()
    recorder = make_recorder(tmp_path, screenshotter=screenshotter)
    assert recorder.start_session()

    recorder.submit(button(True, 10, 20))
    recorder.submit(button(False, 10, 20))
    recorder.submit(key("h", True, "h"))
    recorder.submit(key("h", True, "h"))  # OS auto-repeat is ignored
    recorder.submit(key("h", False, "h"))
    recorder.submit(button(True, 0, 0))
    recorder.submit(move(60, 0))
    recorder.submit(button(False, 60, 0))
    recorder.submit(button(True, 5, 5, "right"))
    recorder.submit(move(90, 5))  # still held when recording stops
    recorder.stop_session("keyboard_interrupt")
    recorder.shutdown()

    folder, document = load_session(tmp_path)
    Draft202012Validator(
        SCHEMA, format_checker=Draft202012Validator.FORMAT_CHECKER
    ).validate(document)

    assert [step["type"] for step in document["steps"]] == [
        "mouse_click",
        "key_down",
        "key_up",
        "drag",
        "drag",
    ]
    assert [step["step"] for step in document["steps"]] == [1, 2, 3, 4, 5]
    click, _, _, drag, interrupted = document["steps"]
    assert click["position"] == {"x": 10, "y": 20}
    assert click["screenshot"] == "screenshots/0001_click.png"
    assert drag["position"] == {"start": {"x": 0, "y": 0}, "end": {"x": 60, "y": 0}}
    assert interrupted["interrupted"] is True
    assert interrupted["position"]["end"] is None
    assert document["session"]["stop_reason"] == "keyboard_interrupt"
    assert "## Goal" in (folder / "process.md").read_text(encoding="utf-8")
    # Every screenshot is circled at the position of its mouse action
    assert screenshotter.markers == [
        Point(10, 20),
        Point(0, 0),
        Point(60, 0),
        Point(5, 5),
    ]
    assert document["session"]["ended_at"] is not None
    for name in [
        "0001_click.png",
        "0004_drag_start.png",
        "0004_drag_end.png",
        "0005_drag_start.png",
    ]:
        assert (folder / "screenshots" / name).exists()


def test_stop_hotkey_modifiers_are_removed_and_start_hotkey_releases_ignored(
    tmp_path: Path,
) -> None:
    recorder = make_recorder(tmp_path)
    recorder.start_session()

    # Releasing the keys of the start hotkey must not create key_up steps
    recorder.submit(key("shift", False))
    recorder.submit(key("ctrl_l", False))
    recorder.submit(key("a", True, "a"))
    recorder.submit(key("a", False, "a"))
    # A legitimate shift tap right before the hotkey is kept
    recorder.submit(key("shift", True))
    recorder.submit(key("shift", False))
    # Modifiers pressed as part of the stop hotkey
    recorder.submit(key("ctrl_l", True))
    recorder.submit(key("shift", True))
    recorder.toggle()
    recorder.shutdown()

    _, document = load_session(tmp_path)

    assert [step["input"]["name"] for step in document["steps"]] == [
        "a",
        "a",
        "shift",
        "shift",
    ]
    assert document["session"]["stop_reason"] == "hotkey"


def test_events_outside_a_session_are_ignored_and_sessions_get_unique_folders(
    tmp_path: Path,
) -> None:
    recorder = make_recorder(tmp_path)
    recorder.submit(key("a", True, "a"))  # not recording yet

    recorder.start_session()
    recorder.stop_session("hotkey")
    recorder.start_session()
    recorder.stop_session("hotkey")
    recorder.shutdown()

    folders = list(tmp_path.iterdir())
    assert len(folders) == 2
    for folder in folders:
        document = json.loads((folder / "events.json").read_text(encoding="utf-8"))
        assert document["steps"] == []


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        ("<ctrl>+<shift>+<f9>", {"ctrl", "shift", "f9"}),
        ("<alt>+x", {"alt", "x"}),
    ],
)
def test_hotkey_key_names(spec: str, expected: set[str]) -> None:
    assert hotkey_key_names(spec) == expected
