#!/usr/bin/env python3
"""Collect metrics per run and evaluate them across runs (step 5).

Run in the project's root directory:
    python3 metrics.py collect docs/acceptance/2026-11-20-12 --package WP3 [--cost "about $4"]
    python3 metrics.py evaluate [--min-runs 3] [--json]

`collect` reads the notes files of a run (`<run>/notes/*.md`) and appends one row per role
to `<notes_dir>/metrics.csv`:
  - findings: table rows whose first cell is an ID like `LD-07`, with priority,
  - attempts: highest number from lines "… attempt <n> …" (count from team-development),
  - cost only if given with --cost; otherwise "not collected".
A second `collect` of the same run replaces its rows.

`evaluate` summarises: per role runs, findings and runs without a finding of its own (with a
proposal to check from --min-runs runs without a finding), per package acceptance rounds and
the highest number of attempts. With --json machine-readable.

Nothing is estimated: what is not in the notes is missing or called "not collected".
Notes and metrics from version 1.x (`notizen/`, `kennzahlen.csv`, German priorities) are read too.
Standard library only. Exit code 0: ran. 1: nothing found or error.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path

FIELDS = ["date", "run", "phase", "package", "role", "findings", "critical", "major", "minor",
          "attempts_max", "cost"]
# Columns of the German file of version 1.x.
OLD_FIELDS = dict(zip(["datum", "lauf", "phase", "paket", "rolle", "funde", "kritisch", "wichtig", "kosmetisch",
                       "anlaeufe_max", "kosten"], FIELDS))
ID = re.compile(r"^[A-Z]{1,5}-\d{1,4}$")
ATTEMPT = re.compile(r"\b(?:attempt|Anlauf)\s+(\d+)\b", re.I)
PRIORITIES = {"critical": "critical", "major": "major", "minor": "minor",
              "kritisch": "critical", "wichtig": "major", "kosmetisch": "minor"}
NOT_COLLECTED = "not collected"


def notes_dir() -> Path:
    config = Path(".claude/workflow.json")
    if config.exists():
        try:
            data = json.loads(config.read_text(encoding="utf-8"))
            for key in ("notes_dir", "notizordner"):
                if isinstance(data, dict) and isinstance(data.get(key), str) and data[key].strip():
                    return Path(data[key].strip())
        except json.JSONDecodeError:
            pass
    return Path("docs")


def file() -> Path:
    return notes_dir() / "metrics.csv"


def read() -> list[dict]:
    path = file() if file().exists() else notes_dir() / "kennzahlen.csv"
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    return [{OLD_FIELDS.get(k, k): v for k, v in row.items()} for row in rows]


def write(rows: list[dict]) -> None:
    file().parent.mkdir(parents=True, exist_ok=True)
    with file().open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, delimiter=";", lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def count_note(text: str) -> dict:
    found = {"findings": 0, "critical": 0, "major": 0, "minor": 0}
    attempts = 0
    for line in text.splitlines():
        if line.lstrip().startswith("|"):
            cells = [z.strip().strip("`") for z in line.strip().strip("|").split("|")]
            if cells and ID.match(cells[0]):
                found["findings"] += 1
                for cell in cells[1:]:
                    if cell.lower() in PRIORITIES:
                        found[PRIORITIES[cell.lower()]] += 1
                        break
        for match in ATTEMPT.finditer(line):
            attempts = max(attempts, int(match.group(1)))
    return {**found, "attempts_max": attempts}


def phase_of(run: Path) -> str:
    parts = run.as_posix().split("/")
    base = notes_dir().as_posix().strip("/").split("/")
    return parts[len(base)] if parts[:len(base)] == base and len(parts) > len(base) else "unknown"


def collect(run: Path, package: str, cost: str | None) -> int:
    folder = run / "notes" if (run / "notes").is_dir() else run / "notizen"
    notes = sorted(p for p in folder.glob("*.md") if not p.name.startswith("00-"))
    if not notes:
        print(f"No notes files under {run}/notes/. Nothing collected.")
        return 1
    date = re.search(r"\d{4}-\d{2}-\d{2}", run.as_posix())
    new = []
    for n in notes:
        z = count_note(n.read_text(encoding="utf-8"))
        new.append({"date": date.group(0) if date else dt.date.today().isoformat(), "run": run.as_posix(),
                    "phase": phase_of(run), "package": package or NOT_COLLECTED, "role": n.stem,
                    **{k: str(v) for k, v in z.items()}, "cost": cost or NOT_COLLECTED})
    existing = [z for z in read() if z["run"] != run.as_posix()]
    write(existing + new)
    print(f"{len(new)} roles collected from {run}, {sum(int(z['findings']) for z in new)} findings. File: {file()}")
    return 0


def evaluate(min_runs: int) -> dict:
    rows = read()
    roles: dict[str, dict] = {}
    packages: dict[str, dict] = {}
    for z in rows:
        r = roles.setdefault(z["role"], {"runs": 0, "findings": 0, "without_finding": 0, "critical": 0, "major": 0})
        r["runs"] += 1
        r["findings"] += int(z["findings"] or 0)
        r["critical"] += int(z["critical"] or 0)
        r["major"] += int(z["major"] or 0)
        r["without_finding"] += int(z["findings"] or 0) == 0
        p = packages.setdefault(z["package"], {"acceptance_runs": set(), "attempts_max": 0, "cost": set()})
        if z["phase"] in ("acceptance", "abnahme"):
            p["acceptance_runs"].add(z["run"])
        p["attempts_max"] = max(p["attempts_max"], int(z["attempts_max"] or 0))
        if z["cost"] not in (NOT_COLLECTED, "nicht erhoben"):
            p["cost"].add(f"{z['run']}: {z['cost']}")
    for name, r in roles.items():
        r["proposal"] = (f"check whether the role is needed ({r['without_finding']} runs without a finding of its own)"
                         if r["without_finding"] >= min_runs and r["findings"] == 0 else "")
    return {
        "runs": len({z["run"] for z in rows}),
        "roles": dict(sorted(roles.items())),
        "packages": {k: {"acceptance_rounds": len(v["acceptance_runs"]), "attempts_max": v["attempts_max"],
                         "cost": sorted(v["cost"]) or NOT_COLLECTED} for k, v in sorted(packages.items())},
    }


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = a.add_subparsers(dest="command", required=True)
    c = sub.add_parser("collect")
    c.add_argument("run", help="folder of the run, for example docs/acceptance/2026-11-20-12")
    c.add_argument("--package", default="", help="work package or release")
    c.add_argument("--cost", help="actual cost, as shown (otherwise \"not collected\")")
    e = sub.add_parser("evaluate")
    e.add_argument("--min-runs", type=int, default=3)
    e.add_argument("--json", action="store_true")
    args = a.parse_args()
    if args.command == "collect":
        return collect(Path(args.run), args.package, args.cost)
    result = evaluate(args.min_runs)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["runs"] else 1
    if not result["runs"]:
        print(f"No metrics in {file()} yet. First `metrics.py collect <run>`.")
        return 1
    print(f"{result['runs']} runs\n\n| Role | Runs | Findings | critical | major | without finding | Proposal |\n"
          "| --- | --- | --- | --- | --- | --- | --- |")
    for name, r in result["roles"].items():
        print(f"| {name} | {r['runs']} | {r['findings']} | {r['critical']} | {r['major']} | {r['without_finding']} | {r['proposal']} |")
    print("\n| Package | Acceptance rounds | most attempts | Cost |\n| --- | --- | --- | --- |")
    for name, p in result["packages"].items():
        cost = "; ".join(p["cost"]) if isinstance(p["cost"], list) else p["cost"]
        print(f"| {name} | {p['acceptance_rounds']} | {p['attempts_max']} | {cost} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
