"""Structure of the plugin: manifests, header lines of skills and roles, references of the hooks."""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def front_matter(file: Path) -> dict[str, str]:
    match = re.match(r"---\n(.*?)\n---\n", file.read_text(encoding="utf-8"), re.S)
    assert match, f"{file} has no header lines"
    return dict(re.findall(r"^([\w-]+):\s*(.*)$", match.group(1), re.M))


class Structure(unittest.TestCase):
    def test_manifests(self) -> None:
        plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        # The marketplace is at the root of the package (two levels up).
        market = json.loads((ROOT.parent.parent / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin["name"], "daily")
        entry = next(p for p in market["plugins"] if p["name"] == "daily")
        self.assertEqual(entry["source"], "./plugins/daily")

    def test_skills(self) -> None:
        skills = sorted(p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md"))
        self.assertEqual(skills, ["debugging", "handoff", "resume", "small-change"])
        for name in skills:
            head = front_matter(ROOT / "skills" / name / "SKILL.md")
            self.assertEqual(head["name"], name)
            # Descriptions are loaded in every session: keep them short.
            self.assertLess(len(head["description"]), 500, name)

    def test_references_to_skills_exist(self) -> None:
        known = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")} | {"checker"}
        for file in list((ROOT / "skills").glob("*/SKILL.md")) + list((ROOT / "agents").glob("*.md")):
            for name in re.findall(r"daily:([\w-]+)", file.read_text(encoding="utf-8")):
                self.assertIn(name, known, f"{file}: daily:{name}")
            self.assertNotIn("workflow:", file.read_text(encoding="utf-8").replace("workflow.json", ""), file)

    def test_role(self) -> None:
        head = front_matter(ROOT / "agents" / "checker.md")
        self.assertEqual(head["name"], "checker")
        self.assertNotIn("Write", head["tools"])
        self.assertNotIn("Edit", head["tools"])

    def test_command_hooks_also_apply_to_powershell(self) -> None:
        # On Windows, Claude Code runs commands with the tool PowerShell. rtk stays with Bash (reason in rtk.mjs).
        data = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        for event in ("PreToolUse", "PostToolUseFailure"):
            for group in data["hooks"][event]:
                tools = group["matcher"].split("|")
                if "Bash" in tools:
                    self.assertEqual("PowerShell" not in tools, "rtk.mjs" in json.dumps(group), group)

    def test_hooks_refer_to_existing_scripts(self) -> None:
        data = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        for groups in data["hooks"].values():
            for group in groups:
                for hook in group["hooks"]:
                    name = re.search(r"/hooks/([\w.-]+)", hook["command"]).group(1)
                    self.assertTrue((ROOT / "hooks" / name).exists(), name)


if __name__ == "__main__":
    unittest.main()
