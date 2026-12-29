---
name: small-change
description: Short route for a small, clearly bounded change (typo, bug with a clear case, small correction) with the test first, the check command and an optional check by a fresh review role. For changes up to about 50 lines in one place that touch nothing delicate.
disable-model-invocation: true
---

# Small change

The main session implements itself. This skill saves text and roles, not evidence.

## 1. Does the short route fit?

All points must apply, otherwise say so and stop here:

- at most about 50 changed lines in one place (one file or one module),
- a typo, a text correction or a bug with a clear case ("this input
  leads to this wrong result"); if the case is unclear, first `daily:debugging`,
- nothing about sign-in, permissions, money, migrations, public interfaces,
  secrets or the check configuration.

Name in one sentence why the short route fits, and the case.

## 2. Implement

1. **Bug with a case:** First write a test that reproduces the case, and show
   that it is red for the expected reason. For typos and pure text this is dropped.
2. Change the code. You do not change the new test while doing so.
3. Run the check command (`check_command` in `.claude/workflow.json`, otherwise from the
   CLAUDE.md), exactly as it is, without narrowing to single tests. If it stays
   red after two attempts, stop and ask.
4. If the diff grows beyond the limit from step 1, stop: this is no longer a small change.

## 3. Check (optional)

`checker` in `.claude/workflow.json` sets whether it runs: `always`, `never` or, without a setting,
ask. It costs one subagent. If it runs: start
`daily:checker` with case, test and diff. A critical or major finding is shown to the
human before committing.

## 4. Close

It is only done once the check command has run in this answer and its output shows it.
Commit with a message that names the case. Push and pull request only on instruction.
Report in two or three sentences: case, change, evidence (check command green, test name) and what
was not checked. If the session ends afterwards, write a handoff with `daily:handoff`.
