#!/usr/bin/env python3
"""Verlauf einer Claude-Code-Sitzung auswerten: Skills, Rollen, Hooks, Fehler mit Zeile.

Für den Skill `sitzung-auswerten`. Liest die Verlaufsdatei einer Sitzung (JSONL, eine Zeile
je Ereignis) und schreibt eine Zeitleiste in Markdown. Jeder Eintrag nennt die Zeile der
Verlaufsdatei als Beleg.

Ausgegeben werden nur Namen und Kennzahlen: Aufträge des Menschen gekürzt, aufgerufene
Skills und Slash-Befehle, gestartete Rollen, Hooks mit Ergebnis, Fehler von Werkzeugen
gekürzt, Zahl der Werkzeugaufrufe. Dateiinhalte, Ausgaben von Werkzeugen und Denktext
nicht. E-Mail-Adressen, Schlüssel und Pfade unter dem Home-Ordner werden ersetzt. Die
Ausgabe ist trotzdem vor einer Weitergabe nach außen zu lesen.

Aufruf:

    python3 sitzung_auswerten.py <verlauf.jsonl> [--skill <name>] [--ziel <datei.md>]
    python3 sitzung_auswerten.py --liste [<projektordner>]

Die Verlaufsdateien liegen unter ~/.claude/projects/<Projektpfad mit - statt />/<id>.jsonl;
Rollen einer Sitzung stehen unter <id>/subagents/; das Skript wertet sie mit aus, je Rolle
eine eigene Zeitleiste. `--liste` zeigt die
letzten Sitzungen eines Projekts. Nur Standardbibliothek.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path

KUERZE = 160
GEHEIM = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "<adresse>"),
    (re.compile(r"\b(sk|pk|ghp|gho|ghs|github_pat|xox[abp]|AKIA)[-_A-Za-z0-9]{12,}"), "<schlüssel>"),
    (re.compile(r"\b[A-Za-z0-9+/_-]{40,}\b"), "<langer-wert>"),
    (re.compile(r"(/home/|/Users/|C:\\\\Users\\\\)[^/\\\s\"']+"), r"\1<name>"),
]
BEFEHL = re.compile(r"<command-name>/?([^<]+)</command-name>")
ROLLEN_WERKZEUGE = ("Agent", "Task")


def maskieren(text: str, laenge: int = KUERZE) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    for muster, ersatz in GEHEIM:
        text = muster.sub(ersatz, text)
    return text if len(text) <= laenge else text[: laenge - 1] + "…"


def text_aus(inhalt) -> str:
    if isinstance(inhalt, str):
        return inhalt
    if isinstance(inhalt, list):
        return " ".join(text_aus(b.get("text", b.get("content", ""))) if isinstance(b, dict) else str(b) for b in inhalt)
    return ""


def lesen(datei: Path) -> list[tuple[int, dict]]:
    ereignisse = []
    for nummer, zeile in enumerate(datei.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
        try:
            ereignisse.append((nummer, json.loads(zeile)))
        except json.JSONDecodeError:
            continue
    return ereignisse


def auswerten(ereignisse: list[tuple[int, dict]], skill: str | None = None) -> dict:
    ergebnis: dict = {"zeitleiste": [], "werkzeuge": collections.Counter(), "fehler": 0,
                      "gelistet": set(), "skill": skill, "skill_gelistet": None}
    namen: dict[str, str] = {}
    for nummer, e in ereignisse:
        art = e.get("type")
        zeit = (e.get("timestamp") or "")[11:19]
        if art == "attachment":
            anhang = e.get("attachment") or {}
            typ = anhang.get("type", "")
            if typ == "skill_listing":
                inhalt = anhang.get("content", "")
                ergebnis["gelistet"] |= set(re.findall(r"^- ([\w-]+(?::[\w-]+)*)(?=[: (])", inhalt, re.M))
            elif typ.startswith("hook") and typ != "hook_additional_context":
                code = anhang.get("exitCode")
                if typ != "hook_success" or code not in (0, None):
                    meldung = maskieren(str(anhang.get("stderr") or anhang.get("content") or ""))
                    ergebnis["zeitleiste"].append((nummer, zeit, "hook",
                        f"{anhang.get('hookEvent', '?')} `{anhang.get('hookName', '?')}`: {typ}, Code {code}. {meldung}".strip()))
            elif typ == "queued_command":
                ergebnis["zeitleiste"].append((nummer, zeit, "mensch", maskieren(str(anhang.get("prompt", "")))))
            continue
        nachricht = e.get("message") or {}
        inhalt = nachricht.get("content")
        if art == "user":
            if isinstance(inhalt, str):
                treffer = BEFEHL.search(inhalt)
                if treffer:
                    ergebnis["zeitleiste"].append((nummer, zeit, "befehl", f"/{treffer.group(1).strip()}"))
                elif not inhalt.startswith("<"):
                    ergebnis["zeitleiste"].append((nummer, zeit, "mensch", maskieren(inhalt)))
                continue
            for block in inhalt or []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "text" and not block.get("text", "").startswith("<"):
                    ergebnis["zeitleiste"].append((nummer, zeit, "mensch", maskieren(block["text"])))
                if block.get("type") == "tool_result" and block.get("is_error"):
                    ergebnis["fehler"] += 1
                    werkzeug = namen.get(block.get("tool_use_id", ""), "?")
                    text = maskieren(text_aus(block.get("content")))
                    art_fehler = "abgelehnt" if re.search(r"hook|blocked|abgelehnt|denied", text, re.I) else "fehler"
                    ergebnis["zeitleiste"].append((nummer, zeit, art_fehler, f"`{werkzeug}`: {text}"))
        elif art == "assistant":
            for block in inhalt or []:
                if not isinstance(block, dict) or block.get("type") != "tool_use":
                    continue
                name = block.get("name", "?")
                namen[block.get("id", "")] = name
                ergebnis["werkzeuge"][name] += 1
                eingabe = block.get("input") or {}
                if name == "Skill":
                    ergebnis["zeitleiste"].append((nummer, zeit, "skill", f"`{eingabe.get('skill', '?')}`"))
                elif name in ROLLEN_WERKZEUGE:
                    rolle = eingabe.get("subagent_type", "general-purpose")
                    zusatz = ", ".join(f"{k}={eingabe[k]}" for k in ("model", "isolation") if eingabe.get(k))
                    ergebnis["zeitleiste"].append((nummer, zeit, "rolle",
                        f"`{rolle}`: {maskieren(str(eingabe.get('description', '')), 80)}" + (f" ({zusatz})" if zusatz else "")))
    if skill:
        kurz = skill.split(":")[-1]
        ergebnis["skill_gelistet"] = any(g.split(":")[-1] == kurz for g in ergebnis["gelistet"]) if ergebnis["gelistet"] else None
    return ergebnis


def bericht(datei: Path, ergebnis: dict) -> str:
    zeilen = [f"# Auswertung der Sitzung `{datei.stem}`", ""]
    if ergebnis["skill"]:
        kurz = ergebnis["skill"].split(":")[-1]
        aufrufe = [z for z in ergebnis["zeitleiste"] if z[2] in ("skill", "befehl") and z[3].strip("`/").split(":")[-1] == kurz]
        gelistet = {True: "ja", False: "nein", None: "nicht feststellbar (keine Skill-Liste im Verlauf)"}[ergebnis["skill_gelistet"]]
        zeilen += [f"## Skill `{ergebnis['skill']}`", "",
                   f"- in der Skill-Liste der Sitzung: {gelistet}",
                   f"- aufgerufen: {len(aufrufe)}-mal" + (f" (Zeilen {', '.join(str(z[0]) for z in aufrufe)})" if aufrufe else ""),
                   ""]
    zeilen += ["## Zeitleiste", "", "| Zeile | Zeit | Art | Was |", "| --- | --- | --- | --- |"]
    for nummer, zeit, art, was in ergebnis["zeitleiste"]:
        zeilen.append(f"| {nummer} | {zeit} | {art} | {was.replace('|', '/')} |")
    zeilen += ["", "## Werkzeuge", "", f"Fehler und Ablehnungen: {ergebnis['fehler']}", ""]
    for name, anzahl in ergebnis["werkzeuge"].most_common():
        zeilen.append(f"- `{name}`: {anzahl}")
    zeilen += ["", "Erzeugt von sitzung_auswerten.py. Geheimnisse sind ersetzt, so gut ein Muster das kann; "
               "vor einer Weitergabe nach außen lesen."]
    return "\n".join(zeilen) + "\n"


def rollen_berichte(verlauf: Path) -> str:
    """Verläufe der Rollen dieser Sitzung (<id>/subagents/*.jsonl), je Rolle eine Zeitleiste."""
    teile = []
    for datei in sorted((verlauf.parent / verlauf.stem / "subagents").glob("*.jsonl")):
        meta = datei.with_suffix(".meta.json")
        try:
            angaben = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
        except json.JSONDecodeError:
            angaben = {}
        ergebnis = auswerten(lesen(datei))
        teile += ["", f"## Rolle `{angaben.get('agentType', datei.stem)}` ({datei.name})", "",
                  f"Modell: {angaben.get('model', 'unbekannt')}. Fehler und Ablehnungen: {ergebnis['fehler']}.", "",
                  "| Zeile | Zeit | Art | Was |", "| --- | --- | --- | --- |"]
        teile += [f"| {n} | {z} | {a} | {w.replace('|', '/')} |" for n, z, a, w in ergebnis["zeitleiste"]]
    return "\n".join(teile) + ("\n" if teile else "")


def liste(ordner: Path) -> int:
    dateien = sorted(ordner.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)[:10]
    if not dateien:
        print(f"Keine Sitzungen unter {ordner}.")
        return 2
    for datei in dateien:
        print(f"{datei}  ({datei.stat().st_size // 1024} KB)")
    return 0


def main(argv: list[str] | None = None) -> int:
    teil = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    teil.add_argument("verlauf", nargs="?", type=Path)
    teil.add_argument("--skill")
    teil.add_argument("--ziel", type=Path)
    teil.add_argument("--liste", action="store_true")
    args = teil.parse_args(argv)
    if args.liste:
        projekt = (args.verlauf or Path.cwd()).resolve()
        return liste(Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(projekt)))
    if not args.verlauf or not args.verlauf.is_file():
        print("Verlaufsdatei fehlt. Mit --liste die letzten Sitzungen des Projekts anzeigen.")
        return 2
    text = bericht(args.verlauf, auswerten(lesen(args.verlauf), args.skill))
    text += rollen_berichte(args.verlauf)
    if args.ziel:
        args.ziel.parent.mkdir(parents=True, exist_ok=True)
        args.ziel.write_text(text, encoding="utf-8")
        print(f"Auswertung liegt in {args.ziel}.")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
