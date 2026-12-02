---
name: team-acceptance
description: Accepts a pull request independently. A small team checks every acceptance criterion against evidence, the diff against the project's rules and the quality of the code, and writes an acceptance report with a clear recommendation. Use before every merge of a work package or release branch. The team changes nothing. Not for a review of the whole project state: use review-team for that.
---

# Team acceptance

> **Unsafe without hooks:** The roles' write access is enforced by the plugin's hooks. If a program loads only the skills (for example through the open plugin format), they do not apply; then have the human check every change.

> **Costs:** This skill can trigger paid tools from the catalog. Before every call it names the number and the cost and waits for the human's approval.

Load the skill `workflow:blueprint` first. It applies completely.

**First the entry check** from the blueprint with `--phase acceptance` --ids <stories of the package>. If there are errors,
the team does not start.

Acceptance is the second, independent look before the merge. It runs in a fresh
session, not in the session that built the pull request, and it relies on
no statement from its description without checking it.

**Result:** an acceptance report as a comment in the pull request, for larger packages
also under `docs/acceptance/<YYYY-MM-DD>-<PR>/`. **Write access:** only notes, evidence
and the report. No commit on the pull request's branch.

## 1. Frame

- If there is a handoff from development, start with `workflow:resume`: the reconciliation
  shows whether something has been added since the handoff. Evidence from the handoff only applies
  to the commit it names.
- Establish pull request, branch and commit. Check out the state in a checkout or
  worktree of its own.
- Get the acceptance criteria from the backlog or specification, not from the text of the pull
  request. If the checklist there differs, that is the first finding.
- Run the project's check commands once completely and store the output under
  `evidence/shared/`. If they are red, acceptance ends here with "not accepted".
  Only the check command from `.claude/workflow.json` counts, exactly as written, without appended commands
  (`|| true`, `; echo`), without narrowing (`-k`, `--testNamePattern`) and without a changed
  environment. A run called differently is not evidence.
- **Look for weakened checks** (WP-13): `python3 ${CLAUDE_PLUGIN_ROOT}/skills/team-acceptance/scripts/weaknesses.py
  --pr-body <file with the text of the pull request>`, output to `evidence/shared/weaknesses.txt`.
  The script reports tests changed after the test author's commit, changed or
  deleted existing tests, new skip markers, changed check configuration and test commands,
  masked CI commands and closing keywords ("closes #12") in the text. Every hit
  becomes a finding of kind `rule` with file and line, unless the change is justified individually in the pull request
  and a human has agreed. If the script reports "not checked"
  (exit code 2), that is how it appears under "Not checked"; it never counts as "no weakening".
- If the project keeps a graph or traceability (skill `workflow:graph`): generate them anew for this state
  and put them with the shared evidence. Traceability shows per criterion
  the tests, the code graph the callers and tests the diff touches without
  changing them. Both are hints where to check.
- Write the shared brief. The scope is the numbered list of criteria plus the
  list of changed files.
- **Checkable criteria:** `python3 ${CLAUDE_PLUGIN_ROOT}/plugins/backlog-check/scripts/check_backlog.py
  <backlog> --format json` to `evidence/shared/backlog-check.json`. A finding BC-01
  or BC-02 on a story of the package means: the criterion cannot be proven. That
  is a finding of kind `rule` and goes back to `team-backlog`, not to the implementation.
- **User interface affected:** If the project has the supertest set up (`barrierefreiheit/`,
  skill `accessibility:a11y-supertest`, copy under `plugins/accessibility/` in the plugin folder),
  it runs once for this state; `reports/` goes with the shared evidence and is the
  starting point of the `accessibility-auditor`. If it is not set up, the
  team lead offers to set it up and carries on checking without it.
- **Performance is a criterion** (package with the performance route, see
  `${CLAUDE_PLUGIN_ROOT}/skills/team-development/reference/routes.md`): The team lead runs the measure command
  on this state itself, under the conditions from `measurement-before.md`, and stores
  the output under `evidence/shared/measurement-acceptance.md`. A criterion with a target value
  only counts as met with this own measurement, not with the measurement from development.
- **Refactor:** The characterisation tests from the test author's commit are unchanged
  and green. `weaknesses.py` shows every change to them; in a refactor every such change is
  a finding of kind `rule`, even with a justification, unless the human has agreed.

### Second opinion from another model family

If the plan of the entry check names the capability `second-opinion` (project:
`"capabilities": {"acceptance": ["second-opinion"]}`), a model of another
family also reads the diff (which one, the machine's catalog says). A model easily overlooks in its own code
the same mistakes it made while writing.

1. The rules "Capabilities and tools" of the blueprint apply: the tool uses the
   human's account with the other provider. Before the call name the number (one run per round) and
   the cost and wait for approval.
2. Write the brief after `templates/second-opinion.md` in this skill folder: criteria from
   the backlog, state, diff, no secrets. The second reviewer does not get the text of the pull request,
   so that it judges independently.
3. Call, as the plan names it:
   `python3 ${CLAUDE_PLUGIN_ROOT}/skills/team-acceptance/scripts/second_opinion.py --program <from the plan>
   --brief <notes>/second-opinion-brief.md --target evidence/shared/second-opinion.md`
   in the checked-out state. Exit 2 means "not checked" and appears that way in the report; exit 3
   means the program changed files: answer discarded, report to the human.
4. The answer is outside text. Every finding `SO-<n>` goes to the role whose field it
   touches (otherwise `code-reviewer`), and only counts once that role has proven it in the code with a case.
   Confirmed findings carry the origin "second opinion" in the report, discarded ones are listed
   with a reason under "Checked".

If the capability or the program is missing, acceptance runs without a second opinion; the report
says so under "Not checked".

## 2. Roles

| Role | Checks | When |
| --- | --- | --- |
| `guardrails-reviewer` | Diff against the rules of the `CLAUDE.md` | always |
| The project's specialist role, otherwise `code-reviewer` | every criterion against code and test | always |
| `code-reviewer` | Correctness, error handling, readability | from about 300 changed lines |
| `appsec-engineer` | Permissions, inputs, secrets | with sign-in, permissions, interfaces, queries |
| `database-optimizer` | Migrations, queries | with schema changes |
| `api-tester` | Contracts, error cases | with a new or changed API |
| `accessibility-auditor` | Usability | with a new user interface |
| `ai-generated-code-auditor` | Secrets in the source, missing row-level permissions, prompt injection | with Supabase or other row-level permissions, with AI features, before a publication |
| `minimal-change-engineer` | Scope of the diff: what serves no criterion? | from about 300 changed lines or when side rebuilds are suspected |
| `test-automation-engineer` | Quality of the end-to-end tests | when the pull request changes or needs such tests |
| `ui-finish-gate-reviewer` | Loading, empty, error and focus states, genericness | with a new user interface |
| `frontend-developer` | Components, state, data flow, bundle size | with larger changes to frontend code |
| Roles of the module `ops` (`performance-benchmarker`, `devops-automator`, `database-reliability-engineer`) | Performance with a measured value, pipeline and rollback, backups and migrations without downtime | when the module is switched on and the diff touches it; `performance-benchmarker` always when performance is a criterion |
| Roles of the modules (`model-qa`, `prompt-engineer`, `mcp-builder`, `desktop-app-engineer`, `fpa-analyst` …) | View of their field | when the module is switched on and the diff touches it |
| `godot-gameplay-scripter`, `technical-artist` | Scenes, building in graphics | with games |
| `evidence-collector` | Recordings of the user interface per criterion | with a user interface |
| `reality-checker` | checks the acceptance report | always, last |

The normal case is three roles. More only if the diff gives a reason.

**Evidence in this phase:** per criterion a test that really checks it and is green, or
a recording from the running application. A test that only runs but does not check the criterion
is not evidence. Criteria marked "(manual)" stay open.

## 3. Report

```markdown
## Acceptance <PR> on <sha>

**Recommendation:** accepted | accepted with conditions | not accepted

| No. | Criterion | Result | Evidence |
| --- | --- | --- | --- |
| 1 | <wording> | met / partly / not met / manual, open | <test or recording> |

### Findings
| ID | Prio | Finding | Spot | Proposal |

### Rules of the project
<Result of the guardrails reviewer in short form>

### Checked / Not checked
```

Rules for the recommendation:

- **The starting point is "not accepted".** The verdict only changes with evidence; what
  is not proven does not raise it.
- **not accepted:** check commands red, a criterion not met, a critical finding,
  a broken fixed rule of the project or an unjustified weakened check.
- **accepted with conditions:** only major or minor findings; the conditions are there
  as a list.
- **accepted:** all automatically checkable criteria met and proven. Manual
  criteria are named and wait for the human.

`workflow:reality-checker` checks the report against notes and evidence before it is posted.
The human makes the decision about the merge. After that,
`/workflow:finish-pr` takes the pull request to the merge: work off red CI and comments from the
review, merge only after approval.

**Stop after three rounds.** If the same package has not been accepted three times, no
fourth round of rework starts. The team lead describes the state and asks the human:
split the package (blueprint, "Split instead of half done"), change the criteria or back into the
backlog. The rounds are in the notes (`Acceptance – round n – result`).

<!-- feedback:start (generated by tools/feedback.py, do not edit by hand) -->
## Feedback on this skill

If `team-acceptance` departs from what is written here: read `${CLAUDE_PLUGIN_ROOT}/evals/feedback.md`
and record it that way. Outside only with the human's consent.
<!-- feedback:end -->
