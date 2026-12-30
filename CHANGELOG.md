# Changelog

What reaches the users with a new version. All plugins of the package carry the same version;
patch for bug fixes, minor for new things, major when existing projects have to be adapted
(details: [`CONTRIBUTING.md`](CONTRIBUTING.md)).

## 2.5.0

### New

- **Spuernase 0.6.1** (before 0.5.0): hits that only share a common word with the question move down, copies of the
  same story are folded into the best hit; their links are in the field `duplicates`. Whoever reads the JSON output
  in a script should look there too.
- Word, Excel, PowerPoint and EPUB files can be read as text with the extra `office`.
- Pages are prepared in a separate process without network and with a time limit (30 seconds, PDF 300), so a broken
  or hostile page can no longer block the research. Change it with `SPUERNASE_PREPARE_TIMEOUT`.

## 2.4.0

### New

- **Backlog Check** has two more rules: BC-19 (note) when the criteria only describe the good case, with no
  error, empty input or limit, and BC-20 (warning) for an open question in a description or criterion. A run with
  `--fail-on warning` can therefore report stories that passed before; switch a rule off in the configuration.
- **Accessibility supertest** also checks link texts, movement, subtitles, PDFs and text at 200 % zoom. It closes
  cookie banners, can sign in with a script of the project, turns findings into stories with acceptance criteria
  (files only) and re-checks a single story with `npm run retest`. A supertest that is already set up in a
  project stays as it is; whoever wants the new state copies `source/` again and keeps the own pages and baseline.

## 2.3.0

### New

- **Daily reports new places that get around a check** before a commit: `noqa`, `type: ignore`,
  `eslint-disable`, `ts-ignore`, skipped or deleted tests, a lowered coverage threshold. It stops nothing;
  Claude has to name a reason for each place. Turn off with `"bypass_hint": false`.
- **Template for the global CLAUDE.md:** pull request texts begin with what the human has to do or decide,
  at most five points. Whoever already copied the template adds the line by hand.

## 2.2.1

- **Windows:** The hooks for commands now also apply to the tool PowerShell, with which Claude Code runs
  commands there. Until now they only listened to Bash, so the check command before the commit, the guard
  of the check rules, the hint at repeated errors and, in Workflow, the rules for roles and pull requests did
  not apply. rtk stays with Bash: it rewrites Bash syntax and judges by the allow rules for Bash.

## 2.2.0

### New

- **Daily stops changes to existing check rules** of ESLint, Ruff and mypy, so that a red run does not
  turn green because the rule disappears. Turn off with `"check_rules_guard": false`; only the human does that.
- **Daily suggests `daily:debugging`** once when the same error comes for the third time, without a
  model call. Turn off with `"repeated_error_hint": false`.
- **Setup check:** `plugins/daily/scripts/check_setup.py` shows whether hooks, plugins and required
  keys (`required_keys`) are in place, and repairs only after a question.
- `small-change` is only done once the check command has run in the same answer.

## 2.1.0

### New

- **Codex and Cursor:** The plugins, hooks and roles also work there, from the same sources as for
  Claude Code. `python3 tools/ports.py install codex|cursor` sets them up (README, "In other agent
  programs"). Not yet tried in a real Codex or Cursor session.
- **`retro` searches four causes separately:** file hard to find, missing automatic check, missing
  rule, superfluous rule. If a machine can recognise a mistake, the proposal is a check and not a rule.

### For contributors

- The CI fails if a shipped file changes without a higher version and a section in this file
  (`tools/version.py --check`).
- The trigger probe shows its cost beforehand, limits every session, asks near misses and can be
  started by hand in GitHub Actions.
- Security scan of skills, hooks and MCP with SkillSpector, prepared; it runs only after approval.

## 2.0.0 (2026-12-02)

- English is the primary language, German optional with `"language": "de"`. Skills, roles,
  sub-plugins, config keys and folders have English names; the German names of 1.x are still read.

## 1.0.0 (2026-12-02)

- First public version: Daily, Workflow, Spuernase, Backlog Check, Accessibility and the sub-plugins
  as one package.
- Still under 1.0.0 added on the same day: module ops, further developer roles, routes for refactoring
  and performance, second opinion in the acceptance, `finish-pr` and `session-audit`.
