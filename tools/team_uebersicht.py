#!/usr/bin/env python3
"""Erzeugt skills/wer/TEAM.md aus den Kopfzeilen der Rollendateien unter agents/.

Aufruf:
    python3 tools/team_uebersicht.py            # Übersicht neu schreiben
    python3 tools/team_uebersicht.py --pruefen  # nur prüfen, Fehlercode 1 bei Abweichung

Geprüft wird außerdem, dass jede Rolle die Pflichtfelder hat, dass Namen und Kürzel
eindeutig sind und dass die Rollensets nur vorhandene Rollen als vorhanden ausweisen.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
ROLLEN = WURZEL / "agents"
# Rollen der Module und des Spiel-Workflows liegen in Teil-Plugins unter plugins/<name>/agents/.
# Eine Sitzung lädt nur die Rollen der Plugins, die installiert und aktiv sind; das hält die
# Rollenliste klein. Angesprochen werden sie als <plugin>:<rolle>.
TEIL_PLUGINS = {"spiel": "workflow-spiel", "godot": "workflow-spiel", "ki": "workflow-ki",
                "app": "workflow-app", "finanzen": "workflow-finanzen",
                "betrieb": "workflow-betrieb"}
RUHEND = "workflow-ruhend"


def rollen_pfade() -> list[Path]:
    """Alle Rollendateien: Kern unter agents/, Teil-Plugins unter plugins/workflow-*/agents/."""
    return sorted([*ROLLEN.glob("*.md"), *WURZEL.glob("plugins/workflow-*/agents/*.md")], key=lambda p: p.name)


def plugin_von(pfad: Path) -> str:
    return pfad.parent.parent.name if pfad.parent.parent.parent.name == "plugins" else "workflow"
ZIEL = WURZEL / "skills" / "wer" / "TEAM.md"
PFLICHT = ("name", "description", "tools", "kuerzel", "phase", "set", "workflow", "schreibt", "schreibrecht", "quelle")
SCHREIBRECHTE = ("notizen", "tests", "code", "doku")
# Alle Phasen, die eine Rolle nennen darf.
PHASEN = ("erkundung", "konzept", "backlog", "entwicklung", "abnahme", "pilot", "review", "nachziehen",
          "design", "balancing", "produktion")
WORKFLOW_WERTE = ("produkt", "spiel", "modul")
# Sets, die ein Projekt als Modul zuschaltet, mit Kurzbeschreibung.
MODULE = {
    "ki": "KI-Funktionen, Datenpipelines, RAG, Agenten, MCP",
    "app": "Mobile Apps und Desktop-Apps",
    "finanzen": "Fachsichten Controlling, Cloud-Kosten, Finanzmodell, Wertpapieranalyse, Zahlungen",
    "betrieb": "Performance, CI und Auslieferung, Zuverlässigkeit, Datensicherung, Störungen",
    "godot": "Spiele mit der Godot-Engine",
}


def kopf_lesen(pfad: Path) -> dict[str, str]:
    text = pfad.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{pfad.name}: Kopfzeilen fehlen")
    ende = text.find("\n---", 4)
    if ende == -1:
        raise ValueError(f"{pfad.name}: Kopfzeilen nicht abgeschlossen")
    kopf: dict[str, str] = {}
    for nummer, zeile in enumerate(text[4:ende].splitlines(), start=2):
        if not zeile.strip():
            continue
        if ":" not in zeile:
            raise ValueError(f"{pfad.name} Zeile {nummer}: kein 'schluessel: wert'")
        schluessel, wert = zeile.split(":", 1)
        wert = wert.strip()
        if wert.startswith('"'):
            wert = json.loads(wert)
        elif ": " in wert or wert.endswith(":"):
            # Ein unmaskierter Doppelpunkt mit Leerzeichen bricht YAML.
            raise ValueError(
                f"{pfad.name} Zeile {nummer}: Wert mit ': ' muss in Anführungszeichen stehen"
            )
        kopf[schluessel.strip()] = wert
    return kopf


def rollen_laden() -> tuple[list[dict[str, str]], list[str]]:
    fehler: list[str] = []
    rollen: list[dict[str, str]] = []
    for pfad in rollen_pfade():
        try:
            kopf = kopf_lesen(pfad)
        except ValueError as grund:
            fehler.append(str(grund))
            continue
        for feld in PFLICHT:
            if not kopf.get(feld):
                fehler.append(f"{pfad.name}: Feld '{feld}' fehlt")
        if kopf.get("name") != pfad.stem:
            fehler.append(f"{pfad.name}: name '{kopf.get('name')}' passt nicht zum Dateinamen")
        for phase in (p.strip() for p in kopf.get("phase", "").split(",")):
            if phase and phase not in PHASEN:
                fehler.append(f"{pfad.name}: unbekannte Phase '{phase}'")
        for wert in (w.strip() for w in kopf.get("workflow", "").split(",")):
            if wert and wert not in WORKFLOW_WERTE:
                fehler.append(f"{pfad.name}: unbekannter Workflow '{wert}'")
        if kopf.get("workflow", "").strip() == "modul" and kopf.get("set") not in MODULE:
            fehler.append(f"{pfad.name}: workflow 'modul' braucht ein Set aus {sorted(MODULE)}")
        if kopf.get("schreibrecht") and kopf["schreibrecht"] not in SCHREIBRECHTE:
            fehler.append(f"{pfad.name}: unbekanntes Schreibrecht '{kopf['schreibrecht']}'")
        kopf["plugin"] = plugin_von(pfad)
        if kopf["plugin"] != RUHEND and kopf["plugin"] != TEIL_PLUGINS.get(kopf.get("set", ""), "workflow"):
            fehler.append(f"{pfad.name}: liegt in {kopf['plugin']}, gehört nach "
                          f"{TEIL_PLUGINS.get(kopf.get('set', ''), 'workflow')}")
        rollen.append(kopf)
    for feld in ("name", "kuerzel"):
        werte = [r.get(feld, "") for r in rollen]
        for doppelt in sorted({w for w in werte if w and werte.count(w) > 1}):
            fehler.append(f"{feld} '{doppelt}' ist mehrfach vergeben")
    return rollen, fehler


def rollensets_pruefen(namen: set[str]) -> list[str]:
    """Rollen in Backticks in der ersten Tabellenspalte müssen vorhanden sein."""
    fehler: list[str] = []
    for pfad in sorted(WURZEL.glob("skills/*/rollensets/*.md")):
        for zeile in pfad.read_text(encoding="utf-8").splitlines():
            treffer = re.match(r"\|\s*`([a-z0-9-]+)`\s*\|", zeile)
            if treffer and treffer.group(1) not in namen:
                fehler.append(f"{pfad.relative_to(WURZEL)}: Rolle '{treffer.group(1)}' gibt es nicht")
    return fehler


def zelle(text: str) -> str:
    return text.replace("|", "\\|")


# Je Workflow die Phasen in Reihenfolge: (Phase der Rollen, Überschrift, Skill, Übergabe).
WORKFLOWS = {
    "produkt": {
        "titel": "Produktentwicklung",
        "phasen": [
            ("erkundung", "Erkundung", "team-erkundung", "Empfehlung: weiter, Stopp oder Kurswechsel"),
            ("konzept", "Konzept", "team-konzept", "Konzept, offene Fragen"),
            ("backlog", "Backlog", "team-backlog", "Backlog, Arbeitspakete, Startauftrag"),
            ("entwicklung", "Entwicklung", "team-entwicklung", "Pull Request mit Checkliste"),
            ("abnahme", "Abnahme", "team-abnahme", "Abnahmebericht, Merge"),
            ("pilot", "Pilot", "team-pilot", "Befunde echter Nutzer"),
            ("review", "Stand-Review", "review-team", "Bericht, Arbeitspakete"),
            ("nachziehen", "Nachziehen", "nachziehen", "Lessons Learned, Vorschläge"),
        ],
        "rueckwege": [("abnahme", "entwicklung", "nicht abgenommen"), ("pilot", "backlog", "Befunde ändern das nächste Release"),
                      ("review", "entwicklung", "Arbeitspakete"), ("nachziehen", "erkundung", "Lessons Learned")],
    },
    "spiel": {
        "titel": "Spieleentwicklung",
        "phasen": [
            ("design", "Design", "spiel-design", "Design-Dokument, Spezifikation mit Regel-IDs"),
            ("balancing", "Balancing", "spiel-balancing", "Begründete Startwerte, Simulationsbericht"),
            ("produktion", "Produktion", "spiel-produktion", "Geprüfte Grafiken, Ton, Texte"),
            ("entwicklung", "Einbau", "team-entwicklung", "Pull Request mit Checkliste"),
            ("abnahme", "Abnahme", "team-abnahme", "Abnahmebericht, Merge"),
            ("pilot", "Spieltest", "team-pilot", "Befunde echter Spieler"),
            ("review", "Stand-Review", "review-team", "Bericht, Arbeitspakete"),
            ("nachziehen", "Nachziehen", "nachziehen", "Lessons Learned, Vorschläge"),
        ],
        "rueckwege": [("abnahme", "entwicklung", "nicht abgenommen"), ("pilot", "balancing", "Werte nachstellen"),
                      ("review", "entwicklung", "Arbeitspakete"), ("nachziehen", "design", "Lessons Learned")],
    },
}


def liste(wert: str) -> list[str]:
    return [w.strip() for w in wert.split(",") if w.strip()]


def rollen_der_phase(rollen: list[dict[str, str]], phase: str, workflow: str | None = None) -> list[str]:
    """Rollen einer Phase; mit workflow nur die Kernrollen dieses Workflows (ohne Module)."""
    return [r["name"] for r in rollen
            if phase in liste(r["phase"]) and (workflow is None or workflow in liste(r["workflow"]))]


def diagramm(rollen: list[dict[str, str]], workflow: str) -> list[str]:
    """Mermaid-Diagramm eines Workflows: Phasen mit Skill, Kernrollen und Übergaben."""
    daten = WORKFLOWS[workflow]
    zeilen = ["```mermaid", "flowchart TB"]
    for phase, titel, skill, _ in daten["phasen"]:
        namen = "<br/>".join(rollen_der_phase(rollen, phase, workflow)) or "–"
        zeilen.append(f'  {phase}["{titel.upper()}<br/>/workflow:{skill}<br/>———<br/>{namen}"]')
    phasen = daten["phasen"]
    for (von, _, _, uebergabe), (nach, _, _, _) in zip(phasen, phasen[1:]):
        zeilen.append(f'  {von} -->|"{uebergabe}"| {nach}')
    for von, nach, text in daten["rueckwege"]:
        zeilen.append(f'  {von} -.->|"{text}"| {nach}')
    zeilen.append("```")
    return zeilen


def rollenzeile(r: dict[str, str]) -> str:
    return (f"| `{r['name']}` | {r['kuerzel']} | {r['phase']} | {zelle(r['description'])} "
            f"| {r['schreibt']} | {zelle(r['quelle'].split('@')[0])} |")


KOPF = ["| Rolle | Kürzel | Phasen | Wofür | Schreibt | Quelle |", "| --- | --- | --- | --- | --- | --- |"]


def teil_hinweis(plugins: set[str]) -> list[str]:
    teile = sorted(p for p in plugins if p != "workflow")
    if not teile:
        return []
    namen = ", ".join(f"`{p}`" for p in teile)
    return [f"Rollen aus dem Teil-Plugin {namen} (installieren mit `/plugin install {teile[0]}@seb-nsu`) "
            f"heißen `{teile[0]}:<rolle>`, die übrigen `workflow:<rolle>`.", ""]


def uebersicht(rollen: list[dict[str, str]]) -> str:
    zeilen = [
        "# Team",
        "",
        "<!-- Erzeugt von tools/team_uebersicht.py aus agents/*.md und plugins/workflow-*/agents/*.md. Nicht von Hand bearbeiten. -->",
        "",
        f"{len(rollen)} Rollen in zwei Workflows und {len(MODULE)} Modulen. Jede Rolle lässt sich auf drei",
        "Ebenen nutzen: einzeln ansprechen („lass den `pricing-analyst` …“), über den Team-Skill",
        "einer Phase oder im ganzen Workflow. Welchen Workflow und welche Module ein Projekt",
        "nutzt, steht in seiner `.claude/workflow.json` (`workflow`, `module`).",
        "",
    ]
    for name, daten in WORKFLOWS.items():
        kern = [r for r in rollen if name in liste(r["workflow"])]
        zeilen += [
            f"## Workflow `{name}`: {daten['titel']}",
            "",
            "Durchgezogene Pfeile sind Übergaben, gestrichelte Rückwege. In jedem Kasten stehen",
            "der Skill der Phase und die Kernrollen; Rollen aus Modulen kommen je Projekt dazu.",
            "",
            *diagramm(rollen, name),
            "",
            f"### Kernrollen ({len(kern)})",
            "",
            *teil_hinweis({r["plugin"] for r in kern}),
            *KOPF,
            *[rollenzeile(r) for r in sorted(kern, key=lambda r: (r["set"] != "fest", r["set"], r["name"]))],
            "",
        ]
    zeilen += ["## Module", ""]
    for modul, text in MODULE.items():
        dabei = [r for r in rollen if r["set"] == modul]
        zeilen += [f"### Modul `{modul}`: {text} ({len(dabei)})", "", *teil_hinweis({r["plugin"] for r in dabei}), *KOPF,
                   *[rollenzeile(r) for r in sorted(dabei, key=lambda r: r["name"])], ""]
    zeilen += [
        "Rollen mit Set `fest` sind in jedem Team dabei. Welche Rollen zu welcher Art Projekt",
        "passen, steht unter `rollensets/` im Skill `review-team`.",
        "",
    ]
    return "\n".join(zeilen)


def main() -> int:
    rollen, fehler = rollen_laden()
    fehler += rollensets_pruefen({r.get("name", "") for r in rollen})
    if fehler:
        print("\n".join(fehler))
        return 1
    text = uebersicht(rollen)
    if "--pruefen" in sys.argv:
        if not ZIEL.exists() or ZIEL.read_text(encoding="utf-8") != text:
            print("skills/wer/TEAM.md ist nicht aktuell. Bitte tools/team_uebersicht.py ausführen.")
            return 1
        print(f"TEAM.md aktuell, {len(rollen)} Rollen.")
        return 0
    ZIEL.write_text(text, encoding="utf-8")
    print(f"skills/wer/TEAM.md geschrieben, {len(rollen)} Rollen.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
