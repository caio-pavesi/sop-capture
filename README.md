# sop-capture

Records keyboard, mouse and screenshots while you perform a process, to document it as an SOP.

SOP Capture runs in the background while a person performs a process with the keyboard and mouse across desktop applications (browser, Word, Excel, ...). It saves a session folder with:

- every **key press and release**, every **mouse click** and **drag** (x,y positions, start and end), each with the active window,
- a **screenshot** of the monitor on every click and at the start and end of every drag, with a red circle where the mouse action happened,
- a machine-readable `events.json` and a human-readable `process.md` with the steps and embedded screenshots.

While recording, a red border is shown around the captured monitor so you know what is being recorded.

# Table of Contents

- [Security](#security)
- [Install](#install)
- [Usage](#usage)
  - [Output](#output)
  - [Options](#options)
- [Docs](#docs)
- [Contributing](#contributing)
- [License](#license)

# Security

Every key is recorded, **including passwords**, and screenshots may show confidential data. Do not record while entering secrets. Recordings are written to `sessions/`, which is git-ignored; review and protect them before sharing. See [Privacy and Platforms](docs/Privacy-and-Platforms.md) for OS permissions (macOS Accessibility and Screen Recording, Linux X11 only) and known limitations.

# Install

> This requires the latest version of Python and UV installed, check the [Python Downloads page] and the [UV Installation page] to understand the installation process.

Clone this repository and run the setup script for your OS. It synchronizes the dependencies, creates the `.env` file and initializes the docs submodule.

```powershell
git clone https://github.com/caio-pavesi/sop-capture.git
cd sop-capture
powershell scripts/dev-setup.ps1   # Linux: scripts/dev-setup.sh, macOS: scripts/dev-setup.zsh
```

In VS Code you can also hit `ctrl+b` to run the setup.

# Usage

```powershell
uv run python src/main.py                 # start recording immediately
uv run python src/main.py --wait          # wait for the hotkey to start
uv run python src/main.py --monitor 2     # capture monitor 2 instead of the primary one
```

Press the toggle hotkey (default `Ctrl+Shift+F9`) to stop recording and again to start a new session. Press `Ctrl+C` in the terminal to quit. The whole process is expected to run on one monitor. Fill in the goal, prerequisites and notes in `process.md` after recording; the steps are generated for you.

To rebuild the generated part of `process.md` for an existing session (for example after editing a template in [templates/](templates)):

```powershell
uv run python src/main.py --render sessions\<session id>
```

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

The structure of `events.json` is defined in [schemas/events.schema.json](schemas/events.schema.json) and described in [Output Format](docs/Output-Format.md). `process.md` is described in [Process Document](docs/Process-Document.md).

## Options

| CLI option | Setting (`.env`) | Default |
|---|---|---|
| `--output-dir` | `SOP_OUTPUT_DIR` | `sessions/` |
| `--hotkey` | `SOP_TOGGLE_HOTKEY` | `<ctrl>+<shift>+<f9>` |
| `--monitor` | `SOP_MONITOR_INDEX` | `1` (primary) |
| `--drag-threshold` | `SOP_DRAG_THRESHOLD_PX` | `5` |
| `--no-border` | `SOP_SHOW_BORDER` | `true` |
| `--wait` | | start immediately |
| `--render SESSION_FOLDER` | | |
| | `SOP_FLUSH_INTERVAL_SECONDS` | `2.0` |

See [Configuration](docs/Configuration.md) for details.

# Docs

The documentation lives in the [docs folder](docs/) (the [GitHub wiki](https://github.com/caio-pavesi/sop-capture/wiki) as a submodule):

- [Getting Started](docs/Getting-Started.md)
- [Configuration](docs/Configuration.md)
- [Output Format](docs/Output-Format.md)
- [Process Document](docs/Process-Document.md)
- [Architecture](docs/Architecture.md)
- [Privacy and Platforms](docs/Privacy-and-Platforms.md)
- [Development](docs/Development.md)

# Contributing

If you find any bugs, please do insert them into the [GitHub issues](https://github.com/caio-pavesi/sop-capture/issues). And if you want to contribute to the code speak to me directly via [e-mail](mailto:ocaiopavesi@gmail.com) and adhere to the following standards:
* https://agents.md/
* https://semver.org/
* https://keepachangelog.com/en/1.1.0/
* https://github.com/RichardLitt/standard-readme
* https://www.conventionalcommits.org/en/v1.0.0/
* https://nvie.com/posts/a-successful-git-branching-model/

Run the checks in [Development](docs/Development.md) (`ruff` and `pytest`) before opening a pull request.

# License

[MIT © Caio Pavesi](LICENSE).

<!-- Links -->
[Python Downloads page]: https://www.python.org/downloads/
[UV Installation page]: https://docs.astral.sh/uv/getting-started/installation/
