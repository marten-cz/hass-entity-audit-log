# Installation, upgrade and removal

## HACS

See the [README](../README.md#installation). HACS downloads `entity_audit_log.zip`
from the GitHub release; it contains the compiled frontend, so Node.js is never
needed on your Home Assistant machine.

## Manual

1. Download `entity_audit_log.zip` from the
   [releases](https://github.com/marten-cz/hass-entity-audit-log/releases), or build it with
   `python scripts/build_release.py` (Python 3.14).
2. Unpack it into `<config>/custom_components/entity_audit_log/` (the zip holds the
   files themselves, so create that folder first). For Container installations
   `<config>` is the volume mounted at `/config`.
3. Restart Home Assistant and add the integration under **Devices & services**.

## Multiple instances

Install the same release on each instance. Every instance has its own settings,
database and history. Nothing is shared and there is no central server.

## Upgrade

Update in HACS (or replace the folder) and restart. History is preserved. Schema
migrations run automatically, forward only. A database written by a *newer*
version is left untouched and the integration refuses to start, so before
downgrading restore the matching backup. Reload the browser tab afterwards.

Commands still pending during a restart or reload are marked *Unconfirmed*
(with an `interrupted` flag).

## Removal

Delete the integration under **Devices & services**, then remove it in HACS and
restart. **The audit database is deliberately kept.** To erase it, stop Home
Assistant and delete `<config>/.storage/entity_audit_log.db*`. Adding the
integration again reuses an existing database. Old Home Assistant backups may
still contain copies.
