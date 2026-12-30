"""spuernase command line. Prints exactly one JSON object (or readable text with --text)."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__

MODES = ["strict", "extended", "full", "stealth", "strikt", "erweitert", "voll", "getarnt"]


def _is_utf(stream) -> bool:
    return (getattr(stream, "encoding", None) or "utf-8").lower().replace("-", "").startswith("utf")


def _tolerate_unknown_characters() -> None:
    """Redirected output on Windows uses the system encoding (cp1252), which lacks "→", emojis and most scripts:
    print "?" for them instead of crashing. The encoding itself stays what the receiving program expects."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure") and not _is_utf(stream):
            stream.reconfigure(errors="replace")


def _print(out: dict, as_text: bool) -> int:
    if not as_text:  # outside UTF-8 write \uXXXX, so that no character of the JSON is lost
        json.dump(out, sys.stdout, ensure_ascii=not _is_utf(sys.stdout), indent=1)
        sys.stdout.write("\n")
        return 0 if out.get("ok", True) else 1
    if isinstance(out, dict) and out.get("ok") is False:
        e = out["error"]
        print(f"ERROR {e['code']}: {e['message']}\n→ {e['hint']}")
        return 1
    items = out.get("items", out if isinstance(out, list) else [])
    for i, it in enumerate(items, 1):
        if out.get("op") in ("read",):
            print(f"# {it.get('title') or ''}\n{it.get('url')}\n")
            print(it.get("text") or "")
            nxt = out["meta"].get("next_offset")
            if nxt:
                print(f"\n[… {out['meta']['total_chars'] - nxt} more chars: --offset {nxt}]")
            continue
        src = ",".join(it.get("sources") or [it.get("source") or ""])
        print(f"{i}. {it.get('title') or it.get('name') or ''}")
        if it.get("url"):
            print(f"   {it['url']}  [{src}]")
        if it.get("stars") is not None and out.get("op", "").startswith("github_"):
            gained = f" · +{it['stars_period']} ({it.get('period')})" if it.get("stars_period") else ""
            print(f"   ★ {it['stars']}{gained} · {it.get('language') or '-'}")
        if it.get("text") and out.get("op") != "providers":
            print("   " + (it["text"] or "")[:300].replace("\n", " "))
        if it.get("description"):
            print(f"   {it['description']}  available={it.get('available')} {it.get('setup') or ''}")
    return 0


def main(argv=None) -> int:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--text", action="store_true", default=argparse.SUPPRESS,
                        help="human-readable output instead of JSON")
    common.add_argument("--timeout", type=float, default=argparse.SUPPRESS, help="seconds per request (25)")
    ap = argparse.ArgumentParser(prog="spuernase", parents=[common],
                                 description="Search and read the whole web for AI agents.")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    _add = sub.add_parser
    sub.add_parser = lambda *a, **k: _add(*a, parents=[common], **k)  # type: ignore[method-assign]

    s = sub.add_parser("search", help="meta-search across engines and communities")
    s.add_argument("query")
    s.add_argument("-n", "--limit", type=int, default=10)
    s.add_argument("-s", "--sources", default="auto",
                   help="comma list of providers or presets: auto, web, community, research, news, all")
    s.add_argument("--site", help="restrict to a domain (adds site: and routes to matching providers)")
    s.add_argument("--lang", help="language/region of the results, e.g. de, en, fr (default SPUERNASE_LANG)")
    s.add_argument("--days", type=int, help="only results of the last N days")

    r = sub.add_parser("read", help="read any URL as clean Markdown (HTML, PDF, Office, EPUB, feeds, JSON)")
    r.add_argument("url")
    r.add_argument("--max-chars", type=int, default=30000)
    r.add_argument("--offset", type=int, default=0, help="continue a long document")
    r.add_argument("--no-adapters", action="store_true", help="skip site-specific APIs")
    r.add_argument("--archive", action="store_true", help="read the Wayback Machine copy first")
    r.add_argument("--links", action="store_true", help="include all links found on the page")
    r.add_argument("--mode", choices=MODES,
                   help="strict: no workarounds; extended: AMP + Wayback; full: also Jina (default); "
                        "stealth: also a disguised fetch and browser for bot-protected pages")
    r.add_argument("-q", "--query", help="return only the passages matching this question (within --max-chars)")

    rs = sub.add_parser("research", help="search + read the top results in one call")
    rs.add_argument("query")
    rs.add_argument("--top", type=int, default=5)
    rs.add_argument("-s", "--sources", default="auto")
    rs.add_argument("--site")
    rs.add_argument("--max-chars", type=int, default=3000, help="characters per page")
    rs.add_argument("--lang")
    rs.add_argument("--days", type=int)
    rs.add_argument("--full-pages", action="store_true", help="beginning of each page instead of matching passages")
    rs.add_argument("--mode", choices=MODES)

    ss = sub.add_parser("site-search", help="search inside ANY website (engines + its own search + sitemap)")
    ss.add_argument("site")
    ss.add_argument("query")
    ss.add_argument("-n", "--limit", type=int, default=10)
    ss.add_argument("--no-engines", action="store_true", help="only the site's own search and sitemap")

    c = sub.add_parser("crawl", help="bounded crawl of a site, optionally guided by a query")
    c.add_argument("url")
    c.add_argument("--max-pages", type=int, default=15)
    c.add_argument("--depth", type=int, default=2)
    c.add_argument("-q", "--query")
    c.add_argument("--include", help="regex URLs must match")
    c.add_argument("--exclude", help="regex URLs must not match")
    c.add_argument("--any-site", action="store_true", help="follow links to other domains")
    c.add_argument("--max-chars", type=int, default=4000)
    c.add_argument("--workers", type=int, help="parallel fetches (default SPUERNASE_CRAWL_WORKERS or 4)")

    f = sub.add_parser("feeds", help="discover and read a site's RSS/Atom feeds")
    f.add_argument("url")
    f.add_argument("-n", "--limit", type=int, default=20)

    sm = sub.add_parser("sitemap", help="list a site's URLs from its sitemaps")
    sm.add_argument("site")
    sm.add_argument("-n", "--limit", type=int, default=200)
    sm.add_argument("--contains")

    gt = sub.add_parser("github-trending", help="GitHub Trending: most stars gained today / this week / this month")
    gt.add_argument("-p", "--period", default="weekly", help="daily, weekly or monthly (also: tag, woche, monat)")
    gt.add_argument("-l", "--language", help="programming language, e.g. python")
    gt.add_argument("--spoken", help="spoken language code of the repos, e.g. en, de")
    gt.add_argument("--no-fallback", action="store_true", help="fail instead of using the search API")

    gp = sub.add_parser("github-top", help="repositories with the most stars for a GitHub search")
    gp.add_argument("query", nargs="?", default="stars:>10000", help="GitHub search, e.g. 'topic:llm language:python'")
    gp.add_argument("-n", "--limit", type=int, default=30)
    gp.add_argument("--sort", default="stars", choices=["stars", "forks", "updated", "help-wanted-issues"])

    gr = sub.add_parser("github-rising", help="new repositories (created in the last N days) with the most stars")
    gr.add_argument("--days", type=int, default=7)
    gr.add_argument("--min-stars", type=int, default=20)
    gr.add_argument("-l", "--language")
    gr.add_argument("-n", "--limit", type=int, default=30)

    sub.add_parser("providers", help="list search providers and their status")
    ca = sub.add_parser("cache", help="show the cache, prune it or clear it")
    ca.add_argument("--clear", action="store_true", help="delete every cached response")
    ca.add_argument("--prune", action="store_true", help="apply the age and size limits now")
    ml = sub.add_parser("messlauf", help="measure reading and search against real sites (writes a report)")
    ml.add_argument("--out", default="messlauf", help="directory for messlauf.json and messlauf.md")
    ml.add_argument("--urls", help="file with one URL per line instead of the built-in list")
    ml.add_argument("--no-search", action="store_true", help="skip the search providers")
    ml.add_argument("--quick", action="store_true", help="only the first six pages")
    sub.add_parser("mcp", help="run as an MCP server over stdio")

    a = ap.parse_args(argv)
    _tolerate_unknown_characters()
    t = getattr(a, "timeout", 25.0)
    a.text = getattr(a, "text", False)
    if a.cmd == "search":
        from .search import search
        out = search(a.query, sources=a.sources, site=a.site, limit=a.limit, timeout=t, lang=a.lang, days=a.days)
    elif a.cmd == "read":
        from .core import read
        out = read(a.url, max_chars=a.max_chars, offset=a.offset, timeout=t, use_adapters=not a.no_adapters,
                   archive=a.archive, links=a.links, mode=a.mode,
                   query=a.query)
    elif a.cmd == "research":
        from .core import research
        out = research(a.query, sources=a.sources, site=a.site, top=a.top, max_chars=a.max_chars, timeout=t,
                       mode=a.mode, lang=a.lang, days=a.days, passages=not a.full_pages)
    elif a.cmd == "site-search":
        from .discover import site_search
        out = site_search(a.site, a.query, limit=a.limit, timeout=t, engines=not a.no_engines)
    elif a.cmd == "crawl":
        from .discover import crawl
        out = crawl(a.url, max_pages=a.max_pages, max_depth=a.depth, query=a.query, include=a.include,
                    exclude=a.exclude, same_site=not a.any_site, max_chars=a.max_chars, timeout=t,
                    workers=a.workers)
    elif a.cmd == "feeds":
        from .discover import feeds
        out = feeds(a.url, timeout=t, limit=a.limit)
    elif a.cmd == "sitemap":
        from .discover import sitemap
        out = sitemap(a.site, limit=a.limit, contains=a.contains, timeout=t)
    elif a.cmd == "github-trending":
        from .github_trends import trending
        out = trending(a.period, a.language, a.spoken, timeout=t, fallback=not a.no_fallback)
    elif a.cmd == "github-top":
        from .github_trends import top
        out = top(a.query, limit=a.limit, sort=a.sort, timeout=t)
    elif a.cmd == "github-rising":
        from .github_trends import rising
        out = rising(a.days, min_stars=a.min_stars, language=a.language, limit=a.limit, timeout=t)
    elif a.cmd == "providers":
        from .search import list_providers
        out = {"ok": True, "op": "providers", "items": list_providers()}
    elif a.cmd == "cache":
        from . import net
        info = net.prune_cache(clear=a.clear) if (a.clear or a.prune) else net.cache_stats()
        out = {"ok": True, "op": "cache", "items": [info]}
        if a.text:
            print("\n".join(f"{k}: {v}" for k, v in info.items()))
            return 0
    elif a.cmd == "messlauf":
        from .messlauf import main_args
        main_args(a)
        return 0
    elif a.cmd == "mcp":
        from .mcp_server import main as mcp_main
        mcp_main()
        return 0
    else:  # pragma: no cover
        ap.error("unknown command")
    return _print(out, a.text)


if __name__ == "__main__":
    sys.exit(main())
