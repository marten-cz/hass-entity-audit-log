# Architecture and decisions

```
event bus ─► event_listener ─► audit_engine ─► store (bounded queue) ─► SQLite
                                 │  filters · redaction · normalizer          │
                                 │  source_resolver · user/entity resolvers   │
                                 └─ correlation                               ▼
                       panel (Lit) ◄── websocket_api / export (admin only) ◄──┘
```

| Concern | Module |
|---|---|
| Event collection | `event_listener.py` |
| Normalization | `normalizer.py`, `domains.py` |
| Redaction | `redaction.py` |
| Context chains, source identification | `source_resolver.py`, `user_resolver.py` |
| Entity metadata and target resolution | `entity_resolver.py` |
| Correlation | `correlation.py` |
| Noise filtering | `filters.py` |
| Storage | `store.py`, `database.py`, `migrations.py`, `statistics.py` |
| API | `websocket_api.py`, `export.py`, `query.py` |
| Frontend | `frontend/src` → `custom_components/entity_audit_log/frontend` |

## What Home Assistant provides

Checked against the Core 2026.12.0 source.

| Event | Used for | Notes |
|---|---|---|
| `call_service` | Requested actions | Fired before the handler runs, with raw data (target merged in). Calls failing validation never appear. There is **no** success or failure event. |
| `state_changed` | Observed values | Attribute-only changes included. |
| `automation_triggered` | Automation runs | New context whose parent is the triggering context. Not fired when conditions block the run. |
| `script_started` | Script runs | Reuses the caller's context. |

Entities keep a service call's context for 5 seconds. Later state writes carry a
new anonymous context.

## Correlation

1. **Previous values** come from a mirror of states in event order. Home Assistant
   queues events fired during dispatch, so `hass.states` can already hold the new
   value when the call event is processed.
2. A call creates one pending command per target entity (areas, devices, floors,
   labels and groups are expanded) with the expected property values. A record is
   stored immediately as *pending*.
3. **Exact context** (or parent context) matches are applied. They are rejected if
   the value contradicts an already fulfilled request (a physical change inside
   the 5 s retention) or matches a competing command instead (context overwritten
   by a newer call). Such changes are recorded as unknown.
4. **Heuristic** matches need all of: a fresh context without user or parent,
   exactly one pending command waiting on that property, and an equal value
   (small numeric tolerances). The record becomes *inferred*.
5. At the end of the window: *confirmed*, *no change* (already at the requested
   value; short 5 s window) or *unconfirmed*.

Several attributes of one call form one record; all must be observed to confirm.
Everything sharing a root context has the same correlation ID.

*Failed* is a defined status that is currently never assigned: no Home Assistant
event provides explicit evidence of failure.

## Attribution

| Evidence | Source | Confidence |
|---|---|---|
| Context has a user ID | user (system for system accounts) | verified |
| Context belongs to an automation run | automation | verified |
| …which a user started with `automation.trigger` | user, via the automation | verified |
| …which a user's *state change* set off | automation (the user is listed as evidence only) | verified |
| Script run without user or automation | script | verified |
| User context, state written without a service call | api | inferred |
| User context, entity not targeted | user | inferred |
| Anonymous change of a device entity, classification enabled | device | inferred |
| Anything else | unknown | unknown |

Dashboard and API service calls look identical and are both reported as *user*.

## Queue and loss behaviour

Listeners only touch memory. Records are written in batches by a single writer
thread (WAL; a second thread reads). The queue is bounded: updates replace queued
snapshots; when full, **new** records are rejected, counted, logged, raised as a
repair issue, and a marker record states the loss once writing recovers. Failed
writes are kept and retried with back-off. A damaged database is renamed to
`*.corrupt-<time>` (never deleted) and a new one is created. Up to about one
second of records can be lost in a crash or power cut.

## Decisions

| Decision | Reason |
|---|---|
| Process events synchronously on the loop; queue only persistence | Preserves ordering, which correlation depends on. |
| One row per logical action per entity, changes as JSON, attribute index table | Keeps pages cheap and types intact. |
| Epoch seconds (UTC) | Unambiguous and indexable; formatted in the viewer's zone. |
| Exports over a signed HTTP URL, streamed with keyset paging | Bounded memory, no auth header needed for the download link. |
| Options in the config entry | One configuration model for both UIs. |
| Own Lit components; only `ha-icon`, `ha-state-icon`, `ha-menu-button` borrowed | These are undocumented frontend internals; each has a fallback. The `hass-more-info` and `hass-toggle-menu` events are likewise conventions. |
| `async_extract_referenced_entity_ids` for targets | Same expansion as Core. It is a helper, so it is a compatibility point covered by tests. |
