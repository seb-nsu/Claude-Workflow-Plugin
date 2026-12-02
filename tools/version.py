#!/usr/bin/env python3
"""Version of the package: the same in all manifests, after semver.

    python3 tools/version.py            # show the current version
    python3 tools/version.py 1.1.0      # set it in all manifests

Claude Code only delivers a new state when the version rises. Changes on `main`
without a new version do not reach the users. Standard library only.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


def manifests() -> list[Path]:
    return [ROOT / ".claude-plugin" / "plugin.json", ROOT / "plugin.json",
            ROOT / ".cursor-plugin" / "plugin.json",
            *sorted(ROOT.glob("plugins/*/.claude-plugin/plugin.json")),
            *sorted(ROOT.glob("plugins/*/.cursor-plugin/plugin.json")),
            *sorted(ROOT.glob("plugins/*/plugin.json"))]


def main() -> int:
    if len(sys.argv) == 1:
        versions = {json.loads(p.read_text(encoding="utf-8")).get("version") for p in manifests()}
        print(", ".join(sorted(str(v) for v in versions)))
        return 0 if len(versions) == 1 else 1
    new = sys.argv[1]
    if not SEMVER.match(new):
        print(f"{new} is not a version of the form 1.2.3.", file=sys.stderr)
        return 1
    for path in manifests():
        data = json.loads(path.read_text(encoding="utf-8"))
        data["version"] = new
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Version {new} set in {len(manifests())} manifests.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
