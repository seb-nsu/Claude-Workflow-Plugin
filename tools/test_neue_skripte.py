"""Tests für zweitpruefung.py (team-abnahme) und sitzung_auswerten.py (sitzung-auswerten)."""
from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
ZWEIT = WURZEL / "skills" / "team-abnahme" / "scripts" / "zweitpruefung.py"
SITZUNG = WURZEL / "skills" / "sitzung-auswerten" / "scripts" / "sitzung_auswerten.py"


def lauf(skript: Path, *args: str, cwd: Path | None = None, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(skript), *args], capture_output=True, text=True, cwd=cwd, env=env)


class Zweitpruefung(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.ordner = Path(self.tmp.name)
        self.projekt = self.ordner / "projekt"
        self.projekt.mkdir()
        subprocess.run(["git", "init", "-q", str(self.projekt)], check=True)
        (self.projekt / "a.txt").write_text("a\n", encoding="utf-8")
        self.auftrag = self.ordner / "auftrag.md"
        self.auftrag.write_text("Prüfe den Diff.", encoding="utf-8")
        self.ziel = self.ordner / "belege" / "zweitpruefung.md"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def programm(self, name: str, rumpf: str) -> str:
        pfad = self.ordner / name
        pfad.write_text(f"#!/bin/sh\n{rumpf}\n", encoding="utf-8")
        pfad.chmod(pfad.stat().st_mode | stat.S_IEXEC)
        return str(pfad)

    def test_antwort_mit_herkunft(self) -> None:
        prog = self.programm("pruefer", 'cat > /dev/null; echo "### Z-1 Randfall fehlt"')
        e = lauf(ZWEIT, "--befehl", prog, "--auftrag", str(self.auftrag), "--ziel", str(self.ziel),
                 "--projekt", str(self.projekt))
        self.assertEqual(e.returncode, 0, e.stdout + e.stderr)
        text = self.ziel.read_text(encoding="utf-8")
        self.assertIn("Z-1 Randfall fehlt", text)
        self.assertIn("Fremdtext", text)

    def test_aenderung_im_projekt_wird_verworfen(self) -> None:
        prog = self.programm("schreiber", f'cat > /dev/null; echo x > "{self.projekt}/neu.txt"; echo ok')
        e = lauf(ZWEIT, "--befehl", prog, "--auftrag", str(self.auftrag), "--ziel", str(self.ziel),
                 "--projekt", str(self.projekt))
        self.assertEqual(e.returncode, 3, e.stdout)
        self.assertFalse(self.ziel.exists())

    def test_fehlendes_programm_heisst_nicht_geprueft(self) -> None:
        e = lauf(ZWEIT, "--befehl", "gibt-es-nicht-xyz", "--auftrag", str(self.auftrag), "--ziel", str(self.ziel))
        self.assertEqual(e.returncode, 2)
        self.assertIn("nicht geprüft", e.stdout)

    def test_leere_antwort_heisst_nicht_geprueft(self) -> None:
        prog = self.programm("stumm", "cat > /dev/null")
        e = lauf(ZWEIT, "--befehl", prog, "--auftrag", str(self.auftrag), "--ziel", str(self.ziel),
                 "--projekt", str(self.projekt))
        self.assertEqual(e.returncode, 2)


VERLAUF = [
    {"type": "attachment", "attachment": {"type": "skill_listing", "content": "- workflow:wer: Übersicht\n- workflow:team-abnahme: Abnahme"}},
    {"type": "user", "timestamp": "2026-12-02T10:00:00Z", "message": {"role": "user", "content": "Bitte prüfe den PR, Kontakt max@example.org"}},
    {"type": "assistant", "timestamp": "2026-12-02T10:00:05Z", "message": {"content": [
        {"type": "tool_use", "id": "t1", "name": "Skill", "input": {"skill": "workflow:team-abnahme"}},
        {"type": "tool_use", "id": "t2", "name": "Agent", "input": {"subagent_type": "workflow:code-reviewer", "description": "Diff lesen", "model": "sonnet"}},
        {"type": "tool_use", "id": "t3", "name": "Write", "input": {"file_path": "src/a.py", "content": "geheim"}}]}},
    {"type": "user", "timestamp": "2026-12-02T10:00:09Z", "message": {"content": [
        {"type": "tool_result", "tool_use_id": "t3", "is_error": True, "content": "PreToolUse hook blocked: Rolle schreibt nur Notizen, token ghp_abcdefghijklmnopqrstuvwxyz123"}]}},
    {"type": "attachment", "attachment": {"type": "hook_non_blocking_error", "hookName": "nachpruefung", "hookEvent": "SubagentStop", "exitCode": 1, "stderr": "Datei ausserhalb"}},
    {"type": "user", "message": {"content": "<command-name>/workflow:pr-abschliessen</command-name>"}},
]


class SitzungAuswerten(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.verlauf = Path(self.tmp.name) / "sitzung.jsonl"
        self.verlauf.write_text("\n".join(json.dumps(e) for e in VERLAUF) + "\nkaputt\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def bericht(self, *args: str) -> str:
        e = lauf(SITZUNG, str(self.verlauf), *args)
        self.assertEqual(e.returncode, 0, e.stdout + e.stderr)
        return e.stdout

    def test_zeitleiste_mit_zeilen(self) -> None:
        text = self.bericht()
        self.assertIn("| 3 | 10:00:05 | skill | `workflow:team-abnahme` |", text)
        self.assertIn("rolle | `workflow:code-reviewer`: Diff lesen (model=sonnet)", text)
        self.assertIn("| 4 | 10:00:09 | abgelehnt | `Write`:", text)
        self.assertIn("SubagentStop `nachpruefung`", text)
        self.assertIn("befehl | /workflow:pr-abschliessen", text)

    def test_geheimnisse_und_inhalte_bleiben_draussen(self) -> None:
        text = self.bericht()
        self.assertNotIn("max@example.org", text)
        self.assertNotIn("ghp_abcdef", text)
        self.assertNotIn("geheim", text)

    def test_skill_gelistet_und_aufgerufen(self) -> None:
        text = self.bericht("--skill", "workflow:team-abnahme")
        self.assertIn("in der Skill-Liste der Sitzung: ja", text)
        self.assertIn("aufgerufen: 1-mal (Zeilen 3)", text)
        text = self.bericht("--skill", "workflow:sitzung-auswerten")
        self.assertIn("in der Skill-Liste der Sitzung: nein", text)

    def test_rollen_der_sitzung_mit_eigener_zeitleiste(self) -> None:
        ordner = self.verlauf.parent / "sitzung" / "subagents"
        ordner.mkdir(parents=True)
        (ordner / "agent-1.jsonl").write_text(json.dumps(VERLAUF[3]) + "\n", encoding="utf-8")
        (ordner / "agent-1.meta.json").write_text(json.dumps({"agentType": "workflow-betrieb:sre", "model": "m"}), encoding="utf-8")
        text = self.bericht()
        self.assertIn("## Rolle `workflow-betrieb:sre`", text)
        self.assertIn("Fehler und Ablehnungen: 1.", text)

    def test_ohne_verlauf(self) -> None:
        e = lauf(SITZUNG, str(Path(self.tmp.name) / "fehlt.jsonl"))
        self.assertEqual(e.returncode, 2)


if __name__ == "__main__":
    unittest.main()
