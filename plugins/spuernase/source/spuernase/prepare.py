"""Turn fetched bytes into text in a separate process, with a time limit and a cap on pages at the same time.

Parsing is the part of a read that a hostile or broken page can stretch without end, and a Python thread cannot be
stopped. So each page is prepared in a worker process that is killed when its time is up. At most
SPUERNASE_PREPARE_WORKERS (4) pages are prepared at once; waiting for a free worker counts against the time limit.
Workers are reused, so only the first page pays for the start.

SPUERNASE_PREPARE_TIMEOUT      seconds per page (30; 0 = no limit)
SPUERNASE_PREPARE_TIMEOUT_PDF  seconds per PDF (300, because text recognition needs longer; 0 = no limit)

Workers have no network: any connection or name lookup from Python code in them fails. Whatever a document refers
to (linked images, templates, schemas) can therefore not be loaded past the checks in net.py.

Idea (rewritten, no code taken) from modelcontextprotocol/servers, src/fetch (simplify.py, concurrency.py), commit
aeb33c4a7f9761f1428760579209344cbb7cb997, Apache-2.0 with older parts under MIT.
"""

from __future__ import annotations

import atexit
import json
import os
import signal
import struct
import subprocess
import sys
import threading
import time
from typing import Optional

from .result import TIMEOUT, UPSTREAM_BROKEN, ReachError

MAX_JOBS = 200  # a worker is replaced after this many pages, so leaked memory does not add up
IN_WORKER = False

_START = "import sys, json; sys.path[:] = json.loads(sys.argv[1]); from spuernase.prepare import _serve; _serve()"


def _number(name: str, default: float) -> float:
    try:
        return max(0.0, float(os.environ.get(name) or default))
    except ValueError:
        return default


def max_workers() -> int:
    return max(1, min(32, int(_number("SPUERNASE_PREPARE_WORKERS", 4))))


def limit_for(kind: str) -> Optional[float]:
    seconds = _number("SPUERNASE_PREPARE_TIMEOUT_PDF", 300) if kind == "pdf" else _number("SPUERNASE_PREPARE_TIMEOUT", 30)
    return seconds or None


# ── wire format: length + JSON header, length + raw body ──

def _send(stream, head: dict, body: bytes = b"") -> None:
    raw = json.dumps(head, default=str).encode()
    stream.write(struct.pack(">QQ", len(raw), len(body)) + raw)
    stream.write(body)
    stream.flush()


def _receive(stream) -> Optional[tuple]:
    size = stream.read(16)
    if len(size) < 16:
        return None
    n, m = struct.unpack(">QQ", size)
    raw, body = stream.read(n), stream.read(m)
    if len(raw) < n or len(body) < m:
        return None
    return json.loads(raw), body


# ── caller's side ──

class _Worker:
    def __init__(self):
        path = [p or os.getcwd() for p in sys.path]
        self.jobs = 0
        self.killed = False
        self.proc = subprocess.Popen([sys.executable, "-I", "-c", _START, json.dumps(path)],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                     start_new_session=os.name == "posix")

    def kill(self) -> None:
        self.killed = True
        if self.proc.poll() is not None:
            return
        try:
            if os.name == "posix":
                os.killpg(self.proc.pid, signal.SIGKILL)  # also tesseract or pdftoppm started by the worker
            else:
                self.proc.kill()
        except OSError:
            pass

    def close(self) -> None:
        self.kill()
        self.proc.wait()
        for s in (self.proc.stdin, self.proc.stdout):
            try:
                s.close()
            except OSError:
                pass

    def run(self, head: dict, body: bytes, seconds: Optional[float]) -> Optional[tuple]:
        """The answer, or None when the worker died or was killed."""
        timer = threading.Timer(seconds, self.kill) if seconds else None
        if timer:
            timer.daemon = True
            timer.start()
        try:
            _send(self.proc.stdin, head, body)
            return _receive(self.proc.stdout)
        except OSError:
            return None
        finally:
            if timer:
                timer.cancel()


_lock = threading.Lock()
_idle: list = []
_slots = threading.BoundedSemaphore(max_workers())
_owner = os.getpid()


def _after_fork() -> None:
    """A forked child must not talk to its parent's workers."""
    global _lock, _idle, _slots, _owner
    _lock, _idle, _slots, _owner = threading.Lock(), [], threading.BoundedSemaphore(max_workers()), os.getpid()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_after_fork)


@atexit.register
def _shutdown() -> None:
    if os.getpid() == _owner:
        with _lock:
            while _idle:
                _idle.pop().close()


def _too_slow(message: str) -> ReachError:
    err = ReachError(TIMEOUT, message, hint="The page is too heavy to prepare. Use another source, or raise "
                                            "SPUERNASE_PREPARE_TIMEOUT.")
    err.preparing = True  # type: ignore[attr-defined] - rendering the same page in a browser would not help
    return err


def _run(head: dict, body: bytes, kind: str) -> dict:
    seconds = limit_for(kind)
    start = time.monotonic()
    if not _slots.acquire(timeout=seconds):
        raise _too_slow(f"no free worker within {seconds:g}s; {max_workers()} pages are being prepared")
    try:
        with _lock:
            worker = _idle.pop() if _idle else None
        if worker and worker.proc.poll() is not None:
            worker.close()
            worker = None
        worker = worker or _Worker()
        answer = None
        try:
            head["env"] = {k: v for k, v in os.environ.items() if k.startswith("SPUERNASE_")}
            left = max(0.1, seconds - (time.monotonic() - start)) if seconds else None
            answer = worker.run(head, body, left)
        finally:
            worker.jobs += 1
            if answer is None or worker.killed or worker.jobs >= MAX_JOBS:
                worker.close()
            else:
                with _lock:
                    _idle.append(worker)
    finally:
        _slots.release()
    if answer is None:
        if worker.killed and seconds and time.monotonic() - start >= seconds * 0.95:
            raise _too_slow(f"preparing the page took longer than {seconds:g}s")
        raise ReachError(UPSTREAM_BROKEN, "the page could not be prepared: the worker process ended unexpectedly")
    out = answer[0]
    if "error" in out:
        raise ReachError(*out["error"])
    return out["doc"]


def body(resp, *, keep_links: bool = False) -> dict:
    """extract.body_to_doc for a net.Response, in a worker."""
    from .extract import sniff_kind

    kind = sniff_kind(resp.content_type, resp.content, resp.url)
    return _run({"job": "body", "url": resp.url, "headers": resp.headers, "keep_links": keep_links},
                resp.content, kind)


def html(text: str, url: str, *, keep_links: bool = False) -> dict:
    """extract.html_to_doc, in a worker."""
    return _run({"job": "html", "url": url, "keep_links": keep_links}, text.encode("utf-8", "surrogatepass"), "html")


# ── worker's side ──

def _no_network(event: str, args) -> None:
    if event in ("socket.connect", "socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr",
                 "socket.sendto", "socket.sendmsg", "socket.bind"):
        raise PermissionError("preparing a page must not use the network")


def _work(head: dict, body: bytes) -> dict:
    from . import extract

    for k in [k for k in os.environ if k.startswith("SPUERNASE_") and k not in head["env"]]:
        del os.environ[k]
    os.environ.update(head["env"])
    if head["job"] == "html":
        return extract.html_to_doc(body.decode("utf-8", "surrogatepass"), head["url"], keep_links=head["keep_links"])
    from .net import Response

    r = Response(head["url"], 200, head["headers"], body)
    return extract.body_to_doc(r.content, r.content_type, r.url, r.text, keep_links=head["keep_links"])


def _serve() -> None:
    from .result import classify

    global IN_WORKER
    IN_WORKER = True
    answers = os.fdopen(os.dup(1), "wb")
    os.dup2(2, 1)  # a library that prints must not end up in the answers
    sys.addaudithook(_no_network)
    while True:
        job = _receive(sys.stdin.buffer)
        if job is None:
            return
        try:
            out = {"doc": _work(*job)}
        except Exception as exc:  # noqa: BLE001 - every failure is reported to the caller
            err = classify(exc)
            out = {"error": [err.code, err.message, err.hint, err.retry_after]}
        _send(answers, out)
