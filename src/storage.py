"""
Session folder layout and ``events.json`` persistence::

    <output_dir>/<session_id>/
        events.json
        screenshots/
"""

import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from models import Step

PROCESS_FILE = "process.md"
# Free-text context written by the user; not read by the application
PROCESS_TEMPLATE = """# Process

## Goal

<!-- What is this process meant to accomplish? -->

## Starting conditions / prerequisites

<!-- Applications, accounts, files and state needed before starting -->

## Success criteria

<!-- How do you know the process finished correctly? -->

## Notes

<!-- Anything else: caveats, steps to ignore, variations -->
"""


class SessionWriter:
    def __init__(self, folder: Path, document: dict[str, Any]) -> None:
        self.folder = folder
        self.screenshots_dir = folder / "screenshots"
        self._document = document
        self._dirty = True
        self._last_flush = float("-inf")

    @classmethod
    def create(
        cls,
        output_dir: Path,
        started_at: datetime,
        header: dict[str, Any],
    ) -> "SessionWriter":
        """Creates a new session folder and writes the initial events.json.

        ``header`` holds the ``environment`` and ``capture_settings`` blocks plus
        ``schema_version`` and ``app_version``.
        """
        session_id = started_at.strftime("%Y%m%d-%H%M%S")
        folder = output_dir / session_id
        suffix = 1
        while True:
            try:
                folder.mkdir(parents=True)
                break
            except FileExistsError:
                suffix += 1
                session_id = f"{started_at.strftime('%Y%m%d-%H%M%S')}-{suffix}"
                folder = output_dir / session_id
        (folder / "screenshots").mkdir()

        document = {
            "schema_version": header["schema_version"],
            "session": {
                "id": session_id,
                "started_at": started_at.isoformat(timespec="milliseconds"),
                "ended_at": None,
                "duration_seconds": None,
                "app_version": header["app_version"],
                "stop_reason": None,
            },
            "environment": header["environment"],
            "capture_settings": header["capture_settings"],
            "steps": [],
        }
        writer = cls(folder, document)
        (folder / PROCESS_FILE).write_text(PROCESS_TEMPLATE, encoding="utf-8")
        writer.flush()
        return writer

    @property
    def session_id(self) -> str:
        return self._document["session"]["id"]

    @property
    def steps(self) -> list[dict[str, Any]]:
        return self._document["steps"]

    def add_step(self, step: Step) -> None:
        self.steps.append(step.to_dict())
        self._dirty = True

    def pop_step(self) -> dict[str, Any]:
        self._dirty = True
        return self.steps.pop()

    def screenshot_ref(self, name: str) -> str:
        """Path stored in the JSON, relative to the session folder."""
        return f"screenshots/{name}"

    def screenshot_path(self, name: str) -> Path:
        return self.screenshots_dir / name

    def flush_if_due(self, interval: float) -> None:
        if self._dirty and time.monotonic() - self._last_flush >= interval:
            self.flush()

    def flush(self) -> None:
        """Atomically rewrites events.json so a crash never leaves a partial file."""
        target = self.folder / "events.json"
        temp = self.folder / "events.json.tmp"
        temp.write_text(
            json.dumps(self._document, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        os.replace(temp, target)
        self._dirty = False
        self._last_flush = time.monotonic()

    def close(
        self, ended_at: datetime, duration_seconds: float, stop_reason: str
    ) -> None:
        session = self._document["session"]
        session["ended_at"] = ended_at.isoformat(timespec="milliseconds")
        session["duration_seconds"] = round(duration_seconds, 3)
        session["stop_reason"] = stop_reason
        self.flush()
