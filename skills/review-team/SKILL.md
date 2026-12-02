---
name: review-team
description: Checks a project state with a team of roles as subagents and delivers a report backed by evidence, with work packages. Use for state reviews at milestones and for concept reviews. The team only checks and changes nothing. Not for the acceptance of a single pull request before the merge: use team-acceptance for that.
---

# Review team

> **Unsafe without hooks:** The roles' write access is enforced by the plugin's hooks. If a program loads only the skills (for example through the open plugin format), they do not apply; then have the human check every change.

A team of roles checks the same state from different views. Every role writes
its own notes with evidence, one role cross-checks the evidence, the team lead merges,
the reality checker checks the finished report.

Load the skill `workflow:blueprint` first. It applies completely; here is only what a
review adds.

**First the entry check** from the blueprint with `--phase review`. If there are errors,
the team does not start.

## 1. Clarify the frame

Put together from the project's `CLAUDE.md` (section "Team") and the request:

- **Kind:** state review (full role set) or concept review. The acceptance of a pull
  request is the job of `workflow:team-acceptance`.
- **Subject and state:** branch and commit. A fixed state is checked, ideally in
  a checkout or worktree of its own.
- **Scope:** as a list (rooms, pages, modules, stories, chapters). The list is the
  basis of the coverage table.
- **Role set:** from the section "Team", otherwise a set from `role-sets/` in this
  skill folder, plus the roles of the modules from `.claude/workflow.json`. Always included are `evidence-collector` and `reality-checker`, in the
  state review also `workflow-optimizer`.
  If the set comes from `role-sets/`, the entry check runs with `--role-set <set>`;
  a missing section "Team" is then only a warning.
- **Earlier reviews:** paths of the reports, so that fixed findings are not reported
  again.

If something of this is missing and cannot be derived from the repo, ask once, bundled.
Name the number of roles when you do.

## 2. Folder and shared brief

Create `docs/review/<YYYY-MM-DD>/` with `notes/` and `evidence/`. Write
`notes/00-shared-brief.md` after `templates/shared-brief.md`. The brief
must be executable without asking back: exact commands, paths and tools of the project
belong in it.

## 3. Shared evidence first

If the project has a tool that makes the state visible to everyone (recordings of all
rooms or pages, test run with coverage, extract of the database, diff of the pull request),
run it once before the roles start and store the result under
`evidence/shared/`. Describe in the brief what lies there and under which
conditions it was made. That saves every role the same work and prevents
part of the scope from not being captured at all.

If the project keeps traceability or a graph (skill `workflow:graph`), generate
both anew for the state under check and put the traceability with the shared evidence.
Its gaps (stories without a test, stories marked done without a location) are
hints for the roles where to check more closely, not findings yet.

## 4. Start the specialist roles

Start one subagent per specialist role (`workflow:<role>` or the role from
`.claude/agents/` of the project), in parallel. Each gets the same short opening sentence:
Roles from sub-plugins are called `workflow-game:<role>`, `workflow-ai:<role>` and so on (see `who`).

> Read `docs/review/<date>/notes/00-shared-brief.md` completely and check the
> whole scope from your view. Write to `notes/<role>.md`, evidence to
> `evidence/<role>/`. At the end, fill in your row of the coverage table.

Wait until all are done. Read the notes. Clear up empty cells of the coverage table:
either brief the role again with the missing part or take over the gap as
"not checked".

## 5. Cross-check the evidence

Start `workflow:evidence-collector` with the brief to check every finding of all notes files against
evidence and source, to write the result per finding (`confirmed`, `partial`,
`unverifiable`, `wrong`) to `notes/evidence.md` and to capture missing evidence
itself.

## 6. Merge

Write `report.md` after `templates/report.md`:

- Remove duplicates, keep role IDs in brackets.
- Count every finding exactly once. Mark summary lines explicitly as "not counted".
- Word findings that are only `partial` confirmed that way too; drop `wrong`;
  `unverifiable` goes into the appendix "Not checked".
- Set a rule for the priority of similar cases and write it into the report.
- Every finding links its evidence (image, file with line, measured value as a stored file).
- All paths relative to the review folder.

## 7. Reality check

Start `workflow:reality-checker` with the brief to check `report.md` against notes, evidence,
sources and earlier reviews and to write to `notes/reality-check.md`:
overall verdict, table of findings (spot, problem, evidence, proposed correction), samples
with the result "correct", dead links.

Work in every finding or explain in the chapter "Reality check" of the report why
not. Then correct the count in the short summary.

## 8. Work packages

Write `work-packages.md`:

- Every finding is in exactly one package; a list at the end proves it.
- Per package: findings, what to do, affected files, "Done when …", effort.
- Cut packages so that two packages change the same files as rarely as possible. Where that
  does not work, name the order. Give waves that can run in parallel.
- Mark what needs a decision by the human as such.

## 9. Closing

- Check with `git status` that only the review folder is new.
- Report briefly to the human: number of findings per priority, the three most important, what was not
  checked, where report and work packages are, which check tools were created.

## Boundaries

- **Acceptance of a pull request:** a skill of its own, `workflow:team-acceptance` (small team,
  scope is the acceptance criteria, the result is an acceptance report without work packages).
- **Concept review:** this skill. The scope is the sections of the concept, roles from the
  set `concept` in `role-sets/`, evidence is the location in the concept and a source or
  counter-source. Step 3 is dropped, step 8 delivers the list of
  changes to the concept instead of work packages.

<!-- feedback:start (generated by tools/feedback.py, do not edit by hand) -->
## Feedback on this skill

If `review-team` departs from what is written here: read `${CLAUDE_PLUGIN_ROOT}/evals/feedback.md`
and record it that way. Outside only with the human's consent.
<!-- feedback:end -->
