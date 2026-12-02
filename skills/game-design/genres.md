# Genre building blocks

Per genre the questions that shape the game, with the usual answer as a starting point. The
team lead uses the matching building block in step 1 as a list of questions and departs deliberately
where the game is meant to be different. Every departure goes into the design document with a reason.

Structure and idea come from the genre building blocks of Claude-Code-Game-Studios (MIT, see
`sources/other-sources.md` in the plugin). The texts here are newly written and tailored to
working with rule IDs and assumptions.

If a genre is missing, write a building block of your own for the project after the same pattern and
put it with the design documents.

## Management and tycoon

**Decisions that shape the game**

- What does the player run? A place they furnish (usual) · a chain whose
  ratios are the puzzle · a company run through menus and reports.
- What is at stake? Money can run out (usual) · scoring after a fixed time without
  failure · sandbox.
- How does it progress? New things are unlocked by goals (usual) · new site with
  advantages from the old one · fixed scenarios.
- How does time pass? In days or quarters with a close (usual) · continuously.

**What the player must always see**

- Income and expenses, each with its origin. They must be able to tell why the
  money went down.
- One goal for now, one for the section, one for the game.
- Where it is stuck: queues, idle time, bottlenecks are visible before a report names them.

**Rules that need an ID**

- Every money source and every money sink, with a formula.
- What a decision costs at once and what it costs on an ongoing basis.
- When and by what something is unlocked.
- Behaviour of rivals or the market, if any, as a rule and not as a mood.
- What is calculated and saved when a section closes.

**Assumptions for the playtest**

- The player finds the next bottleneck on their own.
- The first expansion feels earned and does not come too early.
- After a bad purchase the player wants to carry on and not start again.

**Leave out first:** staff with their own needs, research trees, several
currencies, loans, several sites, scenario editor.

## Idle and incremental

**Decisions that shape the game**

- What does the player do actively? Click or tap at the start, then buy and rearrange
  (usual) · only decisions, no clicking.
- Does it keep running when the game is closed? Yes, with a cap (usual) · no.
- Is there a restart with a permanent advantage? Yes, from a clear point (usual) · no.
- Is there an end? A goal that closes the game · open.

**What the player must always see**

- What they get per second and what the next purchase changes about it.
- How far away the next reachable purchase is, as time and not only as a number.
- After a break: what happened during the absence.

**Rules that need an ID**

- The cost curve of every purchase and the yield curve of every source, as a formula.
- The cap for yield during absence.
- What a restart keeps, what it deletes and how the permanent advantage is calculated.
- Display of large numbers and the point where numeric precision ends.

**Assumptions for the playtest**

- In the first minutes there is no waiting time without a decision.
- The first restart feels like a gain, not like a loss.
- The player comes back on their own after a break.

**Leave out first:** several restart layers, events with a time limit, automation
of the automation, leaderboards.

## City-building and colony simulation

**Decisions that shape the game**

- Whom does the player control? They set orders, the inhabitants carry them out (usual) · they
  control directly.
- What threatens the settlement? Shortage that announces itself (usual) · attacks · nothing.
- How detailed are the inhabitants? Names and few needs (usual) · anonymous mass ·
  elaborate individuals.
- How does a game end? Goal reached · open · downfall as part of the story.

**What the player must always see**

- Stocks with direction: rising, falling, enough for how long.
- Who cannot do anything right now and why.
- The next threat, before it arrives.

**Rules that need an ID**

- Consumption and production per inhabitant and building.
- The order in which orders are assigned, and what applies in a tie.
- Trigger, warning time and effect of every threat.
- What happens when a need is not met, in stages.

**Assumptions for the playtest**

- The player understands without explanation why an inhabitant is idle.
- A setback is read as one's own bad decision, not as arbitrariness.
- The settlement stays manageable at double the size.

**Leave out first:** relationships between inhabitants, trade with other settlements,
seasons with their own rules, detailed combat, terrain deformation.

## Factory and automation

**Decisions that shape the game**

- What is the puzzle? Ratios and throughput (usual) · space · order.
- Is there pressure from outside? No, the player sets the pace (usual) · enemies · deadlines.
- How does the factory grow? New stages need the products of the old ones (usual).
- Must old technology be replaced? It stays useful (usual) · it becomes obsolete.

**What the player must always see**

- Where material is and where it is missing, at the spot itself.
- Throughput per section, not only stock.
- What the next stage requires and how much of it is already running.

**Rules that need an ID**

- Every recipe: inputs, outputs, duration.
- Throughput of every means of transport and what happens in a jam.
- Order of calculation per time step. Whether the same plant always delivers
  the same depends on it.
- Unlocks and their costs.

**Assumptions for the playtest**

- The player recognises a jam without reading numbers.
- Rebuilding is a pleasure and does not feel like punishment.
- The factory still runs smoothly at ten times the size. That is also a technical assumption
  and belongs measured early.

**Leave out first:** fluids, power with its own grid, trains, blueprints for copying,
enemies.

## Point-and-click adventure

**Decisions that shape the game**

- Can the player fail or play themselves into a dead end? No (usual).
- How many actions are there? Look and use (usual) · verb bar · one action.
- How does the game help when someone is stuck? Hints in stages that the player calls up
  themselves (usual) · characters give hints · not at all.
- How do the puzzles hang together? Several open strands per section (usual) · one chain.

**What the player must always see**

- What they can do something with. Click targets can be found without searching the screen.
- What they carry and what they last achieved.
- That a wrong combination was understood and rejected, ideally with a
  hint in the rejection.

**Rules that need an ID**

- Every puzzle: preconditions, solution, consequence. The dependency diagram arises from this.
- Every condition that unlocks a room, a dialogue or an item.
- The hint stages per puzzle, word for word.
- What applies after loading a saved game.

**Assumptions for the playtest**

- Every puzzle can be solved with what the player has seen up to then.
- Nobody is stuck longer than the first hint takes.
- The humour still works on the second reading of a rejection.

**Leave out first:** puzzles with time pressure, dexterity sequences, branching
endings, several playable characters.
