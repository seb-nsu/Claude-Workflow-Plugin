#!/usr/bin/env python3
"""Check skills, hooks and MCP of every plugin for security patterns with SkillSpector.

    python3 tools/plugin_scan.py [--report <folder>] -- <command that starts skillspector>

Per plugin only the shipped files (tools/version.py) are copied to a throwaway folder and scanned
there, always with --no-llm, so without a model and without sending file contents. SkillSpector would
look up package names at OSV.dev; an empty local database switches that off. The CI also takes the
network away from the run (.github/workflows/plugin-scan.yml).

Shown are severity, rule, file and line, never the text found. Exit code 0: nothing from HIGH
upwards. 1: findings from HIGH upwards. 2: not checked (program missing, aborted, unusable report).
An incomplete analysis is named and does not count as clean. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import version  # noqa: E402

BLOCKS = {"HIGH", "CRITICAL"}
TIME_LIMIT = 1200


def targets() -> dict[str, list[str]]:
    """Shipped files per plugin; the Workflow plugin is everything outside plugins/."""
    result: dict[str, list[str]] = {}
    for path in version.git("ls-files").splitlines():
        if version.shipped(path) and (ROOT / path).is_file():
            parts = path.split("/")
            result.setdefault(parts[1] if parts[0] == "plugins" else "workflow", []).append(path)
    return result


def scan(command: list[str], name: str, files: list[str], work: Path, report: Path) -> dict:
    folder = work / name
    for path in files:
        end = folder / (path.split("/", 2)[2] if path.startswith("plugins/") else path)
        end.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, end)
    (work / "osv").mkdir(exist_ok=True)
    env = {**os.environ, "SKILLSPECTOR_OSV_DB_PATH": str(work / "osv"), "LANGSMITH_TRACING": "false",
           "LANGCHAIN_TRACING_V2": "false"}
    try:
        run = subprocess.run([*command, "scan", str(folder), "--no-llm", "--format", "json", "--output", str(report)],
                             capture_output=True, text=True, env=env, timeout=TIME_LIMIT)
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"error": type(error).__name__}
    if run.returncode not in (0, 1):  # 1 also means "risk found"
        return {"error": f"exit code {run.returncode}: {run.stderr.strip()[-300:]}"}
    try:
        data = json.loads(report.read_text(encoding="utf-8"))
        if data["execution_successful"] is not True or data["metadata"]["llm_requested"] is not False:
            return {"error": "the report does not confirm a finished run without a model"}
        issues = sorted((i["severity"], i["id"], i["location"]["file"], i["location"]["start_line"] or 0)
                        for i in data["issues"])
        complete = data["analysis_completeness"].get("is_complete") is True
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        return {"error": f"report not usable ({type(error).__name__})"}
    return {"issues": issues, "complete": complete}


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--report", help="keep the full reports in this folder (they contain the text found)")
    a.add_argument("command", nargs="+", help="command that starts skillspector")
    args = a.parse_args()
    blocked, errors = 0, 0
    with tempfile.TemporaryDirectory() as tmp:
        reports = Path(args.report or Path(tmp) / "reports").resolve()
        reports.mkdir(parents=True, exist_ok=True)
        for name, files in sorted(targets().items()):
            result = scan(args.command, name, files, Path(tmp) / "work", reports / f"{name}.json")
            if "error" in result:
                errors += 1
                print(f"{name}: not checked ({result['error']})")
                continue
            print(f"{name}: {len(files)} files, {len(result['issues'])} findings"
                  + ("" if result["complete"] else ", analysis incomplete"))
            for severity, rule, file, line in result["issues"]:
                print(f"  {severity:8} {rule:8} {file}:{line}")
                blocked += severity in BLOCKS
    print(f"\n{blocked} findings from HIGH upwards, {errors} plugins not checked.")
    return 2 if errors else 1 if blocked else 0


if __name__ == "__main__":
    sys.exit(main())
