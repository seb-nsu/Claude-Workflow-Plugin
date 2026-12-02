"""The three manifests (Claude Code, marketplace, open format) do not contradict each other."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORE = "Teams of roles for every phase from the idea to the review"
# Own plugins in the same package, without roles of the Workflow plugin.
STANDALONE = {"daily", "spuernase", "backlog-check", "accessibility"}


def read(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class Manifests(unittest.TestCase):
    def setUp(self) -> None:
        self.claude = read(".claude-plugin/plugin.json")
        self.open = read("plugin.json")
        self.market = read(".claude-plugin/marketplace.json")
        self.market_open = read(".agents/plugins/marketplace.json")

    def test_name_and_origin_the_same(self) -> None:
        self.assertEqual(self.claude["name"], self.open["name"])
        self.assertEqual(self.claude.get("repository"), self.open.get("repository"))
        self.assertEqual(self.claude.get("author"), self.open.get("author"))
        self.assertEqual(self.market["name"], self.market_open["name"])
        for market in (self.market, self.market_open):
            self.assertIn(self.claude["name"], [p["name"] for p in market["plugins"]])

    def test_descriptions_have_the_same_core(self) -> None:
        entry = next(p for p in self.market["plugins"] if p["name"] == self.claude["name"])
        for text in (self.claude["description"], self.open["description"], entry["description"]):
            self.assertIn(CORE, text)

    def test_sub_plugins_are_in_the_marketplace(self) -> None:
        entries = {p["name"]: p for p in self.market["plugins"]}
        parts = sorted(ROOT.glob("plugins/*/.claude-plugin/plugin.json"))
        self.assertEqual({d.parent.parent.name for d in parts} & STANDALONE, STANDALONE)
        self.assertTrue(parts)
        for file in parts:
            data = json.loads(file.read_text(encoding="utf-8"))
            self.assertEqual(data["name"], file.parent.parent.name)
            self.assertIn(data["name"], entries)
            self.assertEqual(entries[data["name"]]["source"], f"./plugins/{data['name']}")
            if data["name"] not in STANDALONE:
                self.assertTrue(data["name"].startswith("workflow-"), "prefix workflow- needed, otherwise the hook does not apply")

    def test_daily_on_workflow_optional_and_depends_on_daily(self) -> None:
        entries = {p["name"]: p for p in self.market["plugins"]}
        self.assertIs(entries["daily"].get("defaultEnabled", True), True)
        self.assertEqual(self.claude.get("dependencies"), ["daily"])
        for name, entry in entries.items():
            if name.startswith("workflow"):
                self.assertIs(entry.get("defaultEnabled"), False, name)
            if name.startswith("workflow-"):
                data = read(f"plugins/{name}/.claude-plugin/plugin.json")
                self.assertEqual(data.get("dependencies"), ["workflow"], name)

    def test_publication_complete(self) -> None:
        self.assertTrue((ROOT / "LICENSE").exists())
        for file in [ROOT / ".claude-plugin/plugin.json", *ROOT.glob("plugins/*/.claude-plugin/plugin.json")]:
            data = json.loads(file.read_text(encoding="utf-8"))
            for field in ("description", "author", "homepage", "repository", "license"):
                self.assertIn(field, data, f"{file}: {field}")

    def test_spuernase_from_the_package(self) -> None:
        # Spuernase starts from the package, not from another repository.
        for file, root in ((".mcp.json", "${CLAUDE_PLUGIN_ROOT}/plugins/spuernase/source"),
                           ("plugins/spuernase/.mcp.json", "${CLAUDE_PLUGIN_ROOT}/source")):
            server = read(file)["mcpServers"]["spuernase"]
            self.assertTrue(server["args"][1].startswith(root + "["), file)
        source = ROOT / "plugins" / "spuernase" / "source"
        origin = json.loads((source / "ORIGIN.json").read_text(encoding="utf-8"))
        self.assertIn(f'version = "{origin["version"]}"', (source / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertTrue((source / "spuernase" / "mcp_server.py").exists())

    def test_tools_from_the_package(self) -> None:
        # Backlog Check and Accessibility are kept as a copy in the package; the skills call them there.
        for name, file in (("backlog-check", "src/backlog_check/cli.py"), ("accessibility", "tests/supertest.spec.ts")):
            source = ROOT / "plugins" / name / "source"
            origin = json.loads((source / "ORIGIN.json").read_text(encoding="utf-8"))
            self.assertTrue(origin["version"], name)
            self.assertTrue((source / file).exists(), name)
            self.assertTrue((source / "LICENSE").exists(), name)
        call = "${CLAUDE_PLUGIN_ROOT}/plugins/backlog-check/scripts/check_backlog.py"
        for skill in ("team-backlog", "team-acceptance"):
            self.assertIn(call, (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8"), skill)
        self.assertTrue((ROOT / "plugins/accessibility/skills/a11y-supertest/SKILL.md").exists())


class Version(unittest.TestCase):
    def test_one_version_for_the_whole_package(self) -> None:
        run = subprocess.run([sys.executable, str(ROOT / "tools" / "version.py")], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, "versions of the manifests differ: " + run.stdout)
        self.assertRegex(run.stdout.strip(), r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
