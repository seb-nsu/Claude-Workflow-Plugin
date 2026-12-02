"""Safe HTTP fetching: SSRF guard on every redirect hop, size caps, per-host
politeness, retry, and a small on-disk cache.

Agent-Reach only checks the *literal* host of the first URL. We also resolve
DNS and re-check after every redirect, so ``http://evil.example`` -> 302 ->
``http://169.254.169.254/`` is refused.
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import socket
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qsl, urlencode

import requests

from . import __version__
from .result import (ACCESS_DENIED, BLOCKED_URL, NEED_SETUP, NOT_FOUND, RATE_LIMITED, TIMEOUT,
                     UPSTREAM_BROKEN, ReachError)

USER_AGENT = os.environ.get(
    "SPUERNASE_USER_AGENT",
    f"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    f"Chrome/130.0 Safari/537.36 spuernase/{__version__}",
)
MAX_BYTES = int(os.environ.get("SPUERNASE_MAX_BYTES", 15 * 1024 * 1024))
MAX_REDIRECTS = 6
HOST_INTERVAL = float(os.environ.get("SPUERNASE_HOST_INTERVAL", "0.5"))
CACHE_TTL = int(os.environ.get("SPUERNASE_CACHE_TTL", "1800"))
CACHE_MAX_MB = float(os.environ.get("SPUERNASE_CACHE_MAX_MB", "200"))
CACHE_MAX_AGE = int(os.environ.get("SPUERNASE_CACHE_MAX_AGE", str(7 * 86400)))  # entries are removed after this
PRUNE_EVERY = 50  # writes between two clean-ups

_BLOCKED_NAMES = {"localhost", "metadata.google.internal", "instance-data", "metadata"}
_BLOCKED_SUFFIXES = (".localhost", ".local", ".internal", ".lan", ".home.arpa", ".localdomain")
_TRACKING = ("utm_", "fbclid", "gclid", "mc_cid", "mc_eid", "ref_src", "igshid", "si")


# ── DNS pinning ──
# check_url resolves the host once and checks every address. The connection must then go to exactly those
# addresses; otherwise a domain could answer the check with a public IP and the connect with an internal one
# (DNS rebinding). socket.getaddrinfo is wrapped once: inside fetch() the wrapper answers from the pinned list of
# the current thread and never asks DNS again. Outside fetch() it behaves like the original.
_orig_getaddrinfo = socket.getaddrinfo
_pin_local = threading.local()


def _resolve(host: str, port: int) -> list:
    """Plain DNS lookup (separate function so tests can replace it)."""
    return _orig_getaddrinfo(host, port, proto=socket.IPPROTO_TCP)


def _pinned_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):  # noqa: A002 - socket API names
    pins = getattr(_pin_local, "pins", None)
    if pins and isinstance(host, str):
        ips = pins.get(host.lower().rstrip("."))
        if ips:
            out = []
            for ip in ips:
                try:
                    out += _orig_getaddrinfo(ip, port, family, type, proto, flags | socket.AI_NUMERICHOST)
                except socket.gaierror:
                    continue
            if out:
                return out
    return _orig_getaddrinfo(host, port, family, type, proto, flags)


socket.getaddrinfo = _pinned_getaddrinfo


class _Pinned:
    def __init__(self, host: str, ips: Optional[list]):
        self.host, self.ips = host, ips

    def __enter__(self):
        self.prev = getattr(_pin_local, "pins", None)
        if self.ips:
            _pin_local.pins = {**(self.prev or {}), self.host: self.ips}
        return self

    def __exit__(self, *exc):
        _pin_local.pins = self.prev
        return False


def allow_private() -> bool:
    return os.environ.get("SPUERNASE_ALLOW_PRIVATE") == "1"


def _proxy_configured() -> bool:
    return any(os.environ.get(k) for k in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "ALL_PROXY"))


def check_url(url: str) -> str:
    """Normalise and validate a URL; raise BLOCKED_URL for non-public targets."""
    return _check(url)[0]


def _check(url: str) -> tuple:
    """Like check_url, but also returns (host, resolved IPs) for pinning; IPs are None when not resolved here."""
    cand = str(url or "").strip()
    if not cand or any(c.isspace() or ord(c) < 0x20 for c in cand) or "\\" in cand:
        raise ReachError(BLOCKED_URL, "URL is empty or contains whitespace/control characters")
    if "://" not in cand:
        cand = "https://" + cand
    try:
        p = urlsplit(cand)
        host = (p.hostname or "").lower().rstrip(".")
        _ = p.port
    except ValueError:
        raise ReachError(BLOCKED_URL, "malformed URL") from None
    if p.scheme.lower() not in ("http", "https") or not host or p.username or p.password:
        raise ReachError(BLOCKED_URL, "only http(s) URLs without credentials are allowed")
    port = p.port or (443 if p.scheme.lower() == "https" else 80)
    if allow_private():
        try:
            return p.geturl(), host, sorted({i[4][0] for i in _resolve(host, port)})
        except (socket.gaierror, UnicodeError):
            return p.geturl(), host, None
    if host in _BLOCKED_NAMES or host.endswith(_BLOCKED_SUFFIXES) or "%" in host:
        raise ReachError(BLOCKED_URL, f"host {host!r} is not public")
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        literal = None
        try:
            literal = ipaddress.IPv4Address(socket.inet_aton(host))  # 0x7f.1, 2130706433 ...
        except OSError:
            pass
    if literal is not None:
        if not literal.is_global:
            raise ReachError(BLOCKED_URL, f"address {host} is not public")
        return p.geturl(), host, None
    if "." not in host:
        raise ReachError(BLOCKED_URL, f"host {host!r} is not a public domain")
    try:
        infos = _resolve(host, port)
    except (socket.gaierror, UnicodeError):
        if _proxy_configured():
            return p.geturl(), host, None  # resolution happens at the proxy
        raise ReachError(NOT_FOUND, f"cannot resolve host {host}") from None
    ips = []
    for info in infos:
        ip = info[4][0].split("%")[0]
        addr = ipaddress.ip_address(ip)
        if not addr.is_global:
            raise ReachError(BLOCKED_URL, f"{host} resolves to non-public address {addr}")
        ips.append(ip)
    return p.geturl(), host, sorted(set(ips))


def canonical(url: str) -> str:
    """Key for de-duplication: https, no www, no fragment, no tracking params, no trailing /."""
    try:
        p = urlsplit(url.strip())
    except ValueError:
        return url
    host = (p.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    if host.startswith("m.") or host.startswith("mobile."):
        host = host.split(".", 1)[1]
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
         if not k.lower().startswith(_TRACKING)]
    path = p.path.rstrip("/") or ""
    return urlunsplit(("https", host, path, urlencode(sorted(q)), ""))


@dataclass
class Response:
    url: str
    status: int
    headers: Dict[str, str]
    content: bytes
    from_cache: bool = False
    redirects: list = field(default_factory=list)

    @property
    def content_type(self) -> str:
        return self.headers.get("content-type", "").split(";")[0].strip().lower()

    @property
    def encoding(self) -> Optional[str]:
        ct = self.headers.get("content-type", "")
        if "charset=" in ct:
            return ct.split("charset=")[-1].split(";")[0].strip().strip('"') or None
        return None

    def text(self) -> str:
        enc = self.encoding
        if not enc:
            head = self.content[:2048].decode("ascii", "ignore").lower()
            i = head.find("charset=")
            if i >= 0:
                enc = head[i + 8:i + 40].strip("\"' ").split('"')[0].split("'")[0].split(";")[0].split(">")[0].strip()
        try:
            return self.content.decode(enc or "utf-8", errors="replace")
        except LookupError:
            return self.content.decode("utf-8", errors="replace")

    def json(self):
        return json.loads(self.text())


# ── politeness ──
_host_lock = threading.Lock()
_host_last: Dict[str, float] = {}


_host_delay: Dict[str, float] = {}  # Crawl-delay from robots.txt, per host
MAX_CRAWL_DELAY = 30.0


def _pace(host: str) -> None:
    interval = max(HOST_INTERVAL, _host_delay.get(host, 0.0))
    if interval <= 0:
        return
    with _host_lock:
        now = time.monotonic()
        wait = _host_last.get(host, 0) + interval - now
        _host_last[host] = max(now, _host_last.get(host, 0) + interval)
    if wait > 0:
        time.sleep(wait)


# ── cache ──
def cache_dir() -> Path:
    base = os.environ.get("SPUERNASE_CACHE_DIR") or os.path.join(
        os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "spuernase")
    return Path(base)


def _cache_path(key: str) -> Path:
    return cache_dir() / hashlib.sha256(key.encode()).hexdigest()[:32]


def _cache_get(key: str, ttl: int) -> Optional[Response]:
    if ttl <= 0:
        return None
    path = _cache_path(key)
    try:
        if time.time() - path.stat().st_mtime > ttl:
            return None
        meta_raw, _, body = path.read_bytes().partition(b"\n\n")
        meta = json.loads(meta_raw)
        return Response(meta["url"], meta["status"], meta["headers"], body, from_cache=True)
    except (OSError, ValueError, KeyError):
        return None


_prune_lock = threading.Lock()
_puts = 0


def cache_stats() -> dict:
    d = cache_dir()
    files = [f for f in d.glob("*") if f.is_file()] if d.exists() else []
    size = sum(f.stat().st_size for f in files)
    oldest = min((f.stat().st_mtime for f in files), default=None)
    return {"dir": str(d), "entries": len(files), "size_mb": round(size / 1e6, 2), "limit_mb": CACHE_MAX_MB,
            "max_age_days": round(CACHE_MAX_AGE / 86400, 1),
            "oldest": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(oldest)) if oldest else None}


def prune_cache(max_mb: Optional[float] = None, max_age: Optional[int] = None, clear: bool = False) -> dict:
    """Delete entries older than max_age, then the oldest ones until the cache is below 80 % of max_mb."""
    max_bytes = (CACHE_MAX_MB if max_mb is None else max_mb) * 1e6
    max_age = CACHE_MAX_AGE if max_age is None else max_age
    d = cache_dir()
    removed = 0
    with _prune_lock:
        if not d.exists():
            return {"removed": 0, **cache_stats()}
        entries = []
        now = time.time()
        for f in d.glob("*"):
            try:
                st = f.stat()
            except OSError:
                continue
            if not f.is_file() or f.name == "provider_state.json":
                continue
            if clear or now - st.st_mtime > max_age or f.suffix == ".tmp" and now - st.st_mtime > 300:
                try:
                    f.unlink()
                    removed += 1
                except OSError:
                    pass
            else:
                entries.append((st.st_mtime, st.st_size, f))
        total = sum(e[1] for e in entries)
        if total > max_bytes:
            for _, size, f in sorted(entries):
                if total <= max_bytes * 0.8:
                    break
                try:
                    f.unlink()
                    total -= size
                    removed += 1
                except OSError:
                    pass
    return {"removed": removed, **cache_stats()}


def _cache_put(key: str, resp: Response) -> None:
    global _puts
    if len(resp.content) > CACHE_MAX_MB * 1e6 / 10:  # one entry may use at most a tenth of the cache
        return
    _puts += 1
    if _puts % PRUNE_EVERY == 1:
        prune_cache()
    try:
        d = cache_dir()
        d.mkdir(parents=True, exist_ok=True, mode=0o700)
        meta = json.dumps({"url": resp.url, "status": resp.status, "headers": resp.headers}).encode()
        tmp = _cache_path(key).with_suffix(".tmp")
        tmp.write_bytes(meta + b"\n\n" + resp.content)
        os.replace(tmp, _cache_path(key))
    except OSError:
        pass


_session_local = threading.local()


def _session() -> requests.Session:
    s = getattr(_session_local, "s", None)
    if s is None:
        s = requests.Session()
        s.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "en,de;q=0.8,*;q=0.5"})
        _session_local.s = s
    return s


# ── disguised transport (extra "stealth") ──
# curl_cffi sends the TLS and HTTP/2 fingerprint of a real Chrome, which passes bot checks that only look at the
# handshake. libcurl resolves names itself and never calls socket.getaddrinfo, so the pinning above does not reach
# it; instead every hop hands libcurl the checked addresses via CURLOPT_RESOLVE ("host:port:ip"), so it connects to
# exactly those. Redirects, size cap, timeouts, cache and politeness stay the same as for requests.
STEALTH_PROFILE = os.environ.get("SPUERNASE_STEALTH_PROFILE", "chrome")


def stealth_available() -> Optional[str]:
    """None when the disguised transport can run, else the reason."""
    try:
        import curl_cffi  # noqa: F401
    except ImportError:
        return 'curl_cffi is not installed (pip install "spuernase[stealth]")'
    return None


class _StealthResponse:
    """The part of requests.Response that fetch() uses, on top of a curl_cffi response."""

    def __init__(self, session, resp):
        self._session, self._resp = session, resp
        self.status_code = resp.status_code
        self.headers = {k: v for k, v in resp.headers.items()}

    def iter_content(self, size: int):
        return self._resp.iter_content()  # curl decides the chunk size

    def close(self):
        try:
            self._resp.close()
        finally:
            self._session.close()


def _stealth_request(method: str, url: str, host: str, ips: Optional[list], *, data, json_body, headers,
                     timeout: tuple) -> _StealthResponse:
    why = stealth_available()
    if why:
        raise ReachError(NEED_SETUP, f"stealth: {why}")
    from curl_cffi import CurlOpt
    from curl_cffi import requests as creq

    p = urlsplit(url)
    port = p.port or (443 if p.scheme == "https" else 80)
    opts = {}
    if ips:
        opts[CurlOpt.RESOLVE] = [f"{host}:{port}:{f'[{ip}]' if ':' in ip else ip}" for ip in ips]
    session = creq.Session(impersonate=STEALTH_PROFILE, curl_options=opts)
    hdrs = {"Accept-Language": "de-DE,de;q=0.9,en;q=0.8", **(headers or {})}
    try:
        resp = session.request(method, url, data=data, json=json_body, headers=hdrs, timeout=timeout,
                               allow_redirects=False, stream=True)
    except Exception as exc:  # noqa: BLE001 - curl_cffi raises its own exception tree
        session.close()
        name = type(exc).__name__.lower()
        if "timeout" in name:
            raise ReachError(TIMEOUT, f"{host} did not answer in time (stealth)") from None
        raise ReachError(UPSTREAM_BROKEN, f"stealth connection to {host} failed: {str(exc)[:160]}") from None
    return _StealthResponse(session, resp)


def fetch(url: str, *, method: str = "GET", params=None, data=None, json_body=None,
          headers: Optional[dict] = None, timeout: float = 20, max_bytes: int = MAX_BYTES,
          cache_ttl: Optional[int] = None, raise_for_status: bool = True, stealth: bool = False) -> Response:
    """Fetch a public URL safely. Follows redirects manually, checking every hop.

    stealth=True sends the request with a real Chrome fingerprint (curl_cffi) under the same checks."""
    url = check_url(url)  # validates; each hop below is checked and pinned again
    if params:
        sep = "&" if urlsplit(url).query else "?"
        url = url + sep + urlencode(params, doseq=True)
    ttl = CACHE_TTL if cache_ttl is None else cache_ttl
    cacheable = method == "GET" and not data and not json_body
    key = f"{url}|{json.dumps(headers or {}, sort_keys=True)}" + ("|stealth" if stealth else "")
    if cacheable:
        hit = _cache_get(key, ttl)
        if hit is not None:
            return hit

    deadline = time.monotonic() + timeout
    hops = []
    current = url
    for _ in range(MAX_REDIRECTS + 1):
        current, host, pinned_ips = _check(current)
        _pace(host)
        remaining = max(1.0, deadline - time.monotonic())
        resp = None
        if stealth:
            resp = _stealth_request(method, current, host, pinned_ips, data=data, json_body=json_body,
                                    headers=headers, timeout=(min(10, remaining), remaining))
        for attempt in range(0 if stealth else 2):
            try:
                with _Pinned(host, pinned_ips):
                    resp = _session().request(
                        method, current, data=data, json=json_body, headers=headers or {},
                        timeout=(min(10, remaining), remaining), allow_redirects=False, stream=True)
                    # the body is read later, but the TCP connection is already open to the pinned address
                break
            except requests.Timeout:
                raise ReachError(TIMEOUT, f"{host} did not answer within {timeout:.0f}s") from None
            except requests.ConnectionError as exc:
                if attempt or time.monotonic() > deadline:
                    raise ReachError(UPSTREAM_BROKEN, f"connection to {host} failed: {str(exc)[:160]}") from None
                time.sleep(0.5)
        assert resp is not None
        if resp.status_code in (301, 302, 303, 307, 308) and resp.headers.get("location"):
            nxt = check_url(urljoin(current, resp.headers["location"]))  # fail fast; pinned on the next hop
            hops.append({"from": current, "to": nxt, "status": resp.status_code})
            resp.close()
            if resp.status_code == 303 or (resp.status_code in (301, 302) and method == "POST"):
                method, data, json_body = "GET", None, None
            current = nxt
            continue
        body = bytearray()
        for chunk in resp.iter_content(65536):
            body.extend(chunk)
            if len(body) > max_bytes:
                resp.close()
                raise ReachError(UPSTREAM_BROKEN, f"response exceeds {max_bytes} bytes")
            if time.monotonic() > deadline + 2:
                resp.close()
                raise ReachError(TIMEOUT, f"{host} download exceeded {timeout:.0f}s")
        out = Response(current, resp.status_code, {k.lower(): v for k, v in resp.headers.items()},
                       bytes(body), redirects=hops)
        if raise_for_status:
            _raise_for(out)
        if cacheable and 200 <= out.status < 300:
            _cache_put(key, out)
        return out
    raise ReachError(UPSTREAM_BROKEN, "too many redirects")


def _raise_for(resp: Response) -> None:
    s = resp.status
    if s < 400:
        return
    host = urlsplit(resp.url).hostname
    if s == 404 or s == 410:
        raise ReachError(NOT_FOUND, f"HTTP {s} from {host}")
    if s == 429:
        ra = resp.headers.get("retry-after", "")
        raise ReachError(RATE_LIMITED, f"HTTP 429 from {host}",
                         retry_after=int(ra) if ra.isdigit() else 60)
    if s in (401, 402, 403, 451):
        raise ReachError(ACCESS_DENIED, f"HTTP {s} from {host}")
    raise ReachError(UPSTREAM_BROKEN, f"HTTP {s} from {host}")


# ── robots.txt (used by crawl; single reads behave like a browser) ──
_robots_cache: Dict[str, object] = {}


def robots_allowed(url: str, timeout: float = 8) -> bool:
    from urllib.robotparser import RobotFileParser

    p = urlsplit(url)
    root = f"{p.scheme}://{p.netloc}"
    rp = _robots_cache.get(root)
    if rp is None:
        rp = RobotFileParser()
        try:
            r = fetch(root + "/robots.txt", timeout=timeout, raise_for_status=False, cache_ttl=3600)
            rp.parse(r.text().splitlines() if r.status < 400 else [])
        except ReachError:
            rp.parse([])
        _robots_cache[root] = rp
        delay = rp.crawl_delay("spuernase") or rp.crawl_delay("*")
        if not delay:
            rate = rp.request_rate("spuernase") or rp.request_rate("*")
            delay = rate.seconds / rate.requests if rate and rate.requests else None
        if delay and p.hostname:
            _host_delay[p.hostname.lower()] = min(float(delay), MAX_CRAWL_DELAY)  # paces every later fetch
    return rp.can_fetch("spuernase", url)  # type: ignore[union-attr]
