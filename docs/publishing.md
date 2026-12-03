# Publishing and the first release

1. Set your GitHub account in the metadata:
   `python3 scripts/set_repository.py <your-github-user>`, then commit.
2. Create the public repository `ha-entity-audit-log` and push:
   `gh repo create ha-entity-audit-log --public --source . --push`
3. On GitHub add a description and topics (`home-assistant`, `hacs`,
   `integration`, `audit-log`), keep Issues enabled, and enable private
   vulnerability reporting.
4. Wait for the **CI** workflow, including hassfest, HACS validation and the
   end-to-end jobs. HACS validation has not yet been run: it needs the public repository.
5. Create the release: `gh release create v0.1.0 --title v0.1.0 --notes-file CHANGELOG.md`.
   The **Release** workflow tests, builds and end-to-end tests the archive and
   attaches `entity_audit_log.zip`. Wait for it before announcing the release.
6. Install through HACS as a custom repository on a test instance.

For a new version, change it in `manifest.json`, `const.py`,
`frontend/package.json` and `pyproject.toml`, update the changelog, rebuild the
frontend, commit, and release `vX.Y.Z`.

## Default HACS catalogue (later, optional)

Requires the items above plus passing HACS and hassfest checks without ignores,
brand images (shipped in `brand/`), and a pull request to `hacs/default` by the
owner. See <https://www.hacs.xyz/docs/publish/include/>. Do not describe the
integration as listed until that pull request is merged.
