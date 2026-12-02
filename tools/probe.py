#!/usr/bin/env python3
"""Auslöse-Probe (WP-16) und Vergleichslauf (WP-10) für die Skills des Plugins.

Beide Läufe werden von Hand gestartet, kosten Tokens und sind nur beratend. Sie blockieren
keinen Merge.

    python3 tools/probe.py ausloesen [--skill weiter] [--modell sonnet]
    python3 tools/probe.py vergleich --basis main [--modell sonnet]
    python3 tools/probe.py einfrieren          # Hash der Vergleichsaufgaben neu setzen (vor dem Lauf, nie danach)

Je Auftrag startet eine Sitzung ohne Oberfläche in einem leeren Wegwerfordner:
    claude -p <auftrag> --plugin-dir <plugin> --output-format stream-json --verbose
Bewertet wird nur an Werkzeugaufrufen und Dateien, nie am Antworttext.

Ergebnisse je Lauf: `bestanden`, `nicht bestanden`, `nicht anwendbar`, `nicht ausgeführt` (mit
Grund). Lädt das Plugin nicht, bricht das Programm ab oder ist eine installierte Kopie
gleichen Namens aktiv, heißt das Ergebnis „nicht ausgeführt“ und nie 0 Prozent.

Mit `--ausfuehrer <befehl>` (oder Umgebungsvariable PROBE_AUSFUEHRER) lässt sich statt
`claude` ein anderes Programm einsetzen, zum Beispiel ein Nachbau für die Tests. Nur
Standardbibliothek.

Nicht geprüft: ob die Ausgabe von `claude -p --output-format stream-json` in der
eingesetzten Version Skill-Aufrufe und die geladenen Plugins so enthält, wie dieses Skript
sie liest (siehe pruefung/probelauf.md, „Offene technische Punkte“).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
AUSLOESEN = WURZEL / "pruefung" / "ausloesen.json"
VERGLEICH = WURZEL / "pruefung" / "vergleich"
ERGEBNISSE = Path(os.environ.get("PROBE_ERGEBNISSE") or WURZEL / "pruefung" / "ergebnisse")
PLUGIN = "workflow"
ZEITLIMIT = 900

BESTANDEN, NICHT_BESTANDEN, NICHT_ANWENDBAR, NICHT_AUSGEFUEHRT = (
    "bestanden", "nicht bestanden", "nicht anwendbar", "nicht ausgeführt")


def ausfuehrer(vorgabe: str | None) -> list[str]:
    return shlex.split(vorgabe or os.environ.get("PROBE_AUSFUEHRER") or "claude")


def programmversion(befehl: list[str]) -> str:
    try:
        lauf = subprocess.run([*befehl, "--version"], capture_output=True, text=True, timeout=60)
        return lauf.stdout.strip().splitlines()[0] if lauf.returncode == 0 and lauf.stdout.strip() else "unbekannt"
    except (OSError, subprocess.TimeoutExpired):
        return "unbekannt"


def sitzung(befehl: list[str], auftrag: str, plugin: Path, ordner: Path, modell: str | None) -> dict:
    """Startet eine Sitzung und liest die Werkzeugaufrufe aus der stream-json-Ausgabe."""
    aufruf = [*befehl, "-p", auftrag, "--plugin-dir", str(plugin)]
    # workflow hängt von daily ab; ohne daily lädt Claude Code das Plugin nicht (dependency-unsatisfied).
    if (plugin / "plugins" / "daily" / ".claude-plugin").is_dir():
        aufruf += ["--plugin-dir", str(plugin / "plugins" / "daily")]
    aufruf += ["--output-format", "stream-json", "--verbose"]
    if modell:
        aufruf += ["--model", modell]
    try:
        lauf = subprocess.run(aufruf, cwd=ordner, capture_output=True, text=True, timeout=ZEITLIMIT,
                              encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return {"fehler": f"Programm `{befehl[0]}` nicht gefunden"}
    except subprocess.TimeoutExpired:
        return {"fehler": f"Zeitlimit von {ZEITLIMIT} s überschritten"}
    ergebnis: dict = {"skills": [], "bash": [], "modell": None, "plugin_geladen": None, "fremde_kopie": False}
    for zeile in lauf.stdout.splitlines():
        try:
            ereignis = json.loads(zeile)
        except json.JSONDecodeError:
            continue
        if not isinstance(ereignis, dict):
            continue
        if ereignis.get("type") == "system" and ereignis.get("subtype") == "init":
            ergebnis["modell"] = ereignis.get("model")
            befehle = [str(b) for b in ereignis.get("slash_commands", []) or []]
            plugins = ereignis.get("plugins") or []
            ergebnis["plugin_geladen"] = any(b.startswith(f"{PLUGIN}:") for b in befehle) or any(
                isinstance(p, dict) and p.get("name") == PLUGIN for p in plugins)
            for p in plugins:
                if isinstance(p, dict) and p.get("name") == PLUGIN and p.get("path") and \
                        Path(p["path"]).resolve() != plugin.resolve():
                    ergebnis["fremde_kopie"] = True
        for block in (ereignis.get("message") or {}).get("content", []) if isinstance(ereignis.get("message"), dict) else []:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                eingabe = block.get("input") or {}
                if block.get("name") == "Skill":
                    ergebnis["skills"].append(str(eingabe.get("skill") or eingabe.get("command") or ""))
                elif block.get("name") == "Bash":
                    ergebnis["bash"].append(str(eingabe.get("command", "")))
    if lauf.returncode != 0 and not ergebnis["skills"]:
        return {"fehler": f"Fehlercode {lauf.returncode}: {lauf.stderr.strip()[:200]}"}
    if ergebnis["plugin_geladen"] is not True:
        return {"fehler": "Das Plugin wurde nicht geladen (oder die Ausgabe nennt keine geladenen Plugins)"}
    if ergebnis["fremde_kopie"]:
        return {"fehler": "Eine installierte Kopie gleichen Namens ist aktiv"}
    return ergebnis


def gewaehlt(ergebnis: dict, skill: str) -> bool:
    return any(s in (skill, f"{PLUGIN}:{skill}", f"/{PLUGIN}:{skill}") for s in ergebnis.get("skills", []))


def schreiben(art: str, daten: dict) -> Path:
    ERGEBNISSE.mkdir(parents=True, exist_ok=True)
    ziel = ERGEBNISSE / f"{art}-{daten['datum']}.json"
    ziel.write_text(json.dumps(daten, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ziel


# ---------------------------------------------------------------- Auslöse-Probe (WP-16)

def ausloesen(args: argparse.Namespace) -> int:
    auftraege = json.loads(AUSLOESEN.read_text(encoding="utf-8"))
    befehl = ausfuehrer(args.ausfuehrer)
    daten = {"datum": dt.date.today().isoformat(), "programmversion": programmversion(befehl),
             "modell": args.modell or "Standard des Programms", "stand": stand(WURZEL), "skills": {}}
    for skill, liste in sorted(auftraege.items()):
        if skill.startswith("_") or (args.skill and skill != args.skill):
            continue
        treffer, laeufe, gruende = 0, 0, []
        for auftrag in liste:
            with tempfile.TemporaryDirectory() as leer:
                e = sitzung(befehl, auftrag, Path(args.plugin or WURZEL), Path(leer), args.modell)
            if "fehler" in e:
                gruende.append(e["fehler"])
                continue
            laeufe += 1
            daten["modell_gemeldet"] = e.get("modell") or daten.get("modell_gemeldet")
            treffer += gewaehlt(e, skill)  # ein zusätzlich geladener Skill ist kein Fehler
        if laeufe == 0:
            daten["skills"][skill] = {"ergebnis": NICHT_AUSGEFUEHRT, "grund": "; ".join(sorted(set(gruende)))}
        else:
            daten["skills"][skill] = {"ergebnis": f"{treffer} von {laeufe}", "treffer": treffer, "laeufe": laeufe,
                                      "nicht_ausgefuehrt": len(gruende)}
    ziel = schreiben("ausloesen", daten)
    for skill, e in daten["skills"].items():
        print(f"  {skill:22} {e['ergebnis']}" + (f" ({e['grund']})" if e.get("grund") else ""))
    print(f"\nProgrammversion {daten['programmversion']}, Ergebnis in {ziel}")
    return 0


# ---------------------------------------------------------------- Vergleichslauf (WP-10)

def aufgaben_hash() -> str:
    roh = (VERGLEICH / "aufgaben.json").read_bytes()
    return hashlib.sha256(roh).hexdigest()


def stand(ordner: Path) -> str:
    lauf = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ordner, capture_output=True, text=True)
    return lauf.stdout.strip() if lauf.returncode == 0 else "unbekannt"


def projekt_anlegen(ziel: Path, vorlage: str | None) -> None:
    if vorlage:
        shutil.copytree(VERGLEICH / vorlage, ziel, dirs_exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=ziel, check=True)
    subprocess.run(["git", "-c", "user.name=Probe", "-c", "user.email=probe@example.invalid", "add", "-A"], cwd=ziel, check=True)
    subprocess.run(["git", "-c", "user.name=Probe", "-c", "user.email=probe@example.invalid", "commit", "-q",
                    "--allow-empty", "-m", "Start"], cwd=ziel, check=True)


def bewerten(aufgabe: dict, plugin: Path, befehl: list[str], modell: str | None) -> dict:
    erwartet = aufgabe["erwartet"]
    if not (plugin / "skills" / erwartet["skill"] / "SKILL.md").exists():
        return {"ergebnis": NICHT_ANWENDBAR, "grund": f"Skill {erwartet['skill']} gibt es in diesem Stand nicht"}
    with tempfile.TemporaryDirectory() as tmp:
        ordner = Path(tmp)
        projekt_anlegen(ordner, aufgabe.get("vorlage"))
        e = sitzung(befehl, aufgabe["auftrag"], plugin, ordner, modell)
        if "fehler" in e:
            return {"ergebnis": NICHT_AUSGEFUEHRT, "grund": e["fehler"]}
        pruefungen = {"skill_gewaehlt": gewaehlt(e, erwartet["skill"])}
        if erwartet.get("eingangspruefung"):
            pruefungen["eingangspruefung"] = any("eingang.py" in b for b in e["bash"])
        for datei in erwartet.get("dateien", []):
            pruefungen[f"datei {datei}"] = any(ordner.glob(datei))
        if erwartet.get("pruefbefehl"):
            lauf = subprocess.run(erwartet["pruefbefehl"], cwd=ordner, shell=True, capture_output=True)
            pruefungen["pruefbefehl_gruen"] = lauf.returncode == 0
    return {"ergebnis": BESTANDEN if all(pruefungen.values()) else NICHT_BESTANDEN, "pruefungen": pruefungen,
            "modell": e.get("modell")}


def vergleich(args: argparse.Namespace) -> int:
    gespeichert = (VERGLEICH / "aufgaben.sha256").read_text(encoding="utf-8").split()[0]
    if gespeichert != aufgaben_hash():
        print("Nicht ausgeführt: Die Aufgabenmenge hat sich seit dem Einfrieren geändert. "
              "Regel und Aufgaben vor dem Lauf festlegen, dann `probe.py einfrieren`.")
        return 2
    aufgaben = json.loads((VERGLEICH / "aufgaben.json").read_text(encoding="utf-8"))["aufgaben"]
    befehl = ausfuehrer(args.ausfuehrer)
    daten = {"datum": dt.date.today().isoformat(), "programmversion": programmversion(befehl),
             "modell": args.modell or "Standard des Programms", "aufgaben_hash": gespeichert[:12],
             "basis": args.basis, "aufgaben": {}}
    with tempfile.TemporaryDirectory() as tmp:
        basis_ordner = Path(tmp) / "basis"
        lauf = subprocess.run(["git", "worktree", "add", "--detach", str(basis_ordner), args.basis], cwd=WURZEL,
                              capture_output=True, text=True)
        try:
            seiten = {"neu": Path(args.plugin or WURZEL)}
            if lauf.returncode == 0:
                seiten["basis"] = basis_ordner
            daten["stand"] = {"neu": stand(seiten["neu"]), "basis": stand(basis_ordner) if lauf.returncode == 0 else None}
            for a in aufgaben:
                zeile: dict = {}
                for seite in ("basis", "neu"):
                    if seite not in seiten:
                        zeile[seite] = {"ergebnis": NICHT_AUSGEFUEHRT, "grund": f"Stand {args.basis} nicht auscheckbar"}
                    else:
                        zeile[seite] = bewerten(a, seiten[seite], befehl, args.modell)
                ergebnisse = {zeile["basis"]["ergebnis"], zeile["neu"]["ergebnis"]}
                if NICHT_AUSGEFUEHRT in ergebnisse:
                    zeile["vergleich"] = "keine Entscheidung (eine Seite nicht ausgeführt)"
                elif zeile["basis"]["ergebnis"] == zeile["neu"]["ergebnis"]:
                    zeile["vergleich"] = "gleich"
                elif zeile["neu"]["ergebnis"] == BESTANDEN:
                    zeile["vergleich"] = "besser"
                elif zeile["basis"]["ergebnis"] == BESTANDEN:
                    zeile["vergleich"] = "schlechter"
                else:
                    zeile["vergleich"] = "anders"
                daten["aufgaben"][a["id"]] = zeile
        finally:
            if lauf.returncode == 0:
                subprocess.run(["git", "worktree", "remove", "--force", str(basis_ordner)], cwd=WURZEL, capture_output=True)
    ziel = schreiben("vergleich", daten)
    for aid, z in daten["aufgaben"].items():
        print(f"  {aid:12} Basis: {z['basis']['ergebnis']:16} Neu: {z['neu']['ergebnis']:16} → {z['vergleich']}")
    print(f"\nBeratend, blockiert keinen Merge. Ergebnis in {ziel}")
    return 0


def einfrieren(_: argparse.Namespace) -> int:
    (VERGLEICH / "aufgaben.sha256").write_text(f"{aufgaben_hash()}  aufgaben.json\n", encoding="utf-8")
    print("Aufgabenmenge eingefroren.")
    return 0


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    unter = a.add_subparsers(dest="lauf", required=True)
    for name in ("ausloesen", "vergleich"):
        u = unter.add_parser(name)
        u.add_argument("--ausfuehrer", help="Programm statt `claude`")
        u.add_argument("--modell", help="Modell der Sitzungen")
        u.add_argument("--plugin", help="Ordner des Plugins (Standard: dieses Repository)")
        if name == "ausloesen":
            u.add_argument("--skill", help="nur diesen Skill")
        else:
            u.add_argument("--basis", default="main", help="Vergleichsstand (Standard: main)")
    unter.add_parser("einfrieren")
    args = a.parse_args()
    return {"ausloesen": ausloesen, "vergleich": vergleich, "einfrieren": einfrieren}[args.lauf](args)


if __name__ == "__main__":
    sys.exit(main())
