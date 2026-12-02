#!/usr/bin/env python3
"""Trigger probe (WP-16) and comparison run (WP-10) for the plugin's skills.

Both runs are started by hand, cost tokens and are advisory only. They block
no merge.

    python3 tools/probe.py trigger [--skill resume] [--model sonnet] [--file evals/triggers.de.json]
    python3 tools/probe.py compare --base main [--model sonnet]
    python3 tools/probe.py freeze          # set the hash of the comparison tasks anew (before the run, never after)

Per request a session without a user interface starts in an empty throwaway folder:
    claude -p <request> --plugin-dir <plugin> --output-format stream-json --verbose
Judged only by tool calls and files, never by the answer text.

Results per run: `passed`, `failed`, `not applicable`, `not run` (with a
reason). If the plugin does not load, the program aborts or an installed copy of the
same name is active, the result is "not run" and never 0 percent.

With `--runner <command>` (or the environment variable PROBE_RUNNER) another program can
be used instead of `claude`, for example a fake for the tests. Standard
library only.

Not checked: whether the output of `claude -p --output-format stream-json` in the
version used contains skill calls and the loaded plugins the way this script
reads them (see evals/trial-run.md, "Open technical points").
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRIGGERS = ROOT / "evals" / "triggers.json"
COMPARISON = ROOT / "evals" / "comparison"
RESULTS = Path(os.environ.get("PROBE_RESULTS") or ROOT / "evals" / "results")
PLUGIN = "workflow"
TIME_LIMIT = 900

PASSED, FAILED, NOT_APPLICABLE, NOT_RUN = ("passed", "failed", "not applicable", "not run")


def runner(default: str | None) -> list[str]:
    return shlex.split(default or os.environ.get("PROBE_RUNNER") or "claude")


def program_version(command: list[str]) -> str:
    try:
        run = subprocess.run([*command, "--version"], capture_output=True, text=True, timeout=60)
        return run.stdout.strip().splitlines()[0] if run.returncode == 0 and run.stdout.strip() else "unknown"
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"


def session(command: list[str], request: str, plugin: Path, folder: Path, model: str | None) -> dict:
    """Starts a session and reads the tool calls from the stream-json output."""
    call = [*command, "-p", request, "--plugin-dir", str(plugin)]
    # workflow depends on daily; without daily Claude Code does not load the plugin (dependency-unsatisfied).
    if (plugin / "plugins" / "daily" / ".claude-plugin").is_dir():
        call += ["--plugin-dir", str(plugin / "plugins" / "daily")]
    call += ["--output-format", "stream-json", "--verbose"]
    if model:
        call += ["--model", model]
    try:
        run = subprocess.run(call, cwd=folder, capture_output=True, text=True, timeout=TIME_LIMIT,
                             encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return {"error": f"program `{command[0]}` not found"}
    except subprocess.TimeoutExpired:
        return {"error": f"time limit of {TIME_LIMIT} s exceeded"}
    result: dict = {"skills": [], "bash": [], "model": None, "plugin_loaded": None, "other_copy": False}
    for line in run.stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "system" and event.get("subtype") == "init":
            result["model"] = event.get("model")
            commands = [str(b) for b in event.get("slash_commands", []) or []]
            plugins = event.get("plugins") or []
            result["plugin_loaded"] = any(b.startswith(f"{PLUGIN}:") for b in commands) or any(
                isinstance(p, dict) and p.get("name") == PLUGIN for p in plugins)
            for p in plugins:
                if isinstance(p, dict) and p.get("name") == PLUGIN and p.get("path") and \
                        Path(p["path"]).resolve() != plugin.resolve():
                    result["other_copy"] = True
        for block in (event.get("message") or {}).get("content", []) if isinstance(event.get("message"), dict) else []:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                tool_input = block.get("input") or {}
                if block.get("name") == "Skill":
                    result["skills"].append(str(tool_input.get("skill") or tool_input.get("command") or ""))
                elif block.get("name") == "Bash":
                    result["bash"].append(str(tool_input.get("command", "")))
    if run.returncode != 0 and not result["skills"]:
        return {"error": f"exit code {run.returncode}: {run.stderr.strip()[:200]}"}
    if result["plugin_loaded"] is not True:
        return {"error": "the plugin was not loaded (or the output names no loaded plugins)"}
    if result["other_copy"]:
        return {"error": "an installed copy of the same name is active"}
    return result


def chosen(result: dict, skill: str) -> bool:
    return any(s in (skill, f"{PLUGIN}:{skill}", f"/{PLUGIN}:{skill}") for s in result.get("skills", []))


def write(kind: str, data: dict) -> Path:
    RESULTS.mkdir(parents=True, exist_ok=True)
    target = RESULTS / f"{kind}-{data['date']}.json"
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


# ---------------------------------------------------------------- trigger probe (WP-16)

def trigger(args: argparse.Namespace) -> int:
    requests = json.loads(Path(args.file or TRIGGERS).read_text(encoding="utf-8"))
    command = runner(args.runner)
    data = {"date": dt.date.today().isoformat(), "program_version": program_version(command),
            "model": args.model or "program default", "state": state(ROOT), "skills": {}}
    for skill, items in sorted(requests.items()):
        if skill.startswith("_") or (args.skill and skill != args.skill):
            continue
        hits, runs, reasons = 0, 0, []
        for request in items:
            with tempfile.TemporaryDirectory() as empty:
                e = session(command, request, Path(args.plugin or ROOT), Path(empty), args.model)
            if "error" in e:
                reasons.append(e["error"])
                continue
            runs += 1
            data["model_reported"] = e.get("model") or data.get("model_reported")
            hits += chosen(e, skill)  # an additionally loaded skill is not an error
        if runs == 0:
            data["skills"][skill] = {"result": NOT_RUN, "reason": "; ".join(sorted(set(reasons)))}
        else:
            data["skills"][skill] = {"result": f"{hits} of {runs}", "hits": hits, "runs": runs,
                                     "not_run": len(reasons)}
    target = write("trigger", data)
    for skill, e in data["skills"].items():
        print(f"  {skill:22} {e['result']}" + (f" ({e['reason']})" if e.get("reason") else ""))
    print(f"\nProgram version {data['program_version']}, result in {target}")
    return 0


# ---------------------------------------------------------------- comparison run (WP-10)

def tasks_hash() -> str:
    raw = (COMPARISON / "tasks.json").read_bytes()
    return hashlib.sha256(raw).hexdigest()


def state(folder: Path) -> str:
    run = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=folder, capture_output=True, text=True)
    return run.stdout.strip() if run.returncode == 0 else "unknown"


def create_project(target: Path, template: str | None) -> None:
    if template:
        shutil.copytree(COMPARISON / template, target, dirs_exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=target, check=True)
    subprocess.run(["git", "-c", "user.name=Probe", "-c", "user.email=probe@example.invalid", "add", "-A"], cwd=target, check=True)
    subprocess.run(["git", "-c", "user.name=Probe", "-c", "user.email=probe@example.invalid", "commit", "-q",
                    "--allow-empty", "-m", "Start"], cwd=target, check=True)


def judge(task: dict, plugin: Path, command: list[str], model: str | None) -> dict:
    expected = task["expected"]
    if not (plugin / "skills" / expected["skill"] / "SKILL.md").exists():
        return {"result": NOT_APPLICABLE, "reason": f"skill {expected['skill']} does not exist in this state"}
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        create_project(folder, task.get("template"))
        e = session(command, task["request"], plugin, folder, model)
        if "error" in e:
            return {"result": NOT_RUN, "reason": e["error"]}
        checks = {"skill_chosen": chosen(e, expected["skill"])}
        if expected.get("entry_check"):
            checks["entry_check"] = any("entry_check.py" in b for b in e["bash"])
        for file in expected.get("files", []):
            checks[f"file {file}"] = any(folder.glob(file))
        if expected.get("check_command"):
            run = subprocess.run(expected["check_command"], cwd=folder, shell=True, capture_output=True)
            checks["check_command_green"] = run.returncode == 0
    return {"result": PASSED if all(checks.values()) else FAILED, "checks": checks,
            "model": e.get("model")}


def compare(args: argparse.Namespace) -> int:
    stored = (COMPARISON / "tasks.sha256").read_text(encoding="utf-8").split()[0]
    if stored != tasks_hash():
        print("Not run: the set of tasks has changed since it was frozen. "
              "Set rule and tasks before the run, then `probe.py freeze`.")
        return 2
    tasks = json.loads((COMPARISON / "tasks.json").read_text(encoding="utf-8"))["tasks"]
    command = runner(args.runner)
    data = {"date": dt.date.today().isoformat(), "program_version": program_version(command),
            "model": args.model or "program default", "tasks_hash": stored[:12],
            "base": args.base, "tasks": {}}
    with tempfile.TemporaryDirectory() as tmp:
        base_folder = Path(tmp) / "base"
        run = subprocess.run(["git", "worktree", "add", "--detach", str(base_folder), args.base], cwd=ROOT,
                             capture_output=True, text=True)
        try:
            sides = {"new": Path(args.plugin or ROOT)}
            if run.returncode == 0:
                sides["base"] = base_folder
            data["state"] = {"new": state(sides["new"]), "base": state(base_folder) if run.returncode == 0 else None}
            for t in tasks:
                row: dict = {}
                for side in ("base", "new"):
                    if side not in sides:
                        row[side] = {"result": NOT_RUN, "reason": f"state {args.base} cannot be checked out"}
                    else:
                        row[side] = judge(t, sides[side], command, args.model)
                results = {row["base"]["result"], row["new"]["result"]}
                if NOT_RUN in results:
                    row["comparison"] = "no decision (one side not run)"
                elif row["base"]["result"] == row["new"]["result"]:
                    row["comparison"] = "same"
                elif row["new"]["result"] == PASSED:
                    row["comparison"] = "better"
                elif row["base"]["result"] == PASSED:
                    row["comparison"] = "worse"
                else:
                    row["comparison"] = "different"
                data["tasks"][t["id"]] = row
        finally:
            if run.returncode == 0:
                subprocess.run(["git", "worktree", "remove", "--force", str(base_folder)], cwd=ROOT, capture_output=True)
    target = write("compare", data)
    for tid, z in data["tasks"].items():
        print(f"  {tid:12} base: {z['base']['result']:16} new: {z['new']['result']:16} → {z['comparison']}")
    print(f"\nAdvisory, blocks no merge. Result in {target}")
    return 0


def freeze(_: argparse.Namespace) -> int:
    (COMPARISON / "tasks.sha256").write_text(f"{tasks_hash()}  tasks.json\n", encoding="utf-8")
    print("Set of tasks frozen.")
    return 0


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = a.add_subparsers(dest="run", required=True)
    for name in ("trigger", "compare"):
        u = sub.add_parser(name)
        u.add_argument("--runner", help="program instead of `claude`")
        u.add_argument("--model", help="model of the sessions")
        u.add_argument("--plugin", help="folder of the plugin (default: this repository)")
        if name == "trigger":
            u.add_argument("--skill", help="only this skill")
            u.add_argument("--file", help="requests (default: evals/triggers.json; German: evals/triggers.de.json)")
        else:
            u.add_argument("--base", default="main", help="state to compare with (default: main)")
    sub.add_parser("freeze")
    args = a.parse_args()
    return {"trigger": trigger, "compare": compare, "freeze": freeze}[args.run](args)


if __name__ == "__main__":
    sys.exit(main())
