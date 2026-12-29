# Daily plugin

Lean Claude Code plugin for every session: skills `resume`, `handoff`,
`small-change`, `debugging`, one review role and six hooks. Counterpart to the
Workflow plugin (teams and roles) in the same package, which is only enabled for team runs and
depends on Daily.

## Commands

- Check: `python3 -m unittest discover -s tests -p "test_*.py"`
- Hooks only: `python3 -m unittest tests.test_hooks`

## Structure

- `.claude-plugin/`: manifest; the marketplace is at the root of the package
- `skills/<name>/SKILL.md`: skills; `resume/scripts/reconcile.py` is the same as in the Workflow plugin
- `agents/checker.md`: the only role, read-only
- `hooks/`: `claude-md.mjs` (SessionStart), `pre-commit.mjs` and `rtk.mjs` (PreToolUse Bash),
  `bypassed-checks.mjs` (PreToolUse Bash; reports only, stops nothing), `bash.mjs` (reads Bash commands),
  `check-rules.mjs` (PreToolUse Write, Edit, Bash; `powershell.mjs` reads PowerShell commands), `repeated-error.mjs`
  (PostToolUseFailure Bash), shared helpers in `common.mjs`;
  `rtk.mjs`, `commit-check.mjs`, `once.mjs`, `legacy.mjs` and `legacy-de.json` are the same as in the Workflow plugin
- `scripts/check_setup.py`: checks the setup on a machine; called by the human, not a skill
- `templates/`: global CLAUDE.md (English, German copy `.de.md`) and `.claude/workflow.json` to copy
- `tests/`: Python standard library, hooks are called with Node
- `sources/`: licences of the models for `debugging`

## Rules

- Keep fixed costs small: every skill description is loaded in every session.
  Descriptions under 500 characters (a test checks that), no further roles without a reason.
- Hooks only with the Node standard library; on their own error let the call through (fail open).
- Hooks for commands belong to the matcher `Bash|PowerShell` (Windows), only `rtk.mjs` to `Bash` alone.
- Configuration only via `.claude/workflow.json`, the same file as in the Workflow plugin.
  Describe new keys in the README under "Settings".
- Do not change the handoff format without updating `reconcile.py` and the Workflow plugin too.
- `reconcile.py`, `rtk.mjs`, `commit-check.mjs`, `once.mjs`, legacy files: change them the same in both plugins
  (`tools/test_shared_parts.py`). The skills are deliberately different versions, do not align them.
- Texts in English (German copies as `.de.md`), skill names in ASCII; German 1.x names stay readable.
