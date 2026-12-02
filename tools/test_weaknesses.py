"""Tests for skills/team-acceptance/scripts/weaknesses.py in throwaway repositories (WP-13)."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "team-acceptance" / "scripts" / "weaknesses.py"


class Weaknesses(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)
        self.git("init", "-q", "-b", "main")
        self.write("src/app.py", "def f():\n    return 1\n")
        self.write("tests/test_old.py", "def test_old():\n    assert True\n")
        self.write("package.json", json.dumps({"scripts": {"test": "vitest run"}}))
        self.commit("start")
        self.git("checkout", "-q", "-b", "work")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid", *args],
                              cwd=self.folder, check=True, capture_output=True, text=True).stdout

    def write(self, path: str, content: str) -> None:
        file = self.folder / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content, encoding="utf-8")

    def commit(self, text: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", text)

    def run_script(self, *args: str) -> tuple[int, dict]:
        p = subprocess.run([sys.executable, str(SCRIPT), "--base", "main", "--json", *args],
                           cwd=self.folder, capture_output=True, text=True)
        return p.returncode, json.loads(p.stdout)

    def test_clean_state(self) -> None:
        self.write("tests/test_new.py", "def test_new():\n    assert 1\n")
        self.commit("tests")
        self.write("src/app.py", "def f():\n    return 2\n")
        self.commit("code")
        code, e = self.run_script()
        self.assertEqual((code, e["result"]), (0, "no weakening"), e)

    def test_test_changed_after_test_commit(self) -> None:
        self.write("tests/test_new.py", "def test_new():\n    assert f() == 2\n")
        self.commit("tests")
        self.write("tests/test_new.py", "def test_new():\n    assert True\n")
        self.write("src/app.py", "x = 1\n")
        self.commit("code")
        code, e = self.run_script()
        self.assertEqual(code, 1)
        self.assertTrue(any("after the test author's commit" in f["what"] for f in e["findings"]), e)

    def test_existing_test_changed(self) -> None:
        self.write("tests/test_old.py", "def test_old():\n    pass\n")
        self.write("src/app.py", "x = 1\n")
        self.commit("everything")
        _, e = self.run_script()
        self.assertTrue(any(f["what"] == "existing test changed" for f in e["findings"]), e)

    def test_skip_marker_with_line(self) -> None:
        self.write("tests/test_new.py", "import pytest\n\n@pytest.mark.skip\ndef test_new():\n    assert 0\n")
        self.write("src/app.py", "x = 1\n")
        self.commit("everything")
        _, e = self.run_script()
        found = [f for f in e["findings"] if "marker" in f["what"]]
        self.assertEqual(found[0]["line"], 3, e)

    def test_check_configuration_and_test_script(self) -> None:
        self.write("pytest.ini", "[pytest]\naddopts = -k nothing\n")
        self.write("package.json", json.dumps({"scripts": {"test": "vitest run --passWithNoTests"}}))
        self.commit("config")
        _, e = self.run_script()
        what = " ".join(f["what"] for f in e["findings"])
        self.assertIn("check configuration changed", what)
        self.assertIn("scripts.test", what)

    def test_masked_ci_command(self) -> None:
        self.write(".github/workflows/ci.yml", "jobs:\n  t:\n    steps:\n      - run: pytest || true\n")
        self.commit("CI")
        _, e = self.run_script()
        found = [f for f in e["findings"] if "swallowed" in f["what"]]
        self.assertEqual(found[0]["line"], 4, e)

    def test_chained_check_command(self) -> None:
        for config in ({"check_command": "pytest -k fast"}, {"pruefbefehl": "pytest -k fast"}):
            self.write(".claude/workflow.json", json.dumps(config))
            self.commit("project")
            _, e = self.run_script()
            self.assertTrue(any("chained or narrowed" in f["what"] for f in e["findings"]), (config, e))

    def test_closing_keyword(self) -> None:
        self.write("src/app.py", "x = 1\n")
        self.commit("code")
        text = self.folder / "body.md"
        text.write_text("Builds the sign-in.\n\nCloses #12\nPart of #13\n", encoding="utf-8")
        _, e = self.run_script("--pr-body", str(text))
        found = [f for f in e["findings"] if "keyword" in f["what"]]
        self.assertEqual(len(found), 1, e)
        self.assertEqual(found[0]["line"], 3)

    def test_without_base_not_checked(self) -> None:
        p = subprocess.run([sys.executable, str(SCRIPT), "--base", "doesnotexist", "--json"],
                           cwd=self.folder, capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(json.loads(p.stdout)["result"], "not checked")


class Template(unittest.TestCase):
    def test_ci_template_triggers_no_finding_itself(self) -> None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("weaknesses", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        template = SCRIPT.parents[2] / "setup-project" / "templates" / "workflow-check.yml"
        for number, line in enumerate(template.read_text(encoding="utf-8").splitlines(), start=1):
            if line.lstrip().startswith("#"):
                continue
            for pattern, what in module.MASKED:
                self.assertIsNone(pattern.search(line), f"line {number}: {what}")


if __name__ == "__main__":
    unittest.main()
