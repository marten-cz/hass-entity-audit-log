"""Point the metadata at your GitHub account: python3 scripts/set_repository.py <owner>"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = (
    "custom_components/entity_audit_log/manifest.json",
    "README.md",
    "SECURITY.md",
    "CONTRIBUTING.md",
    "CHANGELOG.md",
    "docs/installation.md",
    ".github/ISSUE_TEMPLATE/config.yml",
)

if len(sys.argv) != 2 or not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})", sys.argv[1]):
    sys.exit(__doc__)
for name in FILES:
    path = ROOT / name
    if path.exists():
        text = path.read_text()
        path.write_text(re.sub(r"\bOWNER\b", sys.argv[1], text))
        print("updated", name)
