# Other sources

Besides the roles from agency-agents (see `agency-agents.json`), ideas and structure of
single parts come from three further projects. All three are under the MIT licence; the
licence texts are in this folder. Adopted were thoughts and structure. The texts
in this plugin are new and own text (German at first, English since 2.0); no code was adopted.

| Project | State | What of it is in here | Where |
| --- | --- | --- | --- |
| [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | `96608e0`, 2026-10-29 | ladder "as little new code as possible", list of what is never cut, comment for deliberate shortcuts, finding kind `lean`, principle "no case, no finding", reading the touched code instead of only the diff | `agents/implementer.md`, `agents/guardrails-reviewer.md`, `skills/blueprint/SKILL.md` |
| [Donchitos/Claude-Code-Game-Studios](https://github.com/Donchitos/Claude-Code-Game-Studios) | `abc0de7`, 2026-11-09 | one switch for rigor with an exception per phase, genre building blocks as a list of questions, prototype before design, engine version with reference, list for trial runs of the skills | `skills/blueprint/` (rigor), `skills/game-design/`, `evals/trial-run.md`, `tools/test_skills.py` |
| [kevanwee/scrum-skill](https://github.com/kevanwee/scrum-skill) | `52a6d4c`, 2026-10-20 | handoff with a pointer to the newest one, resuming with reconciliation against the real state, improvements in measure with a re-check, evidence per commit state, four states for tools, separate states of a package, scope as a baseline with changes, good, error and edge case, check question for tests | `skills/handoff/`, `skills/resume/`, `skills/retro/SKILL.md`, `skills/blueprint/SKILL.md`, `skills/team-backlog/SKILL.md`, `agents/test-author.md` |

Deliberately not adopted:

- from ponytail the display for costs and sessions and the hooks that give the rules to every
  subagent (here the ladder only applies to the `implementer`),
- from Claude-Code-Game-Studios the roles, the hooks and the project template (the roles
  overlap with the existing ones and name their model themselves),
- from scrum-skill story points, planning poker, velocity, burndown and the terms
  product owner and scrum master.

Nothing from the three projects was run. The adoptions rest on reading the
sources on 2026-11-19 and, like the rest of the plugin, have not yet been tried in a real
session.

## Implementation of the backlog (2026-11-26)

The entries WP-01 to WP-19 in `docs/backlog.csv` go back to these sources. Here too
only thoughts were adopted and written anew as own text; no code, no text.
Nothing from the projects was run.

| Source | State | Licence | What of it is in here | Where |
| --- | --- | --- | --- | --- |
| [ruvnet/ruflo](https://github.com/ruvnet/ruflo) | `337c898` | MIT | fixed locks for all roles that fail closed; protection of project file and check configuration; search for weakened checks; outside text as data; evidence only for a clean state; quality of sources; attempts per identical check; skills only for the human | `hooks/guard.mjs`, `hooks/write-access.mjs`, `skills/team-acceptance/scripts/weaknesses.py`, `skills/blueprint/SKILL.md`, `skills/team-discovery/`, `skills/team-development/` |
| [expo/skills](https://github.com/expo/skills) | `85a340b` | MIT | second manifest in the open format; limits and cost note per skill; fixed feedback block; trigger probe and comparison run; delimitation of skills that can be mixed up; version note | `plugin.json`, `.agents/plugins/marketplace.json`, `tools/feedback.py`, `tools/probe.py`, `tools/test_skills.py`, `evals/` |
| [SSW Rules to Better Scrum using GitHub](https://www.ssw.com.au/rules/rules-to-better-scrum-using-github/) | read 2026-11-19 | web page, thoughts only | pull requests as a draft without closing keywords; split instead of half done; closing with a fixed word; consent for changes of scope | `skills/team-development/`, `skills/blueprint/SKILL.md`, `skills/handoff/`, `skills/team-backlog/`, `skills/retro/` |

## Buyer panel and price range (2026-11-26)

The entries WP-21 and WP-22 in `docs/backlog.csv` go back to this source. Adopted
were two thoughts; scripts and texts are new and own text, no code and
no text was copied. Nothing from the project was run.

| Source | State | Licence | What of it is in here | Where |
| --- | --- | --- | --- | --- |
| [Jakeschincariol/founder-skill](https://github.com/Jakeschincariol/founder-skill) | `fd9385b`, 2026-10-06 | MIT (`LICENSE-founder-skill`) | simulated buyer panel with cards by seed, one subagent per buyer in waves, the lead never answers for a buyer, purchase rate only as an upper bound; price range after Van Westendorp from four price answers | `skills/team-discovery/` (section 2a, `scripts/buyer_panel.py`, `scripts/price_range.py`, `templates/`), `agents/buyer.md`, note in the `pricing-analyst` |

Deliberately not adopted: the board with three lenses after well-known authors (overlaps
with `business-strategist` and depends on names), competition and unit costs (covered by
`trend-researcher`, `business-strategist` and `financial-analyst`), the computed verdict
of the business plan (the rules for go, stop and change of course already apply) as well as brand,
marketing, operations and launch (tailored to a shop, outside this plugin).

## Checklist by attack classes and debugging (2026-11-29)

Adopted were structure and check questions, no code and no text: the files are new
and own text. Nothing from the projects was run.

| Source | State | Licence | What of it is in here | Where |
| --- | --- | --- | --- | --- |
| [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill) | `c1c8a8c`, 2026-09-14 | MIT (`LICENSE-cloudflare-security-audit`) | attack classes with selection by stack, "the obvious" as a literal list, confirmed only with the whole path in the code, missing fact about the environment as "not checked" with a safe check | `role-reference/appsec-engineer-attack-classes.md`, pointer in `agents/appsec-engineer.md` |
| [mattpocock/skills](https://github.com/mattpocock/skills), diagnosing-bugs | `bbadaa6`, 2026-11-27 | MIT | first build a loop that shows the bug reliably | `skills/debugging/` |
| [obra/superpowers](https://github.com/obra/superpowers), systematic-debugging | `22f0b46`, 2026-11-03 | MIT | cause before fix, hypotheses one by one with a prediction, stop after three rounds | `skills/debugging/` |

Deliberately not adopted: the full audit with six phases, subagents per class and
mandatory sandbox (too expensive for every run; the role checks within acceptance and review),
the validators and the JSON schema for reports (the finding rules of the blueprint apply).

## Comparison with other packages: routes, second opinion, finish, session audit (2026-12-02)

The occasion was a comparison with well-known packages for Claude Code (wshobson/agents,
VoltAgent/awesome-claude-code-subagents, obra/superpowers, gmickel/flow-next, BMAD-METHOD,
github/spec-kit, automazeio/ccpm). Adopted were thoughts, no code and no text: the
files are new and own text. Nothing from the projects was run.
The new roles come, like all the others, from agency-agents (`agency-agents.json`).

| Source | State | Licence | What of it is in here | Where |
| --- | --- | --- | --- | --- |
| [gmickel/flow-next](https://github.com/gmickel/flow-next) | `af188f4`, 2026-12-02 | MIT (`LICENSE-flow-next`) | refactoring only after a characterisation test, measure performance first and measure the same way afterwards, reviewer from another model family, take a pull request to the merge | `skills/team-development/reference/routes.md`, `skills/team-acceptance/` (second opinion, `scripts/second_opinion.py`), `skills/finish-pr/` |
| [obra/superpowers](https://github.com/obra/superpowers), diagnosing-superpowers and finishing-a-development-branch | `22f0b46`, 2026-12-02 | MIT (`LICENSE-superpowers`) | audit a session afterwards with line evidence and pass it on cleaned up; finishing a branch with the human's decision | `skills/session-audit/`, `skills/finish-pr/` |

Deliberately not adopted: the unattended run up to the merge without asking (here only
the human merges), keeping specifications under a folder of their own (here backlog
and concept apply), the bridge to issue trackers, roles per programming language or framework (the
`implementer` adopts the project's conventions; such roles cost space in the role list in every
session) as well as marketing, SEO and sales roles.

## Delivery, trigger probe and causes in the retro (2026-12-29)

Adopted were thoughts, no code and no text: the files are new and own text. Nothing from the
projects was run.

| Source | State | Licence | What of it is in here | Where |
| --- | --- | --- | --- | --- |
| [obra/superpowers](https://github.com/obra/superpowers), `scripts/bump-version.sh` | `522986d`, 2026-12-11 | MIT (`LICENSE-superpowers`) | find manifests whose version differs or that the release script does not know | `tools/version.py --check` |
| [mattpocock/skills](https://github.com/mattpocock/skills), retro | `558baad`, 2026-12-28 | MIT (`LICENSE-mattpocock-skills`) | search causes by category: finding files, automatic checks, rules, instructions without effect; a check before a rule; connect an existing check first | `skills/retro/SKILL.md` |
| [promptfoo/promptfoo](https://github.com/promptfoo/promptfoo), check `skill-used` and guide "Test Agent Skills" | `15b41af`, 2026-12-27 | MIT | a skill call that ended in an error does not count; ask requests for the neighbouring skill too | `tools/probe.py`, `evals/triggers.json` |

Deliberately not adopted: promptfoo as a program (it judges by the same skill call as
`tools/probe.py`, but brings a large package tree, sends usage data unless switched off and does not
know the state "not run" when the plugin was not loaded).

The CI can load [NVIDIA/SkillSpector](https://github.com/NVIDIA/SkillSpector) (Apache-2.0) at the commit
`507556b` (v2.14.0) as a program, after approval; nothing of it is in this repository.

## Guard of the check rules, repeated errors, setup check (2026-12-29)

Adopted were thoughts, no code and no text: the files are new and own text. Nothing from the
projects was run.

| Source | State | Licence | What of it is in here | Where |
| --- | --- | --- | --- | --- |
| [affaan-m/ECC](https://github.com/affaan-m/ECC), `scripts/hooks/config-protection.js` | `b5aa19e`, read on 2026-12-29 | MIT | stop changes to existing check configuration; here only ESLint, Ruff and mypy, also as part of a mixed file and via the shell, fail open | `plugins/daily/hooks/check-rules.mjs` |
| [microsoft/TokenEconomizer](https://github.com/microsoft/TokenEconomizer), `tokeneconomizer/loopguard/` | `7cdeb26`, read on 2026-12-29 | MIT | recognise repetition without a model; here only the same error for the third time | `plugins/daily/hooks/repeated-error.mjs` |
| [affaan-m/ECC](https://github.com/affaan-m/ECC), `scripts/doctor.js` | `b5aa19e`, read on 2026-12-29 | MIT | check an installation and repair it; here hooks, plugins and keys, repair only after a question | `plugins/daily/scripts/check_setup.py` |

## Report of bypassed checks, pull request texts (2026-12-29)

Adopted were thoughts, no code and no text: the files are new and own text. Nothing from the
projects was run.

| Source | State | Licence | What of it is in here | Where |
| --- | --- | --- | --- | --- |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills), `skills/constraint-driven-development/` | `702dac3`, 2026-12-22 | MIT | search only the change for silenced checkers, easier tests and lowered thresholds, name the place without its text; here before the commit, as a report that stops nothing | `plugins/daily/hooks/bypassed-checks.mjs` |
| [ayghri/i-have-adhd](https://github.com/ayghri/i-have-adhd), `skills/i-have-adhd/SKILL.md` | `658a9d0`, 2026-12-10 | MIT | the reader's next action comes first, few points | `plugins/daily/templates/global-CLAUDE.md` |

Deliberately not adopted: the file `CONSTRAINTS.md` with its interview, blocking on a finding, and the search for
removed assertions, unfinished stubs and `TODO` (too many false hits for a report on every commit).
