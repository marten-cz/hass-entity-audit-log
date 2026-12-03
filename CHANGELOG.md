# Changelog

This project follows [Semantic Versioning](https://semver.org/).

## [0.2.0] - unreleased

- Read-only service calls (`list`, `get_*` and response-only services) are no longer
  recorded, so cards that poll for data do not fill the log. The new
  **Record read-only service calls** option, off by default, brings them back.

## [0.1.0] - 2026-12-03

First installable version.

- Capture of service calls, state and attribute changes, automation and script runs.
- Context-based correlation with clearly labelled heuristic fallback.
- Source attribution with confidence and recorded evidence.
- Redaction before storage.
- Dedicated SQLite storage with retention, size limit, migrations and recovery.
- Administrator-only WebSocket API, live updates, streaming CSV/JSON export.
- Sidebar panel: overview, activity (table and timeline), entities, users,
  settings, detail drawer, mobile layout; English and Czech.
- Config and options flows, diagnostics, repairs, backup hooks.
