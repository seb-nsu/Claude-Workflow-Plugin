---
name: setup-project
description: Sets up a repository for working with the teams of this plugin. Checks the CLAUDE.md, creates the Team section, proposes a role set, creates a specialist role of its own if needed and shows what the project still lacks. Use once per project or when role set or rules change.
---

# Set up a project

Work through the points in order. Change nothing without confirmation; first show the
finding and the proposal as a whole.

## 1. Take stock

First run the entry check from the skill `workflow:blueprint`
(`scripts/entry_check.py --phase development`). Its errors and warnings are the list that
this skill works through. At the end it runs once more and must pass without errors.

If the repository is new and empty, first create the scaffold: `CLAUDE.md` after
`templates/claude-md.template.md`, the folders `docs/concept/`, `docs/adr/`,
`docs/open-questions.md`, `docs/lessons-learned.md`, `CHANGELOG.md`. Rules and backlog
come afterwards with `workflow:team-concept` and `workflow:team-backlog`; until then
the placeholders stay and the entry check for development stays red. That is
intended.

- **`CLAUDE.md`:** Is it in the root folder, spelled exactly like this? A
  file `Claude.md` or `claude.md` is not loaded on systems that distinguish upper and
  lower case. Proposal: rename it with `git mv`.
- **Rules:** Which sections hold fixed rules? Are they worded as checkable statements?
  The `guardrails-reviewer` can only check what is written there.
- **Check commands:** Which command runs the same checks as CI? If there is
  no single one, propose a script.
- **Places:** Where are concept, backlog, work packages, ADRs or decisions, open
  questions, lessons learned, CHANGELOG? What is missing?
- **IDs:** Do stories, rules and work packages carry stable IDs, and do they appear in
  commits and test names?
- **Kind of project:** game, web application, library, command line; user interface,
  sign-in, personal data, API, database?

## 2. Choose workflow and modules

Propose from what exists and have it confirmed:

- **`workflow`:** `game` if the project is a game or a mod, otherwise `product`.
- **`modules`:**
  - `ai` with language models, RAG, agents, evals or an MCP server,
  - `app` with mobile apps (Expo, React Native) or desktop apps (Electron, Tauri),
  - `finance` with cost, controlling, finance or investment topics,
  - `ops` when the project is shipped and operated (deployment, servers,
    database in operation) or performance is a criterion,
  - `godot` for games with Godot,
  - further sets as needed, for example `web` for a game with a web interface or
    `discovery` for market research on a game.

Both go into `.claude/workflow.json` (step 4). `/workflow:who` then shows only the
roles that belong to the project.

The roles of the game workflow and of the modules live in plugins of their own, so that a session
only loads the roles the project needs: `workflow-game` (game and `godot`),
`workflow-ai`, `workflow-app`, `workflow-finance`, `workflow-ops`. Name the matching ones to the human
(`/plugin install <name>@seb-nsu`) and propose entering them in the project's `.claude/settings.json`
under `enabledPlugins` (step 8), so that they are only active there.

## 3. Propose the section "Team"

Propose a section for the `CLAUDE.md` after `templates/team-section.md`:

- **Role set:** from the sets under `role-sets/` of the skill `review-team`, cut down to
  the roles that fit the kind of project. Better five that fit than ten that might.
- **Evidence:** what counts as evidence in this project.
- **Write areas:** per role, with the real folder names of the project.
- **Check commands.**
- **Do not touch:** generated files, paths shared with other repositories.

## 4. `.claude/workflow.json`

Create the file after `templates/workflow.json`. It is the machine-readable side of the
section "Team"; the plugin's hooks and the entry check read it.

- `workflow`, `modules`: from step 2.
- `id_pattern`: regular expression for the IDs of stories or rules, if the project
  keeps no backlog as CSV (for example `[A-Z]{2,4}-R[0-9]+`).
- `rigor`: Ask once how much effort the teams should make: `light` (usual for
  a project one human accepts alone), `standard` or `full`. The table is
  in the blueprint. If only a delicate part is to be checked strictly, the phase gets its
  own value (`"acceptance": { "rigor": "full" }`). Without a wish the entry stays out.
- `phases`: Ask which phases the project does not need (a tool for
  one's own use, for example, neither `discovery` nor `pilot`) and enter them with `false`.
  Ask whether individual phases should get a particular tier; without a wish the
  entry stays out. Usual choice: `strong` for `acceptance` and `review`, `cheap` for
  `retro`.
- `capabilities`: per phase what is needed outside Claude Code (for games
  mostly `production` with image, pixel graphics, sound; `development` with `code-draft` if
  a model outside Claude is to write drafts; `acceptance` with `second-opinion`
  if a model of another family is to read every pull request too). Name capabilities, not
  programs; the usual names are in `reference/phases-and-catalog.md` of the blueprint.
- `guides`: per phase the documents in which the project already records its procedure with these
  tools (lessons learned, pipeline). Ask about them if the project has
  already produced graphics or sound; sections with `#` may be given.
- `check_command`: the complete check as in CI.
- `measure_command`: only if performance is a criterion. A command that prints the metric
  (load time, response time, memory), locally or against a test environment, never against
  production. It is used by the route `performance` in development and by acceptance.
- `pre_commit`: check before every commit. Choose a command that runs through in at most one to
  two minutes (lint and fast tests), otherwise every commit becomes a test of patience.
  Leave it out if there is no fast command.
- `backlog`, `concept`, `criteria`: paths. `criteria` only if the acceptance criteria
  are in a document instead of a CSV.
- `write_paths`: only enter what differs from the defaults. `tests` for
  unusual test folders, `notes` for additional write targets of the review roles (for
  example own check scripts after a fixed name pattern), `implementer` to limit the implementer
  to areas.
- `locked`: generated files with the command that regenerates them. Take over every
  rule of the `CLAUDE.md` that says "never edit by hand".

After creating it, show the human what is now enforced technically and what is not
(section "What is enforced technically" in `reference/enforcement-and-project.md` of the blueprint).

### Catalog of the machine

Run `scripts/catalog.py` from the skill `workflow:blueprint` and show the result.
The catalog applies to all projects on this device and is not versioned.

- If a capability the project needs is missing, ask what the human does it with on this
  machine, and propose the entry (template:
  `catalog/machine.example.json` in the skill `blueprint`). Write the file outside the
  project only after explicit consent.
- Credentials never belong in the catalog, only the name of the environment variable.
- In a session without the human's machine (cloud) there is usually no catalog of its own.
  Then the plugin's defaults apply, and capabilities without a tool become a
  list for the human. That is right.

## 5. Specialist role

Ask whether the project needs a view no role of the plugin covers: someone who
checks against the domain concept (controller, product owner, care planning, game master).
The module `finance` brings four ready-made specialist views (`fpa-analyst`, `finops-engineer`,
`financial-analyst`, `investment-researcher`); check first whether one of them is enough. A
specialist role of its own stays necessary when checking against a particular document of the project.
If yes, create `.claude/agents/<name>.md` after `templates/specialist-role.md`. The role names
the documents it checks against, with path.

## 6. Further automatic checks

Write access, locked paths and the check before commit are covered by the plugin. Go
through the other rules of the `CLAUDE.md`: what can be checked as a test, check script or CI step
is kept more reliably there than with a role. Propose that per rule.
For a hook of your own in `.claude/settings.json` read Claude Code's current hook documentation
and test it once with a deliberately faulty change.

**The plugin's checks in CI.** Offer to copy `templates/workflow-check.yml` to
`.github/workflows/`. Then at every pull request the machine checks what
otherwise only stands as an instruction in the skill: weakened checks and closing
keywords (`weaknesses.py`) and the reconciliation of the handoff (`reconcile.py`). Pin the
plugin's commit in `PLUGIN_REF` and create the label `weakening-justified`
in the repository; only the human sets it. If the project does not have GitHub, name the
two commands for its CI.

**Security in CI.** Check whether `.github/dependabot.yml` and a scan for secrets
(gitleaks or comparable) exist. If something is missing, offer:

- `templates/dependabot.yml` to `.github/dependabot.yml`, only with the ecosystems whose
  files exist in the project (check lock files and `.github/workflows/`), add subfolders
  with a lock file of their own under `directories`. Ask the human to switch on "Dependabot security updates" in the
  repository's settings.
- `templates/security.yml` to `.github/workflows/security.yml` (gitleaks over the whole
  history, fixed version with checksum). If the first run reports findings, show them to the
  human: a real secret is invalidated at the provider, not just deleted.

## 7. Graph and traceability

Load the skill `workflow:graph`.

- **Traceability:** If the project carries IDs in the backlog, generate `docs/traceability.md`
  once and show the gaps. Propose adding the command to the check script or
  CI.
- **Code and knowledge graph:** Recommend a tool or none after the table in the skill.
  Set it up only after confirmation and enter command and output folder in the section
  "Team".

## 8. Plugin for all sessions of the project

So that the plugin is also available in sessions that do not run on one's own
machine, the project can enter marketplace and plugin in `.claude/settings.json`
(`extraKnownMarketplaces`, `enabledPlugins`). Check the exact form in the current
documentation and test it in a fresh session. If it does not work in an environment,
copy the needed roles to the project's `.claude/agents/`.

The plugin `workflow` is off after installation and is switched on per project; `daily`
is always on and comes along as a dependency. The usual form, with the sub-plugins from
step 2:

```json
{
  "extraKnownMarketplaces": {
    "seb-nsu": { "source": { "source": "github", "repo": "seb-nsu/Claude-Workflow-Plugin" } }
  },
  "enabledPlugins": { "workflow@seb-nsu": true, "workflow-game@seb-nsu": true }
}
```

An entry in the project settings installs nothing: whoever works on the project
installs the plugins once themselves (`/plugin install workflow@seb-nsu`).

**Read permission for the plugin's files:** Skills and roles read companion files in the
plugin's folder (`reference/`, `role-reference/`, `evals/feedback.md`). It lies
outside the project; without permission Claude Code asks at every read, and in
sessions without a user interface reading is refused (trial run 2026-12-02). Propose to the
human to enter the rule `Read(~/.claude/plugins/**)` in `.claude/settings.json` under `permissions.allow`,
and enter it only with their consent.

## 9. Closing

After confirmation: commit the changes on a branch of their own, run the entry check once
more, open a pull request.
At the end name what the project still lacks for the individual phases (for example
"no backlog with acceptance criteria, `team-development` has no basis").

<!-- feedback:start (generated by tools/feedback.py, do not edit by hand) -->
## Feedback on this skill

If `setup-project` departs from what is written here: read `${CLAUDE_PLUGIN_ROOT}/evals/feedback.md`
and record it that way. Outside only with the human's consent.
<!-- feedback:end -->
