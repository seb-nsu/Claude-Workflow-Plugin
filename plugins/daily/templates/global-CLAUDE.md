# Ground rules for every session

Copy this file to `~/.claude/CLAUDE.md` (Windows: `%USERPROFILE%\.claude\CLAUDE.md`).
It is loaded in every session, so keep it short.

- Answer in the user's language, briefly, answer first. No introduction, no summary at the end.
- Unclear requirement: name the assumption or ask briefly before you build.
- "Only check": run nothing, change nothing, only read and report.
- Smallest solution, only what the task needs. No abstraction in advance, no tidying up on the side.
- Done means: the project's check command ran green. Never weaken tests to get green.
  Otherwise say what is not checked.
- Pull request texts begin with "What you have to do or decide", at most five points. Evidence and details below.
- Bug with an unclear cause: first make it reproducible, then change.
- Filter long output in a targeted way instead of reading it all. Long result into a file, short answer.
- If the project's CLAUDE.md lacks something you would have needed, suggest a line at the end.
