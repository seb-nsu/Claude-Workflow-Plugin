#!/usr/bin/env python3
"""Ausschnitt aus TEAM.md für das aktuelle Projekt.

Aufruf im Wurzelverzeichnis des Projekts:
    python3 ansicht.py                     # Workflow und Module aus .claude/workflow.json
    python3 ansicht.py --workflow spiel    # Workflow vorgeben (ohne workflow.json)
    python3 ansicht.py --alles             # ganze TEAM.md

Gibt den Kopf, den Abschnitt des Workflows und die zugeschalteten Module aus. Für jedes
nicht zugeschaltete Modul steht eine Zeile mit Zweck und Rollennamen da, damit `wer`
darauf hinweisen kann. Ohne workflow.json und ohne --workflow kommt nur der Kopf mit der
Bitte, nach Produkt oder Spiel zu fragen. Ändert nichts. Nur Standardbibliothek.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

TEAM = Path(__file__).resolve().parent.parent / "TEAM.md"
WORKFLOW = re.compile(r"^## Workflow `([a-z]+)`", re.M)
MODUL = re.compile(r"^### Modul `([a-z]+)`: (.+?) \(\d+\)$", re.M)
ROLLE = re.compile(r"^\| `([a-z0-9-]+)` \|", re.M)
TEIL = re.compile(r"Teil-Plugin `(workflow-[a-z]+)`")


def teile(text: str) -> tuple[str, dict[str, str], dict[str, tuple[str, str]], str]:
    """Kopf, Workflows {name: abschnitt}, Module {name: (zweck, abschnitt)}, Schluss."""
    erster = WORKFLOW.search(text)
    module_start = text.index("## Module")
    kopf = text[: erster.start()] if erster else text[:module_start]
    workflows: dict[str, str] = {}
    treffer = list(WORKFLOW.finditer(text[:module_start]))
    for i, t in enumerate(treffer):
        ende = treffer[i + 1].start() if i + 1 < len(treffer) else module_start
        workflows[t.group(1)] = text[t.start():ende]
    rest = text[module_start:]
    module: dict[str, tuple[str, str]] = {}
    mt = list(MODUL.finditer(rest))
    schluss_start = len(rest)
    if mt:
        # Der Schluss beginnt nach der letzten Tabellenzeile des letzten Moduls.
        letzter = rest[mt[-1].end():]
        tabelle = list(re.finditer(r"^\|.*\|$", letzter, re.M))
        ende = tabelle[-1].end() if tabelle else 0
        schluss_start = mt[-1].end() + ende
    for i, t in enumerate(mt):
        ende = mt[i + 1].start() if i + 1 < len(mt) else schluss_start
        module[t.group(1)] = (t.group(2), rest[t.start():ende])
    return kopf, workflows, module, rest[schluss_start:]


def konfig_lesen() -> tuple[dict | None, str]:
    datei = Path.cwd() / ".claude" / "workflow.json"
    if not datei.exists():
        return None, "keine `.claude/workflow.json`"
    try:
        daten = json.loads(datei.read_text(encoding="utf-8"))
    except (OSError, ValueError) as fehler:
        return None, f"`.claude/workflow.json` nicht lesbar ({fehler})"
    return (daten if isinstance(daten, dict) else None), "`.claude/workflow.json` ist kein Objekt"


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--workflow", choices=("produkt", "spiel"))
    a.add_argument("--alles", action="store_true")
    args = a.parse_args()
    text = TEAM.read_text(encoding="utf-8")
    if args.alles:
        print(text)
        return 0
    kopf, workflows, module, schluss = teile(text)
    konfig, grund = konfig_lesen()
    workflow = args.workflow or (konfig or {}).get("workflow") or ("produkt" if konfig is not None else None)
    if workflow not in workflows:
        print(kopf.rstrip())
        print(f"\nKein Workflow bekannt ({grund}). Frage, ob es um ein Produkt oder ein Spiel geht, "
              "und rufe dann mit `--workflow produkt` oder `--workflow spiel` erneut auf.")
        return 0
    gewaehlt = [m for m in (konfig or {}).get("module", []) if isinstance(m, str)]
    print(kopf.rstrip(), end="\n\n")
    print(f"Ausschnitt für dieses Projekt: Workflow `{workflow}`, Module: "
          f"{', '.join(f'`{m}`' for m in gewaehlt) or 'keine'}. Ganze Übersicht: `--alles`.\n")
    print(workflows[workflow].rstrip(), end="\n\n")
    unbekannt = [m for m in gewaehlt if m not in module]
    if unbekannt:
        print(f"Unbekannte Module in workflow.json: {', '.join(unbekannt)}.\n")
    for name in gewaehlt:
        if name in module:
            print(module[name][1].rstrip(), end="\n\n")
    aus = [m for m in module if m not in gewaehlt]
    if aus:
        print("## Nicht zugeschaltete Module\n")
        for name in aus:
            zweck, abschnitt = module[name]
            teil = TEIL.search(abschnitt)
            plugin = f" (Plugin `{teil.group(1)}`)" if teil else ""
            print(f"- `{name}`: {zweck}{plugin}. Rollen: {', '.join(ROLLE.findall(abschnitt))}")
        print()
    print(schluss.strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
