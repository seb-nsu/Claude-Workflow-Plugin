#!/usr/bin/env python3
"""Fetch Backlog-Check and Accessibility into the package: copy the source from a clone to
plugins/<plugin>/source/.

Both tools lie in the package as a copy, so that others manage without access to further repositories
and the team skills can call them from the plugin folder. Fetch a new version:

    python3 tools/fetch_tool.py backlog-check <path-to-backlog-check-clone>
    python3 tools/fetch_tool.py accessibility <path-to-accessibility-clone>

Copied is what is needed to run and read (see TOOLS); tests of the tools,
development files and the rules of their repositories (CLAUDE.md) stay there. The commit
ends up in source/ORIGIN.json. For the accessibility tool, its skill is written with a
section on setting it up from the package to plugins/accessibility/skills/; the
wording of the original stays complete. The copies keep the language of their repositories.
Standard library only.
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
NOT_NEEDED = shutil.ignore_patterns("__pycache__", "*.pyc", "node_modules", "reports", "test-results",
                                    "playwright-report", ".DS_Store")

MIT = """MIT License

Copyright (c) 2026 seb-nsu

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

# Section that is inserted into the accessibility tool's skill after the first heading.
A11Y_SETUP = """## In the package

The supertest lies as a copy in this plugin under `source/` (two levels above this
skill folder; in the workflow plugin under `${CLAUDE_PLUGIN_ROOT}/plugins/accessibility/source/`).
All paths below (`docs/`, `tests/`, `a11y.config.ts`, `npm run …`) refer to a
working copy of it, never to the plugin folder itself.

- **Set up (once per project, with the human's consent):** copy `source/` without
  `ORIGIN.json` to `<project>/barrierefreiheit/` and run `npm ci` and
  `npx playwright install chromium` there. Requirement: Node 22.18 or newer.
  `node_modules/` and `reports/` belong in the `.gitignore`.
- **Already set up:** If `barrierefreiheit/a11y.config.ts` exists, use this copy and do
  not copy again; pages, states and baseline in it belong to the project.
- **CI:** The template is in `barrierefreiheit/.github/workflows/barrierefreiheit.yml`. It only takes effect
  under the project's `.github/workflows/`, with `working-directory: barrierefreiheit`.
- **In the workflow plugin:** The role `accessibility-auditor` reads `reports/ergebnis.json` and
  the report and judges the candidates and the list "Bleibt manuell" (phase 4).
"""

TOOLS = {
    "backlog-check": {
        "repository": "Backlog-Check",
        "check": ("pyproject.toml", "src/backlog_check"),
        "parts": ("LICENSE", "README.md", "pyproject.toml", "src", "docs/KONZEPT.md"),
        "version": ("pyproject.toml", r'^version\s*=\s*"([^"]+)"'),
        # Published: no names and no private repositories in the package.
        "drop": {"docs/KONZEPT.md": "## Verwendung durch "},
    },
    "accessibility": {
        "repository": "Accessibility",
        "check": ("package.json", "tests/supertest.spec.ts"),
        "parts": ("README.md", "package.json", "package-lock.json", "a11y.config.ts", "a11y-baseline.json",
                  "playwright.config.ts", "tsconfig.json", "supertest.sh", "supertest.bat", ".gitignore",
                  "demo", "docs", "scripts", "templates", "tests", ".github/workflows/barrierefreiheit.yml"),
        "version": ("package.json", r'"version"\s*:\s*"([^"]+)"'),
        # Published: no real domains in demo data (rule 3 of the blueprint).
        "replace": {"@beispiel.de": "@example.org", "example.de": "example.org"},
    },
}


def git(clone: Path, *command: str) -> str:
    return subprocess.run(["git", *command], cwd=clone, capture_output=True, text=True).stdout.strip()


def a11y_skill(original: str) -> str:
    """Original skill with the setup section after the first heading."""
    parts = re.split(r"(?m)^(# .+\n)", original, maxsplit=1)
    if len(parts) != 3:
        return original.rstrip("\n") + "\n\n" + A11Y_SETUP
    front, title, rest = parts
    paragraph, _, after = rest.lstrip("\n").partition("\n\n")
    return f"{front}{title}\n{paragraph}\n\n{A11Y_SETUP}\n{after}"


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("tool", choices=sorted(TOOLS))
    a.add_argument("clone", help="folder of a clone at the wanted state")
    args = a.parse_args()
    kind = TOOLS[args.tool]
    clone = Path(args.clone).resolve()
    if not all((clone / p).exists() for p in kind["check"]):
        print(f"{clone} is not a clone of {kind['repository']}.", file=sys.stderr)
        return 1
    commit = git(clone, "rev-parse", "HEAD")
    clean = not git(clone, "status", "--porcelain")

    target = ROOT / "plugins" / args.tool
    source = target / "source"
    if source.exists():
        shutil.rmtree(source)
    source.mkdir(parents=True)
    for part in kind["parts"]:
        start, end = clone / part, source / part
        end.parent.mkdir(parents=True, exist_ok=True)
        if start.is_dir():
            shutil.copytree(start, end, ignore=NOT_NEEDED)
        else:
            shutil.copy2(start, end)
    adjusted = []
    for name, heading in kind.get("drop", {}).items():
        path = source / name
        text = path.read_text(encoding="utf-8")
        new = re.sub(rf"(?ms)^{re.escape(heading)}.*?(?=^## |\Z)", "", text)
        if new != text:
            path.write_text(new.rstrip("\n") + "\n", encoding="utf-8")
            adjusted.append(f"{name}: section \"{heading.strip('# ')}…\" removed (private project)")
    for old, new in kind.get("replace", {}).items():
        changed = 0
        for path in sorted(source.rglob("*")):
            try:
                text = path.read_text(encoding="utf-8") if path.is_file() else None
            except UnicodeDecodeError:
                continue
            if text and old in text:
                path.write_text(text.replace(old, new), encoding="utf-8")
                changed += 1
        if changed:
            adjusted.append(f"\"{old}\" replaced by \"{new}\" in {changed} files (no real domains)")
    licence = "LICENSE"
    if (source / "LICENSE").exists():
        text = (source / "LICENSE").read_text(encoding="utf-8")
        new = re.sub(r"(?m)^(Copyright \(c\) \d{4}) .+$", r"\1 seb-nsu", text)
        if new != text:
            (source / "LICENSE").write_text(new, encoding="utf-8")
            adjusted.append("LICENSE: rights holder as seb-nsu (the same holder, without the full name)")
    if not (source / "LICENSE").exists():
        # The accessibility repository has no licence file (state 2026-12-02); MIT applies in the package.
        (source / "LICENSE").write_text(MIT, encoding="utf-8")
        licence = "LICENSE (MIT, added in the package; the repository has none)"
    if args.tool == "accessibility":
        original = (clone / ".claude" / "skills" / "a11y-supertest" / "SKILL.md").read_text(encoding="utf-8")
        (target / "skills" / "a11y-supertest").mkdir(parents=True, exist_ok=True)
        (target / "skills" / "a11y-supertest" / "SKILL.md").write_text(a11y_skill(original), encoding="utf-8")

    name, pattern = kind["version"]
    match = re.search(pattern, (source / name).read_text(encoding="utf-8"), re.M)
    origin = {"repository": kind["repository"], "commit": commit or None, "clean": clean,
              "version": match.group(1) if match else "", "licence": licence, "adjusted": adjusted, "parts": list(kind["parts"])}
    (source / "ORIGIN.json").write_text(json.dumps(origin, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{kind['repository']} {origin['version']} ({(commit or '?')[:8]}) fetched to {source.relative_to(ROOT)}.")
    if not clean:
        print("Note: the clone had uncommitted changes.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
