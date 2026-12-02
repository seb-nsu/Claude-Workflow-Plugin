#!/usr/bin/env python3
"""Audit the transcript of a Claude Code session: skills, roles, hooks, errors with line.

For the skill `session-audit`. Reads the transcript file of a session (JSONL, one line
per event) and writes a timeline in Markdown. Every entry names the line of the
transcript file as evidence.

Only names and counts are printed: the human's requests shortened, skills and slash
commands called, roles started, hooks with result, tool errors shortened, number of
tool calls. Not file contents, tool output or thinking text. Email addresses, keys and
paths under the home folder are replaced. Still read the output before passing it
on to the outside.

Run:

    python3 session_audit.py <transcript.jsonl> [--skill <name>] [--target <file.md>]
    python3 session_audit.py --list [<project folder>]

Transcript files live under ~/.claude/projects/<project path with - instead of />/<id>.jsonl;
the roles of a session are under <id>/subagents/; the script audits them as well, one
timeline per role. `--list` shows the
latest sessions of a project. Standard library only.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path

SHORT = 160
SECRET = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "<address>"),
    (re.compile(r"\b(sk|pk|ghp|gho|ghs|github_pat|xox[abp]|AKIA)[-_A-Za-z0-9]{12,}"), "<key>"),
    (re.compile(r"\b[A-Za-z0-9+/_-]{40,}\b"), "<long-value>"),
    (re.compile(r"(/home/|/Users/|C:\\\\Users\\\\)[^/\\\s\"']+"), r"\1<name>"),
]
COMMAND = re.compile(r"<command-name>/?([^<]+)</command-name>")
ROLE_TOOLS = ("Agent", "Task")


def mask(text: str, length: int = SHORT) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    for pattern, replacement in SECRET:
        text = pattern.sub(replacement, text)
    return text if len(text) <= length else text[: length - 1] + "…"


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(text_of(b.get("text", b.get("content", ""))) if isinstance(b, dict) else str(b) for b in content)
    return ""


def read(file: Path) -> list[tuple[int, dict]]:
    events = []
    for number, line in enumerate(file.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
        try:
            events.append((number, json.loads(line)))
        except json.JSONDecodeError:
            continue
    return events


def audit(events: list[tuple[int, dict]], skill: str | None = None) -> dict:
    result: dict = {"timeline": [], "tools": collections.Counter(), "errors": 0,
                    "listed": set(), "skill": skill, "skill_listed": None}
    names: dict[str, str] = {}
    for number, e in events:
        kind = e.get("type")
        time = (e.get("timestamp") or "")[11:19]
        if kind == "attachment":
            attachment = e.get("attachment") or {}
            typ = attachment.get("type", "")
            if typ == "skill_listing":
                content = attachment.get("content", "")
                result["listed"] |= set(re.findall(r"^- ([\w-]+(?::[\w-]+)*)(?=[: (])", content, re.M))
            elif typ.startswith("hook") and typ != "hook_additional_context":
                code = attachment.get("exitCode")
                if typ != "hook_success" or code not in (0, None):
                    message = mask(str(attachment.get("stderr") or attachment.get("content") or ""))
                    result["timeline"].append((number, time, "hook",
                        f"{attachment.get('hookEvent', '?')} `{attachment.get('hookName', '?')}`: {typ}, code {code}. {message}".strip()))
            elif typ == "queued_command":
                result["timeline"].append((number, time, "human", mask(str(attachment.get("prompt", "")))))
            continue
        message = e.get("message") or {}
        content = message.get("content")
        if kind == "user":
            if isinstance(content, str):
                match = COMMAND.search(content)
                if match:
                    result["timeline"].append((number, time, "command", f"/{match.group(1).strip()}"))
                elif not content.startswith("<"):
                    result["timeline"].append((number, time, "human", mask(content)))
                continue
            for block in content or []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "text" and not block.get("text", "").startswith("<"):
                    result["timeline"].append((number, time, "human", mask(block["text"])))
                if block.get("type") == "tool_result" and block.get("is_error"):
                    result["errors"] += 1
                    tool = names.get(block.get("tool_use_id", ""), "?")
                    text = mask(text_of(block.get("content")))
                    error_kind = "denied" if re.search(r"hook|blocked|abgelehnt|denied", text, re.I) else "error"
                    result["timeline"].append((number, time, error_kind, f"`{tool}`: {text}"))
        elif kind == "assistant":
            for block in content or []:
                if not isinstance(block, dict) or block.get("type") != "tool_use":
                    continue
                name = block.get("name", "?")
                names[block.get("id", "")] = name
                result["tools"][name] += 1
                tool_input = block.get("input") or {}
                if name == "Skill":
                    result["timeline"].append((number, time, "skill", f"`{tool_input.get('skill', '?')}`"))
                elif name in ROLE_TOOLS:
                    role = tool_input.get("subagent_type", "general-purpose")
                    extra = ", ".join(f"{k}={tool_input[k]}" for k in ("model", "isolation") if tool_input.get(k))
                    result["timeline"].append((number, time, "role",
                        f"`{role}`: {mask(str(tool_input.get('description', '')), 80)}" + (f" ({extra})" if extra else "")))
    if skill:
        short = skill.split(":")[-1]
        result["skill_listed"] = any(g.split(":")[-1] == short for g in result["listed"]) if result["listed"] else None
    return result


def report(file: Path, result: dict) -> str:
    lines = [f"# Audit of session `{file.stem}`", ""]
    if result["skill"]:
        short = result["skill"].split(":")[-1]
        calls = [z for z in result["timeline"] if z[2] in ("skill", "command") and z[3].strip("`/").split(":")[-1] == short]
        listed = {True: "yes", False: "no", None: "cannot tell (no skill listing in the transcript)"}[result["skill_listed"]]
        lines += [f"## Skill `{result['skill']}`", "",
                  f"- in the session's skill listing: {listed}",
                  f"- called: {len(calls)} times" + (f" (lines {', '.join(str(z[0]) for z in calls)})" if calls else ""),
                  ""]
    lines += ["## Timeline", "", "| Line | Time | Kind | What |", "| --- | --- | --- | --- |"]
    for number, time, kind, what in result["timeline"]:
        lines.append(f"| {number} | {time} | {kind} | {what.replace('|', '/')} |")
    lines += ["", "## Tools", "", f"Errors and denials: {result['errors']}", ""]
    for name, count in result["tools"].most_common():
        lines.append(f"- `{name}`: {count}")
    lines += ["", "Generated by session_audit.py. Secrets are replaced as well as a pattern can; "
              "read before passing it on to the outside."]
    return "\n".join(lines) + "\n"


def role_reports(transcript: Path) -> str:
    """Transcripts of this session's roles (<id>/subagents/*.jsonl), one timeline per role."""
    parts = []
    for file in sorted((transcript.parent / transcript.stem / "subagents").glob("*.jsonl")):
        meta = file.with_suffix(".meta.json")
        try:
            details = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
        except json.JSONDecodeError:
            details = {}
        result = audit(read(file))
        parts += ["", f"## Role `{details.get('agentType', file.stem)}` ({file.name})", "",
                  f"Model: {details.get('model', 'unknown')}. Errors and denials: {result['errors']}.", "",
                  "| Line | Time | Kind | What |", "| --- | --- | --- | --- |"]
        parts += [f"| {n} | {z} | {a} | {w.replace('|', '/')} |" for n, z, a, w in result["timeline"]]
    return "\n".join(parts) + ("\n" if parts else "")


def listing(folder: Path) -> int:
    files = sorted(folder.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)[:10]
    if not files:
        print(f"No sessions under {folder}.")
        return 2
    for file in files:
        print(f"{file}  ({file.stat().st_size // 1024} KB)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("transcript", nargs="?", type=Path)
    parser.add_argument("--skill")
    parser.add_argument("--target", type=Path)
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args(argv)
    if args.list:
        project = (args.transcript or Path.cwd()).resolve()
        return listing(Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(project)))
    if not args.transcript or not args.transcript.is_file():
        print("Transcript file is missing. Use --list to show the project's latest sessions.")
        return 2
    text = report(args.transcript, audit(read(args.transcript), args.skill))
    text += role_reports(args.transcript)
    if args.target:
        args.target.parent.mkdir(parents=True, exist_ok=True)
        args.target.write_text(text, encoding="utf-8")
        print(f"Audit is in {args.target}.")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
