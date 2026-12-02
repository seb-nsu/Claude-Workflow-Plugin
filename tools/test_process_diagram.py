"""Das Prozessbild entspricht dem Stand der Rollen und ist gültiges SVG."""
from __future__ import annotations

import sys
import unittest
import xml.dom.minidom
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prozessbild  # noqa: E402


class TestProzessbild(unittest.TestCase):
    def test_aktuell(self) -> None:
        self.assertTrue(prozessbild.ZIEL.exists(), "Prozessbild fehlt: python3 tools/prozessbild.py")
        self.assertEqual(prozessbild.ZIEL.read_text(encoding="utf-8"), prozessbild.erzeugen(),
                         "Prozessbild veraltet: python3 tools/prozessbild.py")

    def test_gueltiges_svg(self) -> None:
        xml.dom.minidom.parseString(prozessbild.erzeugen().encode("utf-8"))

    def test_im_readme(self) -> None:
        readme = (prozessbild.WURZEL / "README.md").read_text(encoding="utf-8")
        self.assertIn("docs/bilder/prozessbild.svg", readme)


if __name__ == "__main__":
    unittest.main()
