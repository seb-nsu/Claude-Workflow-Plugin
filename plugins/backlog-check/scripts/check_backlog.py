#!/usr/bin/env python3
"""Call Backlog-Check from the package, without installation.

    python3 <plugin>/scripts/check_backlog.py <backlog.csv|backlog.json> [options of backlog-check]

If the file has the columns of the workflow plugin (`id;release;epic;story;acceptance_criteria;
effort;prio;status;concept`, or the German columns of version 1.x with `akzeptanzkriterien`), it is
first translated into Backlog-Check's input format: every row one story, `story` as the title,
criteria separated by semicolon or line break, `status` unchanged (done counts as finished).
`effort` and `prio` are text there instead of a number and MoSCoW and stay empty, so that no
findings arise from guessed values.
Any other file goes to Backlog-Check unchanged (columns via `--map` or `--preset`).
Findings name the story's ID; line numbers refer to the translated list when translated.
Needs Python 3.11 or newer, standard library only.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import tempfile
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent / "source" / "src"
CRITERIA_COLUMNS = ("acceptance_criteria", "akzeptanzkriterien")


def criteria_column(columns: set[str]) -> str | None:
    if not {"id", "story"} <= columns:
        return None
    return next((c for c in CRITERIA_COLUMNS if c in columns), None)


def is_workflow_backlog(path: Path) -> bool:
    if path.suffix.lower() != ".csv" or not path.exists():
        return False
    with path.open(encoding="utf-8-sig", newline="") as f:
        head = f.readline()
    return criteria_column({s.strip().strip('"') for s in head.strip().split(";")}) is not None


def translate(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    column = criteria_column(set(rows[0]) if rows else set()) or CRITERIA_COLUMNS[0]
    entries = []
    for z in rows:
        criteria = [k.strip() for k in re.split(r"[;\n]", z.get(column) or "") if k.strip()]
        entries.append({
            "id": (z.get("id") or "").strip(),
            "kind": "story",
            "title": (z.get("story") or "").strip(),
            "acceptance_criteria": criteria,
            "status": (z.get("status") or "").strip() or None,
        })
    return entries


def main(argv: list[str]) -> int:
    if sys.version_info < (3, 11):
        print("Backlog-Check needs Python 3.11 or newer.", file=sys.stderr)
        return 2
    sys.path.insert(0, str(SOURCE))
    from backlog_check.cli import main as backlog_check

    if argv and is_workflow_backlog(Path(argv[0])):
        with tempfile.TemporaryDirectory() as folder:
            json_file = Path(folder) / (Path(argv[0]).stem + ".json")
            json_file.write_text(json.dumps(translate(Path(argv[0])), ensure_ascii=False, indent=2),
                                 encoding="utf-8")
            return backlog_check([str(json_file), *argv[1:]])
    return backlog_check(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
