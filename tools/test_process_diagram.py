"""The process diagram matches the state of the roles and is valid SVG."""
from __future__ import annotations

import sys
import unittest
import xml.dom.minidom
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import process_diagram  # noqa: E402


class TestProcessDiagram(unittest.TestCase):
    def test_current(self) -> None:
        self.assertTrue(process_diagram.TARGET.exists(), "Process diagram missing: python3 tools/process_diagram.py")
        self.assertEqual(process_diagram.TARGET.read_text(encoding="utf-8"), process_diagram.generate(),
                         "Process diagram outdated: python3 tools/process_diagram.py")

    def test_valid_svg(self) -> None:
        xml.dom.minidom.parseString(process_diagram.generate().encode("utf-8"))

    def test_in_readme(self) -> None:
        readme = (process_diagram.ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("docs/images/process.svg", readme)


if __name__ == "__main__":
    unittest.main()
