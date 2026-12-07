"""
Renders ``process.md`` in a session folder from ``events.json`` data and the
files in ``templates/``.

Text outside the ``sop-capture:*`` marker blocks belongs to the user and is
never modified; only the summary and steps blocks are regenerated.
"""

import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import settings

PROCESS_FILE = "process.md"
UNKNOWN = "unknown"
_PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")


def _fill(template: str, values: dict[str, Any]) -> str:
    """Single-pass substitution, so substituted text is never re-expanded."""
    return _PLACEHOLDER.sub(lambda m: str(values.get(m.group(1), m.group(0))), template)


def _load(templates_dir: Path, name: str) -> str:
    return (templates_dir / name).read_text(encoding="utf-8")


def format_elapsed(seconds: float) -> str:
    minutes, rest = divmod(round(seconds, 1), 60)
    return f"{int(minutes):02d}:{rest:04.1f}"


def _window(window: dict[str, Any] | None) -> tuple[str, str]:
    """(process, title) with a fallback for windows the OS could not report."""
    if window is None:
        return UNKNOWN, UNKNOWN
    return window["process"] or UNKNOWN, window["title"] or UNKNOWN


def _joined(start: str, end: str) -> str:
    return start if start == end else f"{start} → {end}"


def _step_values(step: dict[str, Any]) -> dict[str, Any]:
    values: dict[str, Any] = {
        "STEP": step["step"],
        "ELAPSED": format_elapsed(step["elapsed_seconds"]),
    }
    kind = step["type"]
    if kind in ("key_down", "key_up"):
        state = "down" if kind == "key_down" else "up"
        process, title = _window(step["window"])
        values.update(
            ACTION=f"Key {state} `{step['input']['name']}`",
            APPLICATION=process,
            WINDOW_TITLE=title,
        )
    elif kind == "mouse_click":
        process, title = _window(step["window"])
        values.update(
            ACTION=f"{step['input']['name'].capitalize()} click",
            POS_X=step["position"]["x"],
            POS_Y=step["position"]["y"],
            APPLICATION=process,
            WINDOW_TITLE=title,
            IMAGE_PATH=step["screenshot"],
        )
    else:
        start, end = step["position"]["start"], step["position"]["end"]
        start_process, start_title = _window(step["window"]["start"])
        # The end window is missing when the drag was interrupted
        end_window = step["window"]["end"] or step["window"]["start"]
        end_process, end_title = _window(end_window)
        action = f"{step['input']['name'].capitalize()} drag"
        values.update(
            ACTION=action + (" (interrupted)" if step.get("interrupted") else ""),
            START_X=start["x"],
            START_Y=start["y"],
            END_X="interrupted" if end is None else end["x"],
            END_Y="interrupted" if end is None else end["y"],
            APPLICATION=_joined(start_process, end_process),
            WINDOW_TITLE=_joined(start_title, end_title),
            IMAGE_START=step["screenshot"]["start"],
            IMAGE_END=step["screenshot"]["end"],
        )
    return values


def render_steps(document: dict[str, Any], templates_dir: Path) -> str:
    templates = {
        "key_down": _load(templates_dir, "process.step.key.md"),
        "mouse_click": _load(templates_dir, "process.step.click.md"),
        "drag": _load(templates_dir, "process.step.drag.md"),
    }
    templates["key_up"] = templates["key_down"]

    text = ""
    previous_compact = False
    for step in document["steps"]:
        template = templates[step["type"]]
        rendered = _fill(template, _step_values(step)).strip("\n")
        if step["type"] == "drag" and step["screenshot"]["end"] is None:
            # No end image for an interrupted drag
            rendered = re.sub(r"!\[[^\]]*\]\(None\)", "_interrupted_", rendered)
        compact = step["type"] in ("key_down", "key_up")
        if text:
            # Consecutive one-line key entries stay in the same Markdown list
            text += "\n" if compact and previous_compact else "\n\n"
        text += rendered
        previous_compact = compact
    return text


def render_summary(document: dict[str, Any], templates_dir: Path) -> str:
    session = document["session"]
    environment = document["environment"]
    monitor = environment["capture_monitor"]
    duration = session["duration_seconds"]

    applications: list[str] = []
    for step in document["steps"]:
        windows = step["window"]
        for window in windows.values() if step["type"] == "drag" else [windows]:
            process = _window(window)[0]
            if window is not None and process not in applications:
                applications.append(process)

    started = datetime.fromisoformat(session["started_at"])
    values = {
        "SESSION_ID": session["id"],
        "STARTED_AT": started.strftime("%Y-%m-%d %H:%M"),
        "DURATION": "in progress" if duration is None else f"{duration:.1f} s",
        "STEP_COUNT": len(document["steps"]),
        "OS": f"{environment['os']['name']} {environment['os']['version']}",
        "MONITOR_INDEX": monitor["index"],
        "MONITOR_WIDTH": monitor["width"],
        "MONITOR_HEIGHT": monitor["height"],
        "SCALE_FACTOR": monitor["scale_factor"],
        "APPLICATIONS": ", ".join(applications) or "none",
    }
    return _fill(_load(templates_dir, "process.summary.md"), values).strip("\n")


def _replace_block(text: str, name: str, content: str) -> str:
    pattern = re.compile(
        rf"(<!-- sop-capture:{name}:start -->).*?(<!-- sop-capture:{name}:end -->)",
        re.DOTALL,
    )
    # A function replacement avoids backslash handling of the generated content
    return pattern.sub(
        lambda m: (
            f"{m.group(1)}\n\n{content}\n\n{m.group(2)}"
            if content
            else f"{m.group(1)}\n{m.group(2)}"
        ),
        text,
    )


def update_process_doc(
    folder: Path,
    document: dict[str, Any],
    templates_dir: Path = settings.TEMPLATES_DIR,
) -> None:
    """Regenerates the marked blocks of ``process.md``, creating it if missing."""
    path = folder / PROCESS_FILE
    if path.exists():
        text = path.read_text(encoding="utf-8")
    else:
        text = _fill(
            _load(templates_dir, PROCESS_FILE),
            {"SESSION_ID": document["session"]["id"]},
        )
    text = _replace_block(text, "summary", render_summary(document, templates_dir))
    text = _replace_block(text, "steps", render_steps(document, templates_dir))

    temp = folder / f"{PROCESS_FILE}.tmp"
    temp.write_text(text, encoding="utf-8")
    os.replace(temp, path)


def render_session(folder: Path) -> None:
    """Rebuilds ``process.md`` of an existing session from its ``events.json``."""
    document = json.loads((folder / "events.json").read_text(encoding="utf-8"))
    update_process_doc(folder, document)
