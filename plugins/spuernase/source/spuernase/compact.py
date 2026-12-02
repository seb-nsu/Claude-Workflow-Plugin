"""Token-lean text for agents (used by the MCP server).

The library and the CLI return the full envelope (see result.py). An agent needs much less: the text, where it
came from, and how to continue. This module turns an envelope into short Markdown; errors stay compact JSON so
the agent can still branch on error.code. SPUERNASE_MCP_FORMAT=json returns the full envelope as compact JSON.
"""

from __future__ import annotations

import json
import os

SNIPPET = 200  # characters of a search snippet


def _dump(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def _drop_empty(obj):
    if isinstance(obj, dict):
        return {k: _drop_empty(v) for k, v in obj.items() if v not in (None, "", [], {})}
    if isinstance(obj, list):
        return [_drop_empty(v) for v in obj]
    return obj


def _date(value) -> str:
    return str(value)[:10] if value else ""


def _line(*parts) -> str:
    return " · ".join(str(p) for p in parts if p not in (None, "", []))


def _snip(text, n: int = SNIPPET) -> str:
    t = " ".join(str(text or "").split())
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def _error(out: dict) -> str:
    err = dict(out.get("error") or {})
    res = {"ok": False, "op": out.get("op"), "error": err}
    routes = [f"{a.get('route') or a.get('source')}:{a.get('result')}" for a in (out.get("meta") or {}).get("attempts") or []
              if a.get("result") != "ok"]
    if routes:
        res["tried"] = ", ".join(routes)
    return _dump(_drop_empty(res))


def _entries(entries) -> list:
    return [f"- {_line(e.get('title'), _date(e.get('published_at')))}\n  {e.get('url') or ''}" for e in entries or []]


def _read(out: dict) -> str:
    it, meta = out["items"][0], out["meta"]
    head = [f"# {it.get('title') or ''}".rstrip(), it.get("url") or ""]
    info = _line(it.get("author"), _date(it.get("published_at")), f"via {it.get('source')}" if it.get("source") else "",
                 "PARTIAL: only part of the page was readable" if meta.get("partial") else "")
    if info:
        head.append(info)
    body = it.get("text") or ""
    tail = []
    if meta.get("passages"):
        tail.append(f"[matching passages of {meta.get('total_chars')} chars; full text: read without query]")
    elif meta.get("next_offset"):
        tail.append(f"[{meta['total_chars'] - meta['next_offset']} more chars: offset={meta['next_offset']}]")
    if meta.get("query") and meta.get("query_matched") is False:
        tail.append("[no passage matched the query; showing the start]")
    parts = ["\n".join(head), body]
    if it.get("entries") and not body:
        parts.append("\n".join(_entries(it["entries"])))
    if tail:
        parts.append("\n".join(tail))
    return "\n\n".join(p for p in parts if p)


def _research(out: dict) -> str:
    blocks = []
    for n, p in enumerate(out["items"], 1):
        head = f"## [{n}] {p.get('title') or ''}\n{_line(p.get('url'), _date(p.get('published_at')))}"
        blocks.append(f"{head}\n\n{p.get('text') or _snip(p.get('snippet'))}")
    meta = out.get("meta") or {}
    if meta.get("unread"):
        blocks.append("Unread: " + ", ".join(f"{u['url']} ({u['error']})" for u in meta["unread"]))
    if meta.get("other_results"):
        blocks.append("More results:\n" + "\n".join(f"- {r.get('title') or ''}: {r['url']}" for r in meta["other_results"]))
    return "\n\n".join(blocks)


def _hits(out: dict) -> str:
    lines = []
    for n, h in enumerate(out["items"], 1):
        lines.append(f"{n}. {h.get('title') or h.get('url')}")
        lines.append("   " + _line(h.get("url"), _date(h.get("published_at")), ",".join(h.get("sources") or [])))
        if h.get("text"):
            lines.append("   " + _snip(h["text"]))
    return "\n".join(lines)


def _pages(out: dict) -> str:
    blocks = []
    for p in out["items"]:
        info = _line(p.get("url"), _date(p.get("published_at")),
                     f"relevance {p['relevance']}" if p.get("relevance") is not None else "")
        blocks.append(f"## {p.get('title') or ''}\n{info}\n\n{p.get('text') or ''}")
    left = (out.get("meta") or {}).get("queued_unvisited")
    if left:
        blocks.append(f"[{left} more links queued; raise max_pages to continue]")
    return "\n\n".join(blocks)


def _feeds(out: dict) -> str:
    blocks = []
    for f in out["items"]:
        blocks.append("\n".join([f"## {f.get('title') or 'Feed'}\n{f.get('url')}"] + _entries(f.get("entries"))))
    return "\n\n".join(blocks)


def _urls(out: dict) -> str:
    total = (out.get("meta") or {}).get("total")
    lines = [f"{_line(u.get('url'), _date(u.get('published_at')))}" for u in out["items"]]
    if total and total > len(lines):
        lines.append(f"[{total - len(lines)} more URLs; raise limit or use contains]")
    return "\n".join(lines)


_FORMATS = {"read": _read, "research": _research, "search": _hits, "site_search": _hits, "crawl": _pages,
            "feeds": _feeds, "sitemap": _urls}


def for_agent(out: dict) -> str:
    """Short text for an agent. Errors as compact JSON; unknown operations as compact JSON without empty fields."""
    if os.environ.get("SPUERNASE_MCP_FORMAT", "").lower() == "json":
        return _dump(out)
    if not out.get("ok", True):
        return _error(out)
    fn = _FORMATS.get(out.get("op") or "")
    if fn and out.get("items"):
        return fn(out)
    return _dump(_drop_empty({"op": out.get("op"), "items": out.get("items")}))
