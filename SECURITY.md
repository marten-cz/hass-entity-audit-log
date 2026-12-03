# Security and privacy

## Reporting

Report vulnerabilities privately through
<https://github.com/marten-cz/hass-entity-audit-log/security/advisories/new>. Never
attach a real audit database.

## Model

- Every WebSocket command and the export endpoint require a Home Assistant
  administrator; the check is on the server. Export links are signed, expire after
  60 seconds and keep the requesting user's permissions. There is no separate
  password system.
- Redaction happens before storage, so the database, API, exports and the panel
  only ever see redacted data. Known secret parameter names, codes and PINs,
  credentials in URLs, bearer tokens and JWTs, webhook paths, notification and
  assistant text, remote commands and (by default) text entity values are masked.
  Unknown domains keep parameter names, numbers and booleans only.
- Logs contain service and entity names, never payloads. Diagnostics contain no records.
- All SQL values are bound parameters; exports neutralise spreadsheet formulas;
  inputs, page sizes, query time, exports and subscriptions are bounded.
- No telemetry, external requests or cloud dependencies; frontend assets are bundled.

## What it does not protect against

- Redaction is rule based. A secret stored under an innocuous name (for example a
  password kept in an entity attribute called `note`) can be recorded. Exclude
  such entities or attributes.
- Entity names, user names and household activity are personal data. Treat
  exports and backups accordingly.
- The database file is not encrypted or tamper-evident. Administrators (who can
  clear history; a marker remains) and anyone with file access can change it.
