"""Tests for second_opinion.py (team-acceptance) and session_audit.py (session-audit)."""
from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECOND = ROOT / "skills" / "team-acceptance" / "scripts" / "second_opinion.py"
SESSION = ROOT / "skills" / "session-audit" / "scripts" / "session_audit.py"


def run(script: Path, *args: str, cwd: Path | None = None, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, cwd=cwd, env=env)


class SecondOpinion(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name)
        self.project = self.folder / "project"
        self.project.mkdir()
        subprocess.run(["git", "init", "-q", str(self.project)], check=True)
        (self.project / "a.txt").write_text("a\n", encoding="utf-8")
        self.brief = self.folder / "brief.md"
        self.brief.write_text("Check the diff.", encoding="utf-8")
        self.target = self.folder / "evidence" / "second-opinion.md"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def program(self, name: str, body: str) -> str:
        path = self.folder / name
        path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IEXEC)
        return str(path)

    def test_answer_with_origin(self) -> None:
        prog = self.program("reviewer", 'cat > /dev/null; echo "### Z-1 edge case missing"')
        e = run(SECOND, "--command", prog, "--brief", str(self.brief), "--target", str(self.target),
                "--project", str(self.project))
        self.assertEqual(e.returncode, 0, e.stdout + e.stderr)
        text = self.target.read_text(encoding="utf-8")
        self.assertIn("Z-1 edge case missing", text)
        self.assertIn("Outside text", text)

    def test_change_in_the_project_is_discarded(self) -> None:
        prog = self.program("writer", f'cat > /dev/null; echo x > "{self.project}/new.txt"; echo ok')
        e = run(SECOND, "--command", prog, "--brief", str(self.brief), "--target", str(self.target),
                "--project", str(self.project))
        self.assertEqual(e.returncode, 3, e.stdout)
        self.assertFalse(self.target.exists())

    def test_missing_program_means_not_checked(self) -> None:
        e = run(SECOND, "--command", "does-not-exist-xyz", "--brief", str(self.brief), "--target", str(self.target))
        self.assertEqual(e.returncode, 2)
        self.assertIn("not checked", e.stdout)

    def test_empty_answer_means_not_checked(self) -> None:
        prog = self.program("silent", "cat > /dev/null")
        e = run(SECOND, "--command", prog, "--brief", str(self.brief), "--target", str(self.target),
                "--project", str(self.project))
        self.assertEqual(e.returncode, 2)


TRANSCRIPT = [
    {"type": "attachment", "attachment": {"type": "skill_listing", "content": "- workflow:who: overview\n- workflow:team-acceptance: acceptance"}},
    {"type": "user", "timestamp": "2026-12-02T10:00:00Z", "message": {"role": "user", "content": "Please check the PR, contact max@example.org"}},
    {"type": "assistant", "timestamp": "2026-12-02T10:00:05Z", "message": {"content": [
        {"type": "tool_use", "id": "t1", "name": "Skill", "input": {"skill": "workflow:team-acceptance"}},
        {"type": "tool_use", "id": "t2", "name": "Agent", "input": {"subagent_type": "workflow:code-reviewer", "description": "read diff", "model": "sonnet"}},
        {"type": "tool_use", "id": "t3", "name": "Write", "input": {"file_path": "src/a.py", "content": "secret"}}]}},
    {"type": "user", "timestamp": "2026-12-02T10:00:09Z", "message": {"content": [
        {"type": "tool_result", "tool_use_id": "t3", "is_error": True, "content": "PreToolUse hook blocked: role only writes notes, token ghp_abcdefghijklmnopqrstuvwxyz123"}]}},
    {"type": "attachment", "attachment": {"type": "hook_non_blocking_error", "hookName": "post-check", "hookEvent": "SubagentStop", "exitCode": 1, "stderr": "file outside"}},
    {"type": "user", "message": {"content": "<command-name>/workflow:finish-pr</command-name>"}},
]


class SessionAudit(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.transcript = Path(self.tmp.name) / "session.jsonl"
        self.transcript.write_text("\n".join(json.dumps(e) for e in TRANSCRIPT) + "\nbroken\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def report(self, *args: str) -> str:
        e = run(SESSION, str(self.transcript), *args)
        self.assertEqual(e.returncode, 0, e.stdout + e.stderr)
        return e.stdout

    def test_timeline_with_lines(self) -> None:
        text = self.report()
        self.assertIn("| 3 | 10:00:05 | skill | `workflow:team-acceptance` |", text)
        self.assertIn("role | `workflow:code-reviewer`: read diff (model=sonnet)", text)
        self.assertIn("| 4 | 10:00:09 | denied | `Write`:", text)
        self.assertIn("SubagentStop `post-check`", text)
        self.assertIn("command | /workflow:finish-pr", text)

    def test_secrets_and_contents_stay_out(self) -> None:
        text = self.report()
        self.assertNotIn("max@example.org", text)
        self.assertNotIn("ghp_abcdef", text)
        self.assertNotIn("secret", text)

    def test_skill_listed_and_called(self) -> None:
        text = self.report("--skill", "workflow:team-acceptance")
        self.assertIn("in the session's skill listing: yes", text)
        self.assertIn("called: 1 times (lines 3)", text)
        text = self.report("--skill", "workflow:session-audit")
        self.assertIn("in the session's skill listing: no", text)

    def test_roles_of_the_session_with_their_own_timeline(self) -> None:
        folder = self.transcript.parent / "session" / "subagents"
        folder.mkdir(parents=True)
        (folder / "agent-1.jsonl").write_text(json.dumps(TRANSCRIPT[3]) + "\n", encoding="utf-8")
        (folder / "agent-1.meta.json").write_text(json.dumps({"agentType": "workflow-ops:sre", "model": "m"}), encoding="utf-8")
        text = self.report()
        self.assertIn("## Role `workflow-ops:sre`", text)
        self.assertIn("Errors and denials: 1.", text)

    def test_without_transcript(self) -> None:
        e = run(SESSION, str(Path(self.tmp.name) / "missing.jsonl"))
        self.assertEqual(e.returncode, 2)


if __name__ == "__main__":
    unittest.main()
