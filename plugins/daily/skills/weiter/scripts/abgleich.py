#!/usr/bin/env python3
"""Abgleich: Stimmt die letzte Übergabe noch mit dem echten Stand des Repositorys überein?

Aufruf im Wurzelverzeichnis des Projekts:
    python3 abgleich.py
    python3 abgleich.py --json
    python3 abgleich.py --datei docs/uebergabe/2026-11-19-ap3.md

Liest die neueste Übergabe (oder die, auf die `AKTUELL.md` zeigt), vergleicht den dort
genannten Stand mit Branch, Commit und Arbeitsverzeichnis und listet Abweichungen auf.
Ändert nichts. Fehlercode 0: Abgleich gelaufen. Fehlercode 1: keine Übergabe gefunden.
Nur Standardbibliothek.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

STAND = re.compile(r"^-\s*Stand:\s*`([0-9a-f]{7,40})`(?:\s*auf\s*`([^`]+)`)?", re.M)
PRUEFUNG = re.compile(r"^-\s*Prüfbefehl:\s*(.+)$", re.M)
ARBEITSVERZEICHNIS = re.compile(r"^-\s*Arbeitsverzeichnis:\s*(\S+)", re.M)
ABSCHLUSSWORTE = ("Teilweise erledigt", "Nicht erledigt", "Schon erledigt", "Erledigt", "Doppelt")
BLOCKIERT = re.compile(r"^blockiert:\s*\S.*,\s*braucht:\s*\S", re.I)
VERWEIS = re.compile(r"\(([^)\s]+\.md)\)")
ABSCHNITT = re.compile(r"^##\s+(.+?)\s*$", re.M)
PFAD = re.compile(r"`([^`\s]+)`")


def git(*argumente: str) -> tuple[int, str]:
    try:
        lauf = subprocess.run(["git", *argumente], capture_output=True, text=True)
    except OSError:
        return 1, ""
    # Nur das Zeilenende entfernen: `git status --porcelain` beginnt mit bedeutsamen Leerzeichen.
    return lauf.returncode, lauf.stdout.rstrip()


def pluginname() -> str:
    """Name des Plugins, aus dem dieses Skript stammt (daily oder workflow).

    Das Skript liegt in beiden Plugins gleich (Test: tools/test_gleiche_teile.py); nur der
    Hinweis auf den Skill nennt das eigene Plugin.
    """
    manifest = Path(__file__).resolve().parents[3] / ".claude-plugin" / "plugin.json"
    try:
        name = json.loads(manifest.read_text(encoding="utf-8")).get("name")
    except (OSError, ValueError, AttributeError):
        name = None
    return name if isinstance(name, str) and name else "daily"


def ordner() -> Path:
    notizen = "docs"
    konfig = Path(".claude/workflow.json")
    if konfig.exists():
        try:
            daten = json.loads(konfig.read_text(encoding="utf-8"))
            if isinstance(daten, dict) and isinstance(daten.get("notizordner"), str) and daten["notizordner"].strip():
                notizen = daten["notizordner"].strip()
        except json.JSONDecodeError:
            pass
    return Path(notizen) / "uebergabe"


def finden(vorgabe: str | None) -> Path | None:
    if vorgabe:
        pfad = Path(vorgabe)
        return pfad if pfad.exists() else None
    basis = ordner()
    aktuell = basis / "AKTUELL.md"
    if aktuell.exists():
        for ziel in VERWEIS.findall(aktuell.read_text(encoding="utf-8")):
            kandidat = (basis / ziel).resolve() if not Path(ziel).is_absolute() else Path(ziel)
            if kandidat.exists() and kandidat.name != "AKTUELL.md":
                return kandidat
    dateien = sorted(p for p in basis.glob("*.md") if p.name != "AKTUELL.md") if basis.is_dir() else []
    return dateien[-1] if dateien else None


def eigene(pfad: str) -> bool:
    """Liegt der Pfad im Ordner der Übergaben?"""
    return Path(pfad).as_posix().startswith(ordner().as_posix().rstrip("/") + "/")


def abschnitte(text: str) -> dict[str, str]:
    """Inhalt je Überschrift der zweiten Ebene, Schlüssel klein geschrieben."""
    treffer = list(ABSCHNITT.finditer(text))
    ergebnis = {}
    for nummer, t in enumerate(treffer):
        ende = treffer[nummer + 1].start() if nummer + 1 < len(treffer) else len(text)
        ergebnis[t.group(1).lower()] = text[t.end():ende].strip()
    return ergebnis


def abgleichen(datei: Path) -> dict:
    text = datei.read_text(encoding="utf-8")
    teile = abschnitte(text)
    ergebnis: dict = {"uebergabe": str(datei), "stand": None, "branch": None, "pruefbefehl": None,
                      "naechster_schritt": teile.get("nächster schritt", ""), "offen": teile.get("offen", ""),
                      "abweichungen": [], "hinweise": []}
    weicht_ab = ergebnis["abweichungen"].append

    pruefung = PRUEFUNG.search(text)
    if pruefung:
        ergebnis["pruefbefehl"] = pruefung.group(1).strip()

    stand = STAND.search(text)
    if not stand:
        weicht_ab("Die Übergabe nennt keinen Stand (Zeile „- Stand: `<commit>` auf `<branch>`“). "
                  "Ihre Belege lassen sich keinem Commit zuordnen.")
    else:
        ergebnis["stand"], ergebnis["branch"] = stand.group(1), stand.group(2)

    code, im_repo = git("rev-parse", "--is-inside-work-tree")
    if code != 0 or im_repo != "true":
        ergebnis["hinweise"].append("Kein Git-Repository: Branch, Commit und Arbeitsverzeichnis wurden nicht geprüft.")
        return ergebnis

    _, kopf = git("rev-parse", "--short", "HEAD")
    _, branch = git("rev-parse", "--abbrev-ref", "HEAD")
    ergebnis["jetzt"] = {"stand": kopf, "branch": branch}

    if ergebnis["branch"] and branch and ergebnis["branch"] != branch:
        weicht_ab(f"Branch ist `{branch}`, die Übergabe nennt `{ergebnis['branch']}`.")

    if ergebnis["stand"]:
        code, voll = git("rev-parse", "--verify", "--quiet", ergebnis["stand"] + "^{commit}")
        if code != 0:
            weicht_ab(f"Commit `{ergebnis['stand']}` aus der Übergabe gibt es in diesem Repository nicht "
                      "(anderer Klon, umgeschriebene Historie oder noch nicht geholt).")
        else:
            _, kopf_voll = git("rev-parse", "HEAD")
            if voll != kopf_voll:
                vorfahr, _ = git("merge-base", "--is-ancestor", voll, "HEAD")
                if vorfahr == 0:
                    _, zahl = git("rev-list", "--count", f"{voll}..HEAD")
                    _, pfade = git("diff", "--name-only", f"{voll}..HEAD")
                    # Die Übergabe selbst wird nach dem Stand geschrieben, den sie nennt. Sie zählt nicht.
                    liste = [d for d in pfade.splitlines() if not eigene(d)]
                    if liste:
                        ergebnis["seitdem"] = {"commits": int(zahl or 0), "dateien": liste[:40], "dateien_gesamt": len(liste)}
                        weicht_ab(f"Seit der Übergabe sind {zahl} Commits dazugekommen ({len(liste)} geänderte Dateien). "
                                  "Belege der Übergabe gelten für den alten Stand und müssen für diese Dateien neu erhoben werden.")
                else:
                    weicht_ab(f"Der aktuelle Stand `{kopf}` baut nicht auf `{ergebnis['stand']}` auf "
                              "(anderer Branch oder zurückgesetzt).")

    _, schmutzig = git("status", "--porcelain", "--untracked-files=all")
    zeilen = [z for z in schmutzig.splitlines() if not eigene(z[3:].strip('"'))]
    if zeilen:
        ergebnis["ungesichert"] = [z[3:] for z in zeilen[:40]]
        weicht_ab(f"{len(zeilen)} nicht committete Änderungen im Arbeitsverzeichnis. Sie stehen in keiner Übergabe.")

    fehlend = []
    for pfad in PFAD.findall(teile.get("geändert", "")):
        if "/" in pfad or "." in pfad:
            sauber = pfad.split(":")[0].rstrip("/")
            if not any(z in sauber for z in "*<>") and not Path(sauber).exists():
                fehlend.append(sauber)
    if fehlend:
        ergebnis["fehlende_pfade"] = sorted(set(fehlend))
        weicht_ab("Als geändert genannt, aber nicht vorhanden: " + ", ".join(f"`{p}`" for p in sorted(set(fehlend))[:10]))

    # WP-15: Belege nur für einen sauberen Stand.
    arbeitsverzeichnis = ARBEITSVERZEICHNIS.search(text)
    if not arbeitsverzeichnis:
        ergebnis["belege"] = "nicht geprüft"
        ergebnis["hinweise"].append("Die Übergabe sagt nichts zum Arbeitsverzeichnis (Zeile „- Arbeitsverzeichnis: "
                                    "sauber | ungesichert“). Ihre Belege gelten als „nicht geprüft“.")
    elif arbeitsverzeichnis.group(1).lower().startswith("ungesichert"):
        ergebnis["belege"] = "ungesicherter Stand"
        weicht_ab("Die Belege der Übergabe sind bei ungesichertem Stand entstanden (nicht committete Änderungen). "
                  "Sie zählen nicht für „fertig“ und müssen auf einem sauberen Stand neu erhoben werden.")
    else:
        ergebnis["belege"] = "sauberer Stand"

    # WP-03: Abschluss mit festem erstem Wort, Blockiertes mit Grund und Freischaltung.
    for abschnitt in ("abschluss", "offen"):
        for zeile in teile.get(abschnitt, "").splitlines():
            eintrag = zeile.strip().lstrip("-*").strip()
            if not eintrag:
                continue
            if eintrag.lower().startswith("blockiert"):
                if not BLOCKIERT.match(eintrag):
                    ergebnis["hinweise"].append(f"Blockiert ohne „Grund, braucht: …“: {eintrag[:120]}")
            elif abschnitt == "abschluss":
                wort = eintrag.split(":", 1)[1].strip() if ":" in eintrag else ""
                if not wort.startswith(ABSCHLUSSWORTE):
                    ergebnis["hinweise"].append(
                        f"Abschluss ohne festes Wort ({', '.join(ABSCHLUSSWORTE)}): {eintrag[:120]}")

    if not ergebnis["naechster_schritt"]:
        ergebnis["hinweise"].append("Die Übergabe nennt keinen nächsten Schritt.")
    if ergebnis["pruefbefehl"] and ergebnis.get("seitdem"):
        ergebnis["hinweise"].append("Der Prüfbefehl lief für den alten Stand. Vor dem Weiterarbeiten neu ausführen.")
    return ergebnis


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--datei", help="bestimmte Übergabe statt der neuesten")
    a.add_argument("--json", action="store_true", help="Ergebnis als JSON ausgeben")
    args = a.parse_args()

    datei = finden(args.datei)
    if datei is None:
        meldung = f"Keine Übergabe gefunden (gesucht in `{ordner()}`). `/{pluginname()}:uebergabe` legt eine an."
        print(json.dumps({"uebergabe": None, "meldung": meldung}, ensure_ascii=False, indent=2) if args.json else meldung)
        return 1

    ergebnis = abgleichen(datei)
    if args.json:
        print(json.dumps(ergebnis, ensure_ascii=False, indent=2))
        return 0

    print(f"Abgleich mit `{ergebnis['uebergabe']}`\n")
    if ergebnis["stand"]:
        print(f"  Übergabe: `{ergebnis['stand']}`" + (f" auf `{ergebnis['branch']}`" if ergebnis["branch"] else ""))
    if ergebnis.get("jetzt"):
        print(f"  Jetzt:    `{ergebnis['jetzt']['stand']}` auf `{ergebnis['jetzt']['branch']}`")
    if ergebnis["pruefbefehl"]:
        print(f"  Prüfbefehl laut Übergabe: {ergebnis['pruefbefehl']}")
    print()
    if ergebnis["abweichungen"]:
        for text in ergebnis["abweichungen"]:
            print(f"  ! {text}")
    else:
        print("  ✓ Stand, Branch und Arbeitsverzeichnis stimmen mit der Übergabe überein.")
    for text in ergebnis["hinweise"]:
        print(f"  → {text}")
    if ergebnis["naechster_schritt"]:
        print("\nNächster Schritt laut Übergabe:\n")
        for zeile in ergebnis["naechster_schritt"].splitlines():
            print(f"  {zeile}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
