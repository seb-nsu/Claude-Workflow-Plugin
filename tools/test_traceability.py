"""Tests for skills/graph/scripts/traceability.py in a small throwaway repository."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "graph" / "scripts" / "traceability.py"

FILES = {
    "docs/backlog.csv": "id;epic;story;status\nR1-01;A Core;Sign in;done\n"
                        "R1-02;A Core;Sign out;done\nR1-10;B Edge;Export;open\n",
    "tests/test_login.py": "def test_r1_01():\n    # R1-01\n    assert True\n",
    "src/login.py": "# R1-01: sign-in\n# R1-10 export follows\n",
    "docs/concept.md": "R1-02 is described in section 3. R1-100 does not exist.\n",
    "docs/spec/S01.md": "R1-10: export as CSV (specification, not a test).\n",
}


class Traceability(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.folder = Path(tempfile.mkdtemp())
        for name, content in FILES.items():
            path = cls.folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
        for command in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "R1-01: sign-in"]):
            subprocess.run(["git", *command], cwd=cls.folder, check=True, env=env)
        run = subprocess.run(
            [sys.executable, str(SCRIPT), "--backlog", "docs/backlog.csv"],
            cwd=cls.folder, capture_output=True, text=True, check=True,
        )
        cls.text = run.stdout

    def row(self, key: str) -> str:
        return next(z for z in self.text.splitlines() if z.startswith(f"| {key} |"))

    def test_counts_ids_and_tests(self) -> None:
        self.assertIn("3 IDs, 1 of them with a test, 2 with a place in the code", self.text)

    def test_sorts_places_by_kind(self) -> None:
        row = self.row("R1-01")
        self.assertIn("`tests/test_login.py`", row)
        self.assertIn("`src/login.py`", row)
        self.assertTrue(row.rstrip().endswith("| 1 |"))

    def test_done_without_test_and_code_is_a_gap(self) -> None:
        self.assertIn("named neither in tests nor in code (1):** R1-02", self.text)

    def test_longer_id_does_not_count_as_match_of_the_shorter(self) -> None:
        # R1-100 in the docs must cover neither R1-10 nor R1-01.
        self.assertNotIn("`docs/concept.md`", self.row("R1-10"))

    def test_specification_under_docs_spec_counts_as_docs(self) -> None:
        row = self.row("R1-10")
        self.assertIn("`docs/spec/S01.md`", row)
        self.assertIn("without a test that names the id (2):** r1-02, r1-10", self.text.lower())

    def test_backlog_itself_is_no_place_found(self) -> None:
        self.assertNotIn("docs/backlog.csv", self.text)

    def test_diagram_per_group(self) -> None:
        self.assertIn("A Core<br/>1 of 2 with test", self.text)
        self.assertIn("B Edge<br/>0 of 1 with test", self.text)


if __name__ == "__main__":
    unittest.main()
