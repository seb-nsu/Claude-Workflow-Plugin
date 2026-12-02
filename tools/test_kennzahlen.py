"""Tests für skills/nachziehen/scripts/kennzahlen.py in Wegwerf-Projekten."""
from __future__ import annotations

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKRIPT = Path(__file__).resolve().parent.parent / "skills" / "nachziehen" / "scripts" / "kennzahlen.py"

NOTIZ_MIT_FUNDEN = """# Leitplanken-Prüfer

| ID | Bereich | Gegenstand | Priorität | Kategorie | Beschreibung | Beleg | Vorschlag |
| --- | --- | --- | --- | --- | --- | --- | --- |
| LP-01 | Code | Anmeldung | wichtig | regel | … | src/a.py:3 | … |
| `LP-02` | Code | Abmeldung | kosmetisch | schlank | … | src/b.py:9 | … |
"""
NOTIZ_OHNE_FUNDE = "# Reality Checker\n\nKeine Funde.\n\n| ID | Fund |\n| --- | --- |\n"
NOTIZ_ANLAEUFE = "# Umsetzer\n\n- test_login – Anlauf 1 – rot\n- test_login – Anlauf 2 – grün\n"


class Kennzahlen(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.ordner = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def lauf_anlegen(self, pfad: str, notizen: dict[str, str]) -> None:
        ziel = self.ordner / pfad / "notizen"
        ziel.mkdir(parents=True)
        (ziel / "00-gemeinsamer-auftrag.md").write_text("| XX-01 | zählt nicht |\n", encoding="utf-8")
        for name, text in notizen.items():
            (ziel / f"{name}.md").write_text(text, encoding="utf-8")

    def aufruf(self, *argumente: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SKRIPT), *argumente], cwd=self.ordner, capture_output=True, text=True)

    def zeilen(self) -> list[dict]:
        with (self.ordner / "docs" / "kennzahlen.csv").open(encoding="utf-8") as f:
            return list(csv.DictReader(f, delimiter=";"))

    def test_erheben_zaehlt_funde_prioritaet_und_anlaeufe(self) -> None:
        self.lauf_anlegen("docs/abnahme/2026-11-20-12", {"leitplanken-pruefer": NOTIZ_MIT_FUNDEN,
                                                        "reality-checker": NOTIZ_OHNE_FUNDE, "umsetzer": NOTIZ_ANLAEUFE})
        lauf = self.aufruf("erheben", "docs/abnahme/2026-11-20-12", "--paket", "AP3")
        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        z = {r["rolle"]: r for r in self.zeilen()}
        self.assertEqual(set(z), {"leitplanken-pruefer", "reality-checker", "umsetzer"})
        self.assertEqual((z["leitplanken-pruefer"]["funde"], z["leitplanken-pruefer"]["wichtig"],
                          z["leitplanken-pruefer"]["kosmetisch"]), ("2", "1", "1"))
        self.assertEqual(z["reality-checker"]["funde"], "0")
        self.assertEqual(z["umsetzer"]["anlaeufe_max"], "2")
        self.assertEqual(z["umsetzer"]["phase"], "abnahme")
        self.assertEqual(z["umsetzer"]["datum"], "2026-11-20")
        self.assertEqual(z["umsetzer"]["kosten"], "nicht erhoben")

    def test_zweites_erheben_ersetzt_den_lauf(self) -> None:
        self.lauf_anlegen("docs/review/2026-11-21", {"code-reviewer": NOTIZ_MIT_FUNDEN})
        self.aufruf("erheben", "docs/review/2026-11-21")
        self.aufruf("erheben", "docs/review/2026-11-21", "--kosten", "etwa 3 $")
        zeilen = self.zeilen()
        self.assertEqual(len(zeilen), 1)
        self.assertEqual(zeilen[0]["kosten"], "etwa 3 $")

    def test_auswerten_schlaegt_rollen_ohne_funde_vor(self) -> None:
        for tag in ("2026-11-20", "2026-11-21", "2026-11-22"):
            self.lauf_anlegen(f"docs/abnahme/{tag}-12", {"leitplanken-pruefer": NOTIZ_MIT_FUNDEN,
                                                        "reality-checker": NOTIZ_OHNE_FUNDE})
            self.aufruf("erheben", f"docs/abnahme/{tag}-12", "--paket", "AP3")
        lauf = self.aufruf("auswerten", "--json")
        daten = json.loads(lauf.stdout)
        self.assertEqual(daten["laeufe"], 3)
        self.assertIn("prüfen", daten["rollen"]["reality-checker"]["vorschlag"])
        self.assertEqual(daten["rollen"]["leitplanken-pruefer"]["vorschlag"], "")
        self.assertEqual(daten["pakete"]["AP3"]["abnahme_runden"], 3)
        self.assertEqual(daten["pakete"]["AP3"]["kosten"], "nicht erhoben")

    def test_ohne_notizen_und_ohne_daten_fehlercode(self) -> None:
        (self.ordner / "docs" / "leer").mkdir(parents=True)
        self.assertEqual(self.aufruf("erheben", "docs/leer").returncode, 1)
        self.assertEqual(self.aufruf("auswerten").returncode, 1)


if __name__ == "__main__":
    unittest.main()
