# Role set: economy simulation and mods

Workflow `game`. **State: not yet tried in a real review.** Meant for games
with a specification in rule IDs, a data sheet and simulation runs, also as a mod for someone
else's game.

| Role | Abbrev. | View | When |
| --- | --- | --- | --- |
| `game-designer` | GD | Systems, core loop, dominant strategies | always |
| `economy-designer` | EC | Sources and sinks, reasons for the values | always |
| `statistician` | ST | How meaningful the simulation runs are | for balancing questions |
| `guardrails-reviewer` | LP | Rules of the `CLAUDE.md` (determinism, values only in configuration, rule IDs) | always |
| `code-reviewer` | CR | Correctness, separation of logic and presentation | always |
| `narrative-designer` | ND | Game texts, tone | with many texts |
| `historian` | HI | Periods, history of technology | with a historical setting |
| `game-audio-engineer` | AU | Sound | if the game has sound |
| `desktop-app-engineer` | DE | Electron or Tauri (module `app`) | for desktop output |
| `codebase-archaeologist` | AR | Specification against code | state review |
| `workflow-optimizer` | WF | Development workflow | state review |
| `evidence-collector` | BE | Evidence for every finding | always |
| `reality-checker` | RC | Checks the finished report | always |

For a mod the plugin has no role that knows the other game (entry points,
version check, compatibility with other mods). That belongs in a specialist role
of the project.

**Evidence:** rule ID with its location in the specification, simulation result with seed and
command, golden test, file with line, recording from the game.

**Shared evidence before the start:** simulation runs over the full play time per
player type, test run, traceability of the rule IDs (`id_pattern`).

**Categories:** rule, balancing, economy, progression, controls, texts, technology,
performance, sound, documentation, workflow, other.
