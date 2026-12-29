#!/usr/bin/env python3
"""Search the whole git history with gitleaks and report only file and commit.

    python3 tools/secret_report.py <path-to-gitleaks>

The value of a finding never appears: gitleaks runs with full redaction, its own output is
suppressed, and from its report only file, commit and rule are read. The report lies in a throwaway
folder and is deleted afterwards. Comments such as `gitleaks:allow` in the code do not count;
a checked false positive belongs in .gitleaks.toml with a reason, where a review sees it.

Exit code 0: no finding. 1: findings. 2: not checked (gitleaks missing or aborted), never "clean".
Standard library only.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOUND = 10  # own exit code, so that a finding differs from an error of gitleaks (1)


def not_checked(reason: str) -> int:
    print(f"Not checked: {reason}", file=sys.stderr)
    return 2


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    git = subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=ROOT, capture_output=True, text=True)
    if git.stdout.strip() != "false":
        return not_checked("the history is incomplete (shallow clone) or this is no git repository.")
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "report.json"
        try:
            run = subprocess.run([sys.argv[1], "git", "--log-opts=--all", "--redact=100", "--no-banner",
                                  "--ignore-gitleaks-allow", f"--exit-code={FOUND}", "--report-format=json",
                                  f"--report-path={report}", str(ROOT)], capture_output=True, text=True)
        except OSError as error:
            return not_checked(f"gitleaks does not start ({type(error).__name__}).")
        if run.returncode not in (0, FOUND):
            return not_checked(f"gitleaks aborted with exit code {run.returncode}.")
        try:
            findings = json.loads(report.read_text(encoding="utf-8")) or []
            places = sorted({(f["File"], f["Commit"], f["RuleID"]) for f in findings})
        except (OSError, ValueError, KeyError, TypeError):
            return not_checked("the report of gitleaks is missing or not readable.")
    if run.returncode == 0 and not places:
        print("No secrets found in the whole history.")
        return 0
    if not places:
        return not_checked("gitleaks reports findings, but the report is empty.")
    for file, commit, rule in places:
        print(f"{file}  commit {commit}  ({rule})")
    print(f"\n{len(places)} places. If a key is real: renew it at the provider, do not rewrite the history.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
