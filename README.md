# Python Software Template

Easily start-up a repository for your python software projects. Note that this won't be the best of for libraries or packaged apps.

# Table of Contents

- [Python Software Template](#python-software-template)
- [Table of Contents](#table-of-contents)
- [Install](#install)
- [Usage](#usage)
  - [Recording a process](#recording-a-process)
  - [Output](#output)
  - [Privacy and permissions](#privacy-and-permissions)
- [Docs](#docs)
- [Contributing](#contributing)
- [License](#license)

# Install

> This requires the latest version of Python and UV installed, check the [Python Downloads page] and the [UV Installation page] to the understand the installation process

Clone this repository to your computer using the following code, and that's it!

```powershell
git clone https://github.com/caio-pavesi/python-software-template.git
```

# Usage

If you're starting a new repository from this template, first run the matching `scripts/init-template.*` for your OS (e.g. `powershell scripts/init-template.ps1` on Windows) to repoint the `docs` wiki submodule at your repository's wiki.

After cloning this you can just hit `ctrl+b` and vscode will run the nescessary [scripts](/scripts) to prepare the repository with a virtual environment based on the python version being run, the required libraries, and a non-controlled `.env` variables file.

## Recording a process

SOP Capture records every key press/release, mouse click and drag (with x,y positions), and takes a screenshot of the primary monitor on every click and at the start and end of every drag. Each screenshot has a red, unfilled circle drawn around the position of the mouse action (the click, or the drag start/end) so you can see where the user acted. It also stores the active window title and process for each step. The whole process is expected to run on a single monitor.

```powershell
uv run python src/main.py                 # start recording immediately
uv run python src/main.py --wait          # wait for the hotkey to start
uv run python src/main.py --output-dir D:\recordings --hotkey "<ctrl>+<alt>+r"
```

Press the toggle hotkey (default `<ctrl>+<shift>+<f9>`) to start/stop a session, and `Ctrl+C` in the terminal to quit. While recording, a red border is shown around the captured monitor (like screen sharing in Teams); use `--no-border` or `SOP_SHOW_BORDER=false` to disable it. On Windows the border is click-through, never takes focus and is excluded from the screenshots; on macOS/Linux it is a thin always-on-top frame that may appear in screenshots and can intercept clicks on the outermost pixels. It needs Tk (`python3-tk` on some Linux distributions); without it the app runs with no border. The hotkey itself is not recorded. Each start creates a new session folder. Key auto-repeat while a key is held is recorded as a single `key_down`.

Optional settings (also available in the `.env` file): `SOP_OUTPUT_DIR`, `SOP_TOGGLE_HOTKEY`, `SOP_DRAG_THRESHOLD_PX`, `SOP_MONITOR_INDEX`, `SOP_FLUSH_INTERVAL_SECONDS`.

## Output

```
sessions/<YYYYmmdd-HHMMSS>/
├── events.json
├── process.md
└── screenshots/
    ├── 0001_click.png
    ├── 0002_drag_start.png
    └── 0002_drag_end.png
```

`process.md` is a readable version of the recording, built from [templates/](/templates) when the session starts. It has your free-text sections (goal, starting conditions/prerequisites, success criteria, notes), followed by a generated recording summary and the list of steps with their screenshots embedded. The generated parts sit between `<!-- sop-capture:... -->` markers and are refreshed while recording (at the same pace as `events.json`) and when the session ends; everything else in the file is yours and is never changed. Avoid saving edits to `process.md` in an editor while a session is recording, as the editor could overwrite the latest update.

Edit the files in `templates/` to change the layout: `process.md` (page), `process.summary.md`, `process.step.click.md`, `process.step.drag.md` and `process.step.key.md`. They use `{{PLACEHOLDER}}` fields. To rebuild the generated parts of an existing session:

```powershell
uv run python src/main.py --render sessions\<session id>
```

`events.json` starts with `session` and `environment` (OS, monitor size, DPI scale) and `capture_settings`, followed by the chronological `steps` list (`mouse_click`, `drag`, `key_down`, `key_up`). The file is rewritten periodically while recording, so a crash loses at most a couple of seconds. Its structure is defined in [schemas/events.schema.json](/schemas/events.schema.json).

## Privacy and permissions

* Every key is recorded, **including passwords**, and screenshots may show sensitive data. Recordings go to `sessions/`, which is git-ignored; handle them accordingly.
* macOS: grant the terminal *Accessibility* (input monitoring) and *Screen Recording* permissions.
* Linux: global input hooks require X11 (Wayland is not supported); active window lookup uses `xdotool` when installed.

# Docs

The documentation lives in the [docs folder](/docs/) (the [GitHub wiki](https://github.com/caio-pavesi/sop-capture/wiki) as a submodule): [Getting Started](/docs/Getting-Started.md), [Configuration](/docs/Configuration.md), [Output Format](/docs/Output-Format.md), [Process Document](/docs/Process-Document.md), [Architecture](/docs/Architecture.md), [Privacy and Platforms](/docs/Privacy-and-Platforms.md) and [Development](/docs/Development.md).

# Contributing

If you're using this template and you find any bugs, please do insert them into the [GitHub issues](https://github.com/caio-pavesi/python-software-template/issues). And if you want to contribute to the code speak to me directly via [e-mail](mailto:ocaiopavesi@gmail.com) and adhere to the following standards:
* https://agents.md/
* https://semver.org/
* https://keepachangelog.com/en/1.1.0/
* https://github.com/RichardLitt/standard-readme
* https://www.conventionalcommits.org/en/v1.0.0/
* https://nvie.com/posts/a-successful-git-branching-model/

# License

[MIT © Caio Pavesi](/LICENSE).

<!-- Links -->
[Python Downloads page]: https://www.python.org/downloads/
[UV Installation page]: https://docs.astral.sh/uv/getting-started/installation/