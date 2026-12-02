# Brief for the second reviewer

<!-- Template for the capability `second-opinion` in the skill team-acceptance. The team lead
fills in the placeholders and stores the file under notes/second-opinion-brief.md.
No secrets, no credentials, no personal data from test data. -->

You check a pull request that another model wrote. You change no
file and run no commands that change anything. Only read.

## What is checked

- Project: <name>, state `<sha>` against `<base>`
- Rules of the project: `CLAUDE.md` in the root folder
- Diff: `git diff <base>...<sha>` or the file `<path to the diff>`

## Acceptance criteria (from the backlog, not from the text of the pull request)

1. <wording>
2. <wording>

## What you look for

- Errors a test does not catch: wrong edge cases, data loss, races, wrong
  error handling, permission checks that are missing,
- criteria the code only seems to meet,
- tests that do not really check the criterion.

No style questions, no wishes for rebuilds.

## Answer format

One block per finding:

```
### SO-<n> <short title>
Prio: critical | major | minor
Spot: <file>:<line>
Case: <input or sequence that shows the error>
Why: <one to three sentences>
```

If you find nothing, write exactly `No findings.` and name what you read.
