"""Tests für skills/team-erkundung/scripts/preisspanne.py."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKRIPT = Path(__file__).resolve().parent.parent / "skills" / "team-erkundung" / "scripts" / "preisspanne.py"
sys.path.insert(0, str(SKRIPT.parent))
import preisspanne  # noqa: E402

# Vier gleiche Gruppen: die Kurven sind symmetrisch um 15.
SYMMETRISCH = [(5, 10, 20, 25), (8, 12, 18, 22), (6, 11, 19, 24), (9, 13, 17, 21)]


class Berechnung(unittest.TestCase):
    def test_symmetrische_antworten_treffen_die_mitte(self) -> None:
        e = preisspanne.berechnen(SYMMETRISCH)
        self.assertEqual(e["optimal"], 15)
        self.assertEqual(e["indifferenz"], 15)
        self.assertLess(e["untergrenze"], e["optimal"])
        self.assertGreater(e["obergrenze"], e["indifferenz"])
        self.assertAlmostEqual(e["untergrenze"] + e["obergrenze"], 30, places=1)

    def test_falsche_reihenfolge_und_luecken_zaehlen_nicht(self) -> None:
        roh = [("a", {"zu_billig": 5, "guenstig": 10, "teuer": 20, "zu_teuer": 30}),
               ("b", {"zu_billig": 30, "guenstig": 10, "teuer": 20, "zu_teuer": 5}),
               ("c", {"zu_billig": 5, "guenstig": "", "teuer": 20, "zu_teuer": 30}),
               ("d", {"zu_billig": "4,50", "guenstig": "9", "teuer": "15", "zu_teuer": "20"})]
        gueltig, verworfen = preisspanne.einordnen(roh)
        self.assertEqual(verworfen, ["b", "c"])
        self.assertEqual(gueltig[1], (4.5, 9.0, 15.0, 20.0))

    def test_geplanter_preis_wird_eingeordnet(self) -> None:
        e = preisspanne.berechnen(SYMMETRISCH)
        self.assertEqual(preisspanne.preis_einordnen(SYMMETRISCH, e, 15)["lage"], "in der Spanne")
        hoch = preisspanne.preis_einordnen(SYMMETRISCH, e, 24)
        self.assertEqual(hoch["lage"], "über der Spanne")
        self.assertEqual(hoch["anteil_zu_teuer"], 0.75)
        self.assertEqual(preisspanne.preis_einordnen(SYMMETRISCH, e, 4)["lage"], "unter der Spanne")


class Aufruf(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.ordner = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def aufruf(self, *argumente: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SKRIPT), *argumente], cwd=self.ordner, capture_output=True, text=True)

    def test_panelantworten_mit_hinweis_bei_wenigen(self) -> None:
        antworten = self.ordner / "antworten"
        antworten.mkdir()
        for i, werte in enumerate(SYMMETRISCH, start=1):
            preis = dict(zip(preisspanne.FELDER, werte))
            (antworten / f"K-00{i}.json").write_text(json.dumps({"id": f"K-00{i}", "preis": preis}), encoding="utf-8")
        (antworten / "K-009.json").write_text("kaputt", encoding="utf-8")
        lauf = self.aufruf("--antworten", "antworten", "--preis", "15")
        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertIn("| Optimaler Preis | 15.00 |", lauf.stdout)
        self.assertIn("weniger als 30", lauf.stdout)
        self.assertIn("K-009.json", lauf.stdout)
        self.assertIn("in der Spanne", lauf.stdout)

    def test_csv_mit_semikolon(self) -> None:
        zeilen = ["zu_billig;guenstig;teuer;zu_teuer"] + [";".join(str(w) for w in a) for a in SYMMETRISCH]
        (self.ordner / "umfrage.csv").write_text("\n".join(zeilen), encoding="utf-8")
        lauf = self.aufruf("--csv", "umfrage.csv", "--json")
        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertEqual(json.loads(lauf.stdout)["gueltig"], 4)

    def test_csv_ohne_spalten_und_ohne_gueltige_antwort(self) -> None:
        (self.ordner / "falsch.csv").write_text("a;b\n1;2\n", encoding="utf-8")
        self.assertNotEqual(self.aufruf("--csv", "falsch.csv").returncode, 0)
        (self.ordner / "leer").mkdir()
        self.assertEqual(self.aufruf("--antworten", "leer").returncode, 1)


if __name__ == "__main__":
    unittest.main()
