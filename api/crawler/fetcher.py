"""
Async HTTP page fetcher for the TalkingToad crawler.

Implements spec §2.4, §2.5, §2.9, and logging from §8.2.
"""

import asyncio
import ipaddress
import logging
import os
import socket
from dataclasses import dataclass, field
from urllib.parse import urlparse

import httpx

from api.crawler.normaliser import is_admin_path

logger = logging.getLogger(__name__)

_DEFAULT_TIMEOUT = float(os.getenv("CRAWL_REQUEST_TIMEOUT_S", "5"))
_RESCAN_TIMEOUT = float(os.getenv("RESCAN_TIMEOUT_S", "20"))

# Retry policy (audit 2026-07-03, R0.3): a single transient failure must not
# become a permanent negative (BROKEN_LINK_5XX / PAGE_TIMEOUT / EXTERNAL_LINK_
# TIMEOUT). We retry ONLY transient conditions — network errors/timeouts and
# 5xx responses — with exponential backoff. Deterministic outcomes (2xx, 3xx,
# 4xx, redirect loops, SSRF blocks) are never retried. Set CRAWL_MAX_RETRIES=0
# to disable.
_MAX_RETRIES = int(os.getenv("CRAWL_MAX_RETRIES", "1"))
_RETRY_BACKOFF_S = float(os.getenv("CRAWL_RETRY_BACKOFF_S", "0.5"))

# EL3 (2026-09-03) — 429 is the canonical rate-limit response and LEARNINGS'
# review checklist names it FIRST in the retryable list, but the retry set was
# 5xx only ("4xx is deterministic"), so a throttled host was never retried. A
# 429 is not a statement about the destination; it is a statement about us.
_RETRYABLE_STATUSES = frozenset({429})
# `Retry-After` is honoured when present, but bounded: a host answering
# "Retry-After: 3600" must not stall a crawl for an hour.
_RETRY_AFTER_MAX_S = float(os.getenv("CRAWL_RETRY_AFTER_MAX_S", "5"))


def _retry_after_seconds(response) -> float | None:
    """Seconds to wait per a ``Retry-After`` header, capped, or None.

    Accepts both forms RFC 9110 §10.2.3 allows: delta-seconds and an HTTP date.
    """
    raw = (response.headers.get("retry-after") or "").strip()
    if not raw:
        return None
    try:
        # `float(int(raw))` raised OverflowError on a 309-to-4300-digit header —
        # int() succeeds, float() cannot represent it — and OverflowError is not
        # a ValueError, so it escaped `fetch_page` (whose try catches only httpx
        # errors) and aborted the whole crawl. The header is parsed on EVERY
        # response, so the audited site's own home page carrying one returned a
        # silent zero-page audit. Third-party controllable via any outbound link.
        # Cap on the INT before converting; never let this function raise.
        seconds = int(raw)
        if seconds >= int(_RETRY_AFTER_MAX_S):
            return _RETRY_AFTER_MAX_S
        return max(0.0, min(float(seconds), _RETRY_AFTER_MAX_S))
    except (ValueError, OverflowError):
        pass
    try:
        from email.utils import parsedate_to_datetime

        when = parsedate_to_datetime(raw)
        if when is None:
            return None
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        return max(0.0, min((when - now).total_seconds(), _RETRY_AFTER_MAX_S))
    except Exception:  # noqa: BLE001 — a malformed header is never a crawl failure
        return None
_DEFAULT_USER_AGENT = os.getenv(
    "CRAWLER_USER_AGENT",
    "NonprofitCrawler/1.0 (+https://github.com/dbgnvan2/talkingtoad)",
)
_MAX_REDIRECTS = 10

# Path patterns that indicate a login redirect (spec §2.9)
_LOGIN_PATHS: frozenset[str] = frozenset(
    ["/login", "/logout", "/signin", "/signout", "/wp-login.php", "/user/login", "/user/logout"]
)


def _is_private_ip(ip_str: str) -> bool:
    """Return True if *ip_str* is a private, loopback, or link-local address."""
    try:
        addr = ipaddress.ip_address(ip_str)
    except ValueError:
        return False
    return addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_reserved


# Resolution decisions, memoised. is_ssrf_safe calls getaddrinfo, which takes
# no timeout and is not cached by Python. The image passes made it hot — up to
# 150 HEADs plus 150 GETs per job, each with its own lookup, every one inside
# the timed window that IMG_SLOW_LOAD is scored from. A 400 ms resolver was
# measurably being reported as 415 ms of image load time.
_SSRF_CACHE: dict[str, tuple[float, bool]] = {}
_SSRF_CACHE_TTL_S = float(os.getenv("TT_SSRF_CACHE_TTL_S", "120"))
_SSRF_CACHE_MAX = 2048


def _local_targets_allowed() -> bool:
    """True only for TT_ALLOW_LOCAL_TARGETS=1 outside production.

    Production is ``api.env.is_production`` — the one definition the app
    itself uses — so the two cannot drift (a hand-copied list here had
    already lost Render's marker before it shipped).
    """
    from api.env import is_production
    return os.getenv("TT_ALLOW_LOCAL_TARGETS", "").strip() == "1" and not is_production()


def is_ssrf_safe(url: str) -> bool:
    """Return True if the URL's hostname does **not** resolve to a private IP.

    Used to block SSRF attacks where a user-supplied URL targets internal
    services (localhost, 169.254.x.x, 10.x.x.x, 192.168.x.x, etc.).

    Resolution failures are NOT one case, and the difference decides the
    answer:

    * ``gaierror`` — the resolver answered "no such host" (or is down).
      **Allow.** httpx resolves through the same resolver, so the fetch that
      follows fails anyway, and denying here would report every dead external
      link as a security block instead of the broken link it is — link_router
      checks every outbound link through this function.
    * any other ``OSError`` — we could not *attempt* the check. ``EMFILE`` /
      ``ENOMEM`` under load says nothing about the host. **Deny.** This
      returned True until 2026-08-31, so file-descriptor exhaustion made every
      URL evaluate as safe at exactly the moment the process was least
      healthy — and the image passes put this guard on a far hotter path
      (up to 150 HEADs plus 150 GETs per job), making those conditions much
      more reachable. An unverifiable URL is not a verified-safe one.

    Neither outcome is cached: both are transient, and caching one would turn a
    single blip into a whole TTL of unchecked fetches (P1).
    """
    import time as _time

    try:
        hostname = urlparse(url).hostname
    except ValueError:
        return False
    if not hostname:
        return False

    now = _time.monotonic()
    cached = _SSRF_CACHE.get(hostname)
    if cached and now - cached[0] < _SSRF_CACHE_TTL_S:
        return cached[1]

    # Quick check for obvious private hostnames. Phase 3 (2026-09-02): the
    # Playwright happy path crawls the golden fixture site on loopback, so
    # TT_ALLOW_LOCAL_TARGETS=1 admits LOOPBACK ONLY (never 10/172/192 space),
    # and only when no production marker is set — the flag is inert in the
    # container even if someone exports it there.
    if hostname in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
        return hostname != "0.0.0.0" and _local_targets_allowed()

    try:
        infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror:
        logger.debug("ssrf_unresolvable", extra={"hostname": hostname})
        return True
    except OSError as exc:
        logger.warning(
            "ssrf_unverifiable",
            extra={"hostname": hostname, "errno": getattr(exc, "errno", None),
                   "error": str(exc)},
        )
        return False

    for _family, _, _, _, sockaddr in infos:
        if _is_private_ip(sockaddr[0]):
            if len(_SSRF_CACHE) >= _SSRF_CACHE_MAX:
                _SSRF_CACHE.clear()
            _SSRF_CACHE[hostname] = (now, False)
            return False

    if len(_SSRF_CACHE) >= _SSRF_CACHE_MAX:
        _SSRF_CACHE.clear()
    _SSRF_CACHE[hostname] = (now, True)
    return True


# Item 4.4 — the size vocabulary, named once. See FetchResult.response_size_source.
SIZE_FROM_BODY = "body"
SIZE_FROM_HEADER = "header"
SIZE_UNREPORTED = "unreported"


def header_content_length(headers: dict[str, str] | None) -> int | None:
    """The Content-Length header as an int, or None when it is absent or junk.

    None, not 0: a server that sends no Content-Length has told us nothing, and
    0 is a number a reader will divide, compare and print.
    """
    if not headers:
        return None
    raw = headers.get("content-length")
    if raw is None:
        raw = headers.get("Content-Length")
    if raw is None:
        return None
    try:
        value = int(raw)
    except (ValueError, TypeError):
        return None
    return value if value >= 0 else None


def resolve_size(result: "FetchResult") -> tuple[int | None, str]:
    """(bytes, source) for an asset's weight — the ONE place this is decided.

    `fetch_page` only reads the body for HTML, PDF and text/*, so for an image
    the size can come from nowhere but the header; and a `FetchResult` built by
    an older call site (or a test) may carry the header without
    `response_size_source`. Both the display path (`parser.parse_page`) and the
    scoring path (`checkers.images.check_asset`) call this, so the two can never
    disagree about whether a size was measured (P13).

    Returns (None, "unreported") when no size is available. A caller must not
    turn that None into 0.
    """
    header = header_content_length(result.headers)
    if result.response_size_bytes:
        # A positive count with no "body" stamp: an older construction, or a
        # header-derived size. Trust the number, name its weaker provenance.
        source = (SIZE_FROM_BODY
                  if result.response_size_source == SIZE_FROM_BODY
                  else SIZE_FROM_HEADER)
        return result.response_size_bytes, source
    if header:
        return header, SIZE_FROM_HEADER
    if result.response_size_source == SIZE_FROM_BODY:
        # A body WAS read and it really was empty. Measured, and zero.
        return 0, SIZE_FROM_BODY
    if header == 0:
        # The server explicitly said zero bytes. Also an answer.
        return 0, SIZE_FROM_HEADER
    return None, SIZE_UNREPORTED


@dataclass
class FetchResult:
    """Result of fetching a single URL.

    Attributes:
        url: The URL that was originally requested.
        final_url: The URL after following all redirects.
        status_code: HTTP status code of the final response (0 if request failed).
        first_status_code: HTTP status code of the first response in a redirect chain
            (same as status_code when there are no redirects).
        headers: Response headers from the final response.
        html: Response body text, or None if the response was not HTML or request failed.
        text: Decoded body for non-HTML text/* responses (e.g. text/plain llms.txt),
            or None. HTML bodies go to ``html``, not here.
        redirect_chain: Ordered list of intermediate URLs visited (not including final_url).
        is_login_redirect: True if a redirect in the chain pointed to a login path.
        error: Error message if the request failed, None on success.
    """

    url: str
    final_url: str
    status_code: int
    first_status_code: int = 0
    headers: dict[str, str] = field(default_factory=dict)
    html: str | None = None
    text: str | None = None          # decoded body for non-HTML text/* (e.g. text/plain llms.txt)
    content: bytes | None = None     # raw response body for non-HTML (e.g. PDFs)
    content_type: str = ""           # normalised value from Content-Type header
    redirect_chain: list[str] = field(default_factory=list)
    is_login_redirect: bool = False
    response_size_bytes: int = 0
    # Item 4.4 (2026-11-29) — WHERE that number came from, because 0 was
    # ambiguous between "the body is empty" and "nobody told us the size".
    #   "body"       — the response body was read and counted; exact.
    #   "header"     — Content-Length, as the server stated it; not verified.
    #   "unreported" — no body was read and no usable Content-Length, so
    #                  `response_size_bytes` is 0 for want of an answer and
    #                  means NOTHING about the asset's real weight.
    # A chunked 8 MB image arrives here as ("unreported", 0), and every reader
    # must render and score that differently from a measured 0 (P31/P12).
    # Spec:  docs/functional-specification.md §4.38
    # Tests: tests/test_asset_size_is_measured_or_declared.py
    response_size_source: str = SIZE_UNREPORTED
    error: str | None = None

    @property
    def is_redirect(self) -> bool:
        return bool(self.redirect_chain)

    @property
    def redirect_count(self) -> int:
        return len(self.redirect_chain)


_MAX_HTML_BYTES = 5 * 1024 * 1024  # 5 MB — refuse to parse larger HTML pages


async def fetch_page(
    url: str,
    client: httpx.AsyncClient,
    *,
    is_head: bool = False,
    timeout: float | None = None,
    bypass_cache: bool = False,
) -> FetchResult:
    """Fetch *url* and return a :class:`FetchResult`.

    Uses streaming so that non-HTML responses (PDFs, images, large binaries in
    /wp-content/uploads/ etc.) never block the crawler waiting for a full
    download.  Only HTML responses are read into memory, up to _MAX_HTML_BYTES.

    Follows redirects automatically (up to ``_MAX_REDIRECTS`` hops).
    Records the full redirect chain and detects login redirects.

    Args:
        url: The URL to fetch.
        client: A configured ``httpx.AsyncClient`` with appropriate headers.
        is_head: If True, issue a HEAD request (used for external link checking).
        bypass_cache: If True, send Cache-Control/Pragma no-cache headers so
            CDNs and server-side caches (Cloudflare, WP Rocket, etc.) return
            a fresh copy.  Used during rescan to see just-applied fixes.
    """
    method = "HEAD" if is_head else "GET"
    extra_headers: dict[str, str] = {}
    if bypass_cache:
        extra_headers["Cache-Control"] = "no-cache, no-store"
        extra_headers["Pragma"] = "no-cache"

    # v2.3 (M0.6.10) SSRF pre-check on the initial URL itself.
    # Previously the check only ran after the response on the redirect chain,
    # which meant the initial request was already issued to the target (could
    # have side effects on internal services). Now we refuse to issue the
    # request at all if the initial URL resolves to a private address.
    # Defense-in-depth: callers (engine, sitemap, advisor, etc.) should also
    # gate their inputs, but this is the universal backstop for anything that
    # goes through fetch_page() — including the AMP HEAD check in engine.py:820
    # where attacker-controlled <link rel="amphtml"> could otherwise point at
    # 169.254.169.254 (AWS metadata).
    if not is_ssrf_safe(url):
        logger.warning("ssrf_initial_blocked", extra={"url": url})
        return FetchResult(
            url=url, final_url=url, status_code=0,
            error="SSRF_BLOCKED: URL resolves to a private/internal network",
        )

    # Retry loop (R0.3): only transient failures are retried — network
    # errors/timeouts (httpx.RequestError) and 5xx responses — with exponential
    # backoff. Deterministic outcomes (2xx/3xx/4xx, redirect loops, SSRF blocks)
    # return immediately and are never retried.
    for attempt in range(_MAX_RETRIES + 1):
        try:
            async with client.stream(
                method,
                url,
                timeout=timeout if timeout is not None else _DEFAULT_TIMEOUT,
                follow_redirects=True,
                headers=extra_headers,
            ) as response:
                # Captured inside the block: `response` outlives the `with` in
                # Python, but its stream is closed by then and reading off a
                # closed object later is a trap waiting for a refactor (EL3).
                retry_after_hdr = _retry_after_seconds(response)
                redirect_chain = [str(r.url) for r in response.history]
                final_url = str(response.url)

                # SSRF protection on redirect chain: reject if any hop resolves to a private IP
                for hop_url in redirect_chain + [final_url]:
                    if not is_ssrf_safe(hop_url):
                        logger.warning("ssrf_redirect_blocked", extra={"url": url, "blocked_hop": hop_url})
                        return FetchResult(
                            url=url, final_url=hop_url, status_code=0,
                            error="SSRF_BLOCKED: redirect to private/internal network",
                        )

                is_login_redirect = _check_login_redirect(redirect_chain + [final_url])
                first_status = response.history[0].status_code if response.history else response.status_code
                content_type = response.headers.get("content-type", "").split(";")[0].strip().lower()

                html: str | None = None
                text: str | None = None
                is_html = "html" in content_type
                is_pdf = "pdf" in content_type
                # Non-HTML text/* bodies (llms.txt, ai.txt, robots.txt) must be
                # decoded so structural checks in engine.py can read them.
                is_text = content_type.startswith("text/") and not is_html
                result_size = 0
                size_source = SIZE_UNREPORTED

                if not is_head and (is_html or is_pdf or is_text):
                    raw = await response.aread()
                    result_size = len(raw)
                    size_source = SIZE_FROM_BODY
                    if len(raw) <= _MAX_HTML_BYTES:
                        if is_html:
                            html = raw.decode(response.encoding or "utf-8", errors="replace")
                        elif is_text:
                            text = raw.decode(response.encoding or "utf-8", errors="replace")
                        result_content = raw if is_pdf else None
                    else:
                        logger.warning(
                            "content_too_large",
                            extra={"url": url, "bytes": len(raw), "type": content_type},
                        )
                        result_content = None
                else:
                    result_content = None
                    # Item 4.4: the body was not read, so the header is all
                    # there is — and when the server sends none (chunked
                    # transfer, the common case for a CDN image), the size is
                    # NOT 0, it is unknown.
                    header_size = header_content_length(dict(response.headers))
                    if header_size is None:
                        result_size = 0
                        size_source = SIZE_UNREPORTED
                    else:
                        result_size = header_size
                        size_source = SIZE_FROM_HEADER

                result = FetchResult(
                    url=url,
                    final_url=final_url,
                    status_code=response.status_code,
                    first_status_code=first_status,
                    headers=dict(response.headers),
                    html=html,
                    text=text,
                    content=result_content,
                    content_type=content_type,
                    redirect_chain=redirect_chain,
                    is_login_redirect=is_login_redirect,
                    response_size_bytes=result_size,
                    # Item 4.4: a body that was read is measured; anything else
                    # is the server's word for it, or nothing at all.
                    response_size_source=size_source,
                )

        except httpx.TooManyRedirects:
            # Deterministic — never retry.
            logger.warning("redirect_loop_detected", extra={"url": url})
            return FetchResult(url=url, final_url=url, status_code=0, error="REDIRECT_LOOP")
        except httpx.RequestError as exc:
            # Transient network error / timeout — retry with backoff if attempts remain.
            if attempt < _MAX_RETRIES:
                logger.info("fetch_retry", extra={"url": url, "attempt": attempt + 1, "error": str(exc)})
                await asyncio.sleep(_RETRY_BACKOFF_S * (2 ** attempt))
                continue
            logger.warning("fetch_error", extra={"url": url, "error": str(exc)})
            return FetchResult(url=url, final_url=url, status_code=0, error=str(exc))
        except httpx.InvalidURL as exc:
            # LX1 (2026-10-07). Deterministic, and NOT a statement about the
            # destination: we never managed to issue a request. The URL as
            # written cannot be built into one — a control character, or an
            # unclosed attribute quote in the page's HTML that let the href
            # swallow hundreds of characters of surrounding markup.
            #
            # This handler is load-bearing, not defensive. `httpx.InvalidURL`
            # subclasses bare `Exception` — NOT `HTTPError` and NOT
            # `RequestError` — so it matched neither of the handlers above and
            # escaped this module entirely. It surfaced in whichever
            # `except Exception` was furthest up: the job-failure handler in
            # `routers/crawl.py`. One malformed href on one page of
            # kcfamilysystems.org therefore aborted the whole audit *after*
            # 109 pages had been crawled, and discarded every finding.
            #
            # Not retried: the URL cannot become valid between attempts.
            logger.warning("fetch_invalid_url", extra={"url": url, "error": str(exc)})
            return FetchResult(url=url, final_url=url, status_code=0,
                               error=f"INVALID_URL: {exc}")
        except (httpx.StreamError, httpx.HTTPError) as exc:
            # The rest of httpx's own taxonomy, covered together because the
            # reason is the same: these derive from neither `RequestError` nor
            # from anything `fetch_page` is contracted to let out, so each one
            # is a latent abort of the whole crawl (LX1).
            #
            #   * `StreamError` (StreamClosed/StreamConsumed/...) — the response
            #     stream was read or used after `client.stream` closed it. The
            #     `with` block below already carries a comment warning that a
            #     refactor can reach this; this is where it lands.
            #   * `HTTPError` / `HTTPStatusError` — `raise_for_status`, unused
            #     on this path today. Listed so the hole cannot be reopened by
            #     introducing one.
            #
            # `httpx.CookieConflict` / `RequestNotRead` are deliberately left to
            # the per-link guard in the engine (LX2): they cannot arise from
            # this code path, so catching them here would hide a real defect
            # rather than contain a library failure.
            logger.warning("fetch_httpx_error",
                           extra={"url": url, "error": str(exc),
                                  "error_class": type(exc).__name__})
            return FetchResult(url=url, final_url=url, status_code=0,
                               error=f"{type(exc).__name__.upper()}: {exc}")

        # Got a response. Retry transient 5xx responses and rate limits (EL3).
        _transient = (500 <= result.status_code <= 599
                      or result.status_code in _RETRYABLE_STATUSES)
        if _transient and attempt < _MAX_RETRIES:
            wait = retry_after_hdr
            if wait is None:
                wait = _RETRY_BACKOFF_S * (2 ** attempt)
            logger.info(
                "fetch_retry_transient",
                extra={"url": url, "attempt": attempt + 1,
                       "status": result.status_code, "wait_s": wait},
            )
            await asyncio.sleep(wait)
            continue

        logger.debug(
            "page_fetched",
            extra={
                "url": url,
                "final_url": final_url,
                "status_code": result.status_code,
                "redirect_count": result.redirect_count,
                "is_login_redirect": is_login_redirect,
            },
        )
        return result


def make_client(user_agent: str | None = None) -> httpx.AsyncClient:
    """Return a configured ``httpx.AsyncClient`` for crawling."""
    return httpx.AsyncClient(
        headers={"User-Agent": user_agent or _DEFAULT_USER_AGENT},
        follow_redirects=True,
        max_redirects=_MAX_REDIRECTS,
    )


def make_ssrf_guarded_client(user_agent: str | None = None) -> httpx.AsyncClient:
    """Like :func:`make_client`, but refuses requests/redirects to internal hosts.

    ``fetch_page`` enforces per-hop SSRF checks for the crawl path; auxiliary
    fetchers (content-type discovery) issue raw ``client.get()`` calls and follow
    redirects, so they must carry the same guarantee (CLAUDE.md Security Defaults:
    private/internal IPs blocked at start *and* on every redirect hop). A request
    hook validates each top-level request URL; a response hook validates each
    redirect ``Location`` before it is followed — so a public host that 302s to
    ``169.254.169.254`` / ``10.x`` / ``localhost`` is refused, not fetched.
    """

    async def _guard_request(request: httpx.Request) -> None:
        # is_ssrf_safe resolves DNS (socket.getaddrinfo, which takes no
        # timeout), so it runs off the event loop. This hook fires for every
        # request and every redirect hop, and the image passes put it on a hot
        # path: a page naming images on a domain whose nameservers blackhole
        # would otherwise stall the whole crawler, serially, per image.
        if not await asyncio.to_thread(is_ssrf_safe, str(request.url)):
            raise httpx.RequestError(f"SSRF_BLOCKED request to {request.url}", request=request)

    async def _guard_redirect(response: httpx.Response) -> None:
        if response.is_redirect:
            loc = response.headers.get("location")
            if loc and not await asyncio.to_thread(
                    is_ssrf_safe, str(response.url.join(loc))):
                raise httpx.RequestError(
                    f"SSRF_BLOCKED redirect to {loc}", request=response.request
                )

    return httpx.AsyncClient(
        headers={"User-Agent": user_agent or _DEFAULT_USER_AGENT},
        follow_redirects=True,
        max_redirects=_MAX_REDIRECTS,
        event_hooks={"request": [_guard_request], "response": [_guard_redirect]},
    )


def make_ssrf_guarded_sync_client(
    *, timeout: float | None = None, headers: dict[str, str] | None = None,
) -> httpx.Client:
    """The synchronous twin of :func:`make_ssrf_guarded_client`.

    Phase 6 covered the async clients and the class test that keeps them
    covered — and the test matched ``httpx.AsyncClient`` only, so it walked
    straight past the one SYNCHRONOUS client in the codebase: the advisor's
    page fetch, which checked ``is_ssrf_safe`` on the URL the user supplied and
    then followed redirects without checking a single hop. A guard that cannot
    see one of the two ways to build a client is not a guard for the class, so
    the factory and the widened test land together.

    Hooks are synchronous here, and ``is_ssrf_safe`` is called directly rather
    than through ``asyncio.to_thread``: there is no event loop to protect, and
    this path fetches one page per request rather than one per image.
    """

    def _guard_request(request: httpx.Request) -> None:
        if not is_ssrf_safe(str(request.url)):
            raise httpx.RequestError(
                f"SSRF_BLOCKED request to {request.url}", request=request)

    def _guard_redirect(response: httpx.Response) -> None:
        if response.is_redirect:
            loc = response.headers.get("location")
            if loc and not is_ssrf_safe(str(response.url.join(loc))):
                raise httpx.RequestError(
                    f"SSRF_BLOCKED redirect to {loc}", request=response.request)

    merged = {"User-Agent": _DEFAULT_USER_AGENT}
    if headers:
        merged.update(headers)
    return httpx.Client(
        headers=merged,
        timeout=timeout,
        follow_redirects=True,
        max_redirects=_MAX_REDIRECTS,
        event_hooks={"request": [_guard_request], "response": [_guard_redirect]},
    )


def _check_login_redirect(urls: list[str]) -> bool:
    """Return True if any URL in *urls* is a login-type path."""
    for url in urls:
        path = urlparse(url).path
        if path in _LOGIN_PATHS:
            return True
    return False
