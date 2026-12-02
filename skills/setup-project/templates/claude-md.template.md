# CLAUDE.md – <project name>

<Two sentences: what the project is, for whom, with which technology.> Answers and
documentation in <language>.

## Read first

- `<docs/concept/…>`: target picture
- `<docs/backlog.csv>`: stories with acceptance criteria and status
- `<docs/adr/>`: architecture decisions
- `<docs/open-questions.md>`, `<docs/lessons-learned.md>`

## Commands

```bash
<install>
<all checks as in CI>
<fast check>
<start the application>
```

## Rules

Every rule is a statement that can be checked against a diff. "Work cleanly" is
not a rule; "schema changes only as a new migration under `migrations/`" is one.

1. **<short name>:** <checkable statement>.
2. **<short name>:** <checkable statement>.
3. **Generated files** (`<path>`) are never edited by hand, but regenerated with
   `<command>`.
4. **Tests:** <where they are, what they are called, fixed test data, coverage>.
5. **IDs:** Every story has an ID (`<R1-03>`). It appears in the commit, in the name or
   comment of the test and in the pull request.
6. **Unclear points:** do not decide silently. Make the smallest plausible assumption, mark it in the code
   with `# ASSUMPTION:`, enter it in `<docs/open-questions.md>`.

## Way of working

- Per work package a branch `<release/n-short-name>` and a pull request against `main`.
- The acceptance criteria are the checklist in the pull request. A criterion only counts as met with
  a green test; criteria marked "(manual)" stay open.
- Before the merge an independent team accepts the pull request
  (`/workflow:team-acceptance`).
- Commit messages: `<ID>: <what>`.

## Team

<from templates/team-section.md>
