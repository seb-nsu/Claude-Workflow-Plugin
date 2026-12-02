---
name: resume
description: Picks up the work in a fresh session: reconciles the last handoff with the repository and names the next step. At the start of a session or on "continue", "where were we", "carry on there".
---

# Resume

A new session knows nothing of the last one. This skill makes the connection and
checks along the way whether the handoff is still correct.

**Result:** a short report in the conversation (state, differences, next step) and,
if something has changed, a corrected handoff. This skill changes nothing in the
code.

## 1. Reconcile

Run in the project's root directory:

```
python3 ${CLAUDE_PLUGIN_ROOT}/skills/resume/scripts/reconcile.py
```

The script reads the newest handoff (`<notes_dir>/handoff/CURRENT.md`, without a setting
`docs`) and compares it with branch, commit and working tree. It changes nothing.

- **No handoff found:** Determine the state yourself: last five commits,
  open branches, uncommitted changes. Offer to create a first handoff
  with `daily:handoff`.
- **No differences:** continue with step 3.
- **Differences:** step 2.

## 2. Clear up differences

The handoff is a claim from yesterday. In every contradiction, the repository wins.

| Difference | What to do |
| --- | --- |
| Commits since the handoff | Read commit messages and changed files. The handoff's evidence no longer applies to these files. |
| Different branch | Ask which branch to work on. Do not switch yourself if there are uncommitted changes. |
| Uncommitted changes | Show them to the human. The human decides whether to commit or discard. |
| Named paths missing | Check whether renamed or deleted, and record it. |
| Commit unknown | Assume nothing. Ask whether this is the right clone. |

If something was added since the handoff, run the project's check command (`check_command` in
`.claude/workflow.json`, otherwise the command from the CLAUDE.md). Its result applies to the
current state.

The human's decisions from the last session stay valid, even if files
have changed. Only the human can withdraw them.

## 3. Report and next step

Name briefly: state (branch, commit), differences and how they are cleared up, what is open,
the next step from the handoff.

Do not start the next step on your own; have it confirmed. If there were
differences, write a corrected handoff with `daily:handoff` before the work
continues. The old one stays where it is.
