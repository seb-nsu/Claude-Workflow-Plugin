"""Tests for tools/probe.py with a fake agent program (WP-10, WP-16).

They prove the evaluation, not that `claude -p` outputs the way the fake does.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools" / "probe.py"

FAKE = r'''
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
if "--version" in args:
    print("9.9.9 (fake)"); sys.exit(0)
if os.environ.get("FAKE_CRASH"):
    print("broken", file=sys.stderr); sys.exit(3)
request = args[args.index("-p") + 1]
plugin = args[args.index("--plugin-dir") + 1]
commands = [] if os.environ.get("FAKE_WITHOUT_PLUGIN") else ["workflow:resume", "workflow:handoff"]
path = os.environ.get("FAKE_OTHER_COPY") or plugin
print(json.dumps({"type": "system", "subtype": "init", "model": "fake-1", "slash_commands": commands,
                  "plugins": [] if not commands else [{"name": "workflow", "path": path}]}))
skill = "resume" if "leave off" in request or "last work" in request else "handoff"
if os.environ.get("FAKE_WRONG"):
    skill = "who"
if os.environ.get("FAKE_TURNS_USED_UP"):
    print(json.dumps({"type": "result", "subtype": "error_max_turns", "total_cost_usd": 0.01})); sys.exit(1)
print(json.dumps({"type": "assistant", "message": {"content": [
    {"type": "tool_use", "id": "t1", "name": "Skill", "input": {"skill": "workflow:" + skill}},
    {"type": "tool_use", "name": "Bash", "input": {"command": "python3 x/entry_check.py --phase development"}}]}}))
if skill == "handoff":
    Path("docs/handoff").mkdir(parents=True, exist_ok=True)
    Path("docs/handoff/CURRENT.md").write_text("x", encoding="utf-8")
if os.environ.get("FAKE_SKILL_ERROR"):
    print(json.dumps({"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": "t1", "is_error": True, "content": "unknown skill"}]}}))
print(json.dumps({"type": "result", "result": "answer text is not judged", "total_cost_usd": 0.02}))
'''


class Probe(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)
        (self.folder / "fake.py").write_text(FAKE, encoding="utf-8")
        self.env = {**os.environ, "PROBE_RESULTS": str(self.folder / "res"),
                    "PROBE_RUNNER": f"{sys.executable} {self.folder / 'fake.py'}"}

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_probe(self, *arguments: str, **extra: str) -> tuple[int, str, dict | None]:
        p = subprocess.run([sys.executable, str(SCRIPT), *arguments], capture_output=True, text=True,
                           env={**self.env, **extra}, cwd=ROOT)
        files = sorted((self.folder / "res").glob("*.json"))
        return p.returncode, p.stdout, json.loads(files[-1].read_text(encoding="utf-8")) if files else None

    def test_trigger_counts_hits_at_the_tool_call(self) -> None:
        code, _, data = self.run_probe("trigger", "--skill", "resume")
        self.assertEqual(code, 0)
        self.assertEqual(data["skills"]["resume"]["result"], "2 of 2")
        self.assertEqual(data["program_version"], "9.9.9 (fake)")

    def test_trigger_wrong_skill_zero_hits(self) -> None:
        _, _, data = self.run_probe("trigger", "--skill", "resume", FAKE_WRONG="1")
        self.assertEqual(data["skills"]["resume"]["hits"], 0)

    def test_failed_skill_call_is_no_hit(self) -> None:
        _, _, data = self.run_probe("trigger", "--skill", "resume", FAKE_SKILL_ERROR="1")
        self.assertEqual(data["skills"]["resume"]["result"], "0 of 2")

    def test_turn_limit_without_skill_is_a_miss_and_not_an_abort(self) -> None:
        _, _, data = self.run_probe("trigger", "--skill", "resume", FAKE_TURNS_USED_UP="1")
        self.assertEqual(data["skills"]["resume"]["result"], "0 of 2")

    def test_estimate_starts_nothing(self) -> None:
        code, output, data = self.run_probe("trigger", "--estimate", FAKE_CRASH="1")
        self.assertEqual(code, 0)
        self.assertIn("37 sessions", output)
        self.assertIsNone(data)

    def test_near_miss_and_cost(self) -> None:
        # The fake answers everything unknown with handoff: right for one near miss, wrong for the other.
        code, _, data = self.run_probe("trigger", "--skill", "handoff", "--fail-under", "80")
        self.assertEqual({m["not"]: m["result"] for m in data["near_misses"]}, {"handoff": "failed", "retro": "passed"})
        self.assertEqual(data["cost_usd"], 0.08)
        self.assertEqual(code, 1)

    def test_fail_under(self) -> None:
        self.assertEqual(self.run_probe("trigger", "--skill", "resume", "--fail-under", "100")[0], 0)
        self.assertEqual(self.run_probe("trigger", "--skill", "resume", "--fail-under", "50", FAKE_WRONG="1")[0], 1)
        self.assertEqual(self.run_probe("trigger", "--skill", "resume", "--fail-under", "50", FAKE_CRASH="1")[0], 2)

    def test_plugin_not_loaded_is_not_run_and_never_zero_percent(self) -> None:
        _, _, data = self.run_probe("trigger", "--skill", "resume", FAKE_WITHOUT_PLUGIN="1")
        e = data["skills"]["resume"]
        self.assertEqual(e["result"], "not run")
        self.assertIn("not loaded", e["reason"])

    def test_other_copy_is_not_run(self) -> None:
        _, _, data = self.run_probe("trigger", "--skill", "resume", FAKE_OTHER_COPY="/somewhere/else")
        self.assertIn("copy", data["skills"]["resume"]["reason"])

    def test_crash_is_not_run(self) -> None:
        _, _, data = self.run_probe("trigger", "--skill", "handoff", FAKE_CRASH="1")
        self.assertEqual(data["skills"]["handoff"]["result"], "not run")

    def test_compare_with_four_results(self) -> None:
        code, output, data = self.run_probe("compare", "--base", "HEAD")
        self.assertEqual(code, 0, output)
        allowed = {"passed", "failed", "not applicable", "not run"}
        for row in data["tasks"].values():
            self.assertIn(row["base"]["result"], allowed)
            self.assertIn(row["new"]["result"], allowed)
        self.assertEqual(data["tasks"]["V1-state"]["new"]["result"], "passed")
        self.assertEqual(data["tasks"]["V3-who"]["new"]["result"], "failed")

    def test_compare_one_side_not_run_decides_nothing(self) -> None:
        _, _, data = self.run_probe("compare", "--base", "does-not-exist")
        for row in data["tasks"].values():
            self.assertEqual(row["base"]["result"], "not run")
            self.assertTrue(row["comparison"].startswith("no decision"))


class Tasks(unittest.TestCase):
    def test_set_of_tasks_is_frozen(self) -> None:
        sys.path.insert(0, str(ROOT / "tools"))
        import probe  # noqa: PLC0415
        stored = (ROOT / "evals" / "comparison" / "tasks.sha256").read_text(encoding="utf-8").split()[0]
        self.assertEqual(stored, probe.tasks_hash(), "tasks changed: `python3 tools/probe.py freeze`")

    def test_requests_do_not_name_the_skill(self) -> None:
        compare = json.loads((ROOT / "evals" / "comparison" / "tasks.json").read_text(encoding="utf-8"))
        pairs = [(a["expected"]["skill"], a["request"]) for a in compare["tasks"]]
        for name in ("triggers.json", "triggers.de.json"):
            trigger = json.loads((ROOT / "evals" / name).read_text(encoding="utf-8"))
            pairs += [(s, a) for s, items in trigger.items() if not s.startswith("_") for a in items]
            self.assertTrue(trigger["_near_misses"], name)
            for miss in trigger["_near_misses"]:
                for skill in (miss["not"], miss["instead"]):
                    self.assertIn(skill, trigger, name)
                    pairs.append((skill, miss["request"]))
        for skill, request in pairs:
            self.assertNotRegex(request.lower(), rf"\b{re.escape(skill)}\b|workflow:|übergabe", f"{skill}: {request}")

    def test_every_skill_the_model_can_call_has_two_to_three_requests(self) -> None:
        for name in ("triggers.json", "triggers.de.json"):
            trigger = json.loads((ROOT / "evals" / name).read_text(encoding="utf-8"))
            for file in (ROOT / "skills").glob("*/SKILL.md"):
                skill = file.parent.name
                human_only = "disable-model-invocation: true" in file.read_text(encoding="utf-8").split("\n---", 1)[0]
                if human_only:
                    self.assertNotIn(skill, trigger, name)
                else:
                    self.assertIn(len(trigger.get(skill, [])), (2, 3), f"{name}: {skill}")


class DependencyDaily(unittest.TestCase):
    def test_daily_is_loaded_along(self) -> None:
        # workflow depends on daily; without a second --plugin-dir Claude Code does not load it.
        sys.path.insert(0, str(ROOT / "tools"))
        import probe
        seen: list[list[str]] = []

        def fake_run(call, **_):
            seen.append(call)
            return subprocess.CompletedProcess(call, 0, stdout="", stderr="")

        old = probe.subprocess.run
        probe.subprocess.run = fake_run
        try:
            with tempfile.TemporaryDirectory() as folder:
                probe.session(["claude"], "request", ROOT, Path(folder), None)
        finally:
            probe.subprocess.run = old
        call = seen[0]
        folders = [call[i + 1] for i, a in enumerate(call) if a == "--plugin-dir"]
        self.assertEqual(folders, [str(ROOT), str(ROOT / "plugins" / "daily")])


if __name__ == "__main__":
    unittest.main()
