"""Sharper search ranking: push down hits that only share a common word with the query, merge copies of one story.

Ideas (rewritten, no code taken) from mvanhorn/last30days-skill, MIT, commit d95277f2d684b4004383158cd71772e82dfd5cdb:
scripts/lib/relevance.py (common words alone do not make a hit relevant) and dedupe.py (near-duplicate titles).
Differs on purpose: hits are pushed down, never dropped, and two titles that each say something the other does not
("steigt" / "sinkt"), or that differ in a number or a negation, are never merged.
"""

from __future__ import annotations

import re
from typing import Optional
from urllib.parse import unquote, urlsplit

from .passages import match, terms, words

GENERIC = set(terms("""
aktuell aktuelle anleitung beispiel beispiele beste besten bester bestes bericht erfahrung erfahrungen erklärung
frage fragen heute jahr kosten kaufen liste meinung meinungen nachrichten neu neue neuen neues neueste preis preise
ratgeber test tests tipp tipps übersicht unterschied vergleich vorteile nachteile
advice best buy compare comparison cost explained example examples guide how latest list new news opinion price
prices rate review reviews tip tips top tutorial update updates use using versus vs year
"""))
GENERIC_FACTOR = 0.25  # below every ordinary hit of one engine, still above nothing
SAME_STORY = 0.7       # share of common title words
MIN_SHARED = 4         # fewer common words say too little
MAX_DAYS_APART = 3     # recurring headlines ("DAX aktuell") are not copies
_AGGREGATORS = {"news.google.com"}  # every hit has this host; the publisher is in the title suffix
_NEGATION = re.compile(r"\b(nicht|kein\w*|ohne|nie|not|no|never|without)\b|n['’]t\b", re.I)


_UMLAUT = {"ä": "ae", "ö": "oe", "ü": "ue"}


def _split(url: str):
    try:
        return urlsplit(url or "")
    except ValueError:  # search engines do return broken addresses
        return urlsplit("")


def _is_generic(term: str) -> bool:
    return term in GENERIC or bool(re.fullmatch(r"(19|20)\d\d", term))


def only_generic(query: str, hit: dict) -> bool:
    """True when the hit shares a common word ("Test") with the query but none of the words that carry the topic.

    A hit that shares no word at all is left alone: it may be a translation or a match by meaning."""
    q = set(terms(query))
    generic = {t for t in q if _is_generic(t)}
    topic = q - generic
    if not generic or not topic:
        return False
    # addresses write "waermepumpe": look for that spelling too
    topic |= {t for t in terms(re.sub("[äöü]", lambda m: _UMLAUT[m[0]], query.lower())) if not _is_generic(t)}
    found = set(words(f"{hit.get('title') or ''} {hit.get('text') or ''} {unquote(_split(hit['url']).path)}"))
    if any(match(t, w) for t in topic for w in found):
        return False
    return any(match(t, w) for t in generic for w in found)


def _host(url: str) -> str:
    return (_split(url).hostname or "").lower().removeprefix("www.")


def _headline(title: str, host: str) -> str:
    """Title without the publisher at the end ("… - Tagesschau")."""
    m = re.match(r"(.+)\s[-–—|·]\s([^-–—|·]+)$", title.strip())
    if not m:
        return title
    if host in _AGGREGATORS or any(len(w) >= 3 and w in host for w in words(m[2])):
        return m[1]
    return title


class _Title:
    def __init__(self, hit: dict, when: Optional[float]):
        self.host = _host(hit.get("url") or "")
        text = _headline(hit.get("title") or "", self.host)
        self.terms = set(terms(text))
        self.numbers = set(re.findall(r"\d+", text))
        self.negated = bool(_NEGATION.search(text))
        self.when = when


def _close(a: str, b: str) -> bool:
    """Same word up to a short ending ("preis", "preise")."""
    return a == b or (min(len(a), len(b)) >= 4 and abs(len(a) - len(b)) <= 2 and (a.startswith(b) or b.startswith(a)))


def _same_story(a: _Title, b: _Title) -> bool:
    if a.host == b.host and a.host not in _AGGREGATORS:
        return False  # one site: forum threads and documentation pages often share a title
    if a.numbers != b.numbers or a.negated != b.negated:
        return False
    if a.when and b.when and abs(a.when - b.when) > MAX_DAYS_APART * 86400:
        return False
    only_a = {x for x in a.terms if not any(_close(x, y) for y in b.terms)}
    only_b = {y for y in b.terms if not any(_close(x, y) for x in a.terms)}
    if only_a and only_b:
        return False
    shared = min(len(a.terms) - len(only_a), len(b.terms) - len(only_b))
    return shared >= MIN_SHARED and shared / (shared + len(only_a) + len(only_b)) >= SAME_STORY


def merge_stories(ranked: list, parse_date) -> list:
    """Fold later copies of a story into the first (best ranked) one; their links stay in "duplicates"."""
    kept, titles = [], []
    for h in ranked:
        t = _Title(h, parse_date(h.get("published_at")))
        first = next((k for k, other in zip(kept, titles) if _same_story(t, other)), None)
        if first is None:
            kept.append(h)
            titles.append(t)
            continue
        first.setdefault("duplicates", []).append({"title": h.get("title"), "url": h["url"]})
        if not set(h["sources"]) & set(first["sources"]):  # another engine agrees; one engine twice is no consensus
            first["score"] += h["score"]
        first["sources"] += [s for s in h["sources"] if s not in first["sources"]]
        for f in ("text", "published_at", "author"):
            if not first.get(f) and h.get(f):
                first[f] = h[f]
    return kept
