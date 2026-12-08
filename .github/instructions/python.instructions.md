---
description: Python, dependency, testing and import conventions
applyTo: "**/*.py,pyproject.toml,ruff.toml"
---

# Python conventions

- Target the Python version declared by `requires-python` in `pyproject.toml`.
- Use four-space indentation, double-quoted strings, and an 88-character line
	length, as configured in `ruff.toml`.
- Keep environment-backed configuration in `src/settings.py`; load it through
	`python-decouple` rather than reading `.env` files throughout the application.
- Preserve explicit defaults for optional environment variables so the
	application remains runnable without secrets.
- Keep executable behavior behind functions or classes and cover new behavior
	with pytest tests.
- Keep slow work out of the pynput callbacks in `src/input_listeners.py`; they
	must only stamp the event and enqueue it.
- Do not commit `.env` files, credentials, tokens, or local machine paths.

## Dependency management

- Keep production dependencies in `[project].dependencies`.
- Put development-only tools (test, lint, notebook, local development) in the
	`dev` group under `[dependency-groups]`.
- Add a package to `[project].dependencies` only when the shipped application
	requires it at runtime.

## Test and editor imports

Application modules live directly in `src/`, so imports such as
`from recorder import Recorder` need an explicit source path.

- `[tool.pytest.ini_options].pythonpath = ["src"]` in `pyproject.toml` adds
	`src/` to pytest's import path.
- `[tool.pyright].extraPaths = ["src"]` gives Pylance/Pyright the equivalent
	path for static analysis.
- Keep these settings aligned when moving application code, renaming the source
	directory, or changing the import style. Do not add `sys.path` changes inside
	individual tests.

## Tests

- Add tests in `tests/` for new behavior; prefer existing test modules.
- Hardware-dependent parts (pynput hooks, real screenshots, window lookup, the
	Tk border) are exercised through fakes or manual smoke tests, not automated
	hardware tests.
