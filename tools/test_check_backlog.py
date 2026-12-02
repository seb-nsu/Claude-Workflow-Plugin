"""Backlog-Check from the package reads the backlog format of the workflow plugin."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "plugins" / "backlog-check" / "scripts" / "check_backlog.py"


@unittest.skipIf(sys.version_info < (3, 11), "Backlog-Check needs Python 3.11")
class CheckBacklog(unittest.TestCase):
    def run_script(self, content: str, *options: str) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "backlog.csv"
            path.write_text(content, encoding="utf-8")
            return subprocess.run([sys.executable, str(SCRIPT), str(path), *options],
                                  capture_output=True, text=True)

    def findings(self, content: str) -> list[dict]:
        run = self.run_script(content, "--format", "json")
        self.assertIn(run.returncode, (0, 1), run.stderr)
        return json.loads(run.stdout)["findings"]

    def test_workflow_format_is_translated(self) -> None:
        content = ("id;release;epic;story;acceptance_criteria;effort;prio;status;concept\n"
                   "WP-1;R1;E;As a user I want to export so that I can share;;small;high;open;C1\n"
                   'WP-2;R1;E;As a user I want to search so that I find things;"The search is fast";small;high;open;C1\n'
                   "WP-3;R1;E;Done;;small;high;done;C1\n")
        found = self.findings(content)
        pairs = {(f["item"], f["rule"]) for f in found}
        self.assertIn(("WP-1", "BC-01"), pairs)   # criteria missing
        self.assertIn(("WP-2", "BC-02"), pairs)   # "fast" is not checkable
        self.assertNotIn("WP-3", {f["item"] for f in found})  # done is skipped
        self.assertNotIn("BC-06", {f["rule"] for f in found})  # effort is text, no estimate guessed

    def test_german_format_of_version_1_is_translated(self) -> None:
        content = ("id;release;epic;story;akzeptanzkriterien;aufwand;prio;status;konzept\n"
                   "WP-1;R1;E;Als Nutzer will ich exportieren, damit ich teilen kann;;klein;hoch;offen;K1\n"
                   "WP-3;R1;E;Erledigt;;klein;hoch;erledigt;K1\n")
        found = self.findings(content)
        self.assertIn(("WP-1", "BC-01"), {(f["item"], f["rule"]) for f in found})
        self.assertNotIn("WP-3", {f["item"] for f in found})

    def test_other_format_passes_unchanged(self) -> None:
        run = self.run_script("id;kind;title;acceptance_criteria\nS-1;story;Title;\n", "--format", "json")
        self.assertIn(("S-1", "BC-01"), {(f["item"], f["rule"]) for f in json.loads(run.stdout)["findings"]})


if __name__ == "__main__":
    unittest.main()
