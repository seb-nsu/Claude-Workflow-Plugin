#!/usr/bin/env python3
"""Excerpt from TEAM.md for the current project.

Run in the project's root folder:
    python3 view.py                    # workflow and modules from .claude/workflow.json
    python3 view.py --workflow game    # set the workflow (without workflow.json)
    python3 view.py --all              # the whole TEAM.md

Prints the head, the section of the workflow and the switched-on modules. For every
module not switched on there is one line with purpose and role names, so that `who`
can point to it. Without workflow.json and without --workflow only the head comes, with the
request to ask about product or game. A workflow.json with the German names of version 1.x
is read too. Changes nothing. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blueprint" / "scripts"))
from legacy import from_legacy  # noqa: E402

TEAM = Path(__file__).resolve().parent.parent / "TEAM.md"
WORKFLOW = re.compile(r"^## Workflow `([a-z]+)`", re.M)
MODULE = re.compile(r"^### Module `([a-z]+)`: (.+?) \(\d+\)$", re.M)
ROLE = re.compile(r"^\| `([a-z0-9-]+)` \|", re.M)
SUB_PLUGIN = re.compile(r"sub-plugin `(workflow-[a-z]+)`")


def parts(text: str) -> tuple[str, dict[str, str], dict[str, tuple[str, str]], str]:
    """Head, workflows {name: section}, modules {name: (purpose, section)}, end."""
    first = WORKFLOW.search(text)
    modules_start = text.index("## Modules")
    head = text[: first.start()] if first else text[:modules_start]
    workflows: dict[str, str] = {}
    matches = list(WORKFLOW.finditer(text[:modules_start]))
    for i, t in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else modules_start
        workflows[t.group(1)] = text[t.start():end]
    rest = text[modules_start:]
    modules: dict[str, tuple[str, str]] = {}
    mt = list(MODULE.finditer(rest))
    end_start = len(rest)
    if mt:
        # The end starts after the last table row of the last module.
        last = rest[mt[-1].end():]
        table = list(re.finditer(r"^\|.*\|$", last, re.M))
        end = table[-1].end() if table else 0
        end_start = mt[-1].end() + end
    for i, t in enumerate(mt):
        end = mt[i + 1].start() if i + 1 < len(mt) else end_start
        modules[t.group(1)] = (t.group(2), rest[t.start():end])
    return head, workflows, modules, rest[end_start:]


def read_config() -> tuple[dict | None, str]:
    path = Path.cwd() / ".claude" / "workflow.json"
    if not path.exists():
        return None, "no `.claude/workflow.json`"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return None, f"`.claude/workflow.json` not readable ({error})"
    return (from_legacy(data) if isinstance(data, dict) else None), "`.claude/workflow.json` is not an object"


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--workflow", choices=("product", "game"))
    a.add_argument("--all", action="store_true")
    args = a.parse_args()
    text = TEAM.read_text(encoding="utf-8")
    if args.all:
        print(text)
        return 0
    head, workflows, modules, end = parts(text)
    config, reason = read_config()
    workflow = args.workflow or (config or {}).get("workflow") or ("product" if config is not None else None)
    if workflow not in workflows:
        print(head.rstrip())
        print(f"\nNo workflow known ({reason}). Ask whether it is about a product or a game, "
              "and then call again with `--workflow product` or `--workflow game`.")
        return 0
    chosen = [m for m in (config or {}).get("modules", []) if isinstance(m, str)]
    print(head.rstrip(), end="\n\n")
    print(f"Excerpt for this project: workflow `{workflow}`, modules: "
          f"{', '.join(f'`{m}`' for m in chosen) or 'none'}. Whole overview: `--all`.\n")
    print(workflows[workflow].rstrip(), end="\n\n")
    unknown = [m for m in chosen if m not in modules]
    if unknown:
        print(f"Unknown modules in workflow.json: {', '.join(unknown)}.\n")
    for name in chosen:
        if name in modules:
            print(modules[name][1].rstrip(), end="\n\n")
    off = [m for m in modules if m not in chosen]
    if off:
        print("## Modules not switched on\n")
        for name in off:
            purpose, section = modules[name]
            part = SUB_PLUGIN.search(section)
            plugin = f" (plugin `{part.group(1)}`)" if part else ""
            print(f"- `{name}`: {purpose}{plugin}. Roles: {', '.join(ROLE.findall(section))}")
        print()
    print(end.strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
