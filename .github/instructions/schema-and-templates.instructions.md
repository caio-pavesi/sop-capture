---
description: Keeping the events.json schema, models and process.md templates in sync
applyTo: "schemas/**,templates/**,src/models.py,src/process_doc.py"
---

# events.json schema and process.md templates

- `schemas/events.schema.json` describes `events.json`. A change to the output
	structure must update, together: the schema, `src/models.py` (serialization),
	`src/process_doc.py` (rendering), the tests and `docs/Output-Format.md`.
- `tests/test_recorder.py` validates recorder output against the schema; keep
	that test passing rather than loosening the schema to fit the code.
- Templates in `templates/` use `{{PLACEHOLDER}}` fields filled by plain string
	substitution in `src/process_doc.py`. Adding or renaming a placeholder needs a
	matching change in `process_doc.py`, a test, and the placeholder table in
	`docs/Process-Document.md`. Unknown placeholders are left as written.
- Text outside the `<!-- sop-capture:... -->` markers in `process.md` belongs to
	the user and must never be modified by the application.
- Keep image paths in `process.md` relative to the session folder.
