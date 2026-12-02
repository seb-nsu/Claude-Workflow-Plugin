#!/usr/bin/env python3
"""Catalog: resolves tiers and capabilities into models and tools.

Three levels:
  Plugin    catalog/standard.json   default for everyone (tiers strong, standard, cheap)
  Machine   ~/.claude/workflow/catalog.json (or WORKFLOW_CATALOG)
            what the tiers mean on this device, which tools exist here
  Project   .claude/workflow.json   selection only: tier per phase, capabilities needed

Run in the project's root directory:
    python3 catalog.py                     # diagnosis: everything that applies here
    python3 catalog.py --phase acceptance  # plan for one phase
    python3 catalog.py --json

Standard library only. Nothing is run: whether a tool is there is checked through the
program name on the search path, a set environment variable or the entry of an MCP server
in `.mcp.json` or `~/.claude.json`. Only the session sees whether an MCP server is connected.
German names from version 1.x (`katalog.json`, `stufen`, `modell` …) are still read.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from legacy import from_legacy  # noqa: E402

STANDARD = Path(__file__).resolve().parent.parent / "catalog" / "standard.json"
EFFORT = ("low", "medium", "high", "xhigh", "max")
RUNNERS = ("claude",)  # further runners need an adapter, see the blueprint
KINDS = ("cli", "api", "mcp", "human")
FOREIGN = re.compile(r"gpt|codex|gemini|\bo[0-9]|llama|mistral|grok|deepseek|qwen", re.I)
TIER_FIELDS = {"model", "effort", "fallback", "active", "actual", "runner", "note"}
TOOL_FIELDS = {"capabilities", "kind", "call", "program", "env", "mcp", "cost", "approval",
               "active", "note", "actual"}
# Capabilities whose result is only a draft: it lands in a folder of its own and is checked
# and corrected by Claude before it is taken over (blueprint, "Capabilities and tools").
DRAFT = {"code-draft"}
# One switch for the effort of a team: size, cross-check, density of the documents.
RIGOR = {
    "light": {"team": "at most two specialist roles and reality-checker",
              "cross_check": "critical findings only",
              "documents": "brief: result, evidence, open items"},
    "standard": {"team": "two to three specialist roles and reality-checker; full role set for milestones",
                 "cross_check": "critical and major findings",
                 "documents": "as described in the skill"},
    "full": {"team": "full role set",
             "cross_check": "every finding",
             "documents": "detailed, with reasons and rejected alternatives"},
}


def machine_path() -> Path:
    for variable in ("WORKFLOW_CATALOG", "WORKFLOW_KATALOG"):
        if os.environ.get(variable):
            return Path(os.environ[variable])
    folder = Path.home() / ".claude" / "workflow"
    old = folder / "katalog.json"
    return old if old.exists() and not (folder / "catalog.json").exists() else folder / "catalog.json"


def _json(path: Path, problems: list[str]) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as reason:
        problems.append(f"`{path}`: not readable ({reason})")
        return {}
    if not isinstance(data, dict):
        problems.append(f"`{path}`: must be an object")
        return {}
    return from_legacy(data)


def load() -> tuple[dict, list[str], str]:
    """Plugin default, overlaid by the machine's catalog. Returns: catalog, problems, source."""
    problems: list[str] = []
    catalog = {"tiers": {}, "tools": {}}
    base = _json(STANDARD, problems)
    for part in ("tiers", "tools"):
        catalog[part].update({k: v for k, v in (base.get(part) or {}).items() if not k.startswith("_")})
    path = machine_path()
    source = "plugin default"
    if path.exists():
        own = _json(path, problems)
        for part in ("tiers", "tools"):
            entries = own.get(part) or {}
            if not isinstance(entries, dict):
                problems.append(f"`{path}`: `{part}` must be an object")
                continue
            catalog[part].update({k: v for k, v in entries.items() if not k.startswith("_")})
        for key in own:
            if key not in ("tiers", "tools") and not key.startswith("_"):
                problems.append(f"`{path}`: unknown key `{key}`")
        source = f"plugin default and `{path}`"
    problems += check(catalog)
    return catalog, problems, source


def check(catalog: dict) -> list[str]:
    problems = []
    tiers = catalog["tiers"]
    for name, s in tiers.items():
        if not isinstance(s, dict):
            problems.append(f"Tier `{name}` must be an object")
            continue
        for field in set(s) - TIER_FIELDS:
            problems.append(f"Tier `{name}`: unknown field `{field}`")
        if not isinstance(s.get("model"), str) or not s["model"].strip():
            problems.append(f"Tier `{name}`: `model` is missing")
        elif FOREIGN.search(s["model"]):
            problems.append(f"Tier `{name}`: `{s['model']}` is not a Claude model. If the tier runs through a "
                            "redirect to another model, put the Claude tier here and the actual model under `actual`")
        if s.get("effort") is not None and s["effort"] not in EFFORT:
            problems.append(f"Tier `{name}`: `effort` must be one of {', '.join(EFFORT)}")
        if s.get("runner", "claude") not in RUNNERS:
            problems.append(f"Tier `{name}`: there is no adapter yet for the runner `{s['runner']}` "
                            f"(available: {', '.join(RUNNERS)})")
        for fallback in s.get("fallback") or []:
            if fallback not in tiers:
                problems.append(f"Tier `{name}`: fallback `{fallback}` does not exist")
    for name, w in catalog["tools"].items():
        if not isinstance(w, dict):
            problems.append(f"Tool `{name}` must be an object")
            continue
        for field in set(w) - TOOL_FIELDS:
            problems.append(f"Tool `{name}`: unknown field `{field}`")
        if not isinstance(w.get("capabilities"), list) or not w["capabilities"]:
            problems.append(f"Tool `{name}`: `capabilities` is missing")
        if w.get("kind") not in KINDS:
            problems.append(f"Tool `{name}`: `kind` must be one of {', '.join(KINDS)}")
    return problems


def resolve_tier(catalog: dict, name: str) -> dict:
    """Follows the fallback chain until an active tier is found."""
    path = []
    current = name
    while current and current not in path:
        path.append(current)
        s = catalog["tiers"].get(current)
        if not isinstance(s, dict):
            return {"tier": name, "error": f"Tier `{current}` is not in the catalog", "path": path}
        if s.get("active", True):
            return {"tier": name, "used": current, "model": s.get("model"), "effort": s.get("effort"),
                    "actual": s.get("actual"), "replaced": current != name, "path": path}
        current = next(iter(s.get("fallback") or []), None)
    return {"tier": name, "error": f"Tier `{name}` is disabled and has no active fallback", "path": path}


def mcp_entries() -> dict[str, str]:
    """Names of the registered MCP servers with the file they are in."""
    found: dict[str, str] = {}
    sources = [(Path(".mcp.json"), lambda d: d.get("mcpServers"))]
    user = Path(os.environ.get("WORKFLOW_CLAUDE_JSON") or Path.home() / ".claude.json")
    here = str(Path.cwd())
    sources.append((user, lambda d: {**(d.get("mcpServers") or {}),
                                     **(((d.get("projects") or {}).get(here) or {}).get("mcpServers") or {})}))
    for path, pick in sources:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            servers = pick(data) if isinstance(data, dict) else None
        except (OSError, json.JSONDecodeError, AttributeError):
            continue
        for name in servers or {}:
            found.setdefault(name, str(path))
    return found


def tool_status(w: dict) -> tuple[str, str]:
    """Returns: (status, reason). status is there, missing, session or human."""
    if not w.get("active", True):
        return "missing", "disabled in the catalog"
    if w.get("kind") == "human":
        return "human", "the human does it"
    if w.get("program") and not shutil.which(w["program"]):
        return "missing", f"program `{w['program']}` not on the search path"
    if w.get("env") and not os.environ.get(w["env"]):
        return "missing", f"environment variable `{w['env']}` not set"
    if w.get("mcp"):
        place = mcp_entries().get(w["mcp"])
        if place:
            return "session", f"MCP server `{w['mcp']}` is in `{place}`; check in the session whether it is connected"
        return "session", (f"MCP server `{w['mcp']}` is neither in `.mcp.json` nor in `~/.claude.json` (it can come "
                           "through a plugin or a connector); check in the session whether it is connected")
    if not (w.get("program") or w.get("env")):
        return "session", "no check on record, please confirm in the session"
    return "there", ""


def resolve_capability(catalog: dict, capability: str) -> dict:
    """First available tool in the catalog's order; the human last."""
    tried = []
    for name, w in catalog["tools"].items():
        if not isinstance(w, dict) or capability not in (w.get("capabilities") or []):
            continue
        status, reason = tool_status(w)
        if status == "missing":
            tried.append(f"{name}: {reason}")
            continue
        return {"capability": capability, "tool": name, "status": status, "hint": reason, "kind": w.get("kind"),
                "call": w.get("call"), "cost": w.get("cost"), "actual": w.get("actual"),
                "approval": bool(w.get("approval", bool(w.get("cost")))), "draft": capability in DRAFT,
                "tried": tried}
    return {"capability": capability, "tool": None, "status": "human", "tried": tried,
            "draft": capability in DRAFT,
            "hint": "no tool available: print the steps as a list for the human"}


DRAFT_HINT = ("the result is only a draft in its own folder; before it is taken over, Claude checks and corrects "
              "it, then tests and review roles apply")


def guides(config: dict, phase: str) -> list[dict]:
    """Documents in which the project records how it works in this phase."""
    listing = (config.get("guides") or {}).get(phase) or []
    return [{"path": p, "there": Path(p.split("#")[0]).exists()} for p in listing if isinstance(p, str)]


def phase_plan(catalog: dict, config: dict, phase: str) -> dict:
    """Effective plan of a phase from the project's selection and the catalog."""
    value = (config.get("phases") or {}).get(phase)
    plan = {"phase": phase, "active": True, "tier": None, "model": None, "effort": None, "actual": None,
            "thinking": None, "rigor": None, "rigor_meaning": None, "notes": [], "errors": [],
            "tools": [], "guides": guides(config, phase), "roles": {}}
    if isinstance(value, bool):
        plan["active"] = value
        value = {}
    if not isinstance(value, dict):
        value = {}
    plan["active"] = value.get("active", plan["active"])
    plan["thinking"] = value.get("thinking")
    # The phase's rigor takes precedence over the project's rigor.
    rigor = value.get("rigor") or config.get("rigor")
    if isinstance(rigor, str) and rigor in RIGOR:
        plan["rigor"], plan["rigor_meaning"] = rigor, RIGOR[rigor]
    elif rigor is not None:
        plan["errors"].append(f"Rigor `{rigor}` does not exist. Possible values: {', '.join(RIGOR)}")
    if value.get("tier"):
        result = resolve_tier(catalog, value["tier"])
        plan["tier"] = value["tier"]
        if result.get("error"):
            plan["errors"].append(result["error"])
        else:
            plan.update(model=result["model"], effort=result["effort"], actual=result["actual"])
            if result["replaced"]:
                plan["notes"].append(f"Tier `{value['tier']}` is disabled on this machine, `{result['used']}` is used")
    # A direct setting in the project takes precedence over the tier (short form).
    if value.get("model"):
        plan["model"] = value["model"]
    if value.get("effort"):
        plan["effort"] = value["effort"]
    for capability in (config.get("capabilities") or {}).get(phase) or []:
        plan["tools"].append(resolve_capability(catalog, capability))
    role_tiers(catalog, config, plan)
    return plan


def role_tiers(catalog: dict, config: dict, plan: dict) -> None:
    """A tier of its own per role (`role_tiers` in the project). Applies only with a passed check in
    this project (`checked` and `evidence`); otherwise the phase's tier stays."""
    for name, entry in sorted((config.get("role_tiers") or {}).items()):
        if not isinstance(entry, dict) or not entry.get("tier"):
            plan["errors"].append(f"role_tiers.{name}: needs an object with `tier`")
            continue
        if not (entry.get("checked") and entry.get("evidence")):
            plan["notes"].append(f"Role `{name}`: tier `{entry['tier']}` has not been checked in this project yet "
                                 "and does not apply (procedure: `reference/model-probe.md` in the retro skill)")
            continue
        result = resolve_tier(catalog, entry["tier"])
        if result.get("error"):
            plan["errors"].append(f"role_tiers.{name}: {result['error']}")
            continue
        plan["roles"][name] = {"tier": entry["tier"], "model": result["model"], "effort": result["effort"],
                               "checked": entry["checked"], "evidence": entry["evidence"]}


def read_config() -> dict:
    path = Path(".claude/workflow.json")
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return from_legacy(data) if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def rigor_text(plan: dict) -> str:
    b = plan["rigor_meaning"]
    return (f"Rigor `{plan['rigor']}`: team {b['team']}; cross-check: {b['cross_check']}; "
            f"documents {b['documents']}")


def plan_text(plan: dict) -> list[str]:
    lines = []
    if not plan["active"]:
        lines.append("Phase is disabled for this project.")
    parts = []
    if plan["tier"]:
        parts.append(f"tier `{plan['tier']}`")
    if plan["model"]:
        parts.append(f"model `{plan['model']}`" + (f" (actually: {plan['actual']})" if plan["actual"] else ""))
    if plan["effort"]:
        parts.append(f"effort `{plan['effort']}`")
    if plan["thinking"] is not None:
        parts.append("thinking " + ("on" if plan["thinking"] else "off") + " (per session)")
    lines.append("; ".join(parts) if parts else "nothing set, roles run like the main session")
    if plan.get("rigor"):
        lines.append(rigor_text(plan))
    for name, r in plan["roles"].items():
        lines.append(f"Role `{name}`: tier `{r['tier']}` (model `{r['model']}`, effort `{r['effort']}`), "
                     f"checked {r['checked']}, evidence `{r['evidence']}`")
    lines += plan["notes"]
    for g in plan["guides"]:
        lines.append(f"Project's own procedure: read `{g['path']}` first" + ("" if g["there"] else " (file missing)"))
    for w in plan["tools"]:
        if w["tool"] is None:
            lines.append(f"{w['capability']}: {w['hint']}" + (f" ({'; '.join(w['tried'])})" if w["tried"] else ""))
            continue
        text = f"{w['capability']}: `{w['tool']}`" + (f" (actually: {w['actual']})" if w.get("actual") else "")
        if w["status"] == "session":
            text += f", {w['hint']}"
        if w["status"] == "human":
            text += ", the human does it: print the steps as a list"
        if w["cost"]:
            text += f"; costs {w['cost']}"
        if w["approval"]:
            text += "; before every call, name number and cost and wait for approval"
        if w["draft"]:
            text += "; " + DRAFT_HINT
        if w["tried"]:
            text += f" (fallback for: {'; '.join(w['tried'])})"
        lines.append(text)
    return lines


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--phase")
    a.add_argument("--json", action="store_true")
    args = a.parse_args()
    catalog, problems, source = load()
    config = read_config()
    if args.phase:
        plan = phase_plan(catalog, config, from_legacy(args.phase))
        if args.json:
            print(json.dumps({"source": source, "problems": problems, "plan": plan}, ensure_ascii=False, indent=2))
        else:
            print(f"Plan for \"{plan['phase']}\" ({source})\n")
            for line in plan_text(plan) + plan["errors"] + problems:
                print(f"  {line}")
        return 1 if problems or plan["errors"] else 0
    tiers = {n: resolve_tier(catalog, n) for n in catalog["tiers"]}
    tools = {n: dict(zip(("status", "reason"), tool_status(w))) for n, w in catalog["tools"].items()
             if isinstance(w, dict)}
    if args.json:
        print(json.dumps({"source": source, "problems": problems, "tiers": tiers, "tools": tools},
                         ensure_ascii=False, indent=2))
        return 1 if problems else 0
    print(f"Catalog ({source})\n\nTiers")
    for name, s in tiers.items():
        if s.get("error"):
            print(f"  {name}: {s['error']}")
        else:
            actual = f", actually {s['actual']}" if s.get("actual") else ""
            replaced = f" (replaced by {s['used']})" if s["replaced"] else ""
            print(f"  {name}: {s['model']}, effort {s['effort'] or 'as session'}{actual}{replaced}")
    print("\nTools")
    if not tools:
        print(f"  none registered. Template: copy catalog/machine.example.json to {machine_path()}.")
    for name, w in tools.items():
        able = ", ".join(catalog["tools"][name].get("capabilities") or [])
        word = {"there": "available", "missing": "missing", "session": "to check in the session", "human": "human"}[w["status"]]
        print(f"  {name} ({able}): {word}" + (f" – {w['reason']}" if w["reason"] else ""))
    if problems:
        print("\nProblems\n  " + "\n  ".join(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
