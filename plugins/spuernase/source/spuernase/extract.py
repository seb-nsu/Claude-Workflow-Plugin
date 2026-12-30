"""Turn any fetched resource into clean text + metadata.

Handles HTML (main-content extraction to Markdown), PDF, RSS/Atom, JSON, plain
text and, with the extra "office", Word, Excel, PowerPoint and EPUB files. Works on every site; no per-site rules.
"""

from __future__ import annotations

import io
import json
import os
import re
from typing import Optional
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup, Comment, Tag

from . import office
from .result import UNSUPPORTED, ReachError

_NEG = re.compile(
    r"comment|sidebar|footer|footnote|masthead|nav|menu|breadcrumb|share|social|"
    r"cookie|consent|banner|popup|modal|newsletter|subscribe|related|recommend|promo|"
    r"advert|\bads?\b|sponsor|outbrain|taboola|widget|skip-link|signup|login|paywall",
    re.I)
_POS = re.compile(r"article|body|content|entry|main|page|post|text|blog|story|prose|markdown", re.I)
_DROP_TAGS = ("script", "style", "noscript", "template", "svg", "canvas", "iframe", "form",
              "button", "input", "select", "textarea", "object", "embed")
_LAYOUT_TAGS = ("nav", "footer", "aside")
_FEED_TYPES = ("application/rss+xml", "application/atom+xml", "application/feed+json")


def sniff_kind(content_type: str, body: bytes, url: str = "") -> str:
    ct = content_type or ""
    head = body[:600].lstrip().lower()
    path = urlsplit(url).path.lower()
    if "pdf" in ct or head.startswith(b"%pdf") or (path.endswith(".pdf") and not ct.startswith("text/html")):
        return "pdf"
    if office.is_container(body):  # before the content type: "openxmlformats" contains "xml"
        return office.sniff(body) or "binary"
    if any(t in ct for t in ("rss", "atom")) or (head.startswith(b"<?xml") and (b"<rss" in head or b"<feed" in head)) \
            or head.startswith(b"<rss") or head.startswith(b"<feed"):
        return "feed"
    if "html" in ct or head.startswith(b"<!doctype html") or b"<html" in head:
        return "html"
    if "json" in ct or head[:1] in (b"{", b"["):
        return "json"
    if "xml" in ct or head.startswith(b"<?xml"):
        return "xml"
    if ct.startswith("text/") or not ct:
        return "text"
    return "binary"


# ── HTML ──

def _meta(soup: BeautifulSoup, *names: str) -> Optional[str]:
    for n in names:
        tag = soup.find("meta", attrs={"property": n}) or soup.find("meta", attrs={"name": n}) \
            or soup.find("meta", attrs={"itemprop": n})
        if tag and tag.get("content"):
            return str(tag["content"]).strip()
    return None


def _jsonld(soup: BeautifulSoup) -> list:
    out = []
    for s in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(s.string or s.get_text() or "")
        except (ValueError, TypeError):
            continue
        stack = [data]
        while stack:
            d = stack.pop()
            if isinstance(d, list):
                stack.extend(d)
            elif isinstance(d, dict):
                if "@graph" in d:
                    stack.extend(d["@graph"] if isinstance(d["@graph"], list) else [d["@graph"]])
                out.append(d)
    return out


def _ld_author(objs: list) -> Optional[str]:
    for o in objs:
        a = o.get("author")
        if isinstance(a, list) and a:
            a = a[0]
        if isinstance(a, dict) and a.get("name"):
            return str(a["name"])
        if isinstance(a, str) and a.strip():
            return a.strip()
    return None


def metadata(soup: BeautifulSoup, url: str) -> dict:
    ld = _jsonld(soup)
    title = _meta(soup, "og:title", "twitter:title") or (soup.title.get_text(strip=True) if soup.title else None)
    if not title:
        h1 = soup.find("h1")
        title = h1.get_text(" ", strip=True) if h1 else None
    published = _meta(soup, "article:published_time", "datePublished", "og:published_time",
                      "pubdate", "date", "dc.date", "DC.date.issued")
    if not published:
        published = next((str(o["datePublished"]) for o in ld if o.get("datePublished")), None)
    if not published:
        t = soup.find("time", attrs={"datetime": True})
        published = t["datetime"] if t else None
    canonical_tag = soup.find("link", rel=lambda v: v and "canonical" in v)
    html_tag = soup.find("html")
    feeds = []
    for link in soup.find_all("link", rel=lambda v: v and "alternate" in v):
        if (link.get("type") or "").lower() in _FEED_TYPES and link.get("href"):
            feeds.append({"title": link.get("title"), "url": urljoin(url, link["href"])})
    opensearch = soup.find("link", attrs={"type": "application/opensearchdescription+xml"})
    amp = soup.find("link", rel=lambda v: v and "amphtml" in v)
    oembed = soup.find("link", attrs={"type": "application/json+oembed"})
    # Scholarly pages (publishers, repositories, OJS, DSpace, EPrints) name their PDF here
    pdf = _meta(soup, "citation_pdf_url", "bepress_citation_pdf_url", "eprints.document_url")
    if not pdf:
        pdf_link = soup.find("link", attrs={"type": "application/pdf", "href": True})
        pdf = pdf_link["href"] if pdf_link else None
    return {
        "title": title,
        "description": _meta(soup, "og:description", "description", "twitter:description"),
        "author": _meta(soup, "author", "article:author", "twitter:creator", "parsely-author") or _ld_author(ld),
        "published_at": published,
        "site_name": _meta(soup, "og:site_name", "application-name"),
        "lang": html_tag.get("lang") if isinstance(html_tag, Tag) else None,
        "canonical": urljoin(url, canonical_tag["href"]) if canonical_tag and canonical_tag.get("href") else None,
        "image": _meta(soup, "og:image", "twitter:image"),
        "feeds": feeds,
        "opensearch": urljoin(url, opensearch["href"]) if opensearch and opensearch.get("href") else None,
        "amp": urljoin(url, amp["href"]) if amp and amp.get("href") else None,
        "oembed": urljoin(url, oembed["href"]) if oembed and oembed.get("href") else None,
        "pdf_url": urljoin(url, pdf) if pdf else None,
        "doi": _meta(soup, "citation_doi", "dc.identifier", "DC.identifier", "prism.doi"),
        "jsonld_types": sorted({str(o.get("@type")) for o in ld if o.get("@type")}) or None,
        "_jsonld": ld,
    }


def _attrs(tag: Tag) -> str:
    return " ".join([" ".join(tag.get("class") or []), str(tag.get("id") or ""), str(tag.get("role") or "")])


def _clean(soup: BeautifulSoup) -> None:
    for c in soup.find_all(string=lambda s: isinstance(s, Comment)):
        c.extract()
    for t in soup.find_all(_DROP_TAGS):
        t.decompose()
    for t in soup.find_all(attrs={"hidden": True}):
        t.decompose()
    for t in soup.find_all(style=re.compile(r"display\s*:\s*none", re.I)):
        t.decompose()
    for t in soup.find_all(attrs={"aria-hidden": "true"}):
        t.decompose()


def _link_density(tag: Tag) -> float:
    text = len(tag.get_text(" ", strip=True)) or 1
    links = sum(len(a.get_text(" ", strip=True)) for a in tag.find_all("a"))
    return links / text


def _candidate(soup: BeautifulSoup) -> Tag:
    """Readability-style scoring of the main content block."""
    for sel in ("article", "main", "[role=main]", "[itemprop=articleBody]"):
        found = soup.select(sel)
        found = [f for f in found if len(f.get_text(" ", strip=True)) > 250]
        if len(found) == 1:
            return found[0]
    scores: dict = {}
    for p in soup.find_all(["p", "pre", "td", "li", "blockquote", "h2", "h3"]):
        text = p.get_text(" ", strip=True)
        if len(text) < 25:
            continue
        s = 1 + text.count(",") + min(len(text) // 100, 3)
        parent = p.parent
        grand = parent.parent if isinstance(parent, Tag) else None
        for node, factor in ((parent, 1.0), (grand, 0.5)):
            if not isinstance(node, Tag) or node.name in ("html", "[document]"):
                continue
            if id(node) not in scores:
                base = 0.0
                a = _attrs(node)
                if _NEG.search(a):
                    base -= 25
                if _POS.search(a):
                    base += 25
                if node.name in ("article", "main"):
                    base += 15
                scores[id(node)] = [node, base]
            scores[id(node)][1] += s * factor
    if not scores:
        return soup.body or soup
    best_node, best = None, float("-inf")
    for node, score in scores.values():
        score *= (1 - _link_density(node))
        if score > best:
            best_node, best = node, score
    return best_node or soup.body or soup


def _prune(root: Tag) -> None:
    for t in root.find_all(_LAYOUT_TAGS):
        t.decompose()
    for t in list(root.find_all(True)):
        if getattr(t, "decomposed", False) or t.parent is None:
            continue
        a = _attrs(t)
        if a.strip() and _NEG.search(a) and not _POS.search(a) and t.name not in ("body", "article", "main"):
            if len(t.get_text(" ", strip=True)) < 1500 or _link_density(t) > 0.5:
                t.decompose()


def to_markdown(node: Tag, base_url: str) -> str:
    from markdownify import markdownify

    for a in node.find_all("a", href=True):
        a["href"] = urljoin(base_url, a["href"])
    for img in node.find_all("img"):
        src = img.get("src") or img.get("data-src")
        if src and img.get("alt"):
            img["src"] = urljoin(base_url, src)
        else:
            img.decompose()
    md = markdownify(str(node), heading_style="ATX", bullets="-", strip=["span"])
    md = re.sub(r"\n[ \t]+\n", "\n\n", md)
    md = re.sub(r"\n{3,}", "\n\n", md)
    md = re.sub(r"\[\s*\]\([^)]*\)", "", md)  # empty links
    return md.strip()


def links(soup: BeautifulSoup, base_url: str) -> list:
    out, seen = [], set()
    for a in soup.find_all("a", href=True):
        href = urljoin(base_url, a["href"]).split("#")[0]
        if not href.startswith(("http://", "https://")) or href in seen:
            continue
        seen.add(href)
        out.append({"url": href, "text": a.get_text(" ", strip=True)[:120]})
    return out


_CHALLENGE = re.compile(
    r"<title>\s*(just a moment|attention required|checking your browser|access denied|pardon our interruption|"
    r"please verify you are a human|einen moment)|challenges\.cloudflare\.com/turnstile|/cdn-cgi/challenge-platform/|"
    r"cf-chl-|captcha-delivery\.com|px-captcha|_incapsula_resource|ak-challenge", re.I)


def bot_challenge(html: str) -> bool:
    """True when the page is a bot check (Cloudflare, DataDome, PerimeterX, Imperva, Akamai) and not content."""
    head = (html or "")[:20000]
    if not _CHALLENGE.search(head):
        return False
    visible = re.sub(r"<(script|style)\b.*?</\1>|<[^>]+>", " ", html or "", flags=re.I | re.S)
    return len(visible.split()) < 400  # a real article that merely embeds Turnstile is still content


def extractor_name(name: Optional[str] = None) -> str:
    """builtin (default) or trafilatura (extra "extract"); SPUERNASE_EXTRACTOR sets the default."""
    name = (name or os.environ.get("SPUERNASE_EXTRACTOR") or "builtin").strip().lower()
    return name if name in ("builtin", "trafilatura") else "builtin"


def _trafilatura(html: str, url: str) -> Optional[str]:
    try:
        import trafilatura
    except ImportError:
        return None
    return trafilatura.extract(html, url=url, output_format="markdown", include_links=True, include_tables=True,
                               include_comments=False, include_images=False, favor_recall=True)


def html_to_doc(html: str, url: str, *, keep_links: bool = False, extractor: Optional[str] = None) -> dict:
    if bot_challenge(html):
        return {"kind": "html", "text": "", "meta": {}, "links": None, "needs_js": True, "challenge": True}
    soup = BeautifulSoup(html, "lxml")
    meta = metadata(soup, url)
    all_links = links(soup, url) if keep_links else None
    script_count = len(soup.find_all("script"))
    noscript = " ".join(n.get_text(" ", strip=True) for n in soup.find_all("noscript"))
    text = ""
    if extractor_name(extractor) == "trafilatura":
        text = _trafilatura(html, url) or ""
        if len(text) >= 200:
            meta["extractor"] = "trafilatura"
    if len(text) < 200:
        _clean(soup)
        root = _candidate(soup)
        _prune(root)
        text = to_markdown(root, url)
    if len(text) < 200 and soup.body:
        alt = to_markdown(soup.body, url)
        if len(alt) > len(text):
            text = alt
    if len(text) < 200 and len(noscript) > len(text):
        text = noscript
    needs_js = len(text) < 300 and script_count >= 5
    return {"kind": "html", "text": text, "meta": meta, "links": all_links, "needs_js": needs_js}


# ── other formats ──

def pdf_to_doc(body: bytes, url: str) -> dict:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise ReachError("NEED_SETUP", "pypdf is required for PDFs: pip install pypdf") from exc
    try:
        reader = PdfReader(io.BytesIO(body))
    except Exception as exc:  # noqa: BLE001 - pypdf raises many types on broken files
        raise ReachError("UPSTREAM_BROKEN", f"unreadable PDF: {exc}") from None
    from . import ocr

    texts = []
    for page in reader.pages:
        try:
            texts.append((page.extract_text() or "").strip())
        except Exception:  # noqa: BLE001 - broken pages must not kill the doc
            texts.append("")
    scanned = [i for i, t in enumerate(texts) if len(t) < ocr.MIN_CHARS]
    ocr_pages: list = []
    ocr_note = None
    if scanned:
        ocr_note = ocr.available()
        if ocr_note is None:
            try:
                recognised = ocr.recognise(body, scanned)
            except Exception as exc:  # noqa: BLE001 - OCR is a bonus, never a reason to fail
                recognised, ocr_note = {}, f"OCR failed: {type(exc).__name__}"
            for i, t in recognised.items():
                if len(t) > len(texts[i]):
                    texts[i] = t
                    ocr_pages.append(i + 1)
            if len(scanned) > ocr.max_pages():
                ocr_note = f"OCR limited to {ocr.max_pages()} pages (SPUERNASE_OCR_MAX_PAGES)"
    pages = [f"--- page {i + 1} ---\n{t}" for i, t in enumerate(texts) if t]
    info = reader.metadata or {}
    return {"kind": "pdf", "text": "\n\n".join(pages),
            "meta": {"title": (info.get("/Title") or None), "author": (info.get("/Author") or None),
                     "pages": len(reader.pages), "ocr_pages": ocr_pages or None,
                     "ocr_note": ocr_note if (scanned and not ocr_pages) or ocr_note else None},
            "needs_ocr": not pages}


def _xml_text(el, *names) -> Optional[str]:
    for n in names:
        found = el.find(n)
        if found is not None:
            if found.get("href"):
                return found.get("href")
            if found.text and found.text.strip():
                return found.text.strip()
    return None


def parse_feed(body: bytes, url: str) -> dict:
    from lxml import etree

    parser = etree.XMLParser(recover=True, resolve_entities=False, no_network=True)
    root = etree.fromstring(body, parser)
    if root is None:
        raise ReachError(UNSUPPORTED, "unparseable feed")
    for el in root.iter():  # strip namespaces
        if isinstance(el.tag, str) and "}" in el.tag:
            el.tag = el.tag.split("}", 1)[1]
    entries = root.findall(".//item") or root.findall(".//entry")
    items = []
    for e in entries:
        link = None
        for ln in e.findall("link"):
            if ln.get("href") and ln.get("rel", "alternate") == "alternate":
                link = ln.get("href")
                break
            if ln.text and ln.text.strip():
                link = ln.text.strip()
                break
        summary = _xml_text(e, "encoded", "content", "description", "summary") or ""
        if "<" in summary:
            summary = BeautifulSoup(summary, "lxml").get_text(" ", strip=True)
        items.append({"title": _xml_text(e, "title"), "url": urljoin(url, link) if link else None,
                      "published_at": _xml_text(e, "pubDate", "published", "updated", "date"),
                      "author": _xml_text(e, "creator", "author/name", "author"),
                      "text": summary[:2000] or None})
    title = _xml_text(root, "channel/title", "title")
    text = "\n\n".join(f"- [{i['title']}]({i['url']}) {i['published_at'] or ''}\n  {(i['text'] or '')[:300]}"
                       for i in items)
    return {"kind": "feed", "text": text, "meta": {"title": title, "entries": len(items)}, "entries": items}


def body_to_doc(body: bytes, content_type: str, url: str, text_fn=None, *, keep_links=False) -> dict:
    kind = sniff_kind(content_type, body, url)
    if kind in office.KINDS:
        return office.to_doc(body, kind, url)
    decoded = text_fn() if text_fn else body.decode("utf-8", "replace")
    if kind == "html":
        return html_to_doc(decoded, url, keep_links=keep_links)
    if kind == "pdf":
        return pdf_to_doc(body, url)
    if kind == "feed":
        return parse_feed(body, url)
    if kind == "json":
        try:
            data = json.loads(decoded)
            return {"kind": "json", "text": json.dumps(data, ensure_ascii=False, indent=1)[:500_000],
                    "meta": {}, "data": data}
        except ValueError:
            return {"kind": "text", "text": decoded, "meta": {}}
    if kind in ("text", "xml"):
        return {"kind": kind, "text": decoded, "meta": {}}
    raise ReachError(UNSUPPORTED, f"cannot convert {content_type or 'binary'} to text")


# ── access walls (paywall, cookie consent) ──

_PAYWALL_STRONG = re.compile(
    r"subscribe to (continue|keep) reading|to continue reading,? (please )?(subscribe|sign in|log in)|"
    r"already a subscriber\??|this (article|content) is (only )?(available|reserved) (to|for) subscribers|"
    r"create a free account to (continue|read)|"
    r"jetzt weiterlesen mit|weiterlesen mit (spiegel|z|f|sz|welt|heise|faz|handelsblatt|zeit)\s?\+|"
    r"(um|zum) (diesen artikel )?weiter ?zu ?lesen|diesen artikel (komplett |vollständig )?lesen mit|"
    r"dieser (artikel|beitrag|inhalt) ist (nur |exklusiv )?(für|nur für) (abonnent|abonnement|plus|digital)|"
    r"exklusiv für (abonnent|abonnement|digital-?abonnent|plus-?kund)|"
    r"(sie sind )?bereits abonnent\??|"
    r"lesen sie (jetzt |den ganzen artikel )?mit (unserem|einem) (abo|abonnement|digital)|"
    r"(heise|spiegel|zeit|sz|faz|welt|t-online|rp|wiwo|handelsblatt)\s?(\+|plus)[- ]?(artikel|inhalt|abo)|"
    r"\bz\+ \(abopflichtiger inhalt\)|abopflichtiger inhalt|"
    r"pour continuer à lire|réservé aux abonnés|para seguir leyendo|contenido exclusivo para suscriptores",
    re.I)
_CONSENT = re.compile(
    r"zustimmen und weiter|akzeptieren und weiter|alle akzeptieren|einwilligen und weiter|"
    r"mit werbung (lesen|weiterlesen)|werbefrei lesen|pur[- ]abo|"
    r"wir (verwenden|nutzen) cookies|wir und unsere partner|ihre (privatsphäre|datenschutz)-?einstellungen|"
    r"accept (all|cookies) and continue|we (use|and our partners use) cookies|your privacy choices|"
    r"manage (your )?(cookie|privacy) (settings|preferences)|consent to the use of",
    re.I)
_CONSENT_HOSTS = ("consent.", "myprivacy.", "cmp.", "privacy-mgmt.com", "sourcepoint", "consentmanager")


def access_wall(text: str, meta: Optional[dict] = None, url: str = "") -> Optional[str]:
    """'paywall', 'consent' or None. Conservative: a long text with a subscribe line in the footer is no wall."""
    t = text or ""
    n = len(t)
    for o in (meta or {}).get("_jsonld") or []:
        val = o.get("isAccessibleForFree")
        if str(val).lower() in ("false", "0") and n < 4000:
            return "paywall"
    host = (urlsplit(url).hostname or "").lower()
    if any(h in host for h in _CONSENT_HOSTS):
        return "consent"
    head = t[:6000]
    if n < 3000 and len(_CONSENT.findall(head)) >= 1 and (n < 1500 or len(_CONSENT.findall(head)) >= 2):
        return "consent"
    if _PAYWALL_STRONG.search(t[-2500:] if n > 2500 else t) and n < 6000:
        return "paywall"
    return None


def window(text: str, offset: int, max_chars: int) -> tuple[str, Optional[int]]:
    """Return a slice of text that ends on a paragraph boundary, plus the next offset."""
    if max_chars <= 0 or len(text) - offset <= max_chars:
        return text[offset:], None
    end = offset + max_chars
    cut = text.rfind("\n\n", offset + max_chars // 2, end)
    if cut == -1:
        cut = text.rfind(" ", offset + max_chars // 2, end)
    end = cut if cut > offset else end
    return text[offset:end], end
