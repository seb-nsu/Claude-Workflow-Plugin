"""Tests for scripts/check_setup.py with a fake claude and a home folder of its own."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "check_setup.py"
NAME = "daily@seb-nsu"


@unittest.skipIf(os.name == "nt", "the fake claude is a shell script")
@unittest.skipUnless(shutil.which("node"), "node is not installed")
class Setup(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve()
        self.home, self.project, self.bin = (self.folder / n for n in ("home", "project", "bin"))
        for folder in (self.home / "plugins", self.project / ".claude", self.bin):
            folder.mkdir(parents=True)
        self.git(self.project, "init", "-q")
        # Catalogue with a remote, as after /plugin marketplace add
        self.remote, self.catalogue = self.folder / "remote", self.folder / "catalogue"
        self.remote.mkdir()
        self.git(self.remote, "init", "-q", "-b", "main")
        self.set_version("1.0.0")
        self.git(self.folder, "clone", "-q", str(self.remote), str(self.catalogue))
        self.write(self.home / "plugins" / "known_marketplaces.json", {
            "seb-nsu": {"source": {"source": "github"}, "installLocation": str(self.catalogue)}})
        self.write(self.home / "plugins" / "installed_plugins.json", {"version": 2, "plugins": {
            NAME: [{"scope": "user", "version": "1.0.0", "entryDeclarations": {"relativeSource": "./plugins/daily"}}]}})
        self.plugins([{"id": NAME, "version": "1.0.0", "scope": "user", "enabled": True}])

    def git(self, folder: Path, *arguments: str) -> None:
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                        *arguments], cwd=folder, check=True, capture_output=True)

    def write(self, file: Path, content: object) -> None:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(content), encoding="utf-8")

    def set_version(self, version: str) -> None:
        self.write(self.remote / "plugins" / "daily" / ".claude-plugin" / "plugin.json", {"name": "daily", "version": version})
        self.git(self.remote, "add", "-A")
        self.git(self.remote, "commit", "-q", "-m", version)

    def plugins(self, entries: list) -> None:
        self.write(self.folder / "list.json", entries)
        claude = self.bin / "claude"
        claude.write_text(f'#!/bin/sh\necho "$@" >> "{self.folder}/calls"\n[ "$2" = list ] && cat "{self.folder}/list.json"\nexit 0\n',
                          encoding="utf-8")
        claude.chmod(0o755)

    def environment(self, **more: str) -> dict[str, str]:
        return {"PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}", "HOME": str(self.folder),
                "CLAUDE_CONFIG_DIR": str(self.home), "PYTHONIOENCODING": "utf-8", **more}

    def check(self, *arguments: str, **more: str) -> tuple[int, str]:
        done = subprocess.run([sys.executable, str(SCRIPT), *arguments], cwd=self.project, capture_output=True, text=True,
                              encoding="utf-8", env=self.environment(**more), stdin=subprocess.DEVNULL, timeout=60)
        return done.returncode, done.stdout + done.stderr

    def test_all_fine(self) -> None:
        code, text = self.check()
        self.assertEqual(code, 0, text)
        self.assertIn(f"{NAME} 1.0.0 matches the catalogue", text)
        for script in ("check-rules", "repeated-error", "bypassed-checks", "pre-commit", "rtk", "claude-md"):
            self.assertIn(f"✓ {script}.mjs", text)

    def test_hooks_off_twice_or_plugin_off(self) -> None:
        self.write(self.project / ".claude" / "settings.json", {
            "disableAllHooks": True, "hooks": {"PreToolUse": [{"hooks": [{"command": "~/.claude/hooks/rtk-rewrite.sh"}]}]}})
        self.plugins([{"id": NAME, "version": "1.0.0", "scope": "user", "enabled": False}])
        code, text = self.check()
        self.assertEqual(code, 1)
        for piece in ("disableAllHooks", "its own rtk hook", "No plugin named"):
            self.assertIn(piece, text)

    def test_two_daily(self) -> None:
        self.plugins([{"id": i, "version": "1.0.0", "scope": "user", "enabled": True} for i in (NAME, "daily@other")])
        code, text = self.check()
        self.assertEqual(code, 1)
        self.assertIn("Two plugins are named", text)

    def test_outdated_and_repair_only_after_a_question(self) -> None:
        self.set_version("1.1.0")
        text = self.check("--repair")[1]
        self.assertIn("Catalogue seb-nsu is outdated", text)
        self.assertIn("nothing changed", text)
        self.assertNotIn("update", (self.folder / "calls").read_text(encoding="utf-8"))

        self.assertNotIn("update", self.in_terminal("n\nn\n"))
        calls = self.in_terminal("y\nn\n")
        self.assertIn("plugin marketplace update seb-nsu", calls)
        self.assertNotIn("plugin update", calls)

    def in_terminal(self, answers: str) -> str:
        import pty
        (self.folder / "calls").unlink(missing_ok=True)
        main_end, side_end = pty.openpty()
        try:
            os.write(main_end, answers.encode())
            subprocess.run([sys.executable, str(SCRIPT), "--repair"], cwd=self.project, stdin=side_end,
                           capture_output=True, env=self.environment(), timeout=60)
        finally:
            os.close(main_end)
            os.close(side_end)
        return (self.folder / "calls").read_text(encoding="utf-8")

    def test_plugin_behind_the_catalogue(self) -> None:
        self.set_version("1.1.0")
        self.git(self.catalogue, "pull", "-q")
        code, text = self.check()
        self.assertEqual(code, 1)
        self.assertIn("the catalogue has 1.1.0", text)

    def test_keys_never_with_value(self) -> None:
        self.write(self.project / ".claude" / "workflow.json",
                       {"required_keys": ["PRESENT_KEY", "FROM_SETTINGS", "MISSING_KEY", "secret-VALUE3"]})
        self.write(self.home / "settings.json", {"env": {"FROM_SETTINGS": "secret-VALUE2"}})
        code, text = self.check(PRESENT_KEY="secret-VALUE1")
        self.assertEqual(code, 1)
        for piece in ("PRESENT_KEY present", "FROM_SETTINGS present", "MISSING_KEY is missing", "Entry 4"):
            self.assertIn(piece, text)
        self.assertNotIn("secret", text)

    def test_german_name_of_the_list(self) -> None:
        self.write(self.project / ".claude" / "workflow.json", {"schluessel": ["MISSING_KEY"]})
        self.assertIn("MISSING_KEY is missing", self.check()[1])


if __name__ == "__main__":
    unittest.main()
