#!/usr/bin/env python3
"""Process diagram of the package as SVG: plugins, skills, roles, hooks and how to address them.

The roles per phase come from the header lines under agents/ and plugins/workflow-*/agents/
(like skills/who/TEAM.md), phases and handovers from tools/team_overview.py. The rest
(Daily, hooks, tools) is fixed here and follows the README and hooks.json.

Call:
    python3 tools/process_diagram.py          # write docs/images/process.svg
    python3 tools/process_diagram.py --check  # exit 1 if the diagram does not match the state
Standard library only.
"""
from __future__ import annotations

import argparse
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from team_overview import MODULES, WORKFLOWS, split_list, load_roles  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "docs" / "images" / "process.svg"

WIDTH = 1200
MARGIN = 32          # Abstand des Bildes zum Rand
PADDING = 24         # padding inside a section
MONO = 11.5        # font size for commands and roles
MONO_CHAR = 0.61  # width of a monospace character in em (estimated cautiously)
SANS_CHAR = 0.54  # mean width of a sans character in em

# Skills with disable-model-invocation: true (started only by the human).
HUMAN_ONLY = {"team-development", "small-change", "team-pilot", "game-production"}

STYLE = """
  :root, svg {
    --bg: #ffffff; --text: #1f2328; --muted: #59636e; --line: #d1d9e0;
    --card: #f6f8fa; --chip: #ffffff; --chip-border: #d1d9e0;
    --daily: #1f6feb; --daily-light: #ddf4ff;
    --workflow: #8250df; --workflow-light: #fbefff;
    --tool: #0f8a7e; --tool-light: #dcf7f2;
    --hook: #bc4c00; --hook-light: #fff1e5;
    --sub: #bf3989; --sub-light: #ffeff7;
  }
  @media (prefers-color-scheme: dark) {
    :root, svg {
      --bg: #0d1117; --text: #e6edf3; --muted: #9198a1; --line: #3d444d;
      --card: #151b23; --chip: #0d1117; --chip-border: #3d444d;
      --daily: #4493f8; --daily-light: #0c2d6b;
      --workflow: #ab7df8; --workflow-light: #2c1a4d;
      --tool: #3ec4b1; --tool-light: #0b3530;
      --hook: #f0883e; --hook-light: #3d2410;
      --sub: #f778ba; --sub-light: #42112b;
    }
  }
  text { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; fill: var(--text); }
  .mono { font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "DejaVu Sans Mono", monospace; }
  .muted { fill: var(--muted); }
  .title { font-size: 30px; font-weight: 700; }
  .subtitle { font-size: 15px; fill: var(--muted); }
  .h2 { font-size: 20px; font-weight: 700; }
  .h3 { font-size: 14px; font-weight: 700; }
  .small { font-size: 12px; }
  .mini { font-size: 11px; }
  .bg { fill: var(--bg); }
  .card { fill: var(--card); stroke: var(--line); }
  .chip { fill: var(--chip); stroke: var(--chip-border); }
  .chip-sub { fill: var(--sub-light); stroke: var(--sub); }
  .t-sub { fill: var(--sub); }
  .arrow { stroke: var(--muted); stroke-width: 1.6; fill: none; }
  .back { stroke: var(--muted); stroke-width: 1.4; fill: none; stroke-dasharray: 5 4; }
"""

COLOURS = ("daily", "workflow", "tool", "hook", "sub")


def mono_width(text: str, size: float = MONO) -> float:
    return len(text) * size * MONO_CHAR


def sans_width(text: str, size: float) -> float:
    return len(text) * size * SANS_CHAR


def wrap(text: str, width: float, size: float) -> list[str]:
    lines: list[str] = []
    current = ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if current and sans_width(trial, size) > width:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)
    return lines


class Picture:
    def __init__(self) -> None:
        self.parts: list[str] = []

    def add(self, s: str) -> None:
        self.parts.append(s)

    def text(self, x: float, y: float, content: str, cls: str = "", **attr: str) -> None:
        extra = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in attr.items())
        k = f' class="{cls}"' if cls else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}"{k}{extra}>{escape(content)}</text>')

    def paragraph(self, x: float, y: float, content: str, width: float, size: float = 12,
               cls: str = "small", spacing: float = 1.4) -> float:
        """Wrapped text; returns the y position below the last baseline."""
        for line in wrap(content, width, size):
            self.text(x, y, line, cls)
            y += size * spacing
        return y

    def rect(self, x: float, y: float, b: float, h: float, r: float = 10, cls: str = "",
                 css: str = "") -> None:
        k = f' class="{cls}"' if cls else ""
        s = f' style="{css}"' if css else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{b:.1f}" height="{h:.1f}" rx="{r}"{k}{s}/>')

    def arrow(self, points: list[tuple[float, float]], back: bool = False) -> None:
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in points)
        cls = "back" if back else "arrow"
        self.add(f'<path d="{d}" class="{cls}" marker-end="url(#tip)"/>')

    # --- Building blocks--------------------------------------------------------------------

    def command(self, x: float, y: float, command: str, colour: str, human_only: bool = False) -> float:
        """Pill for a slash command. Filled: human or model; outline with figure: human only."""
        b = mono_width(command) + 20 + (16 if human_only else 0)
        if human_only:
            self.rect(x, y, b, 24, 12, css=f"fill: var(--bg); stroke: var(--{colour}); stroke-width: 1.6")
            self.human(x + 13, y + 12, colour)
            self.text(x + 26, y + 16, command, "mono", style=f"font-size:{MONO}px; fill: var(--{colour}); font-weight:600")
        else:
            self.rect(x, y, b, 24, 12, css=f"fill: var(--{colour})")
            self.text(x + 10, y + 16, command, "mono", style=f"font-size:{MONO}px; fill: var(--bg); font-weight:600")
        return b

    def human(self, cx: float, cy: float, colour: str) -> None:
        self.add(f'<circle cx="{cx:.1f}" cy="{cy - 3.5:.1f}" r="2.6" style="fill: var(--{colour})"/>')
        self.add(f'<path d="M{cx - 4.5:.1f},{cy + 5.5:.1f} a4.5,4.2 0 0 1 9,0 z" style="fill: var(--{colour})"/>')

    def role(self, x: float, y: float, name: str, sub: bool = False, width: float | None = None) -> float:
        b = width if width is not None else mono_width(name, 11) + 14
        self.rect(x, y, b, 20, 6, "chip-sub" if sub else "chip")
        size = min(11.0, (b - 14) / (len(name) * MONO_CHAR))  # long names get a smaller font
        self.text(x + 7, y + 14, name, "mono t-sub" if sub else "mono", style=f"font-size:{size:.1f}px")
        return b

    def label(self, x: float, y: float, content: str, colour: str) -> float:
        """Small label (tool, hook)."""
        b = mono_width(content, 10.5) + 14
        self.rect(x, y, b, 18, 9, css=f"fill: var(--{colour}-light); stroke: var(--{colour})")
        self.text(x + 7, y + 13, content, "mono", style=f"font-size:10.5px; fill: var(--{colour}); font-weight:600")
        return b

    def section(self, y: float, h: float, colour: str, name: str, hint: str) -> None:
        x, b = MARGIN, WIDTH - 2 * MARGIN
        self.rect(x, y, b, h, 16, css=f"fill: var(--{colour}-light); fill-opacity: .45; stroke: var(--{colour}); stroke-width: 1.5")
        self.rect(x, y, 8, h, 4, css=f"fill: var(--{colour})")
        self.text(x + PADDING, y + 34, name, "h2 mono", style=f"fill: var(--{colour})")
        self.text(x + PADDING + mono_width(name, 20) + 14, y + 34, hint, "small muted")

    def svg(self, height: float) -> str:
        header = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height:.0f}" '
                f'viewBox="0 0 {WIDTH} {height:.0f}" role="img" aria-labelledby="title description">\n'
                '<title id="title">Process diagram of the Workflow package</title>\n'
                '<desc id="description">Plugins daily, workflow, sub-plugins and tools with their '
                'skills, roles and hooks and how they are addressed.</desc>\n'
                f'<style>{STYLE}</style>\n<defs><marker id="tip" viewBox="0 0 10 10" refX="9" refY="5" '
                'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
                '<path d="M0,0 L10,5 L0,10 z" style="fill: var(--muted)"/></marker></defs>\n'
                f'<rect width="{WIDTH}" height="{height:.0f}" class="bg"/>\n')
        return header + "\n".join(self.parts) + "\n</svg>\n"


# --- Content -----------------------------------------------------------------------------------

def header(bild: Picture, y: float) -> float:
    bild.text(MARGIN, y + 30, "The Workflow package at a glance", "title")
    bild.text(MARGIN, y + 56, "Which plugins, skills and roles there are and how to address them", "subtitle")
    y += 82
    # Legende in zwei Spalten
    column = (WIDTH - 2 * MARGIN) / 2
    entries = [
        ("command", "Slash command; also starts on its own when the task fits."),
        ("human", "Slash command only the human starts (expensive or outward-facing)."),
        ("role", "Role: subagent with its own notes file and fixed write access."),
        ("sub", "Role from a sub-plugin (workflow-game, -ai, -app, -finance, -ops)."),
        ("hook", "Hook: runs automatically on an event and enforces rules."),
        ("tool", "Tool: check program or MCP server for skills and roles."),
    ]
    bild.rect(MARGIN, y, WIDTH - 2 * MARGIN, 3 * 30 + 22, 12, "card")
    for i, (kind, explanation) in enumerate(entries):
        x = MARGIN + 18 + (i % 2) * column
        zy = y + 12 + (i // 2) * 30
        if kind == "command":
            b = bild.command(x, zy, "/skill", "workflow")
        elif kind == "human":
            b = bild.command(x, zy, "/skill", "workflow", human_only=True)
        elif kind == "role":
            b = bild.role(x, zy + 2, "role")
        elif kind == "sub":
            b = bild.role(x, zy + 2, "role", sub=True)
        else:
            b = bild.label(x, zy + 3, kind, kind)
        bild.text(x + 96, zy + 16, explanation, "small")
        del b
    return y + 3 * 30 + 22


def daily(bild: Picture, y: float) -> float:
    h = 364
    bild.section(y, h, "daily", "daily", "for every session · on after installation · without role teams")
    x0 = MARGIN + PADDING
    width = WIDTH - 2 * MARGIN - 2 * PADDING
    oy = y + 58
    # Kreislauf einer Sitzung
    bild.text(x0, oy + 4, "Cycle of a session", "h3")
    ky = oy + 18
    gap = 46
    kb = [(width - 2 * gap) * 0.3, (width - 2 * gap) * 0.4, (width - 2 * gap) * 0.3]
    xs = [x0, x0 + kb[0] + gap, x0 + kb[0] + kb[1] + 2 * gap]
    kh = 124
    for x, b in zip(xs, kb):
        bild.rect(x, ky, b, kh, 10, "card")
    bild.text(xs[0] + 14, ky + 24, "1  Start", "h3")
    bild.command(xs[0] + 14, ky + 36, "/daily:resume", "daily")
    bild.paragraph(xs[0] + 14, ky + 80, "reconciles the last handoff with the repository and names the next step",
                kb[0] - 28, 11.5)
    bild.text(xs[1] + 14, ky + 24, "2  Work", "h3")
    b = bild.command(xs[1] + 14, ky + 36, "/daily:debugging", "daily")
    bild.text(xs[1] + 22 + b, ky + 52, "first the cause, then the fix with a test", "mini muted")
    b = bild.command(xs[1] + 14, ky + 68, "/daily:small-change", "daily", human_only=True)
    bild.arrow([(xs[1] + 14 + b + 4, ky + 80), (xs[1] + 14 + b + 22, ky + 80)])
    r = bild.role(xs[1] + 14 + b + 26, ky + 70, "checker")
    bild.text(xs[1] + 14 + b + 32 + r, ky + 84, "fresh check", "mini muted")
    bild.text(xs[1] + 14, ky + 106, "test first, then check command", "mini muted")
    bild.text(xs[2] + 14, ky + 24, "3  Stop", "h3")
    bild.command(xs[2] + 14, ky + 36, "/daily:handoff", "daily")
    bild.paragraph(xs[2] + 14, ky + 80, "records state, paths, evidence, open items and the next step",
                kb[2] - 28, 11.5)
    for i in range(2):
        bild.arrow([(xs[i] + kb[i] + 4, ky + kh / 2), (xs[i + 1] - 4, ky + kh / 2)])
    bottom = ky + kh
    bild.arrow([(xs[2] + kb[2] / 2, bottom + 4), (xs[2] + kb[2] / 2, bottom + 22),
                (xs[0] + kb[0] / 2, bottom + 22), (xs[0] + kb[0] / 2, bottom + 6)], back=True)
    bild.text(xs[1] + kb[1] / 2, bottom + 17, "next session: /workflow:resume reads the same handoff format",
              "mini muted", text_anchor="middle")
    # Hooks below
    hy = bottom + 44
    bild.text(x0, hy + 4, "Hooks, automatic", "h3")
    hooks = [
        ("session start", "claude-md", "Hint when the CLAUDE.md is missing, misspelled or very long"),
        ("before git commit", "pre-commit", "The project's check command must be green, otherwise no commit"),
        ("every Bash command", "rtk", "Shorter command output if rtk is installed"),
    ]
    hb = (width - 2 * 14) / 3
    for i, (when, name, what) in enumerate(hooks):
        hx = x0 + i * (hb + 14)
        bild.rect(hx, hy + 16, hb, 74, 10, css="fill: var(--hook-light); stroke: var(--hook)")
        m = bild.label(hx + 10, hy + 26, name, "hook")
        bild.text(hx + 18 + m, hy + 39, when, "mini mono muted")
        bild.paragraph(hx + 10, hy + 64, what, hb - 20, 11.5, "mini", 1.35)
    return y + h


def phase_card(bild: Picture, x: float, y: float, b: float, h: float, number: int, title: str, skill: str,
                roles: list[dict[str, str]], tools_section: list[str], handover: str) -> None:
    bild.rect(x, y, b, h, 12, "card")
    bild.add(f'<path d="M{x:.1f},{y + 12:.1f} a12,12 0 0 1 12,-12 h{b - 24:.1f} a12,12 0 0 1 12,12 v22 h{-b:.1f} z" '
             'style="fill: var(--workflow)"/>')
    bild.text(x + 12, y + 23, f"{number}  {title.upper()}", "h3", style="fill: var(--bg); letter-spacing: .5px")
    bild.command(x + 10, y + 44, f"/workflow:{skill}", "workflow", human_only=skill in HUMAN_ONLY)
    ry = y + 78
    for r in roles:
        bild.role(x + 10, ry, r["name"], sub=r["plugin"] != "workflow", width=b - 20)
        ry += 23
    ry += 4
    wx = x + 10
    for w in tools_section:
        wx += bild.label(wx, ry, w, "tool") + 6
    if tools_section:
        ry += 24
    bild.add(f'<line x1="{x + 10:.1f}" y1="{y + h - 46:.1f}" x2="{x + b - 10:.1f}" y2="{y + h - 46:.1f}" '
             'style="stroke: var(--line)"/>')
    bild.paragraph(x + 12, y + h - 28, f"→ {handover}", b - 24, 11.5, "small muted", 1.3)


def card_height(role_count: int, tools_section: bool) -> float:
    return 78 + role_count * 23 + 4 + (24 if tools_section else 0) + 52


def tools_of_phase(roles: list[dict[str, str]], phase: str) -> list[str]:
    w = []
    if any("spuernase" in r.get("tools", "") for r in roles):
        w.append("spuernase")
    if phase in ("backlog", "acceptance"):
        w.append("backlog-check")
    if phase == "acceptance":
        w.append("a11y-supertest")
    return w


def phase_roles(everyone: list[dict[str, str]], phase: str, workflow: str) -> list[dict[str, str]]:
    return [r for r in everyone if phase in split_list(r["phase"]) and workflow in split_list(r["workflow"])]


def product(bild: Picture, everyone: list[dict[str, str]], x0: float, y: float, width: float) -> float:
    data = WORKFLOWS["product"]
    phases = data["phases"]
    gap = 32
    b = (width - 3 * gap) / 4
    roles = {p[0]: phase_roles(everyone, p[0], "product") for p in phases}
    tools_section = {p[0]: tools_of_phase(roles[p[0]], p[0]) for p in phases}
    h1 = max(card_height(len(roles[p[0]]), bool(tools_section[p[0]])) for p in phases[:4])
    h2 = max(card_height(len(roles[p[0]]), bool(tools_section[p[0]])) for p in phases[4:])
    row_gap = 74
    y2 = y + h1 + row_gap
    places: dict[str, tuple[float, float, float]] = {}
    for i, (phase, title, skill, handover) in enumerate(phases):
        if i < 4:
            x, yy, h = x0 + i * (b + gap), y, h1
        else:
            x, yy, h = x0 + (7 - i) * (b + gap), y2, h2  # second row runs backwards
        places[phase] = (x, yy, h)
        phase_card(bild, x, yy, b, h, i + 1, title, skill, roles[phase], tools_section[phase], handover)
    # Handovers
    for i in range(3):
        x, yy, _ = places[phases[i][0]]
        bild.arrow([(x + b + 4, yy + 17), (x + b + gap - 4, yy + 17)])
    for i in range(4, 7):
        x, yy, _ = places[phases[i][0]]
        bild.arrow([(x - 4, yy + 17), (x - gap + 4, yy + 17)])
    # Development → acceptance (vertical, right)
    x, _, _ = places["development"]
    middle = y + h1 + row_gap / 2
    bild.arrow([(x + b * 0.35, y + h1 + 4), (x + b * 0.35, y2 - 4)])
    # Ways back
    bild.arrow([(x + b * 0.65, y2 - 4), (x + b * 0.65, y + h1 + 4)], back=True)
    bild.text(x + b * 0.65 + 6, middle + 4, "not accepted", "mini muted")
    xp, _, _ = places["pilot"]
    xb, _, _ = places["backlog"]
    bild.arrow([(xp + b * 0.5, y2 - 4), (xb + b * 0.5, y + h1 + 4)], back=True)
    bild.text(xp + b * 0.5 + 6, middle - 6, "findings change", "mini muted")
    bild.text(xp + b * 0.5 + 6, middle + 8, "the next release", "mini muted")
    xr, _, _ = places["review"]
    bild.arrow([(xr + b * 0.75, y2 - 4), (xr + b * 0.75, middle + 14), (x + b * 0.5, middle + 14),
                (x + b * 0.5, y + h1 + 4)], back=True)
    bild.text(xr + b * 0.75 + 6, middle + 28, "work packages", "mini muted")
    xn, _, _ = places["retro"]
    bild.arrow([(xn + b * 0.5, y2 - 4), (xn + b * 0.5, y + h1 + 4)], back=True)
    bild.text(xn + b * 0.5 + 6, middle + 4, "lessons learned", "mini muted")
    return y2 + h2


def game(bild: Picture, everyone: list[dict[str, str]], x0: float, y: float, width: float) -> float:
    data = WORKFLOWS["game"]
    phases = data["phases"]
    gap = 32
    b = (width - 3 * gap) / 4
    roles = {p[0]: phase_roles(everyone, p[0], "game") for p in phases}
    tools_section = {p[0]: tools_of_phase(roles[p[0]], p[0]) for p in phases[:3]}
    h = max(card_height(len(roles[p[0]]), bool(tools_section[p[0]])) for p in phases[:3])
    for i, (phase, title, skill, handover) in enumerate(phases[:3]):
        x = x0 + i * (b + gap)
        phase_card(bild, x, y, b, h, i + 1, title, skill, roles[phase], tools_section[phase], handover)
        if i < 2:
            bild.arrow([(x + b + 4, y + 17), (x + b + gap - 4, y + 17)])
    # Rest: the same team skills as in the product workflow, plus game roles
    x = x0 + 3 * (b + gap)
    bild.rect(x, y, b, h, 12, css="fill: var(--card); stroke: var(--workflow); stroke-dasharray: 6 4")
    bild.text(x + 12, y + 23, "4–8  ON AS ABOVE", "h3", style="fill: var(--workflow)")
    ty = bild.paragraph(x + 12, y + 44, "Build-in, acceptance, play test, state review and retro use the same "
                     "team skills. Game roles come on top:", b - 24, 11.5)
    product_names = {p[0]: {r["name"] for r in phase_roles(everyone, p[0], "product")} for p in phases}
    ty += 2
    for phase, title, _, _ in phases[3:]:
        new = [r for r in roles[phase] if r["name"] not in product_names[phase]]
        if not new:
            continue
        bild.text(x + 12, ty + 4, title, "mini muted")
        ty += 10
        for r in new[:4]:
            bild.role(x + 10, ty, r["name"], sub=r["plugin"] != "workflow", width=b - 20)
            ty += 23
        if len(new) > 4:
            bild.text(x + 12, ty + 10, f"… and {len(new) - 4} more", "mini muted")
            ty += 18
        ty += 8
    bild.arrow([(x0 + 3 * (b + gap) - gap + 4, y + 17), (x - 4, y + 17)])
    return y + max(h, ty - y + 8)


def game_height(everyone: list[dict[str, str]]) -> float:
    phases = WORKFLOWS["game"]["phases"]
    roles = {p[0]: phase_roles(everyone, p[0], "game") for p in phases}
    return max(card_height(len(roles[p[0]]), bool(tools_of_phase(roles[p[0]], p[0])))
               for p in phases[:3])


def modules(bild: Picture, everyone: list[dict[str, str]], x0: float, y: float, width: float) -> float:
    gap = 16
    names = list(MODULES)
    b = (width - (len(names) - 1) * gap) / len(names)
    groups = {m: [r for r in everyone if r.get("set") == m] for m in names}
    # The descriptions decide where the roles start: as many lines as the longest one needs.
    text_lines = max(len(wrap(MODULES[m], b - 24, 11)) for m in names)
    roles_y = 42 + text_lines * 11 * 1.3 + 4
    h = roles_y + max(len(g) for g in groups.values()) * 23 + 16
    for i, m in enumerate(names):
        x = x0 + i * (b + gap)
        bild.rect(x, y, b, h, 12, "card")
        plugin = groups[m][0]["plugin"] if groups[m] else ""
        bild.text(x + 12, y + 22, m, "h3 mono")
        bild.text(x + 12 + mono_width(m, 14) + 8, y + 22, f"from {plugin}", "mini t-sub")
        bild.paragraph(x + 12, y + 42, MODULES[m], b - 24, 11, "mini muted", 1.3)
        ry = y + roles_y
        for r in groups[m]:
            bild.role(x + 10, ry, r["name"], sub=r["plugin"] != "workflow", width=b - 20)
            ry += 23
    return y + h


def team_flow(bild: Picture, x0: float, y: float, width: float) -> float:
    steps = [
        ("Entry check", "If the project lacks something for the phase, the team does not start"),
        ("Brief", "shared by all roles: subject, state, scope, write targets per role"),
        ("Roles in parallel", "one subagent per role with its own notes file and evidence"),
        ("Merge", "the main session leads and counts every finding once"),
        ("reality-checker", "checks the finished result last against the evidence"),
        ("Handoff", "document with which the next phase carries on without asking back"),
    ]
    gap = 22
    b = (width - (len(steps) - 1) * gap) / len(steps)
    h = 92
    for i, (title, what) in enumerate(steps):
        x = x0 + i * (b + gap)
        bild.rect(x, y, b, h, 10, css="fill: var(--bg); stroke: var(--workflow)")
        bild.add(f'<circle cx="{x + 18:.1f}" cy="{y + 19:.1f}" r="10" style="fill: var(--workflow)"/>')
        bild.text(x + 18, y + 23.5, str(i + 1), "small", style="fill: var(--bg); font-weight:700",
                  text_anchor="middle")
        bild.text(x + 34, y + 24, title, "small mono" if title == "reality-checker" else "small",
                  style="font-weight:700")
        bild.paragraph(x + 10, y + 46, what, b - 20, 11, "mini muted", 1.35)
        if i:
            bild.arrow([(x - gap + 3, y + h / 2), (x - 3, y + h / 2)])
    return y + h


def workflow(bild: Picture, everyone: list[dict[str, str]], y: float) -> float:
    start = y
    x0 = MARGIN + PADDING
    width = WIDTH - 2 * MARGIN - 2 * PADDING
    parts: list[tuple[str, float]] = []  # placeholder for the section, the height is only known at the end
    index = len(bild.parts)
    y += 58
    # Entry and toolbox
    bild.text(x0, y + 4, "Once per project", "h3")
    b = bild.command(x0, y + 16, "/workflow:setup-project", "workflow")
    bild.arrow([(x0 + b + 6, y + 28), (x0 + b + 30, y + 28)])
    bild.text(x0 + b + 36, y + 32, ".claude/workflow.json: workflow product or game, modules, check command",
              "small mono", style="font-size:11.5px")
    y += 62
    bild.text(x0, y + 4, "Any time", "h3")
    line = [
        ("/workflow:who", False, "who fits my task?"),
        ("/workflow:blueprint", False, "rules for every team"),
        ("/workflow:graph", False, "story → code → test → docs"),
    ]
    x = x0
    for command, human, what in line:
        b = bild.command(x, y + 16, command, "workflow", human_only=human)
        bild.text(x + b + 8, y + 32, what, "mini muted")
        x += b + 8 + sans_width(what, 11) + 28
    y += 58
    bild.text(x0, y + 4, "In the session (like daily, with roles; the same handoff format)", "h3")
    x = x0
    for command, human in [("/workflow:resume", False), ("/workflow:handoff", False),
                           ("/workflow:debugging", False), ("/workflow:small-change", True)]:
        x += bild.command(x, y + 16, command, "workflow", human_only=human) + 12
    y += 58
    # Three levels
    bild.text(x0, y + 4, "Three ways to address roles", "h3")
    levels = [
        ("Single role", "\"Have the pricing-analyst check the price\": one question, a second opinion"),
        ("Team of a phase", "a team skill starts several roles and delivers a result backed by evidence"),
        ("Whole workflow", "the phases below in order, from the idea to the review"),
    ]
    eb = (width - 2 * 16) / 3
    for i, (title, what) in enumerate(levels):
        ex = x0 + i * (eb + 16)
        bild.rect(ex, y + 16, eb, 62, 10, "card")
        bild.text(ex + 12, y + 38, title, "small", style="font-weight:700")
        bild.paragraph(ex + 12, y + 56, what, eb - 24, 11.5, "mini muted", 1.35)
    y += 96
    bild.text(x0, y + 4, "How every team skill runs", "h3")
    y = team_flow(bild, x0, y + 16, width) + 34
    # Product
    bild.text(x0, y + 4, "Workflow product: product development", "h3")
    bild.text(x0 + 290, y + 4, "solid: handover · dashed: way back · labels: tools used",
              "mini muted")
    y = product(bild, everyone, x0, y + 18, width) + 36
    # Game
    bild.text(x0, y + 4, "Workflow game: game development", "h3")
    bild.text(x0 + 290, y + 4, "roles from workflow-game", "mini t-sub")
    y = game(bild, everyone, x0, y + 18, width) + 36
    # Modules
    bild.text(x0, y + 4, "Modules: switch on per project, their roles join in the matching phases", "h3")
    y = modules(bild, everyone, x0, y + 18, width) + 36
    # Hooks
    bild.text(x0, y + 4, "Hooks: enforce the rules without anyone calling them", "h3")
    hooks = [
        ("Write, Edit", "write-access", "A role writes only in its area: notes, tests, docs or code."),
        ("Bash", "commands", "Roles may not commit or push; check command before every commit; guard rules."),
        ("gh pr", "pull-request", "Pull requests only as a draft, text from a file, without closing keywords."),
        ("role starts, ends", "post-check", "Compares git status: what a role changes outside its area, it reverts."),
        ("Bash", "rtk", "Shorter command output; the same as in daily and only once per command."),
    ]
    hb = (width - 4 * 14) / 5
    hh = 116
    for i, (when, name, what) in enumerate(hooks):
        hx = x0 + i * (hb + 14)
        bild.rect(hx, y + 18, hb, hh, 10, css="fill: var(--hook-light); stroke: var(--hook)")
        bild.label(hx + 10, y + 28, name, "hook")
        bild.text(hx + 10, y + 64, when, "mini mono muted")
        bild.paragraph(hx + 10, y + 82, what, hb - 20, 11, "mini", 1.35)
    y += 18 + hh + 24
    height = y - start
    # put the section as background before the content
    content = bild.parts[index:]
    del bild.parts[index:]
    bild.section(start, height, "workflow", "workflow",
                 "Teams of roles from the idea to the review · enable per project · brings daily and Spuernase along")
    bild.parts.extend(content)
    del parts
    return y


def tools_section(bild: Picture, everyone: list[dict[str, str]], y: float) -> float:
    h = 236
    bild.section(y, h, "tool", "tools", "kept as a copy in the package · installable on their own when workflow is off")
    x0 = MARGIN + PADDING
    width = WIDTH - 2 * MARGIN - 2 * PADDING
    research = [r["name"] for r in everyone if "spuernase" in r.get("tools", "")]
    cards = [
        ("spuernase", "MCP server, starts with workflow",
         "Web research without API keys: meta search, read any URL, PDF too. Needs uv.",
         f"{len(research)} roles with web research use it first, for example:",
         ["pricing-analyst", "ux-researcher"]),
        ("backlog-check", "/backlog-check:backlog-check",
         "Checks the backlog against fixed rules, without AI: criteria, size, dependencies, duplicates.",
         "team-backlog runs it before the reality-checker, team-acceptance stores the output as evidence.",
         []),
        ("accessibility", "/accessibility:a11y-supertest",
         "Accessibility supertest after WCAG 2.2 AA and EN 301 549 with axe-core and Playwright.",
         "team-acceptance starts it for a new user interface; the report is judged by:",
         ["accessibility-auditor"]),
    ]
    gap = 18
    b = (width - 2 * gap) / 3
    for i, (name, call, what, how, roles) in enumerate(cards):
        x = x0 + i * (b + gap)
        ky = y + 54
        bild.rect(x, ky, b, h - 72, 12, css="fill: var(--bg); stroke: var(--tool)")
        bild.label(x + 12, ky + 12, name, "tool")
        if call.startswith("/"):
            bild.command(x + 12, ky + 40, call, "tool")
        else:
            bild.text(x + 12, ky + 57, call, "small", style="font-weight:700; fill: var(--tool)")
        ty = bild.paragraph(x + 12, ky + 86, what, b - 24, 11.5, "mini", 1.35)
        ty = bild.paragraph(x + 12, ty + 4, how, b - 24, 11.5, "mini muted", 1.35)
        rx = x + 12
        for r in roles:
            rx += bild.role(rx, ty - 6, r) + 6
    return y + h


def generate() -> str:
    everyone, errors = load_roles()
    if errors:
        raise SystemExit("Header lines of the roles are faulty:\n" + "\n".join(errors))
    bild = Picture()
    y = header(bild, 18) + 24
    y = daily(bild, y) + 24
    y = workflow(bild, everyone, y) + 24
    y = tools_section(bild, everyone, y) + 20
    bild.text(WIDTH - MARGIN, y + 4, "Generated by tools/process_diagram.py from the header lines of the roles",
              "mini muted", text_anchor="end")
    return bild.svg(y + 22)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="only check whether the diagram is current")
    args = parser.parse_args()
    new = generate()
    if args.check:
        old = TARGET.read_text(encoding="utf-8") if TARGET.exists() else ""
        if old != new:
            print(f"{TARGET.relative_to(ROOT)} is outdated: python3 tools/process_diagram.py", file=sys.stderr)
            return 1
        print("Process diagram current.")
        return 0
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(new, encoding="utf-8")
    print(f"written: {TARGET.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
