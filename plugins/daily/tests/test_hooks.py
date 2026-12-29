"""Tests for the hooks under hooks/. Every test calls the script the way Claude Code does:
JSON on standard input, answer as JSON on standard output."""
from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "node is not installed")
class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.project = Path(tempfile.mkdtemp())
        (self.project / ".git").mkdir()
        (self.project / ".claude").mkdir()
        self.bin = Path(tempfile.mkdtemp())
        self.path = f"{self.bin}{os.pathsep}{os.path.dirname(NODE)}"

    def tearDown(self) -> None:
        shutil.rmtree(self.project, ignore_errors=True)
        shutil.rmtree(self.bin, ignore_errors=True)

    def config(self, content: dict) -> None:
        (self.project / ".claude" / "workflow.json").write_text(json.dumps(content), encoding="utf-8")

    def call(self, script: str, data: dict) -> dict | None:
        run = subprocess.run(
            [NODE, str(ROOT / "hooks" / script)], input=json.dumps(data), capture_output=True, text=True,
            env={"PATH": self.path, "CLAUDE_PLUGIN_ROOT": str(ROOT), "CLAUDE_PROJECT_DIR": str(self.project)},
            timeout=60,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)["hookSpecificOutput"] if run.stdout.strip() else None

    def bash(self, script: str, command: str) -> dict | None:
        return self.call(script, {"hook_event_name": "PreToolUse", "cwd": str(self.project), "tool_name": "Bash",
                                  "tool_input": {"command": command, "description": "x"}})


class ClaudeMd(Base):
    def start(self) -> str | None:
        answer = self.call("claude-md.mjs", {"hook_event_name": "SessionStart", "cwd": str(self.project)})
        if answer is None:
            return None
        self.assertEqual(answer["hookEventName"], "SessionStart")
        return answer["additionalContext"]

    def test_present_silent(self) -> None:
        (self.project / "CLAUDE.md").write_text("# Project\n", encoding="utf-8")
        self.assertIsNone(self.start())

    def test_missing(self) -> None:
        self.assertIn("no CLAUDE.md", self.start())

    def test_wrong_spelling(self) -> None:
        (self.project / "Claude.md").write_text("# Project\n", encoding="utf-8")
        text = self.start()
        self.assertIn('is called "Claude.md"', text)

    def test_agents_md(self) -> None:
        (self.project / "AGENTS.md").write_text("# Rules\n", encoding="utf-8")
        self.assertIn("@AGENTS.md", self.start())

    def test_very_long(self) -> None:
        (self.project / "CLAUDE.md").write_text("Rule with some text.\n" * 600, encoding="utf-8")
        self.assertIn("characters", self.start())

    def test_many_short_lines_silent(self) -> None:
        # The limit counts characters: 400 short lines cost little and trigger nothing.
        (self.project / "CLAUDE.md").write_text("x\n" * 400, encoding="utf-8")
        self.assertIsNone(self.start())

    def test_can_be_turned_off(self) -> None:
        self.config({"claude_md_hint": False})
        self.assertIsNone(self.start())

    def test_german_key_of_version_1(self) -> None:
        self.config({"claude_md_hinweis": False})
        self.assertIsNone(self.start())

    def test_no_git_project(self) -> None:
        outside = Path(tempfile.mkdtemp())
        try:
            answer = self.call("claude-md.mjs", {"hook_event_name": "SessionStart", "cwd": str(outside)})
        finally:
            shutil.rmtree(outside, ignore_errors=True)
        # Without .git upwards no hint; tempfile is not inside a repository.
        self.assertIsNone(answer)


class PreCommit(Base):
    def test_without_config_allows(self) -> None:
        self.assertIsNone(self.bash("pre-commit.mjs", "git commit -m x"))

    def test_green_allows(self) -> None:
        self.config({"pre_commit": f'"{sys.executable}" -c "import sys; sys.exit(0)"'})
        self.assertIsNone(self.bash("pre-commit.mjs", "git commit -m x"))

    def test_red_denies_in_powershell_too(self) -> None:
        self.config({"pre_commit": "exit 1"})
        for command in ("git commit -m x", "git add .; git.exe commit -m x"):
            answer = self.call("pre-commit.mjs", {"hook_event_name": "PreToolUse", "cwd": str(self.project),
                                                  "tool_name": "PowerShell", "tool_input": {"command": command}})
            self.assertEqual(answer["permissionDecision"], "deny", command)

    def test_red_denies(self) -> None:
        self.config({"pre_commit": f'"{sys.executable}" -c "print(\'broken\'); import sys; sys.exit(3)"'})
        answer = self.bash("pre-commit.mjs", "git -C . commit -m x")
        self.assertEqual(answer["permissionDecision"], "deny")
        self.assertIn("broken", answer["permissionDecisionReason"])

    def test_german_key_of_version_1(self) -> None:
        self.config({"vor_commit": f'"{sys.executable}" -c "import sys; sys.exit(3)"'})
        self.assertEqual(self.bash("pre-commit.mjs", "git commit -m x")["permissionDecision"], "deny")

    def test_other_commands_untouched(self) -> None:
        self.config({"pre_commit": f'"{sys.executable}" -c "import sys; sys.exit(1)"'})
        self.assertIsNone(self.bash("pre-commit.mjs", "git status"))

    def test_broken_config_lets_through(self) -> None:
        (self.project / ".claude" / "workflow.json").write_text("{broken", encoding="utf-8")
        self.assertIsNone(self.bash("pre-commit.mjs", "git commit -m x"))


class CheckRules(Base):
    def file(self, name: str, content: str = "x = 1\n") -> Path:
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def tool(self, name: str, tool_input: dict, **more: str) -> dict | None:
        return self.call("check-rules.mjs", {"hook_event_name": "PreToolUse", "cwd": str(self.project),
                                             "tool_name": name, "tool_input": tool_input, **more})

    def edit(self, file: Path, old: str, new: str, **more: str) -> dict | None:
        return self.tool("Edit", {"file_path": str(file), "old_string": old, "new_string": new}, **more)

    def assertStopped(self, answer: dict | None, hint: object = None) -> None:
        self.assertIsNotNone(answer, hint)
        self.assertEqual(answer["permissionDecision"], "deny", hint)

    def test_own_files_stopped(self) -> None:
        for name in ("eslint.config.js", "eslint.config.base.mjs", ".eslintrc", ".eslintrc.json", ".eslintignore",
                     "ruff.toml", ".ruff.toml", "mypy.ini", ".mypy.ini", "package/ruff.toml"):
            file = self.file(name)
            self.assertStopped(self.edit(file, "x = 1", "x = 2"), name)
            self.assertStopped(self.tool("Write", {"file_path": str(file), "content": ""}), name)

    def test_creating_new_allowed(self) -> None:
        self.assertIsNone(self.tool("Write", {"file_path": str(self.project / "ruff.toml"), "content": "x"}))
        self.assertIsNone(self.bash("check-rules.mjs", "echo x > ruff.toml"))

    def test_other_files_free(self) -> None:
        for name in ("app.py", "vite.config.ts", "tsconfig.json", "ruff.toml.md", "eslint.config.md"):
            self.assertIsNone(self.edit(self.file(name), "x = 1", "x = 2"), name)

    def test_pyproject_only_the_check_part(self) -> None:
        file = self.file("pyproject.toml", '[project]\nversion = "1"\n\n[tool.ruff.lint]\nselect = [\n  "E",\n]\n\n[tool.pytest]\na = 1\n')
        self.assertStopped(self.edit(file, '  "E",\n', ""))
        self.assertStopped(self.edit(file, "[tool.ruff.lint]", "[tool.other]"))
        self.assertIsNone(self.edit(file, 'version = "1"', 'version = "2"'))
        self.assertIsNone(self.edit(file, "a = 1", "a = 2"))
        self.assertIsNone(self.edit(file, "[tool.pytest]", "[tool.pytest]\n# comment"))
        self.assertStopped(self.tool("Write", {"file_path": str(file), "content": "[project]\n"}))
        self.assertStopped(self.tool("MultiEdit", {"file_path": str(file), "edits": [
            {"old_string": "a = 1", "new_string": "a = 2"}, {"old_string": '"E"', "new_string": '"F"'}]}))

    def test_pyproject_dotted_keys(self) -> None:
        file = self.file("pyproject.toml", "[tool]\nmypy.strict = true\nother.x = 1\n")
        self.assertStopped(self.edit(file, "strict = true", "strict = false"))
        self.assertIsNone(self.edit(file, "x = 1", "x = 2"))

    def test_pyproject_without_check_part_may_get_one(self) -> None:
        file = self.file("pyproject.toml", "[project]\n")
        self.assertIsNone(self.edit(file, "[project]", "[tool.ruff]\n[project]"))

    def test_windows_line_ends(self) -> None:
        file = self.project / "pyproject.toml"
        file.write_bytes(b"[tool.mypy]\r\nstrict = true\r\nx = 1\r\n")
        self.assertStopped(self.edit(file, "strict = true\nx = 1", "x = 1"))

    def test_package_json(self) -> None:
        file = self.file("package.json", '{"version": "1", "eslintConfig": {"rules": {"eqeqeq": "error"}}}')
        self.assertStopped(self.edit(file, '"error"', '"off"'))
        self.assertIsNone(self.edit(file, '"1"', '"2"'))

    def test_setup_cfg_not_twice_with_workflow(self) -> None:
        file = self.file("setup.cfg", "[mypy]\nstrict = true\n")
        self.assertStopped(self.edit(file, "true", "false"))
        # The Workflow plugin locks setup.cfg for its roles itself, ruff.toml it does not.
        for role in ("workflow:implementer", "workflow-game:godot"):
            self.assertIsNone(self.edit(file, "true", "false", agent_type=role), role)
            self.assertStopped(self.edit(self.file("ruff.toml"), "x = 1", "x = 2", agent_type=role), role)

    def test_bash_writes(self) -> None:
        self.file("ruff.toml")
        self.file("package/mypy.ini")
        for command in ("sed -i 's|a;b|c|' ruff.toml", "sed -E -i.bak s/a/b/ ./ruff.toml", "echo x > ruff.toml",
                        "echo x >>ruff.toml", "echo x | tee -a ruff.toml", "git rm ruff.toml", "mv ruff.toml old.toml",
                        "cp new.toml ruff.toml", "cd package && rm -f mypy.ini", "cat > 'ruff.toml' <<EOF\nx\nEOF",
                        "perl -pi -e s/a/b/ ruff.toml", "ls 2>&1; truncate -s0 ruff.toml"):
            self.assertStopped(self.bash("check-rules.mjs", command), command)

    def test_bash_reads(self) -> None:
        self.file("ruff.toml")
        for command in ("cat ruff.toml", "ruff check --config ruff.toml . > report.txt", "sed -n 1,5p ruff.toml",
                        "cp ruff.toml backup.toml", "grep x ruff.toml 2>&1", "git add ruff.toml",
                        "git commit -m 'rm ruff.toml'", "cat > a.sh <<'EOF'\nrm ruff.toml\nEOF"):
            self.assertIsNone(self.bash("check-rules.mjs", command), command)

    def powershell(self, command: str) -> dict | None:
        return self.tool("PowerShell", {"command": command, "description": "x"})

    def test_powershell_writes(self) -> None:
        self.file("ruff.toml")
        self.file("package/mypy.ini")
        for command in ("Set-Content ruff.toml 'x'", "Set-Content -Path .\\ruff.toml -Value x -Encoding utf8",
                        "set-content -value x -literalpath 'ruff.toml'", "'x' | Out-File -FilePath ruff.toml",
                        "(Get-Content ruff.toml) -replace '80','200' | Set-Content ruff.toml", "'x' > ruff.toml",
                        "'x' >> .\\ruff.toml", "Remove-Item ruff.toml -Force", "del a.txt, ruff.toml", "rm ruff.toml",
                        "Move-Item ruff.toml old.toml", "Rename-Item -Path ruff.toml -NewName old.toml",
                        "Copy-Item new.toml ruff.toml -Force", "copy -Destination ruff.toml -Path new.toml",
                        "Set-Location package; Remove-Item mypy.ini", "cd .\\package\ndel mypy.ini",
                        "if ($true) { Clear-Content package\\mypy.ini }", "$null = New-Item ruff.toml -Force",
                        "Set-Content `\n  ruff.toml x", "Set-Content -Path:ruff.toml x", "git rm ruff.toml",
                        "sed -i s/a/b/ ruff.toml", "@'\nx\n'@ | Set-Content ruff.toml",
                        "[IO.File]::WriteAllText('ruff.toml', $text)", "'x' | Tee-Object ruff.toml"):
            self.assertStopped(self.powershell(command), command)

    def test_powershell_reads(self) -> None:
        self.file("ruff.toml")
        for command in ("Get-Content ruff.toml", "ruff check --config .\\ruff.toml . > report.txt",
                        "Copy-Item ruff.toml backup.toml", "Copy-Item -Path ruff.toml -Destination backup.toml",
                        "Set-Content -Path notes.txt -Value ruff.toml", "Set-Content notes.txt 'ruff.toml'",
                        "Select-String x ruff.toml 2>&1", "git add ruff.toml", "git commit -m 'del ruff.toml'",
                        "@'\ndel ruff.toml\n'@ | Set-Content a.ps1", "[IO.File]::ReadAllText('ruff.toml')",
                        "New-Item mypy.ini", "Test-Path ruff.toml"):
            self.assertIsNone(self.powershell(command), command)

    def test_only_the_human_turns_it_off(self) -> None:
        file = self.file(".claude/workflow.json", '{"rtk": true}')
        for key in ("check_rules_guard", "pruefkonfig_schutz"):
            self.assertStopped(self.edit(file, "true", f'true, "{key}": false'), key)
        self.assertIsNone(self.edit(file, "true", "false"))

    def test_can_be_turned_off(self) -> None:
        file = self.file("ruff.toml")
        for key in ("check_rules_guard", "pruefkonfig_schutz"):
            self.config({key: False})
            self.assertIsNone(self.edit(file, "x = 1", "x = 2"), key)
            self.assertIsNone(self.bash("check-rules.mjs", "rm ruff.toml"), key)

    def test_own_error_lets_through(self) -> None:
        self.assertIsNone(self.edit(self.file("package.json", "{broken"), "broken", "x"))
        self.assertIsNone(self.call("check-rules.mjs", {}))
        self.assertIsNone(self.tool("Edit", {"file_path": 5}))


GIT = shutil.which("git")


@unittest.skipUnless(GIT, "git is not installed")
class BypassedChecks(Base):
    """Runs against a real repository: the hook reads the change from git."""

    def setUp(self) -> None:
        super().setUp()
        self.path = f"{self.path}{os.pathsep}{os.path.dirname(GIT)}"
        (self.project / ".git").rmdir()
        self.git("init", "-q")

    def git(self, *args: str) -> None:
        subprocess.run([GIT, "-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false", *args],
                       cwd=self.project, check=True, capture_output=True)

    def write(self, name: str, content: str) -> None:
        file = self.project / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content, encoding="utf-8")

    def base(self, **files: str) -> None:
        for name, content in files.items():
            self.write(name, content)
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", "base")

    def run_hook(self, command: str = "git commit -m x", **more: object) -> dict | None:
        run = subprocess.run(
            [NODE, str(ROOT / "hooks" / "bypassed-checks.mjs")], capture_output=True, text=True, timeout=60,
            input=json.dumps({"hook_event_name": "PreToolUse", "cwd": str(self.project), "tool_name": "Bash",
                              "tool_input": {"command": command}, **more}),
            env={**os.environ, "PATH": self.path})
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stderr, "")
        return json.loads(run.stdout) if run.stdout.strip() else None

    def places(self, command: str = "git commit -m x", **more: object) -> list[str]:
        answer = self.run_hook(command, **more)
        if answer is None:
            return []
        return [line[2:] for line in answer["hookSpecificOutput"]["additionalContext"].splitlines() if line.startswith("- ")]

    def staged(self, **files: str) -> list[str]:
        for name, content in files.items():
            self.write(name, content)
        self.git("add", "-A")
        return self.places()

    def test_reports_and_does_not_stop(self) -> None:
        self.base(**{"a.py": "x = 1\n"})
        self.write("a.py", "x = 1\nimport os  # noqa: F401\n")
        self.git("add", "-A")
        answer = self.run_hook()
        self.assertNotIn("permissionDecision", answer["hookSpecificOutput"])
        self.assertNotIn("decision", answer)
        self.assertEqual(answer["hookSpecificOutput"]["hookEventName"], "PreToolUse")
        self.assertIn("a.py:2 check silenced (noqa: F401)", answer["hookSpecificOutput"]["additionalContext"])
        self.assertIn("the reason", answer["hookSpecificOutput"]["additionalContext"])
        self.assertIn("a.py:2", answer["systemMessage"])

    def test_silenced_checkers(self) -> None:
        self.base()
        for name, line, marker in (
            ("a.py", "x = f()  # type: ignore[arg-type]", "type: ignore[arg-type]"),
            ("a.py", "# ruff: noqa", "ruff: noqa"), ("a.py", "x = 1  #noqa", "noqa"),
            ("a.py", "if x:  # pragma: no cover", "pragma: no cover"),
            ("a.ts", "// @ts-ignore", "@ts-ignore"), ("a.tsx", "{/* @ts-expect-error old */}", "@ts-expect-error"),
            ("a.js", "// eslint-disable-next-line no-console, eqeqeq -- why", "eslint-disable-next-line no-console, eqeqeq"),
            ("a.mjs", "/* eslint-disable */", "eslint-disable"), ("a.vue", "<!-- eslint-disable -->", "eslint-disable"),
            ("a.js", "/* istanbul ignore next */", "istanbul ignore next"),
        ):
            with self.subTest(line=line):
                self.assertEqual(self.staged(**{name: line + "\n"}), [f"{name}:1 check silenced ({marker})"])
                self.git("rm", "-qf", name)

    def test_skipped_tests(self) -> None:
        self.base()
        for name, line, text in (
            ("tests/a.py", "@pytest.mark.skipif(True, reason='x')", "test skipped (pytest.mark.skipif)"),
            ("test_a.py", "@unittest.skip('x')", "test skipped (@unittest.skip)"),
            ("test_a.py", "    self.skipTest('x')", "test skipped (.skipTest()"),
            ("a.test.ts", "it.skip('adds', () => {})", "test skipped (it.skip)"),
            ("a.spec.js", "xdescribe('adds', () => {})", "test skipped (xdescribe()"),
            ("a.spec.js", "test.only('adds', () => {})", "all other tests skipped (test.only)"),
            ("a.spec.js", "fit('adds', () => {})", "all other tests skipped (fit()"),
            ("a_test.go", "\tt.Skip(\"x\")", "test skipped (t.Skip()"),
            ("src/a.rs", "    #[ignore]", "test skipped (#[ignore)"),
            ("src/test/java/ATest.java", "  @Disabled(\"x\")", "test skipped (@Disabled)"),
        ):
            with self.subTest(line=line):
                self.assertEqual(self.staged(**{name: line + "\n"}), [f"{name}:1 {text}"])
                self.git("rm", "-qf", name)

    def test_no_false_hits(self) -> None:
        self.base()
        for name, line in (
            ("a.py", "x = '# noqa'"), ("a.py", "# the noqa markers are gone"), ("a.md", "Use # noqa and it.skip()"),
            ("a.js", "// recognises eslint-disable and @ts-ignore"),
            ("a.py", "model.fit(x)"), ("a.ts", "query.skip(10)"), ("a.test.ts", "const only = list.only(1)"),
            ("a.ts", 'const s = "// @ts-ignore"'), ("node_modules/a.js", "// eslint-disable"),
        ):
            with self.subTest(line=line):
                self.assertEqual(self.staged(**{name: line + "\n"}), [])
                self.git("rm", "-qf", name)

    def test_only_new_places_count(self) -> None:
        old = "a = 1\nimport os  # noqa: F401\nb = 2\nc = 3\n"
        self.base(**{"a.py": old, "test_a.py": "@pytest.mark.skip\ndef test_a():\n    pass\n"})
        for new in (old + "d = 4\n",                                                  # neighbour changed
                    old.replace("import os ", "import sys "),                          # line changed, marker kept
                    "import os  # noqa: F401\na = 1\nb = 2\nc = 3\n",                  # moved
                    old.replace("  # noqa: F401", "")):                                # removed
            with self.subTest(new=new):
                self.assertEqual(self.staged(**{"a.py": new}), [])
        self.assertEqual(self.staged(**{"a.py": old.replace("noqa: F401", "noqa")}), ["a.py:2 check silenced (noqa)"])
        self.git("checkout", "-q", "HEAD", "--", "a.py")
        self.git("mv", "a.py", "b.py")
        self.assertEqual(self.places(), [])

    def test_deleted_tests(self) -> None:
        body = "def test_{0}():\n    assert {0}\n\n\n"
        self.base(**{"tests/test_a.py": "".join(body.format(n) for n in "abc"), "tests/data.json": "{}\n",
                     "tests/a.test.ts": "it('adds', () => {})\n"})
        self.assertEqual(self.staged(**{"tests/test_a.py": body.format("a") + body.format("c")}),
                         ["tests/test_a.py:5 test deleted (test_b; line before the change)"])
        # Commented out is gone too; renamed or moved is not.
        self.assertEqual(self.staged(**{"tests/test_a.py": body.format("a") + "# def test_b():\n" + body.format("c")}),
                         ["tests/test_a.py:5 test deleted (test_b; line before the change)"])
        self.assertEqual(self.staged(**{"tests/test_a.py": body.format("a") + body.format("new") + body.format("c")}), [])
        self.assertEqual(self.staged(**{"tests/test_a.py": body.format("a") + body.format("c"),
                                        "tests/test_b.py": "import x\n" + body.format("b")}), [])
        self.git("reset", "-q", "--hard")
        self.git("rm", "-q", "tests/test_a.py", "tests/data.json")
        self.assertEqual(self.places(), ["tests/test_a.py test file deleted (3 tests)"])
        self.git("reset", "-q", "--hard")
        self.assertEqual(self.staged(**{"tests/a.test.ts": "it.skip('adds', () => {})\n"}),
                         ["tests/a.test.ts:1 test skipped (it.skip)"])

    def test_coverage_threshold(self) -> None:
        self.base(**{"pyproject.toml": "[tool.coverage.report]\nfail_under = 80\n", "ci.yml": "run: pytest --cov-fail-under=90\n",
                     "jest.config.js": "coverageThreshold: { global: { lines: 80, branches: 70 } }\n"})
        for name, new, expected in (
            ("pyproject.toml", "[tool.coverage.report]\nfail_under = 75.5\n", ["2 coverage threshold lowered (fail_under 80 -> 75.5)"]),
            ("pyproject.toml", "[tool.coverage.report]\n", ["2 coverage threshold removed (fail_under 80; line before the change)"]),
            ("pyproject.toml", "[tool.coverage.report]\n# fail_under = 80\n",
             ["2 coverage threshold removed (fail_under 80; line before the change)"]),
            ("pyproject.toml", "[tool.coverage.report]\nfail_under = 85\n", []),
            ("ci.yml", "run: pytest --cov-fail-under=60\n", ["1 coverage threshold lowered (fail_under 90 -> 60)"]),
            ("jest.config.js", "coverageThreshold: { global: { lines: 80, branches: 60 } }\n",
             ["1 coverage threshold lowered (branches 70 -> 60)"]),
        ):
            with self.subTest(new=new):
                self.assertEqual(self.staged(**{name: new}), [f"{name}:{e}" for e in expected])
                self.git("reset", "-q", "--hard")

    def test_staged_in_the_same_command(self) -> None:
        self.base(**{"a.py": "x = 1\n", "sub/b.py": "x = 1\n", "test_old.py": "def test_a():\n    pass\n"})
        self.write("a.py", "x = 1  # noqa\n")
        self.write("sub/b.py", "x = 1  # noqa\n")
        self.write("sub/new.py", "x = 1  # noqa\n")
        a, b, new = (f"{n}:1 check silenced (noqa)" for n in ("a.py", "sub/b.py", "sub/new.py"))
        gone = "test_old.py test file deleted (1 test)"
        for command, expected in (
            ("git commit -m x", []), ("git status", []),
            ("git add -A && git commit -m x", [a, b, new]), ("git add . 2>/dev/null; git commit -m x", [a, b, new]),
            ("cd sub && git add -A && git commit -m x", [a, b, new]), ("cd sub && git add . && git commit -m x", [b, new]),
            ("git -C sub add new.py && git -C sub commit -m x", [new]), ("git add -u && git commit -m x", [a, b]),
            ("git commit -am 'x y'", [a, b]), ("git commit -m a", []), ("git commit -m x a.py 2>&1", [a]),
            ("git add a.py && git commit -m \"$(cat <<'EOF'\ngit add -A\nEOF\n)\"", [a]),
            ("git rm -q test_old.py && git commit -m x", [gone]),
        ):
            with self.subTest(command=command):
                self.assertEqual(self.places(command), expected)
        for command, expected in (("git add .\\sub\\new.py; git.exe commit -m x", [new]),
                                  ("Set-Location sub; git add new.py, b.py; git commit -m x", [b, new])):
            with self.subTest(powershell=command):
                self.assertEqual(self.places(command, tool_name="PowerShell"), expected)

    def test_first_commit_and_merge(self) -> None:
        self.write("a.py", "x = 1  # noqa\n")
        self.assertEqual(self.places("git add a.py && git commit -m x"), ["a.py:1 check silenced (noqa)"])
        self.git("add", "-A")
        self.assertEqual(self.places(), ["a.py:1 check silenced (noqa)"])
        self.base()
        self.git("checkout", "-q", "-b", "other")
        self.base(**{"b.py": "x = 1  # noqa\n"})
        self.git("checkout", "-q", "-")
        self.git("merge", "-q", "--no-ff", "--no-commit", "other")
        self.assertEqual(self.places(), [])

    def test_long_list_is_cut(self) -> None:
        self.base()
        places = self.staged(**{"a.py": "x = 1  # noqa\n" * 30})
        self.assertEqual(len(places), 21)
        self.assertIn("10 more", places[-1])

    def test_can_be_turned_off(self) -> None:
        self.base()
        self.config({"bypass_hint": False})
        self.assertEqual(self.staged(**{"a.py": "x = 1  # noqa\n"}), [])

    def test_own_error_lets_through(self) -> None:
        self.assertIsNone(self.call("bypassed-checks.mjs", {}))
        self.path = str(self.bin)  # git not found
        self.assertIsNone(self.bash("bypassed-checks.mjs", "git commit -m x"))


class RepeatedError(Base):
    def setUp(self) -> None:
        super().setUp()
        self.session = f"test-{self.project.name}"

    def error(self, text: str, **more: object) -> dict | None:
        return self.call("repeated-error.mjs", {
            "hook_event_name": "PostToolUseFailure", "cwd": str(self.project), "session_id": self.session,
            "tool_name": "Bash", "tool_input": {"command": "x"}, "error": text, **more})

    def test_exactly_the_third_time(self) -> None:
        answers = [self.error(f"Exit code 1\n  File \"/a/b{n}/m.py\", line {n}\nValueError: broken in {n}.5s") for n in range(5)]
        self.assertEqual([a is not None for a in answers], [False, False, True, False, False])
        self.assertEqual(answers[2]["hookEventName"], "PostToolUseFailure")
        self.assertIn("daily:debugging", answers[2]["additionalContext"])

    def test_powershell_error(self) -> None:
        text = "Exit code 1\nfoo: The term 'foo' is not recognized as a name of a cmdlet, function, script file, or executable program."
        answers = [self.error(text, tool_name="PowerShell") for _ in range(3)]
        self.assertEqual([a is not None for a in answers], [False, False, True])

    def test_different_errors(self) -> None:
        # Same heading, same count at the end, another error: not the same.
        for name in ("a", "b", "c", "d"):
            self.assertIsNone(self.error(f"Exit code 1\nTraceback (most recent call last):\nKeyError: '{name}'\n1 failed in 0.1s"))

    def test_without_error_line_and_interruption(self) -> None:
        for _ in range(4):
            self.assertIsNone(self.error("Exit code 1"))
            self.assertIsNone(self.error("Exit code 1\nonly text"))
            self.assertIsNone(self.error("ValueError: x", is_interrupt=True))

    def test_per_session_and_role(self) -> None:
        for role in ("a", "b", "c"):
            self.assertIsNone(self.error("ValueError: x", agent_id=role))

    def test_can_be_turned_off_and_broken_input(self) -> None:
        self.assertIsNone(self.call("repeated-error.mjs", {}))
        for key in ("repeated_error_hint", "fehlerhinweis"):
            self.config({key: False})
            for _ in range(4):
                self.assertIsNone(self.error(f"ValueError: {key}"))


@unittest.skipIf(os.name == "nt", "the fake rtk is a shell script")
class Rtk(Base):
    def fake_rtk(self, code: int, output: str) -> None:
        file = self.bin / "rtk"
        file.write_text(f'#!/bin/sh\n[ "$1" = "rewrite" ] || exit 9\nprintf "%s" "{output}"\nexit {code}\n', encoding="utf-8")
        file.chmod(file.stat().st_mode | stat.S_IEXEC)

    def test_without_rtk_nothing(self) -> None:
        self.assertIsNone(self.bash("rtk.mjs", "git status"))

    def test_allows_and_rewrites(self) -> None:
        self.fake_rtk(0, "rtk git status")
        answer = self.bash("rtk.mjs", "git status")
        self.assertEqual(answer["permissionDecision"], "allow")
        self.assertEqual(answer["updatedInput"]["command"], "rtk git status")
        self.assertEqual(answer["updatedInput"]["description"], "x")

    def test_ask_rewrites_without_permission(self) -> None:
        self.fake_rtk(3, "rtk git push")
        answer = self.bash("rtk.mjs", "git push")
        self.assertNotIn("permissionDecision", answer)
        self.assertEqual(answer["updatedInput"]["command"], "rtk git push")

    def test_no_counterpart_or_deny(self) -> None:
        for code in (1, 2, 9):
            self.fake_rtk(code, "whatever")
            self.assertIsNone(self.bash("rtk.mjs", "ls"), code)

    def test_check_command_stays_unshortened(self) -> None:
        self.fake_rtk(0, "rtk pytest")
        self.config({"check_command": "python3 -m pytest", "pre_commit": "npm test"})
        self.assertIsNone(self.bash("rtk.mjs", "python3 -m pytest -q"))
        self.assertIsNone(self.bash("rtk.mjs", "npm test"))

    def test_check_command_german_key(self) -> None:
        self.fake_rtk(0, "rtk pytest")
        self.config({"pruefbefehl": "python3 -m pytest"})
        self.assertIsNone(self.bash("rtk.mjs", "python3 -m pytest -q"))

    def test_can_be_turned_off(self) -> None:
        self.fake_rtk(0, "rtk git status")
        self.config({"rtk": False})
        self.assertIsNone(self.bash("rtk.mjs", "git status"))

    def test_already_rtk(self) -> None:
        self.fake_rtk(0, "rtk rtk git status")
        self.assertIsNone(self.bash("rtk.mjs", "rtk git status"))


if __name__ == "__main__":
    unittest.main()
