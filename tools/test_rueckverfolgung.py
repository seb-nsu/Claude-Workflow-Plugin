"""Tests für skills/graph/scripts/rueckverfolgung.py in einem kleinen Wegwerf-Repository."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKRIPT = Path(__file__).resolve().parent.parent / "skills" / "graph" / "scripts" / "rueckverfolgung.py"

DATEIEN = {
    "docs/backlog.csv": "id;epic;story;status\nR1-01;A Kern;Anmelden;erledigt\n"
                        "R1-02;A Kern;Abmelden;erledigt\nR1-10;B Rand;Export;offen\n",
    "tests/test_login.py": "def test_r1_01():\n    # R1-01\n    assert True\n",
    "src/login.py": "# R1-01: Anmeldung\n# R1-10 Export folgt\n",
    "docs/konzept.md": "R1-02 wird in Abschnitt 3 beschrieben. R1-100 gibt es nicht.\n",
    "docs/spec/S01.md": "R1-10: Export als CSV (Spezifikation, kein Test).\n",
}


class Rueckverfolgung(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ordner = Path(tempfile.mkdtemp())
        for name, inhalt in DATEIEN.items():
            pfad = cls.ordner / name
            pfad.parent.mkdir(parents=True, exist_ok=True)
            pfad.write_text(inhalt, encoding="utf-8")
        umgebung = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
                    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
        for befehl in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "R1-01: Anmeldung"]):
            subprocess.run(["git", *befehl], cwd=cls.ordner, check=True, env=umgebung)
        lauf = subprocess.run(
            [sys.executable, str(SKRIPT), "--backlog", "docs/backlog.csv"],
            cwd=cls.ordner, capture_output=True, text=True, check=True,
        )
        cls.text = lauf.stdout

    def zeile(self, kennung: str) -> str:
        return next(z for z in self.text.splitlines() if z.startswith(f"| {kennung} |"))

    def test_zaehlt_ids_und_tests(self) -> None:
        self.assertIn("3 IDs, davon 1 mit Test, 2 mit Fundstelle im Code", self.text)

    def test_ordnet_fundstellen_nach_art(self) -> None:
        zeile = self.zeile("R1-01")
        self.assertIn("`tests/test_login.py`", zeile)
        self.assertIn("`src/login.py`", zeile)
        self.assertTrue(zeile.rstrip().endswith("| 1 |"))

    def test_erledigt_ohne_test_und_code_ist_eine_luecke(self) -> None:
        self.assertIn("weder in Tests noch im Code genannt (1):** R1-02", self.text)

    def test_laengere_id_zaehlt_nicht_als_treffer_der_kuerzeren(self) -> None:
        # R1-100 in der Doku darf weder R1-10 noch R1-01 belegen.
        self.assertNotIn("`docs/konzept.md`", self.zeile("R1-10"))

    def test_spezifikation_unter_docs_spec_zaehlt_als_doku(self) -> None:
        zeile = self.zeile("R1-10")
        self.assertIn("`docs/spec/S01.md`", zeile)
        self.assertIn("ohne Test, der die ID nennt (2):** R1-02, R1-10".lower(), self.text.lower())

    def test_backlog_selbst_ist_keine_fundstelle(self) -> None:
        self.assertNotIn("docs/backlog.csv", self.text)

    def test_diagramm_je_gruppe(self) -> None:
        self.assertIn("A Kern<br/>1 von 2 mit Test", self.text)
        self.assertIn("B Rand<br/>0 von 1 mit Test", self.text)


if __name__ == "__main__":
    unittest.main()
