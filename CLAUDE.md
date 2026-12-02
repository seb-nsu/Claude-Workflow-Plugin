# Workflow plugin

Claude Code plugin that organises work in teams of roles: from the idea through backlog,
development and acceptance to the review. Roles run as subagents with their own view and
fixed write access; hooks enforce the rules. The repository is also the
marketplace for the whole package: `daily` (lean counterpart for every session, on by default),
`workflow` (depends on `daily`, off by default), `spuernase`, `backlog-check`, `accessibility`
and the sub-plugins.

## Commands

- Check: `python3 tools/team_overview.py --check && python3 -m unittest discover -s tools -p "test_*.py" && python3 -m unittest discover -s plugins/daily/tests -p "test_*.py"`
- Update Spuernase: `python3 tools/fetch_spuernase.py <path-to-clone>`
- Update Backlog Check or Accessibility: `python3 tools/fetch_tool.py backlog-check|accessibility <path-to-clone>`
- Release: `python3 tools/version.py <x.y.z>` (all manifests the same); without a new version nothing arrives
- Regenerate icons: `python3 tools/icons.py` (Pillow)
- Feedback block in all skills: `python3 tools/feedback.py` (renew with `--write`)
- Trial run: `evals/trial-run.md`

## Structure

- `skills/<name>/SKILL.md`: skills; `skills/blueprint/`: shared rules, catalog of tiers
- `agents/`: core roles; `plugins/workflow-*/agents/`: roles for game and modules as sub-plugins
  (`workflow-dormant` as reserve). All 57 generated from agency-agents with `tools/role_import.py`
- `plugins/daily/`: Daily plugin with its own tests under `plugins/daily/tests/`
- `plugins/spuernase/`: Spuernase as a plugin; `source/` is a copy (do not change by hand) that
  the Workflow plugin's `.mcp.json` also starts
- `plugins/backlog-check/`, `plugins/accessibility/`: own check tools as plugins; `source/` is
  a copy (do not change by hand) that `team-backlog`, `team-acceptance` and `accessibility-auditor` also use
- `role-reference/`: moved-out parts of the role texts (generated) and companion files `<role>-<topic>.md` (by hand)
- `hooks/`: write access, commands, pull request rules, rtk (Node, standard library only)
- `skills/who/TEAM.md`: generated from the roles' header lines
- `sources/`: origin and licences; `docs/backlog.csv`: backlog WP-xx
- `docs/handbook.md`: details for humans; the README stays the entry point; `CONTRIBUTING.md` for contributors
- `tools/scope/`: frozen scope (names, line hashes, `replaced.json`, `translated.json`), checked by `tools/scope.py`
- German copies: `README.de.md`, `docs/handbook.de.md`, `evals/triggers.de.json`, `plugins/daily/README.de.md`,
  `plugins/daily/templates/global-CLAUDE.de.md`; German 1.x names in `hooks/legacy-de.json`

## Rules

- Do not change roles under `agents/` and `TEAM.md` by hand, regenerate them instead.
- No scope gets lost: move text instead of deleting it; rewordings in
  `tools/scope/replaced.json`, new things recorded with `python3 tools/scope.py --write`.
- Every role is a subagent and loads its whole text: keep role texts short.
- Hooks fail open on an error of their own, the guard rules for roles fail closed.
- New idea from someone else's repo: record origin and licence under `sources/`, own text.
- Change the handoff format only together with the Daily plugin (`tools/test_shared_parts.py` checks it).
- The same in Daily and Workflow: `reconcile.py`, `rtk.mjs`, `commit-check.mjs`, `once.mjs`, `legacy.mjs`,
  `legacy-de.json`. The skills `resume`, `handoff`, `small-change`, `debugging` are deliberately different versions.
- English is the primary language. German copies (`*.de.md`) follow the English text; one session
  never loads both languages. Keep reading German 1.x names (config keys, folders, handoff lines).
- Published: no names, private repositories, paths or addresses in content. Reworded
  personal lines are in `replaced.json` only as `old_short`.
