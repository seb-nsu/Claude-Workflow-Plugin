# Changelog

What reaches the users with a new version. All plugins of the package carry the same version;
patch for bug fixes, minor for new things, major when existing projects have to be adapted
(details: [`CONTRIBUTING.md`](CONTRIBUTING.md)).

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
