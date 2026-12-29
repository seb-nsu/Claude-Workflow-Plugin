"""The package in Codex and Cursor: generated files, hook translation and installer.

Claude Code stays as it is: its manifests and hooks.json are only read here. What Codex and
Cursor get is derived from them by tools/ports.py and run through hooks/adapter.mjs.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import ports  # noqa: E402

NODE = shutil.which("node")
PATCH = "*** Begin Patch\n*** Add File: docs/review/notes.md\n+x\n*** Update File: src/app.py\n@@\n-a\n+b\n*** End Patch"


class Generated(unittest.TestCase):
    def test_up_to_date(self) -> None:
        self.assertEqual(ports.check(write=False), 0, "run python3 tools/ports.py --write")

    def test_every_hook_is_ported_or_has_a_reason(self) -> None:
        for base in (ROOT, ports.DAILY):
            for event, matcher, script, _ in ports.hook_entries(base / "hooks" / "hooks.json"):
                for program, file in (("codex", "codex-hooks.json"), ("cursor", "cursor-hooks.json")):
                    with self.subTest(base=base.name, script=script, program=program):
                        text = (base / "hooks" / file).read_text(encoding="utf-8")
                        if (program, script) in ports.NOT_PORTED:
                            self.assertNotIn(script, text)
                        else:
                            self.assertIn(f"adapter.mjs\\\" {program} {script}", text)

    def test_claude_code_hooks_unchanged_in_shape(self) -> None:
        # The hooks of Claude Code do not go through the adapter.
        for base in (ROOT, ports.DAILY):
            self.assertNotIn("adapter.mjs", (base / "hooks" / "hooks.json").read_text(encoding="utf-8"))

    def test_manifests_point_to_existing_files(self) -> None:
        for manifest in [ROOT / ".cursor-plugin" / "plugin.json", *ROOT.glob("plugins/*/.cursor-plugin/plugin.json")]:
            base = manifest.parent.parent
            data = json.loads(manifest.read_text(encoding="utf-8"))
            self.assertEqual(data["name"], json.loads((base / ".claude-plugin" / "plugin.json").read_text())["name"])
            for key in ("skills", "agents", "rules", "hooks", "mcpServers"):
                if key in data:
                    self.assertTrue((base / data[key]).exists(), f"{manifest}: {key}")
        for manifest in [ROOT / "plugin.json", *ROOT.glob("plugins/*/plugin.json")]:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            hooks = data.get("extensions", {}).get("com.openai", {}).get("hooks")
            if hooks:
                self.assertTrue((manifest.parent / hooks).is_file(), manifest)
        self.assertEqual(json.loads((ROOT / "plugin.json").read_text())["extensions"]["com.openai"]["hooks"],
                         "./hooks/codex-hooks.json")

    def test_catalogs_list_the_plugins(self) -> None:
        claude = {p["name"] for p in ports.marketplace()}
        cursor = json.loads((ROOT / ".cursor-plugin" / "marketplace.json").read_text())
        self.assertEqual({p["name"] for p in cursor["plugins"]}, claude)
        codex = json.loads((ROOT / ".agents" / "plugins" / "marketplace.json").read_text())
        self.assertTrue({"daily", "workflow"} <= {p["name"] for p in codex["plugins"]})
        for entry in codex["plugins"]:
            path = (ROOT / entry["source"]["path"]).resolve()
            self.assertTrue((path / "plugin.json").is_file(), entry["name"])

    def test_versions_follow(self) -> None:
        out = subprocess.run([sys.executable, str(ROOT / "tools" / "version.py")], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stdout)


class Installer(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)

    def run_ports(self, *args: str) -> str:
        out = subprocess.run([sys.executable, str(ROOT / "tools" / "ports.py"), *args],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        return out.stdout

    def test_codex_roles_are_valid_toml_and_complete(self) -> None:
        (self.dir / "AGENTS.md").write_text("# Own rules\n", encoding="utf-8")
        foreign = self.dir / ".codex" / "agents" / "mine.toml"
        foreign.parent.mkdir(parents=True)
        foreign.write_text('name = "mine"\n', encoding="utf-8")
        self.run_ports("install", "codex", "--project", str(self.dir), "--with", "all")
        files = sorted((self.dir / ".codex" / "agents").glob("*.toml"))
        roles = ports.role_files(ports.MODULES)
        self.assertEqual(len(files), len(roles) + 1)
        for file in files:
            if file == foreign:
                continue
            data = tomllib.loads(file.read_text(encoding="utf-8"))
            self.assertEqual(f"{data['name']}.toml", file.name)
            self.assertTrue(data["description"])
            self.assertIn(str(ROOT), data["developer_instructions"])
        reviewer = tomllib.loads((self.dir / ".codex" / "agents" / "code-reviewer.toml").read_text())
        body = ports.header((ROOT / "agents" / "code-reviewer.md").read_text(encoding="utf-8"))[1].rstrip()
        self.assertTrue(reviewer["developer_instructions"].startswith(body), "role text taken over whole")
        self.assertIn("`notes`", reviewer["developer_instructions"])
        agents = (self.dir / "AGENTS.md").read_text(encoding="utf-8")
        self.assertTrue(agents.startswith("# Own rules"))
        self.assertEqual(agents.count(ports.BLOCK_START), 1)
        self.run_ports("install", "codex", "--project", str(self.dir))  # again: block stays single
        self.assertEqual((self.dir / "AGENTS.md").read_text(encoding="utf-8").count(ports.BLOCK_START), 1)

        self.run_ports("install", "codex", "--project", str(self.dir), "--remove")
        self.assertEqual(sorted((self.dir / ".codex" / "agents").glob("*.toml")), [foreign])
        self.assertEqual((self.dir / "AGENTS.md").read_text(encoding="utf-8"), "# Own rules\n")

    def test_cursor_links_and_removes_only_its_own(self) -> None:
        local = self.dir / "local"
        local.mkdir()
        (local / "daily").mkdir()  # something of the human's own
        self.run_ports("install", "cursor", "--cursor-dir", str(local), "--with", "game,spuernase")
        self.assertEqual((local / "workflow").resolve(), ROOT)
        self.assertTrue((local / "workflow-game" / "agents" / "game-designer.md").exists())
        self.assertFalse((local / "daily").is_symlink())
        self.run_ports("install", "cursor", "--cursor-dir", str(local), "--with", "all", "--remove")
        self.assertEqual(sorted(p.name for p in local.iterdir()), ["daily"])

    def test_dry_run_changes_nothing(self) -> None:
        out = self.run_ports("install", "codex", "--project", str(self.dir), "--dry-run")
        self.assertIn("Would do", out)
        self.assertFalse((self.dir / ".codex").exists())
        self.assertFalse((self.dir / "AGENTS.md").exists())


@unittest.skipUnless(NODE, "node missing")
class Adapter(unittest.TestCase):
    def setUp(self) -> None:
        self.project = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.project, ignore_errors=True)
        subprocess.run(["git", "init", "-q", str(self.project)], check=True)
        (self.project / "src").mkdir()

    def hook(self, program: str, script: str, payload: dict | str, base: Path = ROOT) -> dict:
        text = payload if isinstance(payload, str) else json.dumps(payload)
        out = subprocess.run([NODE, str(base / "hooks" / "adapter.mjs"), program, script],
                             input=text, capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout) if out.stdout.strip() else {}

    def denied(self, answer: dict) -> str | None:
        if answer.get("permission") == "deny":
            return answer["agent_message"]
        specific = answer.get("hookSpecificOutput", {})
        return specific.get("permissionDecisionReason") if specific.get("permissionDecision") == "deny" else None

    def codex_patch(self, **extra: object) -> dict:
        return {"hook_event_name": "PreToolUse", "tool_name": "apply_patch", "cwd": str(self.project),
                "tool_input": {"command": PATCH}, **extra}

    def test_patch_files(self) -> None:
        out = subprocess.run([NODE, "--input-type=module", "-e",
                              f"import {{ patchFiles }} from {json.dumps(str(ROOT / 'hooks' / 'adapter.mjs'))};"
                              f"console.log(JSON.stringify(patchFiles({json.dumps(PATCH)})))"],
                             input="{}", capture_output=True, text=True)
        self.assertEqual(json.loads(out.stdout), ["docs/review/notes.md", "src/app.py"])

    def test_codex_patch_of_a_review_role_outside_its_area_is_denied(self) -> None:
        reason = self.denied(self.hook("codex", "write-access.mjs", self.codex_patch(agent_type="code-reviewer")))
        self.assertIn("src/app.py", reason)

    def test_codex_patch_of_the_main_session_goes_through(self) -> None:
        self.assertIsNone(self.denied(self.hook("codex", "write-access.mjs", self.codex_patch())))

    def test_codex_role_remembered_from_the_start_and_sub_plugin_prefix(self) -> None:
        self.hook("codex", "post-check.mjs", {"hook_event_name": "SubagentStart", "agent_id": "t-1",
                                              "agent_type": "game-designer", "cwd": str(self.project)})
        reason = self.denied(self.hook("codex", "write-access.mjs", self.codex_patch(agent_id="t-1")))
        self.assertIn("game-designer", reason)

    def test_codex_unreadable_patch_denied_for_a_role_only(self) -> None:
        payload = self.codex_patch(agent_type="code-reviewer", tool_input={"command": "no patch"})
        self.assertIn("not readable", self.denied(self.hook("codex", "write-access.mjs", payload)))
        payload = self.codex_patch(tool_input={"command": "no patch"})
        self.assertIsNone(self.denied(self.hook("codex", "write-access.mjs", payload)))

    def test_unreadable_input_stays_denied(self) -> None:
        self.assertIn("not readable", self.denied(self.hook("codex", "write-access.mjs", "nope")))

    def test_codex_never_gets_an_approval(self) -> None:
        payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(self.project),
                   "tool_input": {"command": "ls"}}
        answer = self.hook("codex", "commands.mjs", payload)
        self.assertNotIn("allow", json.dumps(answer))

    def test_codex_git_push_of_implementer_denied(self) -> None:
        payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "agent_type": "implementer",
                   "cwd": str(self.project), "tool_input": {"command": "git push origin main"}}
        self.assertIn("does not push", self.denied(self.hook("codex", "commands.mjs", payload)))

    def test_cursor_write_and_shell(self) -> None:
        roots = [str(self.project)]
        payload = {"hook_event_name": "preToolUse", "tool_name": "Write", "subagent_type": "code-reviewer",
                   "workspace_roots": roots, "tool_input": {"file_path": "src/app.py"}}
        answer = self.hook("cursor", "write-access.mjs", payload)
        self.assertEqual(answer["permission"], "deny")
        self.assertIn("src/app.py", answer["user_message"])
        payload.pop("subagent_type")
        self.assertEqual(self.hook("cursor", "write-access.mjs", payload), {})

        self.hook("cursor", "post-check.mjs", {"hook_event_name": "subagentStart", "subagent_id": "s-1",
                                               "subagent_type": "test-author", "conversation_id": "c-1",
                                               "workspace_roots": roots})
        shell = {"hook_event_name": "beforeShellExecution", "conversation_id": "s-1",
                 "command": "git commit -m x", "cwd": str(self.project)}
        self.assertIn("test-author", self.denied(self.hook("cursor", "commands.mjs", shell)))

    def test_cursor_post_check_asks_the_role_to_undo(self) -> None:
        roots = [str(self.project)]
        start = {"hook_event_name": "subagentStart", "subagent_id": "s-2", "subagent_type": "test-author",
                 "conversation_id": "c-2", "workspace_roots": roots}
        self.hook("cursor", "post-check.mjs", start)
        (self.project / "src" / "new.py").write_text("x\n", encoding="utf-8")
        stop = {"hook_event_name": "subagentStop", "subagent_type": "test-author", "conversation_id": "c-2",
                "workspace_roots": roots, "loop_count": 0}
        self.assertIn("src/new.py", self.hook("cursor", "post-check.mjs", stop)["followup_message"])

    def test_daily_check_command_before_commit(self) -> None:
        (self.project / ".claude").mkdir()
        (self.project / ".claude" / "workflow.json").write_text(json.dumps({"pre_commit": "false"}), encoding="utf-8")
        shell = {"hook_event_name": "beforeShellExecution", "command": "git commit -m x", "cwd": str(self.project)}
        self.assertIsNotNone(self.denied(self.hook("cursor", "pre-commit.mjs", shell, base=ports.DAILY)))

    def test_daily_guard_of_the_check_rules(self) -> None:
        (self.project / "ruff.toml").write_text("line-length = 80\n", encoding="utf-8")
        cwd = str(self.project)
        for program, data in (
            ("codex", {"hook_event_name": "PreToolUse", "tool_name": "apply_patch", "tool_input": {
                "command": "*** Begin Patch\n*** Update File: a.py\n*** Update File: ruff.toml\n*** End Patch"}}),
            ("cursor", {"hook_event_name": "preToolUse", "tool_name": "Delete",
                        "tool_input": {"file_path": str(self.project / "ruff.toml")}}),
            ("cursor", {"hook_event_name": "beforeShellExecution", "command": "rm ruff.toml"}),
        ):
            with self.subTest(program=program, event=data["hook_event_name"]):
                self.assertIn("ruff.toml", self.denied(self.hook(program, "check-rules.mjs", {**data, "cwd": cwd},
                                                                 base=ports.DAILY)))


class RepoAgentsFile(unittest.TestCase):
    """AGENTS.md of this repository points to CLAUDE.md and repeats its check command word for word."""

    def test_points_to_claude_md(self) -> None:
        self.assertIn("(CLAUDE.md)", (ROOT / "AGENTS.md").read_text(encoding="utf-8"))

    def test_check_command_matches_claude_md(self) -> None:
        claude = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        found = [line for line in claude.splitlines() if line.startswith("- Check: `")]
        self.assertEqual(len(found), 1, "CLAUDE.md needs exactly one line '- Check: `...`'")
        command = found[0].removeprefix("- Check: `").removesuffix("`")
        self.assertIn("\n" + command + "\n", agents, "copy the check command from CLAUDE.md into AGENTS.md")


if __name__ == "__main__":
    unittest.main()
