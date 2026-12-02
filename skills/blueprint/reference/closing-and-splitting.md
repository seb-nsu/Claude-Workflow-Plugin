<!-- Companion file of the skill blueprint. The core is in ../SKILL.md and always applies. -->

# Blueprint: closing and splitting

**Split instead of half done.** If a story is only partly delivered, the human can
split it: the story keeps its ID with shortened criteria for what is delivered and proven;
the rest becomes a new story with a pointer to the old one ("rest of R1-04"). A split
happens only on the human's decision. Every split is a dated line with reason
and approver in the scope file. Without that decision the unfinished story goes back
into the backlog unsplit. A story of which nothing is delivered is not split.

**Closing a story.** The status note of a story and its line in the section
"Outcome" of a handoff start with exactly one of these words: `Done`,
`Partly done`, `Not done`, `Already done`, `Duplicate`. Then follows the
evidence or the reason, with `Not done` also who decided it. Something blocked has
the form `blocked: <reason>, needs: <what unblocks it>` and is not picked up again
without that unblocking.
