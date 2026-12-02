#!/usr/bin/env python3
"""Looks for changes within a pull request's range that weaken checks.

Run in the project's root directory, on the state of the pull request:
    python3 weaknesses.py                       # range: branch-off from origin/main or main to HEAD
    python3 weaknesses.py --base release/5      # another main branch
    python3 weaknesses.py --test-commit 1a2b3c  # the test author's commit, otherwise searched automatically
    python3 weaknesses.py --pr-body body.md     # also check the pull request's body
    python3 weaknesses.py --json

Reported are:
  - test files changed after the test author's commit, and existing tests
    that were changed or deleted,
  - newly added markers that skip or narrow tests (skip, xfail, only …),
  - changed check configuration (pytest.ini, tox.ini, setup.cfg, conftest.py, configuration
    of vitest, jest, playwright, mocha, test sections in pyproject.toml, test commands in
    package.json, the project file .claude/workflow.json),
  - masked or narrowed check commands in CI files and package scripts (|| true,
    continue-on-error, --passWithNoTests, -k, --testNamePattern …),
  - a project check command that is chained or narrowed itself,
  - closing keywords in the pull request's body (closes #12, fixes #3).

Standard library only. Changes nothing.
Exit code 0: no weakening found. 1: weakenings found. 2: not checked (range
cannot be determined, no git, error). With 2 the report says "not checked", never "no weakening".
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import subprocess
import sys
from pathlib import Path

TEST_PATTERNS = [
    "tests/**", "test/**", "e2e/**", "**/tests/**", "**/test/**", "**/e2e/**", "**/__tests__/**",
    "**/test_*", "**/*_test.*", "**/*.test.*", "**/*.spec.*", "test_*",
]

CHECK_CONFIG = [
    "pytest.ini", "tox.ini", "setup.cfg", "conftest.py", "vitest.config.*", "vitest.workspace.*",
    "jest.config.*", "playwright.config.*", ".mocharc*", "karma.conf.*", "phpunit.xml*", ".coveragerc",
    ".claude/workflow.json",
]
CI_FILES = [".github/workflows/*", ".gitlab-ci.yml", "azure-pipelines.yml", "Jenkinsfile", ".circleci/*",
            "Makefile", "justfile", "noxfile.py", "package.json"]

SKIP_MARKERS = [
    (re.compile(r"\.(skip|only)\s*\("), "skips or narrows tests (.skip / .only)"),
    (re.compile(r"\b(xit|xdescribe|xtest|fit|fdescribe)\s*\("), "skips or narrows tests"),
    (re.compile(r"@pytest\.mark\.(skip|skipif|xfail)\b"), "skips a test (pytest)"),
    (re.compile(r"\bpytest\.(skip|xfail)\s*\("), "skips a test (pytest)"),
    (re.compile(r"@unittest\.(skip|skipIf|skipUnless|expectedFailure)\b"), "skips a test (unittest)"),
    (re.compile(r"\bself\.skipTest\s*\("), "skips a test (unittest)"),
    (re.compile(r"@(Disabled|Ignore)\b"), "skips a test (JUnit)"),
    (re.compile(r"\bt\.Skip(f|Now)?\s*\("), "skips a test (Go)"),
    (re.compile(r"#\[ignore\]"), "skips a test (Rust)"),
    (re.compile(r"\[(Ignore|Skip)(\(|\])"), "skips a test (.NET)"),
    (re.compile(r"\bpending\s*\("), "marks a test as pending"),
]
MASKED = [
    (re.compile(r"\|\|\s*(true|exit\s+0|:)\b"), "failure is swallowed (|| true)"),
    (re.compile(r"continue-on-error:\s*true"), "failure of the step is ignored (continue-on-error)"),
    (re.compile(r"--passWithNoTests|--pass-with-no-tests"), "passes even without tests"),
    (re.compile(r"--testNamePattern|--testPathPattern|--grep\b|\s-t\s+\S"), "narrows the tests"),
    (re.compile(r"\bpytest\b[^\n]*\s-k\s"), "narrows the tests (pytest -k)"),
    (re.compile(r"--deselect|--ignore[= ]"), "excludes tests"),
    (re.compile(r"\bset\s+\+e\b"), "errors in the script are ignored (set +e)"),
    (re.compile(r"^\s*if:\s*(false|\$\{\{\s*false\s*\}\})", re.M), "step is never run"),
    (re.compile(r"--cov-fail-under[= ]0\b|fail_under\s*=\s*0\b"), "minimum coverage set to 0"),
]
PYPROJECT_TEST = re.compile(r"pytest|addopts|testpaths|coverage|fail_under|filterwarnings")
CLOSING = re.compile(
    r"\b(close[sd]?|fix(e[sd])?|resolve[sd]?)\s*:?\s+((?:[\w.-]+/[\w.-]+)?#\d+|https://github\.com/\S+/issues/\d+)",
    re.IGNORECASE)
CHAINED = re.compile(r"\|\||&&|;|\||&")
NARROWED = re.compile(r"\s-k\s|--testNamePattern|--passWithNoTests|--deselect|\s-t\s")


class NotChecked(Exception):
    pass


def git(*args: str) -> str:
    run = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if run.returncode != 0:
        raise NotChecked(f"git {' '.join(args[:3])} failed: {run.stderr.strip()[:200]}")
    return run.stdout


def matches(path: str, patterns: list[str]) -> bool:
    for m in patterns:
        if fnmatch.fnmatchcase(path, m) or fnmatch.fnmatchcase(Path(path).name, m):
            return True
        if m.startswith("**/") and fnmatch.fnmatchcase(path, m[3:]):
            return True
    return False


def config() -> dict:
    file = Path(".claude/workflow.json")
    if not file.exists():
        return {}
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def find_base(given: str | None) -> str:
    candidates = [given] if given else ["origin/main", "main", "origin/master", "master"]
    for name in candidates:
        run = subprocess.run(["git", "merge-base", name, "HEAD"], capture_output=True, text=True)
        if run.returncode == 0 and run.stdout.strip():
            return run.stdout.strip()
    raise NotChecked(f"The branch-off from {' / '.join(candidates)} cannot be determined. Pass it with --base.")


def added_lines(base: str, until: str, path: str) -> list[tuple[int, str]]:
    """New lines with their number in the new state."""
    result, line = [], 0
    for text in git("diff", "-U0", "--no-color", f"{base}..{until}", "--", path).splitlines():
        head = re.match(r"^@@ -\S+ \+(\d+)(?:,\d+)? @@", text)
        if head:
            line = int(head.group(1))
        elif text.startswith("+") and not text.startswith("+++"):
            result.append((line, text[1:]))
            line += 1
    return result


def changed_lines(base: str, path: str) -> list[str]:
    return [t[1:] for t in git("diff", "-U0", "--no-color", f"{base}..HEAD", "--", path).splitlines()
            if t[:1] in "+-" and not t.startswith(("+++", "---"))]


def find_test_commit(base: str, tests: list[str]) -> str | None:
    for sha in git("rev-list", "--reverse", f"{base}..HEAD").split():
        files = [d for d in git("diff-tree", "--no-commit-id", "--name-only", "-r", sha).split("\n") if d]
        if files and all(matches(d, tests) for d in files):
            return sha
    return None


def json_scripts(content: str) -> dict:
    try:
        data = json.loads(content)
        scripts = data.get("scripts", {}) if isinstance(data, dict) else {}
        return scripts if isinstance(scripts, dict) else {}
    except json.JSONDecodeError:
        return {}


def check(given_base: str | None, test_commit: str | None, pr_body: str | None) -> dict:
    if git("rev-parse", "--is-inside-work-tree").strip() != "true":
        raise NotChecked("Not a git repository.")
    base = find_base(given_base)
    k = config()
    write_paths = k.get("write_paths") or k.get("schreibpfade") or {}
    tests = write_paths.get("tests") or TEST_PATTERNS
    findings: list[dict] = []

    def finding(kind: str, file: str, line: int | None, what: str, proposal: str) -> None:
        findings.append({"id": f"W-{len(findings) + 1:02d}", "kind": kind, "file": file, "line": line, "what": what,
                         "proposal": proposal})

    status = [z.split("\t") for z in git("diff", "--name-status", f"{base}..HEAD").splitlines() if z]
    changed = {parts[-1]: parts[0][0] for parts in status}

    if test_commit:
        test_commit = git("rev-parse", test_commit).strip()
    else:
        test_commit = find_test_commit(base, tests)

    # 1. Tests changed after the test commit, or existing tests changed.
    for file, kind in changed.items():
        if not matches(file, tests):
            continue
        if test_commit:
            later = git("log", "--format=%h", f"{test_commit}..HEAD", "--", file).split()
            if later:
                finding("rule", file, None, f"test changed after the test author's commit ({', '.join(later[:5])})",
                        "Undo the change or have the test-author rewrite it with a reason.")
                continue
        if kind in "MD" and subprocess.run(["git", "cat-file", "-e", f"{base}:{file}"], capture_output=True).returncode == 0:
            finding("rule", file, None, "existing test changed" if kind == "M" else "existing test deleted",
                    "Check whether the change weakens a criterion; otherwise undo it.")

    # 2. New skip and narrowing markers in test files.
    for file, kind in changed.items():
        if kind == "D" or not matches(file, tests):
            continue
        for number, text in added_lines(base, "HEAD", file):
            for pattern, what in SKIP_MARKERS:
                if pattern.search(text):
                    finding("rule", file, number, f"new marker: {what}", "Remove the marker or justify it as a finding.")
                    break

    # 3. Changed check configuration.
    for file, kind in changed.items():
        if matches(file, CHECK_CONFIG):
            finding("rule", file, None, "check configuration changed", "Have the change justified on its own; otherwise undo it.")
        elif Path(file).name == "pyproject.toml" and any(PYPROJECT_TEST.search(z) for z in changed_lines(base, file)):
            finding("rule", file, None, "test or coverage section in pyproject.toml changed",
                    "Have the change justified on its own; otherwise undo it.")
        if Path(file).name == "package.json" and kind != "D":
            old = subprocess.run(["git", "show", f"{base}:{file}"], capture_output=True, text=True, encoding="utf-8").stdout
            new = git("show", f"HEAD:{file}")
            before, after = json_scripts(old), json_scripts(new)
            for name in sorted(set(before) | set(after)):
                if "test" in name.lower() and before.get(name) != after.get(name):
                    finding("rule", file, None, f"test command scripts.{name} changed: {before.get(name)!r} → {after.get(name)!r}",
                            "Have the change justified on its own; otherwise undo it.")

    # 4. Masked or narrowed check commands in CI files and scripts.
    for file, kind in changed.items():
        if kind == "D" or not matches(file, CI_FILES):
            continue
        for number, text in added_lines(base, "HEAD", file):
            for pattern, what in MASKED:
                if pattern.search(text):
                    finding("rule", file, number, f"check command weakened: {what}", "Undo the line.")
                    break

    # 5. The project's check command itself.
    command = k.get("check_command") or k.get("pruefbefehl")
    if isinstance(command, str) and command.strip():
        if CHAINED.search(command) or NARROWED.search(command):
            finding("rule", ".claude/workflow.json", None, f"The project's check command is chained or narrowed: {command}",
                    "Enter a single, complete check command (the human's decision).")

    # 6. Closing keywords in the pull request's body.
    if pr_body is not None:
        for number, text in enumerate(pr_body.splitlines(), start=1):
            match = CLOSING.search(text)
            if match:
                finding("rule", "pull request body", number, f"closing keyword: {match.group(0)}",
                        "Replace with a reference without keyword (for example \"Part of #12\").")

    return {"base": base[:12], "test_commit": test_commit[:12] if test_commit else None,
            "result": "weakenings found" if findings else "no weakening", "findings": findings}


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--base", help="main branch the pull request branches off from")
    a.add_argument("--test-commit", help="the test author's commit")
    a.add_argument("--pr-body", help="file with the pull request's body")
    a.add_argument("--json", action="store_true")
    args = a.parse_args()
    try:
        text = Path(args.pr_body).read_text(encoding="utf-8") if args.pr_body else None
        result = check(args.base, args.test_commit, text)
    except (NotChecked, OSError, UnicodeDecodeError) as error:
        result = {"result": "not checked", "reason": str(error), "findings": []}
    except Exception as error:  # noqa: BLE001 - any crash means "not checked", never "no weakening"
        result = {"result": "not checked", "reason": f"error in the script: {error}", "findings": []}

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Weakenings: {result['result']}")
        if result.get("reason"):
            print(f"  Reason: {result['reason']}")
        if result.get("base"):
            print(f"  Range: {result['base']}..HEAD, test commit: {result.get('test_commit') or 'not found'}")
        for f in result["findings"]:
            place = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
            print(f"  {f['id']} [{f['kind']}] {place}: {f['what']}. {f['proposal']}")
    return {"no weakening": 0, "weakenings found": 1}.get(result["result"], 2)


if __name__ == "__main__":
    sys.exit(main())
