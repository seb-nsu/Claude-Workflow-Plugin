"""Tests für skills/wer/scripts/ansicht.py: Ausschnitt aus TEAM.md je Projekt."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
SKRIPT = WURZEL / "skills" / "wer" / "scripts" / "ansicht.py"
TEAM = (WURZEL / "skills" / "wer" / "TEAM.md").read_text(encoding="utf-8")


def lauf(konfig: dict | None, *argumente: str) -> str:
    with tempfile.TemporaryDirectory() as ordner:
        if konfig is not None:
            (Path(ordner) / ".claude").mkdir()
            (Path(ordner) / ".claude" / "workflow.json").write_text(json.dumps(konfig), encoding="utf-8")
        ergebnis = subprocess.run([sys.executable, str(SKRIPT), *argumente], cwd=ordner,
                                  capture_output=True, text=True, check=True)
        return ergebnis.stdout


def rollen(text: str) -> set[str]:
    return set(re.findall(r"^\| `([a-z0-9-]+)` \|", text, re.M))


class Ansicht(unittest.TestCase):
    def test_alles_ist_die_ganze_datei(self) -> None:
        self.assertEqual(lauf(None, "--alles").rstrip("\n"), TEAM.rstrip("\n"))

    def test_ohne_konfiguration_wird_nach_dem_workflow_gefragt(self) -> None:
        text = lauf(None)
        self.assertIn("Produkt oder ein Spiel", text)
        self.assertNotIn("## Workflow", text)

    def test_produkt_ohne_module_zeigt_nur_den_workflow(self) -> None:
        text = lauf({"workflow": "produkt"})
        self.assertIn("## Workflow `produkt`", text)
        self.assertNotIn("## Workflow `spiel`", text)
        self.assertNotIn("### Modul", text)
        self.assertLess(len(text), len(TEAM) * 0.6)

    def test_keine_rolle_geht_verloren(self) -> None:
        """Jede Rolle der ganzen Übersicht steht im Ausschnitt: als Tabellenzeile oder als
        Name in der Zeile eines nicht zugeschalteten Moduls."""
        for konfig in ({"workflow": "produkt"}, {"workflow": "spiel", "module": ["godot"]}):
            text = lauf(konfig)
            workflow = konfig["workflow"]
            abschnitt = TEAM[TEAM.index(f"## Workflow `{workflow}`"):]
            abschnitt = abschnitt[: abschnitt.index("\n## ", 3)]
            module = TEAM[TEAM.index("## Module"):]
            erwartet = rollen(abschnitt) | rollen(module)
            sichtbar = rollen(text) | {n.strip() for zeile in re.findall(r"Rollen: (.+)$", text, re.M) for n in zeile.split(",")}
            self.assertEqual(erwartet - sichtbar, set(), konfig)

    def test_zugeschaltetes_modul_steht_mit_tabelle_da(self) -> None:
        text = lauf({"workflow": "spiel", "module": ["godot", "ki"]})
        self.assertIn("### Modul `godot`", text)
        self.assertIn("### Modul `ki`", text)
        self.assertIn("- `app`:", text)
        self.assertNotIn("- `ki`:", text)


if __name__ == "__main__":
    unittest.main()
