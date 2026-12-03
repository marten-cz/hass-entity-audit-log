# Entity Audit Log

**Who changed what, when, and from which value to which?**

A local-first Home Assistant integration that keeps an audit trail of user actions,
automations, scripts and entity changes, with its own sidebar panel. It tells
apart what was *requested* from what was *confirmed*, and what is *proven* from
what is only *inferred*.

![Activity view](docs/images/activity-light.png)

## Features

- Records user service calls, state and attribute changes, automation and script runs.
- Correlates each command with the change it caused: **Confirmed**, **Pending**,
  **Unconfirmed**, **No change** or **Observed change**.
- Attribution confidence on every record: **Verified**, **Inferred** or **Unknown**.
  A missing user ID is never turned into a guess.
- Keeps the initiating actor *and* the mechanism ("Martin, via Evening Heating Script").
- Own SQLite database (365 days / 500 MB by default), independent of Recorder.
- Secrets are redacted before they are written.
- Admin-only panel: overview, activity table and timeline, entity and user history,
  detail drawer with evidence, live updates, filters, search, CSV/JSON export.
- English and Czech. Configured entirely in the UI; no YAML, no cloud, no telemetry.

| Details and evidence | Overview |
|---|---|
| ![Detail drawer](docs/images/detail-drawer.png) | ![Overview](docs/images/overview.png) |

| Dark theme | Mobile | Mobile details |
|---|---|---|
| ![Dark theme](docs/images/activity-dark.png) | ![Mobile](docs/images/mobile-activity.png) | ![Mobile details](docs/images/mobile-detail.png) |

More: [entities](docs/images/entities.png), [users](docs/images/users.png),
[settings](docs/images/settings.png). All screenshots come from the running panel
in Home Assistant 2026.12.0 with simulated devices.

## Requirements

- Home Assistant **2026.6.4 or newer**. Verified on 2026.6.4 and 2026.12.0 (real
  containers) and 2026.10.4 (test suite). See the [test report](docs/test-report.md).
- Home Assistant OS, Supervised or Container. Core installations on Python 3.14
  should work but were not tested separately.

## Installation

HACS (called *Marketplace* where it is built into Home Assistant, 2026.11+):

1. Open HACS → ⋮ → **Custom repositories**.
2. Add `https://github.com/OWNER/ha-entity-audit-log`, category **Integration**.
3. Download **Entity Audit Log** and restart Home Assistant.
4. **Settings → Devices & services → Add integration → Entity Audit Log**.
5. Complete the short setup form and open **Audit Log** in the sidebar.

This repository is installed as a *custom* repository; it is not part of the
default HACS catalogue. Manual installation, upgrades and removal:
[docs/installation.md](docs/installation.md).

## Using it

- *Who turned the heating up?* Activity → filter **Entity**, open the record.
- *What did Petra do yesterday?* Users → **Activity history**, set the date range.
- *Which commands never took effect?* Click **Unconfirmed** on the Overview.
- *Why was this attributed to nobody?* Open the record and read the evidence.

## Reading a record

| Term | Meaning |
|---|---|
| Requested | The value a service call asked for. |
| Confirmed | Home Assistant's state then showed that value. It is not proof the hardware moved. |
| Unconfirmed | No matching change in the window. **Not** the same as failed. |
| Verified | Actor taken directly from Home Assistant context data. |
| Inferred | A deduction, e.g. a slow device matched by value and timing. |
| Unknown | Home Assistant did not say who or what caused it. |

Integrations often report device state later *without* the original context. See
[how correlation works](docs/architecture.md) and the [limitations](docs/limitations.md).

## Supported domains

Specialised handling: alarm control panel, automation, button, climate, cover,
fan, humidifier, input boolean/button/datetime/number/select/text, lawn mower,
light, lock, media player, number, remote, scene, script, select, siren, switch,
text, date, time, datetime, vacuum, valve, water heater.

Every other domain, including future ones, is audited generically when it is
*commanded*. Unrequested changes of other domains (sensors and the like) are only
recorded if you include them.

## Configuration

**Audit Log → Settings** or **Devices & services → Entity Audit Log → Configure**;
both edit the same options. Reference: [docs/configuration.md](docs/configuration.md).

## Privacy and security

Everything stays in `<config>/.storage/entity_audit_log.db`. Only administrators can
see the panel, API and exports, enforced on the server. Passwords, tokens, codes,
PINs, notification text and free-text values are redacted before storage.
It is **not tamper-proof**: anyone with administrator or file-system access can
alter or delete it. See [SECURITY.md](SECURITY.md).

## Help

[Troubleshooting, backup and restore](docs/troubleshooting.md) ·
[Limitations](docs/limitations.md) · [Performance](docs/performance.md) ·
[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) ·
[Publishing a release](docs/publishing.md)

Audit history begins when the integration is added. Earlier activity cannot be
reconstructed.

## License

[MIT](LICENSE)
