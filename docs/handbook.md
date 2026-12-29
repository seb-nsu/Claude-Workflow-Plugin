# Handbook of the Workflow plugin

Getting started and installation are in the [README](../README.md). Authoritative for teams is the
skill `blueprint`; this handbook describes details for humans.

## Usage: checks, metrics, blueprint

### Checks in the project's CI

`setup-project` offers the template `templates/workflow-check.yml`. On every
pull request it runs `weaknesses.py` (weakened checks, closing keywords) and
the reconciliation of the handoff. So the machine checks what otherwise only stands in the skill.
The human marks justified exceptions with the label `weakening-justified`.

In addition two templates for security that `setup-project` offers:
`templates/security.yml` searches with gitleaks (version and checksum pinned) for secrets
in every pull request and stores the report as an artifact; `templates/dependabot.yml`
keeps npm, pip and Actions dependencies up to date, small updates grouped.

### Metrics

After every run `skills/retro/scripts/metrics.py collect` counts findings per role and
attempts from the notes and writes them to `<notes_dir>/metrics.csv`.
`metrics.py evaluate` shows which roles find nothing over several runs, how many
acceptance rounds a package needed and, as far as given, what it cost. Costs are
never estimated. With `--json` the script prints the numbers in machine-readable form.

### Structure of the blueprint

Every team skill loads the blueprint. Therefore `skills/blueprint/SKILL.md` contains only the core
(rules, terms, rigor, plan of the phase, after the run; at most 240 lines, checked by the
test). Phases and catalog, closing and splitting as well as enforcement and project are in
`skills/blueprint/reference/` and are read only when needed.

## Catalog: tiers and capabilities

Skills and roles name no model and no program. They work with tiers and
capabilities; the catalog resolves them.

| Level | Place | Content |
| --- | --- | --- |
| Plugin | `skills/blueprint/catalog/standard.json` | default: tiers `strong`, `standard`, `cheap` |
| Machine | `~/.claude/workflow/catalog.json` | meaning of the tiers on this device, fallback chains, tools with call, cost and approval |
| Project | `.claude/workflow.json` | selection: tier per phase, disabled phases, required capabilities |

In the project:

```json
"phases": {
  "backlog":    { "tier": "standard" },
  "acceptance": { "tier": "strong", "thinking": true },
  "discovery":  false
},
"capabilities": { "production": ["image-generate", "pixel-edit"] }
```

A role can run cheaper in a project than its phase, but only after a
passed model probe in exactly this project (`skills/retro/reference/model-probe.md`).
`retro` then enters it itself; without `checked` and `evidence` the entry does not count:

```json
"role_tiers": { "evidence-collector": { "tier": "cheap", "checked": "2026-12-02",
                                        "evidence": "docs/retro/2026-12-02/model-probe.md" } }
```

On the machine (template: `skills/blueprint/catalog/machine.example.json`):

```json
"tiers": { "strong": { "model": "opus", "effort": "max", "fallback": ["standard"] } },
"tools": { "meshy":    { "capabilities": ["image-generate", "3d-rig", "3d-motion"], "kind": "mcp",
                         "mcp": "meshy", "cost": "Credits", "approval": true },
           "deepseek": { "capabilities": ["code-draft"], "kind": "api", "env": "DEEPSEEK_API_KEY",
                         "call": "python3 …/code_draft.py …", "cost": "Tokens", "approval": true } }
```

The example contains the whole chain of a pixel art game: images and poses via an
image API or the human's chat, rigs and motions via a 3D service, angles and
renderings via a 3D program, sprites via a pixel program (each as an MCP server or
command line) and code drafts via an outside model.

- `python3 skills/blueprint/scripts/catalog.py` shows what applies on this machine; the
  entry check shows the plan of the phase before every run.
- **Fallback:** If a tier is disabled, its fallback chain applies. For a capability
  the first available tool applies; if everything is missing, the skill prints the steps as a list
  for the human.
- **Cost:** Tools with `cost` or `approval` are only called after approval with
  a named number. The approval comes as a sentence to type, not as a card.
- **MCP servers:** `catalog.py` looks whether the server is in `.mcp.json` or
  `~/.claude.json`; whether it is connected is checked by the session.
- **Code draft from outside:** The capability `code-draft` calls an outside model via
  `skills/team-development/scripts/code_draft.py` (any interface in the format
  `chat/completions`). The draft only lands in a folder of its own; an `implementer` in
  Claude Code checks and corrects it, then tests, `code-reviewer` and
  `ai-generated-code-auditor` run. The pull request names what was adopted, changed and
  discarded.
- **Second opinion:** The capability `second-opinion` lets a model of another
  family (Codex, Cursor) read the diff in acceptance, via
  `skills/team-acceptance/scripts/second_opinion.py`. The program runs read-only; if it
  changes a file anyway, the answer is discarded. It gets criteria and diff, not the text
  of the pull request. Its findings only count once a role has backed them in the code.
- **The project's procedure:** Under `guides` the project names per phase the files
  in which it records its pipeline (for example the lessons learned). They take precedence over the
  general procedures.
- **Thinking** applies per session, not per role; the skill points out deviations.
- **Short form:** `model` and `effort` directly in the phase, without a catalog.
- **Only Claude models as `model`.** If a tier runs through a redirect to another
  model, the actual model is under `actual` and appears in the
  reports. Other agent programs as executors are planned, but not built.
- Disabled phases are not suggested and not waited for; they can still be
  started explicitly.

## Rigor

One switch in the project sets how much effort each team spends:

| `rigor` | Team | Cross-check | Documents |
| --- | --- | --- | --- |
| `light` | at most two specialist roles and `reality-checker` | critical findings only | brief |
| `standard` | two to three specialist roles and `reality-checker` | critical and important findings | as in the skill |
| `full` | full role set | every finding | detailed |

```json
"rigor": "light",
"phases": { "acceptance": { "rigor": "full" } }
```

A phase can be stricter than the rest. The ten rules of the blueprint apply at every
rigor: `light` saves roles and text, not evidence. Without a setting the size
of the team follows the occasion as before.

## What applies across all phases

- **Evidence per state.** A piece of evidence names the commit it applies to.
- **No case, no finding.** A finding names the input or situation that leads to the wrong
  result. Findings have a kind: `bug`, `risk`, `load`, `missing test`,
  `rule`, `lean`.
- **As little new code as possible.** The `implementer` goes through a fixed ladder (does
  it have to exist, does it exist already, can the platform do it …) and reports what was left out and
  shortcuts. The `guardrails-reviewer` also looks for code that is not needed.
- **Five states:** integrated, done, accepted, shipped, released.
- **Scope with a baseline:** `team-backlog` records the scope per release, every
  change is added with a date, `retro` puts both side by side.
- **Improvements in measure:** `retro` first checks the old ones and records at most three
  new ones.

## Three rules against known failures

1. **Pilot before the second release.** First people use the first release, then
   building goes on.
2. **Scope after acceptance.** A release is at most as large as can be checked
   through on one's own in one week.
3. **Publishable from day one.** No personal details, real domains
   or secrets in the repository.

## Graphs

- **Flow and roles:** per workflow one Mermaid diagram in `skills/who/TEAM.md`, generated.
- **IDs across all phases:** sources `Q-`, assumptions `A-`, stories and rules after the
  project's pattern (`id_pattern`), findings from the pilot `F-`.
- **Traceability:** `skills/graph/scripts/traceability.py` searches the IDs of the backlog
  in tests, code, docs and commits and writes a table with gaps and one
  diagram per epic. Standard library only, runs in every repository with IDs.
- **Code and knowledge graph:** graphify or code-review-graph are set up per project,
  not shipped with the plugin. The skill `graph` says which
  tool fits what and how the teams use it in every phase.

A graph is a view, not a source. What counts as evidence is the file with the line.

## What the project contributes

Create a section "Team" in the project's `CLAUDE.md`:

```markdown
## Team

- Role set: godot-game
- Evidence: screenshot or GIF from the running game, measured value as a file, file with line
- Write areas: review roles only `docs/review/<date>/`
- Check commands: `python3 tools/check_all.py`
- Own roles: none
```

Specialist roles that only one project needs live there under `.claude/agents/`.

## Maintaining roles

**Create a role of your own:** write the file `agents/<name>.md` with these header lines.
`name`, `description`, `tools` and `color` are evaluated by Claude Code; the other fields are
for the overview.

```yaml
---
name: example
description: "What the role is for and when it is used."
tools: Read, Grep, Glob, Bash, Write
abbrev: BX
phase: review, acceptance
set: core
workflow: product, game
writes: only notes file
write_access: notes
source: own
---
```

Allowed phases: `discovery`, `concept`, `backlog`, `development`, `acceptance`, `pilot`,
`review`, `retro`, `design`, `balancing`, `production`. `workflow` is `product`,
`game`, both or `module` (then `set` decides the module). An optional field
`hint` in `sources/agency-agents.json` restricts the original text of a role.
Roles that only one project needs do not belong here, but in `.claude/agents/`
of the project (template in the skill `setup-project`).

**Adopt a role from agency-agents:** read the file in the original, enter it in
`sources/agency-agents.json`, then:

```
git clone https://github.com/msitarzewski/agency-agents /tmp/agency-agents
git -C /tmp/agency-agents checkout <commit from sources/agency-agents.json>
python3 tools/role_import.py /tmp/agency-agents
python3 tools/team_overview.py
```

The original text is adopted in full. Before it stands a fixed frame: the role
only sets the point of view, the shared brief and the project's rules take precedence.
Do not edit generated role files by hand.

So that every role costs little at the start, the script moves code examples and the sections
on deliverables, advanced capabilities, communication style, success metrics and
learning to `role-reference/<role>.md`. The role text has a pointer at that place;
the role reads the file when needed (the blueprint names the absolute path). A test checks
that no line of the original gets lost. Companion files written by hand are called
`role-reference/<role>-<topic>.md` and are named in the role text as required reading,
for example the checklist by attack classes for the `appsec-engineer`
(after Cloudflare's security-audit-skill, MIT).

**After every change to roles:**

```
python3 tools/team_overview.py
python3 -m unittest discover -s tools -p "test_*.py"
```

CI checks both.

## Entry check

Every team skill starts with `skills/blueprint/scripts/entry_check.py --phase <phase>`. The
script checks whether the project has the basis for the phase (CLAUDE.md, section "Team",
rules, check command, backlog with IDs and acceptance criteria), and names the remedy for every
gap. On errors the team does not start.

## What is enforced technically

Hooks under `hooks/` run on every write and shell call (Node, no
dependencies):

| Rule | Applies to | Source |
| --- | --- | --- |
| Write only in one's own area | every role with `write_access` in the header lines | role file, `write_paths` in the project |
| Do not change generated files by hand | everyone, the main session too | `locked` in `.claude/workflow.json` |
| No commit, reset, push | review roles, test author, docs updater | fixed |
| No push, no pull request | implementer | fixed |
| Check command before every commit | everyone | `pre_commit` in `.claude/workflow.json` |
| No code from the network into an interpreter (`curl … \| sh`, `base64 -d \| sh`, `eval $(curl …)`) | every role | fixed (`hooks/guard.mjs`) |
| No writing to `.claude/settings*.json`, `.claude/hooks/`, `.claude/agents/`, `.claude/workflow.json`, `.mcp.json`, `.git/hooks/`, `.git/config`, shell startup files, `.ssh/authorized_keys` | every role, via writing and via the shell | fixed (`hooks/guard.mjs`) |
| Set up nothing permanently (`crontab` except `-l`, task scheduling, autostart) | every role | fixed (`hooks/guard.mjs`) |
| Pull requests only as a draft, text from a file, no `closes #…` (`gh pr create`, `gh pr edit`, `gh api …/pulls`) | everyone, the main session too, in projects with `.claude/workflow.json`; can be switched off with `"pr_rules": false` | fixed (`hooks/pull-request.mjs`) |
| Check at the end: changed files according to `git status` lie in the role's area, otherwise the role undoes its change (also catches writing via the shell) | every role with `write_access`, in Git projects | fixed (`hooks/post-check.mjs`) |
| No change to test configuration (pytest.ini, tox.ini, setup.cfg, conftest.py, vitest, jest, playwright configuration, `.github/workflows/`) | roles with `write_access: code` | fixed, unless `write_paths.implementer` names the file explicitly |

The hooks only apply where a role or the project asks for it. Without
`.claude/workflow.json` and outside of roles nothing changes; the main session is
exempt from the fixed locks so that `setup-project` stays possible. The fixed
locks for roles **fail closed**: if the input is unreadable or the
check fails, the call is refused. The other rules let the call through on an
error of their own.

[checked: Claude Code 2.1.334, 2026-12-02] Claude Code passes the hooks for roles of the
plugin `agent_type` = `workflow:<role>`, also on SubagentStart and SubagentStop.

In Codex and Cursor the same hook files run through `hooks/adapter.mjs` (`hooks/codex-hooks.json`,
`hooks/cursor-hooks.json`, generated by `tools/ports.py`). The adapter translates the input into the
shape of Claude Code (one Codex patch into one check per file, Cursor's `beforeShellExecution` into a
shell call) and the answer back; it never passes on an approval. Not carried over: `rtk.mjs`.
[not checked] Whether Codex and Cursor name the role in the calls of a role; the adapter remembers
the role from the start of the role by its id. Until a trial run confirms it, the human reviews every
change of a role there. Details: README, "In other agent programs".

### Shorter shell output with rtk

`hooks/rtk.mjs` rewrites shell commands via `rtk rewrite` if
[rtk](https://github.com/rtk-ai/rtk) is installed (Windows: `winget install rtk-ai.rtk`).
Do not run `rtk init -g`, otherwise two hooks run. The check command is never
rewritten, because its output is the evidence. Switch off with `"rtk": false` in
`.claude/workflow.json`. Without rtk nothing changes.

On Windows, Claude Code runs commands with the tool PowerShell. The rules for commands apply there too, rtk does not.

`rtk.mjs` and the check before the commit (`commit-check.mjs`) are the same in the Daily plugin.
Since `workflow` depends on `daily`, both hooks are active; `once.mjs` makes sure that per
command only one works (a marker per `tool_use_id` in the temporary folder).

Writes via the shell (redirections, `sed -i`) are stopped beforehand only by the lock for the
protected targets; all others are caught by the check at the end of the role.

## Write permissions

| `write_access` | May write | Default, changeable under `write_paths` |
| --- | --- | --- |
| `notes` | notes and evidence | `docs/<phase>/**`, plus `write_paths.notes` |
| `tests` | tests, test data, notes, open questions | usual test folders and names, or `write_paths.tests` |
| `docs` | documentation except `CLAUDE.md` | `docs/**`, `*.md`, `CHANGELOG*` |
| `code` | everything except tests and `CLAUDE.md` | can be restricted via `write_paths.implementer` |

Review roles also only have the tools `Read, Grep, Glob, Bash, Write`, so no
`Edit`.
