---
description: Required changelog, README and docs updates after every change
applyTo: "**"
---

# Changelog and documentation updates

Every change to code, configuration, templates or the `events.json` schema is
**not complete** until the changelog and the documentation are updated in the
same task. Do this before reporting the work as done.

1. **Changelog:** add an entry under `## [Unreleased]` in `CHANGELOG.md`
	(`Added`, `Changed`, `Fixed`, `Removed`), describing the change for users.
	Follow Keep a Changelog and Semantic Versioning.
2. **README:** update `README.md` if setup or usage changed.
3. **Docs:** update the matching pages in `docs/` (the wiki submodule). Edit the
	existing page rather than creating a new one, and keep the page's tone and
	structure:

	| Change | Update |
	|---|---|
	| CLI option, setting or `.env` variable | `docs/Configuration.md` (and `Getting-Started.md` if it changes the workflow) |
	| `events.json` structure | `schemas/events.schema.json` and `docs/Output-Format.md` |
	| `process.md` rendering or anything in `templates/` | `docs/Process-Document.md` |
	| Modules, threading, capture behavior | `docs/Architecture.md` |
	| Permissions, platform support, privacy, limitations | `docs/Privacy-and-Platforms.md` |
	| Tests, tooling, dependencies, conventions | `docs/Development.md` |
	| New page | Also link it from `docs/Home.md` and `docs/_Sidebar.md` |

4. **Commit the docs separately:** `docs/` is its own Git repository (the GitHub
	wiki). `git status` in this repository does not show docs changes
	(`ignore = all`), so check them with `git -C docs status`. Commit inside
	`docs/` with a Conventional Commit message, push it, then stage the updated
	submodule pointer with `git add --force docs` in this repository so it is
	committed together with the code change.
5. **Say so in your summary:** list the changelog entry and the docs pages you
	updated. If you decided no docs change was needed, state that explicitly and
	why; never skip the docs silently.
6. If `docs/` is not initialized, run `git submodule update --init --remote docs`
	first. If that is not possible, say so in your summary instead of skipping it.

Use Conventional Commit messages for commits, for example
`feat: add spreadsheet import` or `fix: handle missing configuration`.
