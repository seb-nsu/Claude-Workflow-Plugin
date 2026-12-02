#!/usr/bin/env python3
"""Reconcile: does the latest handoff still match the real state of the repository?

Run in the project's root directory:
    python3 reconcile.py
    python3 reconcile.py --json
    python3 reconcile.py --file docs/handoff/2026-11-19-wp3.md

Reads the newest handoff (or the one `CURRENT.md` points to), compares the state it names
with branch, commit and working tree, and lists differences.
Changes nothing. Exit code 0: reconcile ran. Exit code 1: no handoff found.
Handoffs written in German by version 1.x (`docs/uebergabe/`, `AKTUELL.md`, "Stand:") are
read as well. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

STATE = re.compile(r"^-\s*(?:State|Stand):\s*`([0-9a-f]{7,40})`(?:\s*(?:on|auf)\s*`([^`]+)`)?", re.M)
CHECK = re.compile(r"^-\s*(?:Check command|Prüfbefehl):\s*(.+)$", re.M)
WORKING_TREE = re.compile(r"^-\s*(?:Working tree|Arbeitsverzeichnis):\s*(\S+)", re.M)
CLOSING_WORDS = ("Partly done", "Not done", "Already done", "Done", "Duplicate",
                 "Teilweise erledigt", "Nicht erledigt", "Schon erledigt", "Erledigt", "Doppelt")
BLOCKED = re.compile(r"^(?:blocked|blockiert):\s*\S.*,\s*(?:needs|braucht):\s*\S", re.I)
LINK = re.compile(r"\(([^)\s]+\.md)\)")
SECTION = re.compile(r"^##\s+(.+?)\s*$", re.M)
PATH = re.compile(r"`([^`\s]+)`")
# Section names: English first, then the German names of version 1.x.
SECTIONS = {"next step": ("next step", "nächster schritt"), "open": ("open", "offen"),
            "changed": ("changed", "geändert"), "outcome": ("outcome", "abschluss")}
CURRENT = ("CURRENT.md", "AKTUELL.md")


def git(*args: str) -> tuple[int, str]:
    try:
        run = subprocess.run(["git", *args], capture_output=True, text=True)
    except OSError:
        return 1, ""
    # Only strip the line end: `git status --porcelain` starts with meaningful spaces.
    return run.returncode, run.stdout.rstrip()


def plugin_name() -> str:
    """Name of the plugin this script comes from (daily or workflow).

    The script is the same in both plugins (test: tools/test_shared_parts.py); only the
    hint about the skill names its own plugin.
    """
    manifest = Path(__file__).resolve().parents[3] / ".claude-plugin" / "plugin.json"
    try:
        name = json.loads(manifest.read_text(encoding="utf-8")).get("name")
    except (OSError, ValueError, AttributeError):
        name = None
    return name if isinstance(name, str) and name else "daily"


def notes_dir() -> str:
    folder = "docs"
    config = Path(".claude/workflow.json")
    if config.exists():
        try:
            data = json.loads(config.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                for key in ("notes_dir", "notizordner"):
                    if isinstance(data.get(key), str) and data[key].strip():
                        folder = data[key].strip()
                        break
        except json.JSONDecodeError:
            pass
    return folder


def folder() -> Path:
    """`<notes_dir>/handoff`; the German folder of version 1.x only while the new one is missing."""
    new, old = Path(notes_dir()) / "handoff", Path(notes_dir()) / "uebergabe"
    return old if not new.is_dir() and old.is_dir() else new


def find(given: str | None) -> Path | None:
    if given:
        path = Path(given)
        return path if path.exists() else None
    base = folder()
    for name in CURRENT:
        current = base / name
        if current.exists():
            for target in LINK.findall(current.read_text(encoding="utf-8")):
                candidate = (base / target).resolve() if not Path(target).is_absolute() else Path(target)
                if candidate.exists() and candidate.name not in CURRENT:
                    return candidate
    files = sorted(p for p in base.glob("*.md") if p.name not in CURRENT) if base.is_dir() else []
    return files[-1] if files else None


def own(path: str) -> bool:
    """Is the path inside the handoff folder?"""
    return Path(path).as_posix().startswith(folder().as_posix().rstrip("/") + "/")


def sections(text: str) -> dict[str, str]:
    """Content per second-level heading, keyed by the English name in lower case."""
    found = list(SECTION.finditer(text))
    raw = {}
    for number, match in enumerate(found):
        end = found[number + 1].start() if number + 1 < len(found) else len(text)
        raw[match.group(1).lower()] = text[match.end():end].strip()
    result = dict(raw)
    for key, names in SECTIONS.items():
        result[key] = next((raw[n] for n in names if raw.get(n)), "")
    return result


def reconcile(file: Path) -> dict:
    text = file.read_text(encoding="utf-8")
    parts = sections(text)
    result: dict = {"handoff": str(file), "state": None, "branch": None, "check_command": None,
                    "next_step": parts["next step"], "open": parts["open"],
                    "differences": [], "notes": []}
    differs = result["differences"].append

    check = CHECK.search(text)
    if check:
        result["check_command"] = check.group(1).strip()

    state = STATE.search(text)
    if not state:
        differs("The handoff names no state (line \"- State: `<commit>` on `<branch>`\"). "
                "Its evidence cannot be tied to a commit.")
    else:
        result["state"], result["branch"] = state.group(1), state.group(2)

    code, in_repo = git("rev-parse", "--is-inside-work-tree")
    if code != 0 or in_repo != "true":
        result["notes"].append("Not a git repository: branch, commit and working tree were not checked.")
        return result

    _, head = git("rev-parse", "--short", "HEAD")
    _, branch = git("rev-parse", "--abbrev-ref", "HEAD")
    result["now"] = {"state": head, "branch": branch}

    if result["branch"] and branch and result["branch"] != branch:
        differs(f"Branch is `{branch}`, the handoff names `{result['branch']}`.")

    if result["state"]:
        code, full = git("rev-parse", "--verify", "--quiet", result["state"] + "^{commit}")
        if code != 0:
            differs(f"Commit `{result['state']}` from the handoff does not exist in this repository "
                    "(other clone, rewritten history or not fetched yet).")
        else:
            _, head_full = git("rev-parse", "HEAD")
            if full != head_full:
                ancestor, _ = git("merge-base", "--is-ancestor", full, "HEAD")
                if ancestor == 0:
                    _, count = git("rev-list", "--count", f"{full}..HEAD")
                    _, paths = git("diff", "--name-only", f"{full}..HEAD")
                    # The handoff itself is written after the state it names. It does not count.
                    listing = [d for d in paths.splitlines() if not own(d)]
                    if listing:
                        result["since"] = {"commits": int(count or 0), "files": listing[:40], "files_total": len(listing)}
                        differs(f"{count} commits were added since the handoff ({len(listing)} changed files). "
                                "The handoff's evidence applies to the old state and must be collected again for these files.")
                else:
                    differs(f"The current state `{head}` does not build on `{result['state']}` "
                            "(other branch or reset).")

    _, dirty = git("status", "--porcelain", "--untracked-files=all")
    lines = [z for z in dirty.splitlines() if not own(z[3:].strip('"'))]
    if lines:
        result["unsaved"] = [z[3:] for z in lines[:40]]
        differs(f"{len(lines)} uncommitted changes in the working tree. They are in no handoff.")

    missing = []
    for path in PATH.findall(parts["changed"]):
        if "/" in path or "." in path:
            clean = path.split(":")[0].rstrip("/")
            if not any(z in clean for z in "*<>") and not Path(clean).exists():
                missing.append(clean)
    if missing:
        result["missing_paths"] = sorted(set(missing))
        differs("Named as changed, but not present: " + ", ".join(f"`{p}`" for p in sorted(set(missing))[:10]))

    # WP-15: evidence only for a clean state.
    tree = WORKING_TREE.search(text)
    if not tree:
        result["evidence"] = "not checked"
        result["notes"].append("The handoff says nothing about the working tree (line \"- Working tree: "
                               "clean | unsaved\"). Its evidence counts as \"not checked\".")
    elif tree.group(1).lower().startswith(("unsaved", "ungesichert")):
        result["evidence"] = "unsaved state"
        differs("The handoff's evidence was collected in an unsaved state (uncommitted changes). "
                "It does not count towards \"done\" and must be collected again on a clean state.")
    else:
        result["evidence"] = "clean state"

    # WP-03: closing line with a fixed first word, blocked items with reason and unblocker.
    for section in ("outcome", "open"):
        for line in parts[section].splitlines():
            entry = line.strip().lstrip("-*").strip()
            if not entry:
                continue
            if entry.lower().startswith(("blocked", "blockiert")):
                if not BLOCKED.match(entry):
                    result["notes"].append(f"Blocked without \"reason, needs: …\": {entry[:120]}")
            elif section == "outcome":
                word = entry.split(":", 1)[1].strip() if ":" in entry else ""
                if not word.startswith(CLOSING_WORDS):
                    result["notes"].append(
                        f"Outcome without a fixed word ({', '.join(CLOSING_WORDS[:5])}): {entry[:120]}")

    if not result["next_step"]:
        result["notes"].append("The handoff names no next step.")
    if result["check_command"] and result.get("since"):
        result["notes"].append("The check command ran for the old state. Run it again before continuing.")
    return result


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--file", help="a specific handoff instead of the newest")
    a.add_argument("--json", action="store_true", help="print the result as JSON")
    args = a.parse_args()

    file = find(args.file)
    if file is None:
        message = f"No handoff found (searched in `{folder()}`). `/{plugin_name()}:handoff` creates one."
        print(json.dumps({"handoff": None, "message": message}, ensure_ascii=False, indent=2) if args.json else message)
        return 1

    result = reconcile(file)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print(f"Reconciling with `{result['handoff']}`\n")
    if result["state"]:
        print(f"  Handoff: `{result['state']}`" + (f" on `{result['branch']}`" if result["branch"] else ""))
    if result.get("now"):
        print(f"  Now:     `{result['now']['state']}` on `{result['now']['branch']}`")
    if result["check_command"]:
        print(f"  Check command according to the handoff: {result['check_command']}")
    print()
    if result["differences"]:
        for text in result["differences"]:
            print(f"  ! {text}")
    else:
        print("  ✓ State, branch and working tree match the handoff.")
    for text in result["notes"]:
        print(f"  → {text}")
    if result["next_step"]:
        print("\nNext step according to the handoff:\n")
        for line in result["next_step"].splitlines():
            print(f"  {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
