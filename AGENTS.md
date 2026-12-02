# Agents working on this repository

This file is for Codex, Cursor and other programs that read `AGENTS.md`. The rules for working on
this repository are in [`CLAUDE.md`](CLAUDE.md); read it first and follow it. The same check applies:

```
python3 tools/team_overview.py --check && python3 tools/ports.py && python3 -m unittest discover -s tools -p "test_*.py" && python3 -m unittest discover -s plugins/daily/tests -p "test_*.py"
```

How to use the plugins in Codex and Cursor: README, "In other agent programs".
