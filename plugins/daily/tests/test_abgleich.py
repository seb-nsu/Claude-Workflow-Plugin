"""Tests für skills/weiter/scripts/abgleich.py in Wegwerf-Repositorys."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKRIPT = Path(__file__).resolve().parent.parent / "skills" / "weiter" / "scripts" / "abgleich.py"

VORLAGE = """# Übergabe 2026-11-19 – Anmeldung

- Stand: `{stand}` auf `{branch}`
- Phase: entwicklung (team-entwicklung)
- Arbeitsverzeichnis: sauber
- Prüfbefehl: `pytest` → grün
- Zustand: fertig

## Geändert

- `src/anmeldung.py`: Login gebaut
{zusatz}
## Belege

- R1-01 → `test_anmeldung_gutfall`

## Abschluss

- R1-01: Erledigt – `test_anmeldung_gutfall`

## Offen

- Abmelden, zuständig: nächste Sitzung

## Nächster Schritt

`/workflow:team-abnahme` für R1-01 auf diesem Branch.
"""


class Abgleich(unittest.TestCase):
    def git(self, ordner: Path, *argumente: str) -> str:
        return subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                               "-c", "commit.gpgsign=false", *argumente], cwd=ordner, capture_output=True,
                              text=True, check=True).stdout.strip()

    def projekt(self) -> Path:
        ordner = Path(tempfile.mkdtemp())
        self.git(ordner, "init", "-q", "-b", "arbeit")
        (ordner / "src").mkdir()
        (ordner / "src" / "anmeldung.py").write_text("def anmelden():\n    return True\n", encoding="utf-8")
        self.git(ordner, "add", "-A")
        self.git(ordner, "commit", "-q", "-m", "R1-01: Anmeldung")
        return ordner

    def uebergabe(self, ordner: Path, stand: str, branch: str = "arbeit", zusatz: str = "", name: str = "2026-11-19-anmeldung.md",
                  basis: str = "docs") -> Path:
        ziel = ordner / basis / "uebergabe" / name
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_text(VORLAGE.format(stand=stand, branch=branch, zusatz=zusatz), encoding="utf-8")
        return ziel

    def lauf(self, ordner: Path, *argumente: str) -> tuple[int, dict]:
        ergebnis = subprocess.run([sys.executable, str(SKRIPT), "--json", *argumente], cwd=ordner, capture_output=True, text=True)
        return ergebnis.returncode, json.loads(ergebnis.stdout)

    def festschreiben(self, ordner: Path) -> None:
        self.git(ordner, "add", "-A")
        self.git(ordner, "commit", "-q", "-m", "Übergabe")

    def ersetzen(self, ziel: Path, alt: str, neu: str) -> None:
        text = ziel.read_text(encoding="utf-8")
        self.assertIn(alt, text)
        ziel.write_text(text.replace(alt, neu), encoding="utf-8")

    def test_saubere_belege_ohne_hinweis(self) -> None:
        ordner = self.projekt()
        self.uebergabe(ordner, self.git(ordner, "rev-parse", "--short", "HEAD"))
        _, daten = self.lauf(ordner)
        self.assertEqual(daten["belege"], "sauberer Stand")
        self.assertEqual(daten["hinweise"], [], daten)

    def test_ungesicherter_stand_wird_gemeldet(self) -> None:  # WP-15
        ordner = self.projekt()
        ziel = self.uebergabe(ordner, self.git(ordner, "rev-parse", "--short", "HEAD"))
        self.ersetzen(ziel, "Arbeitsverzeichnis: sauber", "Arbeitsverzeichnis: ungesichert")
        _, daten = self.lauf(ordner)
        self.assertEqual(daten["belege"], "ungesicherter Stand")
        self.assertTrue(any("ungesichertem Stand" in a for a in daten["abweichungen"]), daten)

    def test_ohne_angabe_zum_arbeitsverzeichnis_nicht_geprueft(self) -> None:  # WP-15
        ordner = self.projekt()
        ziel = self.uebergabe(ordner, self.git(ordner, "rev-parse", "--short", "HEAD"))
        self.ersetzen(ziel, "- Arbeitsverzeichnis: sauber\n", "")
        _, daten = self.lauf(ordner)
        self.assertEqual(daten["belege"], "nicht geprüft")
        self.assertTrue(any("Arbeitsverzeichnis" in h for h in daten["hinweise"]))

    def test_abschluss_ohne_festes_wort(self) -> None:  # WP-03
        ordner = self.projekt()
        ziel = self.uebergabe(ordner, self.git(ordner, "rev-parse", "--short", "HEAD"))
        self.ersetzen(ziel, "- R1-01: Erledigt – `test_anmeldung_gutfall`\n",
                      "- R1-01: Erledigt – `test_anmeldung_gutfall`\n- R1-02: fast fertig\n"
                      "- R1-03: Teilweise erledigt – Rest ist R1-09\n")
        self.ersetzen(ziel, "- Abmelden, zuständig: nächste Sitzung\n",
                      "- Abmelden, zuständig: nächste Sitzung\n- blockiert: wartet\n"
                      "- blockiert: Schnittstelle fehlt, braucht: Zugang zur Test-API\n")
        _, daten = self.lauf(ordner)
        hinweise = " ".join(daten["hinweise"])
        self.assertIn("R1-02", hinweise)
        self.assertNotIn("R1-01", hinweise)
        self.assertNotIn("R1-03", hinweise)
        self.assertIn("blockiert: wartet", hinweise)
        self.assertNotIn("Schnittstelle", hinweise)

    def test_ohne_uebergabe_fehlercode_und_hinweis(self) -> None:
        code, daten = self.lauf(self.projekt())
        self.assertEqual(code, 1)
        self.assertIsNone(daten["uebergabe"])
        self.assertIn("uebergabe", daten["meldung"])

    def test_stimmiger_stand_hat_keine_abweichungen(self) -> None:
        ordner = self.projekt()
        stand = self.git(ordner, "rev-parse", "--short", "HEAD")
        # Die Übergabe wird nach dem Stand geschrieben, den sie nennt: erst ungesichert, dann committet.
        self.uebergabe(ordner, stand)
        code, daten = self.lauf(ordner)
        self.assertEqual(code, 0)
        self.assertEqual(daten["abweichungen"], [], daten)
        self.festschreiben(ordner)
        code, daten = self.lauf(ordner)
        self.assertEqual(daten["abweichungen"], [], daten)
        self.assertNotIn("seitdem", daten)
        self.assertEqual(daten["stand"], stand)
        self.assertIn("team-abnahme", daten["naechster_schritt"])
        self.assertIn("Abmelden", daten["offen"])

    def test_commits_seit_der_uebergabe_werden_gemeldet(self) -> None:
        ordner = self.projekt()
        stand = self.git(ordner, "rev-parse", "--short", "HEAD")
        self.uebergabe(ordner, stand)
        self.festschreiben(ordner)
        (ordner / "src" / "abmeldung.py").write_text("x = 1\n", encoding="utf-8")
        self.git(ordner, "add", "-A")
        self.git(ordner, "commit", "-q", "-m", "R1-02")
        code, daten = self.lauf(ordner)
        self.assertEqual(code, 0)
        self.assertEqual(daten["seitdem"]["commits"], 2)
        self.assertEqual(daten["seitdem"]["dateien"], ["src/abmeldung.py"])
        self.assertTrue(any("Commits dazugekommen" in a for a in daten["abweichungen"]))
        self.assertTrue(any("Prüfbefehl" in h for h in daten["hinweise"]))

    def test_anderer_branch_und_ungesicherte_aenderungen(self) -> None:
        ordner = self.projekt()
        stand = self.git(ordner, "rev-parse", "--short", "HEAD")
        self.uebergabe(ordner, stand, branch="paket-1")
        (ordner / "src" / "anmeldung.py").write_text("def anmelden():\n    return False\n", encoding="utf-8")
        code, daten = self.lauf(ordner)
        self.assertEqual(code, 0)
        self.assertTrue(any("Branch ist `arbeit`" in a for a in daten["abweichungen"]))
        self.assertTrue(any("nicht committete" in a for a in daten["abweichungen"]))
        self.assertEqual(daten["ungesichert"], ["src/anmeldung.py"])

    def test_unbekannter_commit(self) -> None:
        ordner = self.projekt()
        self.uebergabe(ordner, "abcdef1")
        self.festschreiben(ordner)
        _, daten = self.lauf(ordner)
        self.assertTrue(any("gibt es in diesem Repository nicht" in a for a in daten["abweichungen"]))

    def test_fehlender_stand_und_fehlende_pfade(self) -> None:
        ordner = self.projekt()
        ziel = self.uebergabe(ordner, "0000000", zusatz="- `src/gibt_es_nicht.py`: verschoben\n")
        ziel.write_text(ziel.read_text(encoding="utf-8").replace("- Stand: `0000000` auf `arbeit`\n", ""), encoding="utf-8")
        self.festschreiben(ordner)
        _, daten = self.lauf(ordner)
        self.assertIsNone(daten["stand"])
        self.assertTrue(any("keinen Stand" in a for a in daten["abweichungen"]))
        self.assertEqual(daten["fehlende_pfade"], ["src/gibt_es_nicht.py"])

    def test_zeiger_und_notizordner_aus_der_konfiguration(self) -> None:
        ordner = self.projekt()
        stand = self.git(ordner, "rev-parse", "--short", "HEAD")
        (ordner / ".claude").mkdir()
        (ordner / ".claude" / "workflow.json").write_text(json.dumps({"notizordner": "notizen"}), encoding="utf-8")
        self.uebergabe(ordner, stand, name="2026-11-18-alt.md", basis="notizen")
        self.uebergabe(ordner, stand, name="2026-11-20-neu.md", basis="notizen")
        (ordner / "notizen" / "uebergabe" / "AKTUELL.md").write_text(
            "# Aktueller Stand\n\nNeueste Übergabe: [alt](2026-11-18-alt.md)\n", encoding="utf-8")
        _, daten = self.lauf(ordner)
        self.assertTrue(daten["uebergabe"].endswith("2026-11-18-alt.md"), daten["uebergabe"])
        (ordner / "notizen" / "uebergabe" / "AKTUELL.md").unlink()
        _, daten = self.lauf(ordner)
        self.assertTrue(daten["uebergabe"].endswith("2026-11-20-neu.md"), daten["uebergabe"])

    def test_ohne_git_nur_hinweis(self) -> None:
        ordner = Path(tempfile.mkdtemp())
        self.uebergabe(ordner, "abcdef1")
        code, daten = self.lauf(ordner)
        self.assertEqual(code, 0)
        self.assertEqual(daten["abweichungen"], [])
        self.assertTrue(any("Kein Git-Repository" in h for h in daten["hinweise"]))


if __name__ == "__main__":
    unittest.main()
