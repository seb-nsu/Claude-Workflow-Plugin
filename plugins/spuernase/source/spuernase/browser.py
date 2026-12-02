"""Optional local browser for pages that only work with JavaScript (replaces the third-party Jina Reader there).

Needs `playwright` (``pip install "spuernase[browser]"``) and a Chromium-type browser: the one Playwright installs
(``playwright install chromium``) or an installed Chrome/Chromium (found automatically, or SPUERNASE_BROWSER_PATH).
SPUERNASE_BROWSER=auto (default: use it when available) | off.

Safety: every request the page makes (scripts, frames, XHR) passes the same public-address check as fetch();
requests to private or internal addresses are aborted. Downloads and service workers are off, images, media and
fonts are not loaded. Unlike fetch(), the browser resolves names itself, so DNS pinning does not apply here.

Stealth (mode "stealth", extra "stealth"): the same browser driven by patchright, which hides the automation
markers, sends a desktop user agent and waits through Cloudflare interstitials and Turnstile (clicking the box if
one is shown). The request guard stays on; the context is closed after each call, so no cookie outlives it.
"""

from __future__ import annotations

import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

from . import net
from .result import ReachError

_BINARIES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome")
_SKIP_TYPES = {"image", "media", "font"}


def _executable() -> Optional[str]:
    path = os.environ.get("SPUERNASE_BROWSER_PATH")
    if path:
        return path
    for b in _BINARIES:
        found = shutil.which(b)
        if found:
            return found
    return None


def available(stealth: bool = False) -> Optional[str]:
    """None when the browser can run, else the reason. stealth=True needs patchright instead of playwright."""
    if os.environ.get("SPUERNASE_BROWSER", "auto").lower() == "off":
        return "switched off (SPUERNASE_BROWSER=off)"
    try:
        if stealth:
            import patchright.sync_api  # noqa: F401
        else:
            import playwright.sync_api  # noqa: F401
    except ImportError:
        return ('patchright is not installed (pip install "spuernase[stealth]")' if stealth
                else 'playwright is not installed (pip install "spuernase[browser]")')
    if _executable():
        return None
    home = os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or os.path.expanduser("~/.cache/ms-playwright")
    if os.path.isdir(home) and any(n.startswith("chromium") for n in os.listdir(home)):
        return None
    return "no Chromium found (playwright install chromium, or set SPUERNASE_BROWSER_PATH)"


CHALLENGE_WAIT = float(os.environ.get("SPUERNASE_CHALLENGE_WAIT", "20"))  # seconds for a bot check to clear


def _pass_challenge(page, seconds: float, err_type) -> bool:
    """Wait for a bot check (Cloudflare interstitial or Turnstile) to clear, clicking the Turnstile box if shown.

    Only what a person would do on that page: no tokens bought from solver services, no cookies kept afterwards
    (the browser context is closed after the call)."""
    from .extract import bot_challenge

    waited = 0.0
    while waited < seconds:
        try:
            if not bot_challenge(page.content()):
                return True
        except err_type:
            pass  # page is navigating
        for frame in page.frames:
            if "challenges.cloudflare.com" not in (frame.url or ""):
                continue
            try:
                box = frame.frame_element().bounding_box()
                if box and box["width"] > 0:
                    page.mouse.click(box["x"] + min(30, box["width"] / 2), box["y"] + box["height"] / 2)
            except err_type:
                pass
        page.wait_for_timeout(1500)
        waited += 1.5
    try:
        return not bot_challenge(page.content())
    except err_type:
        return False


def _render(url: str, timeout: float, stealth: bool = False) -> tuple:
    if stealth:
        from patchright.sync_api import Error as PWError
        from patchright.sync_api import TimeoutError as PWTimeout
        from patchright.sync_api import sync_playwright
    else:
        from playwright.sync_api import Error as PWError
        from playwright.sync_api import TimeoutError as PWTimeout
        from playwright.sync_api import sync_playwright

    blocked: list = []
    skip = {"media"} if stealth else _SKIP_TYPES

    def guard(route):
        req = route.request
        target = req.url
        if target.startswith(("data:", "blob:", "about:")):
            return route.continue_()
        if req.resource_type in skip:
            return route.abort()
        try:
            net.check_url(target)
        except ReachError:
            blocked.append(target)
            return route.abort()
        return route.continue_()

    launch = {"headless": True}
    exe = _executable()
    if exe:
        launch["executable_path"] = exe
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        launch["args"] = ["--no-sandbox"]  # Chrome refuses its sandbox as root (containers)
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    if proxy:
        launch["proxy"] = {"server": proxy, "bypass": os.environ.get("NO_PROXY") or os.environ.get("no_proxy") or ""}
    with sync_playwright() as p:
        browser = p.chromium.launch(**launch)
        try:
            agent = net.USER_AGENT
            if stealth:  # the headless default says "HeadlessChrome"; send what a desktop Chrome of this version sends
                major = (browser.version or "130").split(".")[0]
                agent = (f"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
                         f"Chrome/{major}.0.0.0 Safari/537.36")
            ctx = browser.new_context(user_agent=agent, accept_downloads=False, service_workers="block",
                                      locale="de-DE")
            page = ctx.new_page()
            page.route("**/*", guard)
            try:
                resp = page.goto(url, wait_until="domcontentloaded", timeout=timeout * 1000)
            except PWTimeout:
                raise ReachError("TIMEOUT", f"browser: page did not load within {timeout:.0f}s") from None
            except PWError as exc:
                if url in blocked:
                    raise ReachError("BLOCKED_URL", "browser: target is not a public address") from None
                raise ReachError("UPSTREAM_BROKEN", f"browser: {str(exc).splitlines()[0][:200]}") from None
            try:
                page.wait_for_load_state("networkidle", timeout=min(6000, timeout * 1000))
            except PWTimeout:
                pass  # pages with endless polling: take what is there
            status = resp.status if resp else 0
            if stealth:
                from .extract import bot_challenge
                first = page.content()
                if bot_challenge(first):
                    if not _pass_challenge(page, min(CHALLENGE_WAIT, timeout), PWError):
                        raise ReachError("ACCESS_DENIED", "browser: the bot check did not clear")
                    status = 200  # the challenge answered 403/503; the page behind it loaded
            html = page.content()
            final = page.url
        finally:
            browser.close()
    if status >= 400:
        net._raise_for(net.Response(final, status, {}, b""))
    return final, html, blocked


def render(url: str, timeout: float = 25, stealth: bool = False) -> tuple:
    """(final_url, html, blocked_requests). Runs in its own thread, so it also works inside an asyncio server.

    stealth=True uses patchright (Chromium without the automation markers) and waits through bot checks."""
    why = available(stealth)
    if why:
        raise ReachError("NEED_SETUP", f"browser: {why}")
    net.check_url(url)
    extra = CHALLENGE_WAIT if stealth else 0
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(_render, url, timeout, stealth).result(timeout=timeout + extra + 30)
