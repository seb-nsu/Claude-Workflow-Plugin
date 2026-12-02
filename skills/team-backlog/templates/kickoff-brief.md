## <Work package or release>: <short name>

```
Read CLAUDE.md, <concept or specification> and <work packages> completely.
Implement <work package> with the skill /workflow:team-development.

Stories: <IDs>
Order: 1. <…>, 2. <…>, 3. <…>
Affected areas: <modules or folders>
Do not touch: <shared paths, generated files, other areas>

Existing tests and golden cases must stay green without changing the expected values.
Work on the branch <release/n-short-name>.
Stop when all automatically checkable acceptance criteria are met and the project's
check commands are green. Then open a pull request against main with the
acceptance criteria as a checklist; mark manual criteria as open.
```

Brief the next package only when the pull request of this package has been accepted
(`workflow:team-acceptance`) and merged.
