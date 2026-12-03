"""Build and validate the release archive.

HACS (zip_release) unpacks the archive straight into
custom_components/entity_audit_log, so files sit at the root of the zip.

Usage: python3 scripts/build_release.py [--tag vX.Y.Z] [--out dist]
"""

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "custom_components" / "entity_audit_log"
REQUIRED = (
    "__init__.py",
    "manifest.json",
    "config_flow.py",
    "strings.json",
    "translations/en.json",
    "translations/cs.json",
    "frontend/entity-audit-log.js",
    "brand/icon.png",
)


def fail(message: str) -> None:
    sys.exit(f"release check failed: {message}")


def main() -> None:
    if sys.version_info < (3, 14):
        fail("run with Python 3.14, the version supported Home Assistant releases use")
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", help="release tag; must match the manifest version")
    parser.add_argument("--out", default=str(ROOT / "dist"))
    parser.add_argument("--publishing", action="store_true", help="refuse placeholder metadata")
    args = parser.parse_args()

    manifest = json.loads((SOURCE / "manifest.json").read_text())
    version = manifest["version"]
    constant = re.search(r'VERSION: Final = "([^"]+)"', (SOURCE / "const.py").read_text())
    package = json.loads((ROOT / "frontend" / "package.json").read_text())
    if not constant or {constant.group(1), package["version"]} != {version}:
        fail("manifest.json, const.py and frontend/package.json versions differ")
    if args.tag and args.tag != f"v{version}":
        fail(f"tag {args.tag} does not match version {version}")
    if args.publishing and "OWNER" in json.dumps(manifest):
        fail("manifest.json still contains OWNER; run scripts/set_repository.py <owner>")

    target = Path(args.out) / "entity_audit_log.zip"
    target.parent.mkdir(parents=True, exist_ok=True)
    files = sorted(
        p
        for p in SOURCE.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    )
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            info = zipfile.ZipInfo(path.relative_to(SOURCE).as_posix(), (2026, 1, 1, 0, 0, 0))
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())

    # Validate the artefact itself, not the source tree.
    with zipfile.ZipFile(target) as archive:
        names = set(archive.namelist())
        if missing := [name for name in REQUIRED if name not in names]:
            fail(f"missing from archive: {missing}")
        if len(archive.read("frontend/entity-audit-log.js")) < 20_000:
            fail("the compiled frontend is missing or a placeholder")
        for name in names:
            if name.endswith(".json"):
                json.loads(archive.read(name))
            if name.endswith(".py"):
                compile(archive.read(name), name, "exec", dont_inherit=True)
    print(f"{target} ({target.stat().st_size} bytes, {len(names)} files, version {version})")


if __name__ == "__main__":
    main()
