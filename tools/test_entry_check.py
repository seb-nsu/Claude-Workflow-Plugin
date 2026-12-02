"""Tests for skills/blueprint/scripts/entry_check.py in throwaway projects."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "blueprint" / "scripts" / "entry_check.py"

CLAUDE_GOOD = "# Project\n\n## Rules\n\n1. Migrations only new.\n\n## Team\n\n- Role set: web\n"
BACKLOG_GOOD = "id;story;acceptance_criteria;status\nR1-01;Sign in;Login with OIDC;open\nR1-02;Sign out;Session ends;open\n"
CONFIG_GOOD = {"check_command": "pytest", "pre_commit": "pytest -q", "backlog": "docs/backlog.csv"}


class EntryCheck(unittest.TestCase):
    catalog: Path | None = None
    env: dict[str, str] = {}

    def tearDown(self) -> None:
        self.catalog, self.env = None, {}

    def project(self, files: dict[str, str]) -> Path:
        folder = Path(tempfile.mkdtemp())
        for name, content in files.items():
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return folder

    def run_script(self, folder: Path, *args: str) -> tuple[int, dict]:
        env = {**os.environ, "WORKFLOW_CATALOG": str(self.catalog or folder / "no-catalog.json"),
               "WORKFLOW_CLAUDE_JSON": str(folder / "no-claude.json"), **self.env}
        result = subprocess.run([sys.executable, str(SCRIPT), "--json", *args], cwd=folder, capture_output=True,
                                text=True, env=env)
        return result.returncode, json.loads(result.stdout)

    def kinds(self, data: dict) -> dict[str, str]:
        return {e["item"]: e["kind"] for e in data["entries"]}

    def complete(self) -> dict[str, str]:
        return {"CLAUDE.md": CLAUDE_GOOD, "docs/backlog.csv": BACKLOG_GOOD, ".claude/workflow.json": json.dumps(CONFIG_GOOD)}

    def test_complete_project_is_ready(self) -> None:
        code, data = self.run_script(self.project(self.complete()), "--phase", "development")
        self.assertEqual(code, 0, data)
        self.assertTrue(data["ready"])
        self.assertNotIn("error", self.kinds(data).values())

    def test_german_config_from_version_1_still_works(self) -> None:
        files = self.complete()
        files[".claude/workflow.json"] = json.dumps({"pruefbefehl": "pytest", "vor_commit": "pytest -q",
                                                      "backlog": "docs/backlog.csv", "workflow": "spiel",
                                                      "module": ["ki"], "strenge": "leicht",
                                                      "phasen": {"abnahme": {"stufe": "stark"}, "pilot": False}})
        folder = self.project(files)
        code, data = self.run_script(folder, "--phase", "abnahme")
        self.assertEqual(code, 0, data)
        self.assertEqual(data["phase"], "acceptance")
        self.assertEqual((data["setting"]["tier"], data["setting"]["model"], data["setting"]["rigor"]),
                         ("strong", "opus", "light"))
        self.assertEqual(data["disabled"], ["pilot"])
        entry = next(e for e in data["entries"] if e["item"] == ".claude/workflow.json" and e["kind"] == "warning")
        self.assertIn("pruefbefehl", entry["text"])

    def test_review_with_role_set_needs_no_team_section(self) -> None:
        files = self.complete()
        files["CLAUDE.md"] = "# Project\n\n## Rules\n\n1. Migrations only new.\n"
        folder = self.project(files)
        _, without = self.run_script(folder, "--phase", "review")
        self.assertEqual(self.kinds(without)["\"Team\" section"], "error")
        _, with_set = self.run_script(folder, "--phase", "review", "--role-set", "python-web")
        self.assertEqual(self.kinds(with_set)["\"Team\" section"], "warning")
        # Only for a review: in development it stays an error.
        _, development = self.run_script(folder, "--phase", "development", "--role-set", "python-web")
        self.assertEqual(self.kinds(development)["\"Team\" section"], "error")

    def test_wrong_spelling_of_claude_md(self) -> None:
        files = self.complete()
        files["Claude.md"] = files.pop("CLAUDE.md")
        code, data = self.run_script(self.project(files), "--phase", "acceptance")
        self.assertEqual(code, 1)
        self.assertEqual(self.kinds(data)["CLAUDE.md"], "error")

    def test_missing_team_section_and_missing_rules(self) -> None:
        files = self.complete()
        files["CLAUDE.md"] = "# Project\n\nJust text.\n"
        code, data = self.run_script(self.project(files), "--phase", "development")
        kinds = self.kinds(data)
        self.assertEqual(code, 1)
        self.assertEqual(kinds["\"Team\" section"], "error")
        self.assertEqual(kinds["Rules"], "error")

    def test_german_rules_heading_still_counts(self) -> None:
        files = self.complete()
        files["CLAUDE.md"] = "# Projekt\n\n## Leitplanken\n\n1. x\n\n## Team\n\n- web\n"
        self.assertEqual(self.kinds(self.run_script(self.project(files), "--phase", "development")[1])["Rules"], "ok")

    def test_story_without_criteria_blocks_development(self) -> None:
        files = self.complete()
        files["docs/backlog.csv"] = BACKLOG_GOOD + "R1-03;Export;;open\n"
        code, data = self.run_script(self.project(files), "--phase", "development")
        self.assertEqual(code, 1)
        entry = next(e for e in data["entries"] if e["item"] == "Backlog: acceptance criteria")
        self.assertIn("R1-03", entry["text"])

    def test_chosen_ids_considers_only_those(self) -> None:
        files = self.complete()
        files["docs/backlog.csv"] = BACKLOG_GOOD + "R1-03;Export;;open\n"
        folder = self.project(files)
        self.assertEqual(self.run_script(folder, "--phase", "development", "--ids", "R1-01", "R1-02")[0], 0)
        self.assertEqual(self.run_script(folder, "--phase", "development", "--ids", "R1-03")[0], 1)
        self.assertEqual(self.run_script(folder, "--phase", "development", "--ids", "R9-99")[0], 1)

    def test_duplicate_ids(self) -> None:
        files = self.complete()
        files["docs/backlog.csv"] = BACKLOG_GOOD + "R1-01;Duplicate;x;open\n"
        code, data = self.run_script(self.project(files), "--phase", "acceptance")
        self.assertEqual(code, 1)
        self.assertEqual(self.kinds(data)["Backlog: IDs"], "error")

    def test_missing_backlog_is_no_error_in_review(self) -> None:
        files = self.complete()
        del files["docs/backlog.csv"]
        files[".claude/workflow.json"] = json.dumps({"check_command": "pytest"})
        folder = self.project(files)
        self.assertEqual(self.run_script(folder, "--phase", "review")[0], 0)
        self.assertEqual(self.run_script(folder, "--phase", "development")[0], 1)

    def test_criteria_in_a_specification_are_a_warning(self) -> None:
        files = self.complete()
        del files["docs/backlog.csv"]
        files["docs/SPECIFICATION.md"] = "# Specification\n"
        files[".claude/workflow.json"] = json.dumps({"check_command": "pytest", "pre_commit": "pytest", "criteria": "docs/SPECIFICATION.md"})
        code, data = self.run_script(self.project(files), "--phase", "development")
        self.assertEqual(code, 0)
        self.assertEqual(self.kinds(data)["Acceptance criteria"], "warning")

    def test_invalid_config(self) -> None:
        files = self.complete()
        files[".claude/workflow.json"] = json.dumps({"check_command": "pytest", "write_paths": {"implementer": "src"}, "typo": 1})
        code, data = self.run_script(self.project(files), "--phase", "review")
        self.assertEqual(code, 1)
        text = next(e for e in data["entries"] if e["item"] == ".claude/workflow.json")["text"]
        self.assertIn("typo", text)
        self.assertIn("write_paths.implementer", text)

    def test_backlog_phase_needs_a_concept(self) -> None:
        folder = self.project({"CLAUDE.md": CLAUDE_GOOD, ".claude/workflow.json": json.dumps({"check_command": "x"})})
        self.assertEqual(self.run_script(folder, "--phase", "backlog")[0], 1)
        (folder / "docs").mkdir()
        (folder / "docs" / "concept.md").write_text("# Concept\n", encoding="utf-8")
        self.assertEqual(self.run_script(folder, "--phase", "backlog")[0], 0)

    def test_workflow_and_modules_are_checked(self) -> None:
        files = self.complete()
        files[".claude/workflow.json"] = json.dumps({**CONFIG_GOOD, "workflow": "game", "modules": ["godot", "ai"], "id_pattern": "R[0-9]+"})
        code, data = self.run_script(self.project(files), "--phase", "review")
        self.assertEqual(code, 0, data)
        files[".claude/workflow.json"] = json.dumps({**CONFIG_GOOD, "workflow": "boardgame", "modules": ["nosuchthing"]})
        code, data = self.run_script(self.project(files), "--phase", "review")
        self.assertEqual(code, 1)
        text = next(e for e in data["entries"] if e["item"] == ".claude/workflow.json")["text"]
        self.assertIn("workflow", text)
        self.assertIn("nosuchthing", text)

    def test_tier_is_resolved_through_the_catalog(self) -> None:
        files = self.complete()
        files[".claude/workflow.json"] = json.dumps({**CONFIG_GOOD, "phases": {
            "acceptance": {"tier": "strong", "thinking": True}, "pilot": False, "discovery": False}})
        folder = self.project(files)
        code, data = self.run_script(folder, "--phase", "acceptance")
        self.assertEqual(code, 0, data)
        plan = data["setting"]
        self.assertEqual((plan["tier"], plan["model"], plan["effort"], plan["thinking"]), ("strong", "opus", "high", True))
        self.assertEqual(data["disabled"], ["discovery", "pilot"])
        text = next(e for e in data["entries"] if e["item"] == "Phase setting")["text"]
        for expected in ("tier `strong`", "model `opus`", "effort `high`", "thinking on"):
            self.assertIn(expected, text)
        self.assertIsNone(self.run_script(folder, "--phase", "development")[1]["setting"]["model"])

    def test_short_form_takes_precedence_over_the_tier(self) -> None:
        files = self.complete()
        files[".claude/workflow.json"] = json.dumps({**CONFIG_GOOD, "phases": {
            "backlog": {"tier": "cheap", "effort": "max"}, "review": {"model": "fable"}}})
        folder = self.project(files)
        plan = self.run_script(folder, "--phase", "backlog")[1]["setting"]
        self.assertEqual((plan["model"], plan["effort"]), ("haiku", "max"))
        self.assertEqual(self.run_script(folder, "--phase", "review")[1]["setting"]["model"], "fable")

    def test_tier_per_role_only_applies_when_checked(self) -> None:
        files = self.complete()
        files[".claude/workflow.json"] = json.dumps({**CONFIG_GOOD, "phases": {"review": {"tier": "strong"}},
            "role_tiers": {
                "evidence-collector": {"tier": "cheap", "checked": "2026-12-02",
                                       "evidence": "docs/retro/2026-12-02/model-probe.md"},
                "code-reviewer": {"tier": "cheap"}}})
        plan = self.run_script(self.project(files), "--phase", "review")[1]["setting"]
        self.assertEqual(plan["model"], "opus")
        self.assertEqual(plan["roles"]["evidence-collector"]["model"], "haiku")
        self.assertNotIn("code-reviewer", plan["roles"])
        self.assertTrue(any("code-reviewer" in h and "not" in h for h in plan["notes"]))

    def test_unknown_tier_is_an_error(self) -> None:
        files = self.complete()
        files[".claude/workflow.json"] = json.dumps({**CONFIG_GOOD, "phases": {"acceptance": {"tier": "huge"}}})
        code, data = self.run_script(self.project(files), "--phase", "acceptance")
        self.assertEqual(code, 1)
        self.assertIn("huge", json.dumps(data, ensure_ascii=False))

    def machine(self, content: dict) -> None:
        folder = Path(tempfile.mkdtemp())
        self.catalog = folder / "catalog.json"
        self.catalog.write_text(json.dumps(content), encoding="utf-8")

    def test_machine_catalog_overlays_and_replaces(self) -> None:
        self.machine({"tiers": {"strong": {"model": "opus", "active": False, "fallback": ["standard"]},
                                "cheap": {"model": "haiku", "actual": "local-model", "effort": "low"}}})
        files = self.complete()
        files[".claude/workflow.json"] = json.dumps({**CONFIG_GOOD, "phases": {
            "acceptance": {"tier": "strong"}, "retro": {"tier": "cheap"}}})
        folder = self.project(files)
        code, data = self.run_script(folder, "--phase", "acceptance")
        self.assertEqual(code, 0, data)
        self.assertEqual(data["setting"]["model"], "sonnet")
        self.assertEqual(self.kinds(data)["Fallback"], "warning")
        data = self.run_script(folder, "--phase", "retro")[1]
        text = next(e for e in data["entries"] if e["item"] == "Phase setting")["text"]
        self.assertIn("actually: local-model", text)

    def test_german_machine_catalog_from_version_1(self) -> None:
        self.machine({"stufen": {"stark": {"modell": "opus", "aktiv": False, "ersatz": ["standard"]}}})
        files = self.complete()
        files[".claude/workflow.json"] = json.dumps({**CONFIG_GOOD, "phases": {"acceptance": {"tier": "strong"}}})
        code, data = self.run_script(self.project(files), "--phase", "acceptance")
        self.assertEqual(code, 0, data)
        self.assertEqual(data["setting"]["model"], "sonnet")

    def test_capabilities_tool_fallback_and_human(self) -> None:
        self.machine({"tools": {
            "imageapi": {"capabilities": ["image-generate"], "kind": "api", "env": "TEST_IMAGE_KEY",
                         "cost": "4 credits per image"},
            "image-by-hand": {"capabilities": ["image-generate"], "kind": "human"},
            "pixelprogram": {"capabilities": ["pixel-edit"], "kind": "cli", "program": "surely-does-not-exist-xyz"},
            "threed": {"capabilities": ["3d-read"], "kind": "mcp", "mcp": "threed"}}})
        files = self.complete()
        files[".claude/workflow.json"] = json.dumps({**CONFIG_GOOD, "capabilities": {
            "production": ["image-generate", "pixel-edit", "3d-read"]}})
        folder = self.project(files)
        # without key: the fallback is the human
        data = self.run_script(folder, "--phase", "production")[1]
        tools = {w["capability"]: w for w in data["setting"]["tools"]}
        self.assertEqual((tools["image-generate"]["tool"], tools["image-generate"]["status"]), ("image-by-hand", "human"))
        self.assertIsNone(tools["pixel-edit"]["tool"])
        self.assertEqual(tools["3d-read"]["status"], "session")
        self.assertEqual(self.kinds(data)["Capability \"pixel-edit\""], "warning")
        # with key: tool available, costs money, approval needed
        self.env = {"TEST_IMAGE_KEY": "x"}
        data = self.run_script(folder, "--phase", "production")[1]
        image = next(w for w in data["setting"]["tools"] if w["capability"] == "image-generate")
        self.assertEqual((image["tool"], image["status"], image["approval"]), ("imageapi", "there", True))
        text = next(e for e in data["entries"] if e["item"] == "Capability \"image-generate\"")["text"]
        self.assertIn("approval", text)
        self.assertIn("4 credits", text)

    def test_foreign_model_and_foreign_runner_in_the_catalog(self) -> None:
        self.machine({"tiers": {"strong": {"model": "gpt-6"}, "external": {"model": "sonnet", "runner": "codex"}}})
        code, data = self.run_script(self.project(self.complete()), "--phase", "review")
        self.assertEqual(code, 1)
        text = next(e for e in data["entries"] if e["item"] == "Catalog")["text"]
        self.assertIn("not a Claude model", text)
        self.assertIn("no adapter", text)

    def test_example_catalog_is_valid(self) -> None:
        self.catalog = SCRIPT.parent.parent / "catalog" / "machine.example.json"
        code, data = self.run_script(self.project(self.complete()), "--phase", "review")
        self.assertEqual(code, 0, data)

    def test_example_catalog_covers_the_game_pipeline_and_the_code_draft(self) -> None:
        self.catalog = SCRIPT.parent.parent / "catalog" / "machine.example.json"
        files = self.complete()
        files[".mcp.json"] = json.dumps({"mcpServers": {"blender": {"command": "x"}}})
        files[".claude/workflow.json"] = json.dumps({**CONFIG_GOOD, "capabilities": {
            "production": ["image-generate", "3d-rig", "3d-read", "sprite-export"],
            "development": ["code-draft"]}})
        folder = self.project(files)
        self.env = {"DEEPSEEK_API_KEY": ""}
        data = self.run_script(folder, "--phase", "production")[1]
        tools = {w["capability"]: w for w in data["setting"]["tools"]}
        self.assertEqual(tools["image-generate"]["tool"], "meshy")
        self.assertTrue(tools["image-generate"]["approval"])
        self.assertIn(".mcp.json", tools["3d-read"]["hint"])
        self.assertIn("neither", tools["3d-rig"]["hint"])
        # without key the code draft becomes a list for the human, with key a draft with checks
        draft = self.run_script(folder, "--phase", "development")[1]["setting"]["tools"][0]
        self.assertIsNone(draft["tool"])
        self.env = {"DEEPSEEK_API_KEY": "x"}
        data = self.run_script(folder, "--phase", "development")[1]
        draft = data["setting"]["tools"][0]
        self.assertEqual((draft["tool"], draft["status"], draft["draft"]), ("deepseek", "there", True))
        text = next(e for e in data["entries"] if e["item"] == "Capability \"code-draft\"")["text"]
        self.assertIn("only a draft", text)
        self.assertIn("actually", text)

    def test_mcp_server_from_the_user_file_and_the_project(self) -> None:
        self.machine({"tools": {"threed": {"capabilities": ["3d-read"], "kind": "mcp", "mcp": "threed"}}})
        files = self.complete()
        files[".claude/workflow.json"] = json.dumps({**CONFIG_GOOD, "capabilities": {"production": ["3d-read"]}})
        folder = self.project(files)
        user = folder / "user.json"
        user.write_text(json.dumps({"projects": {str(folder.resolve()): {"mcpServers": {"threed": {}}}}}), encoding="utf-8")
        self.env = {"WORKFLOW_CLAUDE_JSON": str(user)}
        tool = self.run_script(folder, "--phase", "production")[1]["setting"]["tools"][0]
        self.assertEqual(tool["status"], "session")
        self.assertIn("user.json", tool["hint"])

    def test_the_projects_guides_are_shown(self) -> None:
        files = self.complete()
        files["docs/lessons-learned.md"] = "# Lessons\n"
        files[".claude/workflow.json"] = json.dumps({**CONFIG_GOOD, "guides": {
            "production": ["docs/lessons-learned.md#5-interplay", "docs/missing.md"]}})
        code, data = self.run_script(self.project(files), "--phase", "production")
        entries = [e for e in data["entries"] if e["item"] == "Project's own procedure"]
        self.assertEqual([e["kind"] for e in entries], ["ok", "warning"])
        self.assertIn("lessons-learned.md#5", entries[0]["text"])
        files[".claude/workflow.json"] = json.dumps({**CONFIG_GOOD, "guides": {"coffee": ["x"], "production": "x"}})
        code, data = self.run_script(self.project(files), "--phase", "production")
        text = next(e for e in data["entries"] if e["item"] == ".claude/workflow.json")["text"]
        self.assertIn("guides.coffee", text)
        self.assertIn("guides.production", text)

    def test_missing_uvx_only_warns(self) -> None:
        empty = Path(tempfile.mkdtemp())
        self.env = {"PATH": str(empty)}
        code, data = self.run_script(self.project(self.complete()), "--phase", "discovery")
        self.assertEqual(code, 0)
        entry = next(e for e in data["entries"] if e["item"] == "Web research (Spürnase)")
        self.assertEqual(entry["kind"], "warning")
        self.assertIn("winget install astral-sh.uv", entry["fix"])
        (empty / "uvx").write_text("#!/bin/sh\n", encoding="utf-8")
        (empty / "uvx").chmod(0o755)
        code, data = self.run_script(self.project(self.complete()), "--phase", "discovery")
        self.assertEqual(self.kinds(data)["Web research (Spürnase)"], "ok")

    def test_disabled_phase_only_warns(self) -> None:
        files = self.complete()
        files[".claude/workflow.json"] = json.dumps({**CONFIG_GOOD, "phases": {"pilot": False}})
        code, data = self.run_script(self.project(files), "--phase", "pilot")
        self.assertEqual(code, 0)
        self.assertFalse(data["setting"]["active"])
        self.assertEqual(self.kinds(data)["Phase"], "warning")

    def test_invalid_phase_settings(self) -> None:
        files = self.complete()
        files[".claude/workflow.json"] = json.dumps({**CONFIG_GOOD, "phases": {
            "development": {"model": "gpt-6-codex"}, "acceptance": {"effort": "huge", "thinking": "yes"},
            "coffee": False, "backlog": "sonnet"}})
        code, data = self.run_script(self.project(files), "--phase", "review")
        self.assertEqual(code, 1)
        text = next(e for e in data["entries"] if e["item"] == ".claude/workflow.json")["text"]
        for expected in ("not a Claude model", "phases.acceptance.effort", "phases.acceptance.thinking", "phases.coffee", "phases.backlog"):
            self.assertIn(expected, text)

    def test_early_phases_run_in_an_empty_repository(self) -> None:
        for phase in ("discovery", "concept", "design"):
            code, data = self.run_script(self.project({"README.md": "x"}), "--phase", phase)
            self.assertEqual(code, 0, (phase, data))

    def test_the_checks_modules_cover_all_sets_of_the_roles(self) -> None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("entry_check", SCRIPT)
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        agents = SCRIPT.parents[3] / "agents"
        sets = set()
        for file in agents.glob("*.md"):
            for line in file.read_text(encoding="utf-8").splitlines()[:14]:
                if line.startswith("set: "):
                    sets.add(line[5:].strip())
        self.assertTrue(sets)
        self.assertEqual(sets - set(module.MODULES) - {"core"}, set())

    def test_config_template_is_valid(self) -> None:
        template = SCRIPT.parents[2] / "setup-project" / "templates" / "workflow.json"
        files = self.complete()
        files[".claude/workflow.json"] = template.read_text(encoding="utf-8")
        _, data = self.run_script(self.project(files), "--phase", "review")
        self.assertEqual(self.kinds(data)[".claude/workflow.json"], "ok")

    def test_the_projects_rigor_is_in_the_plan(self) -> None:
        files = self.complete()
        files[".claude/workflow.json"] = json.dumps({**CONFIG_GOOD, "rigor": "light"})
        code, data = self.run_script(self.project(files), "--phase", "development")
        self.assertEqual(code, 0, data)
        self.assertEqual(data["setting"]["rigor"], "light")
        self.assertIn("two specialist roles", data["setting"]["rigor_meaning"]["team"])
        self.assertEqual(self.kinds(data)["Rigor"], "ok")

    def test_the_phases_rigor_takes_precedence_over_the_projects(self) -> None:
        files = self.complete()
        files[".claude/workflow.json"] = json.dumps({**CONFIG_GOOD, "rigor": "light",
                                                      "phases": {"acceptance": {"rigor": "full"}}})
        folder = self.project(files)
        _, acceptance = self.run_script(folder, "--phase", "acceptance")
        _, development = self.run_script(folder, "--phase", "development")
        self.assertEqual(acceptance["setting"]["rigor"], "full")
        self.assertEqual(development["setting"]["rigor"], "light")

    def test_without_rigor_everything_stays_as_before(self) -> None:
        code, data = self.run_script(self.project(self.complete()), "--phase", "development")
        self.assertEqual(code, 0)
        self.assertIsNone(data["setting"]["rigor"])
        self.assertNotIn("Rigor", self.kinds(data))

    def test_unknown_rigor_is_an_error(self) -> None:
        for config in ({"rigor": "strict"}, {"phases": {"acceptance": {"rigor": "high"}}}):
            files = self.complete()
            files[".claude/workflow.json"] = json.dumps({**CONFIG_GOOD, **config})
            code, data = self.run_script(self.project(files), "--phase", "acceptance")
            self.assertEqual(code, 1, config)
            self.assertEqual(self.kinds(data)[".claude/workflow.json"], "error", config)


if __name__ == "__main__":
    unittest.main()
