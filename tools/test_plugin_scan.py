"""Tests for tools/plugin_scan.py with a fake scanner. They do not prove how SkillSpector itself judges."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools" / "plugin_scan.py"

FAKE = r'''
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
folder = Path(args[1])
with open(os.environ["FAKE_LOG"], "a", encoding="utf-8") as log:
    log.write(json.dumps({"args": args, "osv": os.environ.get("SKILLSPECTOR_OSV_DB_PATH"),
                          "files": [p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()]}) + "\n")
if os.environ.get("FAKE_CRASH"):
    sys.exit(2)
issue = {"severity": os.environ.get("FAKE_SEVERITY", "LOW"), "id": "X1", "code_snippet": "text-found",
         "location": {"file": "a.md", "start_line": 3}}
Path(args[args.index("--output") + 1]).write_text(json.dumps({
    "execution_successful": True, "metadata": {"llm_requested": bool(os.environ.get("FAKE_LLM"))},
    "analysis_completeness": {"is_complete": False}, "issues": [issue]}), encoding="utf-8")
sys.exit(1)
'''


class PluginScan(unittest.TestCase):
    def run_scan(self, **extra: str) -> tuple[int, str, dict[str, dict]]:
        with tempfile.TemporaryDirectory() as tmp:
            fake, log = Path(tmp) / "fake.py", Path(tmp) / "log"
            fake.write_text(FAKE, encoding="utf-8")
            run = subprocess.run([sys.executable, str(SCRIPT), "--", sys.executable, str(fake)], capture_output=True,
                                 text=True, env={**os.environ, "FAKE_LOG": str(log), **extra})
            calls = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
            return run.returncode, run.stdout + run.stderr, {Path(c["args"][1]).name: c for c in calls}

    def test_every_plugin_with_its_shipped_files_and_never_a_model(self) -> None:
        code, output, calls = self.run_scan()
        self.assertEqual(code, 0, output)
        plugins = {p.parent.parent.name for p in ROOT.glob("plugins/*/.claude-plugin/plugin.json")}
        self.assertEqual(set(calls), plugins | {"workflow"})
        for call in calls.values():
            self.assertIn("--no-llm", call["args"])
            self.assertTrue(call["osv"])
        for path in ("hooks/hooks.json", ".mcp.json", ".claude-plugin/plugin.json", "skills/retro/SKILL.md"):
            self.assertIn(path, calls["workflow"]["files"])
        self.assertFalse([f for f in calls["workflow"]["files"] if f.startswith(("plugins/", "tools/test_", ".github/"))])
        self.assertIn("hooks/hooks.json", calls["daily"]["files"])
        self.assertIn("incomplete", output)
        self.assertNotIn("text-found", output)

    def test_high_finding_fails(self) -> None:
        self.assertEqual(self.run_scan(FAKE_SEVERITY="HIGH")[0], 1)

    def test_abort_or_run_with_model_is_not_checked(self) -> None:
        for extra in ({"FAKE_CRASH": "1"}, {"FAKE_LLM": "1"}):
            code, output, _ = self.run_scan(**extra)
            self.assertEqual(code, 2)
            self.assertIn("not checked", output)


if __name__ == "__main__":
    unittest.main()
