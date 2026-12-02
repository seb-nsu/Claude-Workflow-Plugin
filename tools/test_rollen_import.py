"""Tests für die Aufteilung der Rollentexte in tools/rollen_import.py."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "tools"))

import rollen_import  # noqa: E402

BEISPIEL = """# Rolle

Einleitung.

## 🧠 Your Identity & Memory
Wer ich bin.

## 🚨 Critical Rules You Must Follow
- Regel eins

```python
print("beispiel")
## keine Überschrift, sondern Code
```

## 📋 Your Technical Deliverables
Lange Vorlage.

```yaml
a: 1
```

## 💬 Your Communication Style
Knapp.
"""


class Aufteilen(unittest.TestCase):
    def test_nichts_geht_verloren(self) -> None:
        kern, nachschlagen = rollen_import.aufteilen(BEISPIEL, "x")
        for zeile in BEISPIEL.splitlines():
            if zeile.strip():
                self.assertTrue(zeile in kern or zeile in nachschlagen, zeile)

    def test_sichtweise_und_regeln_bleiben(self) -> None:
        kern, _ = rollen_import.aufteilen(BEISPIEL, "x")
        for text in ("Einleitung.", "Wer ich bin.", "- Regel eins"):
            self.assertIn(text, kern)

    def test_lieferungen_stil_und_code_wandern(self) -> None:
        kern, nachschlagen = rollen_import.aufteilen(BEISPIEL, "x")
        for text in ("Lange Vorlage.", "Knapp.", 'print("beispiel")', "a: 1"):
            self.assertNotIn(text, kern)
            self.assertIn(text, nachschlagen)
        self.assertIn("Beispiel ausgelagert", kern)
        self.assertIn("Ausgelagert, steht vollständig in der Nachschlagedatei", kern)

    def test_ueberschrift_im_codeblock_teilt_nicht(self) -> None:
        titel = [t for t, _ in rollen_import.abschnitte(BEISPIEL)]
        self.assertNotIn("keine Überschrift, sondern Code", titel)


class Bestand(unittest.TestCase):
    def test_verweis_und_datei_passen_zusammen(self) -> None:
        referenz = WURZEL / "rollen-referenz"
        alle = {p.name: p for p in [*(WURZEL / "agents").glob("*.md"), *WURZEL.glob("plugins/workflow-*/agents/*.md")]}
        for rolle in alle.values():
            text = rolle.read_text(encoding="utf-8")
            if "Erzeugt von tools/rollen_import.py" not in text:
                continue
            hat_verweis = f"rollen-referenz/{rolle.name}" in text
            self.assertEqual(hat_verweis, (referenz / rolle.name).exists(), rolle.name)
        for datei in referenz.glob("*.md"):
            if "Von Hand geschrieben" in datei.read_text(encoding="utf-8")[:400]:
                rolle = WURZEL / "agents" / (datei.name.rsplit("-", 1)[0] + ".md")
                while not rolle.exists() and "-" in rolle.stem:
                    rolle = rolle.with_name(rolle.stem.rsplit("-", 1)[0] + ".md")
                self.assertIn(f"rollen-referenz/{datei.name}", rolle.read_text(encoding="utf-8"), datei.name)
                continue
            self.assertIn(datei.name, alle, f"verwaist: {datei.name}")

    def test_referenz_liegt_nicht_unter_agents(self) -> None:
        self.assertFalse((WURZEL / "agents" / "referenz").exists())


if __name__ == "__main__":
    unittest.main()
