"""Release check: a change to a shipped file needs a higher version (tools/version.py --check)."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import version  # noqa: E402

MANIFESTS = (".claude-plugin/plugin.json", "plugin.json", ".cursor-plugin/plugin.json",
             "plugins/daily/.claude-plugin/plugin.json")


class Shipped(unittest.TestCase):
    def test_shipped_and_not_shipped(self) -> None:
        for path in ("skills/retro/SKILL.md", "agents/sre.md", "hooks/guard.mjs", "plugins/daily/skills/resume/SKILL.md",
                     ".mcp.json", "plugin.json", ".claude-plugin/marketplace.json", "role-reference/sre.md",
                     "plugins/spuernase/source/README.md", "tools/ports.py", "evals/feedback.md", "new-folder/x"):
            self.assertTrue(version.shipped(path), path)
        for path in ("README.md", "README.de.md", "docs/backlog.csv", ".github/workflows/check.yml", "CHANGELOG.md",
                     "tools/version.py", "evals/triggers.json", "plugins/daily/tests/test_hooks.py", "sources/x.md"):
            self.assertFalse(version.shipped(path), path)

    def test_exceptions_exist(self) -> None:
        for path in version.SHIPPED_ANYWAY:
            self.assertTrue((ROOT / path).exists(), path)


class Check(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.repo = Path(self._tmp.name)
        self.write("tools/version.py", (ROOT / "tools" / "version.py").read_text(encoding="utf-8"))
        self.write("skills/x/SKILL.md", "old")
        self.write("README.md", "old")
        self.write("CHANGELOG.md", "# Changelog\n\n## 1.0.0\n")
        self.set_version("1.0.0")
        self.git("init", "-q", "-b", "main")
        self.commit()
        self.git("checkout", "-q", "-b", "work")

    def write(self, path: str, text: str) -> None:
        (self.repo / path).parent.mkdir(parents=True, exist_ok=True)
        (self.repo / path).write_text(text, encoding="utf-8")

    def set_version(self, new: str) -> None:
        for path in MANIFESTS:
            self.write(path, json.dumps({"version": new}))

    def git(self, *arguments: str) -> None:
        subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@example.invalid", *arguments],
                       cwd=self.repo, check=True, capture_output=True)

    def commit(self) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")

    def check(self, base: str = "main") -> tuple[int, str]:
        run = subprocess.run([sys.executable, "tools/version.py", "--check", "--base", base], cwd=self.repo,
                             capture_output=True, text=True)
        return run.returncode, run.stdout + run.stderr

    def test_shipped_change_without_new_version_fails(self) -> None:
        self.write("skills/x/SKILL.md", "new")
        code, output = self.check()  # not committed yet
        self.assertEqual(code, 1)
        self.assertIn("skills/x/SKILL.md", output)
        self.commit()
        self.assertEqual(self.check()[0], 1)

    def test_deleted_shipped_file_counts(self) -> None:
        (self.repo / "skills/x/SKILL.md").unlink()
        self.commit()
        self.assertEqual(self.check()[0], 1)

    def test_other_change_needs_no_version(self) -> None:
        self.write("README.md", "new")
        self.commit()
        self.assertEqual(self.check(), (0, "Version 1.0.0 (base: 1.0.0), 0 shipped files changed. Fine.\n"))

    def test_new_version_needs_a_changelog_section(self) -> None:
        self.write("skills/x/SKILL.md", "new")
        self.set_version("1.10.0")
        code, output = self.check()
        self.assertEqual(code, 1)
        self.assertIn("## 1.10.0", output)
        self.write("CHANGELOG.md", "## 1.10.0\n\n## 1.0.0\n")
        self.assertEqual(self.check()[0], 0)

    def test_number_used_up_on_the_base_meanwhile(self) -> None:
        self.write("skills/x/SKILL.md", "new")
        self.set_version("1.1.0")
        self.write("CHANGELOG.md", "## 1.1.0\n")
        self.commit()
        self.assertEqual(self.check()[0], 0)
        self.git("checkout", "-q", "main")
        self.set_version("1.1.0")
        self.commit()
        self.git("checkout", "-q", "work")
        self.assertEqual(self.check()[0], 1)

    def test_lower_version_and_different_manifests_fail(self) -> None:
        self.set_version("0.9.0")
        self.assertIn("falls", self.check()[1])
        self.set_version("1.0.0")
        self.write("plugins/daily/.claude-plugin/plugin.json", json.dumps({"version": "1.0.1"}))
        self.assertIn("plugins/daily", self.check()[1])

    def test_unknown_base_is_not_checked(self) -> None:
        code, output = self.check("does-not-exist")
        self.assertEqual(code, 2)
        self.assertIn("Not checked", output)


if __name__ == "__main__":
    unittest.main()
