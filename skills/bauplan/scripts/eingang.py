#!/usr/bin/env python3
"""Eingangsprüfung: Hat das Projekt, was ein Team für die gewählte Phase braucht?

Aufruf im Wurzelverzeichnis des Projekts:
    python3 eingang.py --phase entwicklung
    python3 eingang.py --phase abnahme --ids R1-03 R1-04
    python3 eingang.py --phase review --json

Fehlercode 0: bereit (Warnungen möglich). Fehlercode 1: mindestens ein Fehler; das Team
startet nicht, bevor er behoben ist. Nur Standardbibliothek.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import katalog as kat  # noqa: E402

PHASEN = ("erkundung", "konzept", "backlog", "entwicklung", "abnahme", "pilot", "review", "nachziehen",
          "design", "balancing", "produktion")
# Phasen, die vor dem ersten Code liegen: fehlende Grundlagen sind dort nur Warnungen.
FRUEH = ("erkundung", "konzept", "design")
WORKFLOWS = ("produkt", "spiel")
MODULE = ("ki", "app", "finanzen", "betrieb", "godot", "erkundung", "konzept", "backlog", "web", "spiel", "pilot",
          "pflege", "pruefung", "entwicklung")
REGELN = re.compile(r"^#{2,3}\s.*(Leitplanken|Regeln|Arbeitsweise|Grenzen|Konventionen|Qualität)", re.I | re.M)
TEAM = re.compile(r"^##\s+Team\s*$", re.M)
KRITERIEN = re.compile(r"akzeptanz|kriteri|acceptance", re.I)
SCHLUESSEL = {
    "pruefbefehl": str, "vor_commit": str, "vor_commit_sekunden": (int, float), "backlog": str,
    "kriterien": str, "konzept": str, "notizordner": str, "schreibpfade": dict, "gesperrt": list,
    "graph": dict, "rueckverfolgung": str,
    "workflow": str, "module": list, "id_muster": str, "phasen": dict, "faehigkeiten": dict, "anleitungen": dict,
    "strenge": str, "rollen_stufen": dict, "messbefehl": str,
}
AUFWAND = ("low", "medium", "high", "xhigh", "max")
FREMD = re.compile(r"gpt|codex|gemini|o[0-9]|llama|mistral|grok", re.I)
SCHREIBPFAD_SCHLUESSEL_FEST = {"notizen", "tests", "doku"}


class Pruefung:
    def __init__(self) -> None:
        self.eintraege: list[dict[str, str]] = []

    def ok(self, punkt: str, text: str) -> None:
        self.eintraege.append({"art": "ok", "punkt": punkt, "text": text})

    def warnung(self, punkt: str, text: str, abhilfe: str) -> None:
        self.eintraege.append({"art": "warnung", "punkt": punkt, "text": text, "abhilfe": abhilfe})

    def fehler(self, punkt: str, text: str, abhilfe: str) -> None:
        self.eintraege.append({"art": "fehler", "punkt": punkt, "text": text, "abhilfe": abhilfe})

    def melden(self, schwer: bool, punkt: str, text: str, abhilfe: str) -> None:
        (self.fehler if schwer else self.warnung)(punkt, text, abhilfe)

    @property
    def fehlerzahl(self) -> int:
        return sum(1 for e in self.eintraege if e["art"] == "fehler")


def dateien() -> list[str]:
    try:
        return subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True).stdout.splitlines()
    except (OSError, subprocess.CalledProcessError):
        return [str(p) for p in Path(".").rglob("*") if p.is_file() and ".git" not in p.parts]


def claude_md(p: Pruefung, phase: str) -> str:
    namen = [d.name for d in Path(".").iterdir() if d.is_file() and d.name.lower() == "claude.md"]
    if "CLAUDE.md" in namen:
        p.ok("CLAUDE.md", "vorhanden")
        return Path("CLAUDE.md").read_text(encoding="utf-8")
    if namen:
        p.fehler("CLAUDE.md", f"Die Datei heißt `{namen[0]}`. Auf Systemen, die Groß- und Kleinschreibung "
                 "unterscheiden, wird sie nicht geladen.", f"`git mv {namen[0]} CLAUDE.md`")
        return Path(namen[0]).read_text(encoding="utf-8")
    p.melden(phase not in FRUEH, "CLAUDE.md", "fehlt",
             "`/workflow:projekt-einrichten` legt sie nach Vorlage an.")
    return ""


def phasen_pruefen(phasen: dict) -> list[str]:
    """Einstellungen je Phase: false schaltet ab, sonst modell, aufwand, denken."""
    probleme = []
    for name, wert in phasen.items():
        if name.startswith("_"):
            continue
        if name not in PHASEN:
            probleme.append(f"`phasen.{name}`: unbekannte Phase")
        elif isinstance(wert, bool):
            continue
        elif not isinstance(wert, dict):
            probleme.append(f"`phasen.{name}` muss false oder ein Objekt mit stufe, modell, aufwand, denken, strenge sein")
        else:
            for schluessel in wert:
                if schluessel not in ("stufe", "modell", "aufwand", "denken", "aktiv", "strenge"):
                    probleme.append(f"`phasen.{name}.{schluessel}`: unbekannter Schlüssel")
            if wert.get("stufe") is not None and not isinstance(wert["stufe"], str):
                probleme.append(f"`phasen.{name}.stufe` muss der Name einer Stufe aus dem Katalog sein")
            modell = wert.get("modell")
            if modell is not None and (not isinstance(modell, str) or not modell.strip()):
                probleme.append(f"`phasen.{name}.modell` muss ein Modellname sein")
            elif modell and FREMD.search(modell):
                probleme.append(f"`phasen.{name}.modell`: `{modell}` ist kein Claude-Modell. Rollen in Claude Code "
                                "laufen nur auf Claude-Modellen (sonnet, opus, haiku, fable oder eine Modell-ID)")
            if wert.get("aufwand") is not None and wert["aufwand"] not in AUFWAND:
                probleme.append(f"`phasen.{name}.aufwand` muss einer von {', '.join(AUFWAND)} sein")
            for schluessel in ("denken", "aktiv"):
                if wert.get(schluessel) is not None and not isinstance(wert[schluessel], bool):
                    probleme.append(f"`phasen.{name}.{schluessel}` muss true oder false sein")
            if wert.get("strenge") is not None and wert["strenge"] not in kat.STRENGE:
                probleme.append(f"`phasen.{name}.strenge` muss eine von {', '.join(kat.STRENGE)} sein")
    return probleme


def abgeschaltet(konfig: dict) -> list[str]:
    aus = []
    for phase in PHASEN:
        wert = (konfig.get("phasen") or {}).get(phase)
        if wert is False or (isinstance(wert, dict) and wert.get("aktiv") is False):
            aus.append(phase)
    return aus


def faehigkeiten_pruefen(wert: dict) -> list[str]:
    probleme = []
    for phase, liste in wert.items():
        if phase.startswith("_"):
            continue
        if phase not in PHASEN:
            probleme.append(f"`faehigkeiten.{phase}`: unbekannte Phase")
        elif not isinstance(liste, list) or not all(isinstance(f, str) for f in liste):
            probleme.append(f"`faehigkeiten.{phase}` muss eine Liste von Fähigkeiten sein")
    return probleme


def konfig_lesen(p: Pruefung) -> dict:
    datei = Path(".claude/workflow.json")
    if not datei.exists():
        p.warnung(".claude/workflow.json", "fehlt. Es gelten die Standard-Schreibbereiche, und vor Commits "
                  "läuft kein Prüfbefehl.", "`/workflow:projekt-einrichten` legt sie an.")
        return {}
    try:
        konfig = json.loads(datei.read_text(encoding="utf-8"))
    except json.JSONDecodeError as grund:
        p.fehler(".claude/workflow.json", f"kein gültiges JSON ({grund})", "Datei korrigieren.")
        return {}
    if not isinstance(konfig, dict):
        p.fehler(".claude/workflow.json", "muss ein Objekt sein", "Datei korrigieren.")
        return {}
    probleme = []
    for schluessel, wert in konfig.items():
        if schluessel.startswith("_"):
            continue
        if schluessel not in SCHLUESSEL:
            probleme.append(f"unbekannter Schlüssel `{schluessel}`")
        elif not isinstance(wert, SCHLUESSEL[schluessel]):
            probleme.append(f"`{schluessel}` hat den falschen Typ")
    for name, muster in (konfig.get("schreibpfade") or {}).items():
        if not isinstance(muster, list) or not all(isinstance(m, str) for m in muster):
            probleme.append(f"`schreibpfade.{name}` muss eine Liste von Mustern sein")
    for eintrag in konfig.get("gesperrt") or []:
        if not (isinstance(eintrag, str) or (isinstance(eintrag, dict) and isinstance(eintrag.get("pfad"), str))):
            probleme.append("`gesperrt` erwartet Muster oder Objekte mit `pfad` und optional `hinweis`")
    if isinstance(konfig.get("strenge"), str) and konfig["strenge"] not in kat.STRENGE:
        probleme.append(f"`strenge` muss eine von {', '.join(kat.STRENGE)} sein")
    if "workflow" in konfig and konfig["workflow"] not in WORKFLOWS:
        probleme.append(f"`workflow` muss einer von {', '.join(WORKFLOWS)} sein")
    for modul in konfig.get("module") or []:
        if modul not in MODULE:
            probleme.append(f"unbekanntes Modul `{modul}`")
    probleme += phasen_pruefen(konfig.get("phasen") or {})
    probleme += faehigkeiten_pruefen(konfig.get("faehigkeiten") or {})
    probleme += [text.replace("faehigkeiten", "anleitungen").replace("Fähigkeiten", "Pfaden")
                 for text in faehigkeiten_pruefen(konfig.get("anleitungen") or {})]
    if probleme:
        p.fehler(".claude/workflow.json", "; ".join(probleme), "Siehe Vorlage im Skill `projekt-einrichten`.")
    else:
        p.ok(".claude/workflow.json", "gültig")
    return konfig


def backlog_finden(konfig: dict, alle: list[str]) -> Path | None:
    if konfig.get("backlog"):
        return Path(konfig["backlog"])
    kandidaten = [d for d in alle if re.search(r"(^|/)backlog\.csv$", d, re.I)]
    return Path(sorted(kandidaten, key=len)[0]) if kandidaten else None


def backlog_pruefen(p: Pruefung, konfig: dict, alle: list[str], schwer: bool, ids: list[str]) -> None:
    pfad = backlog_finden(konfig, alle)
    if pfad is None or not pfad.exists():
        ersatz = konfig.get("kriterien")
        if ersatz and Path(ersatz).exists():
            p.warnung("Akzeptanzkriterien", f"stehen in `{ersatz}` und nicht in einem Backlog als CSV. "
                      "Vollständigkeit und IDs lassen sich nicht automatisch prüfen.",
                      "Für neue Arbeit ein Backlog als CSV führen (`/workflow:team-backlog`).")
            return
        fehlt = f"`{pfad}` fehlt" if pfad else "kein Backlog gefunden"
        p.melden(schwer, "Backlog", fehlt + ". Ohne Akzeptanzkriterien haben Testautor und Abnahme keine Grundlage.",
                 "`/workflow:team-backlog` erstellt es; den Pfad in `.claude/workflow.json` unter `backlog` "
                 "eintragen oder mit `kriterien` auf das Dokument mit den Kriterien verweisen.")
        return
    text = pfad.read_text(encoding="utf-8-sig")
    kopf = text.splitlines()[0] if text.strip() else ""
    trenner = ";" if kopf.count(";") > kopf.count(",") else ","
    zeilen = list(csv.DictReader(text.splitlines(), delimiter=trenner))
    if not zeilen:
        p.melden(schwer, "Backlog", f"`{pfad}` ist leer", "`/workflow:team-backlog`")
        return
    felder = [f for f in zeilen[0].keys() if f]
    id_feld = next((f for f in felder if f.lower().strip() == "id"), felder[0])
    krit_feld = next((f for f in felder if KRITERIEN.search(f)), None)
    status_feld = next((f for f in felder if f.lower().strip() == "status"), None)
    kennungen = [(z.get(id_feld) or "").strip() for z in zeilen]
    leer = sum(1 for k in kennungen if not k)
    doppelt = sorted({k for k in kennungen if k and kennungen.count(k) > 1})
    if leer or doppelt:
        p.melden(schwer, "Backlog: IDs", f"{leer} Zeilen ohne ID" + (f", mehrfach vergeben: {', '.join(doppelt[:8])}" if doppelt else ""),
                 "Jede Story braucht eine eindeutige, stabile ID.")
    else:
        p.ok("Backlog: IDs", f"`{pfad}`: {len(kennungen)} eindeutige IDs")
    if ids:
        unbekannt = [k for k in ids if k not in kennungen]
        if unbekannt:
            p.fehler("Backlog: gewählte IDs", f"nicht im Backlog: {', '.join(unbekannt)}", "IDs prüfen.")
    if krit_feld is None:
        p.melden(schwer, "Backlog: Akzeptanzkriterien", "keine Spalte für Akzeptanzkriterien",
                 "Spalte `akzeptanzkriterien` ergänzen (`/workflow:team-backlog`).")
    else:
        betrachtet = [z for z in zeilen if not ids or (z.get(id_feld) or "").strip() in ids]
        ohne = [(z.get(id_feld) or "?").strip() for z in betrachtet if not (z.get(krit_feld) or "").strip()]
        if ohne:
            p.melden(schwer, "Backlog: Akzeptanzkriterien", f"{len(ohne)} Stories ohne Kriterien: {', '.join(ohne[:10])}"
                     + (" …" if len(ohne) > 10 else ""), "Kriterien ergänzen, bevor ein Team sie umsetzt oder abnimmt.")
        else:
            p.ok("Backlog: Akzeptanzkriterien", f"bei allen {len(betrachtet)} betrachteten Stories vorhanden")
    if status_feld is None:
        p.warnung("Backlog: Status", "keine Spalte `status`", "Ergänzen, damit `nachziehen` und die Rückverfolgung den Stand kennen.")


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--phase", required=True, choices=PHASEN)
    a.add_argument("--ids", nargs="*", default=[], help="nur diese Stories prüfen")
    a.add_argument("--json", action="store_true", help="Ergebnis als JSON ausgeben")
    a.add_argument("--rollenset", help="beim Review: gewähltes Set aus rollensets/ (ersetzt den Abschnitt „Team“)")
    args = a.parse_args()
    phase = args.phase
    baut = phase in ("entwicklung", "abnahme")
    p = Pruefung()
    alle = dateien()

    text = claude_md(p, phase)
    konfig = konfig_lesen(p)

    katalog, katalog_probleme, katalog_quelle = kat.laden()
    einstellung = kat.phase_plan(katalog, konfig, phase)
    aus = abgeschaltet(konfig)
    if katalog_probleme:
        p.fehler("Katalog", "; ".join(katalog_probleme), "Katalog des Rechners korrigieren (`katalog.py` zeigt ihn an).")
    for text in einstellung["fehler"]:
        p.fehler("Einstellung der Phase", text, "Stufe in `.claude/workflow.json` oder im Katalog des Rechners korrigieren.")
    if not einstellung["aktiv"]:
        p.warnung("Phase", f"„{phase}“ ist für dieses Projekt abgeschaltet.",
                  "Nur starten, wenn der Mensch es ausdrücklich für diesen Lauf will.")
    teile = []
    if einstellung["stufe"]:
        teile.append(f"Stufe `{einstellung['stufe']}`")
    if einstellung["modell"]:
        teile.append(f"Modell `{einstellung['modell']}`"
                     + (f" (tatsächlich: {einstellung['echt']}, in Berichten so nennen)" if einstellung["echt"] else ""))
    if einstellung["aufwand"]:
        teile.append(f"Aufwand `{einstellung['aufwand']}`")
    if einstellung["denken"] is not None:
        teile.append("Denken " + ("an" if einstellung["denken"] else "aus") + " (gilt für die ganze Sitzung, bitte dort einstellen)")
    if teile:
        p.ok("Einstellung der Phase", "; ".join(teile) + ". Modell und Aufwand bei jedem Start einer Rolle mitgeben.")
    elif not einstellung["fehler"]:
        p.ok("Einstellung der Phase", "nichts festgelegt, Rollen laufen wie die Hauptsitzung")
    if einstellung.get("strenge"):
        p.ok("Strenge", kat.strenge_text(einstellung).split(": ", 1)[1] + f" (`{einstellung['strenge']}`). "
             "Die neun Regeln gelten unverändert.")
    for hinweis in einstellung["hinweise"]:
        p.warnung("Ersatz", hinweis, "Dem Menschen vor dem Start nennen.")
    for a in einstellung["anleitungen"]:
        if a["da"]:
            p.ok("Vorgehen des Projekts", f"`{a['pfad']}`. Vor dem ersten Schritt lesen; geht den Vorgaben des Plugins vor.")
        else:
            p.warnung("Vorgehen des Projekts", f"`{a['pfad']}` fehlt.", "Pfad unter `anleitungen` in `.claude/workflow.json` korrigieren.")
    for w in einstellung["werkzeuge"]:
        punkt = f"Fähigkeit „{w['faehigkeit']}“"
        ersatz = f" Nicht verfügbar: {'; '.join(w['versucht'])}." if w["versucht"] else ""
        if w["werkzeug"] is None or w["stand"] == "mensch":
            p.warnung(punkt, ("macht der Mensch selbst" if w["werkzeug"] else "kein Werkzeug verfügbar") + "." + ersatz,
                      "Schritte, Prompts und Maße als Liste für den Menschen ausgeben und auf das Ergebnis warten.")
            continue
        text = f"`{w['werkzeug']}`" + (f", Aufruf: {w['aufruf']}" if w["aufruf"] else "")
        if w["kostet"]:
            text += f"; kostet {w['kostet']}"
        if w.get("echt"):
            text += f" (tatsächlich: {w['echt']}, in Berichten so nennen)"
        if w["freigabe"]:
            text += ". Vor jedem Aufruf Anzahl und Kosten nennen und die Freigabe des Menschen abwarten"
        if w.get("entwurf"):
            text += ". " + kat.ENTWURF_HINWEIS
        text += "." + ersatz
        if w["stand"] == "sitzung":
            p.warnung(punkt, text + f" {w['hinweis']}.", "In der Sitzung prüfen; fehlt es, gilt das nächste Werkzeug oder die Liste für den Menschen.")
        elif w["versucht"]:
            p.warnung(punkt, text, "Dem Menschen nennen, dass ein Ersatzwerkzeug genutzt wird.")
        else:
            p.ok(punkt, text)
    if shutil.which("uvx"):
        p.ok("Web-Recherche (Spürnase)", "`uvx` gefunden; der MCP-Server startet beim ersten Aufruf von selbst.")
    else:
        p.warnung("Web-Recherche (Spürnase)", "`uvx` fehlt. Der MCP-Server Spürnase startet nicht; Rollen nutzen "
                  "dann nur WebSearch und WebFetch.",
                  "`uv` installieren: Windows `winget install astral-sh.uv`, macOS `brew install uv`, Linux "
                  "`curl -LsSf https://astral.sh/uv/install.sh | sh`; danach Claude Code neu starten.")
    if aus:
        p.ok("Abgeschaltete Phasen", ", ".join(aus) + ". Nicht darauf verweisen und nicht darauf warten.")
    if konfig and not konfig.get("workflow"):
        p.warnung("Workflow", "`workflow` ist nicht gesetzt. Es gilt `produkt`, und `/workflow:wer` zeigt alle Rollen.",
                  "In `.claude/workflow.json` `workflow` (produkt oder spiel) und `module` eintragen.")
    if text:
        if TEAM.search(text):
            p.ok("Abschnitt „Team“", "vorhanden")
        else:
            ersatz = phase == "review" and args.rollenset
            p.melden(phase not in FRUEH and not ersatz, "Abschnitt „Team“", "fehlt in der CLAUDE.md. Rollenset, Beleg und "
                     "Schreibbereiche sind nicht festgelegt."
                     + (f" Für dieses Review gilt das Set `{args.rollenset}`." if ersatz else ""),
                     "`/workflow:projekt-einrichten`")
        if REGELN.search(text):
            p.ok("Regeln", "Abschnitt mit festen Regeln gefunden")
        else:
            p.melden(baut, "Regeln", "kein Abschnitt mit festen Regeln (Leitplanken, Regeln, Arbeitsweise, Grenzen, "
                     "Konventionen). Der Leitplanken-Prüfer hat nichts, wogegen er prüfen kann.",
                     "Regeln als prüfbare Aussagen in die CLAUDE.md schreiben.")

    befehl = konfig.get("pruefbefehl") or konfig.get("vor_commit")
    if befehl:
        p.ok("Prüfbefehl", f"`{befehl}`")
    elif re.search(r"Prüfbefehl", text):
        p.warnung("Prüfbefehl", "steht nur in der CLAUDE.md. Er wird vor Commits nicht automatisch ausgeführt.",
                  "In `.claude/workflow.json` unter `pruefbefehl` und `vor_commit` eintragen.")
    else:
        p.melden(baut, "Prüfbefehl", "nicht festgelegt. Niemand weiß, welcher Befehl dieselben Prüfungen wie die CI ausführt.",
                 "In `.claude/workflow.json` unter `pruefbefehl` eintragen.")
    if baut and konfig and not konfig.get("vor_commit"):
        p.warnung("Prüfung vor Commit", "`vor_commit` ist nicht gesetzt. Commits sind ohne grünen Prüflauf möglich.",
                  "In `.claude/workflow.json` einen Befehl eintragen, der schnell genug für jeden Commit ist.")

    if phase == "backlog":
        konzept = konfig.get("konzept")
        vorhanden = (konzept and Path(konzept).exists()) or any(re.search(r"konzept|pflichtenheft", d, re.I) for d in alle)
        if vorhanden:
            p.ok("Konzept", "vorhanden")
        else:
            p.fehler("Konzept", "kein Konzept oder Pflichtenheft gefunden", "`/workflow:team-konzept`")
    if phase in ("backlog", "entwicklung", "abnahme", "nachziehen"):
        backlog_pruefen(p, konfig, alle, schwer=baut, ids=args.ids)

    if baut:
        try:
            schmutzig = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip()
            if schmutzig:
                p.warnung("Arbeitsverzeichnis", f"{len(schmutzig.splitlines())} nicht committete Änderungen",
                          "Vor dem Start committen oder beiseitelegen, damit der Lauf einen festen Stand hat.")
        except (OSError, subprocess.CalledProcessError):
            pass

    if args.json:
        print(json.dumps({"phase": phase, "bereit": p.fehlerzahl == 0, "einstellung": einstellung,
                          "abgeschaltet": aus, "eintraege": p.eintraege}, ensure_ascii=False, indent=2))
    else:
        zeichen = {"ok": "✓", "warnung": "!", "fehler": "✗"}
        print(f"Eingangsprüfung für Phase „{phase}“\n")
        for e in p.eintraege:
            print(f"  {zeichen[e['art']]} {e['punkt']}: {e['text']}")
            if e.get("abhilfe"):
                print(f"      → {e['abhilfe']}")
        warnungen = sum(1 for e in p.eintraege if e["art"] == "warnung")
        print(f"\n{'Bereit' if p.fehlerzahl == 0 else 'Nicht bereit'}: {p.fehlerzahl} Fehler, {warnungen} Warnungen.")
    return 1 if p.fehlerzahl else 0


if __name__ == "__main__":
    sys.exit(main())
