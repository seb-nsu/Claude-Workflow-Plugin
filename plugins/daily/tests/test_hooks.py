"""Tests für die Hooks unter hooks/. Jeder Test ruft das Skript wie Claude Code auf:
JSON auf der Standardeingabe, Antwort als JSON auf der Standardausgabe."""
from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "node ist nicht installiert")
class Basis(unittest.TestCase):
    def setUp(self) -> None:
        self.projekt = Path(tempfile.mkdtemp())
        (self.projekt / ".git").mkdir()
        (self.projekt / ".claude").mkdir()
        self.bin = Path(tempfile.mkdtemp())
        self.pfad = f"{self.bin}{os.pathsep}{os.path.dirname(NODE)}"

    def tearDown(self) -> None:
        shutil.rmtree(self.projekt, ignore_errors=True)
        shutil.rmtree(self.bin, ignore_errors=True)

    def konfig(self, inhalt: dict) -> None:
        (self.projekt / ".claude" / "workflow.json").write_text(json.dumps(inhalt), encoding="utf-8")

    def aufruf(self, skript: str, daten: dict) -> dict | None:
        lauf = subprocess.run(
            [NODE, str(WURZEL / "hooks" / skript)], input=json.dumps(daten), capture_output=True, text=True,
            env={"PATH": self.pfad, "CLAUDE_PLUGIN_ROOT": str(WURZEL), "CLAUDE_PROJECT_DIR": str(self.projekt)},
            timeout=60,
        )
        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        return json.loads(lauf.stdout)["hookSpecificOutput"] if lauf.stdout.strip() else None

    def bash(self, skript: str, befehl: str) -> dict | None:
        return self.aufruf(skript, {"hook_event_name": "PreToolUse", "cwd": str(self.projekt), "tool_name": "Bash",
                                    "tool_input": {"command": befehl, "description": "x"}})


class ClaudeMd(Basis):
    def start(self) -> str | None:
        antwort = self.aufruf("claude-md.mjs", {"hook_event_name": "SessionStart", "cwd": str(self.projekt)})
        if antwort is None:
            return None
        self.assertEqual(antwort["hookEventName"], "SessionStart")
        return antwort["additionalContext"]

    def test_vorhanden_still(self) -> None:
        (self.projekt / "CLAUDE.md").write_text("# Projekt\n", encoding="utf-8")
        self.assertIsNone(self.start())

    def test_fehlt(self) -> None:
        self.assertIn("keine CLAUDE.md", self.start())

    def test_falsche_schreibweise(self) -> None:
        (self.projekt / "Claude.md").write_text("# Projekt\n", encoding="utf-8")
        text = self.start()
        self.assertIn('heißt "Claude.md"', text)

    def test_agents_md(self) -> None:
        (self.projekt / "AGENTS.md").write_text("# Regeln\n", encoding="utf-8")
        self.assertIn("@AGENTS.md", self.start())

    def test_sehr_lang(self) -> None:
        (self.projekt / "CLAUDE.md").write_text("Regel mit etwas Text.\n" * 600, encoding="utf-8")
        self.assertIn("Zeichen", self.start())

    def test_viele_kurze_zeilen_still(self) -> None:
        # Die Grenze zählt Zeichen: 400 kurze Zeilen kosten wenig und lösen nichts aus.
        (self.projekt / "CLAUDE.md").write_text("x\n" * 400, encoding="utf-8")
        self.assertIsNone(self.start())

    def test_abschaltbar(self) -> None:
        self.konfig({"claude_md_hinweis": False})
        self.assertIsNone(self.start())

    def test_kein_git_projekt(self) -> None:
        ohne = Path(tempfile.mkdtemp())
        try:
            antwort = self.aufruf("claude-md.mjs", {"hook_event_name": "SessionStart", "cwd": str(ohne)})
        finally:
            shutil.rmtree(ohne, ignore_errors=True)
        # Ohne .git aufwärts kein Hinweis; tempfile liegt nicht in einem Repository.
        self.assertIsNone(antwort)


class VorCommit(Basis):
    def test_ohne_konfig_erlaubt(self) -> None:
        self.assertIsNone(self.bash("vor-commit.mjs", "git commit -m x"))

    def test_gruen_erlaubt(self) -> None:
        self.konfig({"vor_commit": f'"{sys.executable}" -c "import sys; sys.exit(0)"'})
        self.assertIsNone(self.bash("vor-commit.mjs", "git commit -m x"))

    def test_rot_lehnt_ab(self) -> None:
        self.konfig({"vor_commit": f'"{sys.executable}" -c "print(\'kaputt\'); import sys; sys.exit(3)"'})
        antwort = self.bash("vor-commit.mjs", "git -C . commit -m x")
        self.assertEqual(antwort["permissionDecision"], "deny")
        self.assertIn("kaputt", antwort["permissionDecisionReason"])

    def test_andere_befehle_unberuehrt(self) -> None:
        self.konfig({"vor_commit": f'"{sys.executable}" -c "import sys; sys.exit(1)"'})
        self.assertIsNone(self.bash("vor-commit.mjs", "git status"))

    def test_kaputte_konfig_laesst_durch(self) -> None:
        (self.projekt / ".claude" / "workflow.json").write_text("{kaputt", encoding="utf-8")
        self.assertIsNone(self.bash("vor-commit.mjs", "git commit -m x"))


@unittest.skipIf(os.name == "nt", "nachgebautes rtk ist ein Shell-Skript")
class Rtk(Basis):
    def rtk_nachbauen(self, code: int, ausgabe: str) -> None:
        datei = self.bin / "rtk"
        datei.write_text(f'#!/bin/sh\n[ "$1" = "rewrite" ] || exit 9\nprintf "%s" "{ausgabe}"\nexit {code}\n', encoding="utf-8")
        datei.chmod(datei.stat().st_mode | stat.S_IEXEC)

    def test_ohne_rtk_nichts(self) -> None:
        self.assertIsNone(self.bash("rtk.mjs", "git status"))

    def test_erlaubt_und_schreibt_um(self) -> None:
        self.rtk_nachbauen(0, "rtk git status")
        antwort = self.bash("rtk.mjs", "git status")
        self.assertEqual(antwort["permissionDecision"], "allow")
        self.assertEqual(antwort["updatedInput"]["command"], "rtk git status")
        self.assertEqual(antwort["updatedInput"]["description"], "x")

    def test_fragen_schreibt_um_ohne_erlaubnis(self) -> None:
        self.rtk_nachbauen(3, "rtk git push")
        antwort = self.bash("rtk.mjs", "git push")
        self.assertNotIn("permissionDecision", antwort)
        self.assertEqual(antwort["updatedInput"]["command"], "rtk git push")

    def test_kein_gegenstueck_oder_deny(self) -> None:
        for code in (1, 2, 9):
            self.rtk_nachbauen(code, "egal")
            self.assertIsNone(self.bash("rtk.mjs", "ls"), code)

    def test_pruefbefehl_bleibt_ungekuerzt(self) -> None:
        self.rtk_nachbauen(0, "rtk pytest")
        self.konfig({"pruefbefehl": "python3 -m pytest", "vor_commit": "npm test"})
        self.assertIsNone(self.bash("rtk.mjs", "python3 -m pytest -q"))
        self.assertIsNone(self.bash("rtk.mjs", "npm test"))

    def test_abschaltbar(self) -> None:
        self.rtk_nachbauen(0, "rtk git status")
        self.konfig({"rtk": False})
        self.assertIsNone(self.bash("rtk.mjs", "git status"))

    def test_schon_rtk(self) -> None:
        self.rtk_nachbauen(0, "rtk rtk git status")
        self.assertIsNone(self.bash("rtk.mjs", "rtk git status"))


if __name__ == "__main__":
    unittest.main()
