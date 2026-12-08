"""
Global settings for the project.

All global variables should be defined here, as well as environment
variables (in the .env file) should be imported and defined in this file.
"""

from pathlib import Path

from decouple import config

# Project directory
BASE_DIR = Path(__file__).parent.parent.resolve()

TEMPLATES_DIR = BASE_DIR / "templates"

APP_VERSION = "0.1.0"
SCHEMA_VERSION = 1

# Environment / .env variables
OUTPUT_DIR = Path(config("SOP_OUTPUT_DIR", default=str(BASE_DIR / "sessions")))
TOGGLE_HOTKEY = config("SOP_TOGGLE_HOTKEY", default="<ctrl>+<shift>+<f9>", cast=str)
# Minimum movement (px) with a button held before a press becomes a drag
DRAG_THRESHOLD_PX = config("SOP_DRAG_THRESHOLD_PX", default=5, cast=int)
# Monitor used for screenshots; 1 is the primary monitor
MONITOR_INDEX = config("SOP_MONITOR_INDEX", default=1, cast=int)
# Show a red border around the captured monitor while recording
SHOW_BORDER = config("SOP_SHOW_BORDER", default=True, cast=bool)
# How often (seconds) events.json is rewritten while recording
FLUSH_INTERVAL_SECONDS = config("SOP_FLUSH_INTERVAL_SECONDS", default=2.0, cast=float)
