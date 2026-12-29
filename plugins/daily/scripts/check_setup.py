"""Check the setup of Daily on this machine: hooks, plugins, keys.

    python3 scripts/check_setup.py             # only check, changes nothing
    python3 scripts/check_setup.py --repair    # asks before every single repair

Call it in the folder of the project in question. It checks:
- Hooks: Node present, every script from hooks.json there and able to run, hooks not turned off,
  no second rtk hook, only one plugin named "daily" enabled.
- Plugins: installed versions against the catalogue, and the catalogue against its repository.
- Keys: environment variables that the project names in .claude/workflow.json under
  "required_keys". The output only says whether they are there, never the value.

Exit code 0: fine (hints possible). 1: at least one error. Standard library only.
Idea: affaan-m/ECC, scripts/doctor.js (MIT), see sources/other-sources.md. Own code.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent
CLAUDE = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
SIGNS = {"ok": "✓", "hint": "!", "error": "✗"}


class Report:
    def __init__(self) -> None:
        self.errors = 0
        self.repairs: list[tuple[str, list[str]]] = []

    def add(self, kind: str, text: str, repair: list[str] | None = None) -> None:
        print(f"  {SIGNS[kind]} {text}")
        self.errors += kind == "error"
        if repair and (text, repair) not in self.repairs:
            self.repairs.append((text, repair))


def run(*command: str, seconds: int = 30, stdin: str | None = None) -> tuple[int, str]:
    program = shutil.which(command[0])
    if not program:
        return 127, ""
    try:
        # No prompt for credentials: git is to fail, not to wait.
        done = subprocess.run([program, *command[1:]], capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=seconds, input=stdin or "", env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    except (OSError, subprocess.TimeoutExpired):
        return 124, ""
    return done.returncode, done.stdout.strip()


def read_json(file: Path, report: Report) -> dict:
    if not file.is_file():
        return {}
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        report.add("error", f"{file} is not readable or not valid JSON.")
        return {}
    return data if isinstance(data, dict) else {}


def part(data: dict, key: str) -> dict:
    value = data.get(key)
    return value if isinstance(value, dict) else {}


def project_root() -> Path:
    code, root = run("git", "rev-parse", "--show-toplevel")
    return Path(root) if code == 0 and root else Path.cwd()


def check_hooks(report: Report, settings: list[tuple[Path, dict]], plugins: list[dict] | None) -> None:
    print("\nHooks")
    node = shutil.which("node")
    if not node:
        report.add("error", "Node.js is missing. Without Node no hook runs.")
    groups = part(read_json(PLUGIN / "hooks" / "hooks.json", report), "hooks")
    names = sorted(set(re.findall(r"/hooks/([\w.-]+\.mjs)", json.dumps(groups))))
    if not names:
        report.add("error", "hooks/hooks.json wires no script.")
    for name in names:
        script = PLUGIN / "hooks" / name
        if not script.is_file():
            report.add("error", f"{name} is wired but not there.")
        elif node and run("node", str(script), stdin="{}")[0] != 0:
            report.add("error", f"{name} does not start.")
        elif node:
            report.add("ok", f"{name} wired and able to run")

    for file, data in settings:
        if data.get("disableAllHooks") is True:
            report.add("error", f"{file} turns all hooks off (disableAllHooks).")
        if re.search(r"\brtk(?:-rewrite|\s+hook|\s+rewrite)", json.dumps(data.get("hooks", {}))):
            report.add("error", f"{file} contains its own rtk hook. Commands are rewritten twice; "
                                "remove the rtk entry under \"hooks\" by hand.")
    if not shutil.which("rtk"):
        report.add("hint", "rtk is not installed (optional); output is not shortened.")

    if plugins is None:
        return
    daily = sorted(p["id"] for p in plugins if p.get("enabled") and str(p.get("id", "")).split("@")[0] == "daily")
    if not daily:
        report.add("error", "No plugin named \"daily\" is enabled; the hooks run in no session.")
    elif len(daily) > 1:
        report.add("error", f"Two plugins are named \"daily\" ({', '.join(daily)}). Claude Code only loads the hooks of one. "
                            "Turn one off with claude plugin disable <name>.")
    else:
        report.add("ok", f"{daily[0]} is enabled")


def check_plugins(report: Report, plugins: list[dict] | None) -> None:
    print("\nPlugins")
    if plugins is None:
        report.add("hint", "claude plugin list gave nothing readable; versions of the plugins not checked.")
        return
    folder = Path(os.environ.get("CLAUDE_CODE_PLUGIN_CACHE_DIR") or CLAUDE / "plugins")
    catalogues = read_json(folder / "known_marketplaces.json", report)
    installed = part(read_json(folder / "installed_plugins.json", report), "plugins")
    enabled = [p for p in plugins if p.get("enabled")]

    outdated = set()
    for name in sorted({str(p["id"]).rpartition("@")[2] for p in enabled} & set(catalogues)):
        place = str(part(catalogues, name).get("installLocation", ""))
        if part(part(catalogues, name), "source").get("source") in ("directory", "file"):
            report.add("hint", f"Catalogue {name} is a local folder; not compared with a repository.")
            continue
        local = run("git", "-C", place, "rev-parse", "HEAD")[1]
        remote = run("git", "-C", place, "ls-remote", "origin", "HEAD")[1].split("\t")[0]
        if not local or not remote:
            report.add("hint", f"Catalogue {name}: repository not reachable, state unknown.")
        elif local != remote:
            outdated.add(name)
            report.add("hint", f"Catalogue {name} is outdated.", ["claude", "plugin", "marketplace", "update", name])

    for plugin in enabled:
        name, version = str(plugin["id"]), plugin.get("version") or "unknown"
        catalogue = name.rpartition("@")[2]
        if catalogue not in catalogues:
            continue  # not from a catalogue, for example from claude.ai
        entries = installed.get(name)
        entry = next((e for e in entries if isinstance(e, dict) and e.get("scope") == plugin.get("scope")), {}) \
            if isinstance(entries, list) else {}
        path = part(entry, "entryDeclarations").get("relativeSource")
        update = ["claude", "plugin", "update", name, "--scope", str(plugin.get("scope", "user"))]
        if catalogue in outdated:
            report.add("hint", f"{name} {version}: update after the catalogue.", update)
            continue
        if not isinstance(path, str):
            report.add("hint", f"{name} {version}: source of its own, version not compared.")
            continue
        source = Path(str(part(catalogues, catalogue).get("installLocation", ""))) / path
        expected = read_json(source / ".claude-plugin" / "plugin.json", report).get("version")
        if expected is None:
            commit = run("git", "-C", str(source), "log", "-1", "--format=%H", "--", ".")[1]
            expected = commit[:len(version)] if commit else None
        if expected is None:
            report.add("hint", f"{name} {version}: version in the catalogue not readable.")
        elif expected != version:
            report.add("error", f"{name} {version}: the catalogue has {expected}.", update)
        else:
            report.add("ok", f"{name} {version} matches the catalogue")


def required_keys(root: Path, report: Report) -> object:
    """The list from the project's configuration; the German name is read too (hooks/legacy-de.json)."""
    config = read_json(root / ".claude" / "workflow.json", report)
    if "required_keys" in config:
        return config["required_keys"]
    legacy = part(read_json(PLUGIN / "hooks" / "legacy-de.json", report), "keys")
    return next((config[old] for old, new in legacy.items() if new == "required_keys" and old in config), None)


def check_keys(report: Report, root: Path, settings: list[tuple[Path, dict]]) -> None:
    print("\nKeys")
    names = required_keys(root, report) or []
    if not isinstance(names, list):
        report.add("error", "\"required_keys\" in .claude/workflow.json is not a list.")
        return
    if not names:
        report.add("ok", "The project names no required keys.")
    for number, name in enumerate(names, 1):
        if not isinstance(name, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]*", name):
            # Do not print it: perhaps the key itself is here by mistake.
            report.add("error", f"Entry {number} under \"required_keys\" is not the name of an environment variable.")
        elif os.environ.get(name) or any(part(d, "env").get(name) for _, d in settings):
            report.add("ok", f"{name} present")
        else:
            report.add("error", f"{name} is missing. Set it in the environment, do not write it into a file in the repository.")


def repair(report: Report) -> None:
    """Offer every repair on its own; without a yes nothing happens."""
    if not report.repairs:
        print("\nNothing this script can repair.")
        return
    if not sys.stdin.isatty():
        print("\nRepairing needs a question in the terminal; nothing changed.")
        return
    print("\nRepair")
    for text, command in report.repairs:
        print(f"  {text}\n    Command: {' '.join(command)}")
        try:
            answer = input("    Run it? [y/N] ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\n  Cancelled.")
            return
        if answer not in ("y", "yes", "j", "ja"):
            print("    Skipped.")
            continue
        code = run(*command, seconds=300)[0]
        print("    Done." if code == 0 else f"    Failed (exit code {code}).")
    print("  Then /reload-plugins or a new session, and this script once more.")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Check the setup of Daily")
    parser.add_argument("--repair", action="store_true", help="offer repairs, each with a question")
    args = parser.parse_args()

    report = Report()
    root = project_root()
    print(f"Setup of Daily, project {root}")
    files = [CLAUDE / "settings.json", root / ".claude" / "settings.json", root / ".claude" / "settings.local.json"]
    settings = [(file, read_json(file, report)) for file in dict.fromkeys(files)]
    try:
        plugins = json.loads(run("claude", "plugin", "list", "--json")[1])
        plugins = [p for p in plugins if isinstance(p, dict) and p.get("id")] if isinstance(plugins, list) else None
    except ValueError:
        plugins = None

    check_hooks(report, settings, plugins)
    check_plugins(report, plugins)
    check_keys(report, root, settings)
    print(f"\n{report.errors} errors." if report.errors else "\nNo errors.")
    if args.repair:
        repair(report)
    elif report.repairs:
        print("Repair with a question before each step: add --repair")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
