#!/usr/bin/env python3
"""Fetch a code draft from an outside language model, only into a folder of its own.

For the capability `code-draft`: a model outside Claude writes a draft, Claude then
checks and corrects it (skill `team-development`, step 4). The script never writes
into the project's source tree, only into the target folder:

    <target>/brief.md          what was sent (without credentials)
    <target>/answer.md         the answer verbatim
    <target>/files/<path>      one per file from the answer, path as named by the model
    <target>/log.json          model, time, usage, file list

Run (any interface in the "chat/completions" format, for example DeepSeek):

    python3 code_draft.py --brief brief.md --target docs/development/<run>/draft/s1 \\
        --base-url https://api.example.com --model <name> --env DRAFT_API_KEY \\
        [--context file1 file2 ...] [--max-tokens 8000] [--dry-run]

The key comes only from the named environment variable. `--dry-run` writes the brief
and sends nothing. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

SYSTEM = """You write a code draft. Another developer checks it before it is taken over.
Rules:
- Output every changed or new file in full, never only excerpts.
- Before every file put a line of its own `### File: <relative path>`, directly followed by a code block.
- Do not change tests. Follow the rules and the style in the context.
- Where you assume something, mark it in the code with `ASSUMPTION:` in a comment.
- At the end, a section `## Open items` with everything you could not clarify."""

FILE = re.compile(r"^#{1,6}\s*(?:File|Datei):\s*`?([^`\n]+?)`?\s*\n+```[^\n]*\n(.*?)\n```", re.M | re.S)


def safe_path(path: str) -> Path | None:
    part = Path(path.strip())
    if part.is_absolute() or ".." in part.parts or not part.parts:
        return None
    return part


def files_from(answer: str) -> list[tuple[str, str]]:
    return [(m.group(1).strip(), m.group(2) + "\n") for m in FILE.finditer(answer)]


def build_brief(brief: Path, context: list[Path]) -> str:
    parts = [brief.read_text(encoding="utf-8").strip()]
    for file in context:
        parts.append(f"### Context: {file}\n```\n{file.read_text(encoding='utf-8', errors='replace')}\n```")
    return "\n\n".join(parts)


def send(base: str, key: str, model: str, text: str, max_tokens: int, timeout: int) -> dict:
    request = urllib.request.Request(
        base.rstrip("/") + "/chat/completions",
        data=json.dumps({"model": model, "max_tokens": max_tokens, "stream": False, "messages": [
            {"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]}).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(request, timeout=timeout) as answer:
        return json.loads(answer.read().decode("utf-8"))


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--brief", required=True, type=Path)
    a.add_argument("--target", required=True, type=Path)
    a.add_argument("--base-url", required=True)
    a.add_argument("--model", required=True)
    a.add_argument("--env", required=True, help="name of the environment variable holding the key")
    a.add_argument("--context", nargs="*", default=[], type=Path)
    a.add_argument("--max-tokens", type=int, default=8000)
    a.add_argument("--timeout", type=int, default=600)
    a.add_argument("--dry-run", action="store_true")
    args = a.parse_args()

    if args.target.exists() and any(args.target.iterdir()):
        print(f"Target folder `{args.target}` is not empty. Use a new folder for every draft.", file=sys.stderr)
        return 2
    key = os.environ.get(args.env)
    if not key and not args.dry_run:
        print(f"Environment variable `{args.env}` is not set.", file=sys.stderr)
        return 2
    text = build_brief(args.brief, args.context)
    args.target.mkdir(parents=True, exist_ok=True)
    (args.target / "brief.md").write_text(f"<!-- System -->\n{SYSTEM}\n\n<!-- Brief -->\n{text}\n", encoding="utf-8")
    log = {"model": args.model, "base_url": args.base_url, "time": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "context": [str(k) for k in args.context], "files": [], "rejected": []}
    if args.dry_run:
        log["dry_run"] = True
        (args.target / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Dry run: brief in `{args.target / 'brief.md'}`, nothing sent.")
        return 0

    try:
        data = send(args.base_url, key, args.model, text, args.max_tokens, args.timeout)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as reason:
        log["error"] = str(reason)
        (args.target / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Request failed: {reason}", file=sys.stderr)
        return 1
    answer = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    log["usage"] = data.get("usage")
    log["answer_model"] = data.get("model")
    (args.target / "answer.md").write_text(answer, encoding="utf-8")
    for path, content in files_from(answer):
        part = safe_path(path)
        if part is None:
            log["rejected"].append(path)
            continue
        target = args.target / "files" / part
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        log["files"].append(str(part))
    (args.target / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Draft in `{args.target}`: {len(log['files'])} files"
          + (f", rejected (unsafe path): {', '.join(log['rejected'])}" if log["rejected"] else "")
          + (f", usage {log['usage']}" if log["usage"] else ""))
    return 0 if answer else 1


if __name__ == "__main__":
    sys.exit(main())
