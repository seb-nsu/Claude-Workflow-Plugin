"""No loss of scope: names and text lines from tools/scope/ are still present (tools/scope.py)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scope  # noqa: E402


class Scope(unittest.TestCase):
    def test_nothing_got_lost(self) -> None:
        errors = scope.check()
        self.assertEqual(errors, [], "\n".join(errors[:20]))

    def test_state_is_not_empty(self) -> None:
        names = scope.names()
        self.assertGreaterEqual(len(names["roles"]), 57)
        self.assertGreaterEqual(len(names["skills"]), 19)
        self.assertIn("development", names["phases"])
        self.assertGreater(len(scope.LINES.read_text(encoding="utf-8").split()), 5000)

    def test_norm_allows_line_break_and_bullets(self) -> None:
        self.assertEqual(scope.norm("  - Text   with  space "), "Text with space")
        self.assertEqual(scope.norm("3. Step three"), "Step three")

    def test_translations_point_to_hashes(self) -> None:
        translated = scope.translations()
        self.assertGreater(len(translated), 3000)
        for old, new in translated.items():
            self.assertRegex(old, r"^[0-9a-f]{10}$")
            for h in new:
                self.assertRegex(h, r"^([0-9a-f]{10}|-)$")

    def test_renamed_names_exist(self) -> None:
        now = scope.names()
        present = {n for names in now.values() for n in names}
        for old, new in scope.renamed().items():
            self.assertIn(new, present, f"{old} -> {new}")


if __name__ == "__main__":
    unittest.main()
