"""What is popular and what is rising on GitHub.

- trending(period, language): GitHub's Trending page (today / this week / this month) with the
  stars gained in that period. GitHub has no API for it, so the page is parsed. If the page
  cannot be read or parsed, ``rising`` answers instead and ``meta.fallback`` says why.
- top(query): the repositories with the most stars for a search (GitHub search API).
- rising(days): repositories created in the last N days, most stars first. Catches new
  projects that grow fast, also when the Trending page is not reachable. ``stars_period``
  equals ``stars`` there, because every star came in during the window.
- repo(full_name): details of one repository plus the start of its README.

All functions return the usual envelope. Items carry ``full_name``, ``stars``, ``language``,
``topics`` (where GitHub gives them) and, for trending, ``stars_period`` and ``rank``.
Set GITHUB_TOKEN for higher API limits.
"""

from __future__ import annotations

import os
import re
import time
from typing import Optional
from urllib.parse import quote

from bs4 import BeautifulSoup

from . import net
from .result import (BAD_INPUT, FINAL_CODES, NO_RESULTS, ReachError, Timer, classify, envelope, item)

PERIODS = {"daily": "daily", "day": "daily", "heute": "daily", "tag": "daily",
           "weekly": "weekly", "week": "weekly", "woche": "weekly",
           "monthly": "monthly", "month": "monthly", "monat": "monthly"}
PERIOD_DAYS = {"daily": 1, "weekly": 7, "monthly": 30}


def _period(p: Optional[str]) -> str:
    key = (p or "weekly").strip().lower()
    if key not in PERIODS:
        raise ReachError(BAD_INPUT, f"unknown period {p!r}; use daily, weekly or monthly")
    return PERIODS[key]


def _number(s: Optional[str]) -> Optional[int]:
    if not s:
        return None
    m = re.search(r"(\d[\d,.\s]*)(k?)", s.strip().lower())
    if not m:
        return None
    raw = re.sub(r"[,\s]", "", m.group(1))
    try:
        val = float(raw) if m.group(2) else float(raw.replace(".", ""))
    except ValueError:
        return None
    return int(round(val * 1000)) if m.group(2) else int(val)


def _headers() -> dict:
    h = {"Accept": "application/vnd.github+json"}
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok:
        h["Authorization"] = "Bearer " + tok
    return h


def _repo_item(x: dict, source: str, **extra) -> dict:
    return item(title=x.get("full_name"), url=x.get("html_url"), author=(x.get("owner") or {}).get("login"),
                published_at=x.get("created_at"), text=x.get("description"), source=source, kind="repo",
                full_name=x.get("full_name"), stars=x.get("stargazers_count"), forks=x.get("forks_count"),
                language=x.get("language"), topics=x.get("topics") or None,
                license=(x.get("license") or {}).get("spdx_id"), pushed_at=x.get("pushed_at"),
                archived=x.get("archived") or None, **extra)


def parse_trending(html: str, period: str = "weekly") -> list:
    """Turn the HTML of github.com/trending into items. Tolerant of small layout changes."""
    soup = BeautifulSoup(html, "lxml")
    rows = soup.select("article.Box-row") or soup.select("article")
    out = []
    for rank, row in enumerate(rows, 1):
        link = row.select_one("h2 a[href]") or row.select_one("h1 a[href]")
        if not link:
            continue
        path = link["href"].strip().strip("/")
        if path.count("/") != 1:
            continue
        desc = row.select_one("p")
        lang = row.select_one('[itemprop="programmingLanguage"]')
        stars = row.select_one('a[href$="/stargazers"]')
        forks = row.select_one('a[href$="/forks"]') or row.select_one('a[href$="/network/members"]')
        gained = None
        for span in row.find_all("span"):
            t = span.get_text(" ", strip=True).lower()
            if re.search(r"\bstars?\b.*\b(today|this week|this month)\b", t):
                gained = _number(t)
        out.append(item(title=path, url=f"https://github.com/{path}", author=path.split("/")[0],
                        text=desc.get_text(" ", strip=True) if desc else None, source="github-trending",
                        kind="repo", full_name=path, language=lang.get_text(strip=True) if lang else None,
                        stars=_number(stars.get_text(strip=True)) if stars else None,
                        forks=_number(forks.get_text(strip=True)) if forks else None,
                        stars_period=gained, period=period, rank=rank))
    return out


def trending(period: str = "weekly", language: Optional[str] = None, spoken: Optional[str] = None,
             *, timeout: float = 25, fallback: bool = True) -> dict:
    """GitHub Trending for daily, weekly or monthly; falls back to ``rising`` if the page fails."""
    timer = Timer()
    attempts = []
    try:
        p = _period(period)
    except ReachError as e:
        return envelope("github_trending", timer=timer, error=e)
    url = "https://github.com/trending" + (f"/{quote(language.lower())}" if language else "")
    params = {"since": p}
    if spoken:
        params["spoken_language_code"] = spoken
    reason = None
    try:
        r = net.fetch(url, params=params, headers={"Accept": "text/html"}, timeout=timeout, cache_ttl=3600)
        items = parse_trending(r.text(), p)
        attempts.append({"route": "trending-page", "ok": bool(items)})
        if items:
            return envelope("github_trending", items=items, timer=timer, attempts=attempts, period=p,
                            language=language, source="github-trending")
        reason = "trending page had no repositories (layout changed?)"
    except Exception as exc:  # noqa: BLE001 - every failure is reported, then the fallback runs
        err = classify(exc)
        attempts.append({"route": "trending-page", "ok": False, "error": err.code})
        if err.code in FINAL_CODES or not fallback:
            return envelope("github_trending", timer=timer, attempts=attempts, error=err)
        reason = f"trending page not readable: {err.code}"
    if not fallback:
        return envelope("github_trending", timer=timer, attempts=attempts, error=ReachError(NO_RESULTS, reason))
    alt = rising(days=PERIOD_DAYS[p], language=language, timeout=timeout)
    attempts += alt["meta"].get("attempts", [])
    if not alt["ok"]:
        return envelope("github_trending", timer=timer, attempts=attempts,
                        error=ReachError(alt["error"]["code"], alt["error"]["message"]))
    for i, it in enumerate(alt["items"], 1):
        it["period"], it["rank"] = p, i
    return envelope("github_trending", items=alt["items"], timer=timer, attempts=attempts, period=p,
                    language=language, source="github-search", fallback=reason)


def _search(q: str, sort: str, limit: int, timeout: float, source: str, op: str, **meta) -> dict:
    timer = Timer()
    try:
        r = net.fetch("https://api.github.com/search/repositories",
                      params={"q": q, "sort": sort, "order": "desc", "per_page": max(1, min(limit, 100))},
                      headers=_headers(), timeout=timeout, cache_ttl=3600)
        data = r.json()
        items = [_repo_item(x, source) for x in data.get("items", [])]
        attempts = [{"route": "github-search", "ok": True}]
        if not items:
            return envelope(op, timer=timer, attempts=attempts, error=ReachError(NO_RESULTS, f"no repositories for {q!r}"))
        return envelope(op, items=items, timer=timer, attempts=attempts, query=q, total=data.get("total_count"), **meta)
    except Exception as exc:  # noqa: BLE001
        err = classify(exc)
        return envelope(op, timer=timer, attempts=[{"route": "github-search", "ok": False, "error": err.code}], error=err)


def top(query: str = "stars:>10000", *, limit: int = 30, sort: str = "stars", timeout: float = 25) -> dict:
    """Repositories with the most stars for a GitHub search (qualifiers like language:, topic: work)."""
    if sort not in ("stars", "forks", "updated", "help-wanted-issues"):
        return envelope("github_top", error=ReachError(BAD_INPUT, f"unknown sort {sort!r}"))
    q = query if "stars:" in query else f"{query} stars:>100".strip()
    return _search(q, sort, limit, timeout, "github-top", "github_top")


def rising(days: int = 7, *, min_stars: int = 20, language: Optional[str] = None, limit: int = 30,
           timeout: float = 25, now: Optional[float] = None) -> dict:
    """Repositories created in the last ``days`` days, most stars first."""
    since = time.strftime("%Y-%m-%d", time.gmtime((now or time.time()) - max(1, days) * 86400))
    q = f"created:>{since} stars:>={min_stars}" + (f" language:{language}" if language else "")
    out = _search(q, "stars", limit, timeout, "github-rising", "github_rising", days=days)
    for it in out["items"]:  # jünger als das Fenster: alle Sterne kamen in diesem Zeitraum dazu
        if it.get("stars") is not None:
            it["stars_period"] = it["stars"]
    return out


def repo(full_name: str, *, readme_chars: int = 3000, timeout: float = 25) -> dict:
    """One repository: description, stars, topics, licence, dates and the start of its README."""
    timer = Timer()
    m = re.search(r"(?:github\.com/)?([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", full_name.strip())
    if not m:
        return envelope("github_repo", timer=timer, error=ReachError(BAD_INPUT, "expected owner/repo or a GitHub URL"))
    path = f"{m.group(1)}/{m.group(2)}"
    try:
        info = net.fetch(f"https://api.github.com/repos/{path}", headers=_headers(), timeout=timeout,
                         cache_ttl=3600).json()
        readme = None
        try:
            h = dict(_headers(), Accept="application/vnd.github.raw")
            readme = net.fetch(f"https://api.github.com/repos/{path}/readme", headers=h, timeout=timeout,
                               cache_ttl=3600).text()[:max(0, readme_chars)]
        except ReachError:
            pass
        return envelope("github_repo", items=[_repo_item(info, "github", readme=readme)], timer=timer,
                        attempts=[{"route": "github-api", "ok": True}])
    except Exception as exc:  # noqa: BLE001
        err = classify(exc)
        return envelope("github_repo", timer=timer, attempts=[{"route": "github-api", "ok": False, "error": err.code}],
                        error=err)
