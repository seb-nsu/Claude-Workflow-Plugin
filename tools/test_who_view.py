"""Tests for skills/who/scripts/view.py: excerpt from TEAM.md per project."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills" / "who" / "scripts" / "view.py"
TEAM = (ROOT / "skills" / "who" / "TEAM.md").read_text(encoding="utf-8")


def run(config: dict | None, *args: str) -> str:
    with tempfile.TemporaryDirectory() as folder:
        if config is not None:
            (Path(folder) / ".claude").mkdir()
            (Path(folder) / ".claude" / "workflow.json").write_text(json.dumps(config), encoding="utf-8")
        result = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=folder,
                                capture_output=True, text=True, check=True)
        return result.stdout


def roles(text: str) -> set[str]:
    return set(re.findall(r"^\| `([a-z0-9-]+)` \|", text, re.M))


class View(unittest.TestCase):
    def test_all_is_the_whole_file(self) -> None:
        self.assertEqual(run(None, "--all").rstrip("\n"), TEAM.rstrip("\n"))

    def test_without_configuration_asks_for_the_workflow(self) -> None:
        text = run(None)
        self.assertIn("a product or a game", text)
        self.assertNotIn("## Workflow", text)

    def test_product_without_modules_shows_only_the_workflow(self) -> None:
        text = run({"workflow": "product"})
        self.assertIn("## Workflow `product`", text)
        self.assertNotIn("## Workflow `game`", text)
        self.assertNotIn("### Module", text)
        self.assertLess(len(text), len(TEAM) * 0.6)

    def test_no_role_is_lost(self) -> None:
        """Every role of the whole overview is in the excerpt: as a table row or as a
        name in the line of a module that is not switched on."""
        for config in ({"workflow": "product"}, {"workflow": "game", "modules": ["godot"]}):
            text = run(config)
            workflow = config["workflow"]
            section = TEAM[TEAM.index(f"## Workflow `{workflow}`"):]
            section = section[: section.index("\n## ", 3)]
            modules = TEAM[TEAM.index("## Modules"):]
            expected = roles(section) | roles(modules)
            visible = roles(text) | {n.strip() for line in re.findall(r"Roles: (.+)$", text, re.M) for n in line.split(",")}
            self.assertEqual(expected - visible, set(), config)

    def test_switched_on_module_appears_with_table(self) -> None:
        text = run({"workflow": "game", "modules": ["godot", "ai"]})
        self.assertIn("### Module `godot`", text)
        self.assertIn("### Module `ai`", text)
        self.assertIn("- `app`:", text)
        self.assertNotIn("- `ai`:", text)

    def test_german_configuration_of_version_1_is_read(self) -> None:
        text = run({"workflow": "spiel", "module": ["ki"]})
        self.assertIn("## Workflow `game`", text)
        self.assertIn("### Module `ai`", text)


if __name__ == "__main__":
    unittest.main()
