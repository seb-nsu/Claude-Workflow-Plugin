"""Messlauf: how well does Spürnase do on the real web?

Reads a fixed list of real pages (news with and without paywall, docs, PDFs, JavaScript pages, bot-protected
sites) in the modes full and stealth, compares the built-in extractor with trafilatura, and asks every search
provider a few questions. Writes messlauf.json and messlauf.md. The cache is off for the run.

    spuernase messlauf [--out DIR] [--urls urls.txt] [--no-search] [--quick]
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Optional

from . import core, extract, net
from . import search as search_mod

#: (url, what it tests). Pages that may change; the categories matter, not the single page.
CASES = [
    ("https://en.wikipedia.org/wiki/Rust_(programming_language)", "adapter: Wikipedia"),
    ("https://github.com/python/cpython", "adapter: GitHub"),
    ("https://news.ycombinator.com/item?id=1", "adapter: Hacker News"),
    ("https://stackoverflow.com/questions/231767/what-does-the-yield-keyword-do-in-python", "adapter: StackExchange"),
    ("https://arxiv.org/abs/1706.03762", "adapter: arXiv"),
    ("https://arxiv.org/pdf/1706.03762", "PDF"),
    ("https://docs.python.org/3/library/asyncio-task.html", "documentation"),
    ("https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Cache-Control", "documentation"),
    ("https://www.tagesschau.de/", "news (de)"),
    ("https://www.heise.de/", "news (de)"),
    ("https://www.bbc.com/news", "news (en)"),
    ("https://www.spiegel.de/", "news (de), consent"),
    ("https://www.zeit.de/index", "news (de), consent"),
    ("https://www.faz.net/aktuell/", "news (de), paywall"),
    ("https://www.nytimes.com/", "news (en), paywall"),
    ("https://www.heise.de/rss/heise-atom.xml", "feed"),
    ("https://react.dev/learn", "JavaScript"),
    ("https://medium.com/", "bot protection (Cloudflare)"),
    ("https://www.g2.com/", "bot protection (Cloudflare)"),
    ("https://www.etsy.com/", "bot protection (DataDome)"),
    ("https://www.zillow.com/", "bot protection (PerimeterX)"),
    ("https://www.indeed.com/", "bot protection (Cloudflare)"),
]

QUERIES = ["rust async cancellation", "Wärmepumpe Förderung 2026", "python asyncio taskgroup",
           "vector database benchmark", "EZB Leitzins Entscheidung"]


def _one(url: str, mode: str, timeout: float) -> dict:
    t = time.monotonic()
    out = core.read(url, mode=mode, max_chars=0, timeout=timeout)
    res = {"mode": mode, "ok": out["ok"], "seconds": round(time.monotonic() - t, 1),
           "routes": " > ".join(f"{a.get('route')}:{a.get('result')}" for a in out["meta"].get("attempts") or [])}
    if out["ok"]:
        it = out["items"][0]
        res.update(source=it.get("source"), chars=len(it.get("text") or ""), partial=out["meta"].get("partial"))
    else:
        res.update(error=out["error"]["code"], message=out["error"]["message"][:160])
    return res


def _extractors(url: str, timeout: float) -> Optional[dict]:
    """Characters from the built-in extractor and from trafilatura on the same HTML (direct fetch only)."""
    try:
        r = net.fetch(url, timeout=timeout)
    except Exception:  # noqa: BLE001
        return None
    if extract.sniff_kind(r.content_type, r.content, r.url) != "html":
        return None
    html = r.text()
    out = {}
    for name in ("builtin", "trafilatura"):
        doc = extract.html_to_doc(html, r.url, extractor=name)
        used = doc["meta"].get("extractor", "builtin") if name == "trafilatura" else "builtin"
        out[name] = {"chars": len(doc.get("text") or ""), "used": used,
                     "start": " ".join((doc.get("text") or "").split())[:120]}
    return out


def _search(timeout: float) -> list:
    rows = []
    for q in QUERIES:
        out = search_mod.search(q, sources="all", limit=10, timeout=timeout)
        for a in out["meta"].get("attempts") or []:
            rows.append({"query": q, "source": a.get("source"), "result": a.get("result"),
                         "count": a.get("count"), "message": (a.get("message") or a.get("reason") or "")[:120]})
    return rows


def run(out_dir: str = "messlauf", urls: Optional[list] = None, with_search: bool = True,
        quick: bool = False, timeout: float = 25) -> dict:
    cases = [(u, "own list") for u in urls] if urls else CASES
    if quick:
        cases = cases[:6]
    old_ttl, net.CACHE_TTL = net.CACHE_TTL, 0
    modes = ["full"] + (["stealth"] if net.stealth_available() is None else [])
    started = time.strftime("%Y-%m-%d %H:%M")
    pages = []
    try:
        for url, what in cases:
            row = {"url": url, "what": what, "runs": [_one(url, m, timeout) for m in modes]}
            row["extractors"] = _extractors(url, timeout)
            pages.append(row)
        searches = _search(timeout) if with_search else []
    finally:
        net.CACHE_TTL = old_ttl
    report = {"started": started, "modes": modes, "stealth": net.stealth_available() or "available",
              "pages": pages, "search": searches}
    path = Path(out_dir)
    path.mkdir(parents=True, exist_ok=True)
    (path / "messlauf.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    (path / "messlauf.md").write_text(markdown(report), encoding="utf-8")
    return report


def markdown(report: dict) -> str:
    lines = [f"# Messlauf {report['started']}", "", f"Modi: {', '.join(report['modes'])}. "
             f"Stealth: {report['stealth']}.", "", "## Seiten", "",
             "| Seite | Art | " + " | ".join(report["modes"]) + " |", "|---|---|" + "---|" * len(report["modes"])]
    for p in report["pages"]:
        cells = []
        for r in p["runs"]:
            cells.append(f"{r['source']} {r['chars']} Z." + (" (teilweise)" if r.get("partial") else "")
                         if r["ok"] else f"✗ {r['error']}")
        lines.append(f"| {p['url']} | {p['what']} | " + " | ".join(cells) + " |")
    ok = {m: sum(1 for p in report["pages"] for r in p["runs"] if r["mode"] == m and r["ok"]) for m in report["modes"]}
    lines += ["", "Gelesen: " + ", ".join(f"{m} {n}/{len(report['pages'])}" for m, n in ok.items())]
    ext = [p for p in report["pages"] if p.get("extractors")]
    if ext:
        lines += ["", "## Extraktoren (Zeichen)", "", "| Seite | eigener | trafilatura |", "|---|---|---|"]
        for p in ext:
            e = p["extractors"]
            lines.append(f"| {p['url']} | {e['builtin']['chars']} | {e['trafilatura']['chars']}"
                         + ("" if e["trafilatura"]["used"] == "trafilatura" else " (Rückfall)") + " |")
    if report["search"]:
        lines += ["", "## Suche", "", "| Quelle | ok | Treffer gesamt | Fehler |", "|---|---|---|---|"]
        by: dict = {}
        for r in report["search"]:
            b = by.setdefault(r["source"], {"ok": 0, "n": 0, "hits": 0, "err": set()})
            b["n"] += 1
            if r["result"] == "ok":
                b["ok"] += 1
                b["hits"] += r.get("count") or 0
            else:
                b["err"].add(str(r["result"]))
        for name, b in sorted(by.items()):
            lines.append(f"| {name} | {b['ok']}/{b['n']} | {b['hits']} | {', '.join(sorted(b['err']))} |")
    return "\n".join(lines) + "\n"


def main_args(a) -> dict:
    urls = None
    if a.urls:
        urls = [u.strip() for u in Path(a.urls).read_text(encoding="utf-8").splitlines() if u.strip() and not u.startswith("#")]
    rep = run(a.out, urls=urls, with_search=not a.no_search, quick=a.quick, timeout=getattr(a, "timeout", 25.0))
    print(markdown(rep))
    return {"ok": True, "op": "messlauf", "items": [{"dir": os.path.abspath(a.out)}]}
