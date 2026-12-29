# Contributing

Thanks for contributing. The package is written in English; issues and pull requests may
also be in German (Beiträge auf Deutsch sind willkommen).

## Report bugs and suggest ideas

- **Bug:** issue with the template "Bug". Important are the version (`/plugin` shows it),
  the command or skill, what happened and what you expected.
- **Idea:** issue with the template "Idea". Say which problem it solves and for whom.
- **Security vulnerability:** not as an issue, but via "Report a vulnerability" in the tab
  "Security" of the repository.

## Contribute changes

1. Fork, own branch, small changes with one purpose.
2. Check before the pull request (Python 3, Node.js, Git):

   ```
   python3 tools/team_overview.py --check
   python3 tools/ports.py
   python3 -m unittest discover -s tools -p "test_*.py"
   python3 -m unittest discover -s plugins/daily/tests -p "test_*.py"
   ```

3. In the pull request say what changes, why, and how you checked it.

## Rules of the package

The full rules are in [`CLAUDE.md`](CLAUDE.md). The most important ones:

- **No scope gets lost.** Move text instead of deleting it. Whoever rewords a line of a skill,
  a role or the README enters the pair in `tools/scope/replaced.json`;
  `python3 tools/scope.py` checks that.
- **Do not change roles by hand.** They are generated with `tools/role_import.py`,
  `skills/who/TEAM.md` with `tools/team_overview.py`.
- **Keep shared parts the same.** `reconcile.py`, `rtk.mjs`, `commit-check.mjs`,
  `once.mjs` and `adapter.mjs` are in Daily and Workflow; a change belongs in both. The skills
  `resume`, `handoff`, `small-change` and `debugging`, on the other hand, are deliberately
  different versions.
- **Hooks** only with Node's standard library. On an error of their own they let the call through;
  the guard rules for roles refuse.
- **Outside ideas:** record origin and licence under `sources/`, own text.
- **Spuernase** under `plugins/spuernase/source/` is a copy; changes belong in the
  Spuernase project and come in with `tools/fetch_spuernase.py`.

## Versions

All plugins carry the same version. A release sets it with
`python3 tools/version.py <x.y.z>`: patch for bug fixes, minor for new things, major
when the handoff format, `.claude/workflow.json` or a command changes so that
existing projects have to be adapted.

If a shipped file changes, the version must rise in the same pull request, with a section in
[`CHANGELOG.md`](CHANGELOG.md). `python3 tools/version.py --check --base origin/main` and the CI check that.
