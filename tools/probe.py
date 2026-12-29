#!/usr/bin/env python3
"""Trigger probe (WP-16) and comparison run (WP-10) for the plugin's skills.

Both runs are started by hand, cost tokens and are advisory only. They block
no merge.

    python3 tools/probe.py trigger --estimate    # number and cost of the sessions, starts nothing
    python3 tools/probe.py trigger [--skill resume] [--model sonnet] [--file evals/triggers.de.json]
                                   [--max-turns 3] [--max-budget-usd 0.50] [--fail-under 80]
    python3 tools/probe.py compare --base main [--model sonnet]
    python3 tools/probe.py freeze          # set the hash of the comparison tasks anew (before the run, never after)

Per request a session without a user interface starts in an empty throwaway folder:
    claude -p <request> --plugin-dir <plugin> --output-format stream-json --verbose
Judged only by tool calls and files, never by the answer text. A skill call that ended in an error
does not count. The trigger probe also asks near misses (`_near_misses` in the file): requests that
belong to a neighbouring skill, where the named skill must stay away. It needs only the choice of the
skill, so every session ends after a few turns and at a cost limit.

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

# Estimate of the cost, not a measurement: list prices in USD per million tokens (as of 2026-12-10) for
# writing the cache (5 minutes), reading it and output. Per session: one start that writes the context
# (program, skill list, role list), further turns that read it and add the text of the loaded skill.
PRICES = {"haiku": (0.125, 0.01, 0.50), "sonnet": (2.50, 0.10, 10.00), "opus": (5.00, 0.20, 20.00)}
CONTEXT, PER_TURN, OUTPUT = 45_000, 6_000, 700
MAX_TURNS, MAX_BUDGET = 3, 0.50

PASSED, FAILED, NOT_APPLICABLE, NOT_RUN = ("passed", "failed", "not applicable", "not run")


def runner(default: str | None) -> list[str]:
    return shlex.split(default or os.environ.get("PROBE_RUNNER") or "claude")


def program_version(command: list[str]) -> str:
    try:
        run = subprocess.run([*command, "--version"], capture_output=True, text=True, timeout=60)
        return run.stdout.strip().splitlines()[0] if run.returncode == 0 and run.stdout.strip() else "unknown"
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"


def session(command: list[str], request: str, plugin: Path, folder: Path, model: str | None,
            max_turns: int | None = None, max_budget: float | None = None) -> dict:
    """Starts a session and reads the tool calls from the stream-json output."""
    call = [*command, "-p", request, "--plugin-dir", str(plugin)]
    # workflow depends on daily; without daily Claude Code does not load the plugin (dependency-unsatisfied).
    if (plugin / "plugins" / "daily" / ".claude-plugin").is_dir():
        call += ["--plugin-dir", str(plugin / "plugins" / "daily")]
    call += ["--output-format", "stream-json", "--verbose"]
    if model:
        call += ["--model", model]
    if max_turns:
        call += ["--max-turns", str(max_turns)]
    if max_budget:
        call += ["--max-budget-usd", f"{max_budget:.2f}"]
    try:
        run = subprocess.run(call, cwd=folder, capture_output=True, text=True, timeout=TIME_LIMIT,
                             encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return {"error": f"program `{command[0]}` not found"}
    except subprocess.TimeoutExpired:
        return {"error": f"time limit of {TIME_LIMIT} s exceeded"}
    result: dict = {"skills": [], "bash": [], "model": None, "plugin_loaded": None, "other_copy": False,
                    "cost_usd": None}
    skill_calls: list[tuple[str | None, str]] = []
    failed_calls: set[str] = set()
    limit_reached = False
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
        if event.get("type") == "result":
            result["cost_usd"] = event.get("total_cost_usd")
            limit_reached = event.get("subtype") == "error_max_turns"
        for block in (event.get("message") or {}).get("content", []) if isinstance(event.get("message"), dict) else []:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                tool_input = block.get("input") or {}
                if block.get("name") == "Skill":
                    skill_calls.append((block.get("id"), str(tool_input.get("skill") or tool_input.get("command") or "")))
                elif block.get("name") == "Bash":
                    result["bash"].append(str(tool_input.get("command", "")))
            elif isinstance(block, dict) and block.get("type") == "tool_result" and block.get("is_error"):
                failed_calls.add(str(block.get("tool_use_id")))
    result["skills"] = [name for call_id, name in skill_calls if call_id is None or call_id not in failed_calls]
    # The turn limit is ours: without a skill call it is a miss, not an aborted run.
    if run.returncode != 0 and not result["skills"] and not limit_reached:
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

def estimate(sessions: int, args: argparse.Namespace) -> None:
    print(f"{sessions} sessions, at most {args.max_turns} turns each. Nothing was started.")
    for model, (write, read, output) in PRICES.items():
        further = args.max_turns - 1
        tokens_read = sum(CONTEXT + PER_TURN * turn for turn in range(further))
        one = ((CONTEXT + PER_TURN * further) * write + tokens_read * read + OUTPUT * args.max_turns * output) / 1e6
        print(f"  {model:7} about ${one * sessions:.2f} (${one:.3f} per session)")
    print(f"Cost limit: about ${args.max_budget_usd * sessions:.2f} (${args.max_budget_usd:.2f} per session). "
          "The estimate assumes list prices and token numbers from tools/probe.py; it is not measured.")


def trigger(args: argparse.Namespace) -> int:
    requests = json.loads(Path(args.file or TRIGGERS).read_text(encoding="utf-8"))
    chosen_skills = {skill: items for skill, items in sorted(requests.items())
                     if not skill.startswith("_") and (not args.skill or skill == args.skill)}
    near = [m for m in requests.get("_near_misses", []) if not args.skill or args.skill in (m["not"], m["instead"])]
    if not chosen_skills:
        print(f"No requests for the skill {args.skill}.", file=sys.stderr)
        return 2
    if args.estimate:
        estimate(sum(map(len, chosen_skills.values())) + len(near), args)
        return 0
    command = runner(args.runner)
    data = {"date": dt.date.today().isoformat(), "program_version": program_version(command),
            "model": args.model or "program default", "state": state(ROOT), "skills": {}, "near_misses": []}
    costs: list[float] = []

    def ask(request: str) -> dict:
        with tempfile.TemporaryDirectory() as empty:
            e = session(command, request, Path(args.plugin or ROOT), Path(empty), args.model,
                        args.max_turns, args.max_budget_usd)
        if isinstance(e.get("cost_usd"), (int, float)):
            costs.append(e["cost_usd"])
        return e

    for skill, items in chosen_skills.items():
        hits, runs, reasons = 0, 0, []
        for request in items:
            e = ask(request)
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
    for miss in near:
        e = ask(miss["request"])
        row = {"not": miss["not"], "instead": miss["instead"]}
        if "error" in e:
            row |= {"result": NOT_RUN, "reason": e["error"]}
        else:
            row |= {"result": FAILED if chosen(e, miss["not"]) else PASSED, "skills": e["skills"]}
        data["near_misses"].append(row)
    data["cost_usd"] = round(sum(costs), 4) if costs else None
    target = write("trigger", data)
    for skill, e in data["skills"].items():
        print(f"  {skill:22} {e['result']}" + (f" ({e['reason']})" if e.get("reason") else ""))
    for row in data["near_misses"]:
        print(f"  not {row['not']:18} {row['result']}" + (f" ({row['reason']})" if row.get("reason") else ""))
    cost = "not reported" if data["cost_usd"] is None else f"${data['cost_usd']:.2f}"
    print(f"\nProgram version {data['program_version']}, cost {cost}, result in {target}")
    if args.fail_under is None:
        return 0
    done = [e for e in data["skills"].values() if e.get("runs")]
    missing = [e for e in data["skills"].values() if not e.get("runs") or e["not_run"]]
    missing += [row for row in data["near_misses"] if row["result"] == NOT_RUN]
    if missing:
        print("Not checked: not every session ran.", file=sys.stderr)
        return 2
    rate = 100 * sum(e["hits"] for e in done) / sum(e["runs"] for e in done)
    wrong = sum(row["result"] == FAILED for row in data["near_misses"])
    print(f"Hit rate {rate:.0f} percent (at least {args.fail_under:.0f}), {wrong} near misses loaded the wrong skill.")
    return 0 if rate >= args.fail_under and not wrong else 1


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
            u.add_argument("--estimate", action="store_true", help="only show number and cost, start nothing")
            u.add_argument("--max-turns", type=int, default=MAX_TURNS, help="turns per session (default: %(default)s)")
            u.add_argument("--max-budget-usd", type=float, default=MAX_BUDGET,
                           help="cost limit per session (default: %(default)s)")
            u.add_argument("--fail-under", type=float, metavar="PERCENT",
                           help="exit 1 below this hit rate or on a near miss, 2 if a session did not run")
            u.add_argument("--file", help="requests (default: evals/triggers.json; German: evals/triggers.de.json)")
        else:
            u.add_argument("--base", default="main", help="state to compare with (default: main)")
    sub.add_parser("freeze")
    args = a.parse_args()
    return {"trigger": trigger, "compare": compare, "freeze": freeze}[args.run](args)


if __name__ == "__main__":
    sys.exit(main())
