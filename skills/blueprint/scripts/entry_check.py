#!/usr/bin/env python3
"""Entry check: does the project have what a team needs for the chosen phase?

Run in the project's root directory:
    python3 entry_check.py --phase development
    python3 entry_check.py --phase acceptance --ids R1-03 R1-04
    python3 entry_check.py --phase review --json

Exit code 0: ready (warnings possible). Exit code 1: at least one error; the team does
not start before it is fixed. Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import catalog as cat  # noqa: E402
from legacy import from_legacy, legacy_keys  # noqa: E402

PHASES = ("discovery", "concept", "backlog", "development", "acceptance", "pilot", "review", "retro",
          "design", "balancing", "production")
# Phases before the first code: a missing foundation is only a warning there.
EARLY = ("discovery", "concept", "design")
WORKFLOWS = ("product", "game")
MODULES = ("ai", "app", "finance", "ops", "godot", "discovery", "concept", "backlog", "web", "game", "pilot",
           "maintenance", "testing", "development")
RULES = re.compile(r"^#{2,3}\s.*(Guardrails|Rules|Conventions|Constraints|Boundaries|Way of working|Quality|"
                   r"Leitplanken|Regeln|Arbeitsweise|Grenzen|Konventionen|Qualität)", re.I | re.M)
TEAM = re.compile(r"^##\s+Team\s*$", re.M)
CRITERIA = re.compile(r"akzeptanz|kriteri|acceptance|criteria", re.I)
KEYS = {
    "check_command": str, "pre_commit": str, "pre_commit_seconds": (int, float), "backlog": str,
    "criteria": str, "concept": str, "notes_dir": str, "write_paths": dict, "locked": list,
    "graph": dict, "traceability": str, "language": str,
    "workflow": str, "modules": list, "id_pattern": str, "phases": dict, "capabilities": dict, "guides": dict,
    "rigor": str, "role_tiers": dict, "measure_command": str,
    "rtk": bool, "pr_rules": bool, "claude_md_hint": bool, "checker": str,
    "check_rules_guard": bool, "repeated_error_hint": bool, "bypass_hint": bool, "required_keys": list,
}
EFFORT = ("low", "medium", "high", "xhigh", "max")
FOREIGN = re.compile(r"gpt|codex|gemini|o[0-9]|llama|mistral|grok", re.I)


class Check:
    def __init__(self) -> None:
        self.entries: list[dict[str, str]] = []

    def ok(self, item: str, text: str) -> None:
        self.entries.append({"kind": "ok", "item": item, "text": text})

    def warning(self, item: str, text: str, fix: str) -> None:
        self.entries.append({"kind": "warning", "item": item, "text": text, "fix": fix})

    def error(self, item: str, text: str, fix: str) -> None:
        self.entries.append({"kind": "error", "item": item, "text": text, "fix": fix})

    def report(self, severe: bool, item: str, text: str, fix: str) -> None:
        (self.error if severe else self.warning)(item, text, fix)

    @property
    def error_count(self) -> int:
        return sum(1 for e in self.entries if e["kind"] == "error")


def files() -> list[str]:
    try:
        return subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True).stdout.splitlines()
    except (OSError, subprocess.CalledProcessError):
        return [str(p) for p in Path(".").rglob("*") if p.is_file() and ".git" not in p.parts]


def claude_md(c: Check, phase: str) -> str:
    names = [d.name for d in Path(".").iterdir() if d.is_file() and d.name.lower() == "claude.md"]
    if "CLAUDE.md" in names:
        c.ok("CLAUDE.md", "present")
        return Path("CLAUDE.md").read_text(encoding="utf-8")
    if names:
        c.error("CLAUDE.md", f"The file is called `{names[0]}`. On systems that tell upper and lower case "
                "apart, it is not loaded.", f"`git mv {names[0]} CLAUDE.md`")
        return Path(names[0]).read_text(encoding="utf-8")
    c.report(phase not in EARLY, "CLAUDE.md", "missing",
             "`/workflow:setup-project` creates it from the template.")
    return ""


def check_phases(phases: dict) -> list[str]:
    """Settings per phase: false disables, otherwise model, effort, thinking."""
    problems = []
    for name, value in phases.items():
        if name.startswith("_"):
            continue
        if name not in PHASES:
            problems.append(f"`phases.{name}`: unknown phase")
        elif isinstance(value, bool):
            continue
        elif not isinstance(value, dict):
            problems.append(f"`phases.{name}` must be false or an object with tier, model, effort, thinking, rigor")
        else:
            for key in value:
                if key not in ("tier", "model", "effort", "thinking", "active", "rigor"):
                    problems.append(f"`phases.{name}.{key}`: unknown key")
            if value.get("tier") is not None and not isinstance(value["tier"], str):
                problems.append(f"`phases.{name}.tier` must be the name of a tier from the catalog")
            model = value.get("model")
            if model is not None and (not isinstance(model, str) or not model.strip()):
                problems.append(f"`phases.{name}.model` must be a model name")
            elif model and FOREIGN.search(model):
                problems.append(f"`phases.{name}.model`: `{model}` is not a Claude model. Roles in Claude Code "
                                "only run on Claude models (sonnet, opus, haiku, fable or a model ID)")
            if value.get("effort") is not None and value["effort"] not in EFFORT:
                problems.append(f"`phases.{name}.effort` must be one of {', '.join(EFFORT)}")
            for key in ("thinking", "active"):
                if value.get(key) is not None and not isinstance(value[key], bool):
                    problems.append(f"`phases.{name}.{key}` must be true or false")
            if value.get("rigor") is not None and value["rigor"] not in cat.RIGOR:
                problems.append(f"`phases.{name}.rigor` must be one of {', '.join(cat.RIGOR)}")
    return problems


def disabled(config: dict) -> list[str]:
    off = []
    for phase in PHASES:
        value = (config.get("phases") or {}).get(phase)
        if value is False or (isinstance(value, dict) and value.get("active") is False):
            off.append(phase)
    return off


def check_capabilities(value: dict, key: str = "capabilities", what: str = "capabilities") -> list[str]:
    problems = []
    for phase, listing in value.items():
        if phase.startswith("_"):
            continue
        if phase not in PHASES:
            problems.append(f"`{key}.{phase}`: unknown phase")
        elif not isinstance(listing, list) or not all(isinstance(f, str) for f in listing):
            problems.append(f"`{key}.{phase}` must be a list of {what}")
    return problems


def read_config(c: Check) -> dict:
    file = Path(".claude/workflow.json")
    if not file.exists():
        c.warning(".claude/workflow.json", "missing. The default write areas apply, and no check command "
                  "runs before commits.", "`/workflow:setup-project` creates it.")
        return {}
    try:
        raw = json.loads(file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as reason:
        c.error(".claude/workflow.json", f"not valid JSON ({reason})", "Fix the file.")
        return {}
    if not isinstance(raw, dict):
        c.error(".claude/workflow.json", "must be an object", "Fix the file.")
        return {}
    old = legacy_keys(raw)
    if old:
        c.warning(".claude/workflow.json", "uses German names from version 1.x: " + ", ".join(f"`{k}`" for k in old[:8])
                  + (" …" if len(old) > 8 else "") + ". They still work.",
                  "Rename them to the English names (template in the skill `setup-project`).")
    config = from_legacy(raw)
    problems = []
    for key, value in config.items():
        if key.startswith("_"):
            continue
        if key not in KEYS:
            problems.append(f"unknown key `{key}`")
        elif not isinstance(value, KEYS[key]):
            problems.append(f"`{key}` has the wrong type")
    for name, patterns in (config.get("write_paths") or {}).items():
        if not isinstance(patterns, list) or not all(isinstance(m, str) for m in patterns):
            problems.append(f"`write_paths.{name}` must be a list of patterns")
    for entry in config.get("locked") or []:
        if not (isinstance(entry, str) or (isinstance(entry, dict) and isinstance(entry.get("path"), str))):
            problems.append("`locked` expects patterns or objects with `path` and optionally `hint`")
    if isinstance(config.get("rigor"), str) and config["rigor"] not in cat.RIGOR:
        problems.append(f"`rigor` must be one of {', '.join(cat.RIGOR)}")
    if "workflow" in config and config["workflow"] not in WORKFLOWS:
        problems.append(f"`workflow` must be one of {', '.join(WORKFLOWS)}")
    for module in config.get("modules") or []:
        if module not in MODULES:
            problems.append(f"unknown module `{module}`")
    problems += check_phases(config.get("phases") or {})
    problems += check_capabilities(config.get("capabilities") or {})
    problems += check_capabilities(config.get("guides") or {}, "guides", "paths")
    if problems:
        c.error(".claude/workflow.json", "; ".join(problems), "See the template in the skill `setup-project`.")
    else:
        c.ok(".claude/workflow.json", "valid")
    return config


def find_backlog(config: dict, everything: list[str]) -> Path | None:
    if config.get("backlog"):
        return Path(config["backlog"])
    candidates = [d for d in everything if re.search(r"(^|/)backlog\.csv$", d, re.I)]
    return Path(sorted(candidates, key=len)[0]) if candidates else None


def check_backlog(c: Check, config: dict, everything: list[str], severe: bool, ids: list[str]) -> None:
    path = find_backlog(config, everything)
    if path is None or not path.exists():
        other = config.get("criteria")
        if other and Path(other).exists():
            c.warning("Acceptance criteria", f"are in `{other}` and not in a backlog as CSV. "
                      "Completeness and IDs cannot be checked automatically.",
                      "Keep a backlog as CSV for new work (`/workflow:team-backlog`).")
            return
        missing = f"`{path}` is missing" if path else "no backlog found"
        c.report(severe, "Backlog", missing + ". Without acceptance criteria, test author and acceptance have no basis.",
                 "`/workflow:team-backlog` creates it; enter the path in `.claude/workflow.json` under `backlog` "
                 "or point `criteria` at the document with the criteria.")
        return
    text = path.read_text(encoding="utf-8-sig")
    head = text.splitlines()[0] if text.strip() else ""
    separator = ";" if head.count(";") > head.count(",") else ","
    rows = list(csv.DictReader(text.splitlines(), delimiter=separator))
    if not rows:
        c.report(severe, "Backlog", f"`{path}` is empty", "`/workflow:team-backlog`")
        return
    fields = [f for f in rows[0].keys() if f]
    id_field = next((f for f in fields if f.lower().strip() == "id"), fields[0])
    criteria_field = next((f for f in fields if CRITERIA.search(f)), None)
    status_field = next((f for f in fields if f.lower().strip() == "status"), None)
    keys = [(z.get(id_field) or "").strip() for z in rows]
    empty = sum(1 for k in keys if not k)
    duplicate = sorted({k for k in keys if k and keys.count(k) > 1})
    if empty or duplicate:
        c.report(severe, "Backlog: IDs", f"{empty} rows without ID" + (f", used more than once: {', '.join(duplicate[:8])}" if duplicate else ""),
                 "Every story needs a unique, stable ID.")
    else:
        c.ok("Backlog: IDs", f"`{path}`: {len(keys)} unique IDs")
    if ids:
        unknown = [k for k in ids if k not in keys]
        if unknown:
            c.error("Backlog: chosen IDs", f"not in the backlog: {', '.join(unknown)}", "Check the IDs.")
    if criteria_field is None:
        c.report(severe, "Backlog: acceptance criteria", "no column for acceptance criteria",
                 "Add a column `acceptance_criteria` (`/workflow:team-backlog`).")
    else:
        considered = [z for z in rows if not ids or (z.get(id_field) or "").strip() in ids]
        without = [(z.get(id_field) or "?").strip() for z in considered if not (z.get(criteria_field) or "").strip()]
        if without:
            c.report(severe, "Backlog: acceptance criteria", f"{len(without)} stories without criteria: {', '.join(without[:10])}"
                     + (" …" if len(without) > 10 else ""), "Add criteria before a team implements or accepts them.")
        else:
            c.ok("Backlog: acceptance criteria", f"present for all {len(considered)} stories considered")
    if status_field is None:
        c.warning("Backlog: status", "no column `status`", "Add it, so that `retro` and the traceability know the state.")


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--phase", required=True, help=", ".join(PHASES))
    a.add_argument("--ids", nargs="*", default=[], help="check only these stories")
    a.add_argument("--json", action="store_true", help="print the result as JSON")
    a.add_argument("--role-set", help="for a review: chosen set from role-sets/ (replaces the \"Team\" section)")
    args = a.parse_args()
    phase = from_legacy(args.phase)
    if phase not in PHASES:
        a.error(f"unknown phase {args.phase!r} (possible: {', '.join(PHASES)})")
    builds = phase in ("development", "acceptance")
    c = Check()
    everything = files()

    text = claude_md(c, phase)
    config = read_config(c)

    catalog, catalog_problems, catalog_source = cat.load()
    setting = cat.phase_plan(catalog, config, phase)
    off = disabled(config)
    if catalog_problems:
        c.error("Catalog", "; ".join(catalog_problems), "Fix the machine's catalog (`catalog.py` shows it).")
    for problem in setting["errors"]:
        c.error("Phase setting", problem, "Fix the tier in `.claude/workflow.json` or in the machine's catalog.")
    if not setting["active"]:
        c.warning("Phase", f"\"{phase}\" is disabled for this project.",
                  "Only start if the human explicitly wants it for this run.")
    parts = []
    if setting["tier"]:
        parts.append(f"tier `{setting['tier']}`")
    if setting["model"]:
        parts.append(f"model `{setting['model']}`"
                     + (f" (actually: {setting['actual']}, name it so in reports)" if setting["actual"] else ""))
    if setting["effort"]:
        parts.append(f"effort `{setting['effort']}`")
    if setting["thinking"] is not None:
        parts.append("thinking " + ("on" if setting["thinking"] else "off") + " (applies to the whole session, please set it there)")
    if parts:
        c.ok("Phase setting", "; ".join(parts) + ". Pass model and effort at every start of a role.")
    elif not setting["errors"]:
        c.ok("Phase setting", "nothing set, roles run like the main session")
    if setting.get("rigor"):
        c.ok("Rigor", cat.rigor_text(setting).split(": ", 1)[1] + f" (`{setting['rigor']}`). "
             "The ten rules apply unchanged.")
    for note in setting["notes"]:
        c.warning("Fallback", note, "Name it to the human before the start.")
    for g in setting["guides"]:
        if g["there"]:
            c.ok("Project's own procedure", f"`{g['path']}`. Read before the first step; takes precedence over the plugin's defaults.")
        else:
            c.warning("Project's own procedure", f"`{g['path']}` is missing.", "Fix the path under `guides` in `.claude/workflow.json`.")
    for w in setting["tools"]:
        item = f"Capability \"{w['capability']}\""
        fallback = f" Not available: {'; '.join(w['tried'])}." if w["tried"] else ""
        if w["tool"] is None or w["status"] == "human":
            c.warning(item, ("the human does it" if w["tool"] else "no tool available") + "." + fallback,
                      "Print steps, prompts and dimensions as a list for the human and wait for the result.")
            continue
        line = f"`{w['tool']}`" + (f", call: {w['call']}" if w["call"] else "")
        if w["cost"]:
            line += f"; costs {w['cost']}"
        if w.get("actual"):
            line += f" (actually: {w['actual']}, name it so in reports)"
        if w["approval"]:
            line += ". Before every call, name number and cost and wait for the human's approval"
        if w.get("draft"):
            line += ". " + cat.DRAFT_HINT[0].upper() + cat.DRAFT_HINT[1:]
        line += "." + fallback
        if w["status"] == "session":
            c.warning(item, line + f" {w['hint']}.", "Check in the session; if it is missing, the next tool or the list for the human applies.")
        elif w["tried"]:
            c.warning(item, line, "Tell the human that a fallback tool is used.")
        else:
            c.ok(item, line)
    if shutil.which("uvx"):
        c.ok("Web research (Spürnase)", "`uvx` found; the MCP server starts by itself on the first call.")
    else:
        c.warning("Web research (Spürnase)", "`uvx` is missing. The Spürnase MCP server does not start; roles then "
                  "use only WebSearch and WebFetch.",
                  "Install `uv`: Windows `winget install astral-sh.uv`, macOS `brew install uv`, Linux "
                  "`curl -LsSf https://astral.sh/uv/install.sh | sh`; then restart Claude Code.")
    if off:
        c.ok("Disabled phases", ", ".join(off) + ". Do not refer to them and do not wait for them.")
    if config and not config.get("workflow"):
        c.warning("Workflow", "`workflow` is not set. `product` applies, and `/workflow:who` shows all roles.",
                  "Enter `workflow` (product or game) and `modules` in `.claude/workflow.json`.")
    if text:
        if TEAM.search(text):
            c.ok("\"Team\" section", "present")
        else:
            replaced = phase == "review" and args.role_set
            c.report(phase not in EARLY and not replaced, "\"Team\" section", "missing from CLAUDE.md. Role set, evidence and "
                     "write areas are not defined."
                     + (f" For this review the set `{args.role_set}` applies." if replaced else ""),
                     "`/workflow:setup-project`")
        if RULES.search(text):
            c.ok("Rules", "section with fixed rules found")
        else:
            c.report(builds, "Rules", "no section with fixed rules (guardrails, rules, conventions, constraints, "
                     "way of working). The guardrails reviewer has nothing to check against.",
                     "Write rules as checkable statements into CLAUDE.md.")

    command = config.get("check_command") or config.get("pre_commit")
    if command:
        c.ok("Check command", f"`{command}`")
    elif re.search(r"check command|Prüfbefehl", text, re.I):
        c.warning("Check command", "is only in CLAUDE.md. It is not run automatically before commits.",
                  "Enter it in `.claude/workflow.json` under `check_command` and `pre_commit`.")
    else:
        c.report(builds, "Check command", "not set. Nobody knows which command runs the same checks as CI.",
                 "Enter it in `.claude/workflow.json` under `check_command`.")
    if builds and config and not config.get("pre_commit"):
        c.warning("Check before commit", "`pre_commit` is not set. Commits are possible without a green check run.",
                  "Enter a command in `.claude/workflow.json` that is fast enough for every commit.")

    if phase == "backlog":
        concept = config.get("concept")
        present = (concept and Path(concept).exists()) or any(
            re.search(r"concept|konzept|specification|pflichtenheft", d, re.I) for d in everything)
        if present:
            c.ok("Concept", "present")
        else:
            c.error("Concept", "no concept or specification found", "`/workflow:team-concept`")
    if phase in ("backlog", "development", "acceptance", "retro"):
        check_backlog(c, config, everything, severe=builds, ids=args.ids)

    if builds:
        try:
            dirty = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip()
            if dirty:
                c.warning("Working tree", f"{len(dirty.splitlines())} uncommitted changes",
                          "Commit or set them aside before the start, so that the run has a fixed state.")
        except (OSError, subprocess.CalledProcessError):
            pass

    if args.json:
        print(json.dumps({"phase": phase, "ready": c.error_count == 0, "setting": setting,
                          "disabled": off, "entries": c.entries}, ensure_ascii=False, indent=2))
    else:
        sign = {"ok": "✓", "warning": "!", "error": "✗"}
        print(f"Entry check for phase \"{phase}\"\n")
        for e in c.entries:
            print(f"  {sign[e['kind']]} {e['item']}: {e['text']}")
            if e.get("fix"):
                print(f"      → {e['fix']}")
        warnings = sum(1 for e in c.entries if e["kind"] == "warning")
        print(f"\n{'Ready' if c.error_count == 0 else 'Not ready'}: {c.error_count} errors, {warnings} warnings.")
    return 1 if c.error_count else 0


if __name__ == "__main__":
    sys.exit(main())
