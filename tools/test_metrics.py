"""Tests for skills/retro/scripts/metrics.py in throwaway projects."""
from __future__ import annotations

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "retro" / "scripts" / "metrics.py"

NOTE_WITH_FINDINGS = """# Guardrails reviewer

| ID | Area | Subject | Priority | Category | Description | Evidence | Proposal |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GR-01 | Code | Sign-in | major | rule | … | src/a.py:3 | … |
| `GR-02` | Code | Sign-out | minor | lean | … | src/b.py:9 | … |
"""
NOTE_WITHOUT_FINDINGS = "# Reality checker\n\nNo findings.\n\n| ID | Finding |\n| --- | --- |\n"
NOTE_ATTEMPTS = "# Implementer\n\n- test_login – attempt 1 – red\n- test_login – attempt 2 – green\n"
NOTE_GERMAN = "| LP-01 | Code | x | kritisch | regel |\n- Anlauf 3\n"


class Metrics(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def create_run(self, path: str, notes: dict[str, str], sub: str = "notes") -> None:
        target = self.folder / path / sub
        target.mkdir(parents=True)
        (target / "00-shared-brief.md").write_text("| XX-01 | does not count |\n", encoding="utf-8")
        for name, text in notes.items():
            (target / f"{name}.md").write_text(text, encoding="utf-8")

    def call(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.folder, capture_output=True, text=True)

    def rows(self) -> list[dict]:
        with (self.folder / "docs" / "metrics.csv").open(encoding="utf-8") as f:
            return list(csv.DictReader(f, delimiter=";"))

    def test_collect_counts_findings_priority_and_attempts(self) -> None:
        self.create_run("docs/acceptance/2026-11-20-12", {"guardrails-reviewer": NOTE_WITH_FINDINGS,
                                                          "reality-checker": NOTE_WITHOUT_FINDINGS,
                                                          "implementer": NOTE_ATTEMPTS})
        run = self.call("collect", "docs/acceptance/2026-11-20-12", "--package", "WP3")
        self.assertEqual(run.returncode, 0, run.stderr)
        z = {r["role"]: r for r in self.rows()}
        self.assertEqual(set(z), {"guardrails-reviewer", "reality-checker", "implementer"})
        self.assertEqual((z["guardrails-reviewer"]["findings"], z["guardrails-reviewer"]["major"],
                          z["guardrails-reviewer"]["minor"]), ("2", "1", "1"))
        self.assertEqual(z["reality-checker"]["findings"], "0")
        self.assertEqual(z["implementer"]["attempts_max"], "2")
        self.assertEqual(z["implementer"]["phase"], "acceptance")
        self.assertEqual(z["implementer"]["date"], "2026-11-20")
        self.assertEqual(z["implementer"]["cost"], "not collected")

    def test_german_notes_from_version_1(self) -> None:
        self.create_run("docs/abnahme/2026-11-20", {"leitplanken-pruefer": NOTE_GERMAN}, sub="notizen")
        self.assertEqual(self.call("collect", "docs/abnahme/2026-11-20").returncode, 0)
        row = self.rows()[0]
        self.assertEqual((row["findings"], row["critical"], row["attempts_max"]), ("1", "1", "3"))

    def test_second_collect_replaces_the_run(self) -> None:
        self.create_run("docs/review/2026-11-21", {"code-reviewer": NOTE_WITH_FINDINGS})
        self.call("collect", "docs/review/2026-11-21")
        self.call("collect", "docs/review/2026-11-21", "--cost", "about $3")
        rows = self.rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["cost"], "about $3")

    def test_evaluate_proposes_roles_without_findings(self) -> None:
        for day in ("2026-11-20", "2026-11-21", "2026-11-22"):
            self.create_run(f"docs/acceptance/{day}-12", {"guardrails-reviewer": NOTE_WITH_FINDINGS,
                                                          "reality-checker": NOTE_WITHOUT_FINDINGS})
            self.call("collect", f"docs/acceptance/{day}-12", "--package", "WP3")
        run = self.call("evaluate", "--json")
        data = json.loads(run.stdout)
        self.assertEqual(data["runs"], 3)
        self.assertIn("check", data["roles"]["reality-checker"]["proposal"])
        self.assertEqual(data["roles"]["guardrails-reviewer"]["proposal"], "")
        self.assertEqual(data["packages"]["WP3"]["acceptance_rounds"], 3)
        self.assertEqual(data["packages"]["WP3"]["cost"], "not collected")

    def test_without_notes_and_without_data_exit_code(self) -> None:
        (self.folder / "docs" / "empty").mkdir(parents=True)
        self.assertEqual(self.call("collect", "docs/empty").returncode, 1)
        self.assertEqual(self.call("evaluate").returncode, 1)


if __name__ == "__main__":
    unittest.main()
