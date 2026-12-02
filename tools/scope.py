#!/usr/bin/env python3
"""Freeze the scope: "no loss of scope" is checked, not claimed.

Two levels:
1. Names: all roles, skills, phases, role sets and scripts are in tools/scope/names.json.
   Every name must still exist, in the plugin itself or in a sub-plugin under
   plugins/<name>/. New names are allowed. A renamed name is in tools/scope/renamed.json
   ({"old": "new"}); then the new name must exist.
2. Content: every text line of the hand-written parts (skills, roles, README, evals/)
   is in tools/scope/lines.txt as a short hash. Each one must still be somewhere in the plugin,
   in whatever Markdown file. Moving and moving out is free; deleting is not. If a line
   is reworded, the pair is in tools/scope/replaced.json ({"old": "...", "new": "..."}); the new
   version must then be present. If the old wording should not stay in the package (for example a
   personal reference before publication), its short hash is under "old_short" instead of "old",
   with a "reason".
   Translated lines (German 1.x to English 2.0) are in tools/scope/translated.txt, one line per old
   hash: "<old hash> <new hash> …". The old line counts as present if one of its translations is
   present ("-" marks a translation too short to count).

Usage:
    python3 tools/scope.py           # check, exit 1 on a loss
    python3 tools/scope.py --write   # write the state anew (only if the check passes)
Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "tools" / "scope"
NAMES = STORE / "names.json"
LINES = STORE / "lines.txt"
REPLACED = STORE / "replaced.json"
RENAMED = STORE / "renamed.json"
TRANSLATED = STORE / "translated.txt"

# What is frozen (written by hand or the basis of the roles).
FROZEN = ("skills/**/*.md", "agents/*.md", "plugins/*/skills/**/*.md", "plugins/*/agents/*.md",
          "README.md", "evals/*.md")
# Where a line may show up again: every Markdown file of the plugin.
FOUND_IN = ("**/*.md",)
EXCLUDED = ("docs/review/", "docs/discovery/", "docs/erkundung/", ".git/")

PLUGIN_ROOTS = lambda: [ROOT, *sorted(p for p in (ROOT / "plugins").glob("*") if p.is_dir())]


def norm(line: str) -> str:
    z = re.sub(r"\s+", " ", line).strip()
    z = re.sub(r"^(?:[-*>]|\d+\.)\s+", "", z)  # bullet characters may change
    return z


def counts(z: str) -> bool:
    return len(z) >= 12 and not re.fullmatch(r"[|:\- `~#]*", z)


def short(z: str) -> str:
    return hashlib.sha1(z.encode("utf-8")).hexdigest()[:10]


def files(patterns: tuple[str, ...]) -> list[Path]:
    found: set[Path] = set()
    for m in patterns:
        found.update(p for p in ROOT.glob(m) if p.is_file())
    return sorted(p for p in found if not any(a in p.relative_to(ROOT).as_posix() for a in EXCLUDED))


def lines(patterns: tuple[str, ...]) -> set[str]:
    result: set[str] = set()
    for path in files(patterns):
        for line in path.read_text(encoding="utf-8").splitlines():
            z = norm(line)
            if counts(z):
                result.add(z)
    return result


def names() -> dict[str, list[str]]:
    roles, skills, role_sets, scripts = set(), set(), set(), set()
    for base in PLUGIN_ROOTS():
        roles.update(p.stem for p in (base / "agents").glob("*.md"))
        skills.update(p.parent.name for p in (base / "skills").glob("*/SKILL.md"))
        role_sets.update(p.stem for p in (base / "skills").glob("*/role-sets/*.md"))
        scripts.update(f"{p.parent.parent.name}/{p.name}" for p in (base / "skills").glob("*/scripts/*.py"))
    text = (ROOT / "hooks" / "common.mjs").read_text(encoding="utf-8")
    block = re.search(r"PHASES = \[(.*?)\]", text, re.S).group(1)
    phases = re.findall(r'"([a-z]+)"', block)
    return {"roles": sorted(roles), "skills": sorted(skills), "phases": sorted(phases),
            "role_sets": sorted(role_sets), "scripts": sorted(scripts)}


def replacements() -> list[dict[str, str]]:
    return json.loads(REPLACED.read_text(encoding="utf-8")) if REPLACED.exists() else []


def renamed() -> dict[str, str]:
    data = json.loads(RENAMED.read_text(encoding="utf-8")) if RENAMED.exists() else {}
    return {k: v for k, v in data.items() if not k.startswith("_")}


def translations() -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    if TRANSLATED.exists():
        for row in TRANSLATED.read_text(encoding="utf-8").splitlines():
            parts = row.split()
            if len(parts) >= 2:
                result[parts[0]] = parts[1:]
    return result


def check() -> list[str]:
    errors: list[str] = []
    now = names()
    new_name = renamed()
    for kind, names_of_kind in json.loads(NAMES.read_text(encoding="utf-8")).items():
        for name in names_of_kind:
            if new_name.get(name, name) not in now.get(kind, []):
                errors.append(f"{kind}: {name} is missing")
    present = lines(FOUND_IN)
    present_short = {short(z) for z in present}
    translated = translations()

    replaced = {pair["old_short"] if "old_short" in pair else short(norm(pair["old"])): pair
                for pair in replacements()}

    def is_present(h: str) -> bool:
        # A translation that was reworded later counts through its pair in replaced.json.
        return h in present_short or any(t == "-" or t in present_short or t in replaced
                                         for t in translated.get(h, []))
    for pair in replacements():
        new = [norm(z) for z in pair["new"].splitlines() if counts(norm(z))]
        # A new version that was itself reworded later counts through its own pair.
        missing = [z for z in new if not is_present(short(z)) and short(z) not in replaced]
        if missing:
            errors.append(f"replaced.json: new version is missing: {missing[0][:80]}")
    for h in LINES.read_text(encoding="utf-8").split():
        if not is_present(h) and h not in replaced:
            errors.append(f"line {h} is nowhere in the plugin any more (which: git diff; move instead of "
                          "deleting, or enter the rewording in tools/scope/replaced.json)")
    return errors


def write() -> None:
    STORE.mkdir(exist_ok=True)
    old = json.loads(NAMES.read_text(encoding="utf-8")) if NAMES.exists() else {}
    new = names()
    for kind, names_of_kind in old.items():
        new[kind] = sorted(set(new.get(kind, [])) | set(names_of_kind))  # names never get lost
    NAMES.write_text(json.dumps(new, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    old_h = set(LINES.read_text(encoding="utf-8").split()) if LINES.exists() else set()
    h = old_h | {short(z) for z in lines(FROZEN)}
    LINES.write_text("\n".join(sorted(h)) + "\n", encoding="utf-8")


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--write", action="store_true")
    args = a.parse_args()
    if args.write:
        if NAMES.exists() and (errors := check()):
            print("State not written, clear up the losses first:\n" + "\n".join(errors[:40]))
            return 1
        write()
        print(f"State written: {LINES.relative_to(ROOT)}, {NAMES.relative_to(ROOT)}")
        return 0
    errors = check()
    for f in errors[:60]:
        print(f)
    if len(errors) > 60:
        print(f"… and {len(errors) - 60} more")
    print("Scope complete." if not errors else f"{len(errors)} losses.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
