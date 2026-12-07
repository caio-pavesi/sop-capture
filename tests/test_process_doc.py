from pathlib import Path
from typing import Any

import settings
from process_doc import format_elapsed, render_session, update_process_doc

WINDOW = {"title": "Book1 - Excel", "process": "EXCEL.EXE"}
STAMP = "2026-12-07T15:37:42.000-05:00"


def make_document(steps: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "session": {
            "id": "20261207-153742",
            "started_at": STAMP,
            "ended_at": None,
            "duration_seconds": None,
            "app_version": "test",
            "stop_reason": None,
        },
        "environment": {
            "os": {"name": "Windows", "version": "11 10.0", "machine": "AMD64"},
            "python_version": "3.14.7",
            "dpi_aware": True,
            "capture_monitor": {
                "index": 1,
                "left": 0,
                "top": 0,
                "width": 1920,
                "height": 1200,
                "scale_factor": 1.25,
            },
            "monitors": [],
        },
        "capture_settings": {},
        "steps": steps,
    }


def click() -> dict[str, Any]:
    return {
        "step": 1,
        "type": "mouse_click",
        "timestamp": STAMP,
        "elapsed_seconds": 2.265,
        "input": {"device": "mouse", "name": "left"},
        "position": {"x": 640, "y": 412},
        "screenshot": "screenshots/0001_click.png",
        "window": WINDOW,
    }


def key(step: int, pressed: bool) -> dict[str, Any]:
    return {
        "step": step,
        "type": "key_down" if pressed else "key_up",
        "timestamp": STAMP,
        "elapsed_seconds": 3.9,
        "input": {"device": "keyboard", "name": "h", "char": "h"},
        "window": None,
    }


def drag(step: int, interrupted: bool = False) -> dict[str, Any]:
    data = {
        "step": step,
        "type": "drag",
        "timestamp": STAMP,
        "elapsed_seconds": 8.1,
        "ended_at": None if interrupted else STAMP,
        "duration_seconds": None if interrupted else 0.7,
        "input": {"device": "mouse", "name": "left"},
        "position": {
            "start": {"x": 300, "y": 500},
            "end": None if interrupted else {"x": 780, "y": 520},
        },
        "screenshot": {
            "start": f"screenshots/{step:04d}_drag_start.png",
            "end": None if interrupted else f"screenshots/{step:04d}_drag_end.png",
        },
        "window": {"start": WINDOW, "end": None if interrupted else WINDOW},
    }
    if interrupted:
        data["interrupted"] = True
    return data


def test_format_elapsed() -> None:
    assert format_elapsed(2.265) == "00:02.3"
    assert format_elapsed(75.7) == "01:15.7"
    assert format_elapsed(59.96) == "01:00.0"


def test_renders_every_step_type_from_the_templates(tmp_path: Path) -> None:
    document = make_document(
        [click(), key(2, True), key(3, False), drag(4), drag(5, interrupted=True)]
    )

    update_process_doc(tmp_path, document)
    text = (tmp_path / "process.md").read_text(encoding="utf-8")

    assert text.startswith("# Process: 20261207-153742")
    assert "## Goal" in text
    assert (
        "- **Session:** 20261207-153742 · 2026-12-07 15:37 · in progress · 5 steps"
        in text
    )
    assert "scale 1.25" in text
    assert "- **Applications:** EXCEL.EXE\n" in text
    assert "- **Action:** Left click" in text
    assert "- **Position:** 640, 412" in text
    assert "![Step 1](screenshots/0001_click.png)" in text
    # Consecutive key entries form one Markdown list
    assert (
        "- **Step 2** · Key down `h` · unknown · 00:03.9\n"
        "- **Step 3** · Key up `h` · unknown · 00:03.9"
    ) in text
    assert "- **From:** 300, 500 → **To:** 780, 520" in text
    assert "![Step 4 end](screenshots/0004_drag_end.png)" in text
    assert "- **Action:** Left drag (interrupted)" in text
    assert "→ **To:** interrupted, interrupted" in text
    assert (
        "| ![Step 5 start](screenshots/0005_drag_start.png) | _interrupted_ |" in text
    )
    assert "{{" not in text


def test_user_text_is_kept_and_generated_blocks_are_refreshed(tmp_path: Path) -> None:
    update_process_doc(tmp_path, make_document([click()]))
    path = tmp_path / "process.md"
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "<!-- What is this process meant to accomplish? -->", "Send the report."
        ),
        encoding="utf-8",
    )

    update_process_doc(tmp_path, make_document([click(), key(2, True)]))
    text = path.read_text(encoding="utf-8")

    assert "Send the report." in text
    assert text.count("<!-- sop-capture:steps:start -->") == 1
    assert text.count("### Step 1") == 1
    assert "Key down `h`" in text
    assert "2 steps" in text


def test_render_session_rebuilds_from_events_json(tmp_path: Path) -> None:
    import json

    (tmp_path / "events.json").write_text(
        json.dumps(make_document([click()])), encoding="utf-8"
    )

    render_session(tmp_path)

    assert "![Step 1](screenshots/0001_click.png)" in (
        tmp_path / "process.md"
    ).read_text(encoding="utf-8")


def test_templates_exist() -> None:
    for name in (
        "process.md",
        "process.summary.md",
        "process.step.click.md",
        "process.step.drag.md",
        "process.step.key.md",
    ):
        assert (settings.TEMPLATES_DIR / name).is_file()
