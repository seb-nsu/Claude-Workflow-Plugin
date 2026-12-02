"""Tests für skills/team-abnahme/scripts/schwaechen.py in Wegwerf-Repositorys (WP-13)."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKRIPT = Path(__file__).resolve().parent.parent / "skills" / "team-abnahme" / "scripts" / "schwaechen.py"


class Schwaechen(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.ordner = Path(self._tmp.name)
        self.git("init", "-q", "-b", "main")
        self.schreiben("src/app.py", "def f():\n    return 1\n")
        self.schreiben("tests/test_alt.py", "def test_alt():\n    assert True\n")
        self.schreiben("package.json", json.dumps({"scripts": {"test": "vitest run"}}))
        self.commit("Start")
        self.git("checkout", "-q", "-b", "arbeit")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def git(self, *argumente: str) -> str:
        return subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid", *argumente],
                              cwd=self.ordner, check=True, capture_output=True, text=True).stdout

    def schreiben(self, pfad: str, inhalt: str) -> None:
        datei = self.ordner / pfad
        datei.parent.mkdir(parents=True, exist_ok=True)
        datei.write_text(inhalt, encoding="utf-8")

    def commit(self, text: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", text)

    def lauf(self, *argumente: str) -> tuple[int, dict]:
        p = subprocess.run([sys.executable, str(SKRIPT), "--basis", "main", "--json", *argumente],
                           cwd=self.ordner, capture_output=True, text=True)
        return p.returncode, json.loads(p.stdout)

    def test_sauberer_stand(self) -> None:
        self.schreiben("tests/test_neu.py", "def test_neu():\n    assert 1\n")
        self.commit("Tests")
        self.schreiben("src/app.py", "def f():\n    return 2\n")
        self.commit("Code")
        code, e = self.lauf()
        self.assertEqual((code, e["ergebnis"]), (0, "keine Schwächung"), e)

    def test_test_nach_testcommit_geaendert(self) -> None:
        self.schreiben("tests/test_neu.py", "def test_neu():\n    assert f() == 2\n")
        self.commit("Tests")
        self.schreiben("tests/test_neu.py", "def test_neu():\n    assert True\n")
        self.schreiben("src/app.py", "x = 1\n")
        self.commit("Code")
        code, e = self.lauf()
        self.assertEqual(code, 1)
        self.assertTrue(any("nach dem Commit des Testautors" in f["was"] for f in e["funde"]), e)

    def test_bestehender_test_geaendert(self) -> None:
        self.schreiben("tests/test_alt.py", "def test_alt():\n    pass\n")
        self.schreiben("src/app.py", "x = 1\n")
        self.commit("alles")
        _, e = self.lauf()
        self.assertTrue(any(f["was"] == "bestehender Test geändert" for f in e["funde"]), e)

    def test_skip_marker_mit_zeile(self) -> None:
        self.schreiben("tests/test_neu.py", "import pytest\n\n@pytest.mark.skip\ndef test_neu():\n    assert 0\n")
        self.schreiben("src/app.py", "x = 1\n")
        self.commit("alles")
        _, e = self.lauf()
        treffer = [f for f in e["funde"] if "Marker" in f["was"]]
        self.assertEqual(treffer[0]["zeile"], 3, e)

    def test_pruefkonfiguration_und_testskript(self) -> None:
        self.schreiben("pytest.ini", "[pytest]\naddopts = -k nichts\n")
        self.schreiben("package.json", json.dumps({"scripts": {"test": "vitest run --passWithNoTests"}}))
        self.commit("Konfig")
        _, e = self.lauf()
        was = " ".join(f["was"] for f in e["funde"])
        self.assertIn("Prüfkonfiguration geändert", was)
        self.assertIn("scripts.test", was)

    def test_maskierter_ci_befehl(self) -> None:
        self.schreiben(".github/workflows/ci.yml", "jobs:\n  t:\n    steps:\n      - run: pytest || true\n")
        self.commit("CI")
        _, e = self.lauf()
        treffer = [f for f in e["funde"] if "verschluckt" in f["was"]]
        self.assertEqual(treffer[0]["zeile"], 4, e)

    def test_verketteter_pruefbefehl(self) -> None:
        self.schreiben(".claude/workflow.json", json.dumps({"pruefbefehl": "pytest -k schnell"}))
        self.commit("Projekt")
        _, e = self.lauf()
        self.assertTrue(any("verkettet oder verengt" in f["was"] for f in e["funde"]), e)

    def test_schliessendes_schluesselwort(self) -> None:
        self.schreiben("src/app.py", "x = 1\n")
        self.commit("Code")
        text = self.ordner / "body.md"
        text.write_text("Baut die Anmeldung.\n\nCloses #12\nGehört zu #13\n", encoding="utf-8")
        _, e = self.lauf("--pr-text", str(text))
        treffer = [f for f in e["funde"] if "Schlüsselwort" in f["was"]]
        self.assertEqual(len(treffer), 1, e)
        self.assertEqual(treffer[0]["zeile"], 3)

    def test_ohne_basis_nicht_geprueft(self) -> None:
        p = subprocess.run([sys.executable, str(SKRIPT), "--basis", "gibtsnicht", "--json"],
                           cwd=self.ordner, capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(json.loads(p.stdout)["ergebnis"], "nicht geprüft")


class Vorlage(unittest.TestCase):
    def test_ci_vorlage_loest_selbst_keinen_fund_aus(self) -> None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("schwaechen", SKRIPT)
        modul = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modul)
        vorlage = SKRIPT.parents[2] / "projekt-einrichten" / "vorlagen" / "workflow-pruefung.yml"
        for nummer, zeile in enumerate(vorlage.read_text(encoding="utf-8").splitlines(), start=1):
            if zeile.lstrip().startswith("#"):
                continue
            for muster, was in modul.MASKIERT:
                self.assertIsNone(muster.search(zeile), f"Zeile {nummer}: {was}")


if __name__ == "__main__":
    unittest.main()
