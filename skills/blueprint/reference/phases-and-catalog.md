<!-- Companion file of the skill blueprint. The core is in ../SKILL.md and always applies. -->

# Blueprint: phases and catalog

## Three levels

| Level | What | When |
| --- | --- | --- |
| **Role** | address a role directly ("let the `pricing-analyst` …") | a question, a second opinion |
| **Team** | the skill of a phase starts several roles with a cross-check | a result the next phase builds on |
| **Workflow** | the phases in order | a project from start to end |

A role addressed directly works in single mode: it answers in the conversation, changes
nothing and says at the end that its view is not cross-checked. The ten rules apply
to teams.

## Workflows and phases

A project chooses a workflow (`workflow`) and modules (`modules`) in
`.claude/workflow.json`. Without a setting, `product` applies.

**Workflow `product`**

| Phase | Skill | Handoff to the next phase |
| --- | --- | --- |
| Discovery | `workflow:team-discovery` | Recommendation go, stop or change course; sources and assumptions with IDs |
| Concept | `workflow:team-concept` | Concept, open questions |
| Backlog | `workflow:team-backlog` | Backlog, work packages, ADRs, kickoff briefs |
| Development | `/workflow:team-development` | Pull request with a checklist backed by evidence |
| Acceptance | `workflow:team-acceptance` | Acceptance report, decision on the merge |
| Pilot | `/workflow:team-pilot` | Findings from real users with IDs |
| State review | `workflow:review-team` | Report, work packages |
| Retro | `workflow:retro` | Lessons learned, proposals |

**Workflow `game`**

| Phase | Skill | Handoff to the next phase |
| --- | --- | --- |
| Design | `workflow:game-design` | Design document, specification with rule IDs |
| Balancing | `workflow:game-balancing` | justified values, simulation report |
| Production | `/workflow:game-production` | checked graphics, sound and texts |
| Build-in | `/workflow:team-development` | Pull request with a checklist backed by evidence |
| Acceptance | `workflow:team-acceptance` | Acceptance report |
| Play test | `/workflow:team-pilot` | Findings from real players with IDs |
| State review | `workflow:review-team` | Report, work packages |
| Retro | `workflow:retro` | Lessons learned, proposals |

Stages and kickoff briefs of a game are cut by `workflow:team-backlog` as for a
product. Market research for a game runs through `workflow:team-discovery`.

**Modules** bring further roles into the phases: `ai`, `app`, `finance`, `godot`. Any
other set can also be switched on as a module, for example `discovery` in a
game project. The diagrams and all roles are in `TEAM.md` of the skill `who`. A
project does not have to go through every phase; every phase can be started on its own when
its input is there.

## Catalog and settings per phase

Skills and roles never name a particular model or program. They work with
**tiers** (how hard to compute) and **capabilities** (what must be possible
to do). What stands behind them is resolved by the catalog, on three levels:

| Level | Place | Content |
| --- | --- | --- |
| Plugin | `catalog/standard.json` in this skill | Default: tiers `strong`, `standard`, `cheap` |
| Machine | `~/.claude/workflow/catalog.json` | what the tiers mean on this device; which tools exist here, how they are called, what they cost |
| Project | `.claude/workflow.json` | selection only: tier per phase, disabled phases, required capabilities |

```json
"phases": {
  "backlog":    { "tier": "standard" },
  "acceptance": { "tier": "strong", "thinking": true },
  "discovery":  false,
  "pilot":      false
},
"capabilities": {
  "production": ["image-generate", "pixel-edit"]
}
```

Instead of `tier` a project may give `model` and `effort` directly as a short form; the
direct setting takes precedence over the tier.

The entry check resolves everything and prints the plan of the phase. `scripts/catalog.py`
without arguments shows the machine's whole catalog. The team lead sticks to the plan:

- **Model and effort:** pass them as parameters at **every** start of a role in this phase
  (`model`, `effort`). This applies to all roles of the phase, including
  `reality-checker`. Without a setting the roles run like the main session.
- **Actual model:** If the plan names one ("actual: …"), the tier runs on
  this machine through a redirect. Reports then name that model.
- **Thinking:** Extended thinking cannot be switched per role; roles inherit the
  session's setting. If the session differs from the default, tell the human
  in one sentence before the start and let them switch or confirm.
- **Main session:** The team lead itself runs on the session's model. If the
  plan names another, point out once that only the roles are switched.
- **Fallback:** If a tier is disabled on the machine, its fallback chain applies. Name
  the fallback to the human before the start.
- **Disabled phases** (`false`): do not suggest them, do not refer to them, do not
  wait for them. If `pilot` is disabled, rule 1 of the "Three rules against known failures" in the core does not apply. If `discovery`
  is disabled, `team-concept` does not suggest it. The human can still start a disabled
  phase explicitly; the entry check then only warns.

Phases never run by themselves. Each one is started by the human. Disabling therefore does not change
what happens, but what the plugin points to and what it insists on.

### Capabilities and tools

If a phase needs something outside Claude Code (generate an image, edit a pixel graphic,
read a 3D model), the project names the capability. The plan says per
capability which tool applies on this machine. For the team lead:

1. **Available:** call the tool as the plan names it.
2. **Costs money or needs approval:** before every call name the number and the cost and
   wait for the human's approval. Never several paid calls on a
   single approval if the number was not named. Offer the approval as a sentence to
   type ("yes, 12 images, at most 50 credits"), not as a choice card:
   not every session accepts a choice as approval. After the run put the actual
   costs next to the estimate.
3. **To be checked in the session** (tool via MCP): look whether the named server
   is connected. If not, point 4 applies.
4. **Not available or the human's job:** do not fail and do not rebuild anything.
   Print the steps as a list (what, with what, with which dimensions and prompts, where the
   file belongs) and wait for the result.

Tools are called by the team lead or the `implementer`. Review roles create and change
nothing.

**Four states that are not the same.** Notes and reports record per tool
which state was reached: `selected` (named in the plan), `available` (present and reachable
on this machine), `loaded` (instructions read or server connected),
`executed` (call ran, result exists as a file). Only `executed` is
evidence. A tool that was missing is never reported as used; a replacement by hand is called
a replacement.

**Names of the capabilities.** Project and catalog must use the same names. Common ones are:

| Capability | means |
| --- | --- |
| `image-generate` | image from prompt and template (concept sheet, pose sheet, background) |
| `image-edit` | change an existing image: variant, replace a section, widen |
| `3d-model` | 3D model from an image |
| `3d-rig` | skeleton for a 3D model |
| `3d-motion` | motion for a rig, from a library or from text |
| `3d-read` | play a clip, read angles per bone and point in time |
| `3d-render` | render a view of a model or clip as an image |
| `pixel-edit` | cut out, paint over, recolour pixel graphics, apply a palette |
| `sprite-export` | assemble single images into sprite sheets and animations |
| `code-draft` | code draft from a model outside Claude |
| `second-opinion` | read-only check of a diff by a model of another family (skill `team-acceptance`) |

**Drafts from outside.** What a tool with the capability `code-draft` delivers is a
draft, not a result. It only lands in a folder of its own under the notes folder of the
run, never directly in the source tree. It is adopted only by a role that runs in
Claude Code (team lead or `implementer`): read every file, understand it, check it against the
rules of the `CLAUDE.md`, correct it, then tests and review roles apply as for any
other code. Hooks and write access thus take effect on adoption. This is not a second
runner (see below), but a tool like an image generator.

**The project's own procedure.** If a project has already recorded its procedure with the tools
(lessons learned, pipeline document), it names these files per phase under
`guides` in `.claude/workflow.json`. The entry check shows them; they are read before
the first step and take precedence over the skills' general procedures.

### Runners

Every tier has a runner. Built in is `claude`: roles run as subagents in
Claude Code, hooks and write access apply. Another runner (a different
agent program) needs an adapter with a fixed contract: input is the shared
brief as a file, output is the notes file and a diff in a working folder of its own, and
because hooks do not take effect there, the diff is checked against the write area
before adoption. As long as there is no adapter, the catalog rejects other runners.
