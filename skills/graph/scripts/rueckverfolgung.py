#!/usr/bin/env python3
"""Rückverfolgung: wo kommen die IDs des Backlogs in Tests, Code, Doku und Commits vor?

Aufruf (im Wurzelverzeichnis des Projekts):
    python3 rueckverfolgung.py --backlog docs/backlog.csv --ausgabe docs/rueckverfolgung.md
    python3 rueckverfolgung.py --ids ids.txt
    python3 rueckverfolgung.py --muster 'BC-\\d{2}'

Nur Standardbibliothek. Gelesen werden versionierte Textdateien (git ls-files) und die
Commit-Nachrichten. Das Backlog selbst und die Ausgabedatei zählen nicht als Fundstelle.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

TEST = re.compile(r"(^|/)(tests?|e2e|spec|__tests__)(/|$)|(^|/)test_[^/]*$|[._](test|spec)\.[a-z]+$", re.I)
DOKU = re.compile(r"\.(md|rst|txt|adoc)$", re.I)
BINAER = re.compile(
    r"\.(png|jpe?g|gif|webp|ico|pdf|pptx?|xlsx?|docx?|zip|gz|woff2?|ttf|otf|mp3|ogg|wav|mp4|"
    r"import|uid|tres|tscn|lock|parquet|duckdb)$",
    re.I,
)
ERLEDIGT = re.compile(r"erledigt|fertig|done|umgesetzt|abgeschlossen", re.I)
MAX_BYTES = 2_000_000


def git(*argumente: str) -> str:
    return subprocess.run(["git", *argumente], capture_output=True, text=True, check=True).stdout


def backlog_lesen(pfad: Path) -> list[dict[str, str]]:
    text = pfad.read_text(encoding="utf-8-sig")
    kopf = text.splitlines()[0]
    trenner = ";" if kopf.count(";") > kopf.count(",") else ","
    zeilen = list(csv.DictReader(text.splitlines(), delimiter=trenner))
    if not zeilen:
        return []
    felder = {f.lower().strip(): f for f in zeilen[0].keys() if f}
    id_feld = felder.get("id") or next(iter(zeilen[0].keys()))
    gruppe_feld = felder.get("epic") or felder.get("release") or felder.get("phase")
    status_feld = felder.get("status")
    eintraege = []
    for zeile in zeilen:
        kennung = (zeile.get(id_feld) or "").strip()
        if not kennung:
            continue
        eintraege.append({
            "id": kennung,
            "gruppe": (zeile.get(gruppe_feld) or "").strip() if gruppe_feld else "",
            "status": (zeile.get(status_feld) or "").strip() if status_feld else "",
        })
    return eintraege


def art(pfad: str) -> str:
    # Dokumente zuerst: Eine Spezifikation unter docs/spec/ ist Doku, kein Test.
    if DOKU.search(pfad):
        return "doku"
    if TEST.search(pfad):
        return "tests"
    return "code"


def suchen(kennungen: list[str], ausnehmen: set[str]) -> dict[str, dict[str, list[str]]]:
    funde: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    if not kennungen:
        return funde
    muster = re.compile(
        r"(?<![A-Za-z0-9-])(" + "|".join(re.escape(k) for k in sorted(kennungen, key=len, reverse=True))
        + r")(?![A-Za-z0-9]|-\d)"
    )
    for pfad in git("ls-files").splitlines():
        if pfad in ausnehmen or BINAER.search(pfad):
            continue
        datei = Path(pfad)
        try:
            if datei.stat().st_size > MAX_BYTES:
                continue
            text = datei.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for kennung in set(muster.findall(text)):
            funde[kennung][art(pfad)].append(pfad)
    for zeile in git("log", "--format=%h %s").splitlines():
        for kennung in set(muster.findall(zeile)):
            funde[kennung]["commits"].append(zeile.split(" ", 1)[0])
    return funde


def kurz(pfade: list[str], grenze: int = 3) -> str:
    if not pfade:
        return "–"
    gezeigt = ", ".join(f"`{p}`" for p in pfade[:grenze])
    return gezeigt + (f" (+{len(pfade) - grenze})" if len(pfade) > grenze else "")


def bericht(eintraege: list[dict[str, str]], funde: dict, stand: str) -> str:
    ohne_test = [e for e in eintraege if not funde[e["id"]]["tests"]]
    ohne_code = [e for e in eintraege if not funde[e["id"]]["code"]]
    erledigt_leer = [
        e for e in eintraege
        if ERLEDIGT.search(e["status"]) and not funde[e["id"]]["tests"] and not funde[e["id"]]["code"]
    ]
    gesamt = len(eintraege)
    mit_test = gesamt - len(ohne_test)
    zeilen = [
        "# Rückverfolgung",
        "",
        "<!-- Erzeugt von rueckverfolgung.py (Plugin workflow, Skill graph). Nicht von Hand bearbeiten. -->",
        "",
        f"Stand: Commit `{stand}`. {gesamt} IDs, davon {mit_test} mit Test, "
        f"{gesamt - len(ohne_code)} mit Fundstelle im Code.",
        "",
        "Eine ID gilt als belegt, wenn sie in einer Testdatei wörtlich vorkommt. Fehlt sie dort,",
        "heißt das nicht, dass kein Test existiert, sondern dass er die ID nicht nennt.",
        "",
    ]
    gruppen: dict[str, list[dict[str, str]]] = defaultdict(list)
    for e in eintraege:
        gruppen[e["gruppe"] or "ohne Gruppe"].append(e)
    if len(gruppen) > 1:
        zeilen += ["## Überblick je Gruppe", "", "```mermaid", "flowchart LR"]
        for nummer, (gruppe, liste) in enumerate(gruppen.items()):
            belegt = sum(1 for e in liste if funde[e["id"]]["tests"])
            name = re.sub(r'["\[\]{}|<>]', " ", gruppe)[:40]
            klasse = "voll" if belegt == len(liste) else ("leer" if belegt == 0 else "teil")
            zeilen.append(f'  g{nummer}["{name}<br/>{belegt} von {len(liste)} mit Test"]:::{klasse}')
        zeilen += [
            "  classDef voll fill:#d7f0d7,stroke:#3a7a3a,color:#000",
            "  classDef teil fill:#fff2cc,stroke:#a07a00,color:#000",
            "  classDef leer fill:#f6d5d5,stroke:#a03a3a,color:#000",
            "```",
            "",
        ]
    zeilen += ["## Lücken", ""]
    for titel, liste in (
        ("Als erledigt geführt, aber weder in Tests noch im Code genannt", erledigt_leer),
        ("Ohne Test, der die ID nennt", ohne_test),
        ("Ohne Fundstelle im Code", ohne_code),
    ):
        zeilen.append(f"**{titel} ({len(liste)}):** " + (", ".join(e["id"] for e in liste) or "keine"))
        zeilen.append("")
    zeilen += [
        "## Alle IDs",
        "",
        "| ID | Gruppe | Status | Tests | Code | Doku | Commits |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for e in eintraege:
        f = funde[e["id"]]
        zeilen.append(
            f"| {e['id']} | {e['gruppe'].replace('|', '/')} | {e['status'] or '–'} | {kurz(f['tests'])} "
            f"| {kurz(f['code'])} | {kurz(f['doku'])} | {len(f['commits']) or '–'} |"
        )
    return "\n".join(zeilen) + "\n"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    quelle = p.add_mutually_exclusive_group(required=True)
    quelle.add_argument("--backlog", type=Path, help="CSV mit den IDs in der Spalte id oder der ersten Spalte")
    quelle.add_argument("--ids", type=Path, help="Textdatei, eine ID je Zeile")
    quelle.add_argument("--muster", help="Regulärer Ausdruck; alle Treffer im Repository gelten als IDs")
    p.add_argument("--ausgabe", type=Path, help="Markdown-Datei; ohne Angabe Ausgabe auf der Konsole")
    p.add_argument("--json", type=Path, help="zusätzlich Rohdaten als JSON schreiben")
    a = p.parse_args()

    ausnehmen = {str(x) for x in (a.backlog, a.ids, a.ausgabe, a.json) if x}
    if a.backlog:
        eintraege = backlog_lesen(a.backlog)
        # Dieselben Daten liegen oft noch als JSON oder Markdown daneben.
        ausnehmen |= {str(a.backlog.with_suffix(s)) for s in (".json", ".md")}
    elif a.ids:
        eintraege = [{"id": z.strip(), "gruppe": "", "status": ""}
                     for z in a.ids.read_text(encoding="utf-8").splitlines() if z.strip()]
    else:
        gefunden = sorted(set(re.findall(a.muster, git("grep", "-hoE", a.muster, "--", "."))))
        eintraege = [{"id": k, "gruppe": "", "status": ""} for k in gefunden]
    if not eintraege:
        print("Keine IDs gefunden.")
        return 1

    funde = suchen([e["id"] for e in eintraege], ausnehmen)
    stand = git("rev-parse", "--short", "HEAD").strip()
    text = bericht(eintraege, funde, stand)
    if a.ausgabe:
        a.ausgabe.parent.mkdir(parents=True, exist_ok=True)
        a.ausgabe.write_text(text, encoding="utf-8")
        print(f"{a.ausgabe} geschrieben, {len(eintraege)} IDs.")
    else:
        sys.stdout.write(text)
    if a.json:
        a.json.write_text(json.dumps(
            {"stand": stand, "eintraege": [{**e, "funde": funde[e["id"]]} for e in eintraege]},
            ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
