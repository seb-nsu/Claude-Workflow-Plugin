"""Tests für hooks/rtk.mjs mit einem nachgebauten rtk."""
from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")


@unittest.skipUnless(NODE and os.name != "nt", "braucht node und ein Shell-Skript als rtk")
class RtkHook(unittest.TestCase):
    def setUp(self) -> None:
        self.projekt = Path(tempfile.mkdtemp())
        (self.projekt / ".git").mkdir()
        (self.projekt / ".claude").mkdir()
        self.bin = Path(tempfile.mkdtemp())

    def tearDown(self) -> None:
        shutil.rmtree(self.projekt, ignore_errors=True)
        shutil.rmtree(self.bin, ignore_errors=True)

    def rtk(self, code: int, ausgabe: str) -> None:
        datei = self.bin / "rtk"
        datei.write_text(f'#!/bin/sh\n[ "$1" = "rewrite" ] || exit 9\nprintf "%s" "{ausgabe}"\nexit {code}\n', encoding="utf-8")
        datei.chmod(datei.stat().st_mode | stat.S_IEXEC)

    def konfig(self, inhalt: dict) -> None:
        (self.projekt / ".claude" / "workflow.json").write_text(json.dumps(inhalt), encoding="utf-8")

    def bash(self, befehl: str, rolle: str | None = None) -> dict | None:
        daten = {"hook_event_name": "PreToolUse", "cwd": str(self.projekt), "tool_name": "Bash",
                 "tool_input": {"command": befehl, "description": "x"}}
        if rolle:
            daten["agent_type"] = rolle
        lauf = subprocess.run(
            [NODE, str(WURZEL / "hooks" / "rtk.mjs")], input=json.dumps(daten), capture_output=True, text=True,
            env={"PATH": f"{self.bin}{os.pathsep}{os.path.dirname(NODE)}", "CLAUDE_PLUGIN_ROOT": str(WURZEL)},
            timeout=60,
        )
        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        return json.loads(lauf.stdout)["hookSpecificOutput"] if lauf.stdout.strip() else None

    def test_ohne_rtk_nichts(self) -> None:
        self.assertIsNone(self.bash("git status"))

    def test_erlaubt_und_schreibt_um(self) -> None:
        self.rtk(0, "rtk git status")
        antwort = self.bash("git status")
        self.assertEqual(antwort["permissionDecision"], "allow")
        self.assertEqual(antwort["updatedInput"], {"command": "rtk git status", "description": "x"})

    def test_fragen_ohne_erlaubnis(self) -> None:
        self.rtk(3, "rtk git push")
        antwort = self.bash("git push")
        self.assertNotIn("permissionDecision", antwort)

    def test_unveraendert_bei_1_2_und_fehler(self) -> None:
        for code in (1, 2, 9):
            self.rtk(code, "egal")
            self.assertIsNone(self.bash("ls"), code)

    def test_pruefbefehl_bleibt_ungekuerzt(self) -> None:
        self.rtk(0, "rtk pytest")
        self.konfig({"pruefbefehl": "python3 -m pytest", "vor_commit": "npm test"})
        self.assertIsNone(self.bash("python3 -m pytest -q"))
        self.assertIsNone(self.bash("npm test"))

    def test_abschaltbar(self) -> None:
        self.rtk(0, "rtk ls")
        self.konfig({"rtk": False})
        self.assertIsNone(self.bash("ls"))

    def test_auch_fuer_rollen(self) -> None:
        self.rtk(0, "rtk git diff")
        self.assertEqual(self.bash("git diff", rolle="workflow:code-reviewer")["updatedInput"]["command"], "rtk git diff")


if __name__ == "__main__":
    unittest.main()
