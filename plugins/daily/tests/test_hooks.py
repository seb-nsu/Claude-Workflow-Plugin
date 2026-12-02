"""Tests for the hooks under hooks/. Every test calls the script the way Claude Code does:
JSON on standard input, answer as JSON on standard output."""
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

ROOT = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "node is not installed")
class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.project = Path(tempfile.mkdtemp())
        (self.project / ".git").mkdir()
        (self.project / ".claude").mkdir()
        self.bin = Path(tempfile.mkdtemp())
        self.path = f"{self.bin}{os.pathsep}{os.path.dirname(NODE)}"

    def tearDown(self) -> None:
        shutil.rmtree(self.project, ignore_errors=True)
        shutil.rmtree(self.bin, ignore_errors=True)

    def config(self, content: dict) -> None:
        (self.project / ".claude" / "workflow.json").write_text(json.dumps(content), encoding="utf-8")

    def call(self, script: str, data: dict) -> dict | None:
        run = subprocess.run(
            [NODE, str(ROOT / "hooks" / script)], input=json.dumps(data), capture_output=True, text=True,
            env={"PATH": self.path, "CLAUDE_PLUGIN_ROOT": str(ROOT), "CLAUDE_PROJECT_DIR": str(self.project)},
            timeout=60,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)["hookSpecificOutput"] if run.stdout.strip() else None

    def bash(self, script: str, command: str) -> dict | None:
        return self.call(script, {"hook_event_name": "PreToolUse", "cwd": str(self.project), "tool_name": "Bash",
                                  "tool_input": {"command": command, "description": "x"}})


class ClaudeMd(Base):
    def start(self) -> str | None:
        answer = self.call("claude-md.mjs", {"hook_event_name": "SessionStart", "cwd": str(self.project)})
        if answer is None:
            return None
        self.assertEqual(answer["hookEventName"], "SessionStart")
        return answer["additionalContext"]

    def test_present_silent(self) -> None:
        (self.project / "CLAUDE.md").write_text("# Project\n", encoding="utf-8")
        self.assertIsNone(self.start())

    def test_missing(self) -> None:
        self.assertIn("no CLAUDE.md", self.start())

    def test_wrong_spelling(self) -> None:
        (self.project / "Claude.md").write_text("# Project\n", encoding="utf-8")
        text = self.start()
        self.assertIn('is called "Claude.md"', text)

    def test_agents_md(self) -> None:
        (self.project / "AGENTS.md").write_text("# Rules\n", encoding="utf-8")
        self.assertIn("@AGENTS.md", self.start())

    def test_very_long(self) -> None:
        (self.project / "CLAUDE.md").write_text("Rule with some text.\n" * 600, encoding="utf-8")
        self.assertIn("characters", self.start())

    def test_many_short_lines_silent(self) -> None:
        # The limit counts characters: 400 short lines cost little and trigger nothing.
        (self.project / "CLAUDE.md").write_text("x\n" * 400, encoding="utf-8")
        self.assertIsNone(self.start())

    def test_can_be_turned_off(self) -> None:
        self.config({"claude_md_hint": False})
        self.assertIsNone(self.start())

    def test_german_key_of_version_1(self) -> None:
        self.config({"claude_md_hinweis": False})
        self.assertIsNone(self.start())

    def test_no_git_project(self) -> None:
        outside = Path(tempfile.mkdtemp())
        try:
            answer = self.call("claude-md.mjs", {"hook_event_name": "SessionStart", "cwd": str(outside)})
        finally:
            shutil.rmtree(outside, ignore_errors=True)
        # Without .git upwards no hint; tempfile is not inside a repository.
        self.assertIsNone(answer)


class PreCommit(Base):
    def test_without_config_allows(self) -> None:
        self.assertIsNone(self.bash("pre-commit.mjs", "git commit -m x"))

    def test_green_allows(self) -> None:
        self.config({"pre_commit": f'"{sys.executable}" -c "import sys; sys.exit(0)"'})
        self.assertIsNone(self.bash("pre-commit.mjs", "git commit -m x"))

    def test_red_denies(self) -> None:
        self.config({"pre_commit": f'"{sys.executable}" -c "print(\'broken\'); import sys; sys.exit(3)"'})
        answer = self.bash("pre-commit.mjs", "git -C . commit -m x")
        self.assertEqual(answer["permissionDecision"], "deny")
        self.assertIn("broken", answer["permissionDecisionReason"])

    def test_german_key_of_version_1(self) -> None:
        self.config({"vor_commit": f'"{sys.executable}" -c "import sys; sys.exit(3)"'})
        self.assertEqual(self.bash("pre-commit.mjs", "git commit -m x")["permissionDecision"], "deny")

    def test_other_commands_untouched(self) -> None:
        self.config({"pre_commit": f'"{sys.executable}" -c "import sys; sys.exit(1)"'})
        self.assertIsNone(self.bash("pre-commit.mjs", "git status"))

    def test_broken_config_lets_through(self) -> None:
        (self.project / ".claude" / "workflow.json").write_text("{broken", encoding="utf-8")
        self.assertIsNone(self.bash("pre-commit.mjs", "git commit -m x"))


@unittest.skipIf(os.name == "nt", "the fake rtk is a shell script")
class Rtk(Base):
    def fake_rtk(self, code: int, output: str) -> None:
        file = self.bin / "rtk"
        file.write_text(f'#!/bin/sh\n[ "$1" = "rewrite" ] || exit 9\nprintf "%s" "{output}"\nexit {code}\n', encoding="utf-8")
        file.chmod(file.stat().st_mode | stat.S_IEXEC)

    def test_without_rtk_nothing(self) -> None:
        self.assertIsNone(self.bash("rtk.mjs", "git status"))

    def test_allows_and_rewrites(self) -> None:
        self.fake_rtk(0, "rtk git status")
        answer = self.bash("rtk.mjs", "git status")
        self.assertEqual(answer["permissionDecision"], "allow")
        self.assertEqual(answer["updatedInput"]["command"], "rtk git status")
        self.assertEqual(answer["updatedInput"]["description"], "x")

    def test_ask_rewrites_without_permission(self) -> None:
        self.fake_rtk(3, "rtk git push")
        answer = self.bash("rtk.mjs", "git push")
        self.assertNotIn("permissionDecision", answer)
        self.assertEqual(answer["updatedInput"]["command"], "rtk git push")

    def test_no_counterpart_or_deny(self) -> None:
        for code in (1, 2, 9):
            self.fake_rtk(code, "whatever")
            self.assertIsNone(self.bash("rtk.mjs", "ls"), code)

    def test_check_command_stays_unshortened(self) -> None:
        self.fake_rtk(0, "rtk pytest")
        self.config({"check_command": "python3 -m pytest", "pre_commit": "npm test"})
        self.assertIsNone(self.bash("rtk.mjs", "python3 -m pytest -q"))
        self.assertIsNone(self.bash("rtk.mjs", "npm test"))

    def test_check_command_german_key(self) -> None:
        self.fake_rtk(0, "rtk pytest")
        self.config({"pruefbefehl": "python3 -m pytest"})
        self.assertIsNone(self.bash("rtk.mjs", "python3 -m pytest -q"))

    def test_can_be_turned_off(self) -> None:
        self.fake_rtk(0, "rtk git status")
        self.config({"rtk": False})
        self.assertIsNone(self.bash("rtk.mjs", "git status"))

    def test_already_rtk(self) -> None:
        self.fake_rtk(0, "rtk rtk git status")
        self.assertIsNone(self.bash("rtk.mjs", "rtk git status"))


if __name__ == "__main__":
    unittest.main()
