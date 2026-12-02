"""Pick the paragraphs of a document that answer a question (BM25, no extra packages).

Agents rarely need a whole page: `research` and `read --query` return only the best passages, in document order,
each with its position, so a quote can be checked against the full text.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter

STOP = set("""
der die das den dem des ein eine einer eines einem einen und oder aber auch als am an auf aus bei bis da dass durch
für gegen hat hatte haben hier im in ist ja kann mit nach nicht noch nur ob oder sich sie sind so über um und uns
unter vom von vor war was wenn werden wie wird wir zu zum zur es er ihr ihre man mehr muss soll wurde wurden
the a an and or but of to in on at for from by with without is are was were be been being it its this that these
those as not no do does did have has had can could should would will what which who how when where why
""".split())

TARGET = 700      # characters per passage (paragraphs are merged or split towards this size)
MIN_PARA = 120


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def terms(s: str) -> list:
    out = []
    for t in re.split(r"[^a-z0-9]+", _norm(s)):
        if len(t) < 2 or t in STOP:
            continue
        out.append(t[:7] if len(t) > 7 else t)  # crude stemming: "kosten", "kostenstelle" share a prefix
    return out


def split(text: str, target: int = TARGET) -> list:
    """Paragraph chunks of about `target` characters as (start, end) offsets into text."""
    TARGET = target  # noqa: N806 - local override of the module default
    spans, start = [], 0
    for m in re.finditer(r"\n\s*\n", text):
        spans.append((start, m.start()))
        start = m.end()
    spans.append((start, len(text)))
    chunks, cur = [], None
    for a, b in spans:
        if not text[a:b].strip():
            continue
        if b - a > TARGET * 2:                     # very long paragraph: cut at sentence ends
            pos = a
            while pos < b:
                end = min(b, pos + TARGET)
                if end < b:
                    cut = max(text.rfind(". ", pos, end), text.rfind("\n", pos, end))
                    end = cut + 1 if cut > pos + TARGET // 2 else end
                if cur:
                    chunks.append(cur)
                    cur = None
                chunks.append((pos, end))
                pos = end
            continue
        if cur and (b - cur[0] <= TARGET or cur[1] - cur[0] < MIN_PARA):
            cur = (cur[0], b)
        else:
            if cur:
                chunks.append(cur)
            cur = (a, b)
    if cur:
        chunks.append(cur)
    return chunks


def select(text: str, query: str, max_chars: int = 3000, k1: float = 1.4, b: float = 0.75,
           context: bool = True) -> dict:
    """Best passages for query within max_chars. Returns {text, passages: [{start, end, score}], coverage}."""
    chunks = split(text, max(200, min(TARGET, max_chars // 2)))
    q = terms(query)
    if not chunks or not q:
        cut = text[:max_chars]
        return {"text": cut, "passages": [{"start": 0, "end": len(cut), "score": 0.0}], "matched": False}
    docs = [Counter(terms(text[a:e])) for a, e in chunks]
    lens = [sum(d.values()) or 1 for d in docs]
    avg = sum(lens) / len(lens)
    n = len(docs)
    df = Counter(t for d in docs for t in set(d))
    qset = list(dict.fromkeys(q))
    scores = []
    for d, ln in zip(docs, lens):
        s = 0.0
        for t in qset:
            if t not in d:
                continue
            idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
            tf = d[t]
            s += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * ln / avg))
        hits = sum(1 for t in qset if t in d)
        scores.append(s * (1 + 0.5 * hits / len(qset)))  # favour passages that cover several query terms
    order = sorted(range(n), key=lambda i: -scores[i])
    if scores[order[0]] <= 0:
        cut = text[:max_chars]
        return {"text": cut, "passages": [{"start": 0, "end": len(cut), "score": 0.0}], "matched": False}
    chosen, used = set(), 0
    for i in order:
        if scores[i] <= 0:
            break
        size = chunks[i][1] - chunks[i][0]
        if used + size > max_chars and chosen:
            continue
        chosen.add(i)
        used += size
        if used >= max_chars:
            break
    if context:  # add the paragraph before a hit when it is short and fits (often the heading or lead-in)
        for i in sorted(chosen):
            j = i - 1
            if j >= 0 and j not in chosen:
                size = chunks[j][1] - chunks[j][0]
                if size < 250 and used + size <= max_chars:
                    chosen.add(j)
                    used += size
    picked = sorted(chosen)
    parts, out = [], []
    for i in picked:
        a, e = chunks[i]
        parts.append(text[a:e].strip())
        out.append({"start": a, "end": e, "score": round(scores[i], 3)})
    # " […] " marks a gap between passages that are not next to each other
    joined = parts[0]
    for prev, cur, part in zip(picked, picked[1:], parts[1:]):
        joined += ("\n\n" if cur == prev + 1 else "\n\n[…]\n\n") + part
    if len(joined) > max_chars:  # one long paragraph or the gap marks: cut at the last sentence end that fits
        cut = max(joined.rfind(". ", 0, max_chars - 1), joined.rfind("\n", 0, max_chars - 1))
        joined = joined[: cut + 1 if cut > max_chars // 2 else max_chars - 1].rstrip() + "…"
    return {"text": joined, "passages": out, "matched": True}
