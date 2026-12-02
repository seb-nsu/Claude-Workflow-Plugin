"""Tests für skills/team-erkundung/scripts/kaeuferpanel.py in Wegwerf-Ordnern."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
SKRIPT = WURZEL / "skills" / "team-erkundung" / "scripts" / "kaeuferpanel.py"
VORLAGEN = WURZEL / "skills" / "team-erkundung" / "vorlagen"
PANEL = "docs/erkundung/2026-11-26/panel"


def antwort(kid: str, kauft: bool, grund: str = "preis", preis=(5, 10, 20, 30)) -> dict:
    return {"id": kid, "kauft": kauft, "kaeufe_erster_monat": 1 if kauft else 0,
            "grund": "nutzen" if kauft else grund, "in_eigenen_worten": f"Satz von {kid}",
            "haupteinwand": "Abo", "was_wuerde_umstimmen": "billiger",
            "preis": dict(zip(("zu_billig", "guenstig", "teuer", "zu_teuer"), preis))}


class Kaeuferpanel(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.ordner = Path(self._tmp.name)
        shutil.copy(VORLAGEN / "kunde.beispiel.json", self.ordner / "kunde.json")
        shutil.copy(VORLAGEN / "angebot.beispiel.md", self.ordner / "angebot.md")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def aufruf(self, *argumente: str, eingabe: str | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SKRIPT), *argumente], cwd=self.ordner, input=eingabe,
                              capture_output=True, text=True)

    def anlegen(self, anzahl: int = 10, seed: int = 7, ordner: str = PANEL) -> dict:
        lauf = self.aufruf("anlegen", "--ordner", ordner, "--kunde", "kunde.json", "--angebot", "angebot.md",
                           "--anzahl", str(anzahl), "--seed", str(seed))
        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        return json.loads((self.ordner / ordner / "karten.json").read_text(encoding="utf-8"))

    def schreiben(self, daten: dict) -> None:
        ziel = self.ordner / PANEL / "antworten"
        ziel.mkdir(parents=True, exist_ok=True)
        (ziel / f"{daten['id']}.json").write_text(json.dumps(daten), encoding="utf-8")

    def test_gleicher_seed_gleiche_karten_und_anteile_nach_profil(self) -> None:
        erste = self.anlegen(anzahl=10, seed=7)
        zweite = self.anlegen(anzahl=10, seed=7, ordner="andere")
        self.assertEqual(erste["karten"], zweite["karten"])
        segmente = [k["segment"] for k in erste["karten"]]
        self.assertEqual((segmente.count("Ein-Personen-Betrieb"), segmente.count("Kleiner Betrieb mit Büro"),
                          segmente.count("Übernahme vom Vater")), (5, 3, 2))
        self.assertNotEqual(erste["karten"], self.anlegen(anzahl=10, seed=8, ordner="dritte")["karten"])

    def test_vorhandenes_panel_wird_nicht_ueberschrieben(self) -> None:
        self.anlegen()
        lauf = self.aufruf("anlegen", "--ordner", PANEL, "--kunde", "kunde.json", "--angebot", "angebot.md")
        self.assertEqual(lauf.returncode, 1)
        self.assertIn("gibt es schon", lauf.stderr)

    def test_falsche_anteile_werden_abgelehnt(self) -> None:
        kunde = json.loads((self.ordner / "kunde.json").read_text(encoding="utf-8"))
        kunde["segmente"][0]["anteil"] = 0.9
        (self.ordner / "kunde.json").write_text(json.dumps(kunde), encoding="utf-8")
        lauf = self.aufruf("anlegen", "--ordner", PANEL, "--kunde", "kunde.json", "--angebot", "angebot.md")
        self.assertEqual(lauf.returncode, 1)
        self.assertIn("ergeben nicht 1", lauf.stderr)

    def test_auftraege_nur_fuer_fehlende_antworten_in_wellen(self) -> None:
        self.anlegen(anzahl=12)
        self.schreiben(antwort("K-001", True))
        lauf = self.aufruf("auftraege", "--ordner", PANEL)
        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertIn("Welle 2:", lauf.stdout)
        self.assertNotIn("K-001", lauf.stdout)
        auftrag = (self.ordner / PANEL / "auftraege" / "K-002.md").read_text(encoding="utf-8")
        self.assertIn("19 Euro im Monat", auftrag)
        self.assertIn(f"{PANEL}/antworten/K-002.json", auftrag)
        self.assertIn("Sei nicht gefällig", auftrag)

    def test_pruefen_meldet_fehlende_und_ungueltige(self) -> None:
        self.anlegen(anzahl=3)
        self.schreiben(antwort("K-001", True))
        falsch = antwort("K-002", False, preis=(30, 10, 20, 5))
        self.schreiben(falsch)
        lauf = self.aufruf("pruefen", "--ordner", PANEL)
        self.assertEqual(lauf.returncode, 1)
        self.assertIn("K-002: preis: es muss", lauf.stdout)
        self.assertIn("K-003: fehlt", lauf.stdout)

    def test_speichern_nimmt_json_aus_einer_antwort_und_lehnt_falsches_ab(self) -> None:
        self.anlegen(anzahl=3)
        gut = "Hier meine Antwort:\n```json\n" + json.dumps(antwort("K-002", False)) + "\n```"
        self.assertEqual(self.aufruf("speichern", "--ordner", PANEL, "K-002", eingabe=gut).returncode, 0)
        self.assertTrue((self.ordner / PANEL / "antworten" / "K-002.json").exists())
        falsch = json.dumps(antwort("K-001", False))  # falsche ID für K-003
        lauf = self.aufruf("speichern", "--ordner", PANEL, "K-003", eingabe=falsch)
        self.assertEqual(lauf.returncode, 1)
        self.assertFalse((self.ordner / PANEL / "antworten" / "K-003.json").exists())

    def test_auszaehlen_quote_gruppen_gruende_und_ausfaelle(self) -> None:
        self.anlegen(anzahl=5)
        self.schreiben(antwort("K-001", True))
        self.schreiben(antwort("K-002", False, "preis"))
        self.schreiben(antwort("K-003", False, "preis"))
        self.schreiben(antwort("K-004", False, "vertrauen"))
        lauf = self.aufruf("auszaehlen", "--ordner", PANEL, "--json")
        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        e = json.loads(lauf.stdout)
        self.assertEqual((e["kauft"], e["gueltig"], e["ausgefallen"]), (1, 4, ["K-005"]))
        self.assertEqual(e["kaufquote"], 0.25)
        self.assertEqual(e["gruende_nein"], {"preis": 2, "vertrauen": 1})
        self.assertEqual(sum(g["gesamt"] for g in e["nach_segment"].values()), 4)
        bericht = (self.ordner / PANEL / "ergebnis.md").read_text(encoding="utf-8")
        self.assertIn("Obergrenze", bericht)
        self.assertIn("K-005", bericht)

    def test_auszaehlen_ohne_antworten_bricht_ab(self) -> None:
        self.anlegen(anzahl=2)
        self.assertEqual(self.aufruf("auszaehlen", "--ordner", PANEL).returncode, 1)


if __name__ == "__main__":
    unittest.main()
