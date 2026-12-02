---
name: team-backlog
description: Turns a concept or specification into a backlog with checkable acceptance criteria, work packages, architecture decisions and kickoff briefs for the implementation. Use when a concept is settled and the implementation is to be planned, or when an existing backlog is to be cut and checked.
---

# Team backlog

Load the skill `workflow:blueprint` first. It applies completely.

**First the entry check** from the blueprint with `--phase backlog`. If there are errors,
the team does not start.

**Result:** backlog, work packages, ADRs and one kickoff brief per work package.
**Write access:** The roles write only notes. Backlog, work packages, ADRs and
kickoff briefs are written by the team lead. Nobody changes the code in this phase.

## 1. Frame

**Two questions before anything else** (rules 1 and 2 in the blueprint):

- Is there already a release that no human except the developer has used? Then
  `/workflow:team-pilot` comes first. Plan no further release before the pilot
  is evaluated; its findings (`F-`) are input for this backlog.
- How much can the human accept themselves in one week? That is the upper limit for the
  next release. Ask about it if it is not settled.

Read the concept or specification, the open questions and, if present, the existing
backlog. Establish which format the project keeps, and stick to it. If there is none
yet, use `docs/backlog.csv` with these columns:

```
id;release;epic;story;acceptance_criteria;effort;prio;status;concept
```

- `id`: stable and telling enough for commits and test names (`R1-03`, `E07-02`).
- `acceptance_criteria`: checkable one by one, separated by semicolon or line break; those that
  cannot be checked automatically carry the addition "(manual)". A story with logic gets
  the good case, at least one error case and, where there is one, an edge case (empty, null,
  last element, rounding, time zone). A criterion describes what one observes, not
  how it is built.
- `concept`: number of the concept section the story comes from.
- `status`: `open`, `in progress`, `done`.

Write the shared brief to
`docs/backlog/<YYYY-MM-DD>/notes/00-shared-brief.md`.

## 2. First cut (team lead)

Write a first draft of the backlog from the concept: per concept section the
stories, per story the criteria. The roles check and extend this draft; they
write no backlog of their own.

## 3. Roles

| Role | Checks in the draft | When |
| --- | --- | --- |
| `product-manager` | Does every story serve a goal? Is something from the concept missing? Is something too much? | always |
| `software-architect` | Cut along real module boundaries, dependencies, needed ADRs | always |
| `test-author` | Is every criterion checkable? Test idea per criterion, golden cases, what stays manual | always |
| `sprint-prioritizer` | Order, effort, cut into releases, what can run in parallel | from about twenty stories |
| `appsec-engineer` | Missing stories on permissions, inputs, secrets, logging | with sign-in, tenants, interfaces |
| `privacy-engineer` | Missing stories on access requests, deletion, retention | with personal data |
| `project-manager-senior` | Scope: what is not in the concept or specification? What is luxury? Does the release fit into one week of acceptance? | always |
| `master-plan-architect` | Weak points in the plan, assumptions about what exists | when rebuilding an existing project |
| The project's specialist role | completeness in substance | as soon as there is one |
| `reality-checker` | checks the finished backlog | always, last |

The `test-author` writes no tests yet in this phase, only the test idea per criterion in
its note.

**Evidence in this phase:** every story points to a concept section. Every criterion
has a test idea or the addition "(manual)". Every effort estimate names its basis.

**Notes format per role:** table `ID | Story or spot | Finding | Proposal`, then
"Missing stories" and "Open questions to the human".

## 4. Merge

- Work in findings, remove duplicates, add missing stories.
- Cut **work packages** (`docs/work-packages.md` or the project's place): per
  package the stories, affected modules, "Done when …", dependencies. Two packages that
  are to run in parallel do not change the same files.
- **ADRs** for every decision the `software-architect` names: context, decision,
  alternatives, consequences.
- **Check coverage:** table concept section × stories. A section without a story is
  either a gap or explicitly not part of the scope.
- **Affected modules:** If the project keeps a code graph (skill `workflow:graph`),
  query it per work package for what hangs on the affected modules, and take it into the
  package. That way packages do not overlap unnoticed.
- **Cut the first release small:** It holds the "smallest sensible first
  step" from discovery and ends with the pilot. Later releases are drafts until
  the pilot is evaluated, and are marked that way.
- **Record the scope:** Write the scope per release as a baseline to
  `<notes_dir>/scope.md`: date, release, number and IDs of the stories, who approved the
  scope. If the file already exists, do not change the baseline, but append
  every addition, split or removal as a dated line with reason and approver:
  `- <YYYY-MM-DD> <release>: <added | split | removed> <IDs> – reason: <…> – approved: <name or role of the human>`.
  A line without an approver is not a valid change. That way it stays visible when a
  release grows (rule 2 in `reference/release-rules.md` of the blueprint). Splitting happens only on the human's decision
  (blueprint, "Split instead of half done" in `reference/closing-and-splitting.md`).
- **Record the release goal:** Together with the scope the human approves a goal per release
  in one or two sentences: what is different for users afterwards. It stands above the
  baseline in `<notes_dir>/scope.md`. Every story says whether it serves the goal;
  stories that serve it come first in the order. A story that does not
  serve it needs a reason or belongs in a later release.
- **Automatic check:** If the project has a tool for checking the backlog (for
  example `backlog-check`), run it and fix the findings before the reality checker
  starts.
  The package brings Backlog-Check along: `python3 ${CLAUDE_PLUGIN_ROOT}/plugins/backlog-check/scripts/check_backlog.py
  <backlog> --format markdown --suggest` (Python 3.11; the format of `docs/backlog.csv` is
  recognised). Errors are fixed, warnings fixed or left standing with a reason; the
  output goes as evidence to the `reality-checker`. Without Python 3.11 the check is listed as
  "not checked".

## 5. Kickoff briefs

Write a kickoff brief per work package or release after
`templates/kickoff-brief.md` into the file the project keeps for it (for example
`docs/BRIEFS.md`). A kickoff brief must be executable in a fresh session without
asking back.

## 6. Reality check and handoff

`workflow:reality-checker` checks: stories without a concept reference, criteria without a way to check,
counts, packages with overlapping files, efforts without a basis, concept sections
without a story.

Handoff to `/workflow:team-development`: backlog, work packages, ADRs, kickoff briefs.

<!-- feedback:start (generated by tools/feedback.py, do not edit by hand) -->
## Feedback on this skill

If `team-backlog` departs from what is written here: read `${CLAUDE_PLUGIN_ROOT}/evals/feedback.md`
and record it that way. Outside only with the human's consent.
<!-- feedback:end -->
