#!/usr/bin/env python3
"""Backlog-Check aus dem Paket aufrufen, ohne Installation.

    python3 <plugin>/scripts/backlog_pruefen.py <backlog.csv|backlog.json> [Optionen von backlog-check]

Hat die Datei die Spalten des Workflow-Plugins (`id;release;epic;story;akzeptanzkriterien;
aufwand;prio;status;konzept`), wird sie vorher in das Eingabeformat von Backlog-Check übersetzt:
jede Zeile eine Story, `story` als Titel, Kriterien getrennt durch Semikolon oder Zeilenumbruch,
`status` unverändert (erledigt zählt als fertig). `aufwand` und `prio` sind dort Text statt
Zahl und MoSCoW und bleiben leer, damit keine Befunde aus geratenen Werten entstehen.
Jede andere Datei geht unverändert an Backlog-Check (Spalten über `--map` oder `--preset`).
Befunde nennen die ID der Story; Zeilenangaben beziehen sich bei der Übersetzung auf die
übersetzte Liste. Braucht Python 3.11 oder neuer, nur Standardbibliothek.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import tempfile
from pathlib import Path

QUELLE = Path(__file__).resolve().parent.parent / "quelle" / "src"
WORKFLOW_SPALTEN = {"id", "story", "akzeptanzkriterien"}


def ist_workflow_backlog(pfad: Path) -> bool:
    if pfad.suffix.lower() != ".csv" or not pfad.exists():
        return False
    with pfad.open(encoding="utf-8-sig", newline="") as f:
        kopf = f.readline()
    spalten = {s.strip().strip('"') for s in kopf.strip().split(";")}
    return WORKFLOW_SPALTEN <= spalten


def uebersetzen(pfad: Path) -> list[dict]:
    with pfad.open(encoding="utf-8-sig", newline="") as f:
        zeilen = list(csv.DictReader(f, delimiter=";"))
    eintraege = []
    for z in zeilen:
        kriterien = [k.strip() for k in re.split(r"[;\n]", z.get("akzeptanzkriterien") or "") if k.strip()]
        eintraege.append({
            "id": (z.get("id") or "").strip(),
            "kind": "story",
            "title": (z.get("story") or "").strip(),
            "acceptance_criteria": kriterien,
            "status": (z.get("status") or "").strip() or None,
        })
    return eintraege


def main(argv: list[str]) -> int:
    if sys.version_info < (3, 11):
        print("Backlog-Check braucht Python 3.11 oder neuer.", file=sys.stderr)
        return 2
    sys.path.insert(0, str(QUELLE))
    from backlog_check.cli import main as backlog_check

    if argv and ist_workflow_backlog(Path(argv[0])):
        with tempfile.TemporaryDirectory() as ordner:
            json_datei = Path(ordner) / (Path(argv[0]).stem + ".json")
            json_datei.write_text(json.dumps(uebersetzen(Path(argv[0])), ensure_ascii=False, indent=2),
                                  encoding="utf-8")
            return backlog_check([str(json_datei), *argv[1:]])
    return backlog_check(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
