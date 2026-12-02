#!/usr/bin/env python3
"""Code-Entwurf von einem fremden Sprachmodell holen, nur in einen eigenen Ordner.

Für die Fähigkeit `code-entwurf`: Ein Modell außerhalb von Claude schreibt einen Entwurf, Claude
prüft und korrigiert ihn danach (Skill `team-entwicklung`, Schritt 4). Das Skript schreibt nie
in den Quellbaum des Projekts, sondern nur in den Zielordner:

    <ziel>/auftrag.md        was gesendet wurde (ohne Zugangsdaten)
    <ziel>/antwort.md        die Antwort im Wortlaut
    <ziel>/dateien/<pfad>    je Datei aus der Antwort, Pfad wie vom Modell genannt
    <ziel>/protokoll.json    Modell, Zeit, Verbrauch, Dateiliste

Aufruf (jede Schnittstelle im Format „chat/completions“, zum Beispiel DeepSeek):

    python3 code_entwurf.py --auftrag auftrag.md --ziel docs/entwicklung/<lauf>/entwurf/s1 \\
        --basis-url https://api.example.com --modell <name> --umgebung ENTWURF_API_KEY \\
        [--kontext datei1 datei2 ...] [--max-token 8000] [--trocken]

Der Schlüssel kommt nur aus der genannten Umgebungsvariable. `--trocken` schreibt den Auftrag
und sendet nichts. Nur Standardbibliothek.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

SYSTEM = """Du schreibst einen Code-Entwurf. Ein anderer Entwickler prüft ihn, bevor er übernommen wird.
Regeln:
- Gib jede geänderte oder neue Datei vollständig aus, nie nur Ausschnitte.
- Vor jeder Datei steht eine eigene Zeile `### Datei: <relativer Pfad>`, direkt danach ein Codeblock.
- Ändere keine Tests. Halte dich an die Regeln und den Stil im Kontext.
- Wo du etwas annimmst, markiere es im Code mit `ASSUMPTION:` im Kommentar.
- Am Ende ein Abschnitt `## Offene Punkte` mit allem, was du nicht klären konntest."""

DATEI = re.compile(r"^#{1,6}\s*Datei:\s*`?([^`\n]+?)`?\s*\n+```[^\n]*\n(.*?)\n```", re.M | re.S)


def sicherer_pfad(pfad: str) -> Path | None:
    teil = Path(pfad.strip())
    if teil.is_absolute() or ".." in teil.parts or not teil.parts:
        return None
    return teil


def dateien_aus(antwort: str) -> list[tuple[str, str]]:
    return [(m.group(1).strip(), m.group(2) + "\n") for m in DATEI.finditer(antwort)]


def auftrag_bauen(auftrag: Path, kontext: list[Path]) -> str:
    teile = [auftrag.read_text(encoding="utf-8").strip()]
    for datei in kontext:
        teile.append(f"### Kontext: {datei}\n```\n{datei.read_text(encoding='utf-8', errors='replace')}\n```")
    return "\n\n".join(teile)


def senden(basis: str, schluessel: str, modell: str, text: str, max_token: int, zeitlimit: int) -> dict:
    anfrage = urllib.request.Request(
        basis.rstrip("/") + "/chat/completions",
        data=json.dumps({"model": modell, "max_tokens": max_token, "stream": False, "messages": [
            {"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]}).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {schluessel}"})
    with urllib.request.urlopen(anfrage, timeout=zeitlimit) as antwort:
        return json.loads(antwort.read().decode("utf-8"))


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--auftrag", required=True, type=Path)
    a.add_argument("--ziel", required=True, type=Path)
    a.add_argument("--basis-url", required=True)
    a.add_argument("--modell", required=True)
    a.add_argument("--umgebung", required=True, help="Name der Umgebungsvariable mit dem Schlüssel")
    a.add_argument("--kontext", nargs="*", default=[], type=Path)
    a.add_argument("--max-token", type=int, default=8000)
    a.add_argument("--zeitlimit", type=int, default=600)
    a.add_argument("--trocken", action="store_true")
    args = a.parse_args()

    if args.ziel.exists() and any(args.ziel.iterdir()):
        print(f"Zielordner `{args.ziel}` ist nicht leer. Für jeden Entwurf einen neuen Ordner nehmen.", file=sys.stderr)
        return 2
    schluessel = os.environ.get(args.umgebung)
    if not schluessel and not args.trocken:
        print(f"Umgebungsvariable `{args.umgebung}` ist nicht gesetzt.", file=sys.stderr)
        return 2
    text = auftrag_bauen(args.auftrag, args.kontext)
    args.ziel.mkdir(parents=True, exist_ok=True)
    (args.ziel / "auftrag.md").write_text(f"<!-- System -->\n{SYSTEM}\n\n<!-- Auftrag -->\n{text}\n", encoding="utf-8")
    protokoll = {"modell": args.modell, "basis_url": args.basis_url, "zeit": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                 "kontext": [str(k) for k in args.kontext], "dateien": [], "verworfen": []}
    if args.trocken:
        protokoll["trocken"] = True
        (args.ziel / "protokoll.json").write_text(json.dumps(protokoll, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Trocken: Auftrag in `{args.ziel / 'auftrag.md'}`, nichts gesendet.")
        return 0

    try:
        daten = senden(args.basis_url, schluessel, args.modell, text, args.max_token, args.zeitlimit)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as grund:
        protokoll["fehler"] = str(grund)
        (args.ziel / "protokoll.json").write_text(json.dumps(protokoll, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Anfrage fehlgeschlagen: {grund}", file=sys.stderr)
        return 1
    antwort = ((daten.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    protokoll["verbrauch"] = daten.get("usage")
    protokoll["modell_antwort"] = daten.get("model")
    (args.ziel / "antwort.md").write_text(antwort, encoding="utf-8")
    for pfad, inhalt in dateien_aus(antwort):
        teil = sicherer_pfad(pfad)
        if teil is None:
            protokoll["verworfen"].append(pfad)
            continue
        ziel = args.ziel / "dateien" / teil
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_text(inhalt, encoding="utf-8")
        protokoll["dateien"].append(str(teil))
    (args.ziel / "protokoll.json").write_text(json.dumps(protokoll, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Entwurf in `{args.ziel}`: {len(protokoll['dateien'])} Dateien"
          + (f", verworfen (unsicherer Pfad): {', '.join(protokoll['verworfen'])}" if protokoll["verworfen"] else "")
          + (f", Verbrauch {protokoll['verbrauch']}" if protokoll["verbrauch"] else ""))
    return 0 if antwort else 1


if __name__ == "__main__":
    sys.exit(main())
