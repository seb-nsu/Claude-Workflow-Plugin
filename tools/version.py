#!/usr/bin/env python3
"""Version of the package: the same in all manifests, after semver.

    python3 tools/version.py            # show the current version
    python3 tools/version.py 1.1.0      # set it in all manifests
    python3 tools/version.py --check [--base origin/main]   # does a change reach the users?

Claude Code only delivers a new state when the version rises. Changes on `main`
without a new version do not reach the users. That is why `--check` compares with the base:
if a shipped file has changed, the version must be higher than there and CHANGELOG.md must have a
section for it. In doubt a file counts as shipped; what does not count is in NOT_SHIPPED.
Exit code 0: fine. 1: something is missing. 2: not checked. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
MAIN_MANIFEST = ".claude-plugin/plugin.json"

# Lies in the repository, but has no effect in a user's session: checks, documentation, origin.
NOT_SHIPPED = re.compile(
    r"^(\.github/|docs/|sources/|tools/|evals/|plugins/[^/]+/tests/"
    r"|\.gitignore$|\.gitleaks\.toml$|LICENSE$|(plugins/[^/]+/)?README(\.de)?\.md$"
    r"|(CLAUDE|AGENTS|CONTRIBUTING|CHANGELOG)\.md$)")
# Exceptions from it: skills read the two texts, users install for Codex and Cursor with ports.py.
SHIPPED_ANYWAY = {"evals/feedback.md", "evals/trial-run.md", "tools/ports.py"}


def manifests() -> list[Path]:
    return [ROOT / ".claude-plugin" / "plugin.json", ROOT / "plugin.json",
            ROOT / ".cursor-plugin" / "plugin.json",
            *sorted(ROOT.glob("plugins/*/.claude-plugin/plugin.json")),
            *sorted(ROOT.glob("plugins/*/.cursor-plugin/plugin.json")),
            *sorted(ROOT.glob("plugins/*/plugin.json"))]


def shipped(path: str) -> bool:
    return path in SHIPPED_ANYWAY or not NOT_SHIPPED.match(path)


def git(*arguments: str) -> str:
    run = subprocess.run(["git", "-c", "core.quotePath=false", *arguments], cwd=ROOT, capture_output=True,
                         text=True, encoding="utf-8")
    if run.returncode != 0:
        raise RuntimeError(run.stderr.strip() or f"git {arguments[0]} failed")
    return run.stdout


def number(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def check(base: str) -> int:
    known = {p.relative_to(ROOT).as_posix(): json.loads(p.read_text(encoding="utf-8")).get("version")
             for p in manifests()}
    now = known[MAIN_MANIFEST]
    errors = [f"{path} says {version}, {MAIN_MANIFEST} says {now}" for path, version in known.items() if version != now]
    try:
        # Everything since the branch left the base, including what is not committed yet.
        start = git("merge-base", base, "HEAD").strip()
        changed = git("diff", "--name-only", "--no-renames", start).splitlines()
        changed += git("ls-files", "--others", "--exclude-standard").splitlines()
        # The version is compared with the tip: another change may have used up the number meanwhile.
        before = json.loads(git("show", f"{base}:{MAIN_MANIFEST}"))["version"]
        errors += [f"{path} is a manifest that tools/version.py does not know"
                   for path in git("ls-files", "*plugin.json").splitlines() if path not in known]
    except (RuntimeError, ValueError, KeyError) as error:
        print(f"Not checked: comparison with {base} is not possible ({error}).", file=sys.stderr)
        return 2
    affected = sorted({path for path in changed if shipped(path)})
    if affected and number(now) <= number(before):
        errors.append(f"{len(affected)} shipped files changed, but the version stays at {now} (base: {before}). "
                      "The change does not reach the users. Set a higher one: python3 tools/version.py <x.y.z>\n    "
                      + "\n    ".join(affected[:20]) + ("\n    …" if len(affected) > 20 else ""))
    if number(now) < number(before):
        errors.append(f"the version falls from {before} to {now}")
    log = ROOT / "CHANGELOG.md"
    if not log.exists() or not re.search(rf"(?m)^## {re.escape(now)}\b", log.read_text(encoding="utf-8")):
        errors.append(f"CHANGELOG.md has no section `## {now}`")
    for error in errors:
        print(f"  {error}")
    print(f"{len(errors)} errors." if errors else
          f"Version {now} (base: {before}), {len(affected)} shipped files changed. Fine.")
    return 1 if errors else 0


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("new", nargs="?", help="new version of the form 1.2.3")
    a.add_argument("--check", action="store_true", help="compare with the base instead of setting")
    a.add_argument("--base", default="origin/main", help="state to compare with (default: origin/main)")
    args = a.parse_args()
    if args.check:
        return check(args.base)
    if args.new is None:
        versions = {json.loads(p.read_text(encoding="utf-8")).get("version") for p in manifests()}
        print(", ".join(sorted(str(v) for v in versions)))
        return 0 if len(versions) == 1 else 1
    if not SEMVER.match(args.new):
        print(f"{args.new} is not a version of the form 1.2.3.", file=sys.stderr)
        return 1
    for path in manifests():
        data = json.loads(path.read_text(encoding="utf-8"))
        data["version"] = args.new
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Version {args.new} set in {len(manifests())} manifests.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
