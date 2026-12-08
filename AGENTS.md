# AGENTS.md

## Project Overview

This repository is SOP Capture, a Python application that records keyboard and
mouse activity plus screenshots while a user performs a process, and writes a
session folder (`events.json` and `process.md`). It is managed with `uv`, uses
Ruff for linting and formatting, and uses pytest for tests. Application code
lives directly under `src/`; it is not currently a published Python package.

## Repository Layout

- `src/main.py`: CLI entry point. Other modules in `src/` hold the recorder,
	input listeners, screenshots, storage, `process.md` rendering and border overlay.
- `src/settings.py`: central location for project and environment settings.
- `schemas/events.schema.json`: JSON Schema of the `events.json` output.
- `templates/`: Markdown templates used to build `process.md`.
- `tests/`: pytest test modules. Add tests here for new behavior.
- `scripts/`: cross-platform development setup and maintenance scripts, including
	- `init-template.*` for customizing a fresh repository created from this template.
	- `dev-setup.*` for configuring the repo when a developer clones the repo.
- `docs/`: project documentation, the GitHub wiki managed as a Git submodule.
- `pyproject.toml`: project metadata, Python requirement, and dependencies. The
	- `[tool.python-software-template]` table tracks the template version this repo was scaffolded from; bump it to match `CHANGELOG.md` when adopting a newer template release.
- `ruff.toml`: linting and formatting configuration.

## Development Setup

Prerequisites: a current Python installation and `uv`.

On Windows, run the repository setup task or:

```powershell
powershell scripts/dev-setup.ps1
```

On Linux, use `scripts/dev-setup.sh`; on macOS, use
`scripts/dev-setup.zsh`. These scripts update the Python requirement to match
the active interpreter, synchronize the `dev` dependency group, create `.env`,
and initialize the documentation submodule.

Use `uv run <command>` for project commands so they execute in the synchronized
environment.

## Validation

Run the checks relevant to changed code before completing work:

```powershell
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

To apply Ruff's available fixes and formatting:

```powershell
uv run ruff check . --fix
uv run ruff format .
```

Run an individual test module with `uv run pytest tests/<module>.py`.

## Detailed instructions

Topic-specific rules live in `.github/instructions/` and are loaded by Copilot
based on the `applyTo` pattern in each file:

- `docs-and-changelog.instructions.md` (all files): required changelog, README and `docs/` updates.
- `python.instructions.md` (`*.py`, `pyproject.toml`, `ruff.toml`): conventions, dependencies, tests and the `src/` import setup.
- `schema-and-templates.instructions.md` (`schemas/`, `templates/`, `src/models.py`, `src/process_doc.py`): keeping the schema, models, renderer and templates in sync.

## Required: changelog and docs

A change to code, configuration, templates or the `events.json` schema is **not
complete** until `CHANGELOG.md` (under `## [Unreleased]`) and the matching pages
in `docs/` are updated in the same task. Read
`.github/instructions/docs-and-changelog.instructions.md` and follow it before
reporting work as done. If you decide no docs change is needed, say so and why
in your summary.

## Agent Workflow

- Prefer small, focused changes that retain this project's simple structure.
- Check existing scripts and configuration before adding new tooling.
- Do not modify generated environments or dependency caches. Editing `docs/` is
	expected as part of the required docs update; do not make unrelated edits there.
- When changing setup behavior, keep the PowerShell, shell, and zsh setup
	scripts aligned.
- Use Conventional Commit messages for commits.
