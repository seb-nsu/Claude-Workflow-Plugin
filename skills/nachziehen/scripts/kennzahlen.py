#!/usr/bin/env python3
"""Kennzahlen je Lauf erheben und über Läufe auswerten (Ablauf Punkt 5).

Aufruf im Wurzelverzeichnis des Projekts:
    python3 kennzahlen.py erheben docs/abnahme/2026-11-20-12 --paket AP3 [--kosten "etwa 4 $"]
    python3 kennzahlen.py auswerten [--min-laeufe 3] [--json]

`erheben` liest die Notizdateien eines Laufs (`<lauf>/notizen/*.md`) und hängt je Rolle eine
Zeile an `<notizordner>/kennzahlen.csv` an:
  - Funde: Tabellenzeilen, deren erste Zelle eine ID wie `LD-07` ist, mit Priorität,
  - Anläufe: höchste Zahl aus Zeilen „… Anlauf <n> …“ (Zählung aus team-entwicklung),
  - Kosten nur, wenn sie mit --kosten angegeben sind; sonst „nicht erhoben“.
Ein zweites `erheben` desselben Laufs ersetzt dessen Zeilen.

`auswerten` fasst zusammen: je Rolle Läufe, Funde und Läufe ohne eigenen Fund (mit
Vorschlag zum Prüfen ab --min-laeufe Läufen ohne Fund), je Paket Abnahme-Runden und
höchste Zahl der Anläufe. Mit --json maschinenlesbar.

Nichts wird geschätzt: Was nicht in den Notizen steht, fehlt oder heißt „nicht erhoben“.
Nur Standardbibliothek. Fehlercode 0: gelaufen. 1: nichts gefunden oder Fehler.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path

FELDER = ["datum", "lauf", "phase", "paket", "rolle", "funde", "kritisch", "wichtig", "kosmetisch",
          "anlaeufe_max", "kosten"]
ID = re.compile(r"^[A-Z]{1,5}-\d{1,4}$")
ANLAUF = re.compile(r"\bAnlauf\s+(\d+)\b", re.I)
PRIOS = ("kritisch", "wichtig", "kosmetisch")
NICHT_ERHOBEN = "nicht erhoben"


def notizordner() -> Path:
    konfig = Path(".claude/workflow.json")
    if konfig.exists():
        try:
            daten = json.loads(konfig.read_text(encoding="utf-8"))
            if isinstance(daten, dict) and isinstance(daten.get("notizordner"), str) and daten["notizordner"].strip():
                return Path(daten["notizordner"].strip())
        except json.JSONDecodeError:
            pass
    return Path("docs")


def datei() -> Path:
    return notizordner() / "kennzahlen.csv"


def lesen() -> list[dict]:
    if not datei().exists():
        return []
    with datei().open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def schreiben(zeilen: list[dict]) -> None:
    datei().parent.mkdir(parents=True, exist_ok=True)
    with datei().open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FELDER, delimiter=";", lineterminator="\n")
        w.writeheader()
        w.writerows(zeilen)


def notiz_zaehlen(text: str) -> dict:
    funde = {"funde": 0, **{p: 0 for p in PRIOS}}
    anlaeufe = 0
    for zeile in text.splitlines():
        if zeile.lstrip().startswith("|"):
            zellen = [z.strip().strip("`") for z in zeile.strip().strip("|").split("|")]
            if zellen and ID.match(zellen[0]):
                funde["funde"] += 1
                klein = [z.lower() for z in zellen[1:]]
                for p in PRIOS:
                    if p in klein:
                        funde[p] += 1
                        break
        for treffer in ANLAUF.finditer(zeile):
            anlaeufe = max(anlaeufe, int(treffer.group(1)))
    return {**funde, "anlaeufe_max": anlaeufe}


def phase_aus(lauf: Path) -> str:
    teile = lauf.as_posix().split("/")
    basis = notizordner().as_posix().strip("/").split("/")
    return teile[len(basis)] if teile[:len(basis)] == basis and len(teile) > len(basis) else "unbekannt"


def erheben(lauf: Path, paket: str, kosten: str | None) -> int:
    notizen = sorted(p for p in (lauf / "notizen").glob("*.md") if not p.name.startswith("00-"))
    if not notizen:
        print(f"Keine Notizdateien unter {lauf}/notizen/. Nichts erhoben.")
        return 1
    datum = re.search(r"\d{4}-\d{2}-\d{2}", lauf.as_posix())
    neu = []
    for n in notizen:
        z = notiz_zaehlen(n.read_text(encoding="utf-8"))
        neu.append({"datum": datum.group(0) if datum else dt.date.today().isoformat(), "lauf": lauf.as_posix(),
                    "phase": phase_aus(lauf), "paket": paket or NICHT_ERHOBEN, "rolle": n.stem,
                    **{k: str(v) for k, v in z.items()}, "kosten": kosten or NICHT_ERHOBEN})
    bestand = [z for z in lesen() if z["lauf"] != lauf.as_posix()]
    schreiben(bestand + neu)
    print(f"{len(neu)} Rollen aus {lauf} erhoben, {sum(int(z['funde']) for z in neu)} Funde. Datei: {datei()}")
    return 0


def auswerten(min_laeufe: int) -> dict:
    zeilen = lesen()
    rollen: dict[str, dict] = {}
    pakete: dict[str, dict] = {}
    for z in zeilen:
        r = rollen.setdefault(z["rolle"], {"laeufe": 0, "funde": 0, "ohne_fund": 0, "kritisch": 0, "wichtig": 0})
        r["laeufe"] += 1
        r["funde"] += int(z["funde"] or 0)
        r["kritisch"] += int(z["kritisch"] or 0)
        r["wichtig"] += int(z["wichtig"] or 0)
        r["ohne_fund"] += int(z["funde"] or 0) == 0
        p = pakete.setdefault(z["paket"], {"abnahme_laeufe": set(), "anlaeufe_max": 0, "kosten": set()})
        if z["phase"] == "abnahme":
            p["abnahme_laeufe"].add(z["lauf"])
        p["anlaeufe_max"] = max(p["anlaeufe_max"], int(z["anlaeufe_max"] or 0))
        if z["kosten"] != NICHT_ERHOBEN:
            p["kosten"].add(f"{z['lauf']}: {z['kosten']}")
    for name, r in rollen.items():
        r["vorschlag"] = (f"prüfen, ob die Rolle nötig ist ({r['ohne_fund']} Läufe ohne eigenen Fund)"
                          if r["ohne_fund"] >= min_laeufe and r["funde"] == 0 else "")
    return {
        "laeufe": len({z["lauf"] for z in zeilen}),
        "rollen": dict(sorted(rollen.items())),
        "pakete": {k: {"abnahme_runden": len(v["abnahme_laeufe"]), "anlaeufe_max": v["anlaeufe_max"],
                       "kosten": sorted(v["kosten"]) or NICHT_ERHOBEN} for k, v in sorted(pakete.items())},
    }


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    unter = a.add_subparsers(dest="befehl", required=True)
    e = unter.add_parser("erheben")
    e.add_argument("lauf", help="Ordner des Laufs, zum Beispiel docs/abnahme/2026-11-20-12")
    e.add_argument("--paket", default="", help="Arbeitspaket oder Release")
    e.add_argument("--kosten", help="tatsächliche Kosten, wie angezeigt (sonst „nicht erhoben“)")
    w = unter.add_parser("auswerten")
    w.add_argument("--min-laeufe", type=int, default=3)
    w.add_argument("--json", action="store_true")
    args = a.parse_args()
    if args.befehl == "erheben":
        return erheben(Path(args.lauf), args.paket, args.kosten)
    ergebnis = auswerten(args.min_laeufe)
    if args.json:
        print(json.dumps(ergebnis, ensure_ascii=False, indent=2))
        return 0 if ergebnis["laeufe"] else 1
    if not ergebnis["laeufe"]:
        print(f"Noch keine Kennzahlen in {datei()}. Zuerst `kennzahlen.py erheben <lauf>`.")
        return 1
    print(f"{ergebnis['laeufe']} Läufe\n\n| Rolle | Läufe | Funde | kritisch | wichtig | ohne Fund | Vorschlag |\n"
          "| --- | --- | --- | --- | --- | --- | --- |")
    for name, r in ergebnis["rollen"].items():
        print(f"| {name} | {r['laeufe']} | {r['funde']} | {r['kritisch']} | {r['wichtig']} | {r['ohne_fund']} | {r['vorschlag']} |")
    print("\n| Paket | Abnahme-Runden | höchste Anläufe | Kosten |\n| --- | --- | --- | --- |")
    for name, p in ergebnis["pakete"].items():
        kosten = "; ".join(p["kosten"]) if isinstance(p["kosten"], list) else p["kosten"]
        print(f"| {name} | {p['abnahme_runden']} | {p['anlaeufe_max']} | {kosten} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
