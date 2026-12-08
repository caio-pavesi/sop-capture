"""
Entry point: records keyboard and mouse activity plus screenshots into a session
folder (``events.json`` + ``screenshots/``). Press the toggle hotkey to start and
stop recording; press Ctrl+C in the terminal to quit.
"""

import argparse
import logging
import time
from collections.abc import Sequence
from pathlib import Path

import settings
from environment import ensure_dpi_aware
from input_listeners import InputListener
from overlay import create_overlay
from process_doc import render_session
from recorder import Recorder
from screenshots import MssScreenshotter
from window_info import ActiveWindowProvider


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="sop-capture",
        description="Record keyboard/mouse activity and screenshots of a process.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=settings.OUTPUT_DIR,
        help="Folder where session folders are created (default: %(default)s).",
    )
    parser.add_argument(
        "--hotkey",
        default=settings.TOGGLE_HOTKEY,
        help="Hotkey that starts/stops recording (default: %(default)s).",
    )
    parser.add_argument(
        "--wait",
        action="store_true",
        help="Do not record immediately; wait for the hotkey.",
    )
    parser.add_argument(
        "--monitor",
        type=int,
        default=settings.MONITOR_INDEX,
        help="Monitor to screenshot, 1 is the primary one (default: %(default)s).",
    )
    parser.add_argument(
        "--drag-threshold",
        type=int,
        default=settings.DRAG_THRESHOLD_PX,
        help="Pixels the pointer must move with a button held to count as a drag "
        "(default: %(default)s).",
    )
    parser.add_argument(
        "--no-border",
        action="store_true",
        help="Do not show the red border around the captured monitor.",
    )
    parser.add_argument(
        "--render",
        type=Path,
        metavar="SESSION_FOLDER",
        help="Rebuild process.md from the events.json of a session folder and exit.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    if args.render is not None:
        if not (args.render / "events.json").is_file():
            print(f"No events.json found in {args.render}")
            return 1
        render_session(args.render)
        print(f"Updated {args.render / 'process.md'}")
        return 0
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    dpi_aware = ensure_dpi_aware()
    screenshotter = MssScreenshotter(args.monitor)
    monitor = next(
        (m for m in screenshotter.monitors() if m["index"] == args.monitor), None
    )
    if monitor is None:
        print(f"Monitor {args.monitor} not found.")
        return 1
    recorder = Recorder(
        output_dir=args.output_dir,
        screenshotter=screenshotter,
        window_provider=ActiveWindowProvider(),
        monitor_index=args.monitor,
        drag_threshold_px=args.drag_threshold,
        toggle_hotkey=args.hotkey,
        app_version=settings.APP_VERSION,
        schema_version=settings.SCHEMA_VERSION,
        dpi_aware=dpi_aware,
        flush_interval=settings.FLUSH_INTERVAL_SECONDS,
        notify=print,
    )
    listener = InputListener(recorder.submit, recorder.toggle, args.hotkey)
    listener.start()

    print(f"Press {args.hotkey} to start/stop recording. Press Ctrl+C to quit.")
    if not args.wait:
        recorder.start_session()

    overlay = create_overlay(
        int(monitor["left"]),
        int(monitor["top"]),
        int(monitor["width"]),
        int(monitor["height"]),
        enabled=settings.SHOW_BORDER and not args.no_border,
    )
    try:
        # Tk needs the main thread, so the border is driven from this loop
        while True:
            overlay.set_visible(recorder.recording)
            overlay.pump()
            time.sleep(0.05)
    except KeyboardInterrupt:
        pass
    finally:
        overlay.close()
        listener.stop()
        recorder.shutdown("keyboard_interrupt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
