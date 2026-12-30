"""Meta-search: query several engines in parallel and fuse the rankings.

General engines search the whole web (so *every* site is reachable);
vertical providers add depth for communities and APIs. Results are merged
with Reciprocal Rank Fusion and de-duplicated by canonical URL.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional
from urllib.parse import parse_qs, unquote, urlsplit

from bs4 import BeautifulSoup

from . import net, ranking
from .result import (NEED_SETUP, NO_RESULTS, RATE_LIMITED, UPSTREAM_BROKEN, ReachError,
                     Timer, classify, envelope, item)


@dataclass(frozen=True)
class Provider:
    name: str
    kind: str                      # "web" (whole-web engine) or "vertical"
    fn: Callable[..., list]
    description: str
    requires_env: str = ""         # provider is active only when this env var is set
    requires_bin: str = ""         # ... or this executable exists
    domains: tuple = ()            # a --site on one of these routes to this provider
    weight: float = 1.0
    third_party_note: str = ""

    def available(self) -> Optional[str]:
        if self.requires_env and not os.environ.get(self.requires_env):
            return f"set {self.requires_env}"
        if self.requires_bin and not shutil.which(self.requires_bin):
            return f"install {self.requires_bin}"
        if self.third_party_note and os.environ.get("SPUERNASE_NO_THIRD_PARTY") == "1":
            return "disabled by SPUERNASE_NO_THIRD_PARTY"
        return None


# ── language and time filters ──
# opts = {"lang": "de", "days": 7}; every provider maps them to its own parameters where it has any, and search()
# drops dated results older than the cutoff afterwards (undated results stay, marked by published_at = null).
_REGIONS = {"de": ("de-de", "DE"), "en": ("us-en", "US"), "fr": ("fr-fr", "FR"), "es": ("es-es", "ES"),
            "it": ("it-it", "IT"), "nl": ("nl-nl", "NL"), "pl": ("pl-pl", "PL"), "pt": ("pt-pt", "PT"),
            "tr": ("tr-tr", "TR"), "at": ("at-de", "AT"), "ch": ("ch-de", "CH")}


def _lang(opts) -> Optional[str]:
    lang = (opts or {}).get("lang")
    return lang.lower().split("-")[0] if lang else None


def _days(opts) -> Optional[int]:
    d = (opts or {}).get("days")
    return int(d) if d else None


def _since(opts) -> Optional[int]:
    d = _days(opts)
    return int(time.time() - d * 86400) if d else None


def _bucket(days: int, names=("day", "week", "month", "year")) -> str:
    return names[0] if days <= 1 else names[1] if days <= 7 else names[2] if days <= 31 else names[3]


def parse_date(value) -> Optional[float]:
    """Epoch seconds for ISO dates, RFC 822 dates (feeds) and epoch numbers; None if unknown."""
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    v = str(value).strip()
    from datetime import datetime, timezone
    from email.utils import parsedate_to_datetime
    try:
        dt = datetime.fromisoformat(v.replace("Z", "+00:00"))
        return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).timestamp()
    except ValueError:
        pass
    try:
        return parsedate_to_datetime(v).timestamp()
    except (TypeError, ValueError, IndexError):
        pass
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", v)
    if m:
        return datetime(int(m[1]), int(m[2]), int(m[3]), tzinfo=timezone.utc).timestamp()
    return None


def _hit(title, url, snippet=None, source=None, published=None, author=None, **extra) -> dict:
    return item(title=title, url=url, text=snippet, source=source, published_at=published,
                author=author, kind="search_result", **extra)


# ── general web engines ──

def _ddg_url(href: str) -> str:
    if href.startswith("//"):
        href = "https:" + href
    p = urlsplit(href)
    if "duckduckgo.com" in (p.hostname or "") and p.path.startswith("/l/"):
        target = parse_qs(p.query).get("uddg", [""])[0]
        return unquote(target) or href
    return href


_NO_RESULTS = re.compile(r"no results|no pages found|keine ergebnisse|nothing found|did not match any", re.I)


def _checked(name: str, hits: list, html: str) -> list:
    """A full results page that yields nothing and does not say "no results" means the page layout changed."""
    if not hits and len(html) > 3000 and not _NO_RESULTS.search(html):
        raise ReachError(UPSTREAM_BROKEN, f"{name}: the results page was not understood; the parser is probably "
                                          f"outdated (selectors in spuernase/search.py)")
    return hits


def parse_duckduckgo(html: str) -> list:
    soup = BeautifulSoup(html, "lxml")
    out = []
    for res in soup.select("div.result, div.web-result"):
        if "result--ad" in (res.get("class") or []):
            continue
        a = res.select_one("a.result__a")
        if not a or not a.get("href"):
            continue
        url = _ddg_url(a["href"])
        if "duckduckgo.com/y.js" in url:  # ad redirect
            continue
        snip = res.select_one(".result__snippet")
        out.append(_hit(a.get_text(" ", strip=True), url, snip.get_text(" ", strip=True) if snip else None,
                        "duckduckgo"))
    return out


def duckduckgo(query: str, limit: int, timeout: float, opts: Optional[dict] = None) -> list:
    data = {"q": query, "kl": _REGIONS.get(_lang(opts) or "", ("wt-wt",))[0]}
    if _days(opts):
        data["df"] = _bucket(_days(opts), ("d", "w", "m", "y"))
    r = net.fetch("https://html.duckduckgo.com/html/", method="POST", data=data,
                  timeout=timeout, headers={"Referer": "https://html.duckduckgo.com/"})
    text = r.text()
    if "anomaly" in text.lower() and "result__a" not in text:
        raise ReachError(RATE_LIMITED, "DuckDuckGo served a bot challenge", retry_after=300)
    return _checked("duckduckgo", parse_duckduckgo(text), text)[:limit]


def parse_mojeek(html: str) -> list:
    soup = BeautifulSoup(html, "lxml")
    out = []
    for li in soup.select("ul.results-standard > li"):
        a = li.select_one("a.title") or li.select_one("h2 a")
        if not a or not a.get("href"):
            continue
        snip = li.select_one("p.s")
        out.append(_hit(a.get_text(" ", strip=True), a["href"], snip.get_text(" ", strip=True) if snip else None,
                        "mojeek"))
    return out


def mojeek(query: str, limit: int, timeout: float, opts: Optional[dict] = None) -> list:
    params = {"q": query}
    if _lang(opts):
        params["lb"] = _lang(opts)  # language bias; no date filter on the HTML endpoint (post-filtered)
    r = net.fetch("https://www.mojeek.com/search", params=params, timeout=timeout)
    text = r.text()
    return _checked("mojeek", parse_mojeek(text), text)[:limit]


def parse_exa_text(text: str, source: str = "exa") -> list:
    out = []
    for block in re.split(r"\n(?=Title: )", "\n" + text.strip()):
        block = block.strip()
        if not block.startswith("Title:"):
            continue
        fields, body = {}, []
        lines = block.splitlines()
        i = 0
        while i < len(lines):
            m = re.match(r"^(Title|URL|Published( Date)?|Author):\s*(.*)$", lines[i])
            if not m:
                break
            fields[m.group(1).split()[0].lower()] = m.group(3).strip()
            i += 1
        body = [ln for ln in lines[i:] if ln.strip() not in ("Highlights:", "Text:")]
        na = lambda v: None if v in (None, "", "N/A") else v  # noqa: E731
        out.append(_hit(na(fields.get("title")), na(fields.get("url")), "\n".join(body).strip()[:1500] or None,
                        source, na(fields.get("published")), na(fields.get("author"))))
    return out


def exa_mcp(tool: str, arguments: dict, timeout: float) -> str:
    """Call a tool on Exa's free hosted MCP endpoint (no key needed)."""
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": arguments}}
    r = net.fetch("https://mcp.exa.ai/mcp", method="POST", json_body=body, timeout=timeout,
                  headers={"Accept": "application/json, text/event-stream"})
    raw = r.text()
    payloads = [ln[5:].strip() for ln in raw.splitlines() if ln.startswith("data:")] or [raw]
    msg = json.loads(payloads[-1])
    if "error" in msg:
        text = str(msg["error"].get("message", msg["error"]))
        code = RATE_LIMITED if re.search(r"429|rate.?limit|quota|credits", text, re.I) else UPSTREAM_BROKEN
        raise ReachError(code, f"Exa: {text[:200]}", retry_after=600 if code == RATE_LIMITED else None)
    result = msg.get("result") or {}
    text = "\n".join(c.get("text", "") for c in result.get("content", []) if c.get("type") == "text")
    if result.get("isError"):
        raise ReachError(UPSTREAM_BROKEN, f"Exa: {text[:200]}")
    return text


def exa(query: str, limit: int, timeout: float, opts: Optional[dict] = None) -> list:
    return parse_exa_text(exa_mcp("web_search_exa", {"query": query, "numResults": limit}, timeout))[:limit]


def searxng(query: str, limit: int, timeout: float, opts: Optional[dict] = None) -> list:
    base = os.environ["SPUERNASE_SEARXNG_URL"].rstrip("/")
    params = {"q": query, "format": "json"}
    if _lang(opts):
        params["language"] = _lang(opts)
    if _days(opts):
        params["time_range"] = _bucket(_days(opts))
    r = net.fetch(base + "/search", params=params, timeout=timeout)
    return [_hit(x.get("title"), x.get("url"), x.get("content"), "searxng", x.get("publishedDate"),
                 engines=x.get("engines")) for x in r.json().get("results", [])][:limit]


def brave(query: str, limit: int, timeout: float, opts: Optional[dict] = None) -> list:
    params = {"q": query, "count": min(limit, 20)}
    if _lang(opts):
        params["search_lang"] = _lang(opts)
        if _lang(opts) in _REGIONS:
            params["country"] = _REGIONS[_lang(opts)][1]
    if _days(opts):
        params["freshness"] = _bucket(_days(opts), ("pd", "pw", "pm", "py"))
    r = net.fetch("https://api.search.brave.com/res/v1/web/search", params=params,
                  headers={"X-Subscription-Token": os.environ["BRAVE_API_KEY"], "Accept": "application/json"},
                  timeout=timeout)
    return [_hit(x.get("title"), x.get("url"), re.sub("<[^>]+>", "", x.get("description") or ""), "brave",
                 x.get("page_age")) for x in r.json().get("web", {}).get("results", [])][:limit]


# ── vertical providers (public APIs, no key) ──

def wikipedia(query: str, limit: int, timeout: float, opts: Optional[dict] = None) -> list:
    lang = _lang(opts) or os.environ.get("SPUERNASE_WIKI_LANG", "en")
    r = net.fetch(f"https://{lang}.wikipedia.org/w/api.php", timeout=timeout, params={
        "action": "query", "list": "search", "srsearch": query, "srlimit": limit, "format": "json"})
    return [_hit(x["title"], f"https://{lang}.wikipedia.org/wiki/{x['title'].replace(' ', '_')}",
                 re.sub("<[^>]+>", "", x.get("snippet", "")), "wikipedia", x.get("timestamp"))
            for x in r.json().get("query", {}).get("search", [])]


def hackernews(query: str, limit: int, timeout: float, opts: Optional[dict] = None) -> list:
    params = {"query": query, "hitsPerPage": limit, "tags": "story"}
    if _since(opts):
        params["numericFilters"] = f"created_at_i>{_since(opts)}"
    r = net.fetch("https://hn.algolia.com/api/v1/search", params=params, timeout=timeout)
    out = []
    for h in r.json().get("hits", []):
        hn = f"https://news.ycombinator.com/item?id={h['objectID']}"
        out.append(_hit(h.get("title"), h.get("url") or hn, h.get("story_text"), "hackernews", h.get("created_at"),
                        h.get("author"), discussion_url=hn, points=h.get("points"), comments=h.get("num_comments")))
    return out


def reddit(query: str, limit: int, timeout: float, opts: Optional[dict] = None) -> list:
    params = {"q": query, "limit": limit, "sort": "relevance"}
    if _days(opts):
        params["t"] = _bucket(_days(opts), ("day", "week", "month", "year"))
    r = net.fetch("https://www.reddit.com/search.json", params=params, timeout=timeout)
    out = []
    for c in r.json().get("data", {}).get("children", []):
        d = c.get("data", {})
        out.append(_hit(d.get("title"), "https://www.reddit.com" + d.get("permalink", ""), (d.get("selftext") or "")[:800],
                        "reddit", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(d.get("created_utc", 0))),
                        d.get("author"), subreddit=d.get("subreddit"), score=d.get("score"),
                        comments=d.get("num_comments")))
    return out


def github(query: str, limit: int, timeout: float, opts: Optional[dict] = None) -> list:
    headers = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    if _since(opts):
        query += " pushed:>" + time.strftime("%Y-%m-%d", time.gmtime(_since(opts)))
    r = net.fetch("https://api.github.com/search/repositories", params={"q": query, "per_page": limit},
                  headers=headers, timeout=timeout)
    return [_hit(x["full_name"], x["html_url"], x.get("description"), "github", x.get("pushed_at"),
                 x.get("owner", {}).get("login"), stars=x.get("stargazers_count"), language=x.get("language"))
            for x in r.json().get("items", [])]


def stackoverflow(query: str, limit: int, timeout: float, opts: Optional[dict] = None) -> list:
    params = {"order": "desc", "sort": "relevance", "q": query, "site": "stackoverflow", "pagesize": limit}
    if _since(opts):
        params["fromdate"] = _since(opts)
    r = net.fetch("https://api.stackexchange.com/2.3/search/advanced", timeout=timeout, params=params)
    import html as _html
    return [_hit(_html.unescape(x.get("title", "")), x.get("link"), ", ".join(x.get("tags", [])), "stackoverflow",
                 time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(x.get("creation_date", 0))),
                 x.get("owner", {}).get("display_name"), score=x.get("score"), answered=x.get("is_answered"))
            for x in r.json().get("items", [])]


def arxiv(query: str, limit: int, timeout: float, opts: Optional[dict] = None) -> list:
    from .extract import parse_feed
    q = f"all:{query}"
    if _since(opts):
        q += " AND submittedDate:[" + time.strftime("%Y%m%d0000", time.gmtime(_since(opts))) + " TO 299912312359]"
    r = net.fetch("https://export.arxiv.org/api/query", params={"search_query": q, "max_results": limit},
                  timeout=timeout)
    feed = parse_feed(r.content, r.url)
    return [_hit(e["title"], e["url"], e["text"], "arxiv", e["published_at"], e["author"]) for e in feed["entries"]]


def news(query: str, limit: int, timeout: float, opts: Optional[dict] = None) -> list:
    from .extract import parse_feed
    lang = _lang(opts)
    hl = f"{lang}-{_REGIONS[lang][1]}" if lang in _REGIONS else os.environ.get("SPUERNASE_NEWS_LANG", "en-US")
    if _days(opts):
        query += f" when:{_days(opts)}d"
    r = net.fetch("https://news.google.com/rss/search", params={"q": query, "hl": hl, "gl": hl.split("-")[-1],
                                                               "ceid": f"{hl.split('-')[-1]}:{hl.split('-')[0]}"},
                  timeout=timeout)
    feed = parse_feed(r.content, r.url)
    return [_hit(e["title"], e["url"], None, "news", e["published_at"]) for e in feed["entries"][:limit]]


def youtube(query: str, limit: int, timeout: float, opts: Optional[dict] = None) -> list:
    proc = subprocess.run(["yt-dlp", "--flat-playlist", "-J", "--no-warnings", f"ytsearch{limit}:{query}"],
                          capture_output=True, text=True, timeout=timeout)
    if proc.returncode:
        raise ReachError(UPSTREAM_BROKEN, f"yt-dlp: {proc.stderr.strip()[-200:]}")
    data = json.loads(proc.stdout)
    return [_hit(e.get("title"), e.get("url") or f"https://www.youtube.com/watch?v={e.get('id')}",
                 e.get("description"), "youtube", None, e.get("channel") or e.get("uploader"),
                 duration=e.get("duration"), views=e.get("view_count")) for e in data.get("entries", [])]


PROVIDERS: Dict[str, Provider] = {p.name: p for p in [
    Provider("duckduckgo", "web", duckduckgo, "DuckDuckGo HTML endpoint (whole web)"),
    Provider("mojeek", "web", mojeek, "Mojeek independent index (whole web)", weight=0.8),
    Provider("exa", "web", exa, "Exa semantic search via free hosted MCP (whole web)",
             third_party_note="query sent to exa.ai"),
    Provider("searxng", "web", searxng, "Your own SearXNG instance (70+ engines)", requires_env="SPUERNASE_SEARXNG_URL",
             weight=1.2),
    Provider("brave", "web", brave, "Brave Search API (free tier key)", requires_env="BRAVE_API_KEY", weight=1.2),
    Provider("wikipedia", "vertical", wikipedia, "Wikipedia full-text search", domains=("wikipedia.org",), weight=0.7),
    Provider("hackernews", "vertical", hackernews, "Hacker News via Algolia", domains=("news.ycombinator.com",),
             weight=0.7),
    Provider("reddit", "vertical", reddit, "Reddit public JSON search", domains=("reddit.com",), weight=0.7),
    Provider("github", "vertical", github, "GitHub repository search", domains=("github.com",), weight=0.7),
    Provider("stackoverflow", "vertical", stackoverflow, "Stack Overflow via StackExchange API",
             domains=("stackoverflow.com",), weight=0.7),
    Provider("arxiv", "vertical", arxiv, "arXiv papers", domains=("arxiv.org",), weight=0.7),
    Provider("news", "vertical", news, "Google News RSS", weight=0.7),
    Provider("youtube", "vertical", youtube, "YouTube via yt-dlp", requires_bin="yt-dlp", domains=("youtube.com",),
             weight=0.7),
]}

PRESETS = {
    "web": [n for n, p in PROVIDERS.items() if p.kind == "web"],
    "auto": [n for n, p in PROVIDERS.items() if p.kind == "web"] + ["wikipedia"],
    "community": ["reddit", "hackernews", "stackoverflow", "github"],
    "research": ["arxiv", "wikipedia", "exa", "duckduckgo"],
    "news": ["news", "duckduckgo", "hackernews"],
    "all": list(PROVIDERS),
}


def resolve_sources(sources, site: Optional[str] = None) -> List[str]:
    names: List[str] = []
    for tok in (sources if isinstance(sources, list) else str(sources or "auto").split(",")):
        tok = tok.strip().lower()
        if not tok:
            continue
        expanded = PRESETS.get(tok, [tok])
        for n in expanded:
            if n not in PROVIDERS:
                raise ReachError("BAD_INPUT", f"unknown source '{n}'; valid: {', '.join(list(PRESETS) + list(PROVIDERS))}")
            if n not in names:
                names.append(n)
    if site:
        site = site.lower().removeprefix("www.")
        routed = [n for n, p in PROVIDERS.items() if any(site == d or site.endswith("." + d) for d in p.domains)]
        names = [n for n in names if PROVIDERS[n].kind == "web"] + [n for n in routed if n not in names]
    return names


# ── provider health (cool down after rate limits, shared across processes) ──

def _state_path():
    return net.cache_dir() / "provider_state.json"


def _load_state() -> dict:
    try:
        return json.loads(_state_path().read_text())
    except (OSError, ValueError):
        return {}


def _cooldown(name: str) -> Optional[int]:
    until = _load_state().get(name, {}).get("until", 0)
    left = int(until - time.time())
    return left if left > 0 else None


def _mark(name: str, err: Optional[ReachError]) -> None:
    st = _load_state()
    if err is not None and err.code == RATE_LIMITED:
        st[name] = {"until": time.time() + (err.retry_after or 300), "code": err.code}
    elif err is None and name in st:
        st.pop(name)
    else:
        return
    try:
        _state_path().parent.mkdir(parents=True, exist_ok=True)
        _state_path().write_text(json.dumps(st))
    except OSError:
        pass


def fuse(results: Dict[str, list], limit: int, k: int = 60, query: Optional[str] = None) -> list:
    """Reciprocal Rank Fusion with provider weights; merges the same URL and copies of one story.

    With query, hits that share only a common word with it are pushed down (see ranking.py)."""
    merged: Dict[str, dict] = {}
    for name, hits in results.items():
        w = PROVIDERS[name].weight if name in PROVIDERS else 1.0
        for rank, h in enumerate(hits):
            if not h.get("url"):
                continue
            key = net.canonical(h["url"])
            score = w / (k + rank + 1)
            if key not in merged:
                merged[key] = {**h, "sources": [name], "score": score}
            elif name in merged[key]["sources"]:
                continue  # same provider listed it twice
            else:
                m = merged[key]
                m["score"] += score
                m["sources"].append(name)
                for f in ("title", "text", "published_at", "author"):
                    if not m.get(f) and h.get(f):
                        m[f] = h[f]
                if h.get("text") and m.get("text") and len(h["text"]) > len(m["text"]):
                    m["text"] = h["text"]
    if query:
        for m in merged.values():
            if ranking.only_generic(query, m):
                m["score"] *= ranking.GENERIC_FACTOR
    ranked = sorted(merged.values(), key=lambda x: -x["score"])
    ranked = sorted(ranking.merge_stories(ranked, parse_date), key=lambda x: -x["score"])
    for r in ranked:
        r["score"] = round(r["score"] * 1000, 2)
        r["source"] = r["sources"][0]
    return ranked[:limit]


def search(query: str, *, sources="auto", site: Optional[str] = None, limit: int = 10,
           timeout: float = 20, per_source: Optional[int] = None, lang: Optional[str] = None,
           days: Optional[int] = None) -> dict:
    """Meta-search. lang: "de", "en", … (default SPUERNASE_LANG); days: only results of the last N days."""
    timer = Timer()
    query = (query or "").strip()
    if not query:
        return envelope("search", timer=timer, error=ReachError("BAD_INPUT", "query is empty"))
    lang = lang or os.environ.get("SPUERNASE_LANG") or None
    if days is not None and int(days) <= 0:
        return envelope("search", timer=timer, error=ReachError("BAD_INPUT", "days must be at least 1"))
    opts = {"lang": lang, "days": int(days) if days else None}
    try:
        names = resolve_sources(sources, site)
    except ReachError as e:
        return envelope("search", timer=timer, error=e)
    attempts, results, active = [], {}, []
    for n in names:
        why = PROVIDERS[n].available()
        left = _cooldown(n)
        if why:
            attempts.append({"source": n, "result": "skipped", "reason": why})
        elif left:
            attempts.append({"source": n, "result": RATE_LIMITED, "skipped": True, "retry_after_seconds": left})
        else:
            active.append(n)
    if not active:
        return envelope("search", timer=timer, attempts=attempts,
                        error=ReachError(NEED_SETUP, "no search source is available for this request"))
    per = per_source or max(limit, 8)

    def run(n: str):
        p = PROVIDERS[n]
        q = f"{query} site:{site}" if site and p.kind == "web" else query
        return p.fn(q, per, timeout, opts=opts)

    pool = ThreadPoolExecutor(max_workers=min(8, len(active)))
    futures = {pool.submit(run, n): n for n in active}
    done, pending = wait(futures, timeout=timeout + 3)
    for f in done:
        n = futures[f]
        try:
            hits = f.result()
            if site and PROVIDERS[n].kind == "web":
                hits = [h for h in hits if h.get("url") and _on_site(h["url"], site)]
            dropped = 0
            if opts["days"]:
                cutoff = time.time() - opts["days"] * 86400
                kept = [h for h in hits if (parse_date(h.get("published_at")) or cutoff) >= cutoff]
                dropped, hits = len(hits) - len(kept), kept
            results[n] = hits
            attempts.append({"source": n, "result": "ok", "count": len(hits), **({"too_old": dropped} if dropped else {})})
            _mark(n, None)
        except Exception as exc:  # noqa: BLE001
            err = classify(exc)
            attempts.append({"source": n, "result": err.code, "message": err.message})
            _mark(n, err)
    for f in pending:
        attempts.append({"source": futures[f], "result": "TIMEOUT"})
    pool.shutdown(wait=False, cancel_futures=True)
    items = fuse(results, limit, query=query)
    if not items:
        all_failed = not results
        code = UPSTREAM_BROKEN if all_failed else NO_RESULTS
        return envelope("search", timer=timer, attempts=attempts, query=query, site=site,
                        error=ReachError(code, "every source failed" if all_failed else "no results"))
    return envelope("search", items=items, timer=timer, attempts=attempts, query=query, site=site,
                    lang=lang, days=opts["days"])


def _on_site(url: str, site: str) -> bool:
    host = (urlsplit(url).hostname or "").lower()
    site = site.lower().removeprefix("www.").split("/")[0]
    return host == site or host.endswith("." + site)


def list_providers() -> list:
    return [{"name": p.name, "kind": p.kind, "description": p.description,
             "available": p.available() is None, "setup": p.available(),
             "routes_sites": list(p.domains) or None, "privacy": p.third_party_note or None,
             "cooldown_seconds": _cooldown(p.name)} for p in PROVIDERS.values()]
