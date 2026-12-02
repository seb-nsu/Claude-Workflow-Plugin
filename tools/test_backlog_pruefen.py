"""Backlog-Check aus dem Paket liest das Backlog-Format des Workflow-Plugins."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
SKRIPT = WURZEL / "plugins" / "backlog-check" / "scripts" / "backlog_pruefen.py"


@unittest.skipIf(sys.version_info < (3, 11), "Backlog-Check braucht Python 3.11")
class BacklogPruefen(unittest.TestCase):
    def lauf(self, inhalt: str, *optionen: str) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as ordner:
            datei = Path(ordner) / "backlog.csv"
            datei.write_text(inhalt, encoding="utf-8")
            return subprocess.run([sys.executable, str(SKRIPT), str(datei), *optionen],
                                  capture_output=True, text=True)

    def test_workflow_format_wird_uebersetzt(self) -> None:
        inhalt = ("id;release;epic;story;akzeptanzkriterien;aufwand;prio;status;konzept\n"
                  "WP-1;R1;E;Als Nutzer will ich exportieren, damit ich teilen kann;;klein;hoch;offen;K1\n"
                  'WP-2;R1;E;Als Nutzer will ich suchen, damit ich finde;"Die Suche ist schnell";klein;hoch;offen;K1\n'
                  "WP-3;R1;E;Erledigt;;klein;hoch;erledigt;K1\n")
        lauf = self.lauf(inhalt, "--format", "json")
        self.assertIn(lauf.returncode, (0, 1), lauf.stderr)
        daten = json.loads(lauf.stdout)
        funde = {(f["item"], f["rule"]) for f in daten["findings"]}
        self.assertIn(("WP-1", "BC-01"), funde)   # Kriterien fehlen
        self.assertIn(("WP-2", "BC-02"), funde)   # „schnell“ ist nicht prüfbar
        self.assertNotIn("WP-3", {f["item"] for f in daten["findings"]})  # erledigt wird ausgelassen
        self.assertNotIn("BC-06", {f["rule"] for f in daten["findings"]})  # aufwand ist Text, keine Schätzung geraten

    def test_anderes_format_geht_unveraendert_durch(self) -> None:
        lauf = self.lauf("id;kind;title;acceptance_criteria\nS-1;story;Titel;\n", "--format", "json")
        self.assertIn(("S-1", "BC-01"), {(f["item"], f["rule"]) for f in json.loads(lauf.stdout)["findings"]})


if __name__ == "__main__":
    unittest.main()
