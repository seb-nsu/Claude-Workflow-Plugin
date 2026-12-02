# Three rules against known failures

<!-- Companion file of the blueprint. The core names the three rules in short form; the full wording is here. -->

1. **Pilot before the second release.** After the first release, nothing more is built
   before people have used it and the pilot has been evaluated. The pilot is a phase
   in the plan, not an item on the list of open tasks. `team-backlog` and
   `team-development` ask about it and stop if it is missing.
2. **Scope by acceptance, not by what can be built.** A release is at most as big as
   the human can check it personally in one week. That more could be built is
   no reason. So that growth becomes visible, `team-backlog` records the scope of every release
   when cutting it as a baseline in `<notes_dir>/scope.md`. Every later
   addition, split or removal is added there as a dated line with a reason.
   `retro` puts baseline and current state side by side.
   The scope includes a release goal in one or two sentences that the human approves as well;
   stories that serve it come first.
3. **Publishable from day one.** No personal data, no real
   domains, no demo data related to real organisations, no secrets in the
   repository. `retro` checks this before every publication.
