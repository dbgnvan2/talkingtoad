"""
Issue detection logic for the TalkingToad crawler.

**Facade (v2.6 M9.1 / Cycle K).** This module used to be a 2,567-line
monolith. In Cycle K the data structures, the catalogue, the make_issue
factory, the already-extracted ``_check_*`` helpers, and the standalone
checks (``check_asset``, ``check_url_structure``, ``check_amphtml_links``,
``check_cross_page``, ``issue_for_status``, ``issues_for_redirect``,
``_run_geo_checks`` + all GEO helpers) were moved into
``api/crawler/checkers/``. This file is now a thin orchestrator plus a set
of back-compat re-exports so that every existing caller
(``engine.py``, the routers, the test suite, the docs generator) can keep
``from api.crawler.issue_checker import ...`` unchanged.

See ``docs/pending/2026-05-28_issue-checker-split.md`` for the split spec.

The remaining inline body of ``check_page`` is the per-page orchestration
itself — it sets up shared state (banner-H1 suppression) and emits issues
in a specific interleaved order across domains. Further extraction of those
inline blocks into per-domain functions is follow-up work; it requires
either preserving the exact interleaved emission order (test-coupled) or
proving the order doesn't matter (whole-suite re-validation).
"""

import logging
import re
from datetime import datetime
from urllib.parse import urlparse

from api.crawler.parser import ParsedPage

# ── Back-compat re-exports from the new checkers package ────────────────
# Every name historically importable from ``api.crawler.issue_checker`` is
# re-exported here so that engine.py, routers, services, the docs
# generator, and the test suite continue to work without rewrites.
from api.crawler.checkers.registry import (  # noqa: F401
    Issue,
    _IssueSpec,
    _ISSUE_SCORING,
    _CATALOGUE,
    _AI_READINESS_CONFIDENCE,
    _STOP_WORDS,
    _GENERIC_ANCHOR_TEXTS,
    _DEFAULT_PAGE_SIZE_LIMIT_KB,
    _PDF_SIZE_LIMIT,
    _IMAGE_SIZE_LIMIT_KB,
    make_issue,
    issue_scope,
    severity_from_impact,
    _sig_words,
    _titles_mismatch,
)
from api.crawler.checkers import incomplete
from api.crawler.checkers.cross_page import (  # noqa: F401
    check_cross_page,
    drop_superseded_canonical,
    is_comparable_content,
)
from api.crawler.checkers.images import check_asset  # noqa: F401
from api.crawler.checkers.url_structure import check_url_structure  # noqa: F401
from api.crawler.checkers.crawlability import (  # noqa: F401
    check_amphtml_links,
    _check_crawlability,
)
from api.crawler.checkers.links import (  # noqa: F401
    EXTERNAL_UNVERIFIABLE_STATUSES,
    METHOD_REFUSED_STATUSES,
    external_link_issue,
    collapse_per_target_occurrences,
    occurrence_multiplier,
    PER_TARGET_CODES,
    issue_for_status,
    issues_for_redirect,
    check_placeholder_links,
    _is_trailing_slash_only,
    _is_case_normalise_only,
)
from api.crawler.checkers.security import _check_security  # noqa: F401
from api.crawler.checkers.analytics import _check_analytics  # noqa: F401
from api.crawler.checkers.metadata import (  # noqa: F401
    _check_canonical,
    check_homepage_agent_readiness,
)
from api.crawler.checkers.semantic_html import check_semantic_html  # noqa: F401
from api.crawler.checkers.headings import _check_headings  # noqa: F401
from api.crawler.checkers.ai_readiness import _run_geo_checks  # noqa: F401
from api.crawler.checkers.ai_readiness import check_content_date_stale_visible  # noqa: F401
from api.services.page_classifier import infer_page_type

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# M3.4: AI_NO_VISUAL_COMPANION
# ---------------------------------------------------------------------------

_VISUAL_COMPANION_PAGE_TYPES = frozenset({"article", "service", "faq"})


def _check_ai_no_visual_companion(
    url: str,
    page: ParsedPage,
    is_indexable: bool,
) -> list[Issue]:
    """Flag text-heavy content pages that lack any visual companion."""
    if not is_indexable:
        return []

    page_type = infer_page_type(page)
    if page_type not in _VISUAL_COMPANION_PAGE_TYPES:
        return []

    word_count = page.word_count or 0
    if word_count <= 300:
        return []

    image_count = len(page.image_urls or [])
    if image_count > 0:
        return []

    return [make_issue(
        "AI_NO_VISUAL_COMPANION",
        url,
        extra={
            "page_type": page_type,
            "word_count": page.word_count,
        },
    )]


# ---------------------------------------------------------------------------
# Per-page orchestrator
# ---------------------------------------------------------------------------
#
# This function is intentionally NOT factored into per-domain helpers in this
# cycle. The emission order across domains is interleaved (e.g. canonical →
# canonical-self → lang → title-h1 mismatch → headings, then favicon →
# crawlability → sitemap → security → pagination → ...), and several tests
# depend on issue-list contents that are order-sensitive to filter logic.
# A pure-delegation rewrite of this function is tracked as follow-up work.


# Social / share / utility domains that are NOT source citations even when
# linked externally from the body (audit R6).
_NON_CITATION_DOMAINS = frozenset({
    "facebook.com", "twitter.com", "x.com", "instagram.com", "linkedin.com",
    "youtube.com", "youtu.be", "tiktok.com", "pinterest.com", "threads.net",
    "wa.me", "t.me", "maps.google.com", "goo.gl", "bit.ly",
})


def build_page_citations(page: "ParsedPage"):
    """Extract real citations from a parsed page (audit R6).

    A citation = an external body link to a non-social source. The anchor text
    is the citation's context (a bare-URL link with no anchor text is treated as
    an orphan citation). Attribution style is inferred from the visible text.
    """
    from urllib.parse import urlparse
    from api.services.citation_model import PageCitations, Citation

    page_host = (urlparse(page.url).netloc or "").lower().removeprefix("www.")
    citations = []
    for link in (page.links or []):
        href = (getattr(link, "url", "") or "").strip()
        if not href.lower().startswith("http"):
            continue
        host = (urlparse(href).netloc or "").lower().removeprefix("www.")
        if not host or host == page_host:
            continue  # internal / same-site — not an external source
        if any(host == d or host.endswith("." + d) for d in _NON_CITATION_DOMAINS):
            continue  # social/share/utility link, not a citation
        text = (getattr(link, "text", None) or "").strip()
        citations.append(Citation(
            text=text or href, url=href,
            context=text or None,  # no anchor text ⇒ orphan citation
            source_type="link", is_inline=True,
        ))

    window = (getattr(page, "first_1500_words", None) or getattr(page, "first_600_words", None)
              or getattr(page, "first_200_words", None) or "")
    has_footnote = bool(re.search(r"\[\d+\]|\bfootnotes?\b|\bendnotes?\b|\breferences?\b", window, re.I))
    has_inline = bool(re.search(r"\baccording to\b|\bsources?[:\s]|\bcited\b|\(\d{4}\)", window, re.I))
    if has_footnote and has_inline:
        style = "mixed"
    elif has_footnote:
        style = "footnote"
    elif has_inline or citations:
        style = "inline"
    else:
        style = "none"
    return PageCitations(url=page.url, citations=citations,
                         has_links_to_sources=bool(citations),
                         has_footnotes=has_footnote, attribution_style=style)


def js_render_issues(result) -> list:
    """Map a js_renderer.JSRenderResult's flags to issues (audit R7).

    Emits nothing when the renderer errored or was skipped (Playwright absent) —
    a failed render must never be rendered as a finding.
    """
    out: list = []
    if getattr(result, "error", None):
        return out
    if getattr(result, "js_rendered_content_differs", False):
        out.append(make_issue("JS_RENDERED_CONTENT_DIFFERS", result.url, extra={
            "added_token_ratio": result.added_token_ratio,
            "raw_tokens": result.raw_token_count,
            "rendered_tokens": result.rendered_token_count,
        }))
    if getattr(result, "content_cloaking_detected", False):
        out.append(make_issue("CONTENT_CLOAKING_DETECTED", result.url, extra={
            "topic_jaccard": result.topic_jaccard,
        }))
    if getattr(result, "ua_content_differs", False):
        out.append(make_issue("UA_CONTENT_DIFFERS", result.url, extra={
            "gptbot_tokens": result.gptbot_token_count,
            "claudebot_tokens": result.claudebot_token_count,
            "rendered_tokens": result.rendered_token_count,
        }))
    return out


def citation_source_issues(pages: list, inaccessible_urls: set) -> list:
    """Post-crawl: emit CITATIONS_SOURCES_INACCESSIBLE for pages whose cited
    sources are inaccessible (audit R6). *inaccessible_urls* is precomputed via
    citation_model.check_source_accessibility using the crawl's shared client."""
    out: list = []
    if not inaccessible_urls:
        return out
    for page in pages:
        if not getattr(page, "is_indexable", True):
            continue
        bad = {c.url for c in build_page_citations(page).citations if c.url} & inaccessible_urls
        if bad:
            out.append(make_issue("CITATIONS_SOURCES_INACCESSIBLE", page.url,
                                   extra={"inaccessible_sources": sorted(bad)[:10], "count": len(bad)}))
    return out


def _pdf_document_property_issues(page: ParsedPage) -> list:
    """DOCUMENT_PROPS_MISSING for a PDF whose internal Title or Subject is blank.

    Purpose: the one per-page check that applies to a PDF rather than to HTML.
    Spec:    docs/functional-specification.md#418-non-html-responses-are-audited-as-assets-on-every-path-2026-09-08
    Tests:   tests/test_pdf_metadata.py, tests/test_non_html_asset_checks.py

    Keyed on ``pdf_metadata`` rather than on a ``.pdf`` URL suffix: the parser
    populates that field only when the response's content type says PDF, and
    a WordPress attachment URL that 301s to a PDF (livingsystems.ca's
    ``/ls-student-statement-of-rights-…``) carries no extension at all, so the
    old suffix test silently skipped it.
    """
    meta = page.pdf_metadata
    if meta is None:
        return []
    if meta.get("title") and meta.get("subject"):
        return []
    return [make_issue("DOCUMENT_PROPS_MISSING", page.url, extra=meta)]


def is_non_html_response(page: ParsedPage) -> bool:
    """Did this response positively declare itself as something other than HTML?

    Purpose: one predicate for "run asset checks, not HTML checks", shared by
             the crawl engine and every router path.
    Spec:    docs/functional-specification.md#418-non-html-responses-are-audited-as-assets-on-every-path-2026-09-08
    Tests:   tests/test_non_html_asset_checks.py

    True in exactly two cases:

    * the Content-Type says something that is not HTML (``application/pdf``,
      the KML type, ``text/plain`` …); or
    * there was no Content-Type at all **and** no HTML body was parsed — the
      badly-configured static host that serves a PDF with no header.

    False for an HTML content type even when the body turned out to be empty:
    an HTML page with no text is a real finding (CONTENT_NOT_EXTRACTABLE_NO_TEXT
    exists for it) and must keep firing. False for an unset content type on a
    record that does carry parsed HTML, which is how every hand-built
    ``ParsedPage`` in the test suite is shaped — so this can only ever remove
    checks from a response that was not HTML.
    """
    ct = (page.content_type or "").lower()
    if ct:
        return "html" not in ct
    return not getattr(page, "is_html_response", True)


def _check_non_html_page(page: ParsedPage) -> list:
    """The per-page checks that apply to a response that is not HTML.

    Purpose: keep HTML-only checks off PDFs, KML, plain text and binaries.
    Spec:    docs/functional-specification.md#418-non-html-responses-are-audited-as-assets-on-every-path-2026-09-08
    Tests:   tests/test_non_html_asset_checks.py

    A PDF has no <title>, <h1>, meta description, lang attribute, viewport,
    canonical, OG tags, analytics tag or JSON-LD, and the crawler does not
    decode its body into words — so ``word_count`` is None and the
    extractability assessment reads it as "no visible text". Running the HTML
    suite over one produces findings that are all false: on job 52a5aa00,
    59 of the 63 findings on six non-HTML URLs, including six pages reported
    as blank that were full of text.

    File-size limits for assets live in :func:`check_asset` (PDF_TOO_LARGE,
    IMG_OVERSIZED), and URL-structure checks in :func:`check_url_structure`;
    both are called alongside this by every path that crawls or re-checks a
    URL, so this function deliberately holds only the document-properties
    check.
    """
    return _pdf_document_property_issues(page)


def check_page(page: ParsedPage, **kwargs) -> list[Issue]:
    """Run all per-page issue checks, and say which of them did not finish.

    Item 4.2 (2026-11-29). The checks live in :func:`_check_page_checks`, whose
    signature is the real one; this wrapper exists to open the recording scope
    around them, because six of its `except Exception` handlers only logged and
    two did nothing at all — and a check that crashed then produced exactly
    what a check that passed produces. The failures now travel with the page as
    ``CHECKS_INCOMPLETE`` (impact 0), so the reader can see that this page's
    verdict is incomplete.

    ``**kwargs`` rather than a repeated signature on purpose: two copies of ten
    keyword-only parameters is a drift waiting to happen, and every one of them
    is keyword-only, so nothing can arrive positionally and land in the wrong
    slot.

    Spec:  docs/functional-specification.md §4.40
    Tests: tests/test_a_failed_check_is_not_a_clean_result.py
    """
    with incomplete.collecting():
        issues = _check_page_checks(page, **kwargs)
        failed = incomplete.drain()
    if failed:
        note = make_issue("CHECKS_INCOMPLETE", page.url)
        note.extra = {"checks": failed, "count": len(failed)}
        issues.append(note)
    return issues


def _check_page_checks(
    page: ParsedPage,
    *,
    sitemap_urls: set[str] | None = None,
    favicon_emitted: bool = False,
    hsts_checked_hosts: set[str] | None = None,
    # NOTE (P8.3, gate finding 3): a default argument is evaluated once at
    # import, so this IS the "copy, not reference" pattern that item's test 3.3
    # rejects — one level down. It is inert on every real path: the engine
    # always passes the value explicitly (engine.py:917), so this default is
    # shadowed and exists only for direct callers in tests. Left as a default
    # rather than a sentinel because the alternative adds a branch to a hot
    # function to fix something nothing reaches.
    page_size_limit_kb: int = _DEFAULT_PAGE_SIZE_LIMIT_KB,
    suppress_h1_strings: list[str] | None = None,
    suppress_banner_h1: bool = False,
    exempt_anchor_urls: set[str] | None = None,
    ignored_image_patterns: list[str] | None = None,
) -> list[Issue]:
    """Run all per-page issue checks.

    Args:
        page: The parsed page to check.
        sitemap_urls: Set of normalised URLs found in the sitemap (or None if no sitemap).
        favicon_emitted: True if FAVICON_MISSING has already been emitted this job.
        hsts_checked_hosts: Mutable set of hosts already checked for HSTS (pass the same
            set across all pages in a job so we only emit once per host).

    Returns:
        List of issues found. Cross-page checks (duplicates, near-duplicates) are
        not included — call :func:`check_cross_page` after all pages are crawled.
    """
    issues: list[Issue] = []
    url = page.url

    # ── Non-HTML responses take the asset path, whoever the caller is ───────
    # The engine gated its own branch on the content type (engine.py:843); the
    # router's _fetch_and_check_page did not, so rescan / "Re-check all pages"
    # / single-page scan / page-details ran this whole HTML suite over PDFs.
    # One press of the button rewrote six non-HTML URLs with 59 false findings,
    # among them CONTENT_NOT_EXTRACTABLE_NO_TEXT — "no visible text" — on four
    # policy PDFs that are full of text (P16: the branch existed at one front
    # end only). Checklist item 16 — the callers are run_crawl and the three
    # router endpoints behind _fetch_and_check_page (rescan-url, which
    # recheck-all drives; page-details; single-page scan).
    #
    # See is_non_html_response for exactly when this fires — an HTML page with
    # an empty body still takes the full suite.
    # Spec:  docs/functional-specification.md#418-non-html-responses-are-audited-as-assets-on-every-path-2026-09-08
    # Tests: tests/test_non_html_asset_checks.py
    if is_non_html_response(page):
        return _check_non_html_page(page)

    # Page type drives the freshness cadence (R2.x #6). Computed once; defaults
    # to "unknown" if classification errors so checks still run.
    try:
        page_type = infer_page_type(page)
    except Exception as exc:
        # Item 4.2: "unknown" is a real cadence bucket, so this fallback changes
        # CONTENT_STALE's threshold rather than skipping it. Recorded, not silent.
        incomplete.record("page_type_inference", exc, url=page.url)
        page_type = "unknown"

    # Pages with noindex directives are intentionally excluded from search — skip SEO
    # checks that would only apply to indexed pages. We still run crawlability checks
    # (to surface the noindex issue itself) and security checks.
    is_indexable = page.is_indexable

    # Build effective H1 list — filter out theme-injected headings the user
    # has explicitly suppressed (e.g. a Salient page-header banner title that
    # repeats on every post page).
    # Normalise both sides: strip whitespace and compare case-insensitively so
    # that minor variations (trailing \xa0, different capitalisation) don't
    # silently defeat the suppression.
    _suppress_norm = {s.strip().casefold() for s in (suppress_h1_strings or [])}
    effective_h1s = [h for h in page.h1_tags if h.strip().casefold() not in _suppress_norm]
    effective_outline = [
        h for h in page.headings_outline
        if not (h["level"] == 1 and h["text"].strip().casefold() in _suppress_norm)
    ]

    # When suppress_banner_h1 is enabled, detect and remove the theme-injected
    # banner H1.  Two signals identify a banner:
    #   1. Position: the first H1 in the DOM (themes inject banners before content)
    #   2. CSS class: common theme banner classes (entry-title, page-title, etc.)
    # The first H1 is removed if it mismatches the title OR has a banner class.
    # Only applied when there are 2+ H1s so we never remove the only heading.
    _BANNER_CLASSES = re.compile(
        r'entry-title|page-title|page-header|banner-title|hero-title|archive-title',
        re.IGNORECASE,
    )

    if suppress_banner_h1 and page.title and len(effective_h1s) >= 2:
        first_h1 = effective_h1s[0]
        # Check CSS classes on the first H1 in the outline
        first_h1_outline = next(
            (h for h in effective_outline if h.get("level") == 1),
            None,
        )
        # Defensive: `.get("classes", "")` returns None when the key is
        # present with an explicit None value (common parser artifact for
        # malformed tags). `re.search(None)` raises TypeError and would
        # crash the entire crawl for the affected domain. The `or ""`
        # coalesces both "key missing" and "key present with None" to "".
        has_banner_class = bool(
            first_h1_outline
            and _BANNER_CLASSES.search(first_h1_outline.get("classes") or "")
        )
        is_mismatch = _titles_mismatch(page.title, first_h1)

        if is_mismatch or has_banner_class:
            _banner_text = first_h1.strip().casefold()
            effective_h1s = effective_h1s[1:]
            effective_outline = [
                h for h in effective_outline
                if not (
                    h["level"] == 1
                    and h.get("text", "").strip().casefold() == _banner_text
                )
            ]

    if is_indexable:
        # ── Title ──────────────────────────────────────────────────────────
        if not page.title:
            issues.append(make_issue("TITLE_MISSING", url,
                                     extra={"h1": effective_h1s[0] if effective_h1s else None}))
        else:
            length = len(page.title)
            if length < 30:
                issue = make_issue("TITLE_TOO_SHORT", url)
                issue.extra = {"title": page.title, "length": length}
                issues.append(issue)
            elif length > 60:
                issue = make_issue("TITLE_TOO_LONG", url)
                issue.extra = {"title": page.title, "length": length}
                issues.append(issue)

        # ── Meta description ───────────────────────────────────────────────
        if not page.meta_description:
            issues.append(make_issue("META_DESC_MISSING", url))
        else:
            length = len(page.meta_description)
            if length < 70:
                issue = make_issue("META_DESC_TOO_SHORT", url)
                issue.extra = {"description": page.meta_description, "length": length}
                issues.append(issue)
            elif length > 160:
                issue = make_issue("META_DESC_TOO_LONG", url)
                issue.extra = {"description": page.meta_description, "length": length}
                issues.append(issue)

        # ── Social preview metadata (OG + Twitter) — one merged code ─────────
        # §7/§6.10: OG title/description/image and the Twitter card are all
        # driven by a single plugin/theme setting. Emit ONE
        # SOCIAL_PREVIEW_METADATA_MISSING row listing which tags are missing,
        # instead of up to four separate rows that quadruple-count one fix.
        _missing_social = []
        if not page.og_title:
            _missing_social.append("og:title")
        if not page.og_description:
            _missing_social.append("og:description")
        if not page.og_image:
            _missing_social.append("og:image")
        if not page.twitter_card:
            _missing_social.append("twitter:card")
        if _missing_social:
            issues.append(make_issue(
                "SOCIAL_PREVIEW_METADATA_MISSING", url,
                extra={"missing_tags": _missing_social,
                       "title": page.title,
                       "meta_description": page.meta_description}))

        # ── Canonical tag ──────────────────────────────────────────────────
        _check_canonical(page, issues)

        # ── Canonical self (best-practice for all indexable pages) ──────────
        # Only emit if CANONICAL_MISSING hasn't already fired — that issue is
        # more specific and actionable; emitting both on the same page is redundant.
        if page.canonical_url is None and not any(i.code == "CANONICAL_MISSING" for i in issues):
            issues.append(make_issue("CANONICAL_SELF_MISSING", url,
                                     extra={"expected_canonical": url}))

        # ── Language attribute ─────────────────────────────────────────────
        if not page.lang_attr:
            issues.append(make_issue("LANG_MISSING", url))

        # ── Title vs H1 consistency ────────────────────────────────────────
        # Use effective_h1s (suppressed strings removed) so theme-injected
        # headings don't trigger a false mismatch.
        if page.title and effective_h1s:
            if all(_titles_mismatch(page.title, h1) for h1 in effective_h1s):
                # Before flagging, check whether the title matches an H2.
                # Many WordPress themes inject the parent-page title as an H1
                # banner on sub-pages, while the real content heading is an H2.
                # If the title shares significant words with any H2 we treat
                # the H1 as a structural/navigation element and skip the flag.
                h2_texts = [
                    h["text"] for h in (page.headings_outline or [])
                    if h.get("level") == 2 and h.get("text")
                ]
                title_matches_h2 = any(
                    not _titles_mismatch(page.title, h2) for h2 in h2_texts
                )
                if not title_matches_h2:
                    issues.append(make_issue("TITLE_H1_MISMATCH", url,
                                             extra={"title": page.title, "h1": effective_h1s[0]}))

        # ── Headings ───────────────────────────────────────────────────────
        _check_headings(page, issues, effective_h1s=effective_h1s, effective_outline=effective_outline)

    # ── Favicon (homepage only, once per job — checked regardless of noindex) ──
    if page.has_favicon is False and not favicon_emitted:
        issues.append(make_issue("FAVICON_MISSING", url))

    # ── Crawlability ───────────────────────────────────────────────────────
    _check_crawlability(page, issues)

    # ── Not in sitemap (only meaningful for indexable pages) ──────────────
    # Skip pages with query strings — paginated URLs, search results, and
    # filtered views are intentionally absent from sitemaps.
    if sitemap_urls is not None and is_indexable and not urlparse(url).query:
        if page.final_url not in sitemap_urls and page.url not in sitemap_urls:
            issues.append(make_issue("NOT_IN_SITEMAP", url))

    # ── Security (§E1) ────────────────────────────────────────────────────
    _check_security(page, issues, hsts_checked_hosts=hsts_checked_hosts)

    # ── Analytics & Measurement (2026-08-06 spec) ─────────────────────────
    # Unconditional, like security: measurement integrity matters on every live
    # page. Category-level enable/disable is handled by the engine's issue
    # filter (_enabled_categories), not a guard here.
    _check_analytics(page, issues)

    # ── Pagination links (§E3) ────────────────────────────────────────────
    if page.pagination_next or page.pagination_prev:
        issues.append(make_issue(
            "PAGINATION_LINKS_PRESENT", url,
            extra={"next": page.pagination_next, "prev": page.pagination_prev},
        ))

    # ── Meta refresh redirect (§E4) ───────────────────────────────────────
    if page.meta_refresh_url is not None:
        issues.append(make_issue("META_REFRESH_REDIRECT", url,
                                 extra={"refresh_url": page.meta_refresh_url}))

    # ── Thin content (§E5) ────────────────────────────────────────────────
    if page.word_count is not None and 0 < page.word_count < 300 and page.is_indexable:
        issues.append(make_issue("THIN_CONTENT", url, extra={"word_count": page.word_count}))

    # ── Crawl depth (§E7) ────────────────────────────────────────────────
    if page.crawl_depth is not None and page.crawl_depth > 4:
        issues.append(make_issue("HIGH_CRAWL_DEPTH", url,
                                 extra={"crawl_depth": page.crawl_depth}))

    # ── Content staleness (page-type aware, R2.x #6) ─────────────────────────
    # Use the per-page-type freshness cadence instead of a flat 365 days, so
    # evergreen pages (team bios = never stale; About/Home = 24mo) aren't nagged
    # like time-sensitive articles (12mo).
    if page.last_modified and page.is_indexable:
        try:
            from email.utils import parsedate_to_datetime
            from datetime import timezone as _tz
            from api.crawler.checkers.ai_readiness import _PAGE_TYPE_CADENCE
            cadence_months = _PAGE_TYPE_CADENCE.get(page_type, 24)
            if cadence_months is not None:  # None ⇒ evergreen, never stale
                lm_dt = parsedate_to_datetime(page.last_modified)
                if lm_dt.tzinfo is None:
                    lm_dt = lm_dt.replace(tzinfo=_tz.utc)
                age_days = (datetime.now(_tz.utc) - lm_dt).days
                if age_days > cadence_months * 30:
                    issues.append(make_issue("CONTENT_STALE", url,
                        extra={"last_modified": page.last_modified, "age_days": age_days,
                               "page_type": page_type, "cadence_months": cadence_months}))
        except Exception as exc:
            # Item 4.2: this was a bare `pass` — a date the parser could not
            # read left no trace, and the page then looked as fresh as one
            # checked and found current.
            incomplete.record("CONTENT_STALE", exc, url=url)

    # ── Image alt text ────────────────────────────────────────────────────
    if page.img_missing_alt_count > 0:
        raw_srcs = page.img_missing_alt_srcs or []
        srcs = list(raw_srcs)
        # Filter out images matching ignored patterns (e.g. theme SVG icons)
        if ignored_image_patterns:
            srcs = [s for s in srcs if not any(p in s for p in ignored_image_patterns)]
        if srcs:
            issue = make_issue("IMG_ALT_MISSING", url,
                               extra={"missing_alt_count": len(srcs),
                                      "img_missing_alt_srcs": srcs[:10]})
            listed = ", ".join(srcs[:5])
            suffix = f" and {len(srcs) - 5} more" if len(srcs) > 5 else ""
            issue.description = (
                f"{len(srcs)} image{'s' if len(srcs) > 1 else ''} "
                f"missing alt text: {listed}{suffix}"
            )
            issues.append(issue)
        elif not raw_srcs:
            # E1.3 (P2): the URL list was never populated — no URL could be
            # resolved for any of the offending tags. That is a resolution
            # failure, NOT "no images are missing alt": the count says otherwise.
            # Report it on the count rather than dropping a real finding.
            # (When `raw_srcs` WAS populated and the ignore-patterns filter
            # emptied it, that is a deliberate suppression and stays silent.)
            issue = make_issue("IMG_ALT_MISSING", url,
                               extra={"missing_alt_count": page.img_missing_alt_count,
                                      "img_missing_alt_srcs": [],
                                      "unresolved": True})
            n = page.img_missing_alt_count
            issue.description = (
                f"{n} image{'s' if n > 1 else ''} missing alt text "
                f"(image URLs could not be resolved from the HTML)"
            )
            issues.append(issue)

    # ── Viewport meta (mobile-friendliness) ──────────────────────────────
    if not page.has_viewport_meta:
        issues.append(make_issue("MISSING_VIEWPORT_META", url))

    # ── Structured data (schema.org) ──────────────────────────────────────
    # §7: SCHEMA_MISSING deleted (duplicate of JSON_LD_MISSING, which the
    # ai_readiness checker emits for the same "no structured data" condition).

    # ── Empty anchor text ─────────────────────────────────────────────────
    if page.empty_anchor_count > 0:
        raw_anchors = page.empty_anchor_hrefs or []
        # Normalise every entry to a {"href", "aria_label", "has_children"} dict.
        # Both formats are supported (legacy list[str], current list[dict]) and
        # malformed entries are dropped silently rather than crashing the crawl
        # — three sites below blindly read a["href"], so any dict without a
        # usable href would raise KeyError and kill the entire job.
        # The previous `isinstance(anchors[0], str)` sniff only inspected the
        # first element; a mixed list (legacy strings interleaved with new
        # dicts) skipped coercion and crashed downstream.
        anchors: list[dict] = []
        for a in raw_anchors:
            if isinstance(a, str):
                if a:
                    anchors.append({"href": a, "aria_label": None, "has_children": False})
            elif isinstance(a, dict):
                href = a.get("href")
                if isinstance(href, str) and href:
                    anchors.append(a)
            # else: malformed entry — drop
        # Filter out URLs the user has explicitly exempted (e.g. social media icon links)
        if exempt_anchor_urls:
            anchors = [a for a in anchors if a["href"] not in exempt_anchor_urls]
        if anchors:
            issue = make_issue("LINK_EMPTY_ANCHOR", url,
                               extra={"empty_anchor_count": len(anchors),
                                      "empty_anchors": anchors[:10],
                                      # Keep legacy field for backwards compat
                                      "empty_anchor_hrefs": [a["href"] for a in anchors[:10]]})
            href_list = [a["href"] for a in anchors[:5]]
            listed = ", ".join(href_list)
            suffix = f" and {len(anchors) - 5} more" if len(anchors) > 5 else ""
            issue.description = (
                f"{len(anchors)} link{'s' if len(anchors) > 1 else ''} "
                f"with no anchor text: {listed}{suffix}"
            )
            issues.append(issue)

    # ── E6: stacked overlay links ─────────────────────────────────────────
    # Several <a> to one destination inside one card. LINK_EMPTY_ANCHOR cannot
    # see this: every anchor in the group has an accessible name.
    # Spec: docs/pending/2026-08-29_E6-stacked-duplicate-links.md#E6.2
    groups = getattr(page, "stacked_link_groups", None) or []
    if groups:
        listed_groups = groups[:10]
        issue = make_issue("LINK_STACKED_DUPLICATE", url,
                           extra={"groups": listed_groups,
                                  "groups_total": len(groups)})
        first = groups[0]
        more = f" (and {len(groups) - 1} more)" if len(groups) > 1 else ""
        issue.description = (
            f"{first['count']} links in one card all point to {first['href']}"
            f"{more} — expose one descriptive link per card"
        )
        issues.append(issue)

    # ── Generic anchor text ──────────────────────────────────────────────
    if page.is_indexable and page.links:
        generic_links = [
            link for link in page.links
            if link.text and link.text.strip().lower() in _GENERIC_ANCHOR_TEXTS
        ]
        if generic_links:
            issues.append(make_issue("ANCHOR_TEXT_GENERIC", url,
                extra={"count": len(generic_links),
                        "examples": [{"href": l.url, "text": l.text} for l in generic_links[:5]]}))

    # ── Internal nofollow links ───────────────────────────────────────────
    if page.internal_nofollow_count > 0:
        _nofollow = getattr(page, "internal_nofollow_links", None) or []
        issues.append(make_issue("INTERNAL_NOFOLLOW", url,
                                 extra={"internal_nofollow_count": page.internal_nofollow_count,
                                        # Evidence: which internal links carry
                                        # rel="nofollow" (see security.py).
                                        "nofollow_links": _nofollow[:20],
                                        "nofollow_links_total": len(_nofollow)}))

    # ── Page size ─────────────────────────────────────────────────────────
    _page_size_threshold = page_size_limit_kb * 1024
    if page.response_size_bytes > _page_size_threshold:
        size_kb = round(page.response_size_bytes / 1024, 1)
        issue = make_issue("PAGE_SIZE_LARGE", url,
                           extra={"size_bytes": page.response_size_bytes,
                                  "size_kb": size_kb,
                                  "limit_kb": page_size_limit_kb})
        issue.description = f"Page HTML is {size_kb} KB (exceeds {page_size_limit_kb} KB limit)"
        issues.append(issue)

    # ── AI Readiness (§1.7) ───────────────────────────────────────────────
    # Semantic Density (Text-to-HTML ratio < 10%)
    if page.text_to_html_ratio is not None and page.text_to_html_ratio < 0.10 and page.is_indexable:
        extra: dict = {
            "ratio": round(page.text_to_html_ratio, 4),
            "ratio_pct": f"{page.text_to_html_ratio * 100:.1f}%",
        }
        if page.code_breakdown:
            extra["breakdown"] = page.code_breakdown
            # Diagnose the biggest contributor
            bd = page.code_breakdown
            parts = [
                ("Inline scripts", bd.get("script_kb", 0)),
                ("Inline styles", bd.get("style_kb", 0)),
                ("SVG graphics", bd.get("svg_kb", 0)),
                ("HTML markup", bd.get("markup_kb", 0)),
            ]
            parts.sort(key=lambda x: x[1], reverse=True)
            biggest = parts[0]
            total = bd.get("html_total_kb", 1)
            if biggest[1] > 0:
                extra["diagnosis"] = (
                    f"{biggest[0]} ({biggest[1]} KB) account for "
                    f"{biggest[1] / total * 100:.0f}% of the page. "
                    f"Visible text is only {bd.get('text_kb', 0)} KB "
                    f"out of {total} KB total."
                )
        issues.append(make_issue("SEMANTIC_DENSITY_LOW", url, extra=extra))

    # JSON-LD Missing. §7: absorbs the deleted SCHEMA_MISSING — fire on
    # "no usable structured-data types" (`not schema_types`), which covers both
    # no <script type=ld+json> at all AND a script that is malformed or carries
    # no @type (has_json_ld True but schema_types empty). Keying on schema_types
    # rather than has_json_ld preserves SCHEMA_MISSING's coverage (P2: don't drop
    # the "structured data present but unusable" case).
    if not page.schema_types and page.is_indexable and not url.endswith(".pdf"):
        issues.append(make_issue("JSON_LD_MISSING", url))

    # Conversational H2s — also fires when no H2s exist on a substantial page
    if page.is_indexable and not url.endswith(".pdf"):
        # Item 3 / §5.2: a nav or footer <h2> is not one of this page's
        # section headings. Suppression needs the chrome heading to contain an
        # interrogative word, so "Menu" never did this and "Where to find us"
        # — a common footer widget title — did, silently.
        # An H2 whose text is empty is deliberately still an H2 here: it was
        # before this change, and "a page with an empty H2" is the subject of
        # HEADING_EMPTY, not of this code. Narrowing that too would have
        # silently moved a golden-site page from the `elif` branch to the
        # `>= 300` gate — which the golden-site fixture caught.
        h2s = [h.get("text") for h in (page.headings_outline or [])
               if h.get("level") == 2 and not h.get("chrome")]
        if not h2s and page.word_count and page.word_count >= 300:
            # Substantial content with zero H2s — AI has nothing to anchor citations to
            issues.append(make_issue("CONVERSATIONAL_H2_MISSING", url,
                                     extra={"h2_headings": [], "word_count": page.word_count}))
        elif h2s:
            interrogatives = re.compile(r"\b(how|what|why|who|where|when|which)\b", re.I)
            if not any(interrogatives.search(h or "") for h in h2s):
                issues.append(make_issue("CONVERSATIONAL_H2_MISSING", url,
                                         extra={"h2_headings": [h for h in h2s[:8] if h]}))

    # Blog/article pages without enough heading sections for AI citation
    if page.is_indexable and page.word_count and page.word_count >= 500:
        is_blog_like = (
            "BlogPosting" in (page.schema_types or [])
            or "Article" in (page.schema_types or [])
            or any(seg in url for seg in ["/blog/", "/post/", "/article/", "/news/", "/stories/", "/insight"])
        )
        if is_blog_like:
            meaningful_headings = [
                h for h in (page.headings_outline or [])
                if h.get("level") in (2, 3) and len(h.get("text", "").strip()) > 5
            ]
            if len(meaningful_headings) < 3:
                issues.append(make_issue("BLOG_SECTIONS_MISSING", url, extra={
                    "word_count": page.word_count,
                    "heading_count": len(meaningful_headings),
                }))

    # ── Schema Typing (v2.0) ─────────────────────────────────────────────────
    if page.is_indexable and page.schema_types:
        try:
            from api.services.schema_typing import validate_schema_typing
            is_appropriate, issue_reason = validate_schema_typing(page)
            if not is_appropriate and issue_reason:
                if issue_reason.startswith("deprecated_schema:"):
                    issues.append(make_issue("SCHEMA_DEPRECATED_TYPE", url,
                                            extra={"schema_types": page.schema_types}))
                elif issue_reason.startswith("schema_conflict:"):
                    issues.append(make_issue("SCHEMA_TYPE_CONFLICT", url,
                                            extra={"schema_types": page.schema_types}))
                elif issue_reason.startswith("schema_mismatch:"):
                    page_type = issue_reason.split(":")[-1]
                    issues.append(make_issue("SCHEMA_TYPE_MISMATCH", url,
                                            extra={"inferred_page_type": page_type,
                                                   "schema_types": page.schema_types}))
        except Exception as e:
            logger.warning("schema_typing_error", extra={"url": url, "error": str(e)})
            incomplete.record("schema_typing", e, url=url)

    # ── Schema Visible Mismatch (M3.1) ──────────────────────────────────────────
    # Pre-computed at parse time — the field is a list of {"field", "value"} dicts.
    if page.schema_visible_mismatch_fields:
        issues.append(make_issue("SCHEMA_VISIBLE_MISMATCH", url,
                                 extra={"mismatched_fields": page.schema_visible_mismatch_fields}))

    # ── Content Not in Text (M3.2) ───────────────────────────────────────────
    # Pre-computed at parse time — requires soup to inspect media elements.
    if page.is_indexable and page.content_not_in_text_reason:
        issues.append(make_issue("AI_CONTENT_NOT_IN_TEXT", url,
                                 extra={"reason": page.content_not_in_text_reason,
                                        "word_count": page.word_count}))

    # ── X-Robots-Tag AI-preview controls (M3.3) ──────────────────────────────
    if page.is_indexable and page.ai_preview_suppressed:
        issues.append(make_issue("AI_PREVIEW_SUPPRESSED", url,
                                 extra={"directive": page.ai_preview_directive}))

    if page.is_indexable and page.ai_bot_blocked:
        issues.append(make_issue("AI_PREVIEW_BLOCKED_AT_BOT", url,
                                 extra={"directive": page.ai_bot_blocked_directive}))

    # ── No Visual Companion (M3.4) ──────────────────────────────────────────
    issues.extend(_check_ai_no_visual_companion(url, page, is_indexable))

    # ── Main Content Low Ratio (M3.5) ────────────────────────────────────────
    if is_indexable and page.main_content_ratio is not None:
        from api.crawler.parser import _MAIN_CONTENT_LOW_RATIO
        if page.main_content_ratio < _MAIN_CONTENT_LOW_RATIO:
            issues.append(make_issue(
                "AI_MAIN_CONTENT_LOW_RATIO",
                url,
                extra={"ratio": round(page.main_content_ratio, 2)},
            ))

    # ── Answerability (Cycle GG): GEO_SUMMARY_BURIED ──────────────────────────
    # Inserted BEFORE the existing extractability/quality block per the
    # Cycle GG continuation-prompt Q6: structural issues caught early
    # can inform downstream quality scoring. Pure CPU; the auditor reads
    # the pre-computed `page.is_answer_buried` flag that the parser
    # populated while soup was in scope (no re-parsing here).
    #
    # The literal-string emission below (rather than dispatching on the
    # auditor's return value) satisfies the catalogue-liveness test in
    # tests/test_class1_invariants.py — it greps for
    # make_issue("CODE", ...) literals to surface dead-code entries.
    # The auditor still returns a string (uniform with
    # diagnose_extractability) so future codes can be added without
    # widening the API.
    if page.is_indexable:
        try:
            from api.services.extractability import audit_answerability
            if audit_answerability(page) == "GEO_SUMMARY_BURIED":
                issues.append(make_issue("GEO_SUMMARY_BURIED", url))
        except Exception as e:
            logger.warning("answerability_error", extra={"url": url, "error": str(e)})
            incomplete.record("GEO_SUMMARY_BURIED", e, url=url)

    # ── Content Extractability (v2.0) ─────────────────────────────────────────
    if page.is_indexable:
        try:
            from api.services.extractability import diagnose_extractability, assess_extractability
            extractability_issue = diagnose_extractability(page)
            if extractability_issue:
                assessment = assess_extractability(page)
                issues.append(make_issue(extractability_issue, url,
                                        extra={"score": assessment["score"],
                                               "issues": assessment["issues"]}))
        except Exception as e:
            logger.warning("extractability_error", extra={"url": url, "error": str(e)})
            incomplete.record("content_extractability", e, url=url)

    # ── Citation Assessment (v2.0) — R6: real citation parser ────────────────
    # Uses build_page_citations() to extract the page's actual external-source
    # links + attribution style, so lacks_citations / orphan reflect reality
    # (was hardcoded-empty and mis-fired on every >200-word page). Source
    # accessibility (CITATIONS_SOURCES_INACCESSIBLE) is a post-crawl network
    # check — see citation_source_issues() called from the engine.
    if page.is_indexable and page.word_count and page.word_count > 200:
        try:
            from api.services.citation_model import assess_citation_readiness, diagnose_citation_issue
            page_citations = build_page_citations(page)
            citation_issue = assess_citation_readiness(page_citations, page.word_count)
            diagnosis = diagnose_citation_issue(citation_issue)
            if diagnosis:
                issues.append(make_issue(diagnosis, url, extra={
                    "word_count": page.word_count,
                    "citation_count": page_citations.get_citation_count(),
                    "attribution_style": page_citations.attribution_style,
                }))
        except Exception as e:
            logger.warning("citation_check_error", extra={"url": url, "error": str(e)})
            incomplete.record("citation_readiness", e, url=url)

    # PDF Metadata — for an HTML response this cannot fire (`pdf_metadata` is
    # only populated when the content type says PDF); a real PDF reaches the
    # same check through _check_non_html_page above.
    issues.extend(_pdf_document_property_issues(page))

    # ── v2.1 GEO Analyzer static checks ─────────────────────────────────────
    _run_geo_checks(page, url, issues)

    # ── M4.1: CONTENT_DATE_STALE_VISIBLE ────────────────────────────────────
    if is_indexable:
        from datetime import timezone as _tz_m41
        stale_result = check_content_date_stale_visible(
            page,
            today=datetime.now(_tz_m41.utc).date(),
        )
        if stale_result:
            issues.append(make_issue(
                "CONTENT_DATE_STALE_VISIBLE",
                url,
                extra=stale_result,
            ))

    # ── M4.2: CONTENT_STAT_OUTDATED (page-type aware, R2.x #6) ───────────────
    # Skip evergreen page types (biographical/team pages) where a dated stat is
    # not a freshness problem.
    from api.crawler.checkers.ai_readiness import _PAGE_TYPE_CADENCE as _CADENCE
    if is_indexable and _CADENCE.get(page_type, 24) is not None:
        _text_window = page.first_1500_words or page.first_600_words or page.first_200_words
        if _text_window:
            from api.crawler.checkers.ai_readiness import detect_outdated_stat
            _stat_result = detect_outdated_stat(_text_window, current_year=datetime.now().year)
            if _stat_result:
                issues.append(make_issue(
                    "CONTENT_STAT_OUTDATED",
                    url,
                    extra={"year": _stat_result["year"], "sentence": _stat_result["sentence"]},
                ))

    # ── Agent-readiness Phase 1 (WP2–WP5) ────────────────────────────────────
    # WP4: placeholder / dead-CTA / wrong-domain links.
    check_placeholder_links(page, issues)
    # WP3: semantic-HTML & interactive-element correctness.
    check_semantic_html(page, issues)
    # WP5: homepage Organization schema + machine-readable contact info.
    check_homepage_agent_readiness(page, issues)

    return issues
