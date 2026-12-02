#!/usr/bin/env python3
"""Version des Pakets: in allen Manifesten gleich, nach Semver.

    python3 tools/version.py            # aktuelle Version zeigen
    python3 tools/version.py 1.1.0      # in allen Manifesten setzen

Claude Code liefert einen neuen Stand nur aus, wenn die Version steigt. Änderungen auf `main`
ohne neue Version kommen bei den Nutzern nicht an. Nur Standardbibliothek.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


def manifeste() -> list[Path]:
    return [WURZEL / ".claude-plugin" / "plugin.json", WURZEL / "plugin.json",
            *sorted(WURZEL.glob("plugins/*/.claude-plugin/plugin.json"))]


def main() -> int:
    if len(sys.argv) == 1:
        versionen = {json.loads(p.read_text(encoding="utf-8")).get("version") for p in manifeste()}
        print(", ".join(sorted(str(v) for v in versionen)))
        return 0 if len(versionen) == 1 else 1
    neu = sys.argv[1]
    if not SEMVER.match(neu):
        print(f"{neu} ist keine Version der Form 1.2.3.", file=sys.stderr)
        return 1
    for pfad in manifeste():
        daten = json.loads(pfad.read_text(encoding="utf-8"))
        daten["version"] = neu
        pfad.write_text(json.dumps(daten, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Version {neu} in {len(manifeste())} Manifesten gesetzt.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
