#!/usr/bin/env python3
"""Fetch Spürnase into the package: copy the source from a clone to plugins/spuernase/source/.

Spürnase is started as an MCP server with `uvx` from this folder, so that the package manages without
access to a further repository. Fetch a new version:

    python3 tools/fetch_spuernase.py <path-to-spuernase-clone>

Only the parts needed to build and read are copied (see PARTS); tests and
development files stay in the Spürnase repository. The commit ends up in source/ORIGIN.json,
the instructions for the CLI as a skill under plugins/spuernase/skills/spuernase/.
The copy keeps the language of its repository. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "plugins" / "spuernase"
SOURCE = TARGET / "source"
PARTS = ("LICENSE", "README.md", "pyproject.toml", "spuernase")
NOT_NEEDED = shutil.ignore_patterns("__pycache__", "*.pyc")
NOTE = ("> **Copy in the workflow package.** Installation as a plugin for Claude Code: see "
        "[`../README.md`](../README.md) (`/plugin install spuernase@seb-nsu`). The commands below with "
        "`git+https://github.com/seb-nsu/Spuernase` assume access to the Spürnase repository; "
        "from this folder it also works with `uvx --from \"<path-to-source>[all]\" spuernase …`.\n\n")
# Note line of version 1.x, replaced when the copy is renewed.
OLD_NOTE = re.compile(r"\A> \*\*Kopie im Workflow-Paket\.\*\*.*?\n\n", re.S)


def version(pyproject: Path) -> str:
    match = re.search(r'^version\s*=\s*"([^"]+)"', pyproject.read_text(encoding="utf-8"), re.M)
    return match.group(1) if match else ""


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("clone", help="folder of a Spürnase clone at the wanted state")
    clone = Path(a.parse_args().clone).resolve()
    if not (clone / "pyproject.toml").exists() or not (clone / "spuernase").is_dir():
        print(f"{clone} is not a Spürnase clone.", file=sys.stderr)
        return 1
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=clone, capture_output=True, text=True).stdout.strip()
    clean = not subprocess.run(["git", "status", "--porcelain"], cwd=clone, capture_output=True, text=True).stdout.strip()

    if SOURCE.exists():
        shutil.rmtree(SOURCE)
    SOURCE.mkdir(parents=True)
    for part in PARTS:
        start = clone / part
        if start.is_dir():
            shutil.copytree(start, SOURCE / part, ignore=NOT_NEEDED)
        else:
            shutil.copy2(start, SOURCE / part)
    # The Spürnase repository is not public: whoever reads the copy should find the way through the plugin.
    readme = SOURCE / "README.md"
    text = OLD_NOTE.sub("", readme.read_text(encoding="utf-8"))
    # The section "Eingebunden in" names projects that are not public; it is dropped in the package.
    text = re.sub(r"^## Eingebunden in\n.*?(?=^## )", "", text, flags=re.S | re.M)
    readme.write_text(NOTE + text, encoding="utf-8")
    (TARGET / "skills" / "spuernase").mkdir(parents=True, exist_ok=True)
    shutil.copy2(clone / "SKILL.md", TARGET / "skills" / "spuernase" / "SKILL.md")
    origin = {"repository": "Spuernase", "commit": commit or None, "clean": clean,
              "version": version(SOURCE / "pyproject.toml"), "parts": list(PARTS) + ["SKILL.md"]}
    (SOURCE / "ORIGIN.json").write_text(json.dumps(origin, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Spürnase {origin['version']} ({(commit or '?')[:8]}) fetched to {SOURCE.relative_to(ROOT)}.")
    if not clean:
        print("Note: the clone had uncommitted changes.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
