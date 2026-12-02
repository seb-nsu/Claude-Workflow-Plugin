"""Tests für skills/bauplan/scripts/eingang.py in Wegwerf-Projekten."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKRIPT = Path(__file__).resolve().parent.parent / "skills" / "bauplan" / "scripts" / "eingang.py"

CLAUDE_GUT = "# Projekt\n\n## Regeln\n\n1. Migrationen nur neu.\n\n## Team\n\n- Rollenset: web\n"
BACKLOG_GUT = "id;story;akzeptanzkriterien;status\nR1-01;Anmelden;Login mit OIDC;offen\nR1-02;Abmelden;Sitzung endet;offen\n"
KONFIG_GUT = {"pruefbefehl": "pytest", "vor_commit": "pytest -q", "backlog": "docs/backlog.csv"}


class Eingang(unittest.TestCase):
    katalog: Path | None = None
    umgebung: dict[str, str] = {}

    def tearDown(self) -> None:
        self.katalog, self.umgebung = None, {}

    def projekt(self, dateien: dict[str, str]) -> Path:
        ordner = Path(tempfile.mkdtemp())
        for name, inhalt in dateien.items():
            pfad = ordner / name
            pfad.parent.mkdir(parents=True, exist_ok=True)
            pfad.write_text(inhalt, encoding="utf-8")
        return ordner

    def lauf(self, ordner: Path, *argumente: str) -> tuple[int, dict]:
        umgebung = {**os.environ, "WORKFLOW_KATALOG": str(self.katalog or ordner / "kein-katalog.json"),
                    "WORKFLOW_CLAUDE_JSON": str(ordner / "kein-claude.json"), **self.umgebung}
        ergebnis = subprocess.run([sys.executable, str(SKRIPT), "--json", *argumente], cwd=ordner, capture_output=True,
                                  text=True, env=umgebung)
        return ergebnis.returncode, json.loads(ergebnis.stdout)

    def arten(self, daten: dict) -> dict[str, str]:
        return {e["punkt"]: e["art"] for e in daten["eintraege"]}

    def vollstaendig(self) -> dict[str, str]:
        return {"CLAUDE.md": CLAUDE_GUT, "docs/backlog.csv": BACKLOG_GUT, ".claude/workflow.json": json.dumps(KONFIG_GUT)}

    def test_vollstaendiges_projekt_ist_bereit(self) -> None:
        code, daten = self.lauf(self.projekt(self.vollstaendig()), "--phase", "entwicklung")
        self.assertEqual(code, 0, daten)
        self.assertTrue(daten["bereit"])
        self.assertNotIn("fehler", self.arten(daten).values())

    def test_review_mit_rollenset_braucht_keinen_team_abschnitt(self) -> None:
        dateien = self.vollstaendig()
        dateien["CLAUDE.md"] = "# Projekt\n\n## Regeln\n\n1. Migrationen nur neu.\n"
        ordner = self.projekt(dateien)
        _, ohne = self.lauf(ordner, "--phase", "review")
        self.assertEqual(self.arten(ohne)["Abschnitt „Team“"], "fehler")
        _, mit = self.lauf(ordner, "--phase", "review", "--rollenset", "python-web")
        self.assertEqual(self.arten(mit)["Abschnitt „Team“"], "warnung")
        # Nur beim Review: In der Entwicklung bleibt es ein Fehler.
        _, entwicklung = self.lauf(ordner, "--phase", "entwicklung", "--rollenset", "python-web")
        self.assertEqual(self.arten(entwicklung)["Abschnitt „Team“"], "fehler")

    def test_falsche_schreibweise_der_claude_md(self) -> None:
        dateien = self.vollstaendig()
        dateien["Claude.md"] = dateien.pop("CLAUDE.md")
        code, daten = self.lauf(self.projekt(dateien), "--phase", "abnahme")
        self.assertEqual(code, 1)
        self.assertEqual(self.arten(daten)["CLAUDE.md"], "fehler")

    def test_fehlender_team_abschnitt_und_fehlende_regeln(self) -> None:
        dateien = self.vollstaendig()
        dateien["CLAUDE.md"] = "# Projekt\n\nNur Text.\n"
        code, daten = self.lauf(self.projekt(dateien), "--phase", "entwicklung")
        arten = self.arten(daten)
        self.assertEqual(code, 1)
        self.assertEqual(arten["Abschnitt „Team“"], "fehler")
        self.assertEqual(arten["Regeln"], "fehler")

    def test_story_ohne_kriterien_blockiert_die_entwicklung(self) -> None:
        dateien = self.vollstaendig()
        dateien["docs/backlog.csv"] = BACKLOG_GUT + "R1-03;Export;;offen\n"
        code, daten = self.lauf(self.projekt(dateien), "--phase", "entwicklung")
        self.assertEqual(code, 1)
        eintrag = next(e for e in daten["eintraege"] if e["punkt"] == "Backlog: Akzeptanzkriterien")
        self.assertIn("R1-03", eintrag["text"])

    def test_auswahl_von_ids_betrachtet_nur_diese(self) -> None:
        dateien = self.vollstaendig()
        dateien["docs/backlog.csv"] = BACKLOG_GUT + "R1-03;Export;;offen\n"
        ordner = self.projekt(dateien)
        self.assertEqual(self.lauf(ordner, "--phase", "entwicklung", "--ids", "R1-01", "R1-02")[0], 0)
        self.assertEqual(self.lauf(ordner, "--phase", "entwicklung", "--ids", "R1-03")[0], 1)
        self.assertEqual(self.lauf(ordner, "--phase", "entwicklung", "--ids", "R9-99")[0], 1)

    def test_doppelte_ids(self) -> None:
        dateien = self.vollstaendig()
        dateien["docs/backlog.csv"] = BACKLOG_GUT + "R1-01;Doppelt;x;offen\n"
        code, daten = self.lauf(self.projekt(dateien), "--phase", "abnahme")
        self.assertEqual(code, 1)
        self.assertEqual(self.arten(daten)["Backlog: IDs"], "fehler")

    def test_fehlendes_backlog_ist_im_review_kein_fehler(self) -> None:
        dateien = self.vollstaendig()
        del dateien["docs/backlog.csv"]
        dateien[".claude/workflow.json"] = json.dumps({"pruefbefehl": "pytest"})
        ordner = self.projekt(dateien)
        self.assertEqual(self.lauf(ordner, "--phase", "review")[0], 0)
        self.assertEqual(self.lauf(ordner, "--phase", "entwicklung")[0], 1)

    def test_kriterien_im_pflichtenheft_sind_eine_warnung(self) -> None:
        dateien = self.vollstaendig()
        del dateien["docs/backlog.csv"]
        dateien["docs/PFLICHTENHEFT.md"] = "# Pflichtenheft\n"
        dateien[".claude/workflow.json"] = json.dumps({"pruefbefehl": "pytest", "vor_commit": "pytest", "kriterien": "docs/PFLICHTENHEFT.md"})
        code, daten = self.lauf(self.projekt(dateien), "--phase", "entwicklung")
        self.assertEqual(code, 0)
        self.assertEqual(self.arten(daten)["Akzeptanzkriterien"], "warnung")

    def test_ungueltige_konfiguration(self) -> None:
        dateien = self.vollstaendig()
        dateien[".claude/workflow.json"] = json.dumps({"pruefbefehl": "pytest", "schreibpfade": {"umsetzer": "src"}, "tippfehler": 1})
        code, daten = self.lauf(self.projekt(dateien), "--phase", "review")
        self.assertEqual(code, 1)
        text = next(e for e in daten["eintraege"] if e["punkt"] == ".claude/workflow.json")["text"]
        self.assertIn("tippfehler", text)
        self.assertIn("schreibpfade.umsetzer", text)

    def test_backlog_phase_braucht_ein_konzept(self) -> None:
        ordner = self.projekt({"CLAUDE.md": CLAUDE_GUT, ".claude/workflow.json": json.dumps({"pruefbefehl": "x"})})
        self.assertEqual(self.lauf(ordner, "--phase", "backlog")[0], 1)
        (ordner / "docs").mkdir()
        (ordner / "docs" / "konzept.md").write_text("# Konzept\n", encoding="utf-8")
        self.assertEqual(self.lauf(ordner, "--phase", "backlog")[0], 0)

    def test_workflow_und_module_werden_geprueft(self) -> None:
        dateien = self.vollstaendig()
        dateien[".claude/workflow.json"] = json.dumps({**KONFIG_GUT, "workflow": "spiel", "module": ["godot", "ki"], "id_muster": "R[0-9]+"})
        code, daten = self.lauf(self.projekt(dateien), "--phase", "review")
        self.assertEqual(code, 0, daten)
        dateien[".claude/workflow.json"] = json.dumps({**KONFIG_GUT, "workflow": "brettspiel", "module": ["gibtsnicht"]})
        code, daten = self.lauf(self.projekt(dateien), "--phase", "review")
        self.assertEqual(code, 1)
        text = next(e for e in daten["eintraege"] if e["punkt"] == ".claude/workflow.json")["text"]
        self.assertIn("workflow", text)
        self.assertIn("gibtsnicht", text)

    def test_stufe_wird_ueber_den_katalog_aufgeloest(self) -> None:
        dateien = self.vollstaendig()
        dateien[".claude/workflow.json"] = json.dumps({**KONFIG_GUT, "phasen": {
            "abnahme": {"stufe": "stark", "denken": True}, "pilot": False, "erkundung": False}})
        ordner = self.projekt(dateien)
        code, daten = self.lauf(ordner, "--phase", "abnahme")
        self.assertEqual(code, 0, daten)
        plan = daten["einstellung"]
        self.assertEqual((plan["stufe"], plan["modell"], plan["aufwand"], plan["denken"]), ("stark", "opus", "high", True))
        self.assertEqual(daten["abgeschaltet"], ["erkundung", "pilot"])
        text = next(e for e in daten["eintraege"] if e["punkt"] == "Einstellung der Phase")["text"]
        for erwartet in ("Stufe `stark`", "Modell `opus`", "Aufwand `high`", "Denken an"):
            self.assertIn(erwartet, text)
        self.assertIsNone(self.lauf(ordner, "--phase", "entwicklung")[1]["einstellung"]["modell"])

    def test_kurzform_geht_der_stufe_vor(self) -> None:
        dateien = self.vollstaendig()
        dateien[".claude/workflow.json"] = json.dumps({**KONFIG_GUT, "phasen": {
            "backlog": {"stufe": "guenstig", "aufwand": "max"}, "review": {"modell": "fable"}}})
        ordner = self.projekt(dateien)
        plan = self.lauf(ordner, "--phase", "backlog")[1]["einstellung"]
        self.assertEqual((plan["modell"], plan["aufwand"]), ("haiku", "max"))
        self.assertEqual(self.lauf(ordner, "--phase", "review")[1]["einstellung"]["modell"], "fable")

    def test_stufe_je_rolle_gilt_nur_geprueft(self) -> None:
        dateien = self.vollstaendig()
        dateien[".claude/workflow.json"] = json.dumps({**KONFIG_GUT, "phasen": {"review": {"stufe": "stark"}},
            "rollen_stufen": {
                "evidence-collector": {"stufe": "guenstig", "geprueft": "2026-12-02",
                                       "beleg": "docs/nachziehen/2026-12-02/modellprobe.md"},
                "code-reviewer": {"stufe": "guenstig"}}})
        plan = self.lauf(self.projekt(dateien), "--phase", "review")[1]["einstellung"]
        self.assertEqual(plan["modell"], "opus")
        self.assertEqual(plan["rollen"]["evidence-collector"]["modell"], "haiku")
        self.assertNotIn("code-reviewer", plan["rollen"])
        self.assertTrue(any("code-reviewer" in h and "nicht" in h for h in plan["hinweise"]))

    def test_unbekannte_stufe_ist_ein_fehler(self) -> None:
        dateien = self.vollstaendig()
        dateien[".claude/workflow.json"] = json.dumps({**KONFIG_GUT, "phasen": {"abnahme": {"stufe": "riesig"}}})
        code, daten = self.lauf(self.projekt(dateien), "--phase", "abnahme")
        self.assertEqual(code, 1)
        self.assertIn("riesig", json.dumps(daten, ensure_ascii=False))

    def rechner(self, inhalt: dict) -> None:
        ordner = Path(tempfile.mkdtemp())
        self.katalog = ordner / "katalog.json"
        self.katalog.write_text(json.dumps(inhalt), encoding="utf-8")

    def test_katalog_des_rechners_ueberlagert_und_ersetzt(self) -> None:
        self.rechner({"stufen": {"stark": {"modell": "opus", "aktiv": False, "ersatz": ["standard"]},
                                 "guenstig": {"modell": "haiku", "echt": "lokales-modell", "aufwand": "low"}}})
        dateien = self.vollstaendig()
        dateien[".claude/workflow.json"] = json.dumps({**KONFIG_GUT, "phasen": {
            "abnahme": {"stufe": "stark"}, "nachziehen": {"stufe": "guenstig"}}})
        ordner = self.projekt(dateien)
        code, daten = self.lauf(ordner, "--phase", "abnahme")
        self.assertEqual(code, 0, daten)
        self.assertEqual(daten["einstellung"]["modell"], "sonnet")
        self.assertEqual(self.arten(daten)["Ersatz"], "warnung")
        daten = self.lauf(ordner, "--phase", "nachziehen")[1]
        text = next(e for e in daten["eintraege"] if e["punkt"] == "Einstellung der Phase")["text"]
        self.assertIn("tatsächlich: lokales-modell", text)

    def test_faehigkeiten_werkzeug_ersatz_und_mensch(self) -> None:
        self.rechner({"werkzeuge": {
            "bildapi": {"faehigkeiten": ["bild-erzeugen"], "art": "api", "umgebung": "TEST_BILD_SCHLUESSEL",
                        "kostet": "4 Credits je Bild"},
            "bild-von-hand": {"faehigkeiten": ["bild-erzeugen"], "art": "mensch"},
            "pixelprogramm": {"faehigkeiten": ["pixel-bearbeiten"], "art": "cli", "programm": "gibt-es-sicher-nicht-xyz"},
            "dreid": {"faehigkeiten": ["3d-auslesen"], "art": "mcp", "mcp": "dreid"}}})
        dateien = self.vollstaendig()
        dateien[".claude/workflow.json"] = json.dumps({**KONFIG_GUT, "faehigkeiten": {
            "produktion": ["bild-erzeugen", "pixel-bearbeiten", "3d-auslesen"]}})
        ordner = self.projekt(dateien)
        # ohne Schlüssel: Ersatz ist der Mensch
        daten = self.lauf(ordner, "--phase", "produktion")[1]
        werkzeuge = {w["faehigkeit"]: w for w in daten["einstellung"]["werkzeuge"]}
        self.assertEqual((werkzeuge["bild-erzeugen"]["werkzeug"], werkzeuge["bild-erzeugen"]["stand"]), ("bild-von-hand", "mensch"))
        self.assertIsNone(werkzeuge["pixel-bearbeiten"]["werkzeug"])
        self.assertEqual(werkzeuge["3d-auslesen"]["stand"], "sitzung")
        self.assertEqual(self.arten(daten)["Fähigkeit „pixel-bearbeiten“"], "warnung")
        # mit Schlüssel: Werkzeug verfügbar, kostenpflichtig, Freigabe nötig
        self.umgebung = {"TEST_BILD_SCHLUESSEL": "x"}
        daten = self.lauf(ordner, "--phase", "produktion")[1]
        bild = next(w for w in daten["einstellung"]["werkzeuge"] if w["faehigkeit"] == "bild-erzeugen")
        self.assertEqual((bild["werkzeug"], bild["stand"], bild["freigabe"]), ("bildapi", "da", True))
        text = next(e for e in daten["eintraege"] if e["punkt"] == "Fähigkeit „bild-erzeugen“")["text"]
        self.assertIn("Freigabe", text)
        self.assertIn("4 Credits", text)

    def test_fremdes_modell_und_fremder_ausfuehrer_im_katalog(self) -> None:
        self.rechner({"stufen": {"stark": {"modell": "gpt-6"}, "extern": {"modell": "sonnet", "ausfuehrer": "codex"}}})
        code, daten = self.lauf(self.projekt(self.vollstaendig()), "--phase", "review")
        self.assertEqual(code, 1)
        text = next(e for e in daten["eintraege"] if e["punkt"] == "Katalog")["text"]
        self.assertIn("kein Claude-Modell", text)
        self.assertIn("keinen Adapter", text)

    def test_beispielkatalog_ist_gueltig(self) -> None:
        self.katalog = SKRIPT.parent.parent / "katalog" / "rechner.beispiel.json"
        code, daten = self.lauf(self.projekt(self.vollstaendig()), "--phase", "review")
        self.assertEqual(code, 0, daten)

    def test_beispielkatalog_deckt_die_spiel_pipeline_und_den_code_entwurf(self) -> None:
        self.katalog = SKRIPT.parent.parent / "katalog" / "rechner.beispiel.json"
        dateien = self.vollstaendig()
        dateien[".mcp.json"] = json.dumps({"mcpServers": {"blender": {"command": "x"}}})
        dateien[".claude/workflow.json"] = json.dumps({**KONFIG_GUT, "faehigkeiten": {
            "produktion": ["bild-erzeugen", "3d-rig", "3d-auslesen", "sprite-export"],
            "entwicklung": ["code-entwurf"]}})
        ordner = self.projekt(dateien)
        self.umgebung = {"DEEPSEEK_API_KEY": ""}
        daten = self.lauf(ordner, "--phase", "produktion")[1]
        werkzeuge = {w["faehigkeit"]: w for w in daten["einstellung"]["werkzeuge"]}
        self.assertEqual(werkzeuge["bild-erzeugen"]["werkzeug"], "meshy")
        self.assertTrue(werkzeuge["bild-erzeugen"]["freigabe"])
        self.assertIn(".mcp.json", werkzeuge["3d-auslesen"]["hinweis"])
        self.assertIn("weder", werkzeuge["3d-rig"]["hinweis"])
        # ohne Schlüssel wird der Code-Entwurf zur Liste für den Menschen, mit Schlüssel ein Entwurf mit Prüfung
        entwurf = self.lauf(ordner, "--phase", "entwicklung")[1]["einstellung"]["werkzeuge"][0]
        self.assertIsNone(entwurf["werkzeug"])
        self.umgebung = {"DEEPSEEK_API_KEY": "x"}
        daten = self.lauf(ordner, "--phase", "entwicklung")[1]
        entwurf = daten["einstellung"]["werkzeuge"][0]
        self.assertEqual((entwurf["werkzeug"], entwurf["stand"], entwurf["entwurf"]), ("deepseek", "da", True))
        text = next(e for e in daten["eintraege"] if e["punkt"] == "Fähigkeit „code-entwurf“")["text"]
        self.assertIn("nur ein Entwurf", text)
        self.assertIn("tatsächlich", text)

    def test_mcp_server_aus_der_benutzerdatei_und_dem_projekt(self) -> None:
        self.rechner({"werkzeuge": {"dreid": {"faehigkeiten": ["3d-auslesen"], "art": "mcp", "mcp": "dreid"}}})
        dateien = self.vollstaendig()
        dateien[".claude/workflow.json"] = json.dumps({**KONFIG_GUT, "faehigkeiten": {"produktion": ["3d-auslesen"]}})
        ordner = self.projekt(dateien)
        benutzer = ordner / "benutzer.json"
        benutzer.write_text(json.dumps({"projects": {str(ordner.resolve()): {"mcpServers": {"dreid": {}}}}}), encoding="utf-8")
        self.umgebung = {"WORKFLOW_CLAUDE_JSON": str(benutzer)}
        werkzeug = self.lauf(ordner, "--phase", "produktion")[1]["einstellung"]["werkzeuge"][0]
        self.assertEqual(werkzeug["stand"], "sitzung")
        self.assertIn("benutzer.json", werkzeug["hinweis"])

    def test_anleitungen_des_projekts_werden_angezeigt(self) -> None:
        dateien = self.vollstaendig()
        dateien["docs/lessons-learned.md"] = "# Lessons\n"
        dateien[".claude/workflow.json"] = json.dumps({**KONFIG_GUT, "anleitungen": {
            "produktion": ["docs/lessons-learned.md#5-zusammenspiel", "docs/fehlt.md"]}})
        code, daten = self.lauf(self.projekt(dateien), "--phase", "produktion")
        eintraege = [e for e in daten["eintraege"] if e["punkt"] == "Vorgehen des Projekts"]
        self.assertEqual([e["art"] for e in eintraege], ["ok", "warnung"])
        self.assertIn("lessons-learned.md#5", eintraege[0]["text"])
        dateien[".claude/workflow.json"] = json.dumps({**KONFIG_GUT, "anleitungen": {"kaffee": ["x"], "produktion": "x"}})
        code, daten = self.lauf(self.projekt(dateien), "--phase", "produktion")
        text = next(e for e in daten["eintraege"] if e["punkt"] == ".claude/workflow.json")["text"]
        self.assertIn("anleitungen.kaffee", text)
        self.assertIn("anleitungen.produktion", text)

    def test_fehlendes_uvx_warnt_nur(self) -> None:
        leer = Path(tempfile.mkdtemp())
        self.umgebung = {"PATH": str(leer)}
        code, daten = self.lauf(self.projekt(self.vollstaendig()), "--phase", "erkundung")
        self.assertEqual(code, 0)
        eintrag = next(e for e in daten["eintraege"] if e["punkt"] == "Web-Recherche (Spürnase)")
        self.assertEqual(eintrag["art"], "warnung")
        self.assertIn("winget install astral-sh.uv", eintrag["abhilfe"])
        (leer / "uvx").write_text("#!/bin/sh\n", encoding="utf-8")
        (leer / "uvx").chmod(0o755)
        code, daten = self.lauf(self.projekt(self.vollstaendig()), "--phase", "erkundung")
        self.assertEqual(self.arten(daten)["Web-Recherche (Spürnase)"], "ok")

    def test_abgeschaltete_phase_warnt_nur(self) -> None:
        dateien = self.vollstaendig()
        dateien[".claude/workflow.json"] = json.dumps({**KONFIG_GUT, "phasen": {"pilot": False}})
        code, daten = self.lauf(self.projekt(dateien), "--phase", "pilot")
        self.assertEqual(code, 0)
        self.assertFalse(daten["einstellung"]["aktiv"])
        self.assertEqual(self.arten(daten)["Phase"], "warnung")

    def test_ungueltige_phasen_einstellungen(self) -> None:
        dateien = self.vollstaendig()
        dateien[".claude/workflow.json"] = json.dumps({**KONFIG_GUT, "phasen": {
            "entwicklung": {"modell": "gpt-6-codex"}, "abnahme": {"aufwand": "riesig", "denken": "ja"},
            "kaffee": False, "backlog": "sonnet"}})
        code, daten = self.lauf(self.projekt(dateien), "--phase", "review")
        self.assertEqual(code, 1)
        text = next(e for e in daten["eintraege"] if e["punkt"] == ".claude/workflow.json")["text"]
        for erwartet in ("kein Claude-Modell", "phasen.abnahme.aufwand", "phasen.abnahme.denken", "phasen.kaffee", "phasen.backlog"):
            self.assertIn(erwartet, text)

    def test_fruehe_phasen_laufen_im_leeren_repository(self) -> None:
        for phase in ("erkundung", "konzept", "design"):
            code, daten = self.lauf(self.projekt({"README.md": "x"}), "--phase", phase)
            self.assertEqual(code, 0, (phase, daten))

    def test_module_der_pruefung_decken_alle_sets_der_rollen(self) -> None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("eingang", SKRIPT)
        modul = importlib.util.module_from_spec(spec); spec.loader.exec_module(modul)
        agents = SKRIPT.parents[3] / "agents"
        sets = set()
        for datei in agents.glob("*.md"):
            for zeile in datei.read_text(encoding="utf-8").splitlines()[:14]:
                if zeile.startswith("set: "):
                    sets.add(zeile[5:].strip())
        self.assertEqual(sets - set(modul.MODULE) - {"fest"}, set())

    def test_vorlage_der_konfiguration_ist_gueltig(self) -> None:
        vorlage = SKRIPT.parents[2] / "projekt-einrichten" / "vorlagen" / "workflow.json"
        dateien = self.vollstaendig()
        dateien[".claude/workflow.json"] = vorlage.read_text(encoding="utf-8")
        _, daten = self.lauf(self.projekt(dateien), "--phase", "review")
        self.assertEqual(self.arten(daten)[".claude/workflow.json"], "ok")

    def test_strenge_des_projekts_steht_im_plan(self) -> None:
        dateien = self.vollstaendig()
        dateien[".claude/workflow.json"] = json.dumps({**KONFIG_GUT, "strenge": "leicht"})
        code, daten = self.lauf(self.projekt(dateien), "--phase", "entwicklung")
        self.assertEqual(code, 0, daten)
        self.assertEqual(daten["einstellung"]["strenge"], "leicht")
        self.assertIn("zwei Fachrollen", daten["einstellung"]["strenge_bedeutung"]["team"])
        self.assertEqual(self.arten(daten)["Strenge"], "ok")

    def test_strenge_der_phase_geht_der_des_projekts_vor(self) -> None:
        dateien = self.vollstaendig()
        dateien[".claude/workflow.json"] = json.dumps({**KONFIG_GUT, "strenge": "leicht",
                                                        "phasen": {"abnahme": {"strenge": "voll"}}})
        ordner = self.projekt(dateien)
        _, abnahme = self.lauf(ordner, "--phase", "abnahme")
        _, entwicklung = self.lauf(ordner, "--phase", "entwicklung")
        self.assertEqual(abnahme["einstellung"]["strenge"], "voll")
        self.assertEqual(entwicklung["einstellung"]["strenge"], "leicht")

    def test_ohne_strenge_bleibt_alles_wie_bisher(self) -> None:
        code, daten = self.lauf(self.projekt(self.vollstaendig()), "--phase", "entwicklung")
        self.assertEqual(code, 0)
        self.assertIsNone(daten["einstellung"]["strenge"])
        self.assertNotIn("Strenge", self.arten(daten))

    def test_unbekannte_strenge_ist_ein_fehler(self) -> None:
        for konfig in ({"strenge": "streng"}, {"phasen": {"abnahme": {"strenge": "hoch"}}}):
            dateien = self.vollstaendig()
            dateien[".claude/workflow.json"] = json.dumps({**KONFIG_GUT, **konfig})
            code, daten = self.lauf(self.projekt(dateien), "--phase", "abnahme")
            self.assertEqual(code, 1, konfig)
            self.assertEqual(self.arten(daten)[".claude/workflow.json"], "fehler", konfig)


if __name__ == "__main__":
    unittest.main()
