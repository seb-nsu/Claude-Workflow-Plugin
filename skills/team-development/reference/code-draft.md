# Code draft from outside

Belongs to step 4 in the skill `team-development`.

### With a code draft from outside

If the plan names the capability `code-draft`, and the human has agreed for this package,
a slice runs like this:

1. **Write the brief:** `.../notes/draft-<slice>.md` with the criteria of the slice,
   the test names, the area, the rules from the `CLAUDE.md` and the interfaces that
   must not be changed. As context only the files the slice needs;
   no secrets, no `.env`, no personal data.
2. **Fetch the draft:** call the tool as the plan names it, with the target folder
   `.../draft/<slice>/`. Name the costs and the number beforehand (rule in the blueprint).
3. **Adopt:** `workflow:implementer` gets slice, area and the draft folder as a
   template. It adopts nothing unread: every file is checked against criteria, rules and the
   existing architecture, errors are corrected, what is superfluous is dropped. What
   it changes or discards, it records in its note. Then as above: tests green,
   check commands green.
4. **Check in addition:** in step 5, for these slices, `workflow:code-reviewer` and
   `workflow:ai-generated-code-auditor` also run with the diff.

The draft folder is not committed unless the project asks for it (notes folder
or `.gitignore`). The pull request gets a section "Code draft": tool and
actual model, costs, per slice roughly adopted, changed, discarded. By this
`workflow:retro` measures whether the draft saves time. If the draft is useless, the
`implementer` implements the slice without it; a second draft only after asking.
