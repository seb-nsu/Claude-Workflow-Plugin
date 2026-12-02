#!/usr/bin/env python3
"""Katalog: löst Stufen und Fähigkeiten in Modelle und Werkzeuge auf.

Drei Ebenen:
  Plugin    katalog/standard.json   Vorgabe für alle (Stufen stark, standard, guenstig)
  Rechner   ~/.claude/workflow/katalog.json (oder WORKFLOW_KATALOG)
            was die Stufen auf diesem Gerät bedeuten, welche Werkzeuge es hier gibt
  Projekt   .claude/workflow.json   nur Auswahl: Stufe je Phase, benötigte Fähigkeiten

Aufruf im Wurzelverzeichnis des Projekts:
    python3 katalog.py                 # Diagnose: alles, was hier gilt
    python3 katalog.py --phase abnahme # Plan für eine Phase
    python3 katalog.py --json

Nur Standardbibliothek. Es wird nichts ausgeführt: Ob ein Werkzeug da ist, wird über den
Programmnamen im Suchpfad, eine gesetzte Umgebungsvariable oder den Eintrag eines MCP-Servers
in `.mcp.json` oder `~/.claude.json` geprüft. Ob ein MCP-Server verbunden ist, sieht erst die Sitzung.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path

STANDARD = Path(__file__).resolve().parent.parent / "katalog" / "standard.json"
AUFWAND = ("low", "medium", "high", "xhigh", "max")
AUSFUEHRER = ("claude",)  # weitere Ausführer brauchen einen Adapter, siehe Bauplan
ARTEN = ("cli", "api", "mcp", "mensch")
FREMD = re.compile(r"gpt|codex|gemini|\bo[0-9]|llama|mistral|grok|deepseek|qwen", re.I)
STUFE_FELDER = {"modell", "aufwand", "ersatz", "aktiv", "echt", "ausfuehrer", "notiz"}
WERKZEUG_FELDER = {"faehigkeiten", "art", "aufruf", "programm", "umgebung", "mcp", "kostet", "freigabe",
                   "aktiv", "notiz", "echt"}
# Fähigkeiten, deren Ergebnis nur ein Entwurf ist: Er landet in einem eigenen Ordner und wird
# vor der Übernahme von Claude geprüft und korrigiert (Bauplan, „Fähigkeiten und Werkzeuge“).
ENTWURF = {"code-entwurf"}
# Ein Schalter für den Aufwand eines Teams: Größe, Gegenprüfung, Dichte der Dokumente.
STRENGE = {
    "leicht": {"team": "höchstens zwei Fachrollen und reality-checker",
               "gegenpruefung": "nur kritische Funde",
               "dokumente": "knapp: Ergebnis, Belege, Offenes"},
    "standard": {"team": "zwei bis drei Fachrollen und reality-checker; volles Rollenset bei Meilensteinen",
                 "gegenpruefung": "kritische und wichtige Funde",
                 "dokumente": "wie im Skill beschrieben"},
    "voll": {"team": "volles Rollenset",
             "gegenpruefung": "jeder Fund",
             "dokumente": "ausführlich, mit Begründungen und verworfenen Alternativen"},
}


def rechner_pfad() -> Path:
    if os.environ.get("WORKFLOW_KATALOG"):
        return Path(os.environ["WORKFLOW_KATALOG"])
    return Path.home() / ".claude" / "workflow" / "katalog.json"


def _json(pfad: Path, probleme: list[str]) -> dict:
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as grund:
        probleme.append(f"`{pfad}`: nicht lesbar ({grund})")
        return {}
    if not isinstance(daten, dict):
        probleme.append(f"`{pfad}`: muss ein Objekt sein")
        return {}
    return daten


def laden() -> tuple[dict, list[str], str]:
    """Plugin-Vorgabe, überlagert vom Katalog des Rechners. Rückgabe: Katalog, Probleme, Quelle."""
    probleme: list[str] = []
    katalog = {"stufen": {}, "werkzeuge": {}}
    basis = _json(STANDARD, probleme)
    for teil in ("stufen", "werkzeuge"):
        katalog[teil].update({k: v for k, v in (basis.get(teil) or {}).items() if not k.startswith("_")})
    pfad = rechner_pfad()
    quelle = "Vorgabe des Plugins"
    if pfad.exists():
        eigen = _json(pfad, probleme)
        for teil in ("stufen", "werkzeuge"):
            eintraege = eigen.get(teil) or {}
            if not isinstance(eintraege, dict):
                probleme.append(f"`{pfad}`: `{teil}` muss ein Objekt sein")
                continue
            katalog[teil].update({k: v for k, v in eintraege.items() if not k.startswith("_")})
        for schluessel in eigen:
            if schluessel not in ("stufen", "werkzeuge") and not schluessel.startswith("_"):
                probleme.append(f"`{pfad}`: unbekannter Schlüssel `{schluessel}`")
        quelle = f"Vorgabe des Plugins und `{pfad}`"
    probleme += pruefen(katalog)
    return katalog, probleme, quelle


def pruefen(katalog: dict) -> list[str]:
    probleme = []
    stufen = katalog["stufen"]
    for name, s in stufen.items():
        if not isinstance(s, dict):
            probleme.append(f"Stufe `{name}` muss ein Objekt sein")
            continue
        for feld in set(s) - STUFE_FELDER:
            probleme.append(f"Stufe `{name}`: unbekanntes Feld `{feld}`")
        if not isinstance(s.get("modell"), str) or not s["modell"].strip():
            probleme.append(f"Stufe `{name}`: `modell` fehlt")
        elif FREMD.search(s["modell"]):
            probleme.append(f"Stufe `{name}`: `{s['modell']}` ist kein Claude-Modell. Läuft die Stufe über eine "
                            "Umleitung auf ein anderes Modell, steht hier die Claude-Stufe und das echte Modell unter `echt`")
        if s.get("aufwand") is not None and s["aufwand"] not in AUFWAND:
            probleme.append(f"Stufe `{name}`: `aufwand` muss einer von {', '.join(AUFWAND)} sein")
        if s.get("ausfuehrer", "claude") not in AUSFUEHRER:
            probleme.append(f"Stufe `{name}`: Für den Ausführer `{s['ausfuehrer']}` gibt es noch keinen Adapter "
                            f"(vorhanden: {', '.join(AUSFUEHRER)})")
        for ersatz in s.get("ersatz") or []:
            if ersatz not in stufen:
                probleme.append(f"Stufe `{name}`: Ersatz `{ersatz}` gibt es nicht")
    for name, w in katalog["werkzeuge"].items():
        if not isinstance(w, dict):
            probleme.append(f"Werkzeug `{name}` muss ein Objekt sein")
            continue
        for feld in set(w) - WERKZEUG_FELDER:
            probleme.append(f"Werkzeug `{name}`: unbekanntes Feld `{feld}`")
        if not isinstance(w.get("faehigkeiten"), list) or not w["faehigkeiten"]:
            probleme.append(f"Werkzeug `{name}`: `faehigkeiten` fehlt")
        if w.get("art") not in ARTEN:
            probleme.append(f"Werkzeug `{name}`: `art` muss einer von {', '.join(ARTEN)} sein")
    return probleme


def stufe_aufloesen(katalog: dict, name: str) -> dict:
    """Folgt der Ersatzkette, bis eine aktive Stufe gefunden ist."""
    weg = []
    aktuell = name
    while aktuell and aktuell not in weg:
        weg.append(aktuell)
        s = katalog["stufen"].get(aktuell)
        if not isinstance(s, dict):
            return {"stufe": name, "fehler": f"Stufe `{aktuell}` steht nicht im Katalog", "weg": weg}
        if s.get("aktiv", True):
            return {"stufe": name, "genutzt": aktuell, "modell": s.get("modell"), "aufwand": s.get("aufwand"),
                    "echt": s.get("echt"), "ersetzt": aktuell != name, "weg": weg}
        aktuell = next(iter(s.get("ersatz") or []), None)
    return {"stufe": name, "fehler": f"Stufe `{name}` ist abgeschaltet und hat keinen aktiven Ersatz", "weg": weg}


def mcp_eintraege() -> dict[str, str]:
    """Namen der eingetragenen MCP-Server mit der Datei, in der sie stehen."""
    gefunden: dict[str, str] = {}
    quellen = [(Path(".mcp.json"), lambda d: d.get("mcpServers"))]
    benutzer = Path(os.environ.get("WORKFLOW_CLAUDE_JSON") or Path.home() / ".claude.json")
    hier = str(Path.cwd())
    quellen.append((benutzer, lambda d: {**(d.get("mcpServers") or {}),
                                         **(((d.get("projects") or {}).get(hier) or {}).get("mcpServers") or {})}))
    for pfad, auswahl in quellen:
        try:
            daten = json.loads(pfad.read_text(encoding="utf-8"))
            server = auswahl(daten) if isinstance(daten, dict) else None
        except (OSError, json.JSONDecodeError, AttributeError):
            continue
        for name in server or {}:
            gefunden.setdefault(name, str(pfad))
    return gefunden


def werkzeug_stand(w: dict) -> tuple[str, str]:
    """Rückgabe: (stand, grund). stand ist da, fehlt, sitzung oder mensch."""
    if not w.get("aktiv", True):
        return "fehlt", "im Katalog abgeschaltet"
    if w.get("art") == "mensch":
        return "mensch", "macht der Mensch selbst"
    if w.get("programm") and not shutil.which(w["programm"]):
        return "fehlt", f"Programm `{w['programm']}` nicht im Suchpfad"
    if w.get("umgebung") and not os.environ.get(w["umgebung"]):
        return "fehlt", f"Umgebungsvariable `{w['umgebung']}` nicht gesetzt"
    if w.get("mcp"):
        ort = mcp_eintraege().get(w["mcp"])
        if ort:
            return "sitzung", f"MCP-Server `{w['mcp']}` steht in `{ort}`; in der Sitzung prüfen, ob er verbunden ist"
        return "sitzung", (f"MCP-Server `{w['mcp']}` steht weder in `.mcp.json` noch in `~/.claude.json` (kann über ein "
                           "Plugin oder einen Connector kommen); in der Sitzung prüfen, ob er verbunden ist")
    if not (w.get("programm") or w.get("umgebung")):
        return "sitzung", "keine Prüfung hinterlegt, bitte in der Sitzung bestätigen"
    return "da", ""


def faehigkeit_aufloesen(katalog: dict, faehigkeit: str) -> dict:
    """Erstes verfügbares Werkzeug in der Reihenfolge des Katalogs; zuletzt der Mensch."""
    versucht = []
    for name, w in katalog["werkzeuge"].items():
        if not isinstance(w, dict) or faehigkeit not in (w.get("faehigkeiten") or []):
            continue
        stand, grund = werkzeug_stand(w)
        if stand == "fehlt":
            versucht.append(f"{name}: {grund}")
            continue
        return {"faehigkeit": faehigkeit, "werkzeug": name, "stand": stand, "hinweis": grund, "art": w.get("art"),
                "aufruf": w.get("aufruf"), "kostet": w.get("kostet"), "echt": w.get("echt"),
                "freigabe": bool(w.get("freigabe", bool(w.get("kostet")))), "entwurf": faehigkeit in ENTWURF,
                "versucht": versucht}
    return {"faehigkeit": faehigkeit, "werkzeug": None, "stand": "mensch", "versucht": versucht,
            "entwurf": faehigkeit in ENTWURF,
            "hinweis": "kein Werkzeug verfügbar: Schritte als Liste für den Menschen ausgeben"}


ENTWURF_HINWEIS = ("Ergebnis ist nur ein Entwurf im eigenen Ordner; vor der Übernahme prüft und korrigiert ihn "
                   "Claude, danach Tests und Prüfrollen")


def anleitungen(konfig: dict, phase: str) -> list[dict]:
    """Dokumente, in denen das Projekt sein Vorgehen für diese Phase festhält."""
    liste = (konfig.get("anleitungen") or {}).get(phase) or []
    return [{"pfad": p, "da": Path(p.split("#")[0]).exists()} for p in liste if isinstance(p, str)]


def phase_plan(katalog: dict, konfig: dict, phase: str) -> dict:
    """Wirksamer Plan einer Phase aus Projektauswahl und Katalog."""
    wert = (konfig.get("phasen") or {}).get(phase)
    plan = {"phase": phase, "aktiv": True, "stufe": None, "modell": None, "aufwand": None, "echt": None,
            "denken": None, "strenge": None, "strenge_bedeutung": None, "hinweise": [], "fehler": [],
            "werkzeuge": [], "anleitungen": anleitungen(konfig, phase), "rollen": {}}
    if isinstance(wert, bool):
        plan["aktiv"] = wert
        wert = {}
    if not isinstance(wert, dict):
        wert = {}
    plan["aktiv"] = wert.get("aktiv", plan["aktiv"])
    plan["denken"] = wert.get("denken")
    # Strenge der Phase geht der Strenge des Projekts vor.
    strenge = wert.get("strenge") or konfig.get("strenge")
    if isinstance(strenge, str) and strenge in STRENGE:
        plan["strenge"], plan["strenge_bedeutung"] = strenge, STRENGE[strenge]
    elif strenge is not None:
        plan["fehler"].append(f"Strenge `{strenge}` gibt es nicht. Möglich sind: {', '.join(STRENGE)}")
    if wert.get("stufe"):
        ergebnis = stufe_aufloesen(katalog, wert["stufe"])
        plan["stufe"] = wert["stufe"]
        if ergebnis.get("fehler"):
            plan["fehler"].append(ergebnis["fehler"])
        else:
            plan.update(modell=ergebnis["modell"], aufwand=ergebnis["aufwand"], echt=ergebnis["echt"])
            if ergebnis["ersetzt"]:
                plan["hinweise"].append(f"Stufe `{wert['stufe']}` ist auf diesem Rechner abgeschaltet, genutzt wird `{ergebnis['genutzt']}`")
    # Direkte Angabe im Projekt geht der Stufe vor (Kurzform).
    if wert.get("modell"):
        plan["modell"] = wert["modell"]
    if wert.get("aufwand"):
        plan["aufwand"] = wert["aufwand"]
    for faehigkeit in (konfig.get("faehigkeiten") or {}).get(phase) or []:
        plan["werkzeuge"].append(faehigkeit_aufloesen(katalog, faehigkeit))
    rollen_stufen(katalog, konfig, plan)
    return plan


def rollen_stufen(katalog: dict, konfig: dict, plan: dict) -> None:
    """Eigene Stufe je Rolle (`rollen_stufen` im Projekt). Gilt nur mit bestandener Prüfung in
    diesem Projekt (`geprueft` und `beleg`); sonst bleibt die Stufe der Phase."""
    for name, eintrag in sorted((konfig.get("rollen_stufen") or {}).items()):
        if not isinstance(eintrag, dict) or not eintrag.get("stufe"):
            plan["fehler"].append(f"rollen_stufen.{name}: braucht ein Objekt mit `stufe`")
            continue
        if not (eintrag.get("geprueft") and eintrag.get("beleg")):
            plan["hinweise"].append(f"Rolle `{name}`: Stufe `{eintrag['stufe']}` ist in diesem Projekt noch nicht "
                                    "geprüft und gilt nicht (Ablauf: `referenz/modellprobe.md` im Skill nachziehen)")
            continue
        ergebnis = stufe_aufloesen(katalog, eintrag["stufe"])
        if ergebnis.get("fehler"):
            plan["fehler"].append(f"rollen_stufen.{name}: {ergebnis['fehler']}")
            continue
        plan["rollen"][name] = {"stufe": eintrag["stufe"], "modell": ergebnis["modell"], "aufwand": ergebnis["aufwand"],
                                "geprueft": eintrag["geprueft"], "beleg": eintrag["beleg"]}


def konfig_lesen() -> dict:
    pfad = Path(".claude/workflow.json")
    if not pfad.exists():
        return {}
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
        return daten if isinstance(daten, dict) else {}
    except json.JSONDecodeError:
        return {}


def strenge_text(plan: dict) -> str:
    b = plan["strenge_bedeutung"]
    return (f"Strenge `{plan['strenge']}`: Team {b['team']}; Gegenprüfung: {b['gegenpruefung']}; "
            f"Dokumente {b['dokumente']}")


def plan_text(plan: dict) -> list[str]:
    zeilen = []
    if not plan["aktiv"]:
        zeilen.append("Phase ist für dieses Projekt abgeschaltet.")
    teile = []
    if plan["stufe"]:
        teile.append(f"Stufe `{plan['stufe']}`")
    if plan["modell"]:
        teile.append(f"Modell `{plan['modell']}`" + (f" (tatsächlich: {plan['echt']})" if plan["echt"] else ""))
    if plan["aufwand"]:
        teile.append(f"Aufwand `{plan['aufwand']}`")
    if plan["denken"] is not None:
        teile.append("Denken " + ("an" if plan["denken"] else "aus") + " (je Sitzung)")
    zeilen.append("; ".join(teile) if teile else "nichts festgelegt, Rollen laufen wie die Hauptsitzung")
    if plan.get("strenge"):
        zeilen.append(strenge_text(plan))
    for name, r in plan["rollen"].items():
        zeilen.append(f"Rolle `{name}`: Stufe `{r['stufe']}` (Modell `{r['modell']}`, Aufwand `{r['aufwand']}`), "
                      f"geprüft {r['geprueft']}, Beleg `{r['beleg']}`")
    zeilen += plan["hinweise"]
    for a in plan["anleitungen"]:
        zeilen.append(f"Vorgehen des Projekts: `{a['pfad']}` zuerst lesen" + ("" if a["da"] else " (Datei fehlt)"))
    for w in plan["werkzeuge"]:
        if w["werkzeug"] is None:
            zeilen.append(f"{w['faehigkeit']}: {w['hinweis']}" + (f" ({'; '.join(w['versucht'])})" if w["versucht"] else ""))
            continue
        text = f"{w['faehigkeit']}: `{w['werkzeug']}`" + (f" (tatsächlich: {w['echt']})" if w.get("echt") else "")
        if w["stand"] == "sitzung":
            text += f", {w['hinweis']}"
        if w["stand"] == "mensch":
            text += ", macht der Mensch selbst: Schritte als Liste ausgeben"
        if w["kostet"]:
            text += f"; kostet {w['kostet']}"
        if w["freigabe"]:
            text += "; vor jedem Aufruf Anzahl und Kosten nennen und Freigabe abwarten"
        if w["entwurf"]:
            text += "; " + ENTWURF_HINWEIS
        if w["versucht"]:
            text += f" (Ersatz für: {'; '.join(w['versucht'])})"
        zeilen.append(text)
    return zeilen


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--phase")
    a.add_argument("--json", action="store_true")
    args = a.parse_args()
    katalog, probleme, quelle = laden()
    konfig = konfig_lesen()
    if args.phase:
        plan = phase_plan(katalog, konfig, args.phase)
        if args.json:
            print(json.dumps({"quelle": quelle, "probleme": probleme, "plan": plan}, ensure_ascii=False, indent=2))
        else:
            print(f"Plan für „{args.phase}“ ({quelle})\n")
            for zeile in plan_text(plan) + plan["fehler"] + probleme:
                print(f"  {zeile}")
        return 1 if probleme or plan["fehler"] else 0
    stufen = {n: stufe_aufloesen(katalog, n) for n in katalog["stufen"]}
    werkzeuge = {n: dict(zip(("stand", "grund"), werkzeug_stand(w))) for n, w in katalog["werkzeuge"].items()
                 if isinstance(w, dict)}
    if args.json:
        print(json.dumps({"quelle": quelle, "probleme": probleme, "stufen": stufen, "werkzeuge": werkzeuge},
                         ensure_ascii=False, indent=2))
        return 1 if probleme else 0
    print(f"Katalog ({quelle})\n\nStufen")
    for name, s in stufen.items():
        if s.get("fehler"):
            print(f"  {name}: {s['fehler']}")
        else:
            echt = f", tatsächlich {s['echt']}" if s.get("echt") else ""
            ersatz = f" (ersetzt durch {s['genutzt']})" if s["ersetzt"] else ""
            print(f"  {name}: {s['modell']}, Aufwand {s['aufwand'] or 'wie Sitzung'}{echt}{ersatz}")
    print("\nWerkzeuge")
    if not werkzeuge:
        print(f"  keine eingetragen. Vorlage: katalog/rechner.beispiel.json nach {rechner_pfad()} kopieren.")
    for name, w in werkzeuge.items():
        faehig = ", ".join(katalog["werkzeuge"][name].get("faehigkeiten") or [])
        wort = {"da": "verfügbar", "fehlt": "fehlt", "sitzung": "in der Sitzung zu prüfen", "mensch": "Mensch"}[w["stand"]]
        print(f"  {name} ({faehig}): {wort}" + (f" – {w['grund']}" if w["grund"] else ""))
    if probleme:
        print("\nProbleme\n  " + "\n  ".join(probleme))
    return 1 if probleme else 0


if __name__ == "__main__":
    sys.exit(main())
