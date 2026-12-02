#!/usr/bin/env python3
"""Umfang einfrieren: „kein Umfangsverlust“ wird geprüft, nicht behauptet.

Zwei Ebenen:
1. Namen: alle Rollen, Skills, Phasen, Rollensets und Skripte stehen in tools/umfang/namen.json.
   Jeder Name muss weiter vorhanden sein, im Plugin selbst oder in einem Teil-Plugin unter
   plugins/<name>/. Neue Namen sind erlaubt.
2. Inhalt: Jede Textzeile der von Hand geschriebenen Teile (Skills, Rollen, README, pruefung/)
   steht als kurzer Hash in tools/umfang/zeilen.txt. Jede muss weiter irgendwo im Plugin
   stehen, gleich in welcher Markdown-Datei. Verschieben und Auslagern ist also frei;
   Löschen nicht. Wird eine Zeile umformuliert, steht das Paar in tools/umfang/ersetzt.json
   ({"alt": "...", "neu": "..."}); die neue Fassung muss dann vorhanden sein. Soll der alte
   Wortlaut nicht im Paket stehen bleiben (etwa ein persönlicher Bezug vor der Veröffentlichung),
   steht statt "alt" sein Kurz-Hash unter "alt_kurz", mit einem "grund".

Aufruf:
    python3 tools/umfang.py              # prüfen, Exit 1 bei Verlust
    python3 tools/umfang.py --schreiben  # Stand neu schreiben (nur wenn die Prüfung besteht)
Nur Standardbibliothek.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
ABLAGE = WURZEL / "tools" / "umfang"
NAMEN = ABLAGE / "namen.json"
ZEILEN = ABLAGE / "zeilen.txt"
ERSETZT = ABLAGE / "ersetzt.json"

# Was eingefroren wird (von Hand geschrieben oder Grundlage der Rollen).
EINGEFROREN = ("skills/**/*.md", "agents/*.md", "plugins/*/skills/**/*.md", "plugins/*/agents/*.md",
               "README.md", "pruefung/*.md")
# Wo eine Zeile wieder auftauchen darf: jede Markdown-Datei des Plugins.
FUNDORTE = ("**/*.md",)
AUSGENOMMEN = ("docs/review/", "docs/erkundung/", ".git/")

PLUGIN_WURZELN = lambda: [WURZEL, *sorted(p for p in (WURZEL / "plugins").glob("*") if p.is_dir())]


def norm(zeile: str) -> str:
    z = re.sub(r"\s+", " ", zeile).strip()
    z = re.sub(r"^(?:[-*>]|\d+\.)\s+", "", z)  # Aufzählungszeichen dürfen wechseln
    return z


def zaehlt(z: str) -> bool:
    return len(z) >= 12 and not re.fullmatch(r"[|:\- `~#]*", z)


def kurz(z: str) -> str:
    return hashlib.sha1(z.encode("utf-8")).hexdigest()[:10]


def dateien(muster: tuple[str, ...]) -> list[Path]:
    gefunden: set[Path] = set()
    for m in muster:
        gefunden.update(p for p in WURZEL.glob(m) if p.is_file())
    return sorted(p for p in gefunden if not any(a in p.relative_to(WURZEL).as_posix() for a in AUSGENOMMEN))


def zeilen(muster: tuple[str, ...]) -> set[str]:
    menge: set[str] = set()
    for datei in dateien(muster):
        for zeile in datei.read_text(encoding="utf-8").splitlines():
            z = norm(zeile)
            if zaehlt(z):
                menge.add(z)
    return menge


def namen() -> dict[str, list[str]]:
    rollen, skills, rollensets, skripte = set(), set(), set(), set()
    for basis in PLUGIN_WURZELN():
        rollen.update(p.stem for p in (basis / "agents").glob("*.md"))
        skills.update(p.parent.name for p in (basis / "skills").glob("*/SKILL.md"))
        rollensets.update(p.stem for p in (basis / "skills").glob("*/rollensets/*.md"))
        skripte.update(f"{p.parent.parent.name}/{p.name}" for p in (basis / "skills").glob("*/scripts/*.py"))
    text = (WURZEL / "hooks" / "gemeinsam.mjs").read_text(encoding="utf-8")
    block = re.search(r"PHASEN = \[(.*?)\]", text, re.S).group(1)
    phasen = re.findall(r'"([a-z]+)"', block)
    return {"rollen": sorted(rollen), "skills": sorted(skills), "phasen": sorted(phasen),
            "rollensets": sorted(rollensets), "skripte": sorted(skripte)}


def ersetzungen() -> list[dict[str, str]]:
    return json.loads(ERSETZT.read_text(encoding="utf-8")) if ERSETZT.exists() else []


def pruefen() -> list[str]:
    fehler: list[str] = []
    jetzt = namen()
    for art, liste in json.loads(NAMEN.read_text(encoding="utf-8")).items():
        for name in liste:
            if name not in jetzt.get(art, []):
                fehler.append(f"{art}: {name} fehlt")
    vorhanden = zeilen(FUNDORTE)
    vorhanden_kurz = {kurz(z) for z in vorhanden}
    ersetzt = {}
    for paar in ersetzungen():
        ersetzt[paar["alt_kurz"] if "alt_kurz" in paar else kurz(norm(paar["alt"]))] = paar
        neu = [norm(z) for z in paar["neu"].splitlines() if zaehlt(norm(z))]
        fehlend = [z for z in neu if z not in vorhanden]
        if fehlend:
            fehler.append(f"ersetzt.json: neue Fassung fehlt: {fehlend[0][:80]}")
    for h in ZEILEN.read_text(encoding="utf-8").split():
        if h not in vorhanden_kurz and h not in ersetzt:
            fehler.append(f"Zeile {h} steht nirgends mehr im Plugin (welche: git diff; verschieben statt "
                          "löschen, oder Umformulierung in tools/umfang/ersetzt.json eintragen)")
    return fehler


def schreiben() -> None:
    ABLAGE.mkdir(exist_ok=True)
    alt = json.loads(NAMEN.read_text(encoding="utf-8")) if NAMEN.exists() else {}
    neu = namen()
    for art, liste in alt.items():
        neu[art] = sorted(set(neu.get(art, [])) | set(liste))  # Namen gehen nie verloren
    NAMEN.write_text(json.dumps(neu, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    alt_h = set(ZEILEN.read_text(encoding="utf-8").split()) if ZEILEN.exists() else set()
    h = alt_h | {kurz(z) for z in zeilen(EINGEFROREN)}
    ZEILEN.write_text("\n".join(sorted(h)) + "\n", encoding="utf-8")


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--schreiben", action="store_true")
    args = a.parse_args()
    if args.schreiben:
        if NAMEN.exists() and (fehler := pruefen()):
            print("Stand nicht geschrieben, erst die Verluste klären:\n" + "\n".join(fehler[:40]))
            return 1
        schreiben()
        print(f"Stand geschrieben: {ZEILEN.relative_to(WURZEL)}, {NAMEN.relative_to(WURZEL)}")
        return 0
    fehler = pruefen()
    for f in fehler[:60]:
        print(f)
    if len(fehler) > 60:
        print(f"… und {len(fehler) - 60} weitere")
    print("Umfang vollständig." if not fehler else f"{len(fehler)} Verluste.")
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
