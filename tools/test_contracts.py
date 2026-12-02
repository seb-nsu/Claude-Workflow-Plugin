"""Contracts of the structure: what skills and own roles must not contain."""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Skills and own roles name tiers and capabilities, never a model or a program.
# What stands behind them belongs in the catalog.
MODELS = re.compile(r"\b(opus|sonnet|haiku|fable|gpt[-0-9a-z.]*|gemini|codex|claude-(?:opus|sonnet|haiku|fable)[a-z0-9-]*)\b", re.I)
PROGRAMS = re.compile(r"\b(meshy|aseprite|blender|comfyui|elevenlabs|audacity)\b", re.I)


def own_texts() -> list[Path]:
    files = [p for p in (ROOT / "skills").rglob("*.md") if p.name != "TEAM.md"]
    for role in (ROOT / "agents").glob("*.md"):
        if "source: own" in role.read_text(encoding="utf-8")[:900]:
            files.append(role)
    return files


class NoFixedNames(unittest.TestCase):
    def test_skills_and_own_roles_name_no_model_and_no_program(self) -> None:
        found = []
        for file in own_texts():
            for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), start=1):
                for pattern in (MODELS, PROGRAMS):
                    match = pattern.search(line)
                    if match:
                        found.append(f"{file.relative_to(ROOT)}:{number}: {match.group(0)}")
        self.assertEqual(found, [], "model and program names belong in the catalog, not in skills")

    def test_project_template_names_tiers_instead_of_models(self) -> None:
        text = (ROOT / "skills/setup-project/templates/workflow.json").read_text(encoding="utf-8")
        without_notes = "\n".join(z for z in text.splitlines() if "_hint" not in z and "_note" not in z)
        self.assertIsNone(MODELS.search(without_notes))

    def test_hints_of_imported_roles_name_no_program_as_required(self) -> None:
        data = json.loads((ROOT / "sources/agency-agents.json").read_text(encoding="utf-8"))
        for role in data["roles"]:
            self.assertIsNone(MODELS.search(role.get("hint", "")), role["name"])


class Catalog(unittest.TestCase):
    def test_default_has_the_three_tiers_with_a_closed_fallback_chain(self) -> None:
        tiers = json.loads((ROOT / "skills/blueprint/catalog/standard.json").read_text(encoding="utf-8"))["tiers"]
        self.assertEqual(set(tiers), {"strong", "standard", "cheap"})
        for name, tier in tiers.items():
            for fallback in tier["fallback"]:
                self.assertIn(fallback, tiers, name)


if __name__ == "__main__":
    unittest.main()
