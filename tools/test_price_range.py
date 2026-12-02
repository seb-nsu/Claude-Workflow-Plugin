"""Tests for skills/team-discovery/scripts/price_range.py."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "team-discovery" / "scripts" / "price_range.py"
sys.path.insert(0, str(SCRIPT.parent))
import price_range  # noqa: E402

# Four equal groups: the curves are symmetric around 15.
SYMMETRIC = [(5, 10, 20, 25), (8, 12, 18, 22), (6, 11, 19, 24), (9, 13, 17, 21)]


class Calculation(unittest.TestCase):
    def test_symmetric_answers_hit_the_middle(self) -> None:
        e = price_range.calculate(SYMMETRIC)
        self.assertEqual(e["optimal"], 15)
        self.assertEqual(e["indifference"], 15)
        self.assertLess(e["lower_bound"], e["optimal"])
        self.assertGreater(e["upper_bound"], e["indifference"])
        self.assertAlmostEqual(e["lower_bound"] + e["upper_bound"], 30, places=1)

    def test_wrong_order_and_gaps_do_not_count(self) -> None:
        raw = [("a", {"too_cheap": 5, "cheap": 10, "expensive": 20, "too_expensive": 30}),
               ("b", {"too_cheap": 30, "cheap": 10, "expensive": 20, "too_expensive": 5}),
               ("c", {"too_cheap": 5, "cheap": "", "expensive": 20, "too_expensive": 30}),
               ("d", {"zu_billig": "4,50", "guenstig": "9", "teuer": "15", "zu_teuer": "20"})]
        valid, rejected = price_range.classify(raw)
        self.assertEqual(rejected, ["b", "c"])
        self.assertEqual(valid[1], (4.5, 9.0, 15.0, 20.0))

    def test_planned_price_is_placed(self) -> None:
        e = price_range.calculate(SYMMETRIC)
        self.assertEqual(price_range.place_price(SYMMETRIC, e, 15)["position"], "in the range")
        high = price_range.place_price(SYMMETRIC, e, 24)
        self.assertEqual(high["position"], "above the range")
        self.assertEqual(high["share_too_expensive"], 0.75)
        self.assertEqual(price_range.place_price(SYMMETRIC, e, 4)["position"], "below the range")


class Run(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_script(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.folder, capture_output=True, text=True)

    def test_panel_answers_with_note_when_few(self) -> None:
        answers = self.folder / "answers"
        answers.mkdir()
        for i, values in enumerate(SYMMETRIC, start=1):
            price = dict(zip(price_range.FIELDS, values))
            (answers / f"B-00{i}.json").write_text(json.dumps({"id": f"B-00{i}", "price": price}), encoding="utf-8")
        (answers / "B-009.json").write_text("broken", encoding="utf-8")
        run = self.run_script("--answers", "answers", "--price", "15")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("| Optimal price | 15.00 |", run.stdout)
        self.assertIn("fewer than 30", run.stdout)
        self.assertIn("B-009.json", run.stdout)
        self.assertIn("in the range", run.stdout)

    def test_csv_with_semicolon(self) -> None:
        rows = ["too_cheap;cheap;expensive;too_expensive"] + [";".join(str(w) for w in a) for a in SYMMETRIC]
        (self.folder / "survey.csv").write_text("\n".join(rows), encoding="utf-8")
        run = self.run_script("--csv", "survey.csv", "--json")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["valid"], 4)

    def test_csv_without_columns_and_without_valid_answer(self) -> None:
        (self.folder / "wrong.csv").write_text("a;b\n1;2\n", encoding="utf-8")
        self.assertNotEqual(self.run_script("--csv", "wrong.csv").returncode, 0)
        (self.folder / "empty").mkdir()
        self.assertEqual(self.run_script("--answers", "empty").returncode, 1)


if __name__ == "__main__":
    unittest.main()
