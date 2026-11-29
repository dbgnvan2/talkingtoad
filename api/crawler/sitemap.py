"""
Sitemap auto-discovery and parsing for the TalkingToad crawler.

Implements spec §3.1.7.
"""

import asyncio
import gzip
import io
import logging
import re
from urllib.parse import urlparse, urljoin

import httpx
from bs4 import BeautifulSoup

from api.crawler.fetcher import is_ssrf_safe

logger = logging.getLogger(__name__)

_FETCH_TIMEOUT = 5.0
_STANDARD_SITEMAP_PATH = "/sitemap.xml"

# Phase 6: how many levels of `<sitemapindex>` nesting to follow. A visited set
# alone does not bound the recursion — an index can name a fresh URL at every
# level indefinitely — so both guards are needed. Real sitemaps nest one level
# (index → children); WordPress and Yoast both do. Six leaves room for an
# unusual site while keeping a hostile one to six fetches instead of hundreds.
# Documented in docs/thresholds.md.
_MAX_SITEMAP_DEPTH = 6


# Child-sitemap filename → content-type classifiers. Two conventions are
# common and both encode the post type / taxonomy in the child sitemap's name:
#   • WordPress core (5.5+):  wp-sitemap-posts-{type}-N.xml,
#                             wp-sitemap-taxonomies-{taxonomy}-N.xml
#   • Yoast / Rank Math:      {type}-sitemap.xml, {type}-sitemap1.xml
# The leaf page URLs inside each child are otherwise indistinguishable (a Page
# and a Post can share an identical permalink shape), so this filename signal is
# the only reliable way to group sitemap URLs by content type without REST.
_CORE_POSTS_RE = re.compile(r"^wp-sitemap-posts-([a-z0-9_]+?)(?:-\d+)?$")
_CORE_TAX_RE = re.compile(r"^wp-sitemap-taxonomies-([a-z0-9_]+?)(?:-\d+)?$")
_YOAST_RE = re.compile(r"^([a-z0-9_]+?)-sitemap\d*$")

# Taxonomy slugs that represent category archives (grouped under "category").
_CATEGORY_TAXONOMY_SLUGS: frozenset[str] = frozenset({"category", "categories"})


def classify_child_sitemap(url: str) -> str | None:
    """Return the content-type key encoded in a child sitemap's filename.

    Returns a post-type slug (``"page"``, ``"post"``, or a custom slug like
    ``"event"``), ``"category"`` for category-archive sitemaps, or ``None`` when
    the filename carries no recognisable type signal.
    """
    seg = url.rstrip("/").rsplit("/", 1)[-1].lower()
    if seg.endswith(".gz"):
        seg = seg[:-3]
    if seg.endswith(".xml"):
        seg = seg[:-4]

    m = _CORE_POSTS_RE.match(seg)
    if m:
        return m.group(1)

    m = _CORE_TAX_RE.match(seg)
    if m:
        tax = m.group(1)
        return "category" if tax in _CATEGORY_TAXONOMY_SLUGS else tax

    m = _YOAST_RE.match(seg)
    if m:
        head = m.group(1)
        return "category" if head in _CATEGORY_TAXONOMY_SLUGS else head

    return None


class SitemapResult:
    """Outcome of sitemap discovery and parsing.

    Attributes:
        urls (list[str]): All ``<loc>`` URLs extracted from the sitemap(s).
        found (bool): True if a sitemap was successfully located and parsed.
        missing_issue (dict | None): ``SITEMAP_MISSING`` issue dict when not found.
        source_url (str | None): The URL from which the sitemap was actually read.
        grouped (dict[str, list[str]] | None): When the root was a
            ``<sitemapindex>``, maps each content-type key (from
            :func:`classify_child_sitemap`) to the leaf URLs of its child
            sitemap(s). ``None`` for a flat ``<urlset>`` where no per-type signal
            exists. Used by scan-scoping to build a per-content-type allowlist
            without the WordPress REST API.
    """

    def __init__(
        self,
        urls: list[str],
        found: bool,
        missing_issue: dict | None,
        source_url: str | None,
        grouped: dict[str, list[str]] | None = None,
        reachable: bool = True,
    ) -> None:
        self.urls = urls
        self.found = found
        self.missing_issue = missing_issue
        self.source_url = source_url
        self.grouped = grouped
        # SD2.3 (CLN0): True if the site was reached (any candidate returned a
        # definitive HTTP status < 500), False if every candidate raised a
        # network/timeout error or 5xx after retries — so a caller can tell
        # "reached, no typed sitemap" from "couldn't reach the site". Always True
        # when found. Computed accurately by fetch_sitemap_recursive (the variant
        # scope discovery consumes); defaults True elsewhere.
        self.reachable = reachable


async def fetch_sitemap(
    base_url: str,
    client: httpx.AsyncClient,
    *,
    sitemap_url_override: str | None = None,
    robots_sitemap_urls: list[str] | None = None,
) -> SitemapResult:
    """Discover and parse the sitemap for the site at *base_url*.

    Discovery order (spec §3.1.7):
    1. ``sitemap_url_override`` if provided.
    2. ``/sitemap.xml`` on the base domain.
    3. ``Sitemap:`` URLs found in robots.txt (``robots_sitemap_urls``).

    If none succeed, returns a ``SitemapResult`` with ``found=False`` and a
    ``SITEMAP_MISSING`` info issue.
    """
    candidates: list[str] = []

    if sitemap_url_override:
        candidates.append(sitemap_url_override)
    else:
        parsed = urlparse(base_url)
        candidates.append(f"{parsed.scheme}://{parsed.netloc}{_STANDARD_SITEMAP_PATH}")
        if robots_sitemap_urls:
            candidates.extend(robots_sitemap_urls)

    for candidate in candidates:
        result = await _try_fetch_sitemap(candidate, client)
        if result is not None:
            return result

    logger.warning("sitemap_missing", extra={"base_url": base_url})
    return SitemapResult(
        urls=[],
        found=False,
        missing_issue={
            "code": "SITEMAP_MISSING",
            "severity": "info",
            "category": "sitemap",
            "message": "No sitemap found. A sitemap helps search engines discover all pages on your site.",
        },
        source_url=None,
    )


async def _sitemap_url_is_safe(url: str) -> bool:
    """Whether *url* may be fetched at all.

    Phase 6. Every URL this module fetches below the root is **remote content**:
    a `<loc>` inside a `<sitemapindex>` is chosen by the site being audited, and
    `robots_sitemap_urls` comes out of its robots.txt. Those were fetched with no
    check of any kind, so a site did not even need a redirect trick — it could
    name `http://169.254.169.254/...` as a child sitemap and have it fetched.

    The check lives here rather than only in the caller's client because this
    module issues raw `client.get()` calls, and a future caller passing a bare
    client would silently remove the guarantee — which is exactly how this
    shipped. The guarded factory is still used at the call sites, because it
    also validates each redirect hop, which this cannot see.

    DNS resolution has no timeout, so it runs off the event loop.
    """
    if await asyncio.to_thread(is_ssrf_safe, url):
        return True
    logger.warning("sitemap_ssrf_blocked", extra={"url": url})
    return False


async def _try_fetch_sitemap(
    url: str, client: httpx.AsyncClient
) -> SitemapResult | None:
    """Attempt to fetch and parse a sitemap at *url*.

    Returns a populated :class:`SitemapResult` on success, or ``None`` if the
    URL is unreachable or returns a non-200 status.
    """
    if not await _sitemap_url_is_safe(url):
        return None

    try:
        response = await client.get(url, timeout=_FETCH_TIMEOUT, follow_redirects=True)
    except httpx.RequestError as exc:
        logger.debug(
            "sitemap_fetch_error", extra={"url": url, "error": str(exc)}
        )
        return None

    if response.status_code != 200:
        logger.debug(
            "sitemap_not_found",
            extra={"url": url, "status_code": response.status_code},
        )
        return None

    content = _decompress(response)
    urls = _parse_sitemap_content(content, url, client)

    if not urls and not _is_valid_sitemap_xml(content):
        return None

    logger.info(
        "sitemap_fetched",
        extra={"url": url, "url_count": len(urls)},
    )
    return SitemapResult(urls=urls, found=True, missing_issue=None, source_url=url)


def _decompress(response: httpx.Response) -> bytes:
    """Return the raw bytes of *response*, decompressing gzip if needed."""
    content_encoding = response.headers.get("content-encoding", "")
    raw = response.content

    if content_encoding == "gzip" or _is_gzip_bytes(raw):
        try:
            return gzip.decompress(raw)
        except Exception:
            pass  # Fall through — try parsing as-is

    return raw


def _is_gzip_bytes(data: bytes) -> bool:
    """Return True if *data* starts with the gzip magic bytes."""
    return len(data) >= 2 and data[0] == 0x1F and data[1] == 0x8B


def _is_valid_sitemap_xml(content: bytes) -> bool:
    """Return True if *content* looks like a sitemap XML document."""
    try:
        soup = BeautifulSoup(content, "lxml-xml")
        return bool(soup.find("urlset") or soup.find("sitemapindex"))
    except Exception:
        return False


def _parse_sitemap_content(
    content: bytes,
    source_url: str,
    client: httpx.AsyncClient,
) -> list[str]:
    """Parse sitemap XML *content* and return all ``<loc>`` page URLs.

    Handles both ``<urlset>`` (standard) and ``<sitemapindex>`` (index) documents.
    Child sitemaps within an index are fetched synchronously here — callers
    that need true async recursion should use :func:`fetch_sitemap` instead.

    Note: This function is intentionally synchronous for the parsing phase.
    Nested index fetching is done via a fresh async call chain in the async
    variant below.
    """
    soup = BeautifulSoup(content, "lxml-xml")

    # AF8: `find_all("loc")` matches on LOCAL name, so it also picks up
    # `<image:loc>` from the sitemap-image extension that Yoast nests inside each
    # `<url>` entry. On livingsystems.ca that pulled 97 image files into the page
    # set (236 "pages" for a 139-page site): the count shown to the user was
    # inflated by 70%, the image URLs were seeded into the crawl queue and
    # fetched as pages, and every sitemap-membership comparison ran against a
    # polluted set. Only a `<loc>` whose direct parent is `<url>` (urlset) or
    # `<sitemap>` (index) is a page URL.
    # Spec:  docs/pending/2026-08-30_audit-fixes.md#AF8
    # Tests: tests/test_sitemap_image_loc.py
    def _page_locs(parent_name: str) -> list[str]:
        return [
            loc.get_text(strip=True)
            for loc in soup.find_all("loc")
            if loc.parent is not None and loc.parent.name == parent_name
        ]

    if soup.find("sitemapindex"):
        # Index sitemap — collect child sitemap <loc> values.
        # Actual fetching of children is handled by the async caller.
        return _page_locs("sitemap")

    # Standard urlset sitemap
    return _page_locs("url")


async def fetch_sitemap_recursive(
    base_url: str,
    client: httpx.AsyncClient,
    *,
    sitemap_url_override: str | None = None,
    robots_sitemap_urls: list[str] | None = None,
) -> SitemapResult:
    """Like :func:`fetch_sitemap` but fully resolves sitemap index files.

    When the root sitemap is a ``<sitemapindex>``, each child is fetched in
    turn and all ``<loc>`` URLs are aggregated.
    """
    candidates: list[str] = []

    if sitemap_url_override:
        candidates.append(sitemap_url_override)
    else:
        parsed = urlparse(base_url)
        candidates.append(f"{parsed.scheme}://{parsed.netloc}{_STANDARD_SITEMAP_PATH}")
        if robots_sitemap_urls:
            candidates.extend(robots_sitemap_urls)

    any_reached = False
    # One visited set across all candidates: /sitemap.xml and a robots.txt
    # Sitemap: directive frequently name the same file, and a cycle can run
    # between two candidates as easily as inside one.
    seen: set[str] = set()
    for candidate in candidates:
        result, reached = await _fetch_and_resolve(candidate, client, seen=seen)
        any_reached = any_reached or reached
        if result is not None:
            return result  # found ⇒ reachable=True (dataclass default)

    logger.warning("sitemap_missing", extra={"base_url": base_url})
    return SitemapResult(
        urls=[],
        found=False,
        missing_issue={
            "code": "SITEMAP_MISSING",
            "severity": "info",
            "category": "sitemap",
            "message": "No sitemap found. A sitemap helps search engines discover all pages on your site.",
        },
        source_url=None,
        # SD2.3: distinguish "reached the site, no typed sitemap" (retryable=False
        # downstream) from "couldn't reach the site at all" (retryable=True).
        reachable=any_reached,
    )


async def _fetch_and_resolve(
    url: str, client: httpx.AsyncClient, *,
    seen: set[str] | None = None, depth: int = 0,
) -> tuple[SitemapResult | None, bool]:
    """Fetch *url*, resolve index files, and return ``(result_or_None, reached)``.

    ``reached`` (SD2.3 / CLN0) is True when the server gave a definitive HTTP
    answer (status < 500) — even a 404 or a non-sitemap 200 — and False only when
    the fetch raised a network/timeout error or returned 5xx (retryable). This
    lets ``fetch_sitemap_recursive`` distinguish "reached, no typed sitemap" from
    "couldn't reach the site". ``result`` is None whenever this candidate did not
    yield a usable sitemap, regardless of ``reached``.
    """
    # Phase 6, 6.3: a `<sitemapindex>` that names itself, or two that name each
    # other, recursed here with no visited set and no depth cap — one real
    # network fetch per level until the interpreter stopped it. `seen` catches
    # the cycle; the depth cap catches an index that names a FRESH URL at every
    # level, which a visited set cannot see.
    seen = seen if seen is not None else set()
    if url in seen:
        logger.warning("sitemap_cycle_skipped", extra={"url": url, "depth": depth})
        return None, True  # already answered for this URL; not a new failure
    seen.add(url)
    if depth > _MAX_SITEMAP_DEPTH:
        logger.warning("sitemap_depth_exceeded",
                       extra={"url": url, "depth": depth,
                              "max_depth": _MAX_SITEMAP_DEPTH})
        return None, True

    if not await _sitemap_url_is_safe(url):
        # Refused, not unreachable: the site answered nothing because nothing
        # was sent. `reached=True` keeps this out of the retryable bucket (P1),
        # since retrying refuses again.
        return None, True

    try:
        response = await client.get(url, timeout=_FETCH_TIMEOUT, follow_redirects=True)
    except httpx.RequestError as exc:
        logger.debug("sitemap_fetch_error", extra={"url": url, "error": str(exc)})
        return None, False  # transient — did not reach the site

    if response.status_code >= 500:
        return None, False  # retryable server error — treat as unreachable
    if response.status_code != 200:
        return None, True   # reached, definitive non-sitemap answer (e.g. 404)

    content = _decompress(response)
    soup = BeautifulSoup(content, "lxml-xml")

    if soup.find("sitemapindex"):
        # Fetch each child sitemap and aggregate. We keep both the flat URL list
        # (unchanged behaviour for existing callers) and a per-content-type
        # grouping keyed off each child sitemap's filename (for scan-scoping).
        # AF8: only <loc> directly under <sitemap>; never <image:loc>.
        child_urls_raw = [loc.get_text(strip=True) for loc in soup.find_all("loc")
                          if loc.parent is not None and loc.parent.name == "sitemap"]
        all_page_urls: list[str] = []
        grouped: dict[str, list[str]] = {}
        refused_children = 0
        for child_url in child_urls_raw:
            child_result, _child_reached = await _fetch_and_resolve(
                child_url, client, seen=seen, depth=depth + 1)
            if child_result is None:
                refused_children += 1
            if child_result is not None:
                all_page_urls.extend(child_result.urls)
                type_key = classify_child_sitemap(child_url)
                if type_key:
                    grouped.setdefault(type_key, []).extend(child_result.urls)
        if refused_children:
            # P2/P9: say what was left out. A child that was refused, cycled or
            # capped is a gap in the URL set, and a short list must never read
            # as a complete one.
            logger.warning("sitemap_children_not_resolved",
                           extra={"url": url, "refused": refused_children,
                                  "of": len(child_urls_raw)})
        if not all_page_urls and not child_urls_raw:
            return None, True  # reached (200), but the index was empty
        return SitemapResult(
            urls=all_page_urls,
            found=True,
            missing_issue=None,
            source_url=url,
            grouped=grouped or None,
        ), True

    # AF8: only <loc> directly under <url>. `find_all("loc")` matches on local
    # name, so it otherwise swallows the <image:loc> entries Yoast nests inside
    # each <url> — 97 image files entered the page set on livingsystems.ca.
    page_urls = [loc.get_text(strip=True) for loc in soup.find_all("loc")
                 if loc.parent is not None and loc.parent.name == "url"]
    if not page_urls and not soup.find("urlset"):
        return None, True  # reached (200), but not a sitemap document

    return SitemapResult(
        urls=page_urls, found=True, missing_issue=None, source_url=url
    ), True
