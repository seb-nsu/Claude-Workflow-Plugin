"""Optional site adapters: richer, structured reads for sites whose public
pages are hard to scrape but which expose public APIs (comments, transcripts,
threads). Every adapter is an *enhancement*: when it fails, ``read`` falls
back to the generic extractor, so no site depends on an adapter.
"""

from __future__ import annotations

import html as _html
import os
import re
import shutil
import subprocess
import tempfile
from typing import Callable, List, Optional, Tuple
from urllib.parse import parse_qs, quote, urlsplit

from bs4 import BeautifulSoup

from . import net
from .result import NOT_FOUND, UPSTREAM_BROKEN, ReachError


def _host(url: str) -> str:
    h = (urlsplit(url).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def _strip_html(s: Optional[str]) -> str:
    if not s:
        return ""
    if "<" not in s:
        return _html.unescape(s)
    from .extract import to_markdown
    soup = BeautifulSoup(s, "lxml")
    return to_markdown(soup.body or soup, "")


def _doc(text: str, **meta) -> dict:
    return {"kind": "structured", "text": text.strip(), "meta": {k: v for k, v in meta.items() if v is not None}}


def _ts(epoch) -> Optional[str]:
    import time
    try:
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(int(epoch)))
    except (TypeError, ValueError):
        return None


# ── Reddit ──
def reddit(url: str, timeout: float) -> dict:
    p = urlsplit(url)
    if not re.search(r"/comments/[a-z0-9]+", p.path) and _host(url) != "redd.it":
        raise ReachError(UPSTREAM_BROKEN, "not a reddit post")
    api = f"https://www.reddit.com{p.path.rstrip('/')}.json" if _host(url) != "redd.it" else \
        f"https://www.reddit.com/comments/{p.path.strip('/')}.json"
    data = net.fetch(api, params={"limit": 60, "raw_json": 1, "sort": "top"}, timeout=timeout).json()
    post = data[0]["data"]["children"][0]["data"]
    lines = [f"# {post['title']}", f"r/{post['subreddit']} · u/{post.get('author')} · {post.get('score')} points · "
             f"{post.get('num_comments')} comments", ""]
    if post.get("selftext"):
        lines += [post["selftext"], ""]
    if post.get("url") and not post.get("is_self"):
        lines += [f"Link: {post['url']}", ""]
    lines.append("## Comments")

    def walk(children, depth):
        for c in children:
            if c.get("kind") != "t1":
                continue
            d = c["data"]
            body = (d.get("body") or "").replace("\n", "\n" + "  " * depth + "  ")
            lines.append(f"{'  ' * depth}- **u/{d.get('author')}** ({d.get('score')}): {body}")
            if depth < 3 and isinstance(d.get("replies"), dict):
                walk(d["replies"]["data"]["children"][:8], depth + 1)
    walk(data[1]["data"]["children"][:40], 0)
    return _doc("\n".join(lines), title=post["title"], author=post.get("author"),
                published_at=_ts(post.get("created_utc")), site_name="Reddit")


# ── Hacker News ──
def hackernews(url: str, timeout: float) -> dict:
    ids = parse_qs(urlsplit(url).query).get("id")
    if not ids:
        raise ReachError(UPSTREAM_BROKEN, "no item id")
    d = net.fetch(f"https://hn.algolia.com/api/v1/items/{int(ids[0])}", timeout=timeout).json()
    lines = [f"# {d.get('title') or 'HN item'}", f"by {d.get('author')} · {d.get('points')} points",
             f"Link: {d['url']}" if d.get("url") else "", _strip_html(d.get("text")), "", "## Comments"]
    count = 0

    def walk(children, depth):
        nonlocal count
        for c in children:
            if count >= 150 or not c.get("text"):
                continue
            count += 1
            lines.append(f"{'  ' * depth}- **{c.get('author')}**: {_strip_html(c['text'])[:2000]}".replace("\n", " "))
            if depth < 4:
                walk(c.get("children", []), depth + 1)
    walk(d.get("children", []), 0)
    return _doc("\n".join(lines), title=d.get("title"), author=d.get("author"),
                published_at=d.get("created_at"), site_name="Hacker News")


# ── GitHub ──
def _gh(path: str, timeout: float, raw: bool = False):
    headers = {"Accept": "application/vnd.github.raw" if raw else "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    r = net.fetch("https://api.github.com" + path, headers=headers, timeout=timeout)
    return r.text() if raw else r.json()


def github(url: str, timeout: float) -> dict:
    parts = [x for x in urlsplit(url).path.split("/") if x]
    if len(parts) < 2:
        raise ReachError(UPSTREAM_BROKEN, "not a repository URL")
    owner, repo = parts[0], parts[1].removesuffix(".git")
    if len(parts) >= 4 and parts[2] in ("issues", "pull") and parts[3].isdigit():
        n = parts[3]
        issue = _gh(f"/repos/{owner}/{repo}/issues/{n}", timeout)
        comments = _gh(f"/repos/{owner}/{repo}/issues/{n}/comments?per_page=100", timeout)
        lines = [f"# {issue['title']} (#{n})", f"{owner}/{repo} · {issue['state']} · by {issue['user']['login']}", "",
                 issue.get("body") or "", "", f"## Comments ({len(comments)})"]
        lines += [f"\n**{c['user']['login']}** ({c['created_at']}):\n{c.get('body') or ''}" for c in comments]
        return _doc("\n".join(lines), title=issue["title"], author=issue["user"]["login"],
                    published_at=issue.get("created_at"), site_name="GitHub")
    if len(parts) >= 5 and parts[2] == "blob":
        ref, path = parts[3], "/".join(parts[4:])
        text = _gh(f"/repos/{owner}/{repo}/contents/{quote(path)}?ref={quote(ref)}", timeout, raw=True)
        return _doc(f"# {path}\n\n```\n{text}\n```" if not path.endswith(".md") else text,
                    title=f"{owner}/{repo}: {path}", site_name="GitHub")
    if len(parts) == 2:
        info = _gh(f"/repos/{owner}/{repo}", timeout)
        try:
            readme = _gh(f"/repos/{owner}/{repo}/readme", timeout, raw=True)
        except ReachError:
            readme = "(no README)"
        head = (f"# {info['full_name']}\n{info.get('description') or ''}\n\n"
                f"★ {info.get('stargazers_count')} · forks {info.get('forks_count')} · "
                f"{info.get('language')} · license {(info.get('license') or {}).get('spdx_id')} · "
                f"pushed {info.get('pushed_at')} · open issues {info.get('open_issues_count')}\n"
                f"topics: {', '.join(info.get('topics') or [])}\n\n---\n\n")
        return _doc(head + readme, title=info["full_name"], author=owner, published_at=info.get("created_at"),
                    site_name="GitHub", stars=info.get("stargazers_count"))
    raise ReachError(UPSTREAM_BROKEN, "GitHub URL type handled generically")


# ── Wikipedia ──
def wikipedia(url: str, timeout: float) -> dict:
    p = urlsplit(url)
    if not p.path.startswith("/wiki/"):
        raise ReachError(UPSTREAM_BROKEN, "not an article")
    title = p.path[len("/wiki/"):]
    d = net.fetch(f"{p.scheme}://{p.hostname}/w/api.php", timeout=timeout, params={
        "action": "query", "prop": "extracts|info", "explaintext": 1, "titles": title.replace("_", " "),
        "redirects": 1, "format": "json", "inprop": "url"}).json()
    page = next(iter(d["query"]["pages"].values()))
    if "missing" in page:
        raise ReachError(NOT_FOUND, "no such article")
    text = re.sub(r"^(=+)\s*(.*?)\s*=+$", lambda m: "#" * len(m.group(1)) + " " + m.group(2),
                  page.get("extract", ""), flags=re.M)
    return _doc(f"# {page['title']}\n\n{text}", title=page["title"], site_name="Wikipedia",
                published_at=page.get("touched"))


# ── YouTube ──
def _vtt_to_text(vtt: str) -> str:
    out, last = [], None
    for line in vtt.splitlines():
        line = re.sub(r"<[^>]+>", "", line).strip()
        if not line or "-->" in line or line.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")) or line.isdigit():
            continue
        if line != last:
            out.append(line)
        last = line
    return " ".join(out)


def youtube(url: str, timeout: float) -> dict:
    meta = net.fetch("https://www.youtube.com/oembed", params={"url": url, "format": "json"}, timeout=timeout).json()
    lines = [f"# {meta.get('title')}", f"Channel: {meta.get('author_name')}", ""]
    transcript = None
    if shutil.which("yt-dlp"):
        langs = os.environ.get("SPUERNASE_SUB_LANGS", "en.*,de.*,orig")
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                ["yt-dlp", "--skip-download", "--write-subs", "--write-auto-subs", "--sub-langs", langs,
                 "--sub-format", "vtt", "--no-warnings", "-o", os.path.join(tmp, "v.%(ext)s"),
                 "--print-to-file", "%(description)s", os.path.join(tmp, "desc.txt"), url],
                capture_output=True, text=True, timeout=max(timeout, 60))
            vtts = sorted(f for f in os.listdir(tmp) if f.endswith(".vtt"))
            if vtts:
                with open(os.path.join(tmp, vtts[0]), encoding="utf-8", errors="replace") as fh:
                    transcript = _vtt_to_text(fh.read())
            desc = os.path.join(tmp, "desc.txt")
            if os.path.exists(desc):
                lines += ["## Description", open(desc, encoding="utf-8", errors="replace").read().strip(), ""]
            if proc.returncode and not vtts:
                lines.append(f"(yt-dlp: {proc.stderr.strip()[-200:]})")
    lines += ["## Transcript", transcript or "(no transcript: install yt-dlp, or the video has no captions)"]
    return _doc("\n".join(lines), title=meta.get("title"), author=meta.get("author_name"), site_name="YouTube",
                has_transcript=bool(transcript))


# ── arXiv ──
def arxiv(url: str, timeout: float) -> dict:
    m = re.search(r"/(?:abs|pdf|html)/([\w.\-/]+?)(?:v\d+)?(?:\.pdf)?$", urlsplit(url).path)
    if not m:
        raise ReachError(UPSTREAM_BROKEN, "no arXiv id")
    from .extract import parse_feed
    r = net.fetch("https://export.arxiv.org/api/query", params={"id_list": m.group(1)}, timeout=timeout)
    e = parse_feed(r.content, r.url)["entries"]
    if not e:
        raise ReachError(NOT_FOUND, "unknown arXiv id")
    e = e[0]
    text = (f"# {e['title']}\n{e['author']} et al. · {e['published_at']}\n\n## Abstract\n{e['text']}\n\n"
            f"Full text (PDF): https://arxiv.org/pdf/{m.group(1)} — read it with `spuernase read` for the paper body.")
    return _doc(text, title=e["title"], author=e["author"], published_at=e["published_at"], site_name="arXiv")


# ── Stack Exchange (any *.stackexchange.com, stackoverflow, superuser, ...) ──
_SE_SITES = {"stackoverflow.com": "stackoverflow", "superuser.com": "superuser", "serverfault.com": "serverfault",
             "askubuntu.com": "askubuntu", "mathoverflow.net": "mathoverflow.net"}


def stackexchange(url: str, timeout: float) -> dict:
    host = _host(url)
    site = _SE_SITES.get(host) or (host.split(".")[0] if host.endswith(".stackexchange.com") else None)
    m = re.search(r"/questions/(\d+)", urlsplit(url).path)
    if not site or not m:
        raise ReachError(UPSTREAM_BROKEN, "not a question")
    base = "https://api.stackexchange.com/2.3"
    q = net.fetch(f"{base}/questions/{m.group(1)}", params={"site": site, "filter": "withbody"},
                  timeout=timeout).json()["items"]
    if not q:
        raise ReachError(NOT_FOUND, "question not found")
    q = q[0]
    answers = net.fetch(f"{base}/questions/{m.group(1)}/answers", timeout=timeout, params={
        "site": site, "filter": "withbody", "sort": "votes", "order": "desc", "pagesize": 10}).json()["items"]
    lines = [f"# {_html.unescape(q['title'])}", f"score {q['score']} · tags: {', '.join(q.get('tags', []))}", "",
             _strip_html(q.get("body")), "", f"## Answers ({len(answers)})"]
    for a in answers:
        flag = " ✅ accepted" if a.get("is_accepted") else ""
        lines += [f"\n### {a['score']} votes{flag} — {a.get('owner', {}).get('display_name')}", _strip_html(a.get("body"))]
    return _doc("\n".join(lines), title=_html.unescape(q["title"]), author=q.get("owner", {}).get("display_name"),
                published_at=_ts(q.get("creation_date")), site_name="Stack Exchange")


# ── X / Twitter (via the public fxtwitter API; no login, no cookies) ──
def twitter(url: str, timeout: float) -> dict:
    m = re.search(r"/([^/]+)/status/(\d+)", urlsplit(url).path)
    if not m or os.environ.get("SPUERNASE_NO_THIRD_PARTY") == "1":
        raise ReachError(UPSTREAM_BROKEN, "not a status URL or third-party disabled")
    t = net.fetch(f"https://api.fxtwitter.com/{m.group(1)}/status/{m.group(2)}", timeout=timeout).json().get("tweet")
    if not t:
        raise ReachError(NOT_FOUND, "tweet not found")
    a = t.get("author", {})
    lines = [f"**{a.get('name')}** (@{a.get('screen_name')}) · {t.get('created_at')}", "", t.get("text", ""),
             f"\n♥ {t.get('likes')} · ↻ {t.get('retweets')} · replies {t.get('replies')}"]
    if t.get("quote"):
        lines += ["", f"> Quoting @{t['quote'].get('author', {}).get('screen_name')}: {t['quote'].get('text')}"]
    return _doc("\n".join(lines), title=f"@{a.get('screen_name')}: {t.get('text', '')[:80]}",
                author=a.get("screen_name"), published_at=t.get("created_at"), site_name="X",
                via="api.fxtwitter.com")


# ── Bluesky (public AppView API) ──
def bluesky(url: str, timeout: float) -> dict:
    m = re.search(r"/profile/([^/]+)/post/([\w]+)", urlsplit(url).path)
    if not m:
        raise ReachError(UPSTREAM_BROKEN, "not a post URL")
    api = "https://public.api.bsky.app/xrpc"
    did = m.group(1)
    if not did.startswith("did:"):
        did = net.fetch(f"{api}/com.atproto.identity.resolveHandle", params={"handle": did}, timeout=timeout).json()["did"]
    th = net.fetch(f"{api}/app.bsky.feed.getPostThread", timeout=timeout,
                   params={"uri": f"at://{did}/app.bsky.feed.post/{m.group(2)}", "depth": 4}).json()["thread"]
    lines = []

    def walk(node, depth):
        p = node.get("post") or {}
        a = p.get("author", {})
        lines.append(f"{'  ' * depth}- **@{a.get('handle')}** ({p.get('likeCount', 0)}♥): "
                     f"{(p.get('record') or {}).get('text', '')}")
        for r in (node.get("replies") or [])[:15]:
            if depth < 3:
                walk(r, depth + 1)
    walk(th, 0)
    post = th.get("post", {})
    return _doc("\n".join(lines), title=(post.get("record") or {}).get("text", "")[:80],
                author=post.get("author", {}).get("handle"), published_at=post.get("indexedAt"), site_name="Bluesky")


# ── Mastodon / any ActivityPub server with the Mastodon API ──
def mastodon(url: str, timeout: float) -> dict:
    p = urlsplit(url)
    m = re.match(r"^/@[\w.\-]+(?:@[\w.\-]+)?/(\d+)$", p.path)
    if not m:
        raise ReachError(UPSTREAM_BROKEN, "not a status URL")
    base = f"https://{p.hostname}/api/v1/statuses/{m.group(1)}"
    st = net.fetch(base, timeout=timeout).json()
    ctx = net.fetch(base + "/context", timeout=timeout).json()
    fmt = lambda s: f"**@{s['account']['acct']}** ({s.get('favourites_count', 0)}♥): {_strip_html(s.get('content'))}"  # noqa: E731
    lines = [fmt(st), "", f"## Replies ({len(ctx.get('descendants', []))})"]
    lines += ["- " + fmt(s) for s in ctx.get("descendants", [])[:60]]
    return _doc("\n".join(lines), title=_strip_html(st.get("content"))[:80], author=st["account"]["acct"],
                published_at=st.get("created_at"), site_name=p.hostname)


ADAPTERS: List[Tuple[str, Callable[[str], bool], Callable[[str, float], dict]]] = [
    ("reddit", lambda u: _host(u) in ("reddit.com", "old.reddit.com", "redd.it", "np.reddit.com"), reddit),
    ("hackernews", lambda u: _host(u) == "news.ycombinator.com" and "item" in u, hackernews),
    ("github", lambda u: _host(u) == "github.com", github),
    ("wikipedia", lambda u: _host(u).endswith("wikipedia.org"), wikipedia),
    ("youtube", lambda u: _host(u) in ("youtube.com", "m.youtube.com", "youtu.be", "music.youtube.com"), youtube),
    ("arxiv", lambda u: _host(u) == "arxiv.org", arxiv),
    ("stackexchange", lambda u: _host(u) in _SE_SITES or _host(u).endswith(".stackexchange.com"), stackexchange),
    ("twitter", lambda u: _host(u) in ("x.com", "twitter.com", "mobile.twitter.com"), twitter),
    ("bluesky", lambda u: _host(u) == "bsky.app", bluesky),
    ("mastodon", lambda u: bool(re.match(r"^/@[\w.\-]+(?:@[\w.\-]+)?/\d+$", urlsplit(u).path)), mastodon),
]


def find(url: str) -> Optional[Tuple[str, Callable[[str, float], dict]]]:
    for name, match, fn in ADAPTERS:
        try:
            if match(url):
                return name, fn
        except ValueError:
            continue
    return None


__all__ = ["ADAPTERS", "find"]
