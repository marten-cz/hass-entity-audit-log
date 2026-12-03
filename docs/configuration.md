# Configuration

The config entry options are the single source of truth. The options flow and the
panel's Settings tab both edit them; changes apply without a restart.

| Setting | Default | Notes |
|---|---|---|
| Enable auditing | on | Off stops recording; history stays readable. |
| Live updates | on | Push new records to open panels. |
| Default view / date range | table / today | Panel defaults. |
| User, automation, script actions | on | Source filters. |
| Direct API state writes | on | State written under a user without a service call. |
| Device-originated changes | on | Only exists if classification is enabled. |
| Unknown-origin changes | on | Changes Home Assistant cannot attribute. |
| System account actions | on | e.g. Supervisor or integration users. |
| Label context-less device changes as Device | **off** | Marked *inferred*: a missing context does not prove a physical operation. |
| Default noise filtering | on | Skip telemetry and non-controllable domains. |
| Record read-only service calls | off | See [Read-only service calls](#read-only-service-calls). |
| Audit only included | off | Turns the include lists into an allowlist. |
| Included / excluded domains, entities, attributes | empty | Attributes as `name`, `domain.name` or `entity_id:name`. |
| Store values of text entities | off | `input_text` and `text` values are hidden by default. Password-mode and secret-looking entities stay hidden regardless. |
| Retention | 365 days | |
| Maximum database size | 500 MB | Oldest records are deleted first (down to 90 % of the limit). |
| Correlation timeout | 60 s | Raise it for slow covers or battery devices. |
| Heuristic correlation | on | Matches are always labelled *inferred*. |
| Event queue limit | 10 000 | Records waiting to be written. |
| Non-user records per entity per minute | 60 | Excess is withheld and summarised in a marker record. |
| Duplicate suppression window | 2 s | 0 disables. |
| Maximum service data size | 8 192 bytes | Larger payloads are reduced to their key names. |
| Debug logging | off | Never logs payloads. |

## Filter precedence

Highest first:

1. Entity Audit Log's own domain is never audited.
2. Excluded entities.
3. Included entities (override all domain rules).
4. Excluded domains.
5. Included domains.
6. *Audit only included*: anything not matched above is dropped.
7. Commands are audited for every remaining domain.
8. Unrequested changes are audited for controllable domains only and never for
   diagnostic entities (when noise filtering is on).

Attributes: excluded → included → structural attributes (never) → noisy
attributes such as current temperature, battery, signal or energy (skipped while
noise filtering is on) → the tracked attributes of the domain (all, for domains
without special handling).

Source filters apply after attribution. Rate protection never applies to actions
of identified users. Filters affect new records only; nothing already stored is
removed.

## Retention and size

Cleanup runs at start, hourly, when limits change, and on demand. Expect roughly
0.8–1.5 KB per record, so 500 MB holds a few hundred thousand records; whichever
limit is reached first wins.

## Read-only service calls

Some cards and tools ask for data every few seconds. Such calls are not recorded
unless **Record read-only service calls** is on. A call counts as read-only when

- Home Assistant declares that the service only returns a response, or
- its name is `list` or `get`, or starts with `list_` or `get_`
  (for example `delayed_action.list`).

If such a call changes a controllable entity after all, the change is still
recorded with the caller. A few built-in reads (`weather.get_forecasts`,
`calendar.get_events`, `todo.get_items` and similar) are never recorded. Turning the
option off does not delete records that already exist.
