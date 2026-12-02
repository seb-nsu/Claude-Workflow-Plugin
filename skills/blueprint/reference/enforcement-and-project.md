<!-- Companion file of the skill blueprint. The core is in ../SKILL.md and always applies. -->

# Blueprint: enforcement and project

## Graphs

If the project keeps a graph or traceability (skill `workflow:graph`), the
team lead brings both to the checked state before the start and names in the shared
brief where they are. Roles use the graph to find places. As evidence they name
the file with line, not the graph.

Everything referred to later carries an ID: sources `Q-`, assumptions `A-`, stories
and rules after the project's pattern, findings from the pilot `F-`. Traceability
connects them from discovery to the test.

## What is enforced technically

The plugin brings two hooks that run at every tool call:

- **Write access:** Every role has a field `write_access` in its front matter
  (`notes`, `tests`, `docs`, `code`). A write outside the area is
  refused, and the role is told the reason. Review roles therefore cannot change
  code, the implementer cannot change tests, nobody except the team lead the `CLAUDE.md`.
- **Locked paths:** What the project enters in `.claude/workflow.json` under `locked`
  (generated files) nobody can change by hand, not even the main session.
- **git:** Review roles, test author and docs updater cannot commit, reset
  or push. The implementer commits but does not push.
- **Check before commit:** If the project names a command under `pre_commit`, it runs before
  every `git commit`. If it fails, the commit does not happen.
- **Fixed locks for every role** (`hooks/guard.mjs`): no code from the network into an
  interpreter, no writing to settings, the project file, git hooks and
  shell startup files (not through the shell either), nothing set up permanently. Roles with
  `write_access: code` do not change test configuration. These locks fail closed.
- **Pull requests:** `gh pr create` and `gh api …/pulls` only run as a draft, with the
  text from a file and without closing keywords (`closes #12`). This also applies
  to the main session.

Other writes through the shell (redirects, `sed -i`) no hook stops beforehand.
They are caught by the **post-check** (`hooks/post-check.mjs`): when a role with
`write_access` starts, it records the state of `git status`, at the end it compares. If a
changed file lies outside the area, the role does not end yet, but undoes its own
change; what it did not change itself it names in the report. At the second
end the hook reports remaining files to the main session. Without git it checks nothing.
The check with `git status` after the run stays. If a call is refused, the role looks for
no way around it, but tells the team lead what it would have needed.

## What the project contributes

The project's `CLAUDE.md` has a section "Team" with:

- the role set (name of a set from this plugin or a list of its own),
- the definition of "evidence" for this project,
- the write areas per role,
- the check commands that must run before every result,
- its own specialist roles under `.claude/agents/`, if there are any,
- graph and traceability, if there are any, with the command to rebuild them.

What machines must read is also in `.claude/workflow.json`: check command,
check before commit, path of the backlog, differing write areas, locked paths.

If the section is missing, the team lead proposes values, has them confirmed and points
to `workflow:setup-project`.
