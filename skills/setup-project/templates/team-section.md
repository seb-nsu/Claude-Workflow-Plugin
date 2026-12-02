## Team

Work in teams follows the plugin `workflow` (skill `workflow:blueprint`).

- **Role set review:** `<role>`, `<role>`, `<role>`, plus `evidence-collector`,
  `workflow-optimizer`, `reality-checker`
- **Role set acceptance:** `guardrails-reviewer`, `<specialist role or code-reviewer>`,
  `reality-checker`
- **Own roles:** `<name>` under `.claude/agents/` (checks against `<document>`)
- **Evidence:** <what counts as evidence here>
- **Check commands:** `<command>` (the same checks as CI)
- **Write areas:**
  - Review roles: only `docs/<phase>/<date>/`
  - `test-author`: `<test folder>`
  - `implementer`: per slice as in the shared brief, usual areas `<folder>`, `<folder>`
  - `docs-updater`: `docs/`, `CHANGELOG.md`
- **Do not touch:** <generated files and their generator, shared paths>
- **Traceability:** `docs/traceability.md`, regenerate with `<command>`
- **Graph:** <tool or "none">, output under `<folder>`, rebuild with `<command>`
- **Places:** concept `<path>`, backlog `<path>`, work packages `<path>`, decisions
  `<path>`, open questions `<path>`, lessons learned `<path>`
