---
name: handoff
description: At the end of a session, writes a short handoff (state, paths, evidence, open items, next step) for a fresh session. Before closing, before /clear or on "handoff", "record the state", "continue tomorrow".
---

# Handoff

A handoff is the memory between two sessions. It describes what is, not
what was planned. A fresh session with `daily:resume` then needs only this page
instead of the whole transcript.

**Result:** `<notes_dir>/handoff/<YYYY-MM-DD>-<short-name>.md` and
`<notes_dir>/handoff/CURRENT.md`, which points to it. `notes_dir` is set in
`.claude/workflow.json`; without a setting, `docs` applies. This skill changes no other files.

## 1. Collect the state

From the repository, not from the conversation:

- Branch and commit (`git rev-parse --abbrev-ref HEAD`, `git rev-parse --short HEAD`).
- Changed paths since the last handoff or since branching off the main branch.
- Uncommitted changes (`git status --porcelain`, without the handoff folder). If there are
  any, ask whether they should be committed first. If they remain, the header line is
  `Working tree: unsaved`.
- Result of the check command for exactly this state. If it already ran in this session on exactly
  this state (no change afterwards), take over the result instead of checking again. If it did
  not run, it says "not run", not "green".

## 2. Write

The header lines have a fixed form because `resume` reads them (the Workflow plugin too):

```markdown
# Handoff <YYYY-MM-DD> – <what it was about>

- State: `<commit>` on `<branch>`
- Working tree: <clean | unsaved>
- Check command: `<command>` → <green | red | not run>
- Status: <in progress | done>

## Changed

- `<path>`: <what and why, half a sentence>

## Evidence

- <claim> → <test name or output>

## Decisions

- <decision>, made by <human>, because <reason>

## Open

- <item>, responsible: <human | next session>
- blocked: <reason>, needs: <what unblocks it>

## Next step

<One step, so precise that a fresh session carries it out without asking back.>
```

Rules:

- **Evidence applies only to the named state.** A test run from three commits ago does not count.
- **Invent nothing.** No tick without evidence, no decision the human did not
  make. What was not checked goes under "Open" as "not checked".
- **Short:** at most one page. Leave out empty sections, except "Next step".
- No secrets, no personal data.
- **New insight for the project** (check command, pitfall, convention) that belongs in the
  CLAUDE.md: suggest it as a line of its own under "Open", do not enter it yourself.

## 3. Set the pointer

Write `CURRENT.md` anew:

```markdown
# Current state

Newest handoff: [<YYYY-MM-DD>-<short-name>](<YYYY-MM-DD>-<short-name>.md)

For a fresh session: run `/daily:resume`.
```

## 4. Report

Name state, open items and the next step in two or three sentences. Ask whether the handoff
should be committed.
