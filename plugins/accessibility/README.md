# Accessibility (plugin)

Accessibility supertest after WCAG 2.2 level AA, every finding mapped to EN 301 549
(BFSG). A rule scan with axe-core is combined with scripts that take over a large part of the
otherwise manual check: keyboard, focus, reflow, text spacing, tooltips,
forms, contrast and dark mode. Snapshot comparison and baseline only show what is new.

```
/plugin marketplace add seb-nsu/Claude-Workflow-Plugin
/plugin install accessibility@seb-nsu
```

- Requirement: Node 22.18 or newer; the first run installs Playwright and Chromium.
- The skill `a11y-supertest` guides through scope, automatic check, manual remainder list,
  report and CI. It sets the supertest up as a working copy in the project
  (`barrierefreiheit/`), because pages, states and baseline belong to the project.
- The Workflow plugin uses the supertest via the role `accessibility-auditor` in
  `team-acceptance` and `review-team` when a user interface is affected.

Origin: `source/` is a copy of Accessibility (version and commit in
`source/ORIGIN.json`), fetched with `tools/fetch_tool.py`. Licence MIT, see
`source/LICENSE`. In detail: `source/README.md`. The skill keeps the wording of the original
repository (German); only its section "In the package" is from this package.
