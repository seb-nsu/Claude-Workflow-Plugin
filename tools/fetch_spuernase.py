#!/usr/bin/env python3
"""Spürnase ins Paket holen: Quelltext aus einem Klon nach plugins/spuernase/quelle/ kopieren.

Spürnase wird als MCP-Server mit `uvx` aus diesem Ordner gestartet, damit das Paket ohne Zugriff
auf ein weiteres Repository auskommt. Neue Version holen:

    python3 tools/spuernase_holen.py <pfad-zum-spuernase-klon>

Kopiert werden nur die Teile, die zum Bauen und Lesen nötig sind (siehe TEILE); Tests und
Entwicklungsdateien bleiben im Spürnase-Repository. Der Commit landet in quelle/HERKUNFT.json,
die Anleitung für die CLI als Skill unter plugins/spuernase/skills/spuernase/.
Nur Standardbibliothek.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
ZIEL = WURZEL / "plugins" / "spuernase"
QUELLE = ZIEL / "quelle"
TEILE = ("LICENSE", "README.md", "pyproject.toml", "spuernase")
UNNOETIG = shutil.ignore_patterns("__pycache__", "*.pyc")
HINWEIS = ("> **Kopie im Workflow-Paket.** Installation als Plugin für Claude Code: siehe "
           "[`../README.md`](../README.md) (`/plugin install spuernase@seb-nsu`). Die Befehle unten mit "
           "`git+https://github.com/seb-nsu/Spuernase` setzen Zugriff auf das Spürnase-Repository voraus; "
           "aus diesem Ordner geht es auch mit `uvx --from \"<pfad-zu-quelle>[all]\" spuernase …`.\n\n")


def version(pyproject: Path) -> str:
    treffer = re.search(r'^version\s*=\s*"([^"]+)"', pyproject.read_text(encoding="utf-8"), re.M)
    return treffer.group(1) if treffer else ""


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("klon", help="Ordner eines Spürnase-Klons auf dem gewünschten Stand")
    klon = Path(a.parse_args().klon).resolve()
    if not (klon / "pyproject.toml").exists() or not (klon / "spuernase").is_dir():
        print(f"{klon} ist kein Spürnase-Klon.", file=sys.stderr)
        return 1
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=klon, capture_output=True, text=True).stdout.strip()
    sauber = not subprocess.run(["git", "status", "--porcelain"], cwd=klon, capture_output=True, text=True).stdout.strip()

    if QUELLE.exists():
        shutil.rmtree(QUELLE)
    QUELLE.mkdir(parents=True)
    for teil in TEILE:
        quelle = klon / teil
        if quelle.is_dir():
            shutil.copytree(quelle, QUELLE / teil, ignore=UNNOETIG)
        else:
            shutil.copy2(quelle, QUELLE / teil)
    # Das Spürnase-Repository ist nicht öffentlich: Wer die Kopie liest, soll den Weg über das Plugin finden.
    readme = QUELLE / "README.md"
    text = readme.read_text(encoding="utf-8")
    # Der Abschnitt "Eingebunden in" nennt Projekte, die nicht öffentlich sind; im Paket entfällt er.
    text = re.sub(r"^## Eingebunden in\n.*?(?=^## )", "", text, flags=re.S | re.M)
    readme.write_text(HINWEIS + text, encoding="utf-8")
    (ZIEL / "skills" / "spuernase").mkdir(parents=True, exist_ok=True)
    shutil.copy2(klon / "SKILL.md", ZIEL / "skills" / "spuernase" / "SKILL.md")
    herkunft = {"repository": "Spuernase", "commit": commit or None, "sauber": sauber,
                "version": version(QUELLE / "pyproject.toml"), "teile": list(TEILE) + ["SKILL.md"]}
    (QUELLE / "HERKUNFT.json").write_text(json.dumps(herkunft, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Spürnase {herkunft['version']} ({(commit or '?')[:8]}) nach {QUELLE.relative_to(WURZEL)} geholt.")
    if not sauber:
        print("Achtung: Der Klon hatte nicht committete Änderungen.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
