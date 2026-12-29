"""What the Daily and Workflow plugins share stays the same; what may differ stays different.

Only the parts that do the same job must be identical:
- `reconcile.py` of `resume` (reads the handoffs of both plugins),
- `rtk.mjs`, the logic of the commit hook (`commit-check.mjs`), `once.mjs`, the legacy map and
  the translator for Codex and Cursor (`adapter.mjs`).
The skills are deliberately different versions (in the Workflow plugin with roles) and are not
compared here. Instead the format is checked: what both `handoff` skills write,
`reconcile.py` must be able to read.

If both plugins are active, rtk and the check command before a commit run only once per call.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DAILY = ROOT / "plugins" / "daily"
NODE = shutil.which("node")

SAME = [
    "hooks/rtk.mjs",
    "hooks/once.mjs",
    "hooks/commit-check.mjs",
    "hooks/legacy.mjs",
    "hooks/legacy-de.json",
    "hooks/adapter.mjs",
    "skills/resume/scripts/reconcile.py",
]


class SameFiles(unittest.TestCase):
    def test_shared_parts_are_the_same(self) -> None:
        for part in SAME:
            with self.subTest(part=part):
                workflow = (ROOT / part).read_bytes()
                daily = (DAILY / part).read_bytes()
                self.assertEqual(workflow, daily, f"{part} differs between Workflow and Daily. "
                                 "Take the change over into both files.")

    def test_both_attach_rtk_to_bash_and_commit_check_to_powershell_too(self) -> None:
        for root, commit_hook in ((ROOT, "commands.mjs"), (DAILY, "pre-commit.mjs")):
            data = json.loads((root / "hooks" / "hooks.json").read_text(encoding="utf-8"))
            tools = {script: [t for e in data["hooks"]["PreToolUse"] for t in e["matcher"].split("|")
                              if any(script in h["command"] for h in e["hooks"])] for script in ("rtk.mjs", commit_hook)}
            self.assertEqual(tools["rtk.mjs"], ["Bash"], root)
            self.assertEqual(tools[commit_hook], ["Bash", "PowerShell"], root)
            self.assertIn("commit-check.mjs", (root / "hooks" / commit_hook).read_text(encoding="utf-8"))

    def test_skills_stay_different_versions(self) -> None:
        # No aligning: the version in the Workflow plugin works with roles and is longer.
        for name in ("resume", "handoff", "small-change", "debugging"):
            workflow = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            daily = (DAILY / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertNotEqual(workflow, daily, name)


def git(folder: Path, *arguments: str) -> str:
    return subprocess.run(["git", *arguments], cwd=folder, capture_output=True, text=True, check=True).stdout.strip()


def fill_in(template: str, values: dict[str, str]) -> str:
    text = template
    for placeholder, value in values.items():
        text = text.replace(f"<{placeholder}>", value)
    text = re.sub(r"<([^<>|]+?)\s*\|[^<>]*>", lambda m: m.group(1).strip(), text)  # first choice
    return re.sub(r"<[^<>]+>", "Text", text)


@unittest.skipUnless(shutil.which("git"), "git missing")
class HandoffFormat(unittest.TestCase):
    """The template of every handoff skill, filled in, is read by reconcile.py without complaint."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.project = Path(self.tmp.name)
        git(self.project, "init", "-q", "-b", "main")
        git(self.project, "config", "user.email", "test@example.invalid")
        git(self.project, "config", "user.name", "Test")
        (self.project / "README.md").write_text("x\n", encoding="utf-8")
        (self.project / ".gitignore").write_text("docs/handoff/\n", encoding="utf-8")
        git(self.project, "add", ".")
        git(self.project, "commit", "-q", "-m", "start")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def check(self, skill: Path, script: Path) -> None:
        blocks = re.findall(r"```markdown\n(.*?)```", skill.read_text(encoding="utf-8"), re.S)
        self.assertGreaterEqual(len(blocks), 2, f"{skill}: template and CURRENT.md missing")
        values = {"commit": git(self.project, "rev-parse", "--short", "HEAD"), "branch": "main",
                  "YYYY-MM-DD": "2026-12-02", "short-name": "probe", "path": "README.md", "command": "true",
                  "ID": "R1-01"}
        folder = self.project / "docs" / "handoff"
        folder.mkdir(parents=True)
        (folder / "2026-12-02-probe.md").write_text(fill_in(blocks[0], values), encoding="utf-8")
        current = next(b for b in blocks[1:] if "Current state" in b)
        (folder / "CURRENT.md").write_text(fill_in(current, values), encoding="utf-8")
        # An older file that would sort later by name: CURRENT.md must decide.
        (folder / "2026-12-01-zzz.md").write_text("# old\n", encoding="utf-8")

        run = subprocess.run([sys.executable, str(script), "--json"], cwd=self.project,
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr + run.stdout)
        result = json.loads(run.stdout)
        self.assertTrue(result["handoff"].endswith("2026-12-02-probe.md"), result)
        self.assertEqual(result["state"], values["commit"])
        self.assertEqual(result["branch"], "main")
        self.assertEqual(result["check_command"], "`true` → green")
        self.assertEqual(result["evidence"], "clean state")
        self.assertTrue(result["next_step"])
        self.assertEqual(result["differences"], [], result)
        self.assertEqual(result["notes"], [], result)

    def test_workflow_handoff(self) -> None:
        self.check(ROOT / "skills" / "handoff" / "SKILL.md", ROOT / "skills" / "resume" / "scripts" / "reconcile.py")

    def test_daily_handoff(self) -> None:
        self.check(DAILY / "skills" / "handoff" / "SKILL.md", DAILY / "skills" / "resume" / "scripts" / "reconcile.py")

    def test_crosswise(self) -> None:
        # Whoever switches between the plugins reads the handoff of the other side.
        self.check(DAILY / "skills" / "handoff" / "SKILL.md", ROOT / "skills" / "resume" / "scripts" / "reconcile.py")

    def test_note_names_own_plugin(self) -> None:
        for root, name in ((ROOT, "workflow"), (DAILY, "daily")):
            run = subprocess.run([sys.executable, str(root / "skills" / "resume" / "scripts" / "reconcile.py")],
                                 cwd=self.project, capture_output=True, text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn(f"/{name}:handoff", run.stdout)


@unittest.skipUnless(NODE and shutil.which("git"), "node or git missing")
class OncePerCall(unittest.TestCase):
    """Both plugins active: the check command before the commit runs once, not twice."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.project = Path(self.tmp.name)
        git(self.project, "init", "-q")
        (self.project / ".claude").mkdir()
        counter = self.project / "counter.txt"
        command = f'"{sys.executable}" -c "open(r\'{counter}\', \'a\').write(\'1\')"'
        (self.project / ".claude" / "workflow.json").write_text(json.dumps({"pre_commit": command}), encoding="utf-8")
        self.counter = counter
        self.id = uuid.uuid4().hex

    def tearDown(self) -> None:
        self.tmp.cleanup()
        for mark in (Path(tempfile.gettempdir()) / "claude-hooks-once").glob(f"*{self.id}*"):
            mark.unlink()

    def hook(self, root: Path, script: str, tool_use_id: str | None) -> subprocess.CompletedProcess:
        data = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(self.project),
                "session_id": "s1", "tool_input": {"command": "git commit -m test"}}
        if tool_use_id:
            data["tool_use_id"] = tool_use_id
        return subprocess.run([NODE, str(root / "hooks" / script)], input=json.dumps(data), capture_output=True,
                              text=True, env={"PATH": "", "CLAUDE_PLUGIN_ROOT": str(root),
                                              "CLAUDE_PROJECT_DIR": str(self.project)})

    def runs(self) -> int:
        return len(self.counter.read_text()) if self.counter.exists() else 0

    def test_same_call_once(self) -> None:
        call = f"toolu_test_{self.id}"
        self.hook(DAILY, "pre-commit.mjs", call)
        self.hook(ROOT, "commands.mjs", call)
        self.assertEqual(self.runs(), 1)

    def test_new_call_again(self) -> None:
        self.hook(DAILY, "pre-commit.mjs", f"toolu_a_{self.id}")
        self.hook(ROOT, "commands.mjs", f"toolu_b_{self.id}")
        self.assertEqual(self.runs(), 2)

    def test_without_id_as_before(self) -> None:
        self.hook(DAILY, "pre-commit.mjs", None)
        self.hook(ROOT, "commands.mjs", None)
        self.assertEqual(self.runs(), 2)


if __name__ == "__main__":
    unittest.main()
