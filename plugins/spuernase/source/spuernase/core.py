"""Read any URL with an ordered fallback chain, and combine search + read.

read chain (each step recorded in meta.attempts):
  1. site adapter (structured API, if one matches)       -> optional
  2. direct fetch + generic extraction (HTML/PDF/feed/JSON)
  2b. local browser (renders JavaScript)                  -> if 2 needs JS, looked empty or was refused (bot check)
  3. AMP version of the page (often paywall/JS free)      -> if 2 looked empty/blocked
  4. Jina Reader (renders JavaScript)                     -> if 2 needs JS or was blocked and 2b is not available
  5. Wayback Machine snapshot                             -> if still blocked / gone
Steps 4-5 send the URL to a third party; SPUERNASE_NO_THIRD_PARTY=1 disables them. Step 2b runs on this machine
(spuernase.browser) and is allowed in every mode: it sees only what a normal browser visit sees.

A page that shows only a paywall teaser or a cookie-consent wall (German, English, French, Spanish phrases and
schema.org isAccessibleForFree=false) never counts as content.

Access modes (mode=..., CLI --mode, env SPUERNASE_MODE; German names accepted):
  strict   / strikt     routes 1-2 only; a paywall is reported as ACCESS_DENIED
  extended / erweitert  routes 1-3 and 5: AMP and Wayback, no Jina
  full     / voll       all routes except stealth (default)
  stealth  / getarnt    all routes, plus a disguised fetch (Chrome TLS fingerprint, curl_cffi) and a disguised
                        browser that waits through bot checks (patchright), tried first when the direct fetch is
                        refused or answered with a bot check. Needs the extra "stealth"; never used by crawl.
strict=True / SPUERNASE_STRICT=1 remain as shortcuts for mode="strict".
In every mode a page that still shows only a paywall teaser ends as ACCESS_DENIED.
The route that delivered the text is in items[0].source, the mode in meta.mode.
"""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

from . import adapters, extract, net, office, prepare
from .result import (ACCESS_DENIED, BAD_INPUT, FINAL_CODES, NEED_SETUP, NOT_FOUND, RATE_LIMITED, TIMEOUT, UPSTREAM_BROKEN,
                     ReachError, Timer, classify, envelope, item)

MIN_GOOD_CHARS = 200
#: Files and data: short is fine, and they are no paywall or cookie page
FILE_KINDS = ("structured", "feed", "json", "pdf", *office.KINDS)


def _third_party_ok() -> bool:
    return os.environ.get("SPUERNASE_NO_THIRD_PARTY") != "1"


#: Which workaround routes each access mode may use after the direct fetch.
MODES = {
    "strict": (),                          # adapter + direct only; paywall -> ACCESS_DENIED
    "extended": ("amp", "wayback"),        # also the AMP page and the Wayback Machine
    "full": ("amp", "jina", "wayback"),    # also Jina Reader (renders JavaScript)
    "stealth": ("stealth", "amp", "jina", "wayback"),  # also disguised fetch and browser (bot checks)
}
MODE_ALIASES = {"strikt": "strict", "erweitert": "extended", "voll": "full", "getarnt": "stealth",
                "default": "full"}
THIRD_PARTY_ROUTES = {"jina", "wayback"}


def _direct(url: str, timeout: float, keep_links: bool = False, stealth: bool = False) -> dict:
    r = net.fetch(url, timeout=timeout, stealth=stealth)
    doc = prepare.body(r, keep_links=keep_links)
    doc["final_url"] = r.url
    doc["cached"] = r.from_cache
    return doc


def _jina(url: str, timeout: float) -> dict:
    r = net.fetch("https://r.jina.ai/" + url, timeout=timeout,
                  headers={"Accept": "text/plain", "X-Return-Format": "markdown"})
    body = r.text()
    low = body[:3000].lower()
    if "requiring captcha" in low or "title: just a moment" in low:
        raise ReachError(ACCESS_DENIED, "Jina Reader hit a bot challenge")
    title = None
    for line in body.splitlines()[:5]:
        if line.startswith("Title:"):
            title = line[6:].strip()
    content = body.split("Markdown Content:", 1)[-1].strip()
    return {"kind": "html", "text": content, "meta": {"title": title, "via": "r.jina.ai"}, "final_url": url}


def _wayback(url: str, timeout: float) -> dict:
    avail = net.fetch("https://archive.org/wayback/available", params={"url": url}, timeout=timeout).json()
    snap = (avail.get("archived_snapshots") or {}).get("closest")
    if not snap or not snap.get("available"):
        raise ReachError(NOT_FOUND, "no archived snapshot")
    ts = snap["timestamp"]
    raw = f"https://web.archive.org/web/{ts}id_/{url}"  # id_ = original page without the toolbar
    doc = _direct(raw, timeout)
    doc["meta"]["archived_at"] = ts
    doc["meta"]["via"] = "web.archive.org"
    doc["final_url"] = snap["url"]
    return doc


def _browser(url: str, timeout: float, keep_links: bool = False, stealth: bool = False) -> dict:
    from . import browser

    final, html, blocked = browser.render(url, timeout, stealth=stealth)
    doc = prepare.html(html, final, keep_links=keep_links)
    doc["final_url"] = final
    doc["needs_js"] = False
    if blocked:
        doc["meta"]["blocked_requests"] = len(blocked)
    return doc


def _browser_ready(stealth: bool = False) -> bool:
    from . import browser

    return browser.available(stealth) is None


def _good(doc: dict) -> bool:
    return (len((doc.get("text") or "").strip()) >= MIN_GOOD_CHARS and not doc.get("needs_js")
            and not doc.get("challenge"))


def _wall(doc: Optional[dict]) -> Optional[str]:
    if not doc or doc.get("kind") in FILE_KINDS:
        return None
    return extract.access_wall(doc.get("text") or "", doc.get("meta") or {}, doc.get("final_url") or "")


def resolve_mode(mode: Optional[str] = None, strict: Optional[bool] = None) -> str:
    """Pick the access mode: explicit mode > strict flag > SPUERNASE_MODE > SPUERNASE_STRICT > full."""
    if mode is None and strict:
        mode = "strict"
    if mode is None and strict is None:
        mode = os.environ.get("SPUERNASE_MODE") or ("strict" if os.environ.get("SPUERNASE_STRICT") == "1" else None)
    mode = (mode or "full").strip().lower()
    mode = MODE_ALIASES.get(mode, mode)
    if mode not in MODES:
        raise ReachError(BAD_INPUT, f"unknown mode '{mode}'; valid: {', '.join(MODES)}")
    return mode


def _fail(errors: list, attempts: list, best: Optional[dict]) -> ReachError:
    wall = _wall(best)
    if wall == "paywall":
        final = ReachError(ACCESS_DENIED, "paywall detected; the allowed routes found no full text",
                           hint="Mark the source for manual retrieval or use a legal open-access copy.")
    elif wall == "consent":
        final = ReachError(ACCESS_DENIED, "the page only shows a cookie-consent wall; the allowed routes found no text",
                           hint="Open the page in a browser, or allow more routes with --mode extended/full.")
    else:
        final = next((e for code in (NEED_SETUP, ACCESS_DENIED, NOT_FOUND, TIMEOUT) for e in errors if e.code == code), None)
        final = final or (errors[0] if errors else ReachError(UPSTREAM_BROKEN, "no readable content"))
    final.attempts = attempts
    return final


def read_doc(url: str, *, timeout: float = 25, use_adapters: bool = True, archive: bool = False,
             keep_links: bool = False, strict: Optional[bool] = None,
             mode: Optional[str] = None) -> tuple[dict, list]:
    """Return (doc, attempts). Raises ReachError if every allowed route failed."""
    mode = resolve_mode(mode, strict)
    allowed = set(MODES[mode])
    if not _third_party_ok():
        allowed -= THIRD_PARTY_ROUTES
    if archive and "wayback" not in allowed:
        raise ReachError(BAD_INPUT, f"--archive needs the Wayback route, which mode '{mode}' does not allow")
    url = net.check_url(url)
    attempts: list = []
    best: Optional[dict] = None
    errors: list = []

    def attempt(name, fn):
        nonlocal best
        try:
            doc = fn()
        except Exception as exc:  # noqa: BLE001
            err = classify(exc)
            attempts.append({"route": name, "result": err.code, "message": err.message})
            errors.append(err)
            if err.code in FINAL_CODES:
                err.attempts = attempts
                raise err
            return None
        doc["route"] = name
        doc["mode"] = mode
        wall = _wall(doc)
        ok = (_good(doc) or doc.get("kind") in FILE_KINDS) and not wall
        attempts.append({"route": name, "result": "ok" if ok else (wall or ("bot_check" if doc.get("challenge") else "thin")),
                         "chars": len(doc.get("text") or "")})
        if best is None or len(doc.get("text") or "") > len(best.get("text") or ""):
            best = doc
        return doc if ok else None

    if archive:
        doc = attempt("wayback", lambda: _wayback(url, timeout))
        if doc:
            return doc, attempts
    if use_adapters:
        found = adapters.find(url)
        if found:
            name, fn = found
            doc = attempt(f"adapter:{name}", lambda: fn(url, timeout))
            if doc:
                return doc, attempts
    doc = attempt("direct", lambda: _direct(url, timeout, keep_links))
    if doc:
        return doc, attempts
    refused = (best is None and errors and errors[-1].code in (ACCESS_DENIED, UPSTREAM_BROKEN, TIMEOUT, RATE_LIMITED)
               and not getattr(errors[-1], "preparing", False))
    challenged = best is not None and bool(best.get("challenge"))
    stealth_browser = False
    if "stealth" in allowed and (refused or challenged):
        if net.stealth_available() is None:
            doc = attempt("stealth", lambda: _direct(url, timeout, keep_links, stealth=True))
            if doc:
                return doc, attempts
        if _browser_ready(stealth=True):
            stealth_browser = True
            doc = attempt("stealth-browser", lambda: _browser(url, timeout, keep_links, stealth=True))
            if doc:
                return doc, attempts
        elif net.stealth_available():
            attempts.append({"route": "stealth", "result": "NEED_SETUP",
                             "message": 'install the extra: pip install "spuernase[stealth]"'})
    js_only = best is not None and not _wall(best) and (best.get("needs_js") or not _good(best))
    if (refused or js_only) and not stealth_browser and _browser_ready():
        doc = attempt("browser", lambda: _browser(url, timeout, keep_links))
        if doc:
            return doc, attempts
    amp = (best or {}).get("meta", {}).get("amp") if best else None
    if amp and "amp" in allowed:
        doc = attempt("amp", lambda: _direct(amp, timeout))
        if doc:
            return doc, attempts
    gone = bool(errors) and errors[-1].code == NOT_FOUND and best is None
    if gone and "wayback" in allowed and not archive:
        doc = attempt("wayback", lambda: _wayback(url, timeout))
        if doc:
            return doc, attempts
    if "jina" in allowed:
        doc = attempt("jina", lambda: _jina(url, timeout))
        if doc:
            return doc, attempts
    if "wayback" in allowed and not archive and not gone:
        doc = attempt("wayback", lambda: _wayback(url, timeout))
        if doc:
            return doc, attempts
    if best and (best.get("text") or "").strip() and not _wall(best):
        best["partial"] = True
        return best, attempts
    raise _fail(errors, attempts, best)


def read(url: str, *, max_chars: int = 30000, offset: int = 0, timeout: float = 25,
         use_adapters: bool = True, archive: bool = False, links: bool = False,
         strict: Optional[bool] = None, mode: Optional[str] = None, query: Optional[str] = None) -> dict:
    """Read a URL. With query, only the passages that match it come back (within max_chars), in document order
    and with their position in meta.passages, instead of the text from offset."""
    timer = Timer()
    if offset < 0 or max_chars < 0:
        return envelope("read", timer=timer, error=ReachError(BAD_INPUT, "offset/max_chars must be >= 0"))
    try:
        doc, attempts = read_doc(url, timeout=timeout, use_adapters=use_adapters, archive=archive,
                                 keep_links=links, strict=strict, mode=mode)
    except ReachError as e:
        return envelope("read", timer=timer, error=e, url=url, attempts=getattr(e, "attempts", None))
    text = doc.get("text") or ""
    passages = None
    if query and query.strip():
        from .passages import select

        picked = select(text, query, max_chars=max_chars or 3000)
        chunk, next_offset, passages = picked["text"], None, picked["passages"]
        if not picked["matched"]:
            passages = None
            chunk, next_offset = extract.window(text, 0, max_chars)
    else:
        chunk, next_offset = extract.window(text, offset, max_chars)
    meta = {k: v for k, v in (doc.get("meta") or {}).items() if not k.startswith("_") and v not in (None, [], "")}
    it = item(title=meta.pop("title", None), url=doc.get("final_url") or url, author=meta.pop("author", None),
              published_at=meta.pop("published_at", None), text=chunk, source=doc.get("route"),
              kind=doc.get("kind"), metadata=meta or None, links=doc.get("links"),
              entries=doc.get("entries"))
    return envelope("read", items=[it], timer=timer, attempts=attempts, url=url,
                    total_chars=len(text), offset=offset, next_offset=next_offset,
                    partial=doc.get("partial"), needs_js=doc.get("needs_js") or None,
                    cached=doc.get("cached") or None, mode=doc.get("mode"), query=query or None,
                    passages=passages, query_matched=(passages is not None) if query else None)


def research(query: str, *, sources="auto", site: Optional[str] = None, top: int = 5,
             max_chars: int = 3000, timeout: float = 25, strict: Optional[bool] = None,
             mode: Optional[str] = None, lang: Optional[str] = None, days: Optional[int] = None,
             passages: bool = True) -> dict:
    """Search, then read the top results in parallel: one call, ready-to-cite context.

    By default each page contributes only its passages that match the query (max_chars per page); with
    passages=False the beginning of each page as before."""
    from .search import search

    timer = Timer()
    found = search(query, sources=sources, site=site, limit=max(top * 2, 8), timeout=timeout, lang=lang, days=days)
    if not found["ok"]:
        found["op"] = "research"
        return found
    candidates = found["items"][: top + 3]

    def one(hit):
        out = read(hit["url"], max_chars=max_chars, timeout=timeout, strict=strict, mode=mode,
                   query=query if passages else None)
        if out["ok"]:
            page = out["items"][0]
            page["search_rank"] = candidates.index(hit) + 1
            page["search_sources"] = hit.get("sources")
            page["snippet"] = hit.get("text")
            page["total_chars"] = out["meta"].get("total_chars")
            page["passages"] = out["meta"].get("passages")
            page["truncated"] = out["meta"].get("next_offset") is not None or bool(out["meta"].get("passages"))
            return page, None
        return None, {"url": hit["url"], "error": out["error"]["code"]}

    with ThreadPoolExecutor(max_workers=min(6, len(candidates))) as pool:
        results = list(pool.map(one, candidates))
    pages = [p for p, _ in results if p][:top]
    failed = [f for _, f in results if f]
    if not pages:
        return envelope("research", timer=timer, attempts=found["meta"]["attempts"], query=query,
                        error=ReachError(UPSTREAM_BROKEN, "search worked but no result could be read"),
                        search_results=found["items"])
    return envelope("research", items=pages, timer=timer, attempts=found["meta"]["attempts"], query=query,
                    unread=failed or None,
                    other_results=[{"title": h["title"], "url": h["url"]} for h in found["items"][top:]] or None)
