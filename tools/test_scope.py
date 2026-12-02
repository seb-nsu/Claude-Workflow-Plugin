"""Kein Umfangsverlust: Namen und Textzeilen aus tools/umfang/ sind weiter vorhanden (tools/umfang.py)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import umfang  # noqa: E402


class Umfang(unittest.TestCase):
    def test_nichts_ging_verloren(self) -> None:
        fehler = umfang.pruefen()
        self.assertEqual(fehler, [], "\n".join(fehler[:20]))

    def test_stand_ist_nicht_leer(self) -> None:
        namen = umfang.namen()
        self.assertGreaterEqual(len(namen["rollen"]), 57)
        self.assertGreaterEqual(len(namen["skills"]), 19)
        self.assertIn("entwicklung", namen["phasen"])
        self.assertGreater(len(umfang.ZEILEN.read_text(encoding="utf-8").split()), 5000)

    def test_norm_erlaubt_umbruch_und_aufzaehlung(self) -> None:
        self.assertEqual(umfang.norm("  - Text   mit  Abstand "), "Text mit Abstand")
        self.assertEqual(umfang.norm("3. Schritt drei"), "Schritt drei")


if __name__ == "__main__":
    unittest.main()
