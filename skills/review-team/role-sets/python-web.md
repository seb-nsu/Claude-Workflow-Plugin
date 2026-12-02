# Role set: web application (Python or TypeScript)

**State: not yet tried in a real review.**

| Role | Abbrev. | View | When |
| --- | --- | --- | --- |
| `guardrails-reviewer` | LP | Rules of the `CLAUDE.md` | always |
| `code-reviewer` | CR | Correctness, readability, error handling | always |
| `backend-architect` | BA | Boundaries, interfaces, data flow | from medium size |
| `database-optimizer` | DB | Data model, queries, migrations | with its own database |
| `appsec-engineer` | SE | Permissions, inputs, secrets, dependencies | with sign-in, tenants, API |
| `privacy-engineer` | DS | Personal data, deletion, logs | with personal data |
| `accessibility-auditor` | AC | Usability, WCAG | with a user interface |
| `api-tester` | AT | Contracts, error cases | with an API |
| `ux-researcher` | UX | Task flow per persona | with a user interface |
| `ai-generated-code-auditor` | KA | Secrets, row-level permissions, prompt injection | with Supabase, with AI features |
| `test-automation-engineer` | TM | End-to-end tests | with Playwright or Cypress |
| `ui-finish-gate-reviewer` | UF | States of the user interface, genericness | with a user interface |
| `frontend-developer` | FE | Components, state, data flow, bundle size | with its own frontend code |
| `persona-walkthrough` | PW | Walkthrough per persona (hypotheses) | when personas and tasks exist |
| `codebase-archaeologist` | AR | Drift between docs and code | state review |
| `secrets-credential-engineer` | SC | Secrets in code and history | before a publication |
| `workflow-optimizer` | WF | Development workflow | state review |
| `evidence-collector` | BE | Evidence for every finding | always |
| `reality-checker` | RC | Checks the finished report | always |

From the modules, when switched on:

| Module | Roles |
| --- | --- |
| ai | `prompt-engineer`, `rag-pipeline-engineer`, `model-qa`, `multi-agent-systems-architect`, `mcp-builder` |
| app | `mobile-app-builder`, `mobile-release-engineer`, `desktop-app-engineer` |
| finance | `fpa-analyst`, `finops-engineer`, `financial-analyst`, `investment-researcher` |
| ops | `performance-benchmarker`, `devops-automator`, `sre`, `database-reliability-engineer`, `incident-response-commander` |

Also from modules: `data-engineer` (ai) with data pipelines, `payments-billing-engineer`
(finance) as soon as the product takes money.

Plus per project a specialist role of its own under `.claude/agents/` that checks against the
domain concept (for example controller, product owner). Template in the skill
`setup-project`.

For a full review five to six specialist roles are usually enough. Which ones is in the section
"Team" of the project's `CLAUDE.md`.

**Evidence:** failing or green test, result of a query as a file, recording
from the browser, file with line, location in the specification or ADR.

**Shared evidence before the start:** test run with coverage, output of lint and
type check, recordings of all pages per role of the permission model, diff since the last
review, traceability of the story IDs.

**Categories:** domain logic, permissions, security, privacy, data, interface,
user interface, accessibility, operations, tests, documentation, workflow, other.
