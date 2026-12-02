# Spuernase (plugin)

Web research for Claude Code without API keys, as an MCP server: meta search across search engines
and communities (Reddit, Hacker News, Stack Overflow, GitHub, arXiv, news, YouTube), read any
URL including PDF and feeds, search within a website, crawl via `explore`. Read-only:
no login, no cookies, nothing is posted.

```
/plugin marketplace add seb-nsu/Claude-Workflow-Plugin
/plugin install spuernase@seb-nsu
```

- Requirement: [`uv`](https://docs.astral.sh/uv/). On the first start `uvx` builds Spuernase from
  `source/` in this folder; nothing has to be installed by hand.
- Access mode via `SPUERNASE_MODE`: `full` (default: AMP, Jina, Wayback), `extended` (only AMP
  and Wayback) or `strict` (no detours).
- The Workflow plugin already brings the same server. If `workflow` is on, this
  plugin is not needed; both together start the server twice.
- The skill `spuernase` describes the command line (`spuernase research …`) for the case that
  Spuernase is installed outside of Claude Code.

Origin: `source/` is a copy of the Spuernase source (version and commit in
`source/ORIGIN.json`), fetched with `tools/fetch_spuernase.py`. Licence MIT, see
`source/LICENSE`. The detailed description is in `source/README.md` (German, like the source).
