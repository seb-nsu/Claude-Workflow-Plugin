"""Unified result envelope and error codes.

Every public operation returns exactly one JSON-serialisable dict:

    {schema_version, ok, op, items, meta: {elapsed_ms, attempts, ...}, error}

Agents branch on ``ok`` and ``error.code``; they never parse upstream output.
"""

from __future__ import annotations

import time
from typing import Any, Iterable, Optional

SCHEMA_VERSION = 1

BAD_INPUT = "BAD_INPUT"
BLOCKED_URL = "BLOCKED_URL"          # SSRF guard refused the target
NOT_FOUND = "NOT_FOUND"
RATE_LIMITED = "RATE_LIMITED"
ACCESS_DENIED = "ACCESS_DENIED"      # 401/403, login or paywall
TIMEOUT = "TIMEOUT"
UPSTREAM_BROKEN = "UPSTREAM_BROKEN"
UNSUPPORTED = "UNSUPPORTED"          # content type we cannot turn into text
NEED_SETUP = "NEED_SETUP"            # optional dependency / key missing
NO_RESULTS = "NO_RESULTS"

#: Codes where trying another route cannot help.
FINAL_CODES = frozenset({BAD_INPUT, BLOCKED_URL})

HINTS = {
    BAD_INPUT: "Fix the arguments; run `spuernase --help`.",
    BLOCKED_URL: "Only public http(s) URLs are allowed. Private, loopback and metadata addresses are refused.",
    NOT_FOUND: "The page does not exist. Check the URL, or try `spuernase read <url> --archive`.",
    RATE_LIMITED: "The site or provider rate-limited us. Wait retry_after_seconds; do not loop.",
    ACCESS_DENIED: "The page needs a login or is paywalled. Public fallbacks (AMP, archive) were tried; tell the user.",
    TIMEOUT: "The source did not answer in time. Retry once with a larger --timeout at most.",
    UPSTREAM_BROKEN: "The source returned something unusable. Try another source or URL.",
    UNSUPPORTED: "This content type cannot be converted to text.",
    NEED_SETUP: "An optional dependency or API key is missing; see `spuernase providers`.",
    NO_RESULTS: "Nothing matched. Rephrase the query, widen --sources, or drop --site.",
}


class ReachError(Exception):
    def __init__(self, code: str, message: str, hint: Optional[str] = None,
                 retry_after: Optional[int] = None):
        super().__init__(message)
        self.code = code
        self.message = message[:500]
        self.hint = hint
        self.retry_after = retry_after

    def to_dict(self) -> dict:
        d = {"code": self.code, "message": self.message, "hint": self.hint or HINTS.get(self.code, "")}
        if self.retry_after:
            d["retry_after_seconds"] = self.retry_after
        return d


def classify(exc: BaseException) -> ReachError:
    """Map any exception to a ReachError."""
    import requests

    if isinstance(exc, ReachError):
        return exc
    if isinstance(exc, requests.Timeout):
        return ReachError(TIMEOUT, "upstream did not answer in time")
    if isinstance(exc, requests.ConnectionError):
        return ReachError(UPSTREAM_BROKEN, f"connection failed: {str(exc)[:200]}")
    if isinstance(exc, TimeoutError):
        return ReachError(TIMEOUT, "operation timed out")
    if isinstance(exc, ImportError):
        return ReachError(NEED_SETUP, f"missing optional dependency: {exc.name or exc}")
    return ReachError(UPSTREAM_BROKEN, f"{type(exc).__name__}: {str(exc)[:300]}")


def item(*, title=None, url=None, author=None, published_at=None, text=None,
         source=None, kind=None, **extra) -> dict:
    """One normalised item. Missing fields are null; extra keys are kept."""
    out = {
        "title": title or None,
        "url": url or None,
        "author": author or None,
        "published_at": published_at or None,
        "text": text or None,
        "source": source or None,
        "kind": kind or None,
    }
    out.update({k: v for k, v in extra.items() if v not in (None, "", [], {})})
    return out


class Timer:
    def __init__(self):
        self.start = time.monotonic()

    @property
    def ms(self) -> int:
        return int((time.monotonic() - self.start) * 1000)


def envelope(op: str, *, items: Iterable[dict] = (), timer: Optional[Timer] = None,
             attempts: Optional[list] = None, error: Optional[ReachError] = None,
             **meta: Any) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "ok": error is None,
        "op": op,
        "items": list(items) if error is None else [],
        "meta": {"elapsed_ms": timer.ms if timer else 0, "attempts": list(attempts or []),
                 **{k: v for k, v in meta.items() if v is not None}},
        "error": error.to_dict() if error else None,
    }
