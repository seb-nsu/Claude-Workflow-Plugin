"""Tests for skills/team-discovery/scripts/buyer_panel.py in throwaway folders."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills" / "team-discovery" / "scripts" / "buyer_panel.py"
TEMPLATES = ROOT / "skills" / "team-discovery" / "templates"
PANEL = "docs/discovery/2026-11-26/panel"


def answer(cid: str, buys: bool, reason: str = "price", price=(5, 10, 20, 30)) -> dict:
    return {"id": cid, "buys": buys, "purchases_first_month": 1 if buys else 0,
            "reason": "value" if buys else reason, "in_own_words": f"Sentence from {cid}",
            "main_objection": "subscription", "what_would_change_mind": "cheaper",
            "price": dict(zip(("too_cheap", "cheap", "expensive", "too_expensive"), price))}


class BuyerPanel(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)
        shutil.copy(TEMPLATES / "customer.example.json", self.folder / "customer.json")
        shutil.copy(TEMPLATES / "offer.example.md", self.folder / "offer.md")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_script(self, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.folder, input=stdin,
                              capture_output=True, text=True)

    def create(self, count: int = 10, seed: int = 7, folder: str = PANEL) -> dict:
        run = self.run_script("create", "--folder", folder, "--customer", "customer.json", "--offer", "offer.md",
                              "--count", str(count), "--seed", str(seed))
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads((self.folder / folder / "cards.json").read_text(encoding="utf-8"))

    def write(self, data: dict) -> None:
        target = self.folder / PANEL / "answers"
        target.mkdir(parents=True, exist_ok=True)
        (target / f"{data['id']}.json").write_text(json.dumps(data), encoding="utf-8")

    def test_same_seed_same_cards_and_shares_by_profile(self) -> None:
        first = self.create(count=10, seed=7)
        second = self.create(count=10, seed=7, folder="other")
        self.assertEqual(first["cards"], second["cards"])
        segments = [k["segment"] for k in first["cards"]]
        self.assertEqual((segments.count("One-person business"), segments.count("Small business with office"),
                          segments.count("Took over from father")), (5, 3, 2))
        self.assertNotEqual(first["cards"], self.create(count=10, seed=8, folder="third")["cards"])

    def test_german_profile_from_version_1_is_read(self) -> None:
        customer = json.loads((self.folder / "customer.json").read_text(encoding="utf-8"))
        german = {"zielkunde": customer["target_customer"], "einwaende": customer["objections"],
                  "segmente": [{"name": s["name"], "anteil": s["share"], "einkommen": s["income"]}
                               for s in customer["segments"]],
                  "verhalten": [{"name": b["name"], "anteil": b["share"], "wie": b["how"]}
                                for b in customer["behaviour"]]}
        (self.folder / "customer.json").write_text(json.dumps(german), encoding="utf-8")
        self.assertEqual(len(self.create(count=4)["cards"]), 4)

    def test_existing_panel_is_not_overwritten(self) -> None:
        self.create()
        run = self.run_script("create", "--folder", PANEL, "--customer", "customer.json", "--offer", "offer.md")
        self.assertEqual(run.returncode, 1)
        self.assertIn("already exists", run.stderr)

    def test_wrong_shares_are_rejected(self) -> None:
        customer = json.loads((self.folder / "customer.json").read_text(encoding="utf-8"))
        customer["segments"][0]["share"] = 0.9
        (self.folder / "customer.json").write_text(json.dumps(customer), encoding="utf-8")
        run = self.run_script("create", "--folder", PANEL, "--customer", "customer.json", "--offer", "offer.md")
        self.assertEqual(run.returncode, 1)
        self.assertIn("do not add up to 1", run.stderr)

    def test_briefs_only_for_missing_answers_in_waves(self) -> None:
        self.create(count=12)
        self.write(answer("B-001", True))
        run = self.run_script("briefs", "--folder", PANEL)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("Wave 2:", run.stdout)
        self.assertNotIn("B-001", run.stdout)
        brief = (self.folder / PANEL / "briefs" / "B-002.md").read_text(encoding="utf-8")
        self.assertIn("19 Euro per month", brief)
        self.assertIn(f"{PANEL}/answers/B-002.json", brief)
        self.assertIn("Do not be agreeable", brief)

    def test_check_reports_missing_and_invalid(self) -> None:
        self.create(count=3)
        self.write(answer("B-001", True))
        wrong = answer("B-002", False, price=(30, 10, 20, 5))
        self.write(wrong)
        run = self.run_script("check", "--folder", PANEL)
        self.assertEqual(run.returncode, 1)
        self.assertIn("B-002: price: it must hold", run.stdout)
        self.assertIn("B-003: missing", run.stdout)

    def test_save_takes_json_from_a_reply_and_rejects_wrong_input(self) -> None:
        self.create(count=3)
        good = "Here is my answer:\n```json\n" + json.dumps(answer("B-002", False)) + "\n```"
        self.assertEqual(self.run_script("save", "--folder", PANEL, "B-002", stdin=good).returncode, 0)
        self.assertTrue((self.folder / PANEL / "answers" / "B-002.json").exists())
        wrong = json.dumps(answer("B-001", False))  # wrong ID for B-003
        run = self.run_script("save", "--folder", PANEL, "B-003", stdin=wrong)
        self.assertEqual(run.returncode, 1)
        self.assertFalse((self.folder / PANEL / "answers" / "B-003.json").exists())

    def test_count_rate_groups_reasons_and_dropouts(self) -> None:
        self.create(count=5)
        self.write(answer("B-001", True))
        self.write(answer("B-002", False, "price"))
        self.write(answer("B-003", False, "price"))
        self.write(answer("B-004", False, "trust"))
        run = self.run_script("count", "--folder", PANEL, "--json")
        self.assertEqual(run.returncode, 0, run.stderr)
        e = json.loads(run.stdout)
        self.assertEqual((e["buys"], e["valid"], e["dropped"]), (1, 4, ["B-005"]))
        self.assertEqual(e["buy_rate"], 0.25)
        self.assertEqual(e["reasons_no"], {"price": 2, "trust": 1})
        self.assertEqual(sum(g["total"] for g in e["by_segment"].values()), 4)
        report = (self.folder / PANEL / "result.md").read_text(encoding="utf-8")
        self.assertIn("upper bound", report)
        self.assertIn("B-005", report)

    def test_count_without_answers_stops(self) -> None:
        self.create(count=2)
        self.assertEqual(self.run_script("count", "--folder", PANEL).returncode, 1)


if __name__ == "__main__":
    unittest.main()
