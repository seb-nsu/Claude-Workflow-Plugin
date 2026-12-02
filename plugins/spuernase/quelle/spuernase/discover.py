"""Search and explore *any* website, even ones no search engine or adapter covers.

- feeds(url):        RSS/Atom feeds a site advertises or hosts at common paths
- sitemap(site):     URLs from robots.txt / sitemap.xml (index files followed)
- site_search(site, q): fuses (a) web engines with site:, (b) the site's own
                     search via OpenSearch discovery, (c) sitemap/feed matching
- crawl(url):        bounded, robots-respecting, optionally query-guided crawl
"""

from __future__ import annotations

import gzip
import heapq
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Optional
from urllib.parse import quote_plus, urljoin, urlsplit

from bs4 import BeautifulSoup

from . import extract, net
from .passages import select as select_passages
from .passages import terms
from .result import (BAD_INPUT, NO_RESULTS, ReachError, Timer, classify, envelope, item)

_COMMON_FEEDS = ("/feed", "/rss", "/rss.xml", "/feed.xml", "/atom.xml", "/index.xml", "/feed/atom", "/blog/feed")
_SKIP_EXT = re.compile(r"\.(jpg|jpeg|png|gif|webp|svg|ico|css|js|zip|gz|mp4|mp3|woff2?|ttf|exe|dmg)(\?|$)", re.I)


def _root(site: str) -> str:
    site = site.strip()
    if "://" not in site:
        site = "https://" + site
    p = urlsplit(site)
    return f"{p.scheme}://{p.netloc}"


def tokens(s: str) -> list:
    """Same terms as the passage ranking (lower case, no accents, no stop words, crude stemming)."""
    return terms(s)


def relevance(query_tokens: list, *texts: str) -> float:
    if not query_tokens:
        return 0.0
    hay = set()
    for t in texts:
        hay.update(tokens(t or ""))
    hits = sum(1 for q in query_tokens if q in hay or any(h.startswith(q) for h in hay if len(q) >= 4))
    return hits / len(query_tokens)


# ── feeds ──

def find_feeds(url: str, timeout: float = 15) -> list:
    root = _root(url)
    found, seen = [], set()
    try:
        r = net.fetch(url if "://" in url else root, timeout=timeout)
        if extract.sniff_kind(r.content_type, r.content, r.url) == "feed":
            return [{"url": r.url, "title": None, "how": "direct"}]
        soup = BeautifulSoup(r.text(), "lxml")
        for f in extract.metadata(soup, r.url)["feeds"]:
            if f["url"] not in seen:
                seen.add(f["url"])
                found.append({**f, "how": "advertised"})
    except ReachError:
        pass
    if not found:
        def probe(path):
            try:
                r = net.fetch(root + path, timeout=min(timeout, 8), max_bytes=4 * 1024 * 1024)
                if extract.sniff_kind(r.content_type, r.content, r.url) == "feed":
                    return {"url": r.url, "title": None, "how": "common-path"}
            except ReachError:
                return None
            return None
        with ThreadPoolExecutor(max_workers=4) as pool:
            for res in pool.map(probe, _COMMON_FEEDS):
                if res and res["url"] not in seen:
                    seen.add(res["url"])
                    found.append(res)
    return found


def feeds(url: str, *, timeout: float = 15, read_entries: bool = True, limit: int = 20) -> dict:
    timer = Timer()
    try:
        found = find_feeds(url, timeout)
    except ReachError as e:
        return envelope("feeds", timer=timer, error=e)
    if not found:
        return envelope("feeds", timer=timer, error=ReachError(NO_RESULTS, "no RSS/Atom feed found"))
    items = []
    for f in found[:3]:
        entries = []
        if read_entries:
            try:
                r = net.fetch(f["url"], timeout=timeout)
                entries = extract.parse_feed(r.content, r.url)["entries"][:limit]
            except ReachError:
                pass
        items.append(item(title=f.get("title"), url=f["url"], kind="feed", source=f["how"], entries=entries))
    return envelope("feeds", items=items, timer=timer)


# ── sitemaps ──

def _xml(body: bytes):
    from lxml import etree

    if body[:2] == b"\x1f\x8b":
        body = gzip.decompress(body)
    root = etree.fromstring(body, etree.XMLParser(recover=True, resolve_entities=False, no_network=True,
                                                  huge_tree=False))
    if root is None:
        return None
    for el in root.iter():
        if isinstance(el.tag, str) and "}" in el.tag:
            el.tag = el.tag.split("}", 1)[1]
    return root


def sitemap_urls(site: str, *, max_urls: int = 5000, max_files: int = 12, timeout: float = 15) -> list:
    root = _root(site)
    queue = []
    try:
        robots = net.fetch(root + "/robots.txt", timeout=timeout, raise_for_status=False)
        if robots.status < 400:
            queue += [ln.split(":", 1)[1].strip() for ln in robots.text().splitlines()
                      if ln.lower().startswith("sitemap:")]
    except ReachError:
        pass
    queue += [root + "/sitemap.xml", root + "/sitemap_index.xml", root + "/wp-sitemap.xml"]
    seen_files, urls, seen_urls = set(), [], set()
    while queue and len(seen_files) < max_files and len(urls) < max_urls:
        sm = queue.pop(0)
        if sm in seen_files:
            continue
        seen_files.add(sm)
        try:
            r = net.fetch(sm, timeout=timeout, max_bytes=30 * 1024 * 1024)
            doc = _xml(r.content)
        except (ReachError, ValueError, OSError):
            continue
        if doc is None:
            continue
        if doc.tag == "sitemapindex":
            children = [(s.findtext("loc") or "").strip() for s in doc.findall("sitemap")]
            # newest / post-like sitemaps first: they usually hold the content
            children.sort(key=lambda u: (not re.search(r"post|article|news|blog|page", u), u))
            queue = [c for c in children if c] + queue
            continue
        for u in doc.findall("url"):
            loc = (u.findtext("loc") or "").strip()
            if loc and loc not in seen_urls:
                seen_urls.add(loc)
                title = u.findtext("news/title") or u.findtext("image/title")
                urls.append({"url": loc, "lastmod": (u.findtext("lastmod") or "").strip() or None,
                             "title": title})
                if len(urls) >= max_urls:
                    break
        if urls and sm.endswith(("/sitemap.xml",)) and len(seen_files) > 3:
            break
    return urls


def sitemap(site: str, *, limit: int = 200, contains: Optional[str] = None, timeout: float = 15) -> dict:
    timer = Timer()
    try:
        urls = sitemap_urls(site, timeout=timeout)
    except ReachError as e:
        return envelope("sitemap", timer=timer, error=e)
    if contains:
        urls = [u for u in urls if contains.lower() in u["url"].lower()]
    if not urls:
        return envelope("sitemap", timer=timer, error=ReachError(NO_RESULTS, "no sitemap URLs found"))
    urls.sort(key=lambda u: u["lastmod"] or "", reverse=True)
    return envelope("sitemap", timer=timer, total=len(urls),
                    items=[item(url=u["url"], title=u["title"], published_at=u["lastmod"], kind="sitemap_url")
                           for u in urls[:limit]])


# ── the site's own search engine via OpenSearch ──

def opensearch_template(site: str, timeout: float = 12) -> Optional[str]:
    r = net.fetch(_root(site), timeout=timeout)
    osd = extract.metadata(BeautifulSoup(r.text(), "lxml"), r.url).get("opensearch")
    if not osd:
        return None
    doc = _xml(net.fetch(osd, timeout=timeout).content)
    if doc is None:
        return None
    for u in doc.findall("Url"):
        if (u.get("type") or "").startswith("text/html") and u.get("template"):
            return urljoin(osd, u.get("template"))
    return None


def _results_from_page(html: str, base: str, site: str, qtok: list) -> list:
    soup = BeautifulSoup(html, "lxml")
    for t in soup.find_all(["nav", "header", "footer", "aside", "script", "style"]):
        t.decompose()
    host = urlsplit(_root(site)).hostname
    out, seen = [], set()
    for a in soup.find_all("a", href=True):
        href = urljoin(base, a["href"]).split("#")[0]
        p = urlsplit(href)
        text = a.get_text(" ", strip=True)
        if p.hostname != host or href in seen or len(text) < 12 or _SKIP_EXT.search(href):
            continue
        if re.search(r"[?&](q|s|query|search|page)=", href) or p.path in ("", "/"):
            continue
        seen.add(href)
        parent = a.find_parent(["li", "article", "div"])
        snippet = parent.get_text(" ", strip=True)[:300] if parent else None
        out.append({"title": text[:200], "url": href, "text": snippet, "rel": relevance(qtok, text, p.path, snippet)})
    out.sort(key=lambda x: -x["rel"])
    return [x for x in out if x["rel"] > 0] or out[:10]


def site_search(site: str, query: str, *, limit: int = 10, timeout: float = 20,
                engines: bool = True) -> dict:
    """Search inside one website using every route that exists for it."""
    from .search import fuse, search

    timer = Timer()
    if not site or not query.strip():
        return envelope("site_search", timer=timer, error=ReachError(BAD_INPUT, "site and query are required"))
    try:
        net.check_url(_root(site))
    except ReachError as e:
        return envelope("site_search", timer=timer, error=e)
    host = urlsplit(_root(site)).hostname
    qtok = tokens(query)
    attempts, results = [], {}

    def via_engines():
        out = search(query, sources="web", site=host, limit=limit, timeout=timeout)
        if not out["ok"]:
            raise ReachError(out["error"]["code"], out["error"]["message"])
        return out["items"]

    def via_opensearch():
        tpl = opensearch_template(site, timeout=timeout)
        if not tpl:
            raise ReachError(NO_RESULTS, "site advertises no OpenSearch endpoint")
        url = re.sub(r"\{searchTerms\}", quote_plus(query), tpl)
        url = re.sub(r"\{[^}]+\?\}", "", url)
        url = url.replace("{startPage}", "1").replace("{startIndex}", "0").replace("{count}", str(limit))
        r = net.fetch(url, timeout=timeout)
        return [item(title=x["title"], url=x["url"], text=x["text"], kind="search_result", source="site-search")
                for x in _results_from_page(r.text(), r.url, site, qtok)]

    def via_index():
        pool = sitemap_urls(site, timeout=timeout)
        for f in find_feeds(_root(site), timeout)[:2]:
            try:
                r = net.fetch(f["url"], timeout=timeout)
                pool += [{"url": e["url"], "title": e["title"], "lastmod": e["published_at"], "text": e["text"]}
                         for e in extract.parse_feed(r.content, r.url)["entries"] if e.get("url")]
            except ReachError:
                pass
        if not pool:
            raise ReachError(NO_RESULTS, "no sitemap or feed")
        merged: dict = {}
        for u in pool:  # the same URL often sits in the sitemap and the feed: merge, keep the richest
            k = net.canonical(u["url"])
            prev = merged.get(k, {})
            merged[k] = {**u, **{f: v for f, v in prev.items() if v}}
        scored = []
        for u in merged.values():
            rel = relevance(qtok, urlsplit(u["url"]).path.replace("-", " "), u.get("title") or "",
                            (u.get("text") or "")[:500])
            if rel > 0:
                scored.append((rel, u.get("lastmod") or "", u))
        scored.sort(key=lambda x: x[1], reverse=True)   # newest first ...
        scored.sort(key=lambda x: -x[0])                # ... within equal relevance
        return [item(title=u.get("title") or urlsplit(u["url"]).path.strip("/").split("/")[-1].replace("-", " "),
                     url=u["url"], text=u.get("text"), published_at=u.get("lastmod"), kind="search_result",
                     source="sitemap", relevance=round(rel, 2)) for rel, _, u in scored[: limit * 2]]

    routes = {"site-search": via_opensearch, "sitemap": via_index}
    if engines:
        routes = {"engines": via_engines, **routes}
    with ThreadPoolExecutor(max_workers=3) as pool:
        futs = {name: pool.submit(fn) for name, fn in routes.items()}
        for name, f in futs.items():
            try:
                hits = f.result(timeout=timeout * 2)
                results[name] = hits
                attempts.append({"route": name, "result": "ok", "count": len(hits)})
            except Exception as exc:  # noqa: BLE001
                err = classify(exc)
                attempts.append({"route": name, "result": err.code, "message": err.message})
    items = fuse(results, limit)
    if not items:
        return envelope("site_search", timer=timer, attempts=attempts, site=host,
                        error=ReachError(NO_RESULTS, f"nothing found on {host} for this query"))
    return envelope("site_search", items=items, timer=timer, attempts=attempts, site=host, query=query)


# ── crawl ──

def crawl(start_url: str, *, max_pages: int = 15, max_depth: int = 2, query: Optional[str] = None,
          include: Optional[str] = None, exclude: Optional[str] = None, same_site: bool = True,
          max_chars: int = 4000, timeout: float = 15, respect_robots: bool = True,
          time_budget: float = 120, workers: Optional[int] = None) -> dict:
    """Breadth-first (or query-guided best-first) crawl. Returns extracted pages.

    Pages are fetched in parallel (workers, default SPUERNASE_CRAWL_WORKERS or 4); the per-host interval of
    net.fetch still spaces the requests to one host, so a site sees no burst."""
    timer = Timer()
    try:
        start = net.check_url(start_url)
        inc = re.compile(include) if include else None
        exc = re.compile(exclude) if exclude else None
    except (ReachError, re.error) as e:
        return envelope("crawl", timer=timer, error=e if isinstance(e, ReachError) else ReachError(BAD_INPUT, str(e)))
    workers = max(1, min(16, int(workers or os.environ.get("SPUERNASE_CRAWL_WORKERS", "4"))))
    host = urlsplit(start).hostname
    qtok = tokens(query or "")
    heap = [(0.0, 0, 0, start)]
    seen = {net.canonical(start)}
    pages, attempts, counter = [], [], 1
    deadline = time.monotonic() + time_budget

    def visit(url: str):
        if respect_robots and not net.robots_allowed(url):
            return url, None, {"url": url, "result": "robots_disallowed"}
        try:
            r = net.fetch(url, timeout=timeout)
            return url, (r, extract.body_to_doc(r.content, r.content_type, r.url, r.text, keep_links=True)), None
        except Exception as e:  # noqa: BLE001
            return url, None, {"url": url, "result": classify(e).code}

    with ThreadPoolExecutor(max_workers=workers) as pool:
        while heap and len(pages) < max_pages and time.monotonic() < deadline:
            wave = []
            while heap and len(wave) < min(workers, max_pages - len(pages)):
                wave.append(heapq.heappop(heap))
            depth_of = {u: d for _, _, d, u in wave}
            for url, got, note in pool.map(lambda w: visit(w[3]), wave):
                if note:
                    attempts.append(note)
                    continue
                r, doc = got
                depth = depth_of[url]
                text = doc.get("text") or ""
                meta = doc.get("meta") or {}
                rel = (0.6 * relevance(qtok, meta.get("title") or "", urlsplit(r.url).path.replace("-", " "))
                       + 0.4 * relevance(qtok, text[:5000])) if qtok else None
                if len(pages) < max_pages:
                    picked = select_passages(text, query, max_chars=max_chars) if qtok else None
                    shown = picked["text"] if picked and picked["matched"] else extract.window(text, 0, max_chars)[0]
                    pages.append(item(title=meta.get("title"), url=r.url, text=shown,
                                      kind=doc.get("kind"), published_at=meta.get("published_at"), depth=depth,
                                      relevance=round(rel, 2) if rel is not None else None, total_chars=len(text)))
                if depth >= max_depth:
                    continue
                for ln in doc.get("links") or []:
                    u = ln["url"]
                    if _SKIP_EXT.search(u):
                        continue
                    if same_site and urlsplit(u).hostname != host:
                        continue
                    if inc and not inc.search(u):
                        continue
                    if exc and exc.search(u):
                        continue
                    key = net.canonical(u)
                    if key in seen:
                        continue
                    seen.add(key)
                    prio = -relevance(qtok, ln["text"], urlsplit(u).path.replace("-", " ")) if qtok else 0.0
                    heapq.heappush(heap, (prio, counter, depth + 1, u))
                    counter += 1
    if qtok:
        pages.sort(key=lambda p: -(p.get("relevance") or 0))
    if not pages:
        return envelope("crawl", timer=timer, attempts=attempts, error=ReachError(NO_RESULTS, "no page could be read"))
    return envelope("crawl", items=pages, timer=timer, attempts=attempts or None, start=start,
                    queued_unvisited=len(heap), workers=workers)
