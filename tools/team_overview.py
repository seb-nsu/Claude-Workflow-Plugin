#!/usr/bin/env python3
"""Generates skills/who/TEAM.md from the front matter of the role files under agents/.

Usage:
    python3 tools/team_overview.py          # write the overview anew
    python3 tools/team_overview.py --check  # check only, exit code 1 on a difference

It also checks that every role has the required fields, that names and abbreviations are
unique and that the role sets only list roles that exist.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROLES = ROOT / "agents"
# Roles of the modules and of the game workflow live in sub-plugins under plugins/<name>/agents/.
# A session only loads the roles of plugins that are installed and active; that keeps the
# role list small. They are addressed as <plugin>:<role>.
SUB_PLUGINS = {"game": "workflow-game", "godot": "workflow-game", "ai": "workflow-ai",
               "app": "workflow-app", "finance": "workflow-finance",
               "ops": "workflow-ops"}
DORMANT = "workflow-dormant"


def role_paths() -> list[Path]:
    """All role files: core under agents/, sub-plugins under plugins/workflow-*/agents/."""
    return sorted([*ROLES.glob("*.md"), *ROOT.glob("plugins/workflow-*/agents/*.md")], key=lambda p: p.name)


def plugin_of(path: Path) -> str:
    return path.parent.parent.name if path.parent.parent.parent.name == "plugins" else "workflow"


TARGET = ROOT / "skills" / "who" / "TEAM.md"
REQUIRED = ("name", "description", "tools", "abbrev", "phase", "set", "workflow", "writes", "write_access", "source")
WRITE_ACCESS = ("notes", "tests", "code", "docs")
# All phases a role may name.
PHASES = ("discovery", "concept", "backlog", "development", "acceptance", "pilot", "review", "retro",
          "design", "balancing", "production")
WORKFLOW_VALUES = ("product", "game", "module")
# Sets that a project switches on as a module, with a short description.
MODULES = {
    "ai": "AI features, data pipelines, RAG, agents, MCP",
    "app": "Mobile apps and desktop apps",
    "finance": "Specialist views on controlling, cloud costs, financial models, securities analysis, payments",
    "ops": "Performance, CI and delivery, reliability, backups, incidents",
    "godot": "Games with the Godot engine",
}


def read_front_matter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{path.name}: front matter missing")
    end = text.find("\n---", 4)
    if end == -1:
        raise ValueError(f"{path.name}: front matter not closed")
    head: dict[str, str] = {}
    for number, line in enumerate(text[4:end].splitlines(), start=2):
        if not line.strip():
            continue
        if ":" not in line:
            raise ValueError(f"{path.name} line {number}: no 'key: value'")
        key, value = line.split(":", 1)
        value = value.strip()
        if value.startswith('"'):
            value = json.loads(value)
        elif ": " in value or value.endswith(":"):
            # An unquoted colon followed by a space breaks YAML.
            raise ValueError(
                f"{path.name} line {number}: a value with ': ' must be in quotation marks"
            )
        head[key.strip()] = value
    return head


def load_roles() -> tuple[list[dict[str, str]], list[str]]:
    errors: list[str] = []
    roles: list[dict[str, str]] = []
    for path in role_paths():
        try:
            head = read_front_matter(path)
        except ValueError as reason:
            errors.append(str(reason))
            continue
        for field in REQUIRED:
            if not head.get(field):
                errors.append(f"{path.name}: field '{field}' missing")
        if head.get("name") != path.stem:
            errors.append(f"{path.name}: name '{head.get('name')}' does not match the file name")
        for phase in (p.strip() for p in head.get("phase", "").split(",")):
            if phase and phase not in PHASES:
                errors.append(f"{path.name}: unknown phase '{phase}'")
        for value in (w.strip() for w in head.get("workflow", "").split(",")):
            if value and value not in WORKFLOW_VALUES:
                errors.append(f"{path.name}: unknown workflow '{value}'")
        if head.get("workflow", "").strip() == "module" and head.get("set") not in MODULES:
            errors.append(f"{path.name}: workflow 'module' needs a set from {sorted(MODULES)}")
        if head.get("write_access") and head["write_access"] not in WRITE_ACCESS:
            errors.append(f"{path.name}: unknown write access '{head['write_access']}'")
        head["plugin"] = plugin_of(path)
        if head["plugin"] != DORMANT and head["plugin"] != SUB_PLUGINS.get(head.get("set", ""), "workflow"):
            errors.append(f"{path.name}: lies in {head['plugin']}, belongs in "
                          f"{SUB_PLUGINS.get(head.get('set', ''), 'workflow')}")
        roles.append(head)
    for field in ("name", "abbrev"):
        values = [r.get(field, "") for r in roles]
        for double in sorted({w for w in values if w and values.count(w) > 1}):
            errors.append(f"{field} '{double}' is used more than once")
    return roles, errors


def check_role_sets(names: set[str]) -> list[str]:
    """Roles in backticks in the first table column must exist."""
    errors: list[str] = []
    for path in sorted(ROOT.glob("skills/*/role-sets/*.md")):
        for line in path.read_text(encoding="utf-8").splitlines():
            match = re.match(r"\|\s*`([a-z0-9-]+)`\s*\|", line)
            if match and match.group(1) not in names:
                errors.append(f"{path.relative_to(ROOT)}: role '{match.group(1)}' does not exist")
    return errors


def cell(text: str) -> str:
    return text.replace("|", "\\|")


# Per workflow the phases in order: (phase of the roles, heading, skill, handover).
WORKFLOWS = {
    "product": {
        "title": "Product development",
        "phases": [
            ("discovery", "Discovery", "team-discovery", "Recommendation: go, stop or change course"),
            ("concept", "Concept", "team-concept", "Concept, open questions"),
            ("backlog", "Backlog", "team-backlog", "Backlog, work packages, kickoff brief"),
            ("development", "Development", "team-development", "Pull request with checklist"),
            ("acceptance", "Acceptance", "team-acceptance", "Acceptance report, merge"),
            ("pilot", "Pilot", "team-pilot", "Findings from real users"),
            ("review", "State review", "review-team", "Report, work packages"),
            ("retro", "Retro", "retro", "Lessons learned, proposals"),
        ],
        "loops": [("acceptance", "development", "not accepted"), ("pilot", "backlog", "findings change the next release"),
                  ("review", "development", "work packages"), ("retro", "discovery", "lessons learned")],
    },
    "game": {
        "title": "Game development",
        "phases": [
            ("design", "Design", "game-design", "Design document, specification with rule IDs"),
            ("balancing", "Balancing", "game-balancing", "Justified start values, simulation report"),
            ("production", "Production", "game-production", "Checked graphics, sound, texts"),
            ("development", "Build-in", "team-development", "Pull request with checklist"),
            ("acceptance", "Acceptance", "team-acceptance", "Acceptance report, merge"),
            ("pilot", "Play test", "team-pilot", "Findings from real players"),
            ("review", "State review", "review-team", "Report, work packages"),
            ("retro", "Retro", "retro", "Lessons learned, proposals"),
        ],
        "loops": [("acceptance", "development", "not accepted"), ("pilot", "balancing", "adjust values"),
                  ("review", "development", "work packages"), ("retro", "design", "lessons learned")],
    },
}


def split_list(value: str) -> list[str]:
    return [w.strip() for w in value.split(",") if w.strip()]


def roles_of_phase(roles: list[dict[str, str]], phase: str, workflow: str | None = None) -> list[str]:
    """Roles of a phase; with workflow only the core roles of that workflow (without modules)."""
    return [r["name"] for r in roles
            if phase in split_list(r["phase"]) and (workflow is None or workflow in split_list(r["workflow"]))]


def diagram(roles: list[dict[str, str]], workflow: str) -> list[str]:
    """Mermaid diagram of a workflow: phases with skill, core roles and handovers."""
    data = WORKFLOWS[workflow]
    lines = ["```mermaid", "flowchart TB"]
    for phase, title, skill, _ in data["phases"]:
        names = "<br/>".join(roles_of_phase(roles, phase, workflow)) or "–"
        lines.append(f'  {phase}["{title.upper()}<br/>/workflow:{skill}<br/>———<br/>{names}"]')
    phases = data["phases"]
    for (start, _, _, handover), (end, _, _, _) in zip(phases, phases[1:]):
        lines.append(f'  {start} -->|"{handover}"| {end}')
    for start, end, text in data["loops"]:
        lines.append(f'  {start} -.->|"{text}"| {end}')
    lines.append("```")
    return lines


def role_row(r: dict[str, str]) -> str:
    return (f"| `{r['name']}` | {r['abbrev']} | {r['phase']} | {cell(r['description'])} "
            f"| {r['writes']} | {cell(r['source'].split('@')[0])} |")


HEADER = ["| Role | Abbrev. | Phases | Purpose | Writes | Source |", "| --- | --- | --- | --- | --- | --- |"]


def sub_plugin_note(plugins: set[str]) -> list[str]:
    parts = sorted(p for p in plugins if p != "workflow")
    if not parts:
        return []
    names = ", ".join(f"`{p}`" for p in parts)
    return [f"Roles from the sub-plugin {names} (install with `/plugin install {parts[0]}@seb-nsu`) "
            f"are called `{parts[0]}:<role>`, the others `workflow:<role>`.", ""]


def overview(roles: list[dict[str, str]]) -> str:
    lines = [
        "# Team",
        "",
        "<!-- Generated by tools/team_overview.py from agents/*.md and plugins/workflow-*/agents/*.md. Do not edit by hand. -->",
        "",
        f"{len(roles)} roles in two workflows and {len(MODULES)} modules. Every role can be used on three",
        "levels: addressed on its own (\"let the `pricing-analyst` …\"), through the team skill",
        "of a phase or in the whole workflow. Which workflow and which modules a project",
        "uses is set in its `.claude/workflow.json` (`workflow`, `modules`).",
        "",
    ]
    for name, data in WORKFLOWS.items():
        core = [r for r in roles if name in split_list(r["workflow"])]
        lines += [
            f"## Workflow `{name}`: {data['title']}",
            "",
            "Solid arrows are handovers, dashed ones are loops back. Every box holds",
            "the skill of the phase and the core roles; roles from modules join per project.",
            "",
            *diagram(roles, name),
            "",
            f"### Core roles ({len(core)})",
            "",
            *sub_plugin_note({r["plugin"] for r in core}),
            *HEADER,
            *[role_row(r) for r in sorted(core, key=lambda r: (r["set"] != "core", r["set"], r["name"]))],
            "",
        ]
    lines += ["## Modules", ""]
    for module, text in MODULES.items():
        members = [r for r in roles if r["set"] == module]
        lines += [f"### Module `{module}`: {text} ({len(members)})", "", *sub_plugin_note({r["plugin"] for r in members}),
                  *HEADER, *[role_row(r) for r in sorted(members, key=lambda r: r["name"])], ""]
    lines += [
        "Roles with set `core` are part of every team. Which roles fit which kind of project",
        "is listed under `role-sets/` in the skill `review-team`.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    roles, errors = load_roles()
    errors += check_role_sets({r.get("name", "") for r in roles})
    if errors:
        print("\n".join(errors))
        return 1
    text = overview(roles)
    if "--check" in sys.argv:
        if not TARGET.exists() or TARGET.read_text(encoding="utf-8") != text:
            print("skills/who/TEAM.md is not up to date. Please run tools/team_overview.py.")
            return 1
        print(f"TEAM.md up to date, {len(roles)} roles.")
        return 0
    TARGET.write_text(text, encoding="utf-8")
    print(f"skills/who/TEAM.md written, {len(roles)} roles.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
