"""Tests for hooks/rtk.mjs with a mock rtk."""
from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")


@unittest.skipUnless(NODE and os.name != "nt", "needs node and a shell script as rtk")
class RtkHook(unittest.TestCase):
    def setUp(self) -> None:
        self.project = Path(tempfile.mkdtemp())
        (self.project / ".git").mkdir()
        (self.project / ".claude").mkdir()
        self.bin = Path(tempfile.mkdtemp())

    def tearDown(self) -> None:
        shutil.rmtree(self.project, ignore_errors=True)
        shutil.rmtree(self.bin, ignore_errors=True)

    def rtk(self, code: int, output: str) -> None:
        path = self.bin / "rtk"
        path.write_text(f'#!/bin/sh\n[ "$1" = "rewrite" ] || exit 9\nprintf "%s" "{output}"\nexit {code}\n', encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IEXEC)

    def config(self, content: dict) -> None:
        (self.project / ".claude" / "workflow.json").write_text(json.dumps(content), encoding="utf-8")

    def bash(self, command: str, role: str | None = None) -> dict | None:
        data = {"hook_event_name": "PreToolUse", "cwd": str(self.project), "tool_name": "Bash",
                "tool_input": {"command": command, "description": "x"}}
        if role:
            data["agent_type"] = role
        run = subprocess.run(
            [NODE, str(ROOT / "hooks" / "rtk.mjs")], input=json.dumps(data), capture_output=True, text=True,
            env={"PATH": f"{self.bin}{os.pathsep}{os.path.dirname(NODE)}", "CLAUDE_PLUGIN_ROOT": str(ROOT)},
            timeout=60,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)["hookSpecificOutput"] if run.stdout.strip() else None

    def test_without_rtk_nothing(self) -> None:
        self.assertIsNone(self.bash("git status"))

    def test_allows_and_rewrites(self) -> None:
        self.rtk(0, "rtk git status")
        answer = self.bash("git status")
        self.assertEqual(answer["permissionDecision"], "allow")
        self.assertEqual(answer["updatedInput"], {"command": "rtk git status", "description": "x"})

    def test_asks_without_permission(self) -> None:
        self.rtk(3, "rtk git push")
        answer = self.bash("git push")
        self.assertNotIn("permissionDecision", answer)

    def test_unchanged_on_1_2_and_error(self) -> None:
        for code in (1, 2, 9):
            self.rtk(code, "whatever")
            self.assertIsNone(self.bash("ls"), code)

    def test_check_command_stays_unshortened(self) -> None:
        self.rtk(0, "rtk pytest")
        self.config({"check_command": "python3 -m pytest", "pre_commit": "npm test"})
        self.assertIsNone(self.bash("python3 -m pytest -q"))
        self.assertIsNone(self.bash("npm test"))

    def test_german_keys_from_version_1(self) -> None:
        self.rtk(0, "rtk pytest")
        self.config({"pruefbefehl": "python3 -m pytest", "vor_commit": "npm test"})
        self.assertIsNone(self.bash("python3 -m pytest -q"))
        self.assertIsNone(self.bash("npm test"))

    def test_can_be_switched_off(self) -> None:
        self.rtk(0, "rtk ls")
        self.config({"rtk": False})
        self.assertIsNone(self.bash("ls"))

    def test_also_for_roles(self) -> None:
        self.rtk(0, "rtk git diff")
        self.assertEqual(self.bash("git diff", role="workflow:code-reviewer")["updatedInput"]["command"], "rtk git diff")


if __name__ == "__main__":
    unittest.main()
