# Backlog Check (plugin)

Checks a backlog against fixed rules before stories go into implementation: missing or
uncheckable acceptance criteria, stories that are too large, hidden dependencies, cycles,
possible duplicates and contradictions. Every finding names rule and text passage. Without AI, only
Python's standard library.

```
/plugin marketplace add seb-nsu/Claude-Workflow-Plugin
/plugin install backlog-check@seb-nsu
```

- Requirement: Python 3.11 or newer. Call via `scripts/check_backlog.py`, which loads the
  source from `source/src`; nothing has to be installed.
- The skill `backlog-check` describes the call and how to deal with the findings.
- The Workflow plugin calls the same copy in `team-backlog` and `team-acceptance`. If
  `workflow` is on, this plugin is not needed.

Origin: `source/` is a copy of Backlog-Check (version and commit in
`source/ORIGIN.json`), fetched with `tools/fetch_tool.py`. Licence MIT, see
`source/LICENSE`. Rules and formats are in `source/docs/KONZEPT.md` (German, like the source).
