# Buyer panel: procedure

Belongs to step 2a in the skill `team-discovery`. Applies only after the human's
approval.

The tool: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/team-discovery/scripts/buyer_panel.py`,
called `PANEL` below. The folder is `docs/discovery/<YYYY-MM-DD>/panel`.

1. **Target customer** as `panel/customer.json` (form: `templates/customer.example.json` in this
   skill): target customer in one sentence, two to four segments with share, income and age,
   four to eight buying behaviours with share, four to eight real objections, optionally
   lines from daily life. Base the profile on what the human knows and on the findings of the
   `trend-researcher`; what is guessed is called an assumption (`A-`). Show the human the profile
   in a few lines and let them correct it: a wrong target customer makes the whole panel
   wrong.
2. **Offer** as `panel/offer.md` (form: `templates/offer.example.md`): three to
   six plain lines a buyer would really see, with the price. Nothing the
   project cannot deliver.
3. **Cards and briefs:** `PANEL create --folder <panel> --customer <panel>/customer.json
   --offer <panel>/offer.md --count 20`, then `PANEL briefs --folder <panel>`.
   The seed is in `cards.json`; the same seed draws the same cards.
4. **Waves:** Per wave one message with one call of `workflow:buyer` per card,
   brief: "Read `<path of the brief>` and follow it exactly. It is your whole brief."
   Wait for the wave before the next one starts.
5. **Rework:** `PANEL check --folder <panel>`, for the missing ones `briefs` once more
   and a wave. If a buyer wrote its JSON into its reply instead of the file,
   store it with `PANEL save --folder <panel> <ID>` (the reply on
   standard input); the script rejects invalid answers. Whoever fails twice drops
   out and is counted as dropped out.
6. **Count:** `PANEL count --folder <panel>` writes `result.md`. The
   `pricing-analyst` evaluates the price answers with `price_range.py`.

**Never answer for a buyer.** The team lead writes and changes no
answer file and no single brief. If an answer is missing, it is missing.

**What the panel proves:** objections and reasons are hints for offer, price and
approach. The buy rate is an upper bound, because language models tend to answer
kindly, and never counts as evidence of demand, only as an assumption (`A-`) with the addition
"simulated". Panel quotes are not customer voices and never appear in advertising or the concept
as such. What the panel suggests, the smallest first step checks with real
people (waiting list, pre-sale, page with price).
