"""Tests for tools/team_overview.py. Run: python3 -m unittest discover -s tools -p "test_*.py"."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import team_overview as tu

GOOD = """---
name: example
description: "Checks something: with a colon."
tools: Read, Grep
abbrev: BX
phase: review, acceptance
set: core
workflow: product, game
writes: only notes file
write_access: notes
source: own
---

Text.
"""


class ReadFrontMatter(unittest.TestCase):
    def write(self, content: str) -> Path:
        folder = Path(tempfile.mkdtemp())
        path = folder / "example.md"
        path.write_text(content, encoding="utf-8")
        return path

    def test_reads_fields_and_removes_quotation_marks(self) -> None:
        head = tu.read_front_matter(self.write(GOOD))
        self.assertEqual(head["name"], "example")
        self.assertEqual(head["description"], "Checks something: with a colon.")
        self.assertEqual(head["phase"], "review, acceptance")

    def test_unquoted_colon_is_an_error(self) -> None:
        broken = GOOD.replace('"Checks something: with a colon."', "Checks something: with a colon.")
        with self.assertRaisesRegex(ValueError, "quotation marks"):
            tu.read_front_matter(self.write(broken))

    def test_missing_front_matter_is_an_error(self) -> None:
        with self.assertRaisesRegex(ValueError, "front matter missing"):
            tu.read_front_matter(self.write("Only text.\n"))


class Inventory(unittest.TestCase):
    """Checks the roles that actually lie in the repository."""

    def test_roles_are_complete_and_unique(self) -> None:
        roles, errors = tu.load_roles()
        self.assertEqual(errors, [])
        self.assertGreaterEqual(len(roles), 3)

    def test_core_roles_exist(self) -> None:
        roles, _ = tu.load_roles()
        core = {r["name"] for r in roles if r["set"] == "core"}
        self.assertEqual(core, {"evidence-collector", "reality-checker", "workflow-optimizer"})

    def test_every_phase_of_every_workflow_has_skill_and_role(self) -> None:
        roles, _ = tu.load_roles()
        for name, data in tu.WORKFLOWS.items():
            for phase, _, skill, _ in data["phases"]:
                self.assertTrue((tu.ROOT / "skills" / skill / "SKILL.md").exists(), skill)
                self.assertTrue(tu.roles_of_phase(roles, phase, name), f"{name}/{phase}")

    def test_diagram_holds_all_phases_and_handovers(self) -> None:
        roles, _ = tu.load_roles()
        for name, data in tu.WORKFLOWS.items():
            text = "\n".join(tu.diagram(roles, name))
            for _, _, skill, _ in data["phases"]:
                self.assertIn(f"/workflow:{skill}", text)
            self.assertEqual(text.count("-->"), len(data["phases"]) - 1)

    def test_every_role_is_reachable_through_workflow_or_module(self) -> None:
        roles, _ = tu.load_roles()
        for r in roles:
            values = tu.split_list(r["workflow"])
            self.assertTrue(set(values) & set(tu.WORKFLOWS) or r["set"] in tu.MODULES, r["name"])

    def test_module_roles_are_not_in_the_core(self) -> None:
        roles, _ = tu.load_roles()
        text = "\n".join(tu.diagram(roles, "product"))
        self.assertNotIn("rag-pipeline-engineer", text)
        self.assertIn("business-strategist", text)

if __name__ == "__main__":
    unittest.main()
