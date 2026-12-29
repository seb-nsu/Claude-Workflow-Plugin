# Daily plugin

Lean plugin for Claude Code that can run along in every session. Its fixed cost is about
250 tokens per session (three skill descriptions and the review role; `small-change` loads
only when called), and in return it saves long transcripts, trial and error and long command output.

For team runs with roles, the same package has the [Workflow plugin](../../README.md). It depends
on Daily: whoever enables it in a project has both on. Both read the same
`.claude/workflow.json`; the shared hooks (rtk, check command before a commit) still run
only once per command.

## Contents

| Part | Kind | When | What it does |
| --- | --- | --- | --- |
| `/daily:resume` | skill | start of a session | reconciles the last handoff with the repository and names the next step |
| `/daily:handoff` | skill | end of a session, before `/clear` | writes a one-page handoff to `docs/handoff/` |
| `/daily:small-change` | skill, by hand only | small correction up to about 50 lines | test first, check command, optionally a fresh check by `daily:checker` |
| `daily:debugging` | skill, also automatic | bug with an unclear cause | first a loop that shows the bug, then check hypotheses one by one, then fix with a test |
| `daily:checker` | role | from `small-change` | reads case, test, diff and callers; changes nothing |
| `claude-md.mjs` | hook at start | every session | reports a missing, misspelled (`Claude.md`) or very long CLAUDE.md (over 10,000 characters); otherwise silent |
| `pre-commit.mjs` | hook before Bash and PowerShell | `git commit` | runs `pre_commit` and prevents the commit if it is red |
| `check-rules.mjs` | hook before Edit, Write, Bash and PowerShell | change to check rules | stops changes to existing rules of ESLint, Ruff and mypy; creating new ones stays allowed |
| `bypassed-checks.mjs` | hook before Bash and PowerShell | `git commit` | reports new places that get around a check (`noqa`, `ts-ignore`, skipped or deleted tests, lowered coverage threshold); stops nothing, Claude names a reason for each |
| `repeated-error.mjs` | hook after Bash and PowerShell | failed command | suggests `daily:debugging` once when the same error comes for the third time, without a model call |
| `rtk.mjs` | hook before Bash | every command | rewrites commands via [rtk](https://github.com/rtk-ai/rtk); without rtk nothing happens |

## Installation

```
/plugin marketplace add seb-nsu/Claude-Workflow-Plugin
/plugin install daily@seb-nsu
```

Daily is then on in every session.

For one project only instead of globally: in the project's `.claude/settings.json`

```json
{ "enabledPlugins": { "daily@seb-nsu": true } }
```

Requirements: Node.js (for the hooks) and Python 3 (for `resume`).

### Check the setup

In the project's folder, with the path to a clone of this repository:

```
python3 <clone>/plugins/daily/scripts/check_setup.py
```

Shows whether the hooks are wired, whether the plugins match the catalogue and whether the required
keys are there (only whether, never the value). It changes nothing. With `--repair` the script offers
updates and asks before each one.

### rtk (optional, recommended)

1. Install: `winget install rtk-ai.rtk` (Windows) or `brew install rtk`.
2. Do **not** run `rtk init -g`. That creates a second hook; commands would be
   rewritten twice. If you already did, remove the rtk entry under `hooks`
   in `~/.claude/settings.json`.
3. After a week, call `rtk gain`: it shows how much was actually saved.

The hook only applies to Bash, not to PowerShell: rtk rewrites Bash syntax and judges by your allow rules for Bash.

This plugin's hook needs neither Bash nor `jq` and leaves the check command unshortened.
A rewritten command is only allowed if your own allow rules allow it anyway;
otherwise Claude Code asks as usual.

### Global ground rules

Copy `templates/global-CLAUDE.md` (German: `global-CLAUDE.de.md`) to `~/.claude/CLAUDE.md` and adapt it. It is loaded in
every session and costs about 300 tokens.

In Codex and Cursor: Daily is in both catalogues of the package (`.agents/plugins/marketplace.json`,
`.cursor-plugin/marketplace.json`). Its skills and the check command before the commit work there; the
hook runs through `hooks/adapter.mjs`. The guard of the check rules only covers files of their own there (`ruff.toml`),
not parts of a mixed file (`pyproject.toml`). Not carried over: rtk, the hint about repeated errors, and in Cursor the hint for `CLAUDE.md`.
Details in the README of the package, "In other agent programs".

## Settings

All in the project's `.claude/workflow.json`, all optional (template: `templates/workflow.json`):

| Key | Meaning | Without a setting |
| --- | --- | --- |
| `check_command` | the project's check command; `resume` and `small-change` run it, rtk does not shorten it | command from the CLAUDE.md |
| `pre_commit` | runs before every `git commit`; red prevents the commit; rtk does not shorten it | no check |
| `pre_commit_seconds` | time limit for `pre_commit` | 600 |
| `notes_dir` | folder for `handoff/` | `docs` |
| `rtk` | `false` turns the rtk hook off in the project | on if rtk is installed |
| `claude_md_hint` | `false` turns the hint at start off | on |
| `check_rules_guard` | `false` turns the guard of the check rules off; only the human sets it | on |
| `repeated_error_hint` | `false` turns the hint at the third same error off | on |
| `bypass_hint` | `false` turns the report of bypassed checks before the commit off | on |
| `required_keys` | list of environment variables the project needs, for example `["MY_API_KEY"]`; only names, never values; read by `check_setup.py` | none |
| `checker` | `always` or `never`: whether `small-change` starts the fresh check | ask |

The template sets `checker` to `always`; whoever prefers to be asked deletes the line.

### Guard of the check rules

Every change to an existing `eslint.config.*`, `.eslintrc*`, `.eslintignore`, `ruff.toml` and
`mypy.ini` is stopped. In `pyproject.toml`, `setup.cfg` and `package.json` only the part for these
tools is locked. In the shell the hook recognises the usual routes (`>`, `tee`, `sed -i`, `perl -i`,
`cp`, `mv`, `rm`, `truncate`; in PowerShell `Set-Content`, `Out-File`, `Remove-Item` and the like) to the files of their own, not to mixed files and not a script that
writes the file. If Claude tries to turn the guard off with a write tool, that is stopped too.

Together with the Workflow plugin: it locks `setup.cfg` for its roles itself, there the hook holds back.

### Report of bypassed checks

Before a `git commit` the hook searches the lines the commit adds or removes:

| Kind | Recognised |
| --- | --- |
| check silenced | `noqa`, `type: ignore`, `pyright: ignore`, `eslint-disable`, `@ts-ignore`, `@ts-expect-error`, `@ts-nocheck`, `pragma: no cover`, `istanbul ignore`, `c8 ignore` |
| test skipped | `skip`, `skipif`, `xfail`, `skipTest`, `it.skip`, `test.todo`, `xit`, `t.Skip`, `#[ignore]`, `@Disabled`; also `.only`, which skips all the others |
| test deleted | a test is gone from the file, or the whole test file |
| coverage threshold lowered or removed | `fail_under`, `--cov-fail-under`, thresholds of Jest, Vitest, nyc and c8, `target` in `codecov.yml` |

The commit goes through. Claude gets file, line and kind and has to name a reason for each place;
you see one line with the number and the first place. Only new places count: moved lines, a changed
line that keeps its marker, renamed tests and merges are not reported.

Measured on Linux, for each `git commit`: about 0.1 to 0.2 seconds for a small change, 0.3 to 0.6
seconds for 50,000 changed lines. Every other command costs less than 0.05 seconds, almost all of it the start of Node.

Limits: patterns, no parser, so false hits and gaps are possible. The hook runs before the command: it takes
`git add`, `git rm` and `git commit -a` in the same command into account, but not files that another
part of the same command changes (`rm`, a formatter). Weakened assertions are not recognised.

### Short check output

The check command runs unshortened through rtk so that no error gets lost. Its whole output
therefore lands in the context, on every run. So choose a short form that shows errors completely
and only counts passed tests, for example:

| Tool | short | instead of |
| --- | --- | --- |
| pytest | `python3 -m pytest -q` | `pytest -v` |
| unittest | `python3 -m unittest` | with `-v` |
| npm | `npm test --silent` | `npm test` |

Depending on the tool, warnings from passed tests are then missing; errors and the summary stay complete.

## Development

```
python3 -m unittest discover -s tests -p "test_*.py"
```

In the package from the root folder: `python3 -m unittest discover -s plugins/daily/tests -p "test_*.py"`.
`tools/test_shared_parts.py` at the root checks that `reconcile.py`, `rtk.mjs`,
`commit-check.mjs`, `once.mjs` and `adapter.mjs` are the same in Daily and Workflow.

Origin: `resume`, `handoff`, `small-change`, `reconcile.py` and `pre-commit.mjs`
come from the Workflow plugin and are shortened. `debugging` follows the ideas of
diagnosing-bugs (Matt Pocock) and systematic-debugging (superpowers, Jesse Vincent), both
MIT, own text; licences under `sources/`. The ideas for `check-rules.mjs`, `repeated-error.mjs`, `bypassed-checks.mjs` and
`check_setup.py` are listed with commit and licence in `sources/other-sources.md` of the package. The rtk hook uses the protocol of
`rtk rewrite`, no code from rtk.

German names of version 1.x (`/daily:weiter`, `pruefbefehl`, `docs/uebergabe/`) are still read. German: [README.de.md](README.de.md).
