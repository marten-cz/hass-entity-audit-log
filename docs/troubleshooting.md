# Troubleshooting, backup and restore

| Symptom | Check |
|---|---|
| No sidebar entry | Only administrators see it. Reload the browser; confirm the integration is loaded. |
| Blank panel after an update | Hard-reload the page (clear the app cache in the Companion app). |
| An action is missing | Source and entity filters; Settings → Storage shows rate-limited and dropped counters. Sensors are excluded unless included. |
| Everything is "Unconfirmed" for a device | Increase the correlation timeout; the device may report late or not at all. |
| "Unknown" actor | Open the record: the evidence says why. Usually the integration reported without context. |
| Repair: *queue full* | Storage is too slow or something floods events. Exclude the entity. |
| Repair: *database cannot be written* | Disk space and permissions of `<config>/.storage`. |
| Repair: *database was damaged* | The old file is kept next to the new one as `*.corrupt-*`. |

Enable **Debug logging** in the settings, and download **diagnostics** from the
integration page; diagnostics contain counters and sizes, no records.

## Backup

Home Assistant backups include the database. Before the backup the integration
flushes and checkpoints it and holds writes; they resume afterwards.

For a copy outside Home Assistant backups, either stop Home Assistant and copy
`<config>/.storage/entity_audit_log.db`, or use SQLite's online backup:

```bash
sqlite3 <config>/.storage/entity_audit_log.db ".backup '/safe/place/audit.db'"
```

## Restore

1. Stop Home Assistant.
2. Move away `entity_audit_log.db`, `-wal` and `-shm` in `<config>/.storage`.
3. Copy the backup to `<config>/.storage/entity_audit_log.db` (do not bring old
   `-wal`/`-shm` files).
4. Start Home Assistant and run **Check database integrity**.
