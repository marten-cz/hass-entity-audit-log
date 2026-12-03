# Test execution report - 0.1.0

Run on 2026-12-02, Linux x86_64 (QEMU VM), Python 3.14.10, Node 24.15.0.

## Results

| Check | Environment | Result |
|---|---|---|
| Backend tests (pytest) | Home Assistant 2026.10.4 | **89 passed** |
| Backend tests (pytest) | Home Assistant 2026.6.4 | **89 passed** |
| Frontend tests (Vitest, happy-dom) | | **24 passed** |
| End-to-end acceptance, release zip | HA 2026.12.0 containers | **20 of 20 checks passed** |
| End-to-end acceptance, release zip | HA 2026.6.4 containers | **20 of 20 checks passed** |
| Browser checks and screenshots (headless Chromium) | HA 2026.12.0 | no page errors; no horizontal scroll on a 390 px viewport; export button downloads CSV; live row appears; *Open entity* opens the more-info dialog |
| Ruff lint and format, mypy | | clean |
| ESLint, `tsc --noEmit`, Vite build | | clean |
| hassfest (official container) | packaged integration | 1 integration, 0 invalid |
| Release archive validation (`build_release.py`) | | passed |

The pytest plugin had no release compatible with Home Assistant 2026.12.0
(released the same day), so 2026.12.0 is covered end to end only.

## Acceptance scenario (HA 2026.12.0, after a container restart)

| Actor | Previous | Requested | Observed | Status | Source | Attribution |
|---|---|---|---|---|---|---|
| Martin | 21 | 23 | 23 | confirmed | user | verified |
| Petra | 23 | 19 | 19 | confirmed | user | verified |
| Heating automation | 19 | 20 | 20 | confirmed | automation | verified |
| (none) | 20 | - | 22 | observed | unknown | unknown |
| Martin | 22 | 24 | - | unconfirmed | user | verified |

Also checked there: filtering by user, thermostat, attribute and date; technical
context; signed CSV export; rejection of unauthenticated and non-admin access;
script keeping initiator and mechanism; integrity check; a Home Assistant backup
with auditing resuming; a second independent instance from the same zip; no
integration errors or blocking-call warnings in either log.

The thermostat is a simulated entity (`tests/e2e/custom_components`); no physical
hardware was used.

## Not verified

- HACS validation action and installation through HACS (need the public repository).
- The GitHub Actions workflows themselves (never executed on GitHub).
- Raspberry Pi hardware; Home Assistant OS and Supervised.
- Companion apps, Safari, Firefox, third-party themes, screen readers.
- Upgrade from an earlier release (none exists; the migration mechanism is
  tested with a synthetic migration).
- Long-running soak operation.

## Reproduce

```bash
pip install -r requirements/test.txt && pytest
cd frontend && npm ci && npm run lint && npm run typecheck && npm test && npm run build && cd ..
python scripts/build_release.py
python tests/e2e/run_e2e.py --keep --state /tmp/state.json
python tests/e2e/screenshots.py /tmp/state.json
```
