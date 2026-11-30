"""
HTML page parser for the TalkingToad crawler.

Extracts all Phase 1 and Phase 2 fields from a fetched page (spec §5.2, §3.1.2–3.1.6).
"""

import json
import logging
import re
from dataclasses import dataclass, field
from urllib.parse import urlparse, urljoin

from bs4 import BeautifulSoup

from api.crawler.fetcher import FetchResult, SIZE_FROM_BODY, SIZE_UNREPORTED, resolve_size
from api.crawler.normaliser import is_same_domain
from api.services.ai_bots import AI_BOTS, normalize_user_agent

logger = logging.getLogger(__name__)

# M3.5: Threshold for AI_MAIN_CONTENT_LOW_RATIO
_MAIN_CONTENT_LOW_RATIO = 0.40


@dataclass
class ParsedLink:
    """A hyperlink found on a crawled page."""

    url: str
    text: str | None
    is_internal: bool
    #: True when the anchor sits inside nav / header / footer / aside.
    #: Item 3 / §5.4: `_count_external_body_links` promised "not
    #: navigation/footer heuristic" in its own docstring, but the data to
    #: honour it did not exist, so one Facebook icon in a site-wide footer
    #: suppressed EXTERNAL_CITATIONS_LOW on every page of the site.
    #: Defaulted because `ParsedLink("url", "text", False)` is constructed
    #: positionally in the suite.
    in_chrome: bool = False


@dataclass
class ParsedPage:
    """All extracted fields for a single crawled page (spec §5.2)."""

    # Identity
    url: str                          # normalised URL that was fetched
    final_url: str                    # after any redirects
    status_code: int
    response_size_bytes: int

    # Metadata
    title: str | None
    meta_description: str | None
    og_title: str | None
    og_description: str | None
    og_image: str | None
    twitter_card: str | None
    canonical_url: str | None         # None if tag absent

    # Headings
    h1_tags: list[str]
    headings_outline: list[dict]      # [{"level": 1, "text": "..."}, ...]

    # Crawlability
    is_indexable: bool
    robots_directive: str | None      # raw value from meta or X-Robots-Tag header

    # Links
    links: list[ParsedLink]

    # Favicon (homepage only — None for all other pages)
    has_favicon: bool | None

    # Phase 2 fields (collected now, surfaced in Phase 2 UI)
    has_viewport_meta: bool
    schema_types: list[str]
    external_script_count: int
    external_stylesheet_count: int

    # v1.5 extension fields
    word_count: int | None = None
    crawl_depth: int | None = None
    pagination_next: str | None = None
    pagination_prev: str | None = None
    amphtml_url: str | None = None
    meta_refresh_url: str | None = None

    # Security signals (pre-computed during parse to avoid re-parsing HTML in issue_checker)
    mixed_content_count: int = 0         # HTTP resources on an HTTPS page (active + passive)
    mixed_content_active_count: int = 0  # script/iframe/stylesheet — browser-BLOCKED
    mixed_content_passive_count: int = 0 # img/media — auto-upgraded / warning only
    unsafe_cross_origin_count: int = 0   # target=_blank without noopener/noreferrer
    # Evidence lists for the three link/resource checks that were count-only
    # until 2026-08-29. A count names the page; the fixer needs the element.
    mixed_content_items: list = None          # [{url, tag, severity}]
    unsafe_cross_origin_links: list = None    # [{href, text, rel}]
    internal_nofollow_links: list = None      # [{href, text}]
    has_hsts: bool | None = None         # None = HTTP page; True/False = HTTPS page

    # v1.5 bug-fix / new check fields
    img_missing_alt_count: int = 0       # <img> tags missing or empty alt attribute
    img_missing_alt_srcs: list = None   # list[str] of src URLs for images missing alt
    image_urls: list = None              # list[str] of image src URLs (for broken image checks)
    empty_anchor_count: int = 0          # <a> tags with no visible text
    empty_anchor_hrefs: list = None      # list[str] of the offending hrefs
    # E6: groups of 2+ <a> to one href inside one card container (stacked
    # overlay links). None when not computed; [] when none found.
    stacked_link_groups: list = None
    internal_nofollow_count: int = 0     # internal links with rel="nofollow"

    # v1.6 new fields
    robots_source: str = "meta"          # "header" | "meta" — where the directive came from
    lang_attr: str | None = None         # value of <html lang="..."> attribute
    redirect_url: str | None = None      # if page redirects, the target URL

    # v1.7 AI-Readiness fields
    text_to_html_ratio: float | None = None
    code_breakdown: dict | None = None  # KB breakdown: text, script, style, svg, markup
    has_json_ld: bool = False
    pdf_metadata: dict | None = None

    # v2.0 Schema Typing fields
    schema_blocks: list[dict] | None = None  # list of full JSON-LD objects (not just type names)

    # v1.9.2 Staleness detection
    last_modified: str | None = None  # Last-Modified header value (set by engine)

    # v1.9 Image Intelligence fields
    image_data: list = None  # list[dict] - comprehensive image data for ImageInfo

    # Analytics & Measurement (analytics category — 2026-08-06 spec)
    analytics_tags: list = None          # list[dict]: {"type","id","via"} detections; None if none
    has_consent_mode: bool | None = None # Google Consent Mode v2 signal seen (None when no tag)
    untrackable_outbound_hrefs: list = None  # external image/icon links with no identifiable label
    cta_elements: list = None            # MI7: button-like CTAs {text,class,onclick,data_attrs}

    # v2.1 GEO Analyzer fields
    is_spa_shell: bool = False           # raw HTML is a JS app shell with near-zero text
    author_detected: bool = False        # rel=author / itemprop=author / byline class found
    date_published: str | None = None    # datePublished from JSON-LD or <meta>
    date_modified: str | None = None     # dateModified from JSON-LD
    code_block_count: int = 0
    # AF7b: `<ol><li>` items — a numbered procedure produces no digits in the
    # extracted text, so the steps signal needs the markup, not the prose.
    ordered_list_item_count: int = 0            # <pre> + <code> elements
    table_count: int = 0                 # <table> elements
    structured_element_count: int = 0    # <ul>+<ol>+<table>+<dl>+<pre>+<code>
    first_200_words: str | None = None   # first 200 words of visible body text (excludes nav/header/footer/aside)
    first_600_words: str | None = None   # first 600 words — wider window for quotation/attribution checks
    first_1500_words: str | None = None  # first 1500 words — M3.6 wider window for statistics/quotation scoring
    blockquote_count: int = 0            # <blockquote> elements

    # Tier 1 GEO heuristic counts (spec §4.3–4.6) — pre-computed in parser
    vague_opener_count: int = 0          # H2/H3 sections starting with vague demonstrative
    cross_reference_count: int = 0       # backward-reference phrases ("as mentioned above" etc.)
    long_paragraph_count: int = 0        # <p> tags exceeding 150 words
    query_coverage_weak: bool = False    # H1 tokens under-represented in intro or H2 headings

    # Cycle GG / GA1 fix (2026-05-31): GEO_SUMMARY_BURIED pre-computed
    # signal. True when any <h2>/<h3> section's first
    # <p>/<ul>/<ol>/<li>/<table> content node appears at positional depth
    # >= _BURIED_THRESHOLD (default 3) in api/services/extractability.py —
    # i.e. the answer is pushed below other content. Computed during parse
    # where soup is in scope; consumed by audit_answerability() at check
    # time. None on pages with no H2/H3 headings.
    is_answer_buried: bool | None = None

    # M3.1: SCHEMA_VISIBLE_MISMATCH pre-computed field.
    # None → no JSON-LD on the page (or not computed / error).
    # []   → schema present, every checked value is visible.
    # [..] → list of {"field": <label>, "value": <schema value>} dicts whose
    #        declared values are absent from the visible text.
    schema_visible_mismatch_fields: list[dict] | None = None

    # M3.2: AI_CONTENT_NOT_IN_TEXT pre-computed field.
    # None → not flagged (content is sufficiently textual).
    # "media_dominated" → word_count < 50 and img/video present.
    # "answer_in_embed" → word_count < 100 and iframe/embed/object present.
    content_not_in_text_reason: str | None = None

    # M3.3: X-Robots-Tag AI-preview directives (pre-computed at parse time)
    ai_preview_suppressed: bool = False
    ai_bot_blocked: bool = False
    ai_preview_directive: str = ""   # original token for extra
    ai_bot_blocked_directive: str = ""  # original token for extra

    # M3.5: Main content ratio (pre-computed at parse time)
    main_content_ratio: float | None = None

    # ── Agent-readiness Phase 1 (WP2–WP5), pre-computed at parse time ──────
    is_homepage: bool = False            # True if this is the crawl's start URL
    # WP2 — rendering: primary navigation has no usable links in the raw HTML
    js_dependent_navigation: bool = False
    # WP3 — semantic HTML
    has_main_landmark: bool = True       # <main> or role="main" present (default safe)
    has_nav_landmark: bool = True        # <nav> or role="navigation" present (default safe)
    non_semantic_buttons: list | None = None   # list[dict] of div/span used as controls
    unnamed_interactive: list | None = None    # list[dict] of controls with no accessible name
    # WP4 — placeholder / wrong-domain links
    placeholder_links: list | None = None      # list[dict] {"href","text","kind"}
    # WP5 — homepage contact info readable as text
    contact_info_in_text: bool | None = None   # None unless homepage

    # FAQ detection (2026-07-04): accordion/disclosure-aware FAQ Q&A pairs.
    # Each: {"question": str, "answer_char_count": int, "container": str}.
    # Deduped by normalized question. Populated at parse time; consumed by the
    # GEO.5.2 FAQ_SCHEMA_MISSING check and the FAQ_ANSWERS_NOT_IN_HTML check.
    faq_blocks: list[dict] | None = None

    # The response's Content-Type, lower-cased, parameters stripped (the
    # fetcher already normalises it). Carried on the page so `check_page` can
    # refuse HTML-only checks on a PDF or a KML file whatever the caller —
    # the engine gated its own branch on the content type, and every router
    # path (rescan, re-check-all, single-page scan, page-details) did not, so
    # one press of "Re-check all pages" reported four PDFs and a KML file as
    # having no visible text (P16 — a capability added at one front end only).
    # Spec:  docs/functional-specification.md#418-non-html-responses-are-audited-as-assets-on-every-path-2026-09-08
    # Tests: tests/test_non_html_asset_checks.py
    # None/"" means "unknown"; see is_html_response for what happens then.
    content_type: str | None = None

    # False when parse_page took its non-HTML early return — there was no HTML
    # body to parse, so every HTML field on this record is a default rather
    # than a measurement. Read together with content_type: a server that sends
    # a PDF with no Content-Type header at all lands here, and "unknown type,
    # no HTML body" must not be audited as an HTML page whose title is missing.
    # Defaults True so a hand-built ParsedPage behaves exactly as before.
    is_html_response: bool = True

    # Item 4.4 (2026-11-29) — WHERE response_size_bytes came from: "body" (read
    # and counted), "header" (Content-Length, the server's word for it), or
    # "unreported" (nobody said, so the byte count above is 0 for want of an
    # answer and means nothing about the asset's weight). A non-HTML asset's
    # body is never read, so before this every crawled image recorded 0 bytes
    # and the detail panel printed "Size: 0 KB" for a 3 MB photo. The
    # vocabulary lives in api/crawler/fetcher.py, next to the resolver both
    # this module and checkers/images.py call (P13).
    # Spec:  docs/functional-specification.md §4.38
    # Tests: tests/test_asset_size_is_measured_or_declared.py
    response_size_source: str = SIZE_UNREPORTED


# Derived from the single AI-bot source of truth (api/services/ai_bots.py) so the
# X-Robots-Tag AI-directive parser and the robots.txt AI-bot checker can't diverge
# (audit R2.x #7). Includes both current and deprecated names, normalised.
_AI_BOT_NAMES = frozenset(normalize_user_agent(name) for name in AI_BOTS)


def _parse_x_robots_ai_directives(headers: dict[str, str]) -> tuple[bool, bool, str, str]:
    """Parse X-Robots-Tag header for AI-preview directives.

    Returns (preview_suppressed, ai_bot_blocked, preview_directive, bot_blocked_directive).
    """
    # Case-insensitive header key lookup (httpx lowercases, but be defensive)
    x_robots = next((v for k, v in headers.items() if k.lower() == "x-robots-tag"), "")
    if not x_robots:
        return False, False, "", ""

    preview_suppressed = False
    ai_bot_blocked = False
    preview_directive = ""
    bot_blocked_directive = ""

    # Handle comma-separated directives
    directives = [d.strip() for d in x_robots.split(",")]

    for directive in directives:
        directive_lower = directive.lower()

        # Check for general preview suppression
        if directive_lower in ("nosnippet", "max-snippet:0"):
            preview_suppressed = True
            preview_directive = directive
            continue

        # Check for AI-bot-specific blocks
        if ":" in directive_lower:
            bot_name, bot_directive = directive_lower.split(":", 1)
            bot_name = bot_name.strip()
            bot_directive = bot_directive.strip()

            if bot_name in _AI_BOT_NAMES and bot_directive in ("noindex", "nosnippet"):
                ai_bot_blocked = True
                bot_blocked_directive = directive

    return preview_suppressed, ai_bot_blocked, preview_directive, bot_blocked_directive


def _main_content_ratio(soup: BeautifulSoup) -> float | None:
    """Compute ratio of main content text to total visible text.

    Returns None if no main region found or total text is 0.
    Identifies main region as: <main>, [role=main], <article>.
    """
    try:
        main = soup.find('main') or soup.find(attrs={'role': 'main'}) or soup.find('article')
        if not main:
            return None

        main_text = main.get_text(strip=True)
        body = soup.body
        if not body:
            return None

        total_text = body.get_text(strip=True)
        if not total_text:
            return None

        return len(main_text) / len(total_text)
    except Exception:
        return None


def parse_page(
    result: FetchResult,
    base_url: str,
    *,
    is_homepage: bool = False,
) -> ParsedPage:
    """Parse *result* and return a :class:`ParsedPage`.

    Args:
        result: The fetch result containing HTML and headers.
        base_url: The crawl root URL — used for classifying internal vs external links.
        is_homepage: True if *result.url* is the crawl's start URL.
    """
    page_url = result.final_url or result.url
    # AF5: a PDF has bytes in `.content`, not `.html`, so sizing off `html`
    # reported 0 for all 552 crawled PDFs.
    # Item 4.4: when no body was read, fall back to what the server reported
    # (`resolve_size`) instead of 0 — and keep the two apart, because a crawled
    # image has no body here at all and used to record 0 bytes whatever its
    # real weight. `response_size_source` says which of the three happened.
    if result.html:
        size_bytes, size_source = len(result.html.encode("utf-8")), SIZE_FROM_BODY
    elif result.content:
        size_bytes, size_source = len(result.content), SIZE_FROM_BODY
    else:
        resolved, size_source = resolve_size(result)
        size_bytes = resolved if resolved is not None else 0

    # AF5: compute PDF metadata BEFORE the non-HTML early return. It used to sit
    # ~60 lines below, which is unreachable for exactly the content type it
    # handles — 552 PDFs crawled, pdf_metadata None every time, and
    # DOCUMENT_PROPS_MISSING could never fire (P13, guard-scope).
    # Spec:  docs/pending/2026-08-30_audit-fixes.md#AF5
    # Tests: tests/test_pdf_metadata.py
    pdf_metadata = None
    if "pdf" in (result.content_type or "") and result.content:
        pdf_metadata = _extract_pdf_metadata(result.content)

    if not result.html:
        # Non-HTML response or failed fetch — return a minimal record
        return ParsedPage(
            url=result.url,
            final_url=result.final_url,
            status_code=result.status_code,
            response_size_bytes=size_bytes,
        response_size_source=size_source,
            pdf_metadata=pdf_metadata,
            content_type=result.content_type,
            is_html_response=False,
            title=None,
            meta_description=None,
            og_title=None,
            og_description=None,
            og_image=None,
            twitter_card=None,
            canonical_url=None,
            h1_tags=[],
            headings_outline=[],
            is_indexable=True,
            robots_directive=None,
            robots_source="meta",
            links=[],
            has_favicon=None,
            has_viewport_meta=False,
            schema_types=[],
            external_script_count=0,
            external_stylesheet_count=0,
            img_missing_alt_count=0,
            image_urls=[],
            empty_anchor_count=0,
            stacked_link_groups=[],
            internal_nofollow_count=0,
            mixed_content_items=[],
            unsafe_cross_origin_links=[],
            internal_nofollow_links=[],
            lang_attr=None,
        )

    soup = BeautifulSoup(result.html, "lxml")
    # 3.4 — `<base href>` retargets every relative reference in the document.
    # Resolved ONCE here and passed to each extractor as `base_href`, rather
    # than substituted for `page_url`: `page_url` also decides internal vs
    # external and whether the page is https, and a cross-domain `<base href>`
    # must not change either of those answers.
    base_href = _effective_base(soup, page_url)

    is_indexable, robots_directive, robots_source = _parse_robots_signals(soup, result.headers)

    # Calculate text-to-html ratio and code breakdown
    text_to_html_ratio = None
    _code_breakdown = None
    if result.html:
        visible_text = soup.get_text()
        if result.response_size_bytes > 0:
            text_to_html_ratio = len(visible_text) / result.response_size_bytes
            # Calculate what's taking up the space
            script_bytes = sum(len(str(s)) for s in soup.find_all("script"))
            style_bytes = sum(len(str(s)) for s in soup.find_all("style"))
            svg_bytes = sum(len(str(s)) for s in soup.find_all("svg"))
            html_total = result.response_size_bytes
            text_bytes = len(visible_text.encode("utf-8", errors="replace"))
            markup_bytes = html_total - script_bytes - style_bytes - svg_bytes - text_bytes
            _code_breakdown = {
                "html_total_kb": round(html_total / 1024, 1),
                "text_kb": round(max(0, text_bytes) / 1024, 1),
                "script_kb": round(script_bytes / 1024, 1),
                "style_kb": round(style_bytes / 1024, 1),
                "svg_kb": round(svg_bytes / 1024, 1),
                "markup_kb": round(max(0, markup_bytes) / 1024, 1),
            }

    # PDF metadata is computed before the non-HTML early return (AF5).

    # Cycle GG / GA1 fix: pre-compute the "answer buried under H2/H3"
    # signal here, where soup is still in scope. Avoids storing raw HTML on
    # ParsedPage (per continuation-prompt Q2). The flag is consumed at check
    # time by api.services.extractability.audit_answerability via the
    # pre-computed parsed_page.is_answer_buried field. Localised import
    # keeps the parser module's import surface stable.
    try:
        from api.services.extractability import ContentNodeAuditor
        _section_walk = ContentNodeAuditor.walk_sections(soup)
        is_answer_buried: bool | None = (
            ContentNodeAuditor.is_answer_buried(_section_walk) if _section_walk else None
        )
    except Exception:
        # Defensive: never let an audit failure abort the parse pipeline.
        # is_answer_buried stays None and the check silently skips.
        is_answer_buried = None

    # M3.1: SCHEMA_VISIBLE_MISMATCH — pre-compute at parse time where
    # soup (and therefore full visible text) is in scope. The result is a
    # compact list of {"field", "value"} dicts stored on ParsedPage.
    schema_visible_mismatch_fields: list[dict] | None = None
    _schema_blocks = _extract_schema_blocks(soup)
    if _schema_blocks:
        try:
            from api.services.schema_typing import check_schema_visible_mismatch
            _visible_text = soup.get_text()
            schema_visible_mismatch_fields = check_schema_visible_mismatch(
                _schema_blocks, _visible_text
            )
        except Exception:
            # Defensive: never let this abort the parse pipeline.
            schema_visible_mismatch_fields = None

    # Item 3: one content scope for the whole parse. Built once here and
    # handed to every helper that means "the main content", so the word count,
    # the intro text, the cross-reference count and the query-coverage check
    # cannot disagree about what content is — and so none of them has to
    # mutate the soup the later extractors are still reading.
    try:
        _content = _content_root(soup)
    except Exception:
        _content = None
    _content_word_list = _content_words(_content)

    # A template that puts EVERY word inside nav / header / footer / aside.
    # Rare, but the consequence of taking it at face value is that eleven
    # word-count-gated checks go quiet on that page and THIN_CONTENT's
    # `0 < wc` guard suppresses the twelfth — silence across a dozen checks,
    # which is the failure this whole phase exists to remove (P2/P9). So the
    # page is counted with its chrome and the shortfall is logged rather than
    # dropped. A known-inflated count that says so beats twelve checks that
    # say nothing. This cannot mask §5.3: the 152-word fees page has its
    # content outside the chrome, so it never reaches here.
    if not _content_word_list:
        try:
            _wider = _content_root(soup, include_chrome=True)
        except Exception:
            _wider = None
        _wider_words = _content_words(_wider)
        if _wider_words:
            logger.info("content_scope_empty", extra={
                "url": page_url,
                "content_words": 0,
                "words_including_chrome": len(_wider_words),
            })
            # The wider scope BECOMES this page's content scope, so the word
            # count, the intro text and the query-coverage check still agree
            # with each other. One definition per page is the point of item 3;
            # a fallback that moved only the word count would put the defect
            # back in a new place.
            _content, _content_word_list = _wider, _wider_words

    # M3.2: AI_CONTENT_NOT_IN_TEXT — pre-compute at parse time where
    # soup is in scope. Detects pages whose content is locked in media/embeds.
    # The scope above is built first and passed in: this check gates on the
    # word count, so reading a count of its own would let the page report one
    # number and the finding rest on another. On a page the all-chrome
    # fallback rescues, that gap is the whole difference between "92 words"
    # and "content is not in text form" (carried from the item 3 QA gate).
    from api.services.extractability import detect_content_not_in_text
    content_not_in_text_reason = detect_content_not_in_text(
        soup, _count_words(soup, content_root=_content))

    # M3.3: X-Robots-Tag AI-preview directives
    _ai_preview_suppressed, _ai_bot_blocked, _ai_preview_dir, _ai_bot_blocked_dir = (
        _parse_x_robots_ai_directives(result.headers)
    )

    # M3.5: Main content ratio — pre-compute where soup is in scope
    try:
        _main_content_ratio_val = _main_content_ratio(soup)
    except Exception:
        _main_content_ratio_val = None

    # ── Agent-readiness Phase 1 signals (computed where soup is in scope) ──
    # Each is wrapped defensively so a parse quirk never aborts the pipeline.
    try:
        _js_dep_nav = _detect_js_dependent_navigation(soup)
    except Exception:
        _js_dep_nav = False
    try:
        _has_main_landmark = _has_landmark(soup, "main", "main")
    except Exception:
        _has_main_landmark = True
    try:
        _has_nav_landmark = _has_landmark(soup, "nav", "navigation")
    except Exception:
        _has_nav_landmark = True
    try:
        _non_semantic_buttons = _find_non_semantic_buttons(soup)
    except Exception:
        _non_semantic_buttons = []
    try:
        _unnamed_interactive = _find_unnamed_interactive(soup)
    except Exception:
        _unnamed_interactive = []
    try:
        _placeholder_links = _find_placeholder_links(soup, page_url, base_url,
                                                     base_href=base_href)
    except Exception:
        _placeholder_links = []
    # Homepage-only: is contact info present as readable text?
    _contact_in_text: bool | None = None
    if is_homepage:
        try:
            _contact_in_text = _has_contact_info_in_text(soup)
        except Exception:
            _contact_in_text = None

    return ParsedPage(
        url=result.url,
        final_url=result.final_url,
        status_code=result.status_code,
        response_size_bytes=size_bytes,
        response_size_source=size_source,
        title=_extract_title(soup),
        meta_description=_extract_meta(soup, "description"),
        og_title=_extract_og(soup, "og:title"),
        og_description=_extract_og(soup, "og:description"),
        og_image=_extract_og(soup, "og:image"),
        twitter_card=_extract_meta(soup, "twitter:card"),
        canonical_url=_extract_canonical(soup, page_url, base_href),
        h1_tags=_extract_h1s(soup),
        headings_outline=_extract_headings_outline(soup, result.html),
        is_indexable=is_indexable,
        robots_directive=robots_directive,
        robots_source=robots_source,
        links=_extract_links(soup, page_url, base_url, base_href),
        has_favicon=_check_favicon(soup) if is_homepage else None,
        has_viewport_meta=_has_viewport_meta(soup),
        schema_types=_extract_schema_types(soup),
        schema_blocks=_extract_schema_blocks(soup),
        external_script_count=_count_external_scripts(soup, page_url, base_href),
        external_stylesheet_count=_count_external_stylesheets(soup, page_url, base_href),
        word_count=len(_content_word_list),
        pagination_next=_extract_link_rel(soup, "next"),
        pagination_prev=_extract_link_rel(soup, "prev"),
        amphtml_url=_extract_link_rel(soup, "amphtml"),
        meta_refresh_url=_extract_meta_refresh_url(soup),
        mixed_content_count=_count_mixed_content(soup, page_url),
        mixed_content_active_count=_count_mixed_content_active(soup, page_url),
        mixed_content_passive_count=_count_mixed_content_passive(soup, page_url),
        unsafe_cross_origin_count=_count_unsafe_cross_origin(soup, page_url, base_href),
        mixed_content_items=_find_mixed_content(soup, page_url),
        unsafe_cross_origin_links=_find_unsafe_cross_origin(soup, page_url, base_href),
        internal_nofollow_links=_find_internal_nofollow(soup, page_url, base_url, base_href),
        has_hsts=_check_hsts(result.headers, page_url),
        img_missing_alt_count=_count_img_missing_alt(soup),
        img_missing_alt_srcs=_find_img_missing_alt_srcs(soup, page_url, base_href),
        image_urls=_extract_image_urls(soup, page_url, base_href),
        empty_anchor_count=_count_empty_anchors(soup),
        empty_anchor_hrefs=_find_empty_anchors(soup, page_url, base_href),
        stacked_link_groups=_find_stacked_links(soup, page_url, base_href),
        internal_nofollow_count=_count_internal_nofollow(soup, page_url, base_url, base_href),
        lang_attr=_extract_lang(soup),
        # v1.7 AI-Readiness fields
        text_to_html_ratio=text_to_html_ratio,
        code_breakdown=_code_breakdown,
        has_json_ld=_has_json_ld_script(soup),
        pdf_metadata=pdf_metadata,
        content_type=result.content_type,
        is_html_response=True,
        # v1.9 Image Intelligence
        image_data=_extract_image_data(soup, page_url, base_href),
        # Analytics & Measurement (analytics category — 2026-08-06 spec)
        analytics_tags=_extract_analytics_tags(soup),
        has_consent_mode=_detect_consent_mode(soup),
        untrackable_outbound_hrefs=_find_untrackable_outbound_links(soup, page_url, base_href),
        cta_elements=_extract_cta_elements(soup),
        # v2.1 GEO Analyzer fields
        is_spa_shell=_detect_spa_shell(soup),
        author_detected=_detect_author(soup),
        date_published=_extract_date_published(soup),
        date_modified=_extract_date_modified(soup),
        code_block_count=_count_code_blocks(soup),
        ordered_list_item_count=len(soup.select("ol > li")),
        table_count=len(soup.find_all("table")),
        structured_element_count=_count_structured_elements(soup),
        first_200_words=_extract_first_n_words(soup, 200, content_root=_content),
        first_600_words=_extract_first_n_words(soup, 600, content_root=_content),
        first_1500_words=_extract_first_n_words(soup, 1500, content_root=_content),
        blockquote_count=len(soup.find_all("blockquote")),
        # Tier 1 GEO heuristics (spec §4.3–4.6)
        vague_opener_count=_count_vague_openers(soup),
        cross_reference_count=_count_cross_references(soup, content_root=_content),
        long_paragraph_count=_count_long_paragraphs(soup),
        query_coverage_weak=_check_query_coverage_weak(soup, content_root=_content),
        # Cycle GG / GA1 fix: GEO_SUMMARY_BURIED pre-computed signal.
        is_answer_buried=is_answer_buried,
        # M3.1: SCHEMA_VISIBLE_MISMATCH pre-computed field.
        schema_visible_mismatch_fields=schema_visible_mismatch_fields,
        # M3.2: AI_CONTENT_NOT_IN_TEXT pre-computed field.
        content_not_in_text_reason=content_not_in_text_reason,
        # M3.3: X-Robots-Tag AI-preview directives.
        ai_preview_suppressed=_ai_preview_suppressed,
        ai_bot_blocked=_ai_bot_blocked,
        ai_preview_directive=_ai_preview_dir,
        ai_bot_blocked_directive=_ai_bot_blocked_dir,
        # M3.5: Main content ratio.
        main_content_ratio=_main_content_ratio_val,
        # ── Agent-readiness Phase 1 ──
        is_homepage=is_homepage,
        js_dependent_navigation=_js_dep_nav,
        has_main_landmark=_has_main_landmark,
        has_nav_landmark=_has_nav_landmark,
        non_semantic_buttons=_non_semantic_buttons,
        unnamed_interactive=_unnamed_interactive,
        placeholder_links=_placeholder_links,
        contact_info_in_text=_contact_in_text,
        faq_blocks=_extract_faq_blocks(soup),
    )


# ---------------------------------------------------------------------------
# Private extraction helpers
# ---------------------------------------------------------------------------

def _extract_title(soup: BeautifulSoup) -> str | None:
    tag = soup.find("title")
    if not tag:
        return None
    text = tag.get_text(strip=True)
    return text if text else None


def _extract_meta(soup: BeautifulSoup, name: str) -> str | None:
    # Case-insensitive on `name`: HTML attribute names are not case-sensitive,
    # and `attrs={"name": "description"}` is. `<meta name="Description">` —
    # which several CMS themes emit — returned None and was reported as a
    # missing description on a page that had one.
    wanted = name.lower()
    tag = soup.find("meta", attrs={"name": lambda n: bool(n) and n.lower() == wanted})
    if not tag:
        return None
    content = tag.get("content", "")
    return content.strip() if content.strip() else None


def _extract_og(soup: BeautifulSoup, property_name: str) -> str | None:
    tag = soup.find("meta", property=property_name)
    if not tag:
        return None
    content = tag.get("content", "")
    return content.strip() if content.strip() else None


def _canonical_rel(rel) -> bool:
    """True when a `rel` attribute contains the `canonical` token.

    BeautifulSoup gives `rel` as a list of tokens, and `"canonical" in r` was
    comparing them case-sensitively: `rel="Canonical"` yielded no canonical at
    all, so a page that declared one was audited as if it had none.
    """
    if not rel:
        return False
    if isinstance(rel, str):
        rel = rel.split()
    return any(str(token).lower() == "canonical" for token in rel)


def _effective_base(soup: BeautifulSoup, page_url: str) -> str:
    """The URL relative references on this page resolve against.

    `<base href>` replaces the document URL as the base for every relative
    href/src/srcset in the document. The parser had no `<base href>` handling at
    all: on a page carrying `<base href="https://example.org/shop/">`, an
    `href="product/1"` resolved against the page's own path instead, producing
    `https://example.org/landing/product/1` — a URL that does not exist. Every
    link, canonical and image URL on such a page was wrong, which both
    fabricates broken links and hides the real ones.

    Per the HTML spec only the FIRST `<base href>` in document order counts, and
    a relative `<base href>` resolves against the document URL itself. An empty
    or whitespace-only href is ignored rather than treated as the page URL's
    directory, which is what `urljoin(page_url, "")` would quietly give.
    """
    tag = soup.find("base", href=True)
    if not tag:
        return page_url
    href = (tag.get("href") or "").strip()
    if not href:
        return page_url
    try:
        return urljoin(page_url, href) or page_url
    except ValueError:
        # A malformed base is not a reason to lose the page; fall back to the
        # document URL, which is what a browser with no usable base does.
        return page_url


def _extract_canonical(soup: BeautifulSoup, page_url: str,
                       base_href: str = "") -> str | None:
    tag = soup.find("link", rel=_canonical_rel)
    if not tag:
        return None
    href = tag.get("href", "").strip()
    if not href:
        return None
    # Resolve relative canonical URLs
    return urljoin(base_href or page_url, href)


def _extract_h1s(soup: BeautifulSoup) -> list[str]:
    return [h.get_text(strip=True) for h in soup.find_all("h1")]


def _extract_headings_outline(soup: BeautifulSoup, raw_html: str | None = None) -> list[dict]:
    """Return the heading outline, repairing lxml's non-spec block-in-heading split.

    AF3: we parse with lxml (libxml2, a pre-HTML5 parser), which closes an open
    ``<hN>`` when it meets a block element. Page builders emit
    ``<h3><p>Practicum Student</p></h3>`` routinely, and lxml turns that into an
    EMPTY ``<h3>`` followed by a stray paragraph. The HTML5 parsing algorithm
    does not close a heading on a ``<p>`` start tag, so browsers and search
    engines see the text — we were reporting 17 headings as empty that Google
    reads normally.

    When a heading looks empty, we recover its text from the raw HTML before
    concluding anything. A heading that is genuinely empty in the source stays
    empty.

    Spec:  docs/pending/2026-08-30_audit-fixes.md#AF3
    Tests: tests/test_heading_empty.py
    """
    recovered = _recover_block_wrapped_headings(raw_html) if raw_html else {}
    used: set[int] = set()
    outline = []
    for tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        level = int(tag.name[1])
        classes = " ".join(tag.get("class", []))
        text = tag.get_text(strip=True)
        if not text:
            # Take the next unused recovered text for this level, in document
            # order — lxml preserves heading order, so positional matching is
            # sound and avoids depending on class attributes.
            for idx, (lvl, rec) in enumerate(recovered.get("items", [])):
                if idx not in used and lvl == level:
                    text = rec
                    used.add(idx)
                    break
        # Item 3 / §5.2: say where the heading came from instead of leaving
        # every consumer to guess. A footer <h3>FAQ</h3> was reported as this
        # page's FAQ section, and a nav <h2>How can we help?</h2> satisfied the
        # conversational-heading check on a page with no questions in it.
        # Consumers read this with .get("chrome"): a row stored before this
        # change, and the hand-built fixtures in the suite, do not carry it.
        entry: dict = {"level": level, "text": text, "chrome": _in_chrome(tag)}
        if classes:
            entry["classes"] = classes
        outline.append(entry)
    return outline


_BLOCK_IN_HEADING_RE = re.compile(
    r"<h([1-6])\b[^>]*>\s*(<(?:p|div|ul|ol|span)\b.*?)</h\1\s*>",
    re.I | re.S,
)


def _recover_block_wrapped_headings(raw_html: str) -> dict:
    """Find ``<hN><p>text</p></hN>`` in the RAW html and return the text lxml drops.

    Returns ``{"items": [(level, text), ...]}`` in document order.
    """
    items: list[tuple[int, str]] = []
    try:
        for m in _BLOCK_IN_HEADING_RE.finditer(raw_html):
            inner = re.sub(r"(?is)<[^>]+>", " ", m.group(2))
            text = " ".join(inner.split())
            if text:
                items.append((int(m.group(1)), text))
    except Exception:  # never let a regex quirk break parsing
        return {"items": []}
    return {"items": items}


# Robots directives that forbid indexing. `none` is the one that matters here:
# Google documents it as the equivalent of `noindex, nofollow`, and it contains
# no "noindex" substring — so a substring test reported a page the owner had
# explicitly excluded as indexable. Editorial list, so it lives in one place
# rather than inline in the test.
_NOINDEX_DIRECTIVES = frozenset({"noindex", "none"})


def _robots_tokens(directive: str) -> list[str]:
    """Split a robots directive into comparable tokens.

    A directive is a comma-separated list, each item optionally ``key:value``
    (`max-image-preview:large`). Tokens are lowercased and stripped; a bot name
    prefix (`googlebot: noindex`) is NOT handled here, because `_blocks_indexing`
    treats any noindex token as blocking regardless of which bot it names —
    conservative in the direction that does not tell the owner a hidden page is
    fine.
    """
    return [t.strip().lower() for t in directive.split(",") if t.strip()]


def _blocks_indexing(directive: str) -> bool:
    """True when `directive` forbids indexing.

    Token comparison, not substring. `"noindex" in content.lower()` was the
    original test; it reads `content="none"` as indexable, and `is_indexable`
    gates roughly thirty downstream checks, so one missed token silently
    disabled a third of the catalogue for that page while the dashboard showed
    it as clean.
    """
    tokens = _robots_tokens(directive)
    for token in tokens:
        # A bot-scoped directive arrives as its own token in practice
        # ("googlebot: noindex"); take the part after the last colon only when
        # the whole token is not itself a key:value directive we know.
        head = token.split(":")[-1].strip() if ":" in token else token
        if token in _NOINDEX_DIRECTIVES or head in _NOINDEX_DIRECTIVES:
            return True
    return False


def _parse_robots_signals(
    soup: BeautifulSoup, headers: dict[str, str]
) -> tuple[bool, str | None, str]:
    """Return (is_indexable, robots_directive, robots_source) from meta tags and headers.

    robots_source is ``"header"`` when the directive came from an X-Robots-Tag HTTP
    response header, and ``"meta"`` when it came from a ``<meta name="robots">`` tag.
    """
    directive: str | None = None
    source: str = "meta"

    # Check X-Robots-Tag header first
    x_robots = headers.get("x-robots-tag", "")
    if x_robots:
        directive = x_robots
        source = "header"
        if _blocks_indexing(x_robots):
            return False, directive, source

    # Check meta robots tag
    meta_robots = soup.find("meta", attrs={"name": lambda n: n and n.lower() == "robots"})
    if meta_robots:
        content = meta_robots.get("content", "").strip()
        if content:
            directive = content
            source = "meta"
            if _blocks_indexing(content):
                return False, directive, source

    return True, directive, source


def _extract_links(
    soup: BeautifulSoup, page_url: str, base_url: str, base_href: str = ""
) -> list[ParsedLink]:
    links: list[ParsedLink] = []
    seen: set[str] = set()

    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:", "data:")):
            continue

        # Resolve relative URLs
        try:
            absolute = urljoin(base_href or page_url, href)
        except Exception:
            continue

        # Normalise for deduplication only — store original absolute for the link record
        parsed = urlparse(absolute)
        if parsed.scheme not in ("http", "https"):
            continue

        # Deduplicate within this page
        if absolute in seen:
            continue
        seen.add(absolute)

        internal = is_same_domain(absolute, base_url)
        text = tag.get_text(strip=True) or None
        links.append(ParsedLink(url=absolute, text=text, is_internal=internal,
                                in_chrome=_in_chrome(tag)))

    return links


def _check_favicon(soup: BeautifulSoup) -> bool:
    """Return True if a favicon link element is found (homepage only)."""
    for tag in soup.find_all("link"):
        rel = tag.get("rel", [])
        if isinstance(rel, str):
            rel = [rel]
        rel_lower = [r.lower() for r in rel]
        if "icon" in rel_lower or "shortcut icon" in rel_lower:
            return True
    return False


def _has_viewport_meta(soup: BeautifulSoup) -> bool:
    tag = soup.find("meta", attrs={"name": lambda n: n and n.lower() == "viewport"})
    return tag is not None


def _extract_schema_types(soup: BeautifulSoup) -> list[str]:
    """Extract @type values from JSON-LD scripts and microdata itemtype attributes."""
    types: list[str] = []

    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
            if isinstance(data, dict):
                _collect_schema_types(data, types)
            elif isinstance(data, list):
                for item in data:
                    if isinstance(item, dict):
                        _collect_schema_types(item, types)
        except (json.JSONDecodeError, TypeError):
            pass

    # Microdata
    for tag in soup.find_all(attrs={"itemtype": True}):
        itemtype = tag["itemtype"]
        # e.g. "https://schema.org/Organization" → "Organization"
        schema_type = itemtype.rstrip("/").rsplit("/", 1)[-1]
        if schema_type:
            types.append(schema_type)

    return list(dict.fromkeys(types))  # deduplicate, preserve order


def _collect_schema_types(data: dict, types: list[str]) -> None:
    t = data.get("@type")
    if isinstance(t, str) and t:
        types.append(t)
    elif isinstance(t, list):
        types.extend(v for v in t if isinstance(v, str) and v)
    # Yoast (and other plugins) wrap all types in a @graph array
    graph = data.get("@graph")
    if isinstance(graph, list):
        for node in graph:
            if isinstance(node, dict):
                _collect_schema_types(node, types)


def _extract_schema_blocks(soup: BeautifulSoup) -> list[dict] | None:
    """Extract full JSON-LD schema objects (for Phase 2.0 schema typing validation)."""
    blocks = []

    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
            # Flatten @graph arrays into top-level blocks
            if isinstance(data, dict):
                graph = data.get("@graph")
                if isinstance(graph, list):
                    blocks.extend(g for g in graph if isinstance(g, dict))
                else:
                    blocks.append(data)
            elif isinstance(data, list):
                blocks.extend(item for item in data if isinstance(item, dict))
        except (json.JSONDecodeError, TypeError):
            pass

    return blocks if blocks else None


def _script_inline_text(script) -> str:
    """Inline text of a <script>, robust to BeautifulSoup returning None for
    ``.string`` when the tag has mixed/multiple content."""
    if script.string:
        return script.string
    try:
        return script.get_text() or ""
    except Exception:
        return ""


def _extract_analytics_tags(soup: BeautifulSoup) -> list | None:
    """Detect GA4 / GTM / (legacy) UA tags from the page's scripts.

    Returns a list of ``{"type","id","via"}`` detections (``via`` is
    ``"src"`` for an external loader or ``"call"`` for an inline vendor call),
    or ``None`` when no analytics tag is present. Best-effort ``id`` (may be
    None). Detection requires a real vendor loader/call anchor — a bare
    measurement id in prose does NOT count (avoids false positives).

    Spec: docs/pending/2026-08-06_measurement-integrity-checks.md (MI1–MI3)
    """
    from api.crawler.analytics_patterns import TAG_SIGNATURES

    detections: list[dict] = []
    for script in soup.find_all("script"):
        src = (script.get("src") or "").strip()
        inline = _script_inline_text(script)
        for sig in TAG_SIGNATURES:
            src_hit = bool(src) and any(s in src for s in sig["src_substrings"])
            call_hit = any(c in inline for c in sig["call_substrings"])
            if not (src_hit or call_hit):
                continue
            haystack = f"{src}\n{inline}"
            m = sig["id_re"].search(haystack)
            tag_id = m.group(0) if m else None
            # A gtag('config',…) call / gtag/js loader with no matching id is
            # another Google product (Ads AW-, Floodlight DC-), not this vendor.
            if sig.get("require_id") and tag_id is None:
                continue
            detections.append({
                "type": sig["type"],
                "id": tag_id,
                "via": "src" if src_hit else "call",
            })
    return detections or None


def _detect_consent_mode(soup: BeautifulSoup) -> bool | None:
    """True when a Google Consent Mode v2 signal is present in an inline script,
    False when analytics scripts exist but no consent signal is found, and None
    when there are no scripts to inspect at all.

    Spec: docs/pending/2026-08-06_measurement-integrity-checks.md (MI4)
    """
    from api.crawler.analytics_patterns import CONSENT_MODE_SIGNALS

    scripts = soup.find_all("script")
    if not scripts:
        return None
    for script in scripts:
        text = _script_inline_text(script)
        if not text:
            continue
        lowered = text.replace(" ", "").lower()
        for sig in CONSENT_MODE_SIGNALS:
            if sig.replace(" ", "").lower() in lowered:
                return True
    return False


def _find_untrackable_outbound_links(soup: BeautifulSoup, page_url: str,
                                     base_href: str = "") -> list | None:
    """External image/icon links with no identifiable label.

    Returns the absolute hrefs of external ``<a>`` elements that contain a
    visual element (img/svg/picture/icon) but have NO anchor text, aria-label,
    title, or image alt — so GA4's outbound-click event records an empty
    ``link_text`` and the click can't be attributed. A truly empty anchor with
    no visual content is intentionally excluded (that's an empty-anchor issue,
    flagged elsewhere) — and any anchor that HAS a label is excluded (so a
    labelled image link does not fire, the MI6 adversarial case).

    Spec: docs/pending/2026-08-06_measurement-integrity-checks.md (MI6)
    """
    hrefs: list[str] = []
    for a in soup.find_all("a", href=True):
        href = (a.get("href") or "").strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:", "data:")):
            continue
        absolute = urljoin(base_href or page_url, href)
        if not absolute.startswith(("http://", "https://")):
            continue
        if is_same_domain(absolute, page_url):
            continue  # external links only
        if a.get_text(strip=True):
            continue  # has visible text → trackable
        if (a.get("aria-label") or "").strip() or (a.get("title") or "").strip():
            continue  # has an accessible label → identifiable
        img = a.find("img")
        if img is not None and (img.get("alt") or "").strip():
            continue  # image carries alt text → identifiable
        has_visual = (
            img is not None
            or a.find(["svg", "picture", "i", "span"]) is not None
        )
        if not has_visual:
            continue  # empty anchor with no visual — handled by the empty-anchor check
        hrefs.append(absolute)
    return hrefs or None


_MAX_CTA_ELEMENTS = 300  # bound the per-page CTA payload on huge pages (P9)
# How many ancestors to scan for a tracking marker. Click-tracking JS commonly
# uses `closest('[class*="track-"]')`, and page builders (Elementor, Gutenberg)
# put the custom class on the WIDGET WRAPPER, not the inner <a>. 4 levels covers
# button → button-wrapper → widget-container → widget (the Elementor depth).
_MAX_CTA_ANCESTORS = 4


def _cta_ancestor_markers(el) -> tuple[list, list]:
    """Return ``(class_tokens, data_attr_names)`` of *el*'s nearest ancestors, so
    the checker can detect a tracking marker sitting on a wrapper element (the
    common page-builder pattern) via TOKEN-prefix matching — not a substring over
    a blob, which would false-match generic classes like ``slick-track``."""
    classes: list[str] = []
    data: list[str] = []
    node = getattr(el, "parent", None)
    for _ in range(_MAX_CTA_ANCESTORS):
        name = getattr(node, "name", None)
        if node is None or name in (None, "body", "html", "[document]"):
            break
        classes.extend(c.lower() for c in (node.get("class") or []))
        data.extend(k.lower() for k in getattr(node, "attrs", {}) if k.lower().startswith("data-"))
        node = getattr(node, "parent", None)
    return classes, data


def _extract_cta_elements(soup: BeautifulSoup) -> list | None:
    """Structural extraction of button-like CTA elements for MI7 (measurement
    coverage). Returns compact ``{text, class, onclick, data_attrs, context}``
    dicts for ``<button>``, ``role="button"``, and button-styled ``<a>``/
    ``<input>``. ``context`` is the ancestor class/data-attr text, so a tracking
    marker on a wrapper element is detectable.

    Editorial classification — which are *conversion* CTAs and which count as
    *tracked* — is applied by the analytics checker (config in
    ``analytics_patterns.py``), not here, keeping vocabulary out of the parser.

    Spec: docs/pending/2026-08-09_cta-tracking-coverage.md (MI7)
    """
    from api.crawler.analytics_patterns import CTA_BUTTON_CLASS_HINTS

    out: list[dict] = []
    cta_total = 0          # every qualifying CTA, including those past the cap
    for el in soup.find_all(["button", "a", "input"]):
        classes = " ".join(el.get("class", []) or [])
        cl = classes.lower()
        role = (el.get("role") or "").lower()
        name = el.name
        if name == "button" or role == "button":
            is_cta = True
        elif name == "input":
            is_cta = (el.get("type") or "").lower() in ("submit", "button")
        else:  # <a>
            is_cta = bool(_BUTTON_CLASS_RE.search(classes)) or any(h in cl for h in CTA_BUTTON_CLASS_HINTS)
        if not is_cta:
            continue
        text = (el.get_text(" ", strip=True)
                or (el.get("aria-label") or "")
                or (el.get("value") or "")
                or (el.get("title") or "")).strip()
        if not text:
            continue  # unnamed control — can't classify conversion intent
        ctx_classes, ctx_data = _cta_ancestor_markers(el)
        entry = {
            "text": text[:120],
            "class": classes,
            "onclick": (el.get("onclick") or ""),
            "data_attrs": [k for k in el.attrs if k.lower().startswith("data-")],
            "context_classes": ctx_classes,   # ancestor class tokens (lowercased)
            "context_data": ctx_data,          # ancestor data-* attr names (lowercased)
        }
        cta_total += 1
        if len(out) >= _MAX_CTA_ELEMENTS:
            continue        # keep counting, stop collecting
        out.append(entry)
    if cta_total > len(out):
        # P9 — a cap on core input must announce what it dropped. Silence here
        # reads downstream as "this page has 300 CTAs", not "we stopped
        # collecting at 300 of N".
        logger.info("cta_elements_capped", extra={
            "cap": _MAX_CTA_ELEMENTS, "kept": len(out), "found": cta_total,
        })
    return out or None


def _count_external_scripts(soup: BeautifulSoup, page_url: str,
                            base_href: str = "") -> int:
    count = 0
    for tag in soup.find_all("script", src=True):
        src = tag["src"].strip()
        if src and not src.startswith(("javascript:", "data:")):
            absolute = urljoin(base_href or page_url, src)
            if not is_same_domain(absolute, page_url):
                count += 1
    return count


def _count_external_stylesheets(soup: BeautifulSoup, page_url: str,
                                base_href: str = "") -> int:
    count = 0
    for tag in soup.find_all("link", rel=True):
        rel = tag.get("rel", [])
        if isinstance(rel, str):
            rel = [rel]
        if "stylesheet" not in [r.lower() for r in rel]:
            continue
        href = tag.get("href", "").strip()
        if href:
            absolute = urljoin(base_href or page_url, href)
            if not is_same_domain(absolute, page_url):
                count += 1
    return count


# ---------------------------------------------------------------------------
# One notion of "the main content" (item 3)
#
# Before this, the parser had no single answer to "is this part of the page
# the content?". Three helpers deleted chrome by mutating the shared soup
# mid-construction, one word counter excluded it by tag name only, and two
# extractors ignored it entirely — so four checks disagreed about the same
# page. Everything that means "content" now goes through `_content_root`.
#
# Spec:  the Phase 8 confirmed-leads spec (folded 2026-11-30) §5
# Tests: tests/test_chrome_is_not_content.py
# ---------------------------------------------------------------------------

#: Site-wide furniture. A heading, link or word found inside one of these
#: belongs to the template, not to this page.
_CHROME_TAGS = frozenset({"nav", "header", "footer", "aside"})

#: Never content, wherever it sits: markup carrying no visible words
#: (``script`` / ``style`` / ``template``), text a browser shows only when
#: scripting is OFF (``noscript``), and the contents of a dropdown, which is a
#: control rather than prose — a ``<select>`` of 34 country names added 34
#: words to every page that carried it.
_NON_CONTENT_TAGS = frozenset({"script", "style", "noscript", "template",
                               "select", "option"})

#: Kept for callers that want the old tag-name union by name.
_EXCLUDED_TAGS = _CHROME_TAGS | {"script", "style"}

_HIDDEN_STYLE_RE = re.compile(
    r"(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden)\s*(?:;|$)", re.I)


def _is_hidden(tag) -> bool:
    """True if *tag* hides itself from a sighted reader through markup alone.

    Only three signals are visible to a static crawler: the ``hidden``
    attribute, ``aria-hidden="true"``, and ``display:none`` /
    ``visibility:hidden`` in an INLINE ``style``. A rule in a stylesheet is
    not visible here, so a class-based ``display:none`` still counts as
    content. That is a stated limit, not a claim: the measured cases were an
    inline-styled cookie banner and an ``aria-hidden`` mobile menu, and
    guessing at CSS would be worse than counting it.
    """
    try:
        if tag.has_attr("hidden"):
            return True
        if str(tag.get("aria-hidden", "")).strip().lower() == "true":
            return True
        style = tag.get("style")
        return bool(style and _HIDDEN_STYLE_RE.search(str(style)))
    except Exception:
        return False


#: Sectioning elements that own a ``<header>`` / ``<footer>`` of their own.
#: HTML5 scopes those two to their nearest sectioning ancestor, and
#: ``<article><header><h1>Post Title</h1></header>`` is what WordPress emits
#: for every post on the site. A blanket ancestor test would therefore have
#: classified each post's own title block, byline and date as site furniture
#: and deleted them from the word count — a false positive on the commonest
#: markup on the web, introduced by the fix for the opposite problem.
_SECTIONING = frozenset({"article", "section", "main"})


def _is_chrome_region(el) -> bool:
    """True if *el* is itself a site-wide chrome region.

    ``nav`` and ``aside`` are chrome wherever they sit: an in-article table of
    contents is navigation and an in-article ``<aside>`` is by definition
    tangential to the content around it. ``header`` and ``footer`` are chrome
    only when no sectioning element owns them.
    """
    try:
        name = el.name
        if name in ("nav", "aside"):
            return True
        if name in ("header", "footer"):
            return el.find_parent(list(_SECTIONING)) is None
        return False
    except Exception:
        return False


def _in_chrome(tag) -> bool:
    """True if *tag* sits inside a chrome region.

    Non-mutating by design: it walks ancestors instead of deleting them,
    because later extractors read the same soup. `_count_long_paragraphs` has
    done it this way since Cycle W and documented the hazard; its three
    siblings decomposed instead, and that is the whole of §5.1 (P13 — one rule
    with two implementations, the correct one unused).
    """
    try:
        for parent in tag.parents:
            if parent.name == "body":
                break
            if parent.name in _CHROME_TAGS and _is_chrome_region(parent):
                return True
        return False
    except Exception:
        return False


def _content_root(soup: BeautifulSoup, *, include_chrome: bool = False):
    """A DETACHED copy of ``<body>`` holding only this page's content.

    Chrome, non-content tags and markup-hidden subtrees are removed from the
    copy, so the original soup is untouched and every later extractor still
    sees the whole document. `parse_page` builds this once and hands it to
    each caller, which is what stops the word count, the intro text, the
    cross-reference count and the query-coverage check from disagreeing about
    what "content" means.

    With ``include_chrome=True`` the chrome regions are kept and only the
    never-content tags and hidden subtrees go. That is the fallback scope for
    a template that puts every word inside its chrome — see `parse_page`.

    Returns None when the document has no ``<body>``.
    """
    body = soup.find("body")
    if body is None:
        return None
    import copy
    try:
        root = copy.deepcopy(body)
    except Exception:
        # A copy failure must not cost the page its word count; fall back to
        # the live body and accept chrome in the total rather than returning
        # zero words for a page full of them.
        return body
    for tag in root.find_all(list(_NON_CONTENT_TAGS)):
        if not getattr(tag, "decomposed", False):
            tag.decompose()
    if not include_chrome:
        # Document order, so an outer region takes its inner ones with it;
        # the `decomposed` guard skips what has already gone.
        for tag in root.find_all(list(_CHROME_TAGS)):
            if getattr(tag, "decomposed", False):
                continue
            if _is_chrome_region(tag):
                tag.decompose()
    # Hidden subtrees. Document order means a hidden wrapper is reached before
    # its children, and takes them with it; the `decomposed` guard skips the
    # children that have already gone.
    for tag in root.find_all(True):
        if getattr(tag, "decomposed", False):
            continue
        if _is_hidden(tag):
            tag.decompose()
    return root


def _content_words(content_root) -> list[str]:
    """The content's visible words, in document order."""
    if content_root is None:
        return []
    return content_root.get_text(separator=" ").split()


def _count_words(soup: BeautifulSoup, *, content_root=None) -> int:
    """Count this page's content words (spec §E5).

    `content_root` is the shared copy from `_content_root`; when omitted the
    helper builds its own, so a caller holding only a soup still gets the
    same answer.
    """
    root = content_root if content_root is not None else _content_root(soup)
    return len(_content_words(root))


def _extract_link_rel(soup: BeautifulSoup, rel_value: str) -> str | None:
    """Return the href of the first <link rel="..."> matching *rel_value*, or None."""
    tag = soup.find("link", rel=lambda r: r and rel_value in (r if isinstance(r, list) else [r]))
    if not tag:
        return None
    return tag.get("href", "").strip() or None


def _extract_meta_refresh_url(soup: BeautifulSoup) -> str | None:
    """Return the redirect URL from a meta refresh tag, or None if absent/reload-only."""
    tag = soup.find("meta", attrs={"http-equiv": lambda v: v and v.lower() == "refresh"})
    if not tag:
        return None
    content = tag.get("content", "")
    # content may be "0; url=/new-page" or just "30" (page reload)
    lower = content.lower()
    if "url=" not in lower:
        return None
    # Extract everything after url=
    idx = lower.index("url=") + 4
    return content[idx:].strip() or None


# Active mixed content = executable/render-blocking resources the browser BLOCKS
# outright on an https page (script, iframe, stylesheet). Passive = display media
# the browser auto-upgrades or loads with a warning (img/av). Split so the report
# can distinguish a broken page from a cosmetic warning (audit R2.x #2).
_MIXED_ACTIVE_TAGS = {"script": "src", "iframe": "src"}
_MIXED_PASSIVE_TAGS = {"img": "src", "audio": "src", "video": "src", "source": "src"}


def _find_http_src(soup: BeautifulSoup, tagmap: dict[str, str]) -> list[dict]:
    """The http:// resources on the page, with the tag that loads each one.

    A count alone names a page but not the thing to fix. Whoever has to edit the
    template needs the URL and the element — see `_find_unsafe_cross_origin`.
    """
    found: list[dict] = []
    for tag_name, attr in tagmap.items():
        for tag in soup.find_all(tag_name):
            url = (tag.get(attr) or "").strip()
            if url.startswith("http://"):
                found.append({"url": url, "tag": tag_name})
    return found


def _count_http_src(soup: BeautifulSoup, tagmap: dict[str, str]) -> int:
    return len(_find_http_src(soup, tagmap))


def _count_mixed_content_active(soup: BeautifulSoup, page_url: str) -> int:
    """http:// script/iframe/stylesheet on an https page (browser-blocked)."""
    if not page_url.startswith("https://"):
        return 0
    n = _count_http_src(soup, _MIXED_ACTIVE_TAGS)
    for tag in soup.find_all("link"):
        rel = tag.get("rel", [])
        if isinstance(rel, str):
            rel = [rel]
        if "stylesheet" in [r.lower() for r in rel] and (tag.get("href") or "").startswith("http://"):
            n += 1
    return n


def _count_mixed_content_passive(soup: BeautifulSoup, page_url: str) -> int:
    """http:// img/media on an https page (auto-upgraded / loaded with a warning)."""
    if not page_url.startswith("https://"):
        return 0
    return _count_http_src(soup, _MIXED_PASSIVE_TAGS)


def _count_mixed_content(soup: BeautifulSoup, page_url: str) -> int:
    """Total mixed-content resources (active + passive). Backward-compatible."""
    return _count_mixed_content_active(soup, page_url) + _count_mixed_content_passive(soup, page_url)


def _find_mixed_content(soup: BeautifulSoup, page_url: str) -> list[dict]:
    """Every http:// resource on an https page, tagged active or passive.

    Evidence for MIXED_CONTENT. Active resources are browser-BLOCKED; passive
    ones are auto-upgraded or warned about — the operator needs to know which,
    and which URL.
    """
    if not page_url.startswith("https://"):
        return []
    found: list[dict] = []
    for item in _find_http_src(soup, _MIXED_ACTIVE_TAGS):
        found.append({**item, "severity": "active"})
    for tag in soup.find_all("link"):
        rel = tag.get("rel", [])
        if isinstance(rel, str):
            rel = [rel]
        href = (tag.get("href") or "").strip()
        if "stylesheet" in [r.lower() for r in rel] and href.startswith("http://"):
            found.append({"url": href, "tag": "link", "severity": "active"})
    for item in _find_http_src(soup, _MIXED_PASSIVE_TAGS):
        found.append({**item, "severity": "passive"})
    return found


def _find_unsafe_cross_origin(soup: BeautifulSoup, page_url: str,
                              base_href: str = "") -> list[dict]:
    """External ``target=_blank`` links missing noopener/noreferrer, WITH the href.

    Purpose: make the finding fixable. Reporting "6 unsafe external links on this
             page" names the page but not the links, so the operator has to
             re-audit the page by hand to act on it — which is most of the work
             the tool was supposed to save.
    Tests:   tests/test_issue_evidence.py::TestUnsafeCrossOriginEvidence

    Sibling of `_find_empty_anchors` / `_find_img_missing_alt_srcs`, which have
    always returned evidence. These three link/resource checks were counted but
    never captured (P5 — the same class, fixed together).
    """
    found: list[dict] = []
    for tag in soup.find_all("a", href=True):
        target = tag.get("target", "")
        if target.lower() != "_blank":
            continue
        href = tag.get("href", "").strip()
        if not href or href.startswith(("#", "javascript:", "mailto:")):
            continue
        try:
            absolute = urljoin(base_href or page_url, href)
        except Exception:
            continue
        if is_same_domain(absolute, page_url):
            continue  # internal link — not a cross-origin concern
        rel_val = tag.get("rel", [])
        if isinstance(rel_val, str):
            rel_val = rel_val.split()
        rel_lower = [r.lower() for r in rel_val]
        if "noopener" not in rel_lower and "noreferrer" not in rel_lower:
            found.append({
                "href": absolute,
                "text": (tag.get_text(strip=True) or "")[:80],
                "rel": " ".join(rel_val) if rel_val else "",
            })
    return found


def _count_unsafe_cross_origin(soup: BeautifulSoup, page_url: str,
                               base_href: str = "") -> int:
    """Count external target=_blank links missing noopener/noreferrer."""
    return len(_find_unsafe_cross_origin(soup, page_url, base_href))


def _check_hsts(headers: dict[str, str], page_url: str) -> bool | None:
    """Return True/False for HTTPS pages (HSTS present/absent), None for HTTP pages."""
    if not page_url.startswith("https://"):
        return None
    return "strict-transport-security" in {k.lower() for k in headers}


def _count_img_missing_alt(soup: BeautifulSoup) -> int:
    """Count <img> tags with no usable alt text.

    WCAG 2.2 §1.1.1 — ``alt=""`` is the PRESCRIBED markup for a decorative
    image, not a defect: it tells assistive technology to skip the image, which
    is the intended behaviour. It is therefore NOT counted here. Flagged:

      * ``alt`` attribute absent entirely           -> no alt text at all
      * ``alt=" "`` (whitespace-only, non-empty)    -> neither descriptive text
        nor the empty-string decorative signal; announced inconsistently by
        screen readers and flagged by accessibility tooling.

    ``<img alt>`` parses to the empty string per the HTML Living Standard, so it
    is decorative and is not counted.

    Before 2026-08-30 this counted ``alt=""`` as missing, which produced 156
    findings on a customer site whose alt text was complete — while the image
    path (``_detect_decorative`` -> ``image_analyzer._check_alt_text``) returned
    0 for the same 15 images in the same crawl. The two are now bound together
    by tests/test_checker_agreement.py (V5).

    Spec:  docs/pending/2026-08-30_alt-empty-vs-missing.md#A1
    Tests: tests/test_checker_agreement.py::TestAltPredicateAgreement

    Excludes tags whose ONLY source is an inline ``data:`` URI (a base64 spacer
    or inline SVG icon). Those are decorative by construction and have no URL,
    so they would land in the E1.3 count-only branch where the user's
    ``ignored_image_patterns`` escape hatch cannot reach them — flagging an
    unfixable, unsuppressible finding (P7).
    """
    count = 0
    for tag in soup.find_all("img"):
        if not _alt_is_unusable(tag.get("alt")):
            continue
        if _resolve_img_src(tag) is None and _is_inline_data_image(tag):
            continue
        count += 1
    return count


def _is_inline_data_image(tag) -> bool:
    """True when every source this tag carries is an inline ``data:`` URI."""
    values = [tag.get("src")] + [tag.get(a) for a in _LAZY_SRC_ATTRS]
    values += [tag.get(a) for a in ("srcset",) + _LAZY_SRCSET_ATTRS]
    present = [str(v).strip() for v in values if v and str(v).strip()]
    return bool(present) and all(v.startswith("data:") for v in present)


# ── E1: lazy-load aware image URL resolution ─────────────────────────────────
# Lazy-loading plugins (Smush, Elementor, WP Rocket, a3 Lazy Load, …) put a
# `data:` placeholder in `src` and the real URL in a data-* attribute. Reading
# only `src` therefore sees NOTHING on such a site: measured on livingsystems.ca
# (Smush), 9 of 9 images on one page and 11 of 11 on the homepage were invisible,
# so a 272-page crawl stored 13 images and printed "Image Health 97%" over them.
# Spec: docs/pending/2026-08-29_E1-lazy-loaded-image-extraction.md#E1.1
_LAZY_SRC_ATTRS: tuple[str, ...] = (
    "data-src", "data-lazy-src", "data-original", "data-lazy", "data-echo",
)
_LAZY_SRCSET_ATTRS: tuple[str, ...] = ("data-srcset", "data-lazy-srcset")


def _resolve_img_src(tag, page_url: str = "", base_href: str = "") -> str | None:
    """Return the absolute real URL for an ``<img>``, seeing through lazy-load
    placeholders, or ``None`` when no http(s) URL can be resolved.

    Purpose: one shared resolver so every image consumer sees the same URL set.
    Spec:    docs/pending/2026-08-29_E1-lazy-loaded-image-extraction.md#E1.1
    Tests:   tests/test_parser_lazy_images.py::TestResolveImgSrc

    Order: a real ``src`` wins; otherwise each of ``_LAZY_SRC_ATTRS`` in turn;
    otherwise the first candidate of ``srcset`` then ``_LAZY_SRCSET_ATTRS``.
    """
    candidates: list[str] = []

    raw_src = (tag.get("src") or "").strip()
    if raw_src and not raw_src.startswith("data:"):
        candidates.append(raw_src)

    for attr in _LAZY_SRC_ATTRS:
        val = (tag.get(attr) or "").strip()
        if val and not val.startswith("data:"):
            candidates.append(val)

    for attr in ("srcset",) + _LAZY_SRCSET_ATTRS:
        parsed_set = _parse_srcset(tag.get(attr, "") or "", page_url, base_href)
        if parsed_set:
            candidates.append(parsed_set[0])

    for candidate in candidates:
        try:
            absolute = urljoin(base_href or page_url, candidate) if (base_href or page_url) else candidate
        except Exception:
            continue
        if urlparse(absolute).scheme in ("http", "https"):
            return absolute
    return None


def _img_has_srcset(tag) -> bool:
    """True when the tag carries a srcset in any form (plain or lazy)."""
    return any((tag.get(a) or "").strip() for a in ("srcset",) + _LAZY_SRCSET_ATTRS)


def _img_srcset_candidates(tag, page_url: str = "", base_href: str = "") -> list[str]:
    """Parsed srcset candidates from whichever srcset attribute is populated."""
    for attr in ("srcset",) + _LAZY_SRCSET_ATTRS:
        parsed = _parse_srcset(tag.get(attr, "") or "", page_url, base_href)
        if parsed:
            return parsed
    return []


def _alt_is_unusable(alt) -> bool:
    """Return True when an ``alt`` value provides no accessible name AND is not
    the valid decorative signal.

    Single source of truth for the alt predicate — ``_count_img_missing_alt``
    and ``_find_img_missing_alt_srcs`` must never diverge, since one produces a
    count and the other the evidence list shown beside it.

    Spec:  docs/pending/2026-08-30_alt-empty-vs-missing.md#A1
    Tests: tests/test_checker_agreement.py::TestAltPredicateAgreement
    """
    if alt is None:
        return True                      # attribute absent — no alt text at all
    if not isinstance(alt, str):
        return True                      # malformed markup
    if alt == "":
        return False                     # WCAG-prescribed decorative image
    return not alt.strip()               # whitespace-only: neither text nor signal


def _find_img_missing_alt_srcs(soup: BeautifulSoup, page_url: str = "",
                               base_href: str = "") -> list[str]:
    """Return absolute URLs of <img> tags with no usable alt text.

    Uses the same ``_alt_is_unusable`` predicate as ``_count_img_missing_alt``
    so the count and the evidence list cannot disagree.

    E1.2: iterates every ``<img>`` (no ``src=True`` filter) and resolves the URL
    through ``_resolve_img_src``, so lazy-loaded images are included. A tag whose
    URL cannot be resolved is omitted from THIS list but still counts toward
    ``_count_img_missing_alt`` — the caller must not treat an empty list as
    "no missing alt" (see issue_checker, E1.3).
    """
    srcs = []
    for tag in soup.find_all("img"):
        if _alt_is_unusable(tag.get("alt")):
            resolved = _resolve_img_src(tag, page_url, base_href)
            if resolved:
                srcs.append(resolved)
    return srcs


def _extract_image_urls(soup: BeautifulSoup, page_url: str,
                        base_href: str = "") -> list[str]:
    """Return absolute URLs of all images on the page (for broken-image checks).

    E1.2: lazy-load aware — see ``_resolve_img_src``.
    """
    urls: list[str] = []
    for tag in soup.find_all("img"):
        resolved = _resolve_img_src(tag, page_url, base_href)
        if resolved:
            urls.append(resolved)
    return urls


def _count_empty_anchors(soup: BeautifulSoup) -> int:
    """Count <a href> tags whose visible text (and alt text of any child img) is empty."""
    anchors = _find_empty_anchors(soup)
    # Only count those without an aria-label as truly empty
    return sum(1 for a in anchors if not a.get("aria_label"))


def _find_empty_anchors(soup: BeautifulSoup, page_url: str = "",
                        base_href: str = "") -> list[dict]:
    """Return info about <a> tags with no visible anchor text or img alt text.

    Each entry is a dict with:
      - href: absolute URL of the link
      - aria_label: aria-label value if present, else None
      - has_children: bool — True if the <a> contains child elements (icons, SVGs, etc.)

    Links with a non-empty aria-label are still included (so the user can see
    them and decide), but flagged so the UI can display them differently.

    Relative hrefs are resolved to absolute URLs using *page_url*.
    """
    found: list[dict] = []
    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:", "data:")):
            continue
        # An anchor has a name if ANY accessible-name source is present: visible
        # text, aria-label, title, aria-labelledby, child img[alt], or child
        # aria-label. Reuse the shared helper so this stays consistent with the
        # interactive-element check (audit R2.x #1 — previously missed
        # aria-labelledby / title / child aria-label, causing icon-link FPs).
        if _accessible_name(tag):
            continue
        absolute = urljoin(base_href or page_url, href) if (base_href or page_url) else href
        found.append({
            "href": absolute,
            "aria_label": None,      # anchors with any accessible name are excluded above
            "has_children": len(tag.find_all()) > 0,
        })
    return found


# ── E6: stacked overlay links ────────────────────────────────────────────────
# `LINK_EMPTY_ANCHOR` correctly excludes any anchor with an accessible name from
# ANY source, so it stays silent on the pattern a third-party audit of
# livingsystems.ca actually flagged: an Elementor card emitting a full-card
# overlay <a>, a title <a> and an image <a>, all to the same destination. Each
# has a name; a screen-reader user hears the destination three times and a
# crawler sees three links where the editor intended one.
# Spec: docs/pending/2026-08-29_E6-stacked-duplicate-links.md
_STACKED_CFG_KEYS = (
    "card_container_classes", "card_container_tags", "min_group_size",
    "non_card_classes", "max_card_links", "max_card_text_fraction",
    "min_page_text_for_fraction",
)

# S1 — tags that are NEVER a card, whatever classes they carry. The page's own
# content region is not a bounded, repeating unit.
_NEVER_CARD_TAGS = frozenset({"main", "body", "html"})

# Separators a builder puts between a base class and its modifier
# ("entry-card", "elementor-post__card"). Used for token-boundary matching.
_CLASS_BOUNDARIES = ("-", "_")


def _link_patterns_cfg() -> dict:
    from api.config import load_config

    return load_config("link_patterns", required_keys=_STACKED_CFG_KEYS)


def _class_matches_pattern(cls: str, pattern: str) -> bool:
    """Token-boundary prefix match — NOT a bare substring test.

    Purpose: `entry` must match `entry-card` and `entry__wrap` but never
             WordPress's `hentry`, which `post_class()` puts on the wrapper of
             essentially every WordPress page ever rendered.
    Spec:    docs/pending/2026-09-01_stacked-links-container-overmatch.md#S2
    Tests:   tests/test_stacked_links.py, tests/test_stacked_links_config.py

    A bare ``pattern in cls`` made ``<main class="… hentry">`` qualify as a
    card, so every anchor on the page landed in one bucket and E6 degenerated
    into "any URL linked twice anywhere on the page" — the precise failure the
    container requirement exists to prevent. 90% of the check's output on
    livingsystems.ca was that failure.
    """
    if cls == pattern:
        return True
    if not cls.startswith(pattern):
        return False
    return cls[len(pattern)] in _CLASS_BOUNDARIES


def _navigational_links(tag) -> list:
    """Anchors inside *tag* that actually navigate somewhere.

    Same exclusions as the grouping pass, so the link-budget guard counts the
    same population the check would group.
    """
    out = []
    for a in tag.find_all("a", href=True):
        href = (a.get("href") or "").strip()
        if href and not href.startswith(("#", "javascript:", "mailto:", "tel:", "data:")):
            out.append(a)
    return out


def _looks_like_card(
    tag,
    card_classes: set[str],
    card_tags: set[str],
    non_card_classes: set[str] = frozenset(),
    *,
    article_count: int = 0,
) -> bool:
    """Does *tag* look like a card BY NAME — tag, class, denylist only?

    Split out from `_is_card_container` so the candidate count can be taken
    without recursing: the structural size guards need to know how many
    candidates the page holds, and asking that question cannot itself depend on
    the answer.
    """
    name = getattr(tag, "name", None)
    if not name:
        return False

    # S1: never the page's main content region.
    if name in _NEVER_CARD_TAGS:
        return False
    if (tag.get("role") or "").strip().casefold() == "main":
        return False

    classes = tag.get("class") or []
    if isinstance(classes, str):
        classes = classes.split()
    folded = [c.casefold() for c in classes]

    # Page-level wrappers and card INNER elements that survive token-boundary
    # matching — "entry-content" legitimately starts with "entry-", and
    # "wp-block-post-title" with "wp-block-post". Left unlisted, the walk halts
    # at a card's own title block: a default WordPress block theme reported
    # ZERO stacked links, and the Elementor Posts widget reported each defect
    # twice with two different counts.
    if any(_class_matches_pattern(c, p) for c in folded for p in non_card_classes):
        return False

    if name in card_tags:
        # S3: <article> is a card on a LISTING; on a single-post template it
        # wraps the whole post. Two or more articles means a listing.
        return article_count >= 2 if name == "article" else True
    return any(_class_matches_pattern(c, p) for c in folded for p in card_classes)


def _is_card_container(
    tag,
    card_classes: set[str],
    card_tags: set[str],
    non_card_classes: set[str] = frozenset(),
    *,
    page_text_len: int = 0,
    article_count: int = 0,
    card_candidate_count: int = 0,
    max_card_links: int = 15,
    max_card_text_fraction: float = 0.5,
    min_page_text_for_fraction: int = 500,
) -> bool:
    """Is *tag* a card — a bounded, repeating unit — rather than the page?

    Spec:  docs/pending/2026-09-01_stacked-links-container-overmatch.md#S1
    Tests: tests/test_stacked_links.py

    Class patterns are editorial strings and the next theme will always defeat
    them, so the structural guards (S1) come first and do the load-bearing
    work; the class/tag patterns only decide which of the survivors is a card.
    """
    if not _looks_like_card(tag, card_classes, card_tags, non_card_classes,
                            article_count=article_count):
        return False

    # ── S1 (cont.): a card is bounded ────────────────────────────────────
    # Run only on candidates, so the walk stays cheap on ordinary markup.
    if len(_navigational_links(tag)) > max_card_links:
        return False
    # The text-share guard needs a page to be a share OF, and it only means
    # anything when this container is the page's ONLY card candidate.
    #
    # Two ways it misfires otherwise, both measured:
    #  - below `min_page_text_for_fraction` there is no surrounding page for a
    #    card to be half of, and a one-card stub is legitimately most of its own
    #    text;
    #  - on a two-item listing where one card carries a long description and the
    #    other a short one, the long card can hold >50% of the page's text and be
    #    silently dropped while its identical sibling is reported. A page holding
    #    SEVERAL card candidates is a listing, and none of them is the page —
    #    the same reasoning as the 2+ `<article>` rule above.
    only_candidate = card_candidate_count <= 1
    if only_candidate and page_text_len >= min_page_text_for_fraction:
        own_text = len(tag.get_text(" ", strip=True))
        if own_text >= max_card_text_fraction * page_text_len:
            return False
    return True


def _find_stacked_links(soup: BeautifulSoup, page_url: str = "",
                        base_href: str = "") -> list[dict]:
    """Groups of 2+ ``<a>`` resolving to the same href inside ONE card container.

    Purpose: catch stacked overlay links, which `LINK_EMPTY_ANCHOR` cannot see
             because every anchor in them has an accessible name.
    Spec:    docs/pending/2026-08-29_E6-stacked-duplicate-links.md#E6.1
    Tests:   tests/test_stacked_links.py

    The container requirement is load-bearing, not decoration: a header logo
    link plus a "Home" text link both point at "/" on essentially every site on
    the web. Without it this check would flag all of them.
    """
    try:
        cfg = _link_patterns_cfg()
    except Exception:  # noqa: BLE001 — a bad config must not kill a parse
        # P2: silence here would disable E6 site-wide and be indistinguishable
        # from "no stacked links found". Matches the sibling handler in
        # cross_page._check_entity_values.
        logger.warning("link_patterns_config_unavailable", exc_info=True)
        return []

    card_classes = {c.casefold() for c in cfg["card_container_classes"]}
    card_tags = {t.casefold() for t in cfg["card_container_tags"]}
    non_card_classes = {c.casefold() for c in cfg["non_card_classes"]}
    min_size = int(cfg["min_group_size"])
    max_card_links = int(cfg["max_card_links"])
    max_card_text_fraction = float(cfg["max_card_text_fraction"])
    min_page_text_for_fraction = int(cfg["min_page_text_for_fraction"])

    # Page context for the structural guards (S1/S3). Computed once: a card is
    # judged relative to the page it sits in, not in isolation.
    body = soup.body or soup
    page_text_len = len(body.get_text(" ", strip=True))
    article_count = len(soup.find_all("article"))
    # How many containers on this page look like a card by name. Several means
    # a listing, and no single one of them is "the page" — so the text-share
    # guard stands down (a long card beside a short one can hold >50% of a
    # two-item listing's text and is still a card).
    card_candidate_count = sum(
        1 for el in body.find_all(True)
        if _looks_like_card(el, card_classes, card_tags, non_card_classes,
                            article_count=article_count)
    )

    # P8.2 — which of several nested cards reports a group used to be decided by
    # `break` in a per-anchor upward walk: the innermost card ancestor won,
    # because `.parents` walks outward. Nothing stated that as a rule, and its
    # failure mode was silence. Measured: two anchors to one href split across
    # two `entry-card` divs inside one `card` reported NOTHING — each anchor's
    # walk halted at its own inner card, neither held a group, and the finding
    # disappeared. parser.py already recorded the symptom (a default WordPress
    # block theme reporting zero, Elementor reporting each defect twice) and
    # defended it with `non_card_classes`, an editorial list this module's own
    # docstring says the next theme will defeat.
    #
    # The rule now matches what is being detected — "2+ anchors to one href
    # inside one card" — so the container is the innermost card that ACTUALLY
    # CONTAINS such a group, not the innermost card full stop. Containers are
    # visited deepest-first and an ancestor is skipped for an href a descendant
    # already reported, which also removes the double-report by rule rather than
    # by list.
    containers = [
        el for el in body.find_all(True)
        if _is_card_container(
            el, card_classes, card_tags, non_card_classes,
            page_text_len=page_text_len,
            article_count=article_count,
            card_candidate_count=card_candidate_count,
            max_card_links=max_card_links,
            max_card_text_fraction=max_card_text_fraction,
            min_page_text_for_fraction=min_page_text_for_fraction,
        )
    ]
    containers.sort(key=lambda el: len(list(el.parents)), reverse=True)

    groups: list[dict] = []
    claimed: dict[str, list] = {}     # href -> containers that already reported it

    for container in containers:
        by_href: dict[str, list] = {}
        for a in container.find_all("a", href=True):
            href = (a.get("href") or "").strip()
            if not href or href.startswith(("#", "javascript:", "mailto:", "tel:", "data:")):
                continue
            absolute = urljoin(base_href or page_url, href) if (base_href or page_url) else href
            by_href.setdefault(absolute, []).append(a)

        classes = container.get("class") or []
        if isinstance(classes, str):
            classes = classes.split()
        for href, anchors in by_href.items():
            if len(anchors) < min_size:
                continue
            # Deepest-first, so anything already claiming this href is inside
            # this container: it is the same finding, seen from further out.
            if any(container in c.parents for c in claimed.get(href, ())):
                continue
            claimed.setdefault(href, []).append(container)
            groups.append({
                "href": href,
                "count": len(anchors),
                "accessible_names": [
                    (_accessible_name(a) or "(no accessible name)") for a in anchors
                ],
                "container_tag": container.name,
                "container_class": " ".join(classes)[:120],
            })
    return groups


def _extract_lang(soup: BeautifulSoup) -> str | None:
    """Return the value of the <html lang="..."> attribute, or None if absent or empty."""
    html_tag = soup.find("html")
    if not html_tag:
        return None
    lang = html_tag.get("lang", "")
    return lang.strip() if lang.strip() else None


def _has_json_ld_script(soup: BeautifulSoup) -> bool:
    """Return True if the page contains a <script type="application/ld+json"> tag."""
    return soup.find("script", type="application/ld+json") is not None


def _extract_pdf_metadata(content: bytes) -> dict | None:
    """Extract Title and Subject from PDF binary content using pypdf."""
    try:
        import io
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(content))
        metadata = reader.metadata
        if not metadata:
            return None
        return {
            "title": metadata.title.strip() if metadata.title else None,
            "subject": metadata.subject.strip() if metadata.subject else None,
        }
    except Exception:
        return None


def _find_internal_nofollow(soup: BeautifulSoup, page_url: str, base_url: str,
                            base_href: str = "") -> list[dict]:
    """Internal links carrying rel="nofollow", WITH the href (see `_find_unsafe_cross_origin`)."""
    found: list[dict] = []
    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:", "data:")):
            continue
        try:
            absolute = urljoin(base_href or page_url, href)
        except Exception:
            continue
        if not is_same_domain(absolute, base_url):
            continue  # only flag internal links
        rel_val = tag.get("rel", [])
        if isinstance(rel_val, str):
            rel_val = rel_val.split()
        if "nofollow" in [r.lower() for r in rel_val]:
            found.append({
                "href": absolute,
                "text": (tag.get_text(strip=True) or "")[:80],
            })
    return found


def _count_internal_nofollow(soup: BeautifulSoup, page_url: str, base_url: str,
                             base_href: str = "") -> int:
    """Count internal links that carry rel="nofollow"."""
    return len(_find_internal_nofollow(soup, page_url, base_url, base_href))


# ---------------------------------------------------------------------------
# v1.9 Image Intelligence - Enhanced Image Extraction
# ---------------------------------------------------------------------------


def _extract_image_data(soup: BeautifulSoup, page_url: str,
                        base_href: str = "") -> list[dict]:
    """Extract comprehensive image data from page for ImageInfo creation.

    Returns a list of dicts with all HTML-level metadata for each image.
    The engine will merge this with fetched data (dimensions, size, etc.).
    """
    images = []
    for tag in soup.find_all("img"):
        # E1.2: lazy-load aware. `src` may be a data: placeholder with the real
        # URL in data-src/data-srcset — see _resolve_img_src.
        absolute_url = _resolve_img_src(tag, page_url, base_href)
        if not absolute_url:
            continue

        # Extract filename from URL path
        filename = _extract_filename_from_url(absolute_url)

        raw_src = (tag.get("src") or "").strip()
        # A data: placeholder in `src` IS a lazy-load marker, as is loading="lazy".
        is_lazy = (
            tag.get("loading", "").lower() == "lazy"
            or raw_src.startswith("data:")
            or any((tag.get(a) or "").strip() for a in _LAZY_SRC_ATTRS)
        )

        img_data = {
            "url": absolute_url,
            "page_url": page_url,
            "alt": tag.get("alt"),  # None if missing, "" if empty
            "title": tag.get("title"),
            "filename": filename,
            "declared_width": _parse_dimension(tag.get("width")),
            "declared_height": _parse_dimension(tag.get("height")),
            "is_lazy_loaded": is_lazy,
            "has_srcset": _img_has_srcset(tag),
            "srcset_candidates": _img_srcset_candidates(tag, page_url, base_href),
            "is_decorative": _detect_decorative(tag),
            "surrounding_text": _extract_surrounding_text(tag, limit=300),
        }
        images.append(img_data)

    return images


def _detect_decorative(tag) -> bool:
    """Detect if image is decorative based on HTML attributes.

    An image is considered decorative if:
    - role="presentation"
    - aria-hidden="true"
    - alt="" (intentionally empty, not missing)
    - dimensions < 32px (likely spacer/icon)
    """
    # Explicit decorative markers
    if tag.get("role") == "presentation":
        return True
    if tag.get("aria-hidden") == "true":
        return True

    # Empty alt (intentionally decorative) — but NOT missing alt (None), and
    # NOT whitespace-only. `alt=" "` is a non-empty string: it is neither an
    # accessible name nor the empty-string decorative signal, so treating it as
    # decorative would silently excuse it. Found by the V5 agreement test, which
    # showed this path and the page path disagreeing about `alt=" "` in the
    # opposite direction to the alt="" defect.
    # Tests: tests/test_checker_agreement.py::TestAltPredicateAgreement
    alt = tag.get("alt")
    if isinstance(alt, str) and alt == "":
        return True

    # Tiny images (icons/spacers)
    try:
        w = int(tag.get("width", 999))
        h = int(tag.get("height", 999))
        if w < 32 and h < 32:
            return True
    except (ValueError, TypeError):
        pass

    return False


def _parse_srcset(srcset: str, page_url: str = "", base_href: str = "") -> list[str]:
    """Parse srcset attribute into list of absolute URLs.

    srcset format: "image1.jpg 1x, image2.jpg 2x" or "small.jpg 300w, large.jpg 800w"
    """
    if not srcset:
        return []

    candidates = []
    for part in srcset.split(","):
        part = part.strip()
        if not part:
            continue
        # First part before space is the URL
        url_part = part.split()[0] if part else ""
        if url_part:
            try:
                absolute = urljoin(base_href or page_url, url_part) if (base_href or page_url) else url_part
                candidates.append(absolute)
            except Exception:
                pass
    return candidates


def _extract_surrounding_text(tag, limit: int = 300) -> str:
    """Extract text context around an image tag (±limit chars).

    Helps with semantic analysis of whether image relates to page content.
    Default limit increased to 300 for GEO analysis (v1.9geo).
    """
    texts = []

    # Previous siblings
    for sib in tag.previous_siblings:
        if hasattr(sib, "get_text"):
            text = sib.get_text(strip=True)
            if text:
                texts.insert(0, text)
        elif isinstance(sib, str) and sib.strip():
            texts.insert(0, sib.strip())
        if sum(len(t) for t in texts) > limit:
            break

    # Next siblings
    for sib in tag.next_siblings:
        if hasattr(sib, "get_text"):
            text = sib.get_text(strip=True)
            if text:
                texts.append(text)
        elif isinstance(sib, str) and sib.strip():
            texts.append(sib.strip())
        if sum(len(t) for t in texts) > limit * 2:
            break

    result = " ".join(texts)
    # Trim to limit * 2 (before + after)
    return result[: limit * 2] if len(result) > limit * 2 else result


def _parse_dimension(value) -> int | None:
    """Parse an HTML width/height attribute value to int.

    Handles: "100", "100px", 100 (int)
    Returns None for invalid/missing values.
    """
    if value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        # Remove 'px' suffix if present
        clean = value.strip().lower().replace("px", "").strip()
        try:
            return int(clean)
        except ValueError:
            return None
    return None


def _extract_filename_from_url(url: str) -> str:
    """Extract filename from URL path.

    e.g. "https://example.com/images/photo.jpg?v=1" -> "photo.jpg"
    """
    try:
        parsed = urlparse(url)
        path = parsed.path
        if path:
            # Get the last segment of the path
            filename = path.rstrip("/").rsplit("/", 1)[-1]
            return filename
    except Exception:
        pass
    return ""


# ---------------------------------------------------------------------------
# v2.1 GEO Analyzer helpers
# ---------------------------------------------------------------------------

import re as _re

_SPA_SHELL_IDS = {"root", "app", "__next", "__nuxt", "react-root", "vue-app"}
_SPA_SHELL_TAGS = {"app-root", "ng-view", "ion-app"}


def _detect_spa_shell(soup: BeautifulSoup) -> bool:
    """Return True if the page looks like a JS app-shell with minimal raw text."""
    for id_val in _SPA_SHELL_IDS:
        tag = soup.find(id=id_val)
        if tag:
            inner = tag.get_text(strip=True)
            if len(inner) < 50:
                return True
    for tag_name in _SPA_SHELL_TAGS:
        if soup.find(tag_name):
            return True
    return False


# ---------------------------------------------------------------------------
# Agent-readiness Phase 1 helpers (WP2–WP5)
# ---------------------------------------------------------------------------

import re as _re_ar  # local alias; module also imports re as _re lower down

# Navigation container classes that imply a menu region even without <nav>.
_NAV_CLASS_RE = _re_ar.compile(r"\b(nav|navbar|navigation|menu|main-menu|primary-menu)\b", _re_ar.I)
# Interactive ARIA roles that make an element a recognised control.
_INTERACTIVE_ROLES = frozenset({
    "button", "link", "menuitem", "tab", "checkbox", "radio", "switch", "option",
})
# Button-ish class names on a div/span suggesting it is used as a control.
_BUTTON_CLASS_RE = _re_ar.compile(r"\b(btn|button|cta)\b", _re_ar.I)
# Bootstrap / framework toggle attributes that mark an in-page control (not nav).
_TOGGLE_ATTRS = ("data-toggle", "data-bs-toggle", "data-target", "data-bs-target", "aria-controls")
# Call-to-action words that mark a link as navigational (for placeholder check).
_CTA_TEXT_RE = _re_ar.compile(
    r"\b(donate|contact|sign\s?up|sign\s?in|log\s?in|register|subscribe|apply|"
    r"get\s?started|learn\s?more|read\s?more|buy|shop|book|join|enroll|enrol|"
    r"download|request|schedule|volunteer|give|support)\b",
    _re_ar.I,
)
# Placeholder / example destination hosts that are almost always template leftovers.
_PLACEHOLDER_HOSTS = frozenset({
    "example.com", "www.example.com", "example.org", "www.example.org",
    "example.net", "www.example.net", "example.edu", "localhost",
    "127.0.0.1", "yourdomain.com", "www.yourdomain.com", "domain.com",
})
# Bare search-engine homepages used as filler (flagged only with empty path).
_STRAY_HOSTS = frozenset({"google.com", "www.google.com"})

# AF12: quantifiers are BOUNDED to RFC 5321 limits (local part <= 64, domain
# <= 255). The unbounded `+` retried from every starting position on text
# with no "@", which is quadratic: a single 120 KB unbroken token took 16s
# and 400 KB took over 40s inside _has_contact_info_in_text, stalling the
# crawl on any page carrying a long minified or base64 blob in body text.
# Realistic prose of the same byte size parses in 0.1s — the cost is the
# backtracking, not the size.
# Tests: tests/test_regex_performance.py
_EMAIL_RE = _re_ar.compile(r"[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,255}\.[A-Za-z]{2,24}")
# Loose phone matcher: 7+ digits with common separators (avoids matching years).
_PHONE_RE = _re_ar.compile(r"(?:\+?\d[\s().-]?){7,}\d")


def _has_landmark(soup: BeautifulSoup, tag_name: str, role: str) -> bool:
    """Return True if a *tag_name* element or role=*role* landmark is present."""
    if soup.find(tag_name):
        return True
    if soup.find(attrs={"role": lambda r: r and r.strip().lower() == role}):
        return True
    return False


def _anchor_has_usable_link(region) -> bool:
    """Return True if *region* contains at least one anchor with a usable href.

    A usable href is any non-empty href that is not a bare ``#`` and not a
    ``javascript:`` pseudo-URL. In-page fragment anchors (``#section``),
    relative paths, mailto/tel, and absolute URLs all count as real links
    present in the raw HTML.
    """
    for a in region.find_all("a", href=True):
        h = (a.get("href") or "").strip()
        if not h or h == "#" or h.lower().startswith("javascript:"):
            continue
        return True
    return False


def _detect_js_dependent_navigation(soup: BeautifulSoup) -> bool:
    """Return True if navigation regions exist but contain no usable links.

    Conservative WP2 proxy for "the menu is built by JavaScript and is absent
    from the server HTML". Fires only when a recognisable navigation region
    (``<nav>``, ``role="navigation"``, or a menu-classed container) is present
    AND none of those regions contain a single usable anchor. A nav full of
    real links (or even in-page ``#section`` anchors) never fires.
    """
    regions = list(soup.find_all("nav"))
    regions += [r for r in soup.find_all(attrs={"role": lambda v: v and v.strip().lower() == "navigation"})
                if r not in regions]
    regions += [r for r in soup.find_all(class_=_NAV_CLASS_RE) if r not in regions]
    if not regions:
        return False
    # If ANY navigation region has a usable link, the nav is in the raw HTML.
    if any(_anchor_has_usable_link(r) for r in regions):
        return False
    return True


def _accessible_name(tag) -> str:
    """Return a best-effort accessible name for *tag* (empty string if none)."""
    for attr in ("aria-label", "title"):
        v = (tag.get(attr) or "").strip()
        if v:
            return v
    if (tag.get("aria-labelledby") or "").strip():
        return "labelledby"
    text = tag.get_text(strip=True)
    if text:
        return text
    # <img alt> inside the control provides a name (icon buttons/links)
    img = tag.find("img")
    if img and (img.get("alt") or "").strip():
        return img["alt"].strip()
    # aria-label on a child (icon span)
    child_labelled = tag.find(attrs={"aria-label": True})
    if child_labelled and (child_labelled.get("aria-label") or "").strip():
        return child_labelled["aria-label"].strip()
    return ""


def _find_non_semantic_buttons(soup: BeautifulSoup, limit: int = 10) -> list[dict]:
    """Find <div>/<span> used as clickable controls without an interactive role.

    Conservative: an element qualifies only when it carries a strong
    interactivity signal — an inline ``onclick`` handler, or a button-ish class
    combined with a ``tabindex`` — AND it lacks an interactive ARIA ``role``.
    A ``<div role="button">`` (with or without a name) never fires here.
    """
    found: list[dict] = []
    for tag in soup.find_all(["div", "span"]):
        role = (tag.get("role") or "").strip().lower()
        if role in _INTERACTIVE_ROLES:
            continue  # author gave it a proper role — not a "fake" button
        has_onclick = tag.has_attr("onclick")
        classes = " ".join(tag.get("class", []) or [])
        looks_button = bool(_BUTTON_CLASS_RE.search(classes))
        has_tabindex = tag.has_attr("tabindex")
        is_clickable = has_onclick or (looks_button and has_tabindex)
        if not is_clickable:
            continue
        found.append({
            "tag": tag.name,
            "class": classes[:80],
            "text": tag.get_text(strip=True)[:60],
            "has_name": bool(_accessible_name(tag)),
        })
        if len(found) >= limit:
            break
    return found


_NAMELESS_INPUT_TYPES = frozenset({"text", "email", "tel", "url", "search",
                                   "password", "number", "date"})


def _find_unnamed_interactive(soup: BeautifulSoup, limit: int = 10) -> list[dict]:
    """Find real interactive controls (<button>, form fields) with no accessible name.

    Links are intentionally excluded — empty-anchor links are already covered
    by LINK_EMPTY_ANCHOR. This focuses on buttons and text-like form fields.
    """
    found: list[dict] = []

    for btn in soup.find_all("button"):
        if _accessible_name(btn):
            continue
        # A <button type="submit"> with a value attribute is named by its value.
        if (btn.get("value") or "").strip():
            continue
        found.append({"tag": "button", "class": " ".join(btn.get("class", []) or [])[:80]})
        if len(found) >= limit:
            return found

    for field_tag in soup.find_all(["input", "select", "textarea"]):
        if field_tag.name == "input":
            itype = (field_tag.get("type") or "text").strip().lower()
            if itype not in _NAMELESS_INPUT_TYPES:
                continue  # hidden/submit/checkbox/radio/file handled elsewhere
        # Named by aria-label / title / placeholder?
        if (field_tag.get("aria-label") or "").strip() or \
           (field_tag.get("title") or "").strip() or \
           (field_tag.get("placeholder") or "").strip() or \
           (field_tag.get("aria-labelledby") or "").strip():
            continue
        # Named by an associated <label for="id"> or a wrapping <label>?
        fid = (field_tag.get("id") or "").strip()
        if fid and soup.find("label", attrs={"for": fid}):
            continue
        if field_tag.find_parent("label"):
            continue
        found.append({"tag": field_tag.name, "name": (field_tag.get("name") or "")[:40]})
        if len(found) >= limit:
            break
    return found


def _find_placeholder_links(soup: BeautifulSoup, page_url: str, base_url: str,
                            limit: int = 10, base_href: str = "") -> list[dict]:
    """Find navigational CTAs that go nowhere, or links to placeholder domains.

    Returns dicts with ``kind`` of ``"placeholder"`` (href is ``#`` /
    ``javascript:void(0)``) or ``"wrong_domain"`` (href points at
    example.com / localhost / a bare search-engine homepage). In-page anchors,
    mailto/tel, JS toggles (accordion/tab), and legitimate references are not
    flagged.
    """
    found: list[dict] = []
    for a in soup.find_all("a", href=True):
        if len(found) >= limit:
            break
        href = (a.get("href") or "").strip()
        if not href:
            continue
        text = a.get_text(strip=True)
        classes = " ".join(a.get("class", []) or [])
        href_low = href.lower()

        # ── Placeholder (dead) CTA ──────────────────────────────────────────
        is_dead = href == "#" or href_low.startswith("javascript:void") or \
            href_low in ("javascript:;", "javascript:")
        if is_dead:
            # Skip genuine in-page controls (accordions, tabs, dropdowns).
            role = (a.get("role") or "").strip().lower()
            is_toggle = (
                role in ("button", "tab", "menuitem")
                or a.has_attr("aria-expanded")
                or any(a.has_attr(attr) for attr in _TOGGLE_ATTRS)
            )
            if is_toggle:
                continue
            # Only flag if it reads as a navigational CTA (button class or CTA text).
            looks_cta = bool(_BUTTON_CLASS_RE.search(classes)) or bool(_CTA_TEXT_RE.search(text or ""))
            if looks_cta:
                found.append({"href": href, "text": (text or "")[:60], "kind": "placeholder"})
            continue

        # ── Wrong / placeholder destination domain ──────────────────────────
        if href_low.startswith(("mailto:", "tel:", "#")):
            continue
        try:
            absolute = urljoin(base_href or page_url, href)
            host = (urlparse(absolute).hostname or "").lower()
            path = urlparse(absolute).path or ""
        except Exception:
            continue
        if not host:
            continue
        if host in _PLACEHOLDER_HOSTS:
            found.append({"href": href, "text": (text or "")[:60], "kind": "wrong_domain"})
        elif host in _STRAY_HOSTS and path in ("", "/"):
            # Bare google.com homepage used as filler — but never the target site.
            if not is_same_domain(absolute, base_url):
                found.append({"href": href, "text": (text or "")[:60], "kind": "wrong_domain"})
    return found


def _has_contact_info_in_text(soup: BeautifulSoup) -> bool:
    """Return True if the page exposes machine-readable contact info (homepage).

    Looks for a ``mailto:``/``tel:`` link, an email address in visible text, or
    a phone-number pattern in visible text. Used as a conservative proxy for
    "contact details are present as real HTML text" rather than image/JS-only.
    """
    if soup.find("a", href=lambda h: h and h.lower().startswith(("mailto:", "tel:"))):
        return True
    body = soup.find("body") or soup
    text = body.get_text(separator=" ", strip=True)
    if _EMAIL_RE.search(text):
        return True
    if _PHONE_RE.search(text):
        return True
    return False


_AUTHOR_CLASSES = _re.compile(
    r"\b(author|byline|contributor|writer|posted-by|entry-author)\b", _re.I
)


def _detect_author(soup: BeautifulSoup) -> bool:
    """Return True if an author signal is present."""
    # rel=author link
    if soup.find("a", rel=lambda r: r and "author" in r):
        return True
    # itemprop=author
    if soup.find(attrs={"itemprop": "author"}):
        return True
    # JSON-LD author field
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
            if isinstance(data, dict) and "author" in data:
                return True
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and "author" in item:
                        return True
        except Exception:
            pass
    # meta name=author
    if soup.find("meta", attrs={"name": "author"}):
        return True
    # class-based byline
    for tag in soup.find_all(True, class_=True):
        classes = " ".join(tag.get("class", []))
        if _AUTHOR_CLASSES.search(classes):
            return True
    return False


def _jsonld_field(soup: BeautifulSoup, key: str) -> str | None:
    """First value of `key` across every JSON-LD block on the page.

    Reuses `_extract_schema_blocks`, which already flattens Yoast-style
    ``@graph`` arrays. The two date extractors used to walk the raw JSON-LD
    themselves and inspected only TOP-LEVEL dicts — so on a stock Yoast payload
    (every node inside ``@graph``) both returned None while `schema_types`
    correctly reported `['Article']`, because the flattening existed in this
    same file and they did not use it. One rule, two implementations, one of
    them wrong (P13).
    """
    for block in _extract_schema_blocks(soup) or []:
        if key in block and block[key]:
            return str(block[key])
    return None


def _extract_date_published(soup: BeautifulSoup) -> str | None:
    """Extract datePublished from JSON-LD or <meta> tags."""
    value = _jsonld_field(soup, "datePublished")
    if value:
        return value
    for attr in ("article:published_time", "og:article:published_time",
                 "datePublished", "date"):
        tag = soup.find("meta", attrs={"property": attr}) or \
              soup.find("meta", attrs={"name": attr})
        if tag and tag.get("content"):
            return tag["content"]
    return None


def _extract_date_modified(soup: BeautifulSoup) -> str | None:
    """Extract dateModified from JSON-LD or <meta> tags."""
    value = _jsonld_field(soup, "dateModified")
    if value:
        return value
    for attr in ("article:modified_time", "og:article:modified_time",
                 "dateModified", "last-modified"):
        tag = soup.find("meta", attrs={"property": attr}) or \
              soup.find("meta", attrs={"name": attr})
        if tag and tag.get("content"):
            return tag["content"]
    return None


def _count_code_blocks(soup: BeautifulSoup) -> int:
    """Count <pre> and top-level <code> elements (not nested inside <pre>)."""
    pres = soup.find_all("pre")
    codes = [c for c in soup.find_all("code") if not c.find_parent("pre")]
    return len(pres) + len(codes)


def _count_structured_elements(soup: BeautifulSoup) -> int:
    """Count <ul>, <ol>, <table>, <dl>, <pre>, <code> elements."""
    total = 0
    for tag in ("ul", "ol", "table", "dl", "pre"):
        total += len(soup.find_all(tag))
    codes = [c for c in soup.find_all("code") if not c.find_parent("pre")]
    total += len(codes)
    return total


# FAQ detection (2026-07-04): accordion/disclosure-aware Q&A extraction.
# A "question" is a title whose text ends with "?" — this keeps the extractor
# FAQ-specific, so a feature/spec accordion (statement titles) is ignored and
# cannot trip FAQ_SCHEMA_MISSING. ``answer_char_count`` measures answer text
# present in the RAW HTML: 0/near-0 means the answer is injected by JS on click
# and is invisible to non-rendering AI crawlers (FAQ_ANSWERS_NOT_IN_HTML).
_FAQ_MIN_QUESTION_LEN = 6  # ignore a bare "?" or single glyph


def _text_excluding(el, exclude=None) -> str:
    """Visible text of *el*, skipping <script>/<style> and any text inside the
    optional *exclude* subtree. Non-mutating — never alters the shared soup."""
    parts = []
    for t in el.find_all(string=True):
        parent = t.parent
        if parent is not None and parent.name in ("script", "style"):
            continue
        if exclude is not None and exclude in t.parents:
            continue
        s = t.strip()
        if s:
            parts.append(s)
    return " ".join(parts)


def _looks_like_faq_question(text: str) -> bool:
    text = (text or "").strip()
    return len(text) >= _FAQ_MIN_QUESTION_LEN and text.endswith("?")


def _extract_faq_blocks(soup: BeautifulSoup) -> list[dict]:
    """Extract FAQ Q&A candidate pairs from disclosure/accordion widgets and
    question headings.

    Returns ``[{"question": str, "answer_char_count": int, "container": str}, …]``
    deduped by normalized question text (Elementor emits mobile + desktop copies).
    Only titles ending in "?" count as questions.
    """
    blocks: list[dict] = []
    seen: set[str] = set()

    def _add(question: str, answer_text: str, container: str) -> None:
        q = " ".join((question or "").split())
        if not _looks_like_faq_question(q):
            return
        key = q.lower()
        if key in seen:
            return
        seen.add(key)
        ans = (answer_text or "").strip()
        blocks.append({
            "question": q,
            "answer": ans,                 # text present in RAW HTML (for schema generation)
            "answer_char_count": len(ans),  # visibility signal for FAQ_ANSWERS_NOT_IN_HTML
            "container": container,
        })

    # (a) native <details>/<summary> and Elementor nested accordion (also <details>)
    for d in soup.find_all("details"):
        summ = d.find("summary")
        title_el = summ or d.select_one(
            ".e-n-accordion-item-title-text, .e-n-accordion-item-title")
        if title_el is None:
            continue
        _add(_text_excluding(title_el), _text_excluding(d, exclude=title_el),
             "details" if summ is not None else "accordion")

    # (b) Elementor nested-accordion items that are NOT <details> (older markup)
    for item in soup.select(".e-n-accordion-item"):
        if getattr(item, "name", None) == "details":
            continue  # already handled in (a)
        title_el = item.select_one(
            ".e-n-accordion-item-title-text, .e-n-accordion-item-title")
        if title_el is None:
            continue
        _add(_text_excluding(title_el), _text_excluding(item, exclude=title_el), "accordion")

    # (c) legacy Elementor toggle / tab widgets
    for title_el in soup.select(".elementor-toggle-title, .elementor-tab-title"):
        content = None
        aria = title_el.get("aria-controls")
        if aria:
            content = soup.find(id=aria)
        if content is None:
            content = title_el.find_next(class_=re.compile(r"elementor-(toggle|tab)-content"))
        ans = _text_excluding(content) if content is not None else ""
        _add(_text_excluding(title_el), ans, "toggle")

    # (d) heading-based questions: <h?>…?</h?> with following siblings as answer
    for h in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        q = _text_excluding(h)
        if not _looks_like_faq_question(q):
            continue
        parts = []
        for sib in h.find_next_siblings():
            if getattr(sib, "name", None) in ("h1", "h2", "h3", "h4", "h5", "h6"):
                break
            parts.append(_text_excluding(sib))
        _add(q, " ".join(p for p in parts if p).strip(), "heading")

    return blocks


def _extract_first_n_words(soup: BeautifulSoup, n: int,
                           *, content_root=None) -> str | None:
    """The first *n* words of this page's content.

    Item 3 / §5.1: this used to ``decompose()`` chrome out of the LIVE soup,
    and `parse_page` calls it partway through a single ``ParsedPage(...)``
    expression whose keyword arguments evaluate left to right. Everything
    after it — ``faq_blocks``, ``blockquote_count``, ``query_coverage_weak`` —
    then read a document with no header, nav, footer or aside, while
    ``h1_tags`` and ``headings_outline``, evaluated earlier, read the real
    one. That asymmetry was the signature of the bug.
    """
    words = _content_words(
        content_root if content_root is not None else _content_root(soup))
    if not words:
        return None
    return " ".join(words[:n])


# ---------------------------------------------------------------------------
# Tier 1 GEO heuristic helpers (spec §4.3–4.6)
# ---------------------------------------------------------------------------

import re as _re

_VAGUE_OPENER_RE = _re.compile(
    r"^(This|The|It|That|These|Those)\s+"
    r"(method|approach|system|technique|process|way|solution|tool|"
    r"feature|strategy|framework|concept|model|type|option|above)\b",
    _re.I,
)
_VAGUE_PRONOUN_RE = _re.compile(r"^(It|These|Those)\s+\w", _re.I)

_CROSS_REF_RE = _re.compile(
    r"\b(as mentioned above|as discussed earlier|as noted above|"
    r"as described above|as stated above|as covered above|as shown above|"
    r"the above|see above|refer to the previous)\b",
    _re.I,
)

_STOP_WORDS = frozenset({
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "into", "is", "are", "was", "were", "be",
    "been", "being", "have", "has", "had", "do", "does", "did", "will",
    "would", "could", "should", "may", "might", "not", "no", "if", "as",
    "so", "this", "that", "these", "those", "it", "its", "your", "our",
    "my", "their", "you", "we", "i", "he", "she", "they", "what", "how",
    "when", "where", "who", "which", "why",
})


def _count_vague_openers(soup: BeautifulSoup) -> int:
    """Count H2/H3 sections whose first paragraph opens with a vague reference."""
    count = 0
    for h in soup.find_all(["h2", "h3"]):
        for sib in h.next_siblings:
            name = getattr(sib, "name", None)
            if name in ("h2", "h3"):
                break
            if name in ("p", "div", "section"):
                text = sib.get_text(separator=" ", strip=True)
                if text and (_VAGUE_OPENER_RE.match(text) or _VAGUE_PRONOUN_RE.match(text)):
                    count += 1
                break
            raw = getattr(sib, "string", None)
            if raw and raw.strip():
                t = raw.strip()
                if _VAGUE_OPENER_RE.match(t) or _VAGUE_PRONOUN_RE.match(t):
                    count += 1
                break
    return count


def _count_cross_references(soup: BeautifulSoup, *, content_root=None) -> int:
    """Count backward-reference phrases in this page's content.

    Non-mutating since item 3 — see `_extract_first_n_words`.
    """
    root = content_root if content_root is not None else _content_root(soup)
    if root is None:
        return 0
    return len(_CROSS_REF_RE.findall(root.get_text(separator=" ")))


def _count_long_paragraphs(soup: BeautifulSoup, threshold: int = 150) -> int:
    """Count <p> elements whose word count exceeds threshold.

    Excludes paragraphs that live inside chrome elements (``<nav>``,
    ``<header>``, ``<footer>``, ``<aside>``, ``<script>``, ``<style>``).
    Without this exclusion, every site-wide footer with a long privacy
    blurb or nav with a long announcement would trigger PARA_TOO_LONG
    on every page — a high-volume false positive that drowns out real
    body-content readability issues. (M1.4 / Cycle W.)

    Uses a non-mutating ancestor check rather than ``soup.decompose()``
    because subsequent parser steps depend on chrome elements still
    being present in the soup (e.g. ``_extract_schema_blocks`` reads
    JSON-LD that legitimately lives in ``<head>`` / ``<footer>``).
    """
    # Match the same exclusion set used by `_count_visible_body_words`
    # and `_check_query_coverage_weak` so all three signals agree on
    # what "body content" means.
    _CHROME_TAGS = {"nav", "header", "footer", "aside", "script", "style"}
    count = 0
    for p in soup.find_all("p"):
        # Skip paragraphs whose ancestor chain contains a chrome element.
        # `find_parent` walks up the DOM until it hits a matching tag
        # or runs out of ancestors — no mutation.
        if p.find_parent(_CHROME_TAGS) is not None:
            continue
        if len(p.get_text(separator=" ", strip=True).split()) > threshold:
            count += 1
    return count


def _check_query_coverage_weak(soup: BeautifulSoup, *, content_root=None) -> bool:
    """True if H1 significant tokens are under-represented in intro or H2/H3 headings.

    Item 3 / §5.1: the H1 is read from the LIVE soup, so an H1 the theme puts
    in ``<header>`` is found here exactly as ``h1_tags`` already found it.
    Before this, `_extract_first_n_words` had decomposed ``<header>`` out of
    the shared soup three arguments earlier, ``soup.find("h1")`` returned None,
    and the check returned False — on the identical page, moving the H1 from
    ``<main>`` to ``<header>`` silently turned the finding off.

    The intro it is compared against is content only, so the two sides of the
    comparison come from the same definition rather than from whichever
    helper ran last.
    """
    h1 = soup.find("h1")
    if not h1:
        return False
    h1_text = h1.get_text(strip=True).lower()
    tokens = [
        w for w in _re.findall(r"[a-z]+", h1_text)
        if w not in _STOP_WORDS and len(w) >= 3
    ]
    if len(tokens) < 2:
        return False

    # The first 200 words of content, from the shared scope.
    words = _content_words(
        content_root if content_root is not None else _content_root(soup))
    intro = " ".join(words[:200]).lower()

    intro_hits = sum(1 for t in tokens if t in intro)
    if intro_hits / len(tokens) < 0.5:
        return True  # query terms absent from intro

    # Check if any H2/H3 heading covers ≥50% of tokens
    h2h3 = [h.get_text(strip=True).lower() for h in soup.find_all(["h2", "h3"])]
    if not h2h3:
        return False
    return not any(
        sum(1 for t in tokens if t in h) / len(tokens) >= 0.5
        for h in h2h3
    )
