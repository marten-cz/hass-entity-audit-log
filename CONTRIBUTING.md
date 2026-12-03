# Contributing

## Setup

```bash
# Python 3.14
pip install -r requirements/test.txt
pytest && ruff check . && ruff format --check custom_components tests scripts && mypy

cd frontend && npm ci
npm run lint && npm run typecheck && npm test && npm run build

python scripts/build_release.py && python tests/e2e/run_e2e.py   # needs Docker, aiohttp
```

Commit the rebuilt bundle in `custom_components/entity_audit_log/frontend/`.

## Rules

- Never attribute an action without evidence; label deductions *inferred*.
- Nothing sensitive may be stored or logged. Add redaction tests with new parameters.
- No blocking I/O on the event loop; keep all in-memory state bounded.
- Render data only through Lit templates.

## Adding a language

Backend: copy `translations/en.json` to `translations/<code>.json`.
Panel: add the language to `scripts/gen_translations.py` (or hand-write
`frontend/src/translations/<code>.json`), register it in
`frontend/src/services/i18n.ts`; a test checks that all keys exist.

Report problems at <https://github.com/marten-cz/hass-entity-audit-log/issues>.
