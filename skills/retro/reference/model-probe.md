# Model probe: a cheaper tier for a role, checked per project

Belongs to step 3 in the skill `retro`. Goal: roles for which a cheaper tier
delivers the same run cheaper in this project from now on. Without a passed probe in
this project nothing changes.

## Candidates

The team lead proposes a role when its work mainly collects, reconciles or
brings things up to date and it had findings of its own in at least two runs of this project. Typical:
`evidence-collector`, `docs-updater`, `feedback-synthesizer`, `research-synthesist`,
`trend-researcher`, the buyers of the panel (`buyer`). Never candidates are `reality-checker`,
`implementer`, `test-author` and roles whose judgement acceptance rests on (security, privacy,
code review), unless the human explicitly wants it.

## Procedure

1. **Reference:** a finished run of this project with the role on the previous
   tier, with shared brief, commit and notes file.
2. **Probe:** start the same role with the same brief on the same commit once more,
   with model and effort of the cheaper tier from the catalog. Notes in
   `docs/retro/<YYYY-MM-DD>/model-probe/<role>.md`. Name the costs beforehand.
3. **Comparison** by the `reality-checker` on the previous tier: every confirmed finding
   of the reference with priority critical or major must appear in the probe with evidence.
   Result per finding: found, partly, missing. Plus new findings of the probe with evidence.
4. **Passed** means: no critical or major finding is missing, and the probe has no
   finding without evidence. Otherwise not passed; the role stays as it is.

Result as `docs/retro/<YYYY-MM-DD>/model-probe.md`: role, tiers, commit, table
of findings, verdict, costs of both runs.

## Entering it

On "passed" the team lead enters the tier into `.claude/workflow.json` without asking
and tells the human in one sentence with the evidence:

```json
"role_tiers": {
  "evidence-collector": { "tier": "cheap", "checked": "2026-12-02",
                          "evidence": "docs/retro/2026-12-02/model-probe.md" }
}
```

The entry check only adopts entries with `checked` and `evidence`; an entry without
both does not count and is reported as a hint. Taking it back means: delete the entry.
If the role later stands out on the cheap tier (a missing finding that the human or
another role finds), `retro` takes the entry back and records the reason.
