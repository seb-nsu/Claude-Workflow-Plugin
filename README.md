# Workflow plugin

A plugin for Claude Code that organises work in teams of roles: from the idea through
backlog, development and acceptance to the review. Every role runs as a subagent of its own
with its own view, its own notes file and fixed write access.

The model is the review of a game project: seven specialist roles, a
cross-check of the evidence and a reality check of the finished report.

![Process diagram: the plugins daily and workflow, their skills, roles, hooks and tools and how to address them](docs/images/process.svg)

The diagram shows the whole package: which skills there are, which roles every team skill starts,
which hooks run on their own and which commands only the human starts. It is generated with
`python3 tools/process_diagram.py` from the header lines of the roles.

## The package

This repository is a marketplace for Claude Code with five plugins that belong together:

| Plugin | What for | After installation |
| --- | --- | --- |
| `daily` | every session: handoff and resume, small changes with a test, debugging, check command before commits, shorter command output via rtk ([details](plugins/daily/README.md)) | on |
| `workflow` | teams of roles from the idea to the review (everything from here on) | off until you enable it in the project; brings Daily and Spuernase along |
| `spuernase` | web research without API keys as an MCP server ([details](plugins/spuernase/README.md)) | on; only needed when Workflow is off |
| `backlog-check` | check a backlog against fixed rules, without AI ([details](plugins/backlog-check/README.md)) | off; only needed when Workflow is off |
| `accessibility` | accessibility supertest after WCAG 2.2 AA and EN 301 549 ([details](plugins/accessibility/README.md)) | off; Workflow uses it in acceptance |

On top come the sub-plugins `workflow-game`, `workflow-ai`, `workflow-app`,
`workflow-finance`, `workflow-ops` and `workflow-dormant` with further roles (see "Install").

**Languages:** Since version 2.0 all texts of the plugin (skills, role frames, hook
messages, documentation) are English. German stays an option: everything a run writes
(notes, reports, handoffs, commit messages, questions) follows `language` in
`.claude/workflow.json`, otherwise the language of the project's `CLAUDE.md`. Set
`"language": "de"` and the teams write German. German copies of this README and of the
handbook: [`README.de.md`](README.de.md), [`docs/handbook.de.md`](docs/handbook.de.md).
The German names of version 1.x keep working: config keys such as `pruefbefehl`,
folders such as `docs/uebergabe/` and `docs/abnahme/` are still read. Only one language
is loaded per session, so German costs no extra tokens.

## The five most important commands

| Command | What for |
| --- | --- |
| `/workflow:setup-project` | once per repository: checks the CLAUDE.md, sets role set and workflow |
| `/workflow:team-discovery <idea>` | is the idea worth it? Market, price, data protection with sources, recommendation |
| `/workflow:team-development <story IDs>` | builds stories on a branch with tests and opens a pull request |
| `/workflow:small-change <what>` | short route for small things (typo, clear bug) |
| `/workflow:resume` | new session: where was I, what is the next step? |

Not sure which role or skill fits? `/workflow:who` shows the overview for the
current project.

### Example: from the idea to the pull request

```
/workflow:setup-project
/workflow:team-discovery A subscription for bicycle repair at the customer's home
   → report with sources, recommendation "go"
/workflow:team-concept
/workflow:team-backlog
   → docs/backlog.csv with stories R1-01 … R1-12
/workflow:team-development R1-01 R1-02
   → branch, tests green, pull request with a checklist backed by evidence
/workflow:handoff          (at the end of the session)
/workflow:resume             (the next day)
```

Every team skill starts with an entry check. It says what the project lacks for this phase,
and also warns if `uv` is not installed for web research.

## Install

Requirements: a current version of Claude Code (for `dependencies` and
`defaultEnabled` in the manifests), Node.js for the hooks, Python 3 for the scripts of the
skills, Git and, for Spuernase, [`uv`](https://docs.astral.sh/uv/).

In Claude Code:

```
/plugin marketplace add seb-nsu/Claude-Workflow-Plugin
/plugin install daily@seb-nsu
/plugin install workflow@seb-nsu
```

`daily` is then on in every session. `workflow` is installed but off until you
enable it: in the menu `/plugin` under "Installed", or for one project only in its
`.claude/settings.json`:

```json
{ "enabledPlugins": { "workflow@seb-nsu": true } }
```

The same from the command line: `claude plugin enable workflow@seb-nsu --scope project`.
A sub-plugin enabled this way (for example `workflow-game@seb-nsu`) enables `workflow` and `daily`
for the project as well.

If `workflow` is on, `daily` is on too (dependency), and Spuernase comes along. Both
bring the same hooks (rtk, check command before the commit); they still run only once per
command. The skills `resume`, `handoff`, `small-change` and `debugging` exist in
both versions: `/daily:…` short and without roles, `/workflow:…` with roles. Both write
the same handoff format; `resume` reads the handoff of the other side.

Whoever used the Daily plugin from the separate marketplace `seb-nsu-daily` so far removes it
(`/plugin uninstall daily@seb-nsu-daily`). Otherwise its hooks run in addition.
Whoever still has the marketplace `seb-nsu` registered from the earlier private repository removes
it first (`/plugin marketplace remove seb-nsu`) and adds it again with the new address.

Then the skills are available as `/workflow:<name>` and the roles as `workflow:<role>`.
All plugins of the package carry the same version (`version` in `plugin.json`,
set with `python3 tools/version.py <x.y.z>`). When updating, a new state only arrives
if the version rises; commits on `main` without a new version do not reach the users.
What is new is in [`CHANGELOG.md`](CHANGELOG.md).

Roles for the game workflow and the modules are in small plugins of their own, so that every
session only loads the roles the project needs. Install them in addition when needed:

```
/plugin install workflow-game@seb-nsu       # game workflow and module godot
/plugin install workflow-ai@seb-nsu         # module ai
/plugin install workflow-app@seb-nsu        # module app
/plugin install workflow-finance@seb-nsu    # module finance
/plugin install workflow-ops@seb-nsu        # module ops
```

They are then called `workflow-game:<role>` and so on. Every sub-plugin depends on `workflow`:
whoever enables one in a project gets `workflow` and `daily` along. `workflow-dormant` is the reserve for roles
that according to `retro` contributed nothing over several runs; it is currently empty and is only
installed when needed.

Skills and roles read companion files in the plugin's folder. So that Claude Code does not
ask every time (and sessions without a user interface do not deny the reading), add
to your own settings or to the project's `.claude/settings.json`:

```json
{ "permissions": { "allow": ["Read(~/.claude/plugins/**)"] } }
```

`/workflow:setup-project` suggests that.

### Web research with Spuernase

The plugin brings the MCP server [Spuernase](plugins/spuernase/README.md) (`.mcp.json`):
meta search across search engines and communities, reading any URL including PDF, search within a
website. The roles with web research (`business-strategist`, `data-privacy-officer`, `historian`,
`investment-researcher`, `pricing-analyst`, `product-manager`, `research-synthesist`,
`trend-researcher`, `ux-researcher`) use it first; WebSearch and WebFetch remain as a fallback.

- Requirement: [`uv`](https://docs.astral.sh/uv/) on the machine. Spuernase is built at the first start
  from the source in the package (`plugins/spuernase/source/`); nothing must be installed by hand.
- Access mode for blocked pages via the environment variable `SPUERNASE_MODE`: `full` (default:
  AMP, Jina, Wayback), `extended` (only AMP and Wayback) or `strict` (no detours). `stealth`
  (disguised fetch against bot checks) additionally needs the extra `stealth` in `.mcp.json`.
- The tools return short Markdown. Feeds, sitemap and crawl run via `explore`.
- New Spuernase version: `python3 tools/fetch_spuernase.py <path-to-clone>` copies the source
  into the package and records the commit in `source/ORIGIN.json`. The tool names of the roles are generated by
  `tools/role_import.py`.
- Without Workflow, with Daily only: `/plugin install spuernase@seb-nsu`. If `workflow` is on, the
  separate plugin is unnecessary; both together start the server twice.

### Backlog Check and accessibility

Two own check tools are kept as a copy in the package and are called by the team skills:

- [Backlog Check](plugins/backlog-check/README.md) checks the backlog against the rules BC-01 to
  BC-20 (missing or uncheckable criteria, stories that are too large, cycles, duplicates).
  `team-backlog` runs it before the `reality-checker`, `team-acceptance` stores the output as
  evidence. Needs Python 3.11; the format of `docs/backlog.csv` is recognised.
- The [accessibility supertest](plugins/accessibility/README.md) checks after WCAG 2.2 AA and
  EN 301 549. `team-acceptance` runs it for a new user interface if it is set up in the
  project; the `accessibility-auditor` then only judges candidates and the remaining list.
  Needs Node 22.18 and Playwright.
- New version: `python3 tools/fetch_tool.py backlog-check|accessibility <path-to-clone>`
  copies the source and records the commit in `source/ORIGIN.json`.

## Structure

Three levels, each usable on its own:

| Level | Example | When |
| --- | --- | --- |
| **Role** | "Have the `pricing-analyst` check the price for X" | one question, a second opinion; without cross-check |
| **Team** | `/workflow:team-discovery <idea>` | a result backed by evidence for the next phase |
| **Workflow** | phases in order | a project from start to end |

Two workflows, chosen per project in `.claude/workflow.json`:

**`product`** – product development

| Phase | Skill | Result |
| --- | --- | --- |
| Discovery | `/workflow:team-discovery` | market, business model, price, data protection, optionally a simulated buyer panel; recommendation go, stop or change course |
| Concept | `/workflow:team-concept` | concept, open questions |
| Backlog | `/workflow:team-backlog` | backlog with criteria, work packages, ADRs, kickoff briefs |
| Development | `/workflow:team-development` | branch with tests, code, docs; pull request with a checklist backed by evidence |
| Acceptance | `/workflow:team-acceptance` | acceptance report with recommendation; optionally a second opinion by another model family |
| Finish | `/workflow:finish-pr` | pull request with green CI and answered comments, merge after consent |
| Pilot | `/workflow:team-pilot` | dry run per persona, evaluation of real feedback |
| State review | `/workflow:review-team` | report with work packages |
| Retro | `/workflow:retro` | docs, lessons learned, check before publication |

**`game`** – game development

| Phase | Skill | Result |
| --- | --- | --- |
| Design | `/workflow:game-design` | design document, specification with rule IDs |
| Balancing | `/workflow:game-balancing` | values with reasons and evidence from a simulation |
| Production | `/workflow:game-production` | briefs, generation from start images (poses, motions, sprite sheets) and checks for graphics, sound, texts |
| Integration, acceptance, playtest, state review, retro | as above | as above |

**Modules** (can be switched on per project): `ai` (prompts, RAG, model evaluation, agents, MCP),
`app` (mobile, desktop), `finance` (controlling, cloud costs, financial model,
securities analysis), `godot`.
In addition `ops` (performance, CI and delivery, reliability, backups,
incidents); `ai` also covers data pipelines, `finance` also payments and subscriptions.

**Routes in development:** For a refactoring the `test-author` first pins down today's
behaviour with tests that are green on the old state; for a performance improvement
measurements are taken before and after under the same conditions
([`skills/team-development/reference/routes.md`](skills/team-development/reference/routes.md)).

In addition `/workflow:blueprint` (rules for all teams), `/workflow:who` (overview, filtered
to the project), `/workflow:graph` (traceability and graphs) and
`/workflow:setup-project` (once per repository).

For continuity between sessions, without a team: `/workflow:handoff` records the state at the
end (commit, changed paths, evidence, decisions, open points, next step),
`/workflow:resume` reconciles this handoff in a fresh session with the real state
of the repository and names the next step.

The diagrams of both workflows and all 65 roles are in
[`skills/who/TEAM.md`](skills/who/TEAM.md), generated from the header lines under `agents/`.

## Usage

```
/workflow:setup-project               once per repository: workflow, modules, team
/workflow:who                         overview: who is there for this project
/workflow:who set the price for the app
/workflow:team-discovery <idea>       check an idea
/workflow:team-development            implement a work package as the kickoff brief says
/workflow:small-change                small change: one role, check command, short acceptance
/workflow:team-acceptance             accept a pull request (fresh session)
/workflow:finish-pr                   take an accepted pull request to the merge
/workflow:team-pilot                  prepare or evaluate a user test
/workflow:review-team                 review of the current state
/workflow:handoff                     record the state at the end of the session
/workflow:resume                      pick up again in a fresh session
/workflow:debugging                   find the cause of a bug before changing anything
/workflow:session-audit               show with evidence why a skill went wrong in a session
```

All skills: `/workflow:blueprint`, `/workflow:who`, `/workflow:graph`,
`/workflow:setup-project`, `/workflow:team-discovery`, `/workflow:team-concept`,
`/workflow:team-backlog`, `/workflow:team-development`, `/workflow:small-change`, `/workflow:team-acceptance`,
`/workflow:team-pilot`, `/workflow:review-team`, `/workflow:retro`,
`/workflow:game-design`, `/workflow:game-balancing`, `/workflow:game-production`,
`/workflow:handoff`, `/workflow:resume`, `/workflow:debugging`,
`/workflow:finish-pr`, `/workflow:session-audit`.

### Started only by the human

These skills carry `disable-model-invocation: true`. They cost a lot or act
outside and never start on their own; other skills and roles only name them as a
slash command that the human types:

- `/workflow:team-development`
- `/workflow:small-change`
- `/workflow:team-pilot`
- `/workflow:game-production`
- `/workflow:finish-pr`

`/workflow:who`, `/workflow:blueprint` and `/workflow:team-acceptance` stay callable by the
model. According to the Claude Code documentation the field takes the skill's description out of
the context; as a slash command it stays callable. This has not yet been observed in a session.
`tools/test_skills.py` checks the list, the field and that nobody calls one of these skills as
`workflow:<name>` without a slash.

### In other agent programs

Besides `.claude-plugin/plugin.json` the repository carries a second manifest in the
open plugin format (`plugin.json` in the root folder) and a second catalogue
(`.agents/plugins/marketplace.json`), both with the name `workflow`. Skills and roles
exist only once; nothing is maintained as a copy.
For Cursor there is a third manifest (`.cursor-plugin/plugin.json`, one per plugin) and catalogue
(`.cursor-plugin/marketplace.json`). `tools/ports.py` generates them, the hook files for Codex
and Cursor and the rule for Cursor from the same sources; the check in CI fails if one is stale.

| Program | Skills | Roles (`agents/`) | Hooks (write permissions, locks) |
| --- | --- | --- | --- |
| Claude Code | yes | yes | yes |
| Programs with the open plugin format | probably yes [not checked] | probably no | no |
| Codex | yes, through the catalogue [not checked] | as Codex agents through `tools/ports.py install codex` [not checked] | through `hooks/codex-hooks.json` once the human trusts them with `/hooks` [not checked] |
| Cursor | yes, through the plugin [not checked] | yes, from `agents/` of the plugin [not checked] | through `hooks/cursor-hooks.json` [not checked] |

Skills that would be unsafe without hooks (`team-development`, `small-change`,
`team-acceptance`, `review-team`, `finish-pr`) say so in their first line. Hooks for Codex run only after
the human trusts them in Codex (`/hooks`); Codex asks again whenever a hook changes.

#### Codex

```
codex plugin marketplace add seb-nsu/Claude-Workflow-Plugin
```

Then install `daily` and `workflow` from the catalogue `seb-nsu` in Codex (as needed also
`spuernase`, `backlog-check`, `accessibility`) and trust their hooks with `/hooks`. Codex does not take
roles from a plugin. They come from a clone of this repository:

```
python3 tools/ports.py install codex --project <your project>   # or --user for ~/.codex
python3 tools/ports.py install codex --project <your project> --with game,ai
```

This writes every role as `.codex/agents/<role>.toml` (role text whole, plus the folder of the
clone and the role's write access) and a marked block into the project's `AGENTS.md` that says how
the skills name skills and roles. `--with` adds the modules (`ai`, `app`, `finance`, `game`, `ops`,
`dormant`, or `all`), `--remove` takes out exactly what the installer put in, `--dry-run` only shows it.
After an update of the clone, run the installer again.

Spuernase as an MCP server in `~/.codex/config.toml`:

```toml
[mcp_servers.spuernase]
command = "uvx"
args = ["--from", "<clone>/plugins/spuernase/source[pdf,ocr,mcp]", "spuernase", "mcp"]
```

#### Cursor

In Cursor: Customize > Plugins > Import from Repo with the address of this repository, then install
`daily` and `workflow` (and the modules as `workflow-<module>`). From a clone instead:

```
python3 tools/ports.py install cursor --with game,spuernase   # links into ~/.cursor/plugins/local/
```

The plugin brings skills, roles, hooks, Spuernase and the rule `ports/cursor/rules/workflow.mdc`, which
says how the skills name skills and roles.

#### What differs from Claude Code

- Names: `/workflow:<skill>` is the skill `<skill>`, `workflow:<role>` and `workflow-<module>:<role>`
  are the agent `<role>`. `${CLAUDE_PLUGIN_ROOT}` is the folder above `skills/` or `agents/`.
  The rule for Cursor and the block in `AGENTS.md` say so.
- Hooks: the same files as in Claude Code run through `hooks/adapter.mjs`, which translates the
  input and the answer (write access, locks, guard rules, pull request rules, check command before the
  commit, post-check of a role). Not carried over: `rtk.mjs` (Codex takes a rewritten command only
  together with an approval, which would go past the approvals in Codex; Cursor has no channel for it)
  and in Cursor the hint for `CLAUDE.md`. The adapter never passes on an approval.
- From Daily, `repeated-error.mjs` is not carried over (the adapter does not translate the event for
  failed commands), and `check-rules.mjs` only protects files of their own such as `ruff.toml`.
- Codex changes files as one patch: the adapter checks every file of it; a patch it cannot read is
  denied for a role.
- The role: Claude Code names it in every call of a role. Codex and Cursor name it at the start of
  the role; the adapter remembers it by the role's id. Whether the later calls carry that id is not
  checked yet. Until a trial run confirms it, the human reviews every change a role makes.
- Model per role (`model:` in the header) and the tool list of a role are not carried over; the
  program's own settings apply.
- `daily` and `workflow` both bring `handoff`, `resume`, `small-change` and `debugging`. Claude Code keeps
  them apart by the prefix; whether Codex and Cursor show both is not checked.

## Handbook

Details are in [`docs/handbook.md`](docs/handbook.md): catalogue of tiers,
rigor, rules across all phases, checks in CI, metrics, graphs, what the
project contributes, maintaining roles, entry check, technical enforcement and
write permissions. Authoritative for teams is the skill `blueprint`; the handbook describes
it for humans.

## Trial runs

The tests under `tools/` read files: structure of the skills, references to roles, scripts
and phases, the scripts themselves. Whether a session follows the instructions only a
real run shows. For that there is [`evals/trial-run.md`](evals/trial-run.md) with the
points per skill and a log. So far only the pattern of `review-team` has been tried on a
real project.

Two runners help with it, both started by hand and only advisory:

- `tools/probe.py trigger`: trigger probe. Per skill two to three requests from
  `evals/triggers.json` (German: `triggers.de.json`) that do not name the skill. Per request one session without a
  user interface in an empty throwaway folder; the tool call shows whether the
  expected skill was loaded. Result under `evals/results/`.
  `--estimate` shows number and cost and starts nothing; `--fail-under 80` turns the result into an
  exit code. In GitHub: Actions, "Trigger probe", only by hand.
- `tools/probe.py compare --base main`: comparison run. The fixed tasks from
  `evals/comparison/` run once with the main branch and once with the current
  state. Four results: `passed`, `failed`, `not applicable`,
  `not run` with a reason.

Both assume that `claude -p --plugin-dir … --output-format stream-json` loads the plugin
and outputs the skill calls. Checked with Claude Code 2.1.334: it loads when `plugins/daily`
is passed as a second `--plugin-dir` (dependency); `probe.py` passes both. If the plugin does not load or
an installed copy of the same name is active, the result says "not run", never
0 percent. Every run costs tokens at list price.

If a skill ran differently than described in a real session,
`/workflow:session-audit` shows from the session transcript with lines what happened (skill
listed and called, roles, hooks, errors) and assigns the deviation to a cause.

Every skill ends with a fixed block "Feedback on the skill" that
`tools/feedback.py --write` generates and `tools/test_skills.py` checks word for word.

## Backlog

Open extensions of the plugin are in [`docs/backlog.csv`](docs/backlog.csv), in the same
format that `team-backlog` creates for projects.

## Sources

Most roles come from agency-agents (`sources/agency-agents.json`). Ideas and
structure of single parts come from ponytail, Claude-Code-Game-Studios and scrum-skill;
what exactly and what deliberately not is in
[`sources/other-sources.md`](sources/other-sources.md).

## State and next steps

Every phase of both workflows has a skill. So far only the pattern of the
review team has been tried (on a game project) with eight of today's 65 roles. Everything else is
derived from the way of working of the existing projects and has to prove itself in the first real
run. `retro` evaluates which roles deliver findings of their own; what contributes nothing over
several runs is made dormant: the role moves into the plugin
`workflow-dormant` and stays available there.

Recommended order for trying it out:

1. `review-team` in a project with an earlier review, compared with the report from then.
2. `setup-project` and `graph` in a project with a backlog as CSV.
3. `team-development` and `team-acceptance` on a small work package.
4. `team-pilot` for a project that is built but not used yet.
5. `team-discovery` with the next new idea.

Not included: the graph tools themselves. The hooks are covered by tests. In real
sessions with Claude Code these ran: the git status check after roles, the sub-plugins, the
dependencies between the plugins, the check command before the commit (once, even when Daily
and Workflow are active) and the start of Spuernase from the package.

The adopted roles are in English and partly geared to US conditions. Roles on
law, finance and investing do not replace advice; their frame says so.

## Security

- The hooks run the command that the project's `.claude/workflow.json` names under `pre_commit`.
  If you open a foreign repository, read this file before Claude commits there.
- Spuernase reads only public pages: no login, no cookies, nothing is posted.
- The hooks enforce write permissions and locks for roles; on an error of their own
  hooks let the call through, the guard rules for roles refuse.

## Sources and licence

Contributing: [`CONTRIBUTING.md`](CONTRIBUTING.md).

The package is under the MIT licence ([`LICENSE`](LICENSE)). Spuernase brings its own
MIT licence (`plugins/spuernase/source/LICENSE`), as do Backlog Check and the
accessibility supertest (`plugins/backlog-check/source/LICENSE`, `plugins/accessibility/source/LICENSE`).

The roles with `source: agency-agents/…` come from
[msitarzewski/agency-agents](https://github.com/msitarzewski/agency-agents) (MIT), state
see `sources/agency-agents.json`, licence text under `sources/LICENSE-agency-agents`.
