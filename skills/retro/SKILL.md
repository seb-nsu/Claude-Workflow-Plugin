---
name: retro
description: Closes a work package, a release or a review and checks a repository before publication. Brings the documentation up to date, collects lessons learned, proposes changes to CLAUDE.md, roles and check tools and evaluates which roles were worth it. Use after a merge, after a review or when something took several rounds. Not for a short handoff between two sessions: use handoff for that.
---

# Retro

Load the skill `workflow:blueprint` first. Two roles are enough for this phase; a
larger team brings nothing here.

**First the entry check** from the blueprint with `--phase retro`. If there are errors,
the team does not start.

**Result:** current documentation, new entries in the lessons learned and a short
list of proposals the human decides on. **Write access:** only
documentation. The `CLAUDE.md` and everything in this plugin is only proposed, not
changed.

## 1. Occasion and material

Put together what has happened since the last retro:

- merged pull requests and their commits,
- notes folders of the runs (`docs/review/`, `docs/acceptance/`, `docs/development/`,
  `docs/backlog/`, `docs/concept/`),
- open questions and `# ASSUMPTION:` spots in the code,
- what the human corrected or gave back.

## 2. Roles

- `workflow:docs-updater`: status in the backlog, CHANGELOG, ADRs, runbooks, open questions.
- `workflow:workflow-optimizer`: Where were there several rounds, duplicate work or findings that
  an automatic check could have caught? Evaluation after step 3.

- `workflow:codebase-archaeologist` (for larger closings): Where do documentation
  and code drift apart, where is dead code, where do assumptions from
  different sessions contradict each other? README statements with numbers and state are checked.
- `workflow:feedback-synthesizer`: only if there is feedback from users that is not yet
  in any pilot report.

## 3. Evaluation of the runs

The basis is the metrics every team collects after its run. If a run is missing,
collect it afterwards:

```
python3 <this skill folder>/scripts/metrics.py collect <folder of the run> --package <ID>
python3 <this skill folder>/scripts/metrics.py evaluate
```

`evaluate` shows per role runs, findings and runs without a finding of its own, per package
acceptance rounds, highest attempts and costs, as far as collected. The numbers are counted, not
judged: whether a finding was confirmed or implemented, the `workflow-optimizer` adds.

The `workflow-optimizer` writes per run since the last retro:

| Role | own findings | of which confirmed | of which implemented | Remark |

and from that:

- **Roles without findings of their own** over several runs: proposal to take them out of the
  project's role set.
- **Findings that keep coming back:** proposal for an automatic check (test,
  check script, hook) instead of a role.
- **Gaps in coverage** that only the human found: proposal for shared
  evidence or an additional role.
- **Check tools** that were created in a run and not adopted.
- **Tools outside Claude Code:** estimated against actual costs, and for
  code drafts, how much was adopted, changed and discarded. If a draft saves
  no time over several packages, proposal: switch off `code-draft` in the project.
- **Cheaper tier per role:** For roles that mainly collect or reconcile, a
  model probe after `reference/model-probe.md` in this skill folder. Only when passed in this
  project is it entered under `role_tiers`.

### Four causes, searched separately

Several rounds, a repeated mistake or a correction by the human has one of four causes.
Go through the material once per cause, not once for all: whoever looks for everything at
once finds the missing rule and overlooks the rest. A cause without evidence stays empty.

| Cause | Look for | Proposal |
| --- | --- | --- |
| **File hard to find** | long searching, a wrong file read or changed first, two files that only work together without saying so | one pointer at the place where the search began, not a new explanation |
| **Missing automatic check** | a mistake that a test, linter, type check or hook would have recognised; a check that exists but does not run in the check command or in CI | connect the existing check first, otherwise build a new one |
| **Missing rule** | a decision only the human could make, or a mistake that needs judgement | one sentence in the `CLAUDE.md`, or in the role that checks for it |
| **Superfluous rule** | a rule a check already enforces, one that contradicts another or the code, one that no run since the last retro needed | delete, shorten or replace by the check |

- **Order:** If a machine can recognise the mistake, it becomes a check and not a rule.
  A rule costs space in every session, a check only when it fails.
- **Superfluous needs evidence too:** name what makes the rule unnecessary (check, code,
  other rule). "Did not occur" alone is not enough for rules on safety, data and money.
- Every item names cause, evidence (run, file with line, commit) and proposal, and goes into
  the list of section 5. If all four stay empty, say so in one sentence.

## 4. Lessons learned

New entries in `docs/lessons-learned.md` (or the project's place), per entry: what
happened, what helped, what applies from now on, pointer to finding or commit. No
repetition of existing entries; a confirmed old entry only gets the new
pointer.

## 5. Proposals

Put a short list in front of the human, per item with occasion and concrete change:

- new or changed rule in the project's `CLAUDE.md`,
- a rule that applies in several projects: proposal for the blueprint or a role in
  this plugin (as an issue or pull request in the plugin repository),
- change to the project's role set,
- rule that can go, with what replaces it,
- pointer to a file that was hard to find,
- new automatic check.

Implement only what the human confirms.

### Improvements with a measure

Proposals alone change nothing. That is why the retro records at most three improvements
to the procedure by which the next run can be measured, in
`<notes_dir>/improvements.md`:

| Date | Improvement | how it is recognised | check by | Result |
| --- | --- | --- | --- | --- |

- **Check the old ones first.** Before new ones are added, every open row gets a
  result: `worked`, `did not work`, `not checked` (with reason). What did not work
  is dropped or replaced, not silently carried on.
- **Measurable means observable,** for example "at most one round of rework per slice"
  or "no acceptance finding the check command could have caught". Numbers nobody
  collected are not made up.
- **Refuted assumptions** (`A-`) from discovery, concept or design are named here,
  with the finding (`F-`) that refuted them. They go back to `workflow:team-concept` or
  `workflow:game-design`, not only into the backlog.
- **Scope:** Put the baseline and the current state per release from `<notes_dir>/scope.md`
  side by side. If a release has grown, name the number and the reasons from the
  file, without judgement. Every change line names date, reason and `approved: …`. Lines
  without an approver you report as an open question to the human, not as an error.
- **Closing per story:** The status note of a story you bring up to date starts with one
  of the five words from the blueprint (`Done`, `Partly done`, `Not done`,
  `Already done`, `Duplicate`), then evidence or reason. Something blocked appears as
  `blocked: <reason>, needs: <what unblocks it>` and is not picked up again
  without that unblocking.

## 6. Graph and traceability

If the project keeps both (skill `workflow:graph`), generate them anew after the retro and
commit the traceability. Name conspicuous gaps: stories without a test, stories marked
done without a location, modules without a story, decisions nothing
refers to. Update diagrams in the documentation that come from the graph, and
their date.

## 7. Before a publication

If the repository is to become public or a version is to go to third parties, the following also runs
(rule 3 in `reference/release-rules.md` of the blueprint):

- `workflow:secrets-credential-engineer`: secrets and credentials in code,
  configuration and git history. A finding in the history is only done when the
  value has been renewed at the provider.
- `workflow:ai-generated-code-auditor`: secrets in the shipped code, row-level permissions.
- The team lead itself looks for personal details (names, e-mail addresses,
  paths with user names), real domains and demo data related to real
  organisations, in files and in commit messages.

The result is a list: what must be replaced, what is in the history, and whether the
history can be kept. The history is never rewritten without the human's explicit
decision; it is the evidence of the procedure.

<!-- feedback:start (generated by tools/feedback.py, do not edit by hand) -->
## Feedback on this skill

If `retro` departs from what is written here: read `${CLAUDE_PLUGIN_ROOT}/evals/feedback.md`
and record it that way. Outside only with the human's consent.
<!-- feedback:end -->
