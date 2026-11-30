"""
Tests for api/crawler/issue_checker.py

Covers all Phase 1 issue code generation, canonical scoping rules,
favicon per-homepage rule, and cross-page duplicate detection.
"""

import pytest
from api.crawler.parser import ParsedPage, ParsedLink
from api.crawler.fetcher import FetchResult
from api.crawler.issue_checker import (
    Issue,
    _CATALOGUE,
    check_asset,
    check_page,
    check_cross_page,
    check_url_structure,
    issue_for_status,
    issues_for_redirect,
    make_issue,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _page(
    url: str = "https://example.com/page",
    *,
    title: str | None = "A Good Page Title Here",
    meta_description: str | None = "A good meta description that is long enough to pass the minimum check easily.",
    og_title: str | None = "OG Title",
    og_description: str | None = "OG Description",
    canonical_url: str | None = None,
    h1_tags: list[str] | None = None,
    headings_outline: list[dict] | None = None,
    is_indexable: bool = True,
    robots_directive: str | None = None,
    links: list[ParsedLink] | None = None,
    has_favicon: bool | None = None,
    has_viewport_meta: bool = True,
    schema_types: list[str] | None = None,
    external_script_count: int = 0,
    external_stylesheet_count: int = 0,
    status_code: int = 200,
    response_size_bytes: int = 1000,
    # Extended fields
    word_count: int | None = None,
    crawl_depth: int | None = None,
    pagination_next: str | None = None,
    pagination_prev: str | None = None,
    amphtml_url: str | None = None,
    meta_refresh_url: str | None = None,
    mixed_content_count: int = 0,
    unsafe_cross_origin_count: int = 0,
    has_hsts: bool | None = None,
    # v1.5 new fields
    img_missing_alt_count: int = 0,
    img_missing_alt_srcs: list | None = None,
    image_urls: list | None = None,
    empty_anchor_count: int = 0,
    empty_anchor_hrefs: list | None = None,
    internal_nofollow_count: int = 0,
    # v1.6 new fields
    lang_attr: str | None = "en",
    redirect_url: str | None = None,
    # v1.7 AI-readiness fields
    text_to_html_ratio: float | None = None,
    code_breakdown: dict | None = None,
    # v1.9.2 new fields
    og_image: str | None = "https://example.com/image.jpg",
    twitter_card: str | None = "summary",
    last_modified: str | None = None,
) -> ParsedPage:
    return ParsedPage(
        url=url,
        final_url=url,
        status_code=status_code,
        redirect_url=redirect_url,
        response_size_bytes=response_size_bytes,
        title=title,
        meta_description=meta_description,
        og_title=og_title,
        og_description=og_description,
        og_image=og_image,
        twitter_card=twitter_card,
        canonical_url=canonical_url,
        h1_tags=h1_tags if h1_tags is not None else ["Good Page Title"],
        headings_outline=headings_outline if headings_outline is not None else [{"level": 1, "text": "Good Page Title"}],
        is_indexable=is_indexable,
        robots_directive=robots_directive,
        links=links or [],
        has_favicon=has_favicon,
        has_viewport_meta=has_viewport_meta,
        schema_types=schema_types or [],
        external_script_count=external_script_count,
        external_stylesheet_count=external_stylesheet_count,
        word_count=word_count,
        crawl_depth=crawl_depth,
        pagination_next=pagination_next,
        pagination_prev=pagination_prev,
        amphtml_url=amphtml_url,
        meta_refresh_url=meta_refresh_url,
        mixed_content_count=mixed_content_count,
        unsafe_cross_origin_count=unsafe_cross_origin_count,
        has_hsts=has_hsts,
        img_missing_alt_count=img_missing_alt_count,
        img_missing_alt_srcs=img_missing_alt_srcs if img_missing_alt_srcs is not None else ([f"https://example.com/img{i}.jpg" for i in range(img_missing_alt_count)] if img_missing_alt_count > 0 else []),
        image_urls=image_urls if image_urls is not None else [],
        empty_anchor_count=empty_anchor_count,
        empty_anchor_hrefs=empty_anchor_hrefs if empty_anchor_hrefs is not None else (["https://example.com/icon"] * empty_anchor_count if empty_anchor_count else []),
        internal_nofollow_count=internal_nofollow_count,
        lang_attr=lang_attr,
        text_to_html_ratio=text_to_html_ratio,
        code_breakdown=code_breakdown,
        last_modified=last_modified,
    )


def _codes(issues: list[Issue]) -> list[str]:
    return [i.code for i in issues]


# ---------------------------------------------------------------------------
# Title checks
# ---------------------------------------------------------------------------

class TestTitleChecks:
    def test_title_missing_emits_critical(self):
        page = _page(title=None)
        codes = _codes(check_page(page))
        assert "TITLE_MISSING" in codes

    def test_title_too_short_emits_warning(self):
        page = _page(title="Short")  # < 30 chars
        codes = _codes(check_page(page))
        assert "TITLE_TOO_SHORT" in codes

    def test_title_too_long_emits_warning(self):
        page = _page(title="A" * 61)  # > 60 chars
        codes = _codes(check_page(page))
        assert "TITLE_TOO_LONG" in codes

    def test_title_good_length_no_issue(self):
        page = _page(title="A" * 40)  # 30–60 chars
        codes = _codes(check_page(page))
        assert "TITLE_MISSING" not in codes
        assert "TITLE_TOO_SHORT" not in codes
        assert "TITLE_TOO_LONG" not in codes

    def test_title_exactly_30_chars_ok(self):
        page = _page(title="A" * 30)
        codes = _codes(check_page(page))
        assert "TITLE_TOO_SHORT" not in codes

    def test_title_exactly_60_chars_ok(self):
        page = _page(title="A" * 60)
        codes = _codes(check_page(page))
        assert "TITLE_TOO_LONG" not in codes


# ---------------------------------------------------------------------------
# Meta description checks
# ---------------------------------------------------------------------------

class TestMetaDescChecks:
    def test_meta_desc_missing_emits_critical(self):
        page = _page(meta_description=None)
        codes = _codes(check_page(page))
        assert "META_DESC_MISSING" in codes

    def test_meta_desc_too_short_emits_warning(self):
        page = _page(meta_description="Too short")  # < 70 chars
        codes = _codes(check_page(page))
        assert "META_DESC_TOO_SHORT" in codes

    def test_meta_desc_too_long_emits_warning(self):
        page = _page(meta_description="A" * 161)  # > 160 chars
        codes = _codes(check_page(page))
        assert "META_DESC_TOO_LONG" in codes

    def test_meta_desc_good_length_no_issue(self):
        page = _page(meta_description="A" * 100)
        codes = _codes(check_page(page))
        assert "META_DESC_MISSING" not in codes
        assert "META_DESC_TOO_SHORT" not in codes
        assert "META_DESC_TOO_LONG" not in codes


# ---------------------------------------------------------------------------
# OG tag checks
# ---------------------------------------------------------------------------

class TestOgTagChecks:
    def test_og_title_missing_emits_info(self):
        # §7: OG_* + TWITTER merged into SOCIAL_PREVIEW_METADATA_MISSING.
        page = _page(og_title=None)
        issues = check_page(page)
        soc = [i for i in issues if i.code == "SOCIAL_PREVIEW_METADATA_MISSING"]
        assert len(soc) == 1
        assert soc[0].severity == "info"
        assert "og:title" in soc[0].extra["missing_tags"]

    def test_og_desc_missing_emits_info(self):
        page = _page(og_description=None)
        issues = check_page(page)
        soc = [i for i in issues if i.code == "SOCIAL_PREVIEW_METADATA_MISSING"]
        assert len(soc) == 1
        assert "og:description" in soc[0].extra["missing_tags"]

    def test_og_present_no_issue(self):
        page = _page(og_title="Title", og_description="Desc")
        codes = _codes(check_page(page))
        assert "SOCIAL_PREVIEW_METADATA_MISSING" not in codes


# ---------------------------------------------------------------------------
# Canonical tag checks — three scoping conditions
# ---------------------------------------------------------------------------

class TestCanonicalChecks:
    def test_condition1_query_string_no_canonical_emits_warning(self):
        """Condition 1: page has query string and no canonical."""
        page = _page(url="https://example.com/news?page=2", canonical_url=None)
        codes = _codes(check_page(page))
        assert "CANONICAL_MISSING" in codes

    def test_condition1_no_query_string_no_canonical_no_issue(self):
        """Condition 1 not triggered: no query string, no canonical — no issue."""
        page = _page(url="https://example.com/about", canonical_url=None)
        codes = _codes(check_page(page))
        assert "CANONICAL_MISSING" not in codes

    def test_condition2_near_duplicate_emits_canonical_missing(self):
        """Condition 2: near-duplicate (same title + meta_desc), no canonical."""
        page_a = _page(url="https://example.com/a", title="Shared Title", meta_description="A" * 80, canonical_url=None)
        page_b = _page(url="https://example.com/b", title="Shared Title", meta_description="A" * 80, canonical_url=None)
        cross_issues = check_cross_page([page_a, page_b])
        codes = _codes(cross_issues)
        assert "CANONICAL_MISSING" in codes

    def test_condition3_external_canonical_emits_canonical_external(self):
        """Condition 3: canonical points to a different domain."""
        page = _page(
            url="https://example.com/page",
            canonical_url="https://other-domain.com/page",
        )
        codes = _codes(check_page(page))
        assert "CANONICAL_EXTERNAL" in codes

    def test_self_referencing_canonical_no_issue(self):
        page = _page(
            url="https://example.com/page",
            canonical_url="https://example.com/page",
        )
        codes = _codes(check_page(page))
        assert "CANONICAL_MISSING" not in codes
        assert "CANONICAL_EXTERNAL" not in codes

    def test_near_duplicate_with_canonical_no_canonical_missing(self):
        """Near-duplicate pages that have a canonical should not trigger CANONICAL_MISSING."""
        page_a = _page(url="https://example.com/a", title="T", meta_description="A" * 80,
                       canonical_url="https://example.com/a")
        page_b = _page(url="https://example.com/b", title="T", meta_description="A" * 80,
                       canonical_url="https://example.com/a")
        cross_issues = check_cross_page([page_a, page_b])
        canonical_missing = [i for i in cross_issues if i.code == "CANONICAL_MISSING"]
        assert len(canonical_missing) == 0


# ---------------------------------------------------------------------------
# Canonical-respecting duplicate detection — paginated listing pages that
# canonical → page 1 must NOT be flagged as title/meta duplicates.
# ---------------------------------------------------------------------------

class TestCanonicalRespectingDuplicates:
    _DUP_CODES = {"TITLE_DUPLICATE", "META_DESC_DUPLICATE"}

    def test_pagination_canonical_to_page1_not_flagged_duplicate(self):
        """Pages 2/3 canonicaling to page 1 must not be flagged as duplicates,
        and page 1 (self-canonical) must not be flagged as duplicated-by them."""
        shared_title = "Podcasts | Living Systems"
        shared_meta = "The Living Systems podcast archive." + " x" * 40
        page_a = _page(url="https://example.com/podcast/", title=shared_title,
                       meta_description=shared_meta,
                       canonical_url="https://example.com/podcast/")  # self-canonical
        page_b = _page(url="https://example.com/podcast/2/", title=shared_title,
                       meta_description=shared_meta,
                       canonical_url="https://example.com/podcast/")  # → page 1
        page_c = _page(url="https://example.com/podcast/3/", title=shared_title,
                       meta_description=shared_meta,
                       canonical_url="https://example.com/podcast/")  # → page 1
        cross_issues = check_cross_page([page_a, page_b, page_c])
        dup_issues = [i for i in cross_issues if i.code in self._DUP_CODES]
        assert dup_issues == [], (
            f"Paginated pages should not be flagged: {[(i.code, i.url) for i in dup_issues]}"
        )

    def test_real_duplicate_still_flagged_no_canonical(self):
        """Adversarial: two genuinely-duplicate pages with NO canonical must
        STILL fire TITLE_DUPLICATE — the fix must not hide real duplicates."""
        page_a = _page(url="https://example.com/a", title="Shared Title",
                       meta_description="A" * 80, canonical_url=None)
        page_b = _page(url="https://example.com/b", title="Shared Title",
                       meta_description="A" * 80, canonical_url=None)
        codes = _codes(check_cross_page([page_a, page_b]))
        assert "TITLE_DUPLICATE" in codes
        assert "META_DESC_DUPLICATE" in codes

    def test_real_duplicate_still_flagged_self_canonical(self):
        """Adversarial: two duplicate pages each SELF-canonical must still be
        flagged — self-canonical is not a declaration of secondary status."""
        page_a = _page(url="https://example.com/a", title="Shared Title",
                       meta_description="A" * 80,
                       canonical_url="https://example.com/a")
        page_b = _page(url="https://example.com/b", title="Shared Title",
                       meta_description="A" * 80,
                       canonical_url="https://example.com/b")
        codes = _codes(check_cross_page([page_a, page_b]))
        assert "TITLE_DUPLICATE" in codes

    def test_canonicaling_page_not_in_others_duplicate_urls(self):
        """A page canonicaling to a different URL must never appear in another
        page's duplicate_urls list."""
        shared_title = "Shared"
        shared_meta = "A" * 80
        # Two self-canonical duplicates (A, B) that SHOULD flag each other,
        # plus a paginated page C canonicaling to A that must not pollute lists.
        page_a = _page(url="https://example.com/a", title=shared_title,
                       meta_description=shared_meta,
                       canonical_url="https://example.com/a")
        page_b = _page(url="https://example.com/b", title=shared_title,
                       meta_description=shared_meta,
                       canonical_url="https://example.com/b")
        page_c = _page(url="https://example.com/a/2/", title=shared_title,
                       meta_description=shared_meta,
                       canonical_url="https://example.com/a")
        cross_issues = check_cross_page([page_a, page_b, page_c])
        c_url = "https://example.com/a/2/"
        for issue in cross_issues:
            dup_urls = issue.extra.get("duplicate_urls", []) if issue.extra else []
            assert c_url not in dup_urls, (
                f"Canonicaling page {c_url} leaked into {issue.code} duplicate_urls"
            )
        # C itself must not be flagged.
        assert not [i for i in cross_issues if i.page_url == c_url and i.code in self._DUP_CODES]
        # A and B still flag each other (real duplicate not hidden).
        assert "TITLE_DUPLICATE" in _codes(cross_issues)


# ---------------------------------------------------------------------------
# Favicon check
# ---------------------------------------------------------------------------

class TestFaviconCheck:
    def test_favicon_missing_emitted_for_homepage(self):
        page = _page(url="https://example.com/", has_favicon=False)
        codes = _codes(check_page(page))
        assert "FAVICON_MISSING" in codes

    def test_favicon_present_no_issue_for_homepage(self):
        page = _page(url="https://example.com/", has_favicon=True)
        codes = _codes(check_page(page))
        assert "FAVICON_MISSING" not in codes

    def test_favicon_not_checked_for_non_homepage(self):
        """has_favicon is None for non-homepage pages — should never emit FAVICON_MISSING."""
        page = _page(url="https://example.com/about", has_favicon=None)
        codes = _codes(check_page(page))
        assert "FAVICON_MISSING" not in codes

    def test_favicon_emitted_only_once_per_job(self):
        """When favicon_emitted=True, do not emit again."""
        page = _page(url="https://example.com/", has_favicon=False)
        codes = _codes(check_page(page, favicon_emitted=True))
        assert "FAVICON_MISSING" not in codes


# ---------------------------------------------------------------------------
# Heading checks
# ---------------------------------------------------------------------------

class TestHeadingChecks:
    def test_h1_missing_emits_critical(self):
        page = _page(h1_tags=[], headings_outline=[])
        codes = _codes(check_page(page))
        assert "H1_MISSING" in codes

    def test_h1_multiple_emits_warning(self):
        page = _page(
            h1_tags=["First", "Second"],
            headings_outline=[{"level": 1, "text": "First"}, {"level": 1, "text": "Second"}],
        )
        codes = _codes(check_page(page))
        assert "H1_MULTIPLE" in codes

    def test_h1_single_no_issue(self):
        page = _page(h1_tags=["One"], headings_outline=[{"level": 1, "text": "One"}])
        codes = _codes(check_page(page))
        assert "H1_MISSING" not in codes
        assert "H1_MULTIPLE" not in codes

    def test_heading_skip_h1_to_h3_emits_warning(self):
        page = _page(
            h1_tags=["H1"],
            headings_outline=[{"level": 1, "text": "H1"}, {"level": 3, "text": "H3"}],
        )
        codes = _codes(check_page(page))
        assert "HEADING_SKIP" in codes

    def test_heading_skip_h2_to_h4_emits_warning(self):
        page = _page(
            h1_tags=["H1"],
            headings_outline=[
                {"level": 1, "text": "H1"},
                {"level": 2, "text": "H2"},
                {"level": 4, "text": "H4"},
            ],
        )
        codes = _codes(check_page(page))
        assert "HEADING_SKIP" in codes

    def test_heading_no_skip_sequential_ok(self):
        page = _page(
            h1_tags=["H1"],
            headings_outline=[
                {"level": 1, "text": "H1"},
                {"level": 2, "text": "H2"},
                {"level": 3, "text": "H3"},
            ],
        )
        codes = _codes(check_page(page))
        assert "HEADING_SKIP" not in codes

    def test_heading_skip_reported_once_per_page(self):
        """Multiple skips on one page should only emit one HEADING_SKIP."""
        page = _page(
            h1_tags=["H1"],
            headings_outline=[
                {"level": 1, "text": "H1"},
                {"level": 3, "text": "H3"},
                {"level": 5, "text": "H5"},
            ],
        )
        codes = _codes(check_page(page))
        assert codes.count("HEADING_SKIP") == 1


# ---------------------------------------------------------------------------
# Crawlability checks
# ---------------------------------------------------------------------------

class TestCrawlabilityChecks:
    def test_noindex_meta_emits_warning(self):
        page = _page(is_indexable=False, robots_directive="noindex")
        codes = _codes(check_page(page))
        assert "NOINDEX_META" in codes

    def test_indexable_page_no_noindex_issue(self):
        page = _page(is_indexable=True)
        codes = _codes(check_page(page))
        assert "NOINDEX_META" not in codes
        assert "NOINDEX_HEADER" not in codes


class TestNoindexPageSeoSkip:
    """Noindex pages must not generate SEO issues — those checks are meaningless
    for pages intentionally excluded from search."""

    def test_noindex_page_skips_title_check(self):
        page = _page(is_indexable=False, title=None)
        codes = _codes(check_page(page))
        assert "TITLE_MISSING" not in codes

    def test_noindex_page_skips_meta_desc_check(self):
        page = _page(is_indexable=False, meta_description=None)
        codes = _codes(check_page(page))
        assert "META_DESC_MISSING" not in codes

    def test_noindex_page_skips_og_checks(self):
        page = _page(is_indexable=False, og_title=None, og_description=None)
        codes = _codes(check_page(page))
        # OG/social checks live under the `if is_indexable:` block, so a noindex
        # page skips them (§7: merged into SOCIAL_PREVIEW_METADATA_MISSING).
        assert "SOCIAL_PREVIEW_METADATA_MISSING" not in codes

    def test_noindex_page_skips_h1_check(self):
        page = _page(is_indexable=False, h1_tags=[], headings_outline=[])
        codes = _codes(check_page(page))
        assert "H1_MISSING" not in codes

    def test_noindex_page_still_emits_noindex_issue(self):
        # The noindex itself should still be flagged
        page = _page(is_indexable=False, robots_directive="noindex")
        codes = _codes(check_page(page))
        assert "NOINDEX_META" in codes

    def test_noindex_page_still_runs_security_checks(self):
        # Security is always checked regardless of noindex
        page = _page(is_indexable=False, url="http://example.com/private")
        codes = _codes(check_page(page))
        assert "HTTP_PAGE" in codes


# ---------------------------------------------------------------------------
# Not-in-sitemap check
# ---------------------------------------------------------------------------

class TestNotInSitemapCheck:
    def test_not_in_sitemap_emits_info(self):
        page = _page(url="https://example.com/about")
        sitemap_urls = {"https://example.com/"}
        codes = _codes(check_page(page, sitemap_urls=sitemap_urls))
        assert "NOT_IN_SITEMAP" in codes

    def test_in_sitemap_no_issue(self):
        page = _page(url="https://example.com/about")
        sitemap_urls = {"https://example.com/about"}
        codes = _codes(check_page(page, sitemap_urls=sitemap_urls))
        assert "NOT_IN_SITEMAP" not in codes

    def test_no_sitemap_no_not_in_sitemap_issue(self):
        page = _page(url="https://example.com/about")
        codes = _codes(check_page(page, sitemap_urls=None))
        assert "NOT_IN_SITEMAP" not in codes

    def test_noindex_page_not_checked_against_sitemap(self):
        page = _page(url="https://example.com/about", is_indexable=False)
        sitemap_urls = {"https://example.com/"}
        codes = _codes(check_page(page, sitemap_urls=sitemap_urls))
        assert "NOT_IN_SITEMAP" not in codes


# ---------------------------------------------------------------------------
# Cross-page duplicate detection
# ---------------------------------------------------------------------------

class TestCrossPageDuplicates:
    def test_duplicate_titles_both_flagged(self):
        pages = [
            _page(url="https://example.com/a", title="Same Title For Both Pages Here"),
            _page(url="https://example.com/b", title="Same Title For Both Pages Here"),
        ]
        issues = check_cross_page(pages)
        affected = {i.page_url for i in issues if i.code == "TITLE_DUPLICATE"}
        assert "https://example.com/a" in affected
        assert "https://example.com/b" in affected

    def test_unique_titles_no_duplicate_issue(self):
        pages = [
            _page(url="https://example.com/a", title="Title A is Unique Here"),
            _page(url="https://example.com/b", title="Title B is Unique Here"),
        ]
        codes = _codes(check_cross_page(pages))
        assert "TITLE_DUPLICATE" not in codes

    def test_duplicate_meta_desc_both_flagged(self):
        desc = "A" * 80
        pages = [
            _page(url="https://example.com/a", meta_description=desc),
            _page(url="https://example.com/b", meta_description=desc),
        ]
        issues = check_cross_page(pages)
        affected = {i.page_url for i in issues if i.code == "META_DESC_DUPLICATE"}
        assert "https://example.com/a" in affected
        assert "https://example.com/b" in affected

    def test_duplicate_pair_emits_title_meta_duplicate_pair(self):
        pages = [
            _page(url="https://example.com/a", title="Same Title Here For Both", meta_description="B" * 80),
            _page(url="https://example.com/b", title="Same Title Here For Both", meta_description="B" * 80),
        ]
        issues = check_cross_page(pages)
        codes = _codes(issues)
        # §7: TITLE_META_DUPLICATE_PAIR deleted — the two component codes now
        # each charge independently (no triple-count).
        assert "TITLE_DUPLICATE" in codes
        assert "META_DESC_DUPLICATE" in codes
        assert "TITLE_META_DUPLICATE_PAIR" not in codes

    def test_three_pages_all_flagged_for_duplicate_title(self):
        pages = [
            _page(url=f"https://example.com/{i}", title="Shared Title Is The Same") for i in range(3)
        ]
        issues = check_cross_page(pages)
        dup_urls = {i.page_url for i in issues if i.code == "TITLE_DUPLICATE"}
        assert len(dup_urls) == 3

    def test_single_homepage_no_cross_page_issues(self):
        # The homepage is excluded from orphan detection — a single-page crawl should be clean.
        pages = [_page(url="https://example.com/")]
        issues = check_cross_page(pages, start_url="https://example.com/")
        assert issues == []

    def test_redirect_pages_excluded_from_duplicate_detection(self):
        """Redirect pages (3xx status) should not be flagged as duplicates."""
        pages = [
            _page(url="https://example.com/a", title="Same Title Here", status_code=200),
            _page(url="https://example.com/b", title="Same Title Here", status_code=301, redirect_url="https://example.com/a"),
        ]
        issues = check_cross_page(pages)
        dup_issues = [i for i in issues if i.code == "TITLE_DUPLICATE"]
        # Only one page should remain after filtering redirects, so no duplicate
        assert len(dup_issues) == 0

    def test_redirect_with_redirect_url_excluded_from_duplicates(self):
        """Pages with redirect_url set should not be flagged as duplicates."""
        pages = [
            _page(url="https://example.com/a", title="Same Title Here", status_code=200),
            _page(url="https://example.com/b", title="Same Title Here", status_code=200, redirect_url="https://example.com/a"),
        ]
        issues = check_cross_page(pages)
        dup_issues = [i for i in issues if i.code == "TITLE_DUPLICATE"]
        assert len(dup_issues) == 0

    def test_non_redirect_duplicates_still_detected(self):
        """Normal 200 pages with same title should still be flagged."""
        pages = [
            _page(url="https://example.com/a", title="Same Title Here", status_code=200),
            _page(url="https://example.com/b", title="Same Title Here", status_code=200),
        ]
        issues = check_cross_page(pages)
        dup_issues = [i for i in issues if i.code == "TITLE_DUPLICATE"]
        assert len(dup_issues) == 2

    # ── Adversarial (QA audit V3 / Cycle J) ────────────────────────────────
    def test_whitespace_only_titles_not_flagged_as_duplicates(self):
        """V3: '   ' is truthy in Python, so the original `if t:` grouped
        all whitespace-only titles under one key and flagged TITLE_DUPLICATE.
        After normalisation (.strip()), the title is treated as empty and
        the page is excluded from the lookup map entirely."""
        pages = [
            _page(url="https://example.com/1", title="   "),
            _page(url="https://example.com/2", title="   "),
        ]
        issues = check_cross_page(pages)
        assert "TITLE_DUPLICATE" not in _codes(issues)

    def test_whitespace_only_meta_descriptions_not_flagged_as_duplicates(self):
        """V3 corollary: same vulnerability on the meta-description side."""
        pages = [
            _page(url="https://example.com/1", meta_description="   "),
            _page(url="https://example.com/2", meta_description="   "),
        ]
        issues = check_cross_page(pages)
        assert "META_DESC_DUPLICATE" not in _codes(issues)

    def test_titles_differing_only_in_trailing_whitespace_flagged_as_duplicates(self):
        """Intentional behaviour change with F3 (.strip() variant):
        accidental trailing/leading whitespace is a real duplicate and
        should be surfaced. Previously these were distinct titles in the
        title_map; after the fix they collapse to the same key."""
        pages = [
            _page(url="https://example.com/1", title="My Page Title Is The Same"),
            _page(url="https://example.com/2", title="My Page Title Is The Same "),  # trailing space
        ]
        issues = check_cross_page(pages)
        assert "TITLE_DUPLICATE" in _codes(issues)


# ---------------------------------------------------------------------------
# Broken link and redirect issue helpers
# ---------------------------------------------------------------------------

class TestIssueForStatus:
    def test_404_returns_broken_link_404(self):
        issue = issue_for_status(404, "https://example.com/gone")
        assert issue is not None
        assert issue.code == "BROKEN_LINK_404"
        assert issue.severity == "info"  # R3: broken outbound links downweighted (impact 2 → info)

    def test_410_returns_broken_link_410(self):
        issue = issue_for_status(410, "https://example.com/deleted")
        assert issue is not None
        assert issue.code == "BROKEN_LINK_410"

    def test_500_returns_broken_link_5xx(self):
        issue = issue_for_status(500, "https://example.com/error")
        assert issue is not None
        assert issue.code == "BROKEN_LINK_5XX"

    def test_503_returns_broken_link_503_warning(self):
        # 503 now gets its own lower-severity code (CDN bot challenges return 503)
        issue = issue_for_status(503, "https://example.com/error")
        assert issue is not None
        assert issue.code == "BROKEN_LINK_503"
        assert issue.severity == "info"  # R3: 503 often transient (impact 1 → info)

    def test_200_returns_none(self):
        assert issue_for_status(200, "https://example.com/ok") is None

    def test_301_returns_none(self):
        assert issue_for_status(301, "https://example.com/redirect") is None

    def test_999_linkedin_anti_bot_returns_none(self):
        # LinkedIn returns 999 for bot requests — must not be flagged as 5xx
        assert issue_for_status(999, "https://www.linkedin.com/company/example") is None

    def test_403_returns_none(self):
        # 403 Forbidden is not a broken link (bot blocking, auth walls, etc.)
        assert issue_for_status(403, "https://example.com/private") is None

    def test_503_returns_broken_link_503_not_5xx(self):
        # 503 gets its own code (warning) because CDNs use it for bot challenges
        issue = issue_for_status(503, "https://example.com/service")
        assert issue is not None
        assert issue.code == "BROKEN_LINK_503"
        assert issue.severity == "info"  # R3: 503 often transient (impact 1 → info)

    def test_502_returns_broken_link_5xx(self):
        # 502 is a real server error; R3 downweights (may be transient) → impact 3 / info
        issue = issue_for_status(502, "https://example.com/error")
        assert issue is not None
        assert issue.code == "BROKEN_LINK_5XX"
        assert issue.severity == "info"


class TestIssuesForRedirect:
    def test_301_emits_redirect_301(self):
        issues = issues_for_redirect("https://example.com/old", 301, ["https://example.com/new"],
                                     final_url="https://example.com/new")
        codes = _codes(issues)
        assert "REDIRECT_301" in codes

    def test_302_emits_redirect_302(self):
        issues = issues_for_redirect("https://example.com/temp", 302, ["https://example.com/dest"],
                                     final_url="https://example.com/dest")
        codes = _codes(issues)
        assert "REDIRECT_302" in codes

    def test_chain_emits_redirect_chain(self):
        # A → B → C = 2 intermediate hops = chain
        chain = ["https://example.com/b", "https://example.com/c"]
        issues = issues_for_redirect("https://example.com/a", 301, chain,
                                     final_url="https://example.com/d")
        codes = _codes(issues)
        assert "REDIRECT_CHAIN" in codes

    def test_single_hop_no_chain_issue(self):
        issues = issues_for_redirect("https://example.com/a", 301, ["https://example.com/b"],
                                     final_url="https://example.com/b")
        codes = _codes(issues)
        assert "REDIRECT_CHAIN" not in codes

    def test_trailing_slash_only_emits_trailing_slash_issue(self):
        # /about → /about/ — CMS auto-handles this, not a real REDIRECT_301
        issues = issues_for_redirect(
            "https://example.com/about", 301, ["https://example.com/about/"],
            final_url="https://example.com/about/",
        )
        codes = _codes(issues)
        assert "REDIRECT_TRAILING_SLASH" in codes
        assert "REDIRECT_301" not in codes

    def test_trailing_slash_removal_emits_trailing_slash_issue(self):
        # /about/ → /about — also a trailing-slash normalisation
        issues = issues_for_redirect(
            "https://example.com/about/", 301, ["https://example.com/about"],
            final_url="https://example.com/about",
        )
        codes = _codes(issues)
        assert "REDIRECT_TRAILING_SLASH" in codes
        assert "REDIRECT_301" not in codes

    def test_trailing_slash_with_origin_in_chain_not_a_chain(self):
        # Real-world WordPress case (livingsystems.ca, firing-rate triage 2026-07-04):
        # the client reports the request URL itself as the first chain entry, so a
        # plain /post → /post/ redirect arrives as chain=[origin]. That must still be
        # classified as REDIRECT_TRAILING_SLASH (−0), NOT INTERNAL_REDIRECT_301 (−2) +
        # REDIRECT_CHAIN (−2), which fired on ~every page.
        issues = issues_for_redirect(
            "https://example.com/post", 301, ["https://example.com/post"],
            final_url="https://example.com/post/",
            base_url="https://example.com/",
        )
        codes = _codes(issues)
        assert "REDIRECT_TRAILING_SLASH" in codes
        assert "REDIRECT_CHAIN" not in codes
        assert "INTERNAL_REDIRECT_301" not in codes

    def test_real_chain_with_origin_prefix_still_flagged(self):
        # A genuine 2-hop chain that also carries the origin as first entry: the
        # origin is stripped, but the real intermediate B survives → REDIRECT_CHAIN.
        issues = issues_for_redirect(
            "https://example.com/a", 301,
            ["https://example.com/a", "https://example.com/b"],
            final_url="https://example.com/c",
            base_url="https://example.com/",
        )
        assert "REDIRECT_CHAIN" in _codes(issues)

    def test_case_normalise_only_emits_case_issue(self):
        issues = issues_for_redirect(
            "https://example.com/About-Us", 301, ["https://example.com/about-us"],
            final_url="https://example.com/about-us",
        )
        codes = _codes(issues)
        assert "REDIRECT_CASE_NORMALISE" in codes
        assert "REDIRECT_301" not in codes

    def test_real_301_not_misclassified(self):
        # Different path entirely — should still be REDIRECT_301
        issues = issues_for_redirect(
            "https://example.com/old-page", 301, ["https://example.com/new-page"],
            final_url="https://example.com/new-page",
        )
        codes = _codes(issues)
        assert "REDIRECT_301" in codes
        assert "REDIRECT_TRAILING_SLASH" not in codes
        assert "REDIRECT_CASE_NORMALISE" not in codes


# ---------------------------------------------------------------------------
# Extended Phase 1 codes (v1.3 §3.3 additions)
# ---------------------------------------------------------------------------

class TestMetaRefreshRedirect:
    def test_meta_refresh_url_emits_warning(self):
        page = _page(meta_refresh_url="https://example.com/new")
        codes = _codes(check_page(page))
        assert "META_REFRESH_REDIRECT" in codes

    def test_no_meta_refresh_no_issue(self):
        page = _page(meta_refresh_url=None)
        codes = _codes(check_page(page))
        assert "META_REFRESH_REDIRECT" not in codes

    def test_meta_refresh_redirect_is_redirect_category(self):
        page = _page(meta_refresh_url="https://example.com/new")
        issues = check_page(page)
        issue = next(i for i in issues if i.code == "META_REFRESH_REDIRECT")
        assert issue.category == "redirect"


class TestThinContent:
    def test_under_300_words_emits_warning(self):
        page = _page(word_count=150, is_indexable=True)
        codes = _codes(check_page(page))
        assert "THIN_CONTENT" in codes

    def test_exactly_300_words_no_issue(self):
        page = _page(word_count=300, is_indexable=True)
        codes = _codes(check_page(page))
        assert "THIN_CONTENT" not in codes

    def test_zero_words_no_issue(self):
        # Zero may be empty/non-HTML — not reported as thin
        page = _page(word_count=0, is_indexable=True)
        codes = _codes(check_page(page))
        assert "THIN_CONTENT" not in codes

    def test_noindex_page_not_flagged(self):
        page = _page(word_count=50, is_indexable=False)
        codes = _codes(check_page(page))
        assert "THIN_CONTENT" not in codes

    def test_thin_content_is_crawlability_category(self):
        page = _page(word_count=100, is_indexable=True)
        issues = check_page(page)
        issue = next((i for i in issues if i.code == "THIN_CONTENT"), None)
        assert issue is not None
        assert issue.category == "crawlability"


class TestPaginationLinksPresent:
    def test_next_link_emits_info(self):
        page = _page(pagination_next="https://example.com/page/2")
        codes = _codes(check_page(page))
        assert "PAGINATION_LINKS_PRESENT" in codes

    def test_prev_link_emits_info(self):
        page = _page(pagination_prev="https://example.com/page/1")
        codes = _codes(check_page(page))
        assert "PAGINATION_LINKS_PRESENT" in codes

    def test_no_pagination_no_issue(self):
        page = _page(pagination_next=None, pagination_prev=None)
        codes = _codes(check_page(page))
        assert "PAGINATION_LINKS_PRESENT" not in codes

    def test_pagination_links_present_is_crawlability_category(self):
        page = _page(pagination_next="https://example.com/page/2")
        issues = check_page(page)
        issue = next(i for i in issues if i.code == "PAGINATION_LINKS_PRESENT")
        assert issue.category == "crawlability"


class TestAmpHtmlBroken:
    def test_broken_amp_url_emits_warning(self):
        from api.crawler.issue_checker import check_amphtml_links
        pages = [_page(url="https://example.com/", amphtml_url="https://example.com/amp/")]
        statuses = {"https://example.com/amp/": 404}
        issues = check_amphtml_links(pages, statuses)
        assert any(i.code == "AMPHTML_BROKEN" for i in issues)

    def test_working_amp_url_no_issue(self):
        from api.crawler.issue_checker import check_amphtml_links
        pages = [_page(url="https://example.com/", amphtml_url="https://example.com/amp/")]
        statuses = {"https://example.com/amp/": 200}
        issues = check_amphtml_links(pages, statuses)
        assert not any(i.code == "AMPHTML_BROKEN" for i in issues)

    def test_amphtml_broken_is_crawlability_category(self):
        from api.crawler.issue_checker import check_amphtml_links
        pages = [_page(url="https://example.com/", amphtml_url="https://example.com/amp/")]
        statuses = {"https://example.com/amp/": 500}
        issues = check_amphtml_links(pages, statuses)
        issue = next(i for i in issues if i.code == "AMPHTML_BROKEN")
        assert issue.category == "crawlability"


class TestHighCrawlDepth:
    def test_depth_5_emits_warning(self):
        page = _page(crawl_depth=5)
        codes = _codes(check_page(page))
        assert "HIGH_CRAWL_DEPTH" in codes

    def test_depth_4_no_issue(self):
        page = _page(crawl_depth=4)
        codes = _codes(check_page(page))
        assert "HIGH_CRAWL_DEPTH" not in codes

    def test_depth_none_no_issue(self):
        page = _page(crawl_depth=None)
        codes = _codes(check_page(page))
        assert "HIGH_CRAWL_DEPTH" not in codes


class TestPdfTooLarge:
    def test_pdf_over_10mb_emits_warning(self):
        result = FetchResult(
            url="https://example.com/doc.pdf",
            final_url="https://example.com/doc.pdf",
            status_code=200,
            content_type="application/pdf",
            headers={"content-length": str(11 * 1024 * 1024)},  # 11 MB
        )
        issues = check_asset(result)
        assert any(i.code == "PDF_TOO_LARGE" for i in issues)

    def test_pdf_under_10mb_no_issue(self):
        result = FetchResult(
            url="https://example.com/doc.pdf",
            final_url="https://example.com/doc.pdf",
            status_code=200,
            content_type="application/pdf",
            headers={"content-length": str(5 * 1024 * 1024)},  # 5 MB — under 10 MB threshold
        )
        issues = check_asset(result)
        assert not any(i.code == "PDF_TOO_LARGE" for i in issues)

    def test_pdf_exactly_10mb_no_issue(self):
        result = FetchResult(
            url="https://example.com/doc.pdf",
            final_url="https://example.com/doc.pdf",
            status_code=200,
            content_type="application/pdf",
            headers={"content-length": str(10 * 1024 * 1024)},  # exactly 10 MB
        )
        issues = check_asset(result)
        assert not any(i.code == "PDF_TOO_LARGE" for i in issues)


class TestSecurityChecks:
    def test_http_page_emits_critical(self):
        page = _page(url="http://example.com/page")
        codes = _codes(check_page(page))
        assert "HTTP_PAGE" in codes

    def test_https_page_no_http_page_issue(self):
        page = _page(url="https://example.com/page", has_hsts=True)
        codes = _codes(check_page(page))
        assert "HTTP_PAGE" not in codes

    def test_mixed_content_emits_warning(self):
        page = _page(url="https://example.com/page", mixed_content_count=3, has_hsts=True)
        codes = _codes(check_page(page))
        assert "MIXED_CONTENT" in codes

    def test_no_mixed_content_no_issue(self):
        page = _page(url="https://example.com/page", mixed_content_count=0, has_hsts=True)
        codes = _codes(check_page(page))
        assert "MIXED_CONTENT" not in codes

    def test_missing_hsts_emits_info(self):
        page = _page(url="https://example.com/page", has_hsts=False)
        codes = _codes(check_page(page))
        assert "MISSING_HSTS" in codes

    def test_hsts_present_no_issue(self):
        page = _page(url="https://example.com/page", has_hsts=True)
        codes = _codes(check_page(page))
        assert "MISSING_HSTS" not in codes

    def test_missing_hsts_emitted_once_per_host(self):
        # Same host on two pages — should only emit once
        checked: set[str] = set()
        p1 = _page(url="https://example.com/a", has_hsts=False)
        p2 = _page(url="https://example.com/b", has_hsts=False)
        i1 = check_page(p1, hsts_checked_hosts=checked)
        i2 = check_page(p2, hsts_checked_hosts=checked)
        hsts_issues = [i for i in i1 + i2 if i.code == "MISSING_HSTS"]
        assert len(hsts_issues) == 1

    def test_unsafe_cross_origin_link_emits_info(self):
        page = _page(url="https://example.com/page", unsafe_cross_origin_count=2, has_hsts=True)
        codes = _codes(check_page(page))
        assert "UNSAFE_CROSS_ORIGIN_LINK" in codes

    def test_no_unsafe_links_no_issue(self):
        page = _page(url="https://example.com/page", unsafe_cross_origin_count=0, has_hsts=True)
        codes = _codes(check_page(page))
        assert "UNSAFE_CROSS_ORIGIN_LINK" not in codes

    def test_http_page_suppresses_https_only_checks(self):
        # Mixed content and HSTS checks should not fire on HTTP pages
        page = _page(url="http://example.com/page", mixed_content_count=5, has_hsts=False)
        codes = _codes(check_page(page))
        assert "HTTP_PAGE" in codes
        assert "MIXED_CONTENT" not in codes
        assert "MISSING_HSTS" not in codes


class TestUrlStructureChecks:
    def test_url_uppercase_emits_warning(self):
        issues = check_url_structure("https://example.com/About-Us")
        assert any(i.code == "URL_UPPERCASE" for i in issues)

    def test_url_lowercase_no_issue(self):
        issues = check_url_structure("https://example.com/about-us")
        assert not any(i.code == "URL_UPPERCASE" for i in issues)

    def test_url_has_spaces_emits_warning(self):
        issues = check_url_structure("https://example.com/about%20us")
        assert any(i.code == "URL_HAS_SPACES" for i in issues)

    def test_url_no_spaces_no_issue(self):
        issues = check_url_structure("https://example.com/about-us")
        assert not any(i.code == "URL_HAS_SPACES" for i in issues)

    def test_url_has_underscores_emits_info(self):
        issues = check_url_structure("https://example.com/about_us")
        assert any(i.code == "URL_HAS_UNDERSCORES" for i in issues)

    def test_url_hyphens_no_underscore_issue(self):
        issues = check_url_structure("https://example.com/about-us")
        assert not any(i.code == "URL_HAS_UNDERSCORES" for i in issues)

    def test_url_over_200_chars_emits_info(self):
        long_url = "https://example.com/" + "a" * 190  # total > 200
        issues = check_url_structure(long_url)
        assert any(i.code == "URL_TOO_LONG" for i in issues)

    def test_url_exactly_200_chars_no_issue(self):
        url = "https://example.com/" + "a" * (200 - len("https://example.com/"))
        assert len(url) == 200
        issues = check_url_structure(url)
        assert not any(i.code == "URL_TOO_LONG" for i in issues)

    def test_url_under_200_chars_no_issue(self):
        issues = check_url_structure("https://example.com/short-path")
        assert not any(i.code == "URL_TOO_LONG" for i in issues)


# ---------------------------------------------------------------------------
# Bug fix: IMG_ALT_MISSING (was in scoring table but never detected)
# ---------------------------------------------------------------------------

class TestImgAltMissing:
    def test_img_missing_alt_emits_issue(self):
        page = _page(img_missing_alt_count=3)
        codes = _codes(check_page(page))
        assert "IMG_ALT_MISSING" in codes

    def test_img_missing_alt_includes_count_in_extra(self):
        page = _page(img_missing_alt_count=2)
        issues = check_page(page)
        issue = next(i for i in issues if i.code == "IMG_ALT_MISSING")
        assert issue.extra["missing_alt_count"] == 2

    def test_img_all_have_alt_no_issue(self):
        page = _page(img_missing_alt_count=0)
        codes = _codes(check_page(page))
        assert "IMG_ALT_MISSING" not in codes


class TestImgAltMissingNotSilencedByEmptySrcs:
    """E1.3 (P2) — an empty URL list must not silence a non-zero count.

    Pre-E1 the checker read `if srcs:` and the parser could only ever populate
    `img_missing_alt_srcs` from a literal `src` attribute. On a lazy-loading site
    the count said 10 and the list was empty, so the finding was dropped: job
    05cd2496 reported IMG_ALT_MISSING on 1 page of 272 while the homepage alone
    had 10 of 11 images with no alt text.

    Note the test helper `_page` auto-generates srcs from the count — a synthetic
    ideal that is itself why this went unnoticed (P19). These tests pass the
    empty list explicitly.

    Spec: docs/pending/2026-08-29_E1-lazy-loaded-image-extraction.md#E1.3
    """

    def test_e1_3a_alt_missing_not_silenced_by_empty_srcs(self):
        page = _page(img_missing_alt_count=10, img_missing_alt_srcs=[])
        issues = check_page(page)
        issue = next((i for i in issues if i.code == "IMG_ALT_MISSING"), None)
        assert issue is not None, "a count of 10 with no resolvable URLs is still a finding"
        assert issue.extra["missing_alt_count"] == 10
        assert issue.extra["unresolved"] is True

    def test_e1_3a_unresolved_description_states_the_limitation(self):
        page = _page(img_missing_alt_count=4, img_missing_alt_srcs=[])
        issue = next(i for i in check_page(page) if i.code == "IMG_ALT_MISSING")
        assert "could not be resolved" in issue.description

    def test_e1_3a_resolved_srcs_take_the_rich_path(self):
        """When URLs ARE available the original message is unchanged."""
        page = _page(img_missing_alt_count=1,
                     img_missing_alt_srcs=["https://example.com/a.jpg"])
        issue = next(i for i in check_page(page) if i.code == "IMG_ALT_MISSING")
        assert issue.extra.get("unresolved") is None
        assert "a.jpg" in issue.description

    def test_e1_3a_deliberate_suppression_still_silences(self):
        """A list that WAS populated and was then emptied by ignored_image_patterns
        is a deliberate suppression and must stay silent — the new branch must not
        resurrect it."""
        page = _page(
            img_missing_alt_count=2,
            img_missing_alt_srcs=["https://example.com/icons/location.svg",
                                  "https://example.com/icons/call.svg"],
        )
        codes = _codes(check_page(page, ignored_image_patterns=[".svg"]))
        assert "IMG_ALT_MISSING" not in codes

    def test_e1_3a_zero_count_never_emits(self):
        page = _page(img_missing_alt_count=0, img_missing_alt_srcs=[])
        assert "IMG_ALT_MISSING" not in _codes(check_page(page))


# ---------------------------------------------------------------------------
# Bug fix: MISSING_VIEWPORT_META (parser had has_viewport_meta but no issue emitted)
# ---------------------------------------------------------------------------

class TestMissingViewportMeta:
    def test_missing_viewport_meta_emits_issue(self):
        page = _page(has_viewport_meta=False)
        codes = _codes(check_page(page))
        assert "MISSING_VIEWPORT_META" in codes

    def test_present_viewport_meta_no_issue(self):
        page = _page(has_viewport_meta=True)
        codes = _codes(check_page(page))
        assert "MISSING_VIEWPORT_META" not in codes


# ---------------------------------------------------------------------------
# Bug fix: SCHEMA_MISSING (parser had schema_types but no issue emitted)
# ---------------------------------------------------------------------------

class TestSchemaMissing:
    def test_no_schema_on_indexable_page_emits_issue(self):
        # §7: SCHEMA_MISSING deleted (duplicate of JSON_LD_MISSING, emitted by
        # the ai_readiness checker). check_page no longer emits SCHEMA_MISSING.
        page = _page(schema_types=[], is_indexable=True)
        codes = _codes(check_page(page))
        assert "SCHEMA_MISSING" not in codes

    def test_schema_present_no_issue(self):
        page = _page(schema_types=["Organization"])
        codes = _codes(check_page(page))
        assert "SCHEMA_MISSING" not in codes

    def test_no_schema_on_noindex_page_skipped(self):
        page = _page(schema_types=[], is_indexable=False)
        codes = _codes(check_page(page))
        assert "SCHEMA_MISSING" not in codes


# ---------------------------------------------------------------------------
# New check: LINK_EMPTY_ANCHOR (impact 7)
# ---------------------------------------------------------------------------

class TestLinkEmptyAnchor:
    def test_empty_anchor_emits_issue(self):
        page = _page(empty_anchor_count=1)
        codes = _codes(check_page(page))
        assert "LINK_EMPTY_ANCHOR" in codes

    def test_empty_anchor_includes_count_in_extra(self):
        page = _page(empty_anchor_count=4)
        issues = check_page(page)
        issue = next(i for i in issues if i.code == "LINK_EMPTY_ANCHOR")
        assert issue.extra["empty_anchor_count"] == 4

    def test_no_empty_anchors_no_issue(self):
        page = _page(empty_anchor_count=0)
        codes = _codes(check_page(page))
        assert "LINK_EMPTY_ANCHOR" not in codes

    # ── Adversarial (QA audit V2 / Cycle J) ────────────────────────────────
    def test_malformed_anchor_dict_does_not_crash(self):
        """V2: Anchor dict missing the 'href' key (e.g. <a> tag with only
        name/id). Blind a['href'] in three places would raise KeyError.
        Must be dropped, not crash."""
        page = _page(
            empty_anchor_count=1,
            empty_anchor_hrefs=[{"aria_label": "donate", "has_children": True}],
        )
        issues = check_page(page)
        assert isinstance(issues, list)
        # Malformed entry was dropped → no LINK_EMPTY_ANCHOR issue emitted.
        assert "LINK_EMPTY_ANCHOR" not in _codes(issues)

    def test_mixed_string_and_dict_anchors_normalised(self):
        """V2 corollary: Mixed legacy strings and new dicts in the same list.
        Pre-fix code only sniffed isinstance(anchors[0], str); a mixed list
        skipped coercion and crashed at exempt-filter or description-render."""
        page = _page(
            empty_anchor_count=2,
            empty_anchor_hrefs=[
                "https://example.com/legacy-string-href",
                {"href": "https://example.com/dict-href", "aria_label": None, "has_children": False},
            ],
        )
        issues = check_page(page)
        codes = _codes(issues)
        assert "LINK_EMPTY_ANCHOR" in codes
        issue = next(i for i in issues if i.code == "LINK_EMPTY_ANCHOR")
        assert issue.extra["empty_anchor_count"] == 2

    def test_anchor_dict_with_empty_href_dropped(self):
        """V2 corollary: dict with href='' is malformed for our purposes —
        drop it rather than emit a bogus 'link to nowhere' issue."""
        page = _page(
            empty_anchor_count=1,
            empty_anchor_hrefs=[{"href": "", "aria_label": None, "has_children": False}],
        )
        issues = check_page(page)
        assert "LINK_EMPTY_ANCHOR" not in _codes(issues)


# ---------------------------------------------------------------------------
# New check: INTERNAL_NOFOLLOW (impact 5)
# ---------------------------------------------------------------------------

class TestInternalNofollow:
    def test_internal_nofollow_emits_issue(self):
        page = _page(internal_nofollow_count=2)
        codes = _codes(check_page(page))
        assert "INTERNAL_NOFOLLOW" in codes

    def test_no_internal_nofollow_no_issue(self):
        page = _page(internal_nofollow_count=0)
        codes = _codes(check_page(page))
        assert "INTERNAL_NOFOLLOW" not in codes


# ---------------------------------------------------------------------------
# New check: PAGE_SIZE_LARGE (impact 5)
# ---------------------------------------------------------------------------

class TestPageSizeLarge:
    def test_page_over_default_threshold_emits_issue(self):
        # Default threshold is 300 KB
        page = _page(response_size_bytes=310 * 1024)
        codes = _codes(check_page(page))
        assert "PAGE_SIZE_LARGE" in codes

    def test_page_exactly_at_default_threshold_no_issue(self):
        page = _page(response_size_bytes=300 * 1024)
        codes = _codes(check_page(page))
        assert "PAGE_SIZE_LARGE" not in codes

    def test_page_under_default_threshold_no_issue(self):
        page = _page(response_size_bytes=150 * 1024)
        codes = _codes(check_page(page))
        assert "PAGE_SIZE_LARGE" not in codes

    def test_custom_threshold_respected(self):
        page = _page(response_size_bytes=200 * 1024)
        # Under default 300 KB threshold — no issue
        assert "PAGE_SIZE_LARGE" not in _codes(check_page(page))
        # Over custom 150 KB threshold — issue emitted
        assert "PAGE_SIZE_LARGE" in _codes(check_page(page, page_size_limit_kb=150))

    def test_page_size_includes_bytes_and_limit_in_extra(self):
        size = 400 * 1024
        page = _page(response_size_bytes=size)
        issues = check_page(page)
        issue = next(i for i in issues if i.code == "PAGE_SIZE_LARGE")
        assert issue.extra["size_bytes"] == size
        assert issue.extra["limit_kb"] == 300


# ---------------------------------------------------------------------------
# Bug fix: ORPHAN_PAGE (links tracked but never cross-referenced)
# ---------------------------------------------------------------------------

class TestOrphanPage:
    def test_page_with_no_inbound_links_is_orphan(self):
        home = _page(url="https://example.com/", links=[
            ParsedLink(url="https://example.com/about", text="About", is_internal=True),
        ])
        about = _page(url="https://example.com/about", links=[])
        hidden = _page(url="https://example.com/hidden", links=[])
        issues = check_cross_page([home, about, hidden], start_url="https://example.com/")
        orphan_urls = [i.page_url for i in issues if i.code == "ORPHAN_PAGE"]
        assert "https://example.com/hidden" in orphan_urls
        assert "https://example.com/about" not in orphan_urls

    def test_homepage_not_flagged_as_orphan(self):
        home = _page(url="https://example.com/", links=[])
        issues = check_cross_page([home], start_url="https://example.com/")
        assert not any(i.code == "ORPHAN_PAGE" for i in issues)

    def test_page_linked_from_another_not_orphan(self):
        home = _page(url="https://example.com/", links=[
            ParsedLink(url="https://example.com/about", text="About", is_internal=True),
        ])
        about = _page(url="https://example.com/about", links=[])
        issues = check_cross_page([home, about], start_url="https://example.com/")
        assert not any(i.code == "ORPHAN_PAGE" and i.page_url == "https://example.com/about"
                       for i in issues)

    # ── O1: absence is only decidable over a complete link graph (P31) ──────
    # Fixture mirrors the real livingsystems.ca case: /training-2/ is a
    # WordPress Page carrying every inbound link to the /training/… items, and
    # a partial scan of five custom post types never fetched it. The full crawl
    # flagged 0 of 8 items; the partial scan flagged 8 of 8.
    # Spec: docs/functional-specification.md §4.4 (ORPHAN_PAGE)

    @staticmethod
    def _training_site(include_hub: bool):
        """The item pages, with or without the hub page that links to them."""
        home = _page(url="https://example.com/", links=[
            ParsedLink(url="https://example.com/training-2",
                       text="Training", is_internal=True),
        ])
        hub = _page(url="https://example.com/training-2", links=[
            ParsedLink(url="https://example.com/training/seminar",
                       text="Application Seminar", is_internal=True),
            ParsedLink(url="https://example.com/training/intro",
                       text="Intro Lunch & Learn", is_internal=True),
        ])
        items = [
            _page(url="https://example.com/training/seminar", links=[]),
            _page(url="https://example.com/training/intro", links=[]),
        ]
        return [home] + ([hub] if include_hub else []) + items

    def test_o1_1_no_orphans_when_link_graph_incomplete(self):
        """A page linked only from an out-of-scope page is not flagged."""
        # The hub is out of scope, so its two links are unobservable.
        pages = self._training_site(include_hub=False)
        issues = check_cross_page(pages, start_url="https://example.com/",
                                  link_graph_complete=False)
        assert not any(i.code == "ORPHAN_PAGE" for i in issues)

    def test_o1_1_same_pages_are_flagged_when_graph_claimed_complete(self):
        """Control: without the gate these very pages DO get flagged, so the
        test above is proving the gate and not an inert fixture."""
        pages = self._training_site(include_hub=False)
        issues = check_cross_page(pages, start_url="https://example.com/",
                                  link_graph_complete=True)
        orphans = {i.page_url for i in issues if i.code == "ORPHAN_PAGE"}
        assert orphans == {"https://example.com/training/seminar",
                           "https://example.com/training/intro"}

    def test_o1_2_genuine_orphan_still_flagged_when_graph_complete(self):
        """Adversarial: the gate must not amount to disabling the check. With
        the hub present, the linked items clear and a truly unlinked page does
        not."""
        pages = self._training_site(include_hub=True)
        pages.append(_page(url="https://example.com/hidden", links=[]))
        issues = check_cross_page(pages, start_url="https://example.com/",
                                  link_graph_complete=True)
        orphans = {i.page_url for i in issues if i.code == "ORPHAN_PAGE"}
        assert orphans == {"https://example.com/hidden"}

    def test_o1_2_default_is_complete_so_existing_callers_are_unchanged(self):
        """The parameter defaults to True — omitting it keeps the old behaviour."""
        pages = self._training_site(include_hub=True)
        pages.append(_page(url="https://example.com/hidden", links=[]))
        with_default = {i.page_url for i in check_cross_page(
            pages, start_url="https://example.com/") if i.code == "ORPHAN_PAGE"}
        assert with_default == {"https://example.com/hidden"}

    def test_o1_1_gate_suppresses_only_orphan_page(self):
        """The gate is scoped to ORPHAN_PAGE — other cross-page checks still run
        on a partial crawl, where they remain sound (P13: a guard must cover
        exactly the steps it means to).

        Asserts on a code emitted AFTER the gate. TITLE_DUPLICATE would prove
        nothing: it is emitted well before the gate, so no widening of that `if`
        could ever suppress it, and the test would pass against the very defect
        it names. ANALYTICS_ID_INCONSISTENT comes from
        `_check_analytics_consistency`, which runs after the orphan block.
        """
        tagged = _page(url="https://example.com/a", links=[])
        tagged.analytics_tags = [{"type": "ga4", "id": "G-AAA111BBB"}]
        untagged = _page(url="https://example.com/b", links=[])
        untagged.analytics_tags = []
        codes = {i.code for i in check_cross_page(
            [tagged, untagged], start_url="https://example.com/",
            link_graph_complete=False)}
        assert "ORPHAN_PAGE" not in codes
        assert "ANALYTICS_ID_INCONSISTENT" in codes, (
            "post-gate cross-page checks must still run on a partial crawl")

    def test_o1_1_links_are_read_from_every_page_not_just_html_pages(self):
        """A page failing the html_pages filter (no title/meta/h1) still carries
        real anchors. If its links are dropped from the graph, the pages it
        links to are invented as orphans on an otherwise complete crawl — the
        exact inference the gate exists to prevent, arriving by another door."""
        home = _page(url="https://example.com/", links=[])
        # Bare page: no title, no meta, no h1 — excluded from `pages`, but its
        # anchor is real and the crawler fetched it.
        bare = _page(url="https://example.com/bare", title=None,
                     meta_description=None, h1_tags=[], links=[
                         ParsedLink(url="https://example.com/target",
                                    text="Target", is_internal=True),
                     ])
        target = _page(url="https://example.com/target", links=[])
        issues = check_cross_page([home, target], start_url="https://example.com/",
                                  link_source_pages=[home, bare, target])
        orphans = {i.page_url for i in issues if i.code == "ORPHAN_PAGE"}
        assert "https://example.com/target" not in orphans

    def test_o1_1_link_sources_default_to_the_candidate_pages(self):
        """Control: omitting link_source_pages keeps the old single-set
        behaviour, so the wider set is opt-in and existing callers are safe."""
        home = _page(url="https://example.com/", links=[])
        target = _page(url="https://example.com/target", links=[])
        orphans = {i.page_url for i in check_cross_page(
            [home, target], start_url="https://example.com/")
            if i.code == "ORPHAN_PAGE"}
        assert orphans == {"https://example.com/target"}


# ---------------------------------------------------------------------------
# Bug fix: INTERNAL_REDIRECT_301 (was emitting REDIRECT_301 for all 301s)
# ---------------------------------------------------------------------------

class TestInternalRedirect301:
    def test_internal_301_emits_internal_redirect(self):
        issues = issues_for_redirect(
            "https://example.com/old",
            301,
            ["https://example.com/new"],
            final_url="https://example.com/new",
            base_url="https://example.com/",
        )
        codes = _codes(issues)
        assert "INTERNAL_REDIRECT_301" in codes
        assert "REDIRECT_301" not in codes

    def test_external_301_emits_redirect_301(self):
        issues = issues_for_redirect(
            "https://other.com/page",
            301,
            ["https://other.com/final"],
            final_url="https://other.com/final",
            base_url="https://example.com/",
        )
        codes = _codes(issues)
        assert "REDIRECT_301" in codes
        assert "INTERNAL_REDIRECT_301" not in codes

    def test_no_base_url_falls_back_to_redirect_301(self):
        issues = issues_for_redirect(
            "https://example.com/old",
            301,
            ["https://example.com/new"],
            final_url="https://example.com/new",
        )
        codes = _codes(issues)
        assert "REDIRECT_301" in codes
        assert "INTERNAL_REDIRECT_301" not in codes


# ---------------------------------------------------------------------------
# v1.6 new check: LANG_MISSING (impact 6)
# ---------------------------------------------------------------------------

class TestLangMissing:
    def test_no_lang_attr_emits_issue(self):
        page = _page(lang_attr=None)
        codes = _codes(check_page(page))
        assert "LANG_MISSING" in codes

    def test_empty_lang_attr_emits_issue(self):
        page = _page(lang_attr="")
        codes = _codes(check_page(page))
        assert "LANG_MISSING" in codes

    def test_lang_en_no_issue(self):
        page = _page(lang_attr="en")
        codes = _codes(check_page(page))
        assert "LANG_MISSING" not in codes

    def test_lang_fr_no_issue(self):
        page = _page(lang_attr="fr")
        codes = _codes(check_page(page))
        assert "LANG_MISSING" not in codes

    def test_lang_missing_not_emitted_on_noindex_page(self):
        page = _page(lang_attr=None, is_indexable=False)
        codes = _codes(check_page(page))
        assert "LANG_MISSING" not in codes

    def test_lang_missing_is_metadata_category(self):
        page = _page(lang_attr=None)
        issues = check_page(page)
        issue = next((i for i in issues if i.code == "LANG_MISSING"), None)
        assert issue is not None
        assert issue.category == "metadata"
        assert issue.severity == "info"  # R3: Google ignores lang attr (impact 2 → info)


# ---------------------------------------------------------------------------
# v1.6 new check: TITLE_H1_MISMATCH (impact 6)
# ---------------------------------------------------------------------------

class TestTitleH1Mismatch:
    def test_completely_different_words_emits_issue(self):
        page = _page(
            title="Contact Our Team Today",
            h1_tags=["Donate Now to Help Animals"],
        )
        codes = _codes(check_page(page))
        assert "TITLE_H1_MISMATCH" in codes

    def test_matching_words_no_issue(self):
        page = _page(
            title="Counselling Services | Living Systems",
            h1_tags=["Counselling Services"],
        )
        codes = _codes(check_page(page))
        assert "TITLE_H1_MISMATCH" not in codes

    def test_site_name_suffix_stripped_before_compare(self):
        # "About Us | My Charity" vs "About Us" — should match after suffix stripping
        page = _page(
            title="About Us | My Charity",
            h1_tags=["About Us"],
        )
        codes = _codes(check_page(page))
        assert "TITLE_H1_MISMATCH" not in codes

    def test_partial_word_overlap_no_issue(self):
        page = _page(
            title="Our Counselling Programs",
            h1_tags=["Counselling and Support Services"],
        )
        codes = _codes(check_page(page))
        assert "TITLE_H1_MISMATCH" not in codes

    def test_no_title_no_mismatch_emitted(self):
        page = _page(title=None, h1_tags=["Some Heading"])
        codes = _codes(check_page(page))
        assert "TITLE_H1_MISMATCH" not in codes

    def test_no_h1_no_mismatch_emitted(self):
        page = _page(title="Some Title Here", h1_tags=[])
        codes = _codes(check_page(page))
        assert "TITLE_H1_MISMATCH" not in codes

    def test_mismatch_includes_title_and_h1_in_extra(self):
        page = _page(
            title="Contact Our Team Today",
            h1_tags=["Donate Now to Help Animals"],
        )
        issues = check_page(page)
        issue = next((i for i in issues if i.code == "TITLE_H1_MISMATCH"), None)
        assert issue is not None
        assert "title" in issue.extra
        assert "h1" in issue.extra

    def test_mismatch_not_emitted_on_noindex_page(self):
        page = _page(
            title="Contact Our Team Today",
            h1_tags=["Donate Now to Help Animals"],
            is_indexable=False,
        )
        codes = _codes(check_page(page))
        assert "TITLE_H1_MISMATCH" not in codes

    def test_emdash_separator_stripped_before_compare(self):
        # Yoast uses em-dash (—) as separator; "Topic — Site Name" vs "Topic"
        page = _page(
            title="Bowen Family Systems Theory — Living Systems",
            h1_tags=["Bowen Family Systems Theory"],
        )
        codes = _codes(check_page(page))
        assert "TITLE_H1_MISMATCH" not in codes

    def test_title_matches_h2_suppresses_mismatch(self):
        # Theme injects parent-page title as H1; real content heading is H2
        # e.g. title="Bowen Theory Training", H1="Clinical Internship Programs",
        #      H2="Bowen Theory Training and Therapy"
        page = _page(
            title="Bowen Theory Training Program",
            h1_tags=["Clinical Internship Programs"],
            headings_outline=[
                {"level": 1, "text": "Clinical Internship Programs"},
                {"level": 2, "text": "Bowen Theory Training Program Details"},
            ],
        )
        codes = _codes(check_page(page))
        assert "TITLE_H1_MISMATCH" not in codes

    def test_title_no_h2_match_still_emits_mismatch(self):
        # H1 doesn't match title AND no H2 matches either — real mismatch
        page = _page(
            title="Contact Our Team Today",
            h1_tags=["Donate Now to Help Animals"],
            headings_outline=[
                {"level": 1, "text": "Donate Now to Help Animals"},
                {"level": 2, "text": "Why Donate Matters"},
            ],
        )
        codes = _codes(check_page(page))
        assert "TITLE_H1_MISMATCH" in codes


class TestSuppressBannerH1:
    def test_single_h1_banner_not_removed(self):
        # When there is only ONE H1 (even if it's a banner), it should NOT be
        # removed — removing the only H1 just creates a confusing H1_MISSING.
        # The mismatch is flagged instead.
        page = _page(
            title="Bowen Family Systems Theory Training",
            h1_tags=["Clinical Internship Programs"],
        )
        codes = _codes(check_page(page, suppress_banner_h1=True))
        assert "H1_MISSING" not in codes
        assert "TITLE_H1_MISMATCH" in codes

    def test_banner_plus_content_h1_no_missing(self):
        # Two H1s where both mismatch the title — banner (first) is removed,
        # content H1 (second) is kept.  No H1_MISSING.
        page = _page(
            title="Spring 2024 Conference",
            h1_tags=["Conferences & Recordings", "Reactivity & Relationships"],
            headings_outline=[
                {"level": 1, "text": "Conferences & Recordings"},
                {"level": 1, "text": "Reactivity & Relationships"},
            ],
        )
        codes = _codes(check_page(page, suppress_banner_h1=True))
        assert "H1_MISSING" not in codes
        assert "H1_MULTIPLE" not in codes

    def test_content_h1_kept_banner_h1_removed(self):
        # Page has both a banner H1 and a real content H1 — only banner removed
        page = _page(
            title="Bowen Family Systems Theory Training",
            h1_tags=["Clinical Internship Programs", "Bowen Family Systems Theory Training"],
            headings_outline=[
                {"level": 1, "text": "Clinical Internship Programs"},
                {"level": 1, "text": "Bowen Family Systems Theory Training"},
            ],
        )
        codes = _codes(check_page(page, suppress_banner_h1=True))
        # Banner removed, content H1 remains — no H1_MISSING, no H1_MULTIPLE, no mismatch
        assert "H1_MISSING" not in codes
        assert "H1_MULTIPLE" not in codes
        assert "TITLE_H1_MISMATCH" not in codes

    def test_banner_class_triggers_removal(self):
        # First H1 has a theme banner class (entry-title) — removed even if
        # we can't compare title words (both share words here, but class wins)
        page = _page(
            title="Conferences & Recordings",
            h1_tags=["Conferences & Recordings", "Spring 2024 Conference"],
            headings_outline=[
                {"level": 1, "text": "Conferences & Recordings", "classes": "entry-title"},
                {"level": 1, "text": "Spring 2024 Conference"},
            ],
        )
        codes = _codes(check_page(page, suppress_banner_h1=True))
        assert "H1_MULTIPLE" not in codes
        assert "H1_MISSING" not in codes

    def test_flag_off_banner_h1_still_triggers_mismatch(self):
        # Without the flag, the parent-page banner H1 does cause a mismatch
        page = _page(
            title="Bowen Family Systems Theory Training",
            h1_tags=["Clinical Internship Programs"],
        )
        # No H2 match either, so H2 fallback doesn't save it
        codes = _codes(check_page(page, suppress_banner_h1=False))
        assert "TITLE_H1_MISMATCH" in codes

    def test_two_char_word_included_in_sig_words(self):
        # "HR" and "IT" (len==2) should be treated as significant words
        page = _page(
            title="HR and IT Department Services",
            h1_tags=["HR Services"],
        )
        codes = _codes(check_page(page))
        assert "TITLE_H1_MISMATCH" not in codes


# ---------------------------------------------------------------------------
# v1.6 new check: CANONICAL_SELF_MISSING (impact 5)
# ---------------------------------------------------------------------------

class TestCanonicalSelfMissing:
    def test_indexable_page_with_no_canonical_emits_info(self):
        page = _page(canonical_url=None, is_indexable=True)
        codes = _codes(check_page(page))
        assert "CANONICAL_SELF_MISSING" in codes

    def test_page_with_canonical_no_issue(self):
        page = _page(canonical_url="https://example.com/page", is_indexable=True)
        codes = _codes(check_page(page))
        assert "CANONICAL_SELF_MISSING" not in codes

    def test_noindex_page_not_flagged(self):
        page = _page(canonical_url=None, is_indexable=False)
        codes = _codes(check_page(page))
        assert "CANONICAL_SELF_MISSING" not in codes

    def test_canonical_self_missing_is_info_severity(self):
        page = _page(canonical_url=None, is_indexable=True)
        issues = check_page(page)
        issue = next((i for i in issues if i.code == "CANONICAL_SELF_MISSING"), None)
        assert issue is not None
        assert issue.severity == "info"
        assert issue.category == "metadata"


# ---------------------------------------------------------------------------
# check_asset: IMG_OVERSIZED
# ---------------------------------------------------------------------------

def _image_result(url: str, size_bytes: int, content_type: str = "image/jpeg") -> FetchResult:
    return FetchResult(
        url=url,
        final_url=url,
        status_code=200,
        content_type=content_type,
        headers={"content-length": str(size_bytes)},
    )


class TestImgOversized:
    def test_image_over_200kb_default_emits_warning(self):
        result = _image_result("https://example.com/photo.jpg", 210 * 1024)
        codes = _codes(check_asset(result))
        assert "IMG_OVERSIZED" in codes

    def test_image_exactly_200kb_no_issue(self):
        result = _image_result("https://example.com/photo.jpg", 200 * 1024)
        codes = _codes(check_asset(result))
        assert "IMG_OVERSIZED" not in codes

    def test_image_under_200kb_no_issue(self):
        result = _image_result("https://example.com/photo.jpg", 100 * 1024)
        codes = _codes(check_asset(result))
        assert "IMG_OVERSIZED" not in codes

    def test_custom_threshold_respected(self):
        result = _image_result("https://example.com/photo.jpg", 310 * 1024)
        codes_default = _codes(check_asset(result))
        assert "IMG_OVERSIZED" in codes_default

        result_small = _image_result("https://example.com/photo.jpg", 150 * 1024)
        codes_tight = _codes(check_asset(result_small, img_size_limit_kb=100))
        assert "IMG_OVERSIZED" in codes_tight

        codes_loose = _codes(check_asset(result_small, img_size_limit_kb=200))
        assert "IMG_OVERSIZED" not in codes_loose

    def test_img_oversized_description_includes_threshold(self):
        result = _image_result("https://example.com/photo.jpg", 300 * 1024)
        issues = check_asset(result, img_size_limit_kb=250)
        issue = next((i for i in issues if i.code == "IMG_OVERSIZED"), None)
        assert issue is not None
        assert "250" in issue.description

    def test_pdf_not_flagged_as_img_oversized(self):
        result = FetchResult(
            url="https://example.com/doc.pdf",
            final_url="https://example.com/doc.pdf",
            status_code=200,
            content_type="application/pdf",
            headers={"content-length": str(500 * 1024)},
        )
        codes = _codes(check_asset(result))
        assert "IMG_OVERSIZED" not in codes

    def test_an_explicitly_declared_zero_length_is_an_answer(self):
        """``content-length: 0`` is the server stating a size, so the size
        check ran and passed. Asserting the whole code set, not just the
        absence of IMG_OVERSIZED: as a lone negative this test passed whether
        or not a size had been measured at all, which is the distinction Phase
        8 item 4.4 is about."""
        result = _image_result("https://example.com/photo.jpg", 0)
        assert _codes(check_asset(result)) == []

    def test_an_absent_content_length_is_not_an_answer(self):
        """The case the test above cannot see. No header at all is not a size
        of zero: the check could not run, and says so.
        Full coverage: tests/test_asset_size_is_measured_or_declared.py."""
        result = FetchResult(url="https://example.com/photo.jpg",
                             final_url="https://example.com/photo.jpg",
                             status_code=200, content_type="image/jpeg",
                             headers={})
        assert _codes(check_asset(result)) == ["IMG_SIZE_UNREPORTED"]


# ---------------------------------------------------------------------------
# Issue extra data completeness
# ---------------------------------------------------------------------------

class TestIssueExtraData:
    """Verify all issues include diagnostic data in extra."""

    def test_title_missing_includes_h1(self):
        page = _page(title=None, h1_tags=["My Heading"])
        issues = check_page(page)
        issue = next(i for i in issues if i.code == "TITLE_MISSING")
        assert issue.extra is not None
        assert issue.extra.get("h1") == "My Heading"

    def test_h1_missing_includes_headings_found(self):
        page = _page(h1_tags=[], headings_outline=[
            {"level": 2, "text": "About Us"},
            {"level": 3, "text": "Our Team"},
        ])
        issues = check_page(page)
        issue = next(i for i in issues if i.code == "H1_MISSING")
        assert issue.extra is not None
        assert "headings_found" in issue.extra
        assert len(issue.extra["headings_found"]) == 2

    def test_og_title_missing_includes_title(self):
        page = _page(og_title=None)
        issues = check_page(page)
        issue = next(i for i in issues if i.code == "SOCIAL_PREVIEW_METADATA_MISSING")
        assert issue.extra is not None
        assert issue.extra.get("title") is not None

    def test_url_too_long_includes_length(self):
        long_url = "https://example.com/" + "a" * 200
        issues = check_url_structure(long_url)
        issue = next(i for i in issues if i.code == "URL_TOO_LONG")
        assert issue.extra["length"] > 200
        assert issue.extra["limit"] == 200

    def test_url_uppercase_includes_path(self):
        issues = check_url_structure("https://example.com/About-Us")
        issue = next(i for i in issues if i.code == "URL_UPPERCASE")
        assert issue.extra["path"] == "/About-Us"

    def test_broken_link_404_includes_status(self):
        issue = issue_for_status(404, "https://example.com/gone")
        assert issue is not None
        assert issue.extra["status_code"] == 404

    def test_broken_link_5xx_includes_status(self):
        issue = issue_for_status(502, "https://example.com/error")
        assert issue is not None
        assert issue.extra["status_code"] == 502

    def test_redirect_trailing_slash_includes_from_to(self):
        issues = issues_for_redirect(
            "https://example.com/about",
            301, [], final_url="https://example.com/about/"
        )
        issue = next(i for i in issues if i.code == "REDIRECT_TRAILING_SLASH")
        assert issue.extra["from"] == "https://example.com/about"
        assert issue.extra["to"] == "https://example.com/about/"

    def test_conversational_h2_missing_includes_h2s(self):
        page = _page(headings_outline=[
            {"level": 1, "text": "Main"},
            {"level": 2, "text": "Our Services"},
            {"level": 2, "text": "About Us"},
        ])
        issues = check_page(page)
        issue = next((i for i in issues if i.code == "CONVERSATIONAL_H2_MISSING"), None)
        if issue:
            assert "h2_headings" in issue.extra
            assert "Our Services" in issue.extra["h2_headings"]

    def test_semantic_density_low_includes_breakdown(self):
        page = _page(
            text_to_html_ratio=0.03,
            code_breakdown={
                "html_total_kb": 200.0,
                "text_kb": 6.0,
                "script_kb": 80.0,
                "style_kb": 90.0,
                "svg_kb": 0.0,
                "markup_kb": 24.0,
            },
        )
        issues = check_page(page)
        issue = next(i for i in issues if i.code == "SEMANTIC_DENSITY_LOW")
        assert issue.extra["ratio_pct"] == "3.0%"
        assert "breakdown" in issue.extra
        assert "diagnosis" in issue.extra
        assert issue.extra["breakdown"]["script_kb"] == 80.0


# ---------------------------------------------------------------------------
# Ignored image patterns
# ---------------------------------------------------------------------------

class TestIgnoredImagePatterns:
    def test_matching_pattern_filters_out_image(self):
        page = _page(
            img_missing_alt_count=3,
            img_missing_alt_srcs=[
                "https://example.com/wp-content/uploads/location.svg",
                "https://example.com/wp-content/uploads/call.svg",
                "https://example.com/wp-content/uploads/photo.jpg",
            ],
        )
        issues = check_page(page, ignored_image_patterns=["/location.svg", "/call.svg"])
        alt_issue = next((i for i in issues if i.code == "IMG_ALT_MISSING"), None)
        assert alt_issue is not None
        # Only photo.jpg should remain
        assert alt_issue.extra["missing_alt_count"] == 1
        assert "photo.jpg" in alt_issue.extra["img_missing_alt_srcs"][0]

    def test_all_images_filtered_no_issue(self):
        page = _page(
            img_missing_alt_count=2,
            img_missing_alt_srcs=[
                "https://example.com/wp-content/uploads/location.svg",
                "https://example.com/wp-content/uploads/call.svg",
            ],
        )
        issues = check_page(page, ignored_image_patterns=[".svg"])
        codes = _codes(issues)
        assert "IMG_ALT_MISSING" not in codes

    def test_no_pattern_no_filtering(self):
        page = _page(img_missing_alt_count=2)
        issues = check_page(page)
        codes = _codes(issues)
        assert "IMG_ALT_MISSING" in codes


# ---------------------------------------------------------------------------
# Banner H1 CSS class detection
# ---------------------------------------------------------------------------

class TestBannerH1CssClass:
    def test_entry_title_class_triggers_removal(self):
        page = _page(
            title="Spring Conference",
            h1_tags=["Conferences", "Spring Conference"],
            headings_outline=[
                {"level": 1, "text": "Conferences", "classes": "entry-title"},
                {"level": 1, "text": "Spring Conference"},
            ],
        )
        codes = _codes(check_page(page, suppress_banner_h1=True))
        assert "H1_MULTIPLE" not in codes
        assert "H1_MISSING" not in codes

    def test_page_header_class_triggers_removal(self):
        page = _page(
            title="About Us",
            h1_tags=["Navigation Title", "About Us"],
            headings_outline=[
                {"level": 1, "text": "Navigation Title", "classes": "page-header"},
                {"level": 1, "text": "About Us"},
            ],
        )
        codes = _codes(check_page(page, suppress_banner_h1=True))
        assert "H1_MULTIPLE" not in codes

    def test_no_banner_class_uses_mismatch_logic(self):
        # First H1 has no banner class but mismatches title — still removed
        page = _page(
            title="About Us",
            h1_tags=["Completely Different", "About Us"],
            headings_outline=[
                {"level": 1, "text": "Completely Different"},
                {"level": 1, "text": "About Us"},
            ],
        )
        codes = _codes(check_page(page, suppress_banner_h1=True))
        assert "H1_MULTIPLE" not in codes

    # ── Adversarial (QA audit V1 / Cycle J) ────────────────────────────────
    def test_null_css_classes_in_heading_outline_does_not_crash(self):
        """V1: Outline entry has classes=None (key present, value None).
        .get('classes', '') returns None, not '', so re.search(None) crashes
        with TypeError: expected string or bytes-like object."""
        page = _page(
            title="Mismatch Title",
            h1_tags=["Banner Title", "Content Title"],
            headings_outline=[
                {"level": 1, "text": "Banner Title", "classes": None},
                {"level": 1, "text": "Content Title", "classes": ""},
            ],
        )
        issues = check_page(page, suppress_banner_h1=True)
        assert isinstance(issues, list)  # no TypeError

    def test_missing_classes_key_in_heading_outline_does_not_crash(self):
        """V1 corollary: Outline entry omits the 'classes' key entirely.
        Sanity check that the default branch of `.get()` still works."""
        page = _page(
            title="Mismatch Title",
            h1_tags=["Banner Title", "Content Title"],
            headings_outline=[
                {"level": 1, "text": "Banner Title"},  # no classes key
                {"level": 1, "text": "Content Title"},
            ],
        )
        issues = check_page(page, suppress_banner_h1=True)
        assert isinstance(issues, list)


# ---------------------------------------------------------------------------
# OG Image checks
# ---------------------------------------------------------------------------

class TestOgImageMissing:
    def test_og_image_missing_emits_info(self):
        page = _page(og_image=None)
        issues = check_page(page)
        soc = [i for i in issues if i.code == "SOCIAL_PREVIEW_METADATA_MISSING"]
        assert len(soc) == 1
        assert soc[0].severity == "info"
        assert "og:image" in soc[0].extra["missing_tags"]

    def test_og_image_present_no_issue(self):
        page = _page(og_image="https://example.com/img.jpg")
        codes = _codes(check_page(page))
        assert "SOCIAL_PREVIEW_METADATA_MISSING" not in codes

    def test_og_image_empty_string_emits(self):
        page = _page(og_image="")
        codes = _codes(check_page(page))
        assert "SOCIAL_PREVIEW_METADATA_MISSING" in codes


# ---------------------------------------------------------------------------
# Twitter Card checks
# ---------------------------------------------------------------------------

class TestTwitterCardMissing:
    def test_twitter_card_missing_emits_info(self):
        page = _page(twitter_card=None)
        issues = check_page(page)
        soc = [i for i in issues if i.code == "SOCIAL_PREVIEW_METADATA_MISSING"]
        assert len(soc) == 1
        assert soc[0].severity == "info"
        assert "twitter:card" in soc[0].extra["missing_tags"]

    def test_twitter_card_present_no_issue(self):
        page = _page(twitter_card="summary_large_image")
        codes = _codes(check_page(page))
        assert "SOCIAL_PREVIEW_METADATA_MISSING" not in codes

    def test_twitter_card_empty_string_emits(self):
        page = _page(twitter_card="")
        codes = _codes(check_page(page))
        assert "SOCIAL_PREVIEW_METADATA_MISSING" in codes


# ---------------------------------------------------------------------------
# Content Stale checks
# ---------------------------------------------------------------------------

class TestContentStale:
    def test_stale_content_emits_info(self):
        """Page with last_modified > 365 days ago should emit CONTENT_STALE."""
        from email.utils import format_datetime
        from datetime import datetime, timezone, timedelta
        old_date = datetime.now(timezone.utc) - timedelta(days=730)
        page = _page(last_modified=format_datetime(old_date))
        issues = check_page(page)
        stale_issues = [i for i in issues if i.code == "CONTENT_STALE"]
        assert len(stale_issues) == 1
        assert stale_issues[0].severity == "info"
        assert stale_issues[0].extra["age_days"] >= 729

    def test_recent_content_no_issue(self):
        """Page modified recently should not emit CONTENT_STALE."""
        from email.utils import format_datetime
        from datetime import datetime, timezone, timedelta
        recent_date = datetime.now(timezone.utc) - timedelta(days=30)
        page = _page(last_modified=format_datetime(recent_date))
        codes = _codes(check_page(page))
        assert "CONTENT_STALE" not in codes

    def test_no_last_modified_no_issue(self):
        """Page with no last_modified header should not emit CONTENT_STALE."""
        page = _page(last_modified=None)
        codes = _codes(check_page(page))
        assert "CONTENT_STALE" not in codes

    def test_malformed_date_no_crash(self):
        """Malformed last_modified date should not crash or emit issue."""
        page = _page(last_modified="not-a-valid-date")
        codes = _codes(check_page(page))
        assert "CONTENT_STALE" not in codes


# ---------------------------------------------------------------------------
# Phase 3: ANCHOR_TEXT_GENERIC
# ---------------------------------------------------------------------------

class TestAnchorTextGeneric:
    def test_generic_anchor_emits_warning(self):
        """Page with link text 'click here' should emit ANCHOR_TEXT_GENERIC."""
        page = _page(links=[
            ParsedLink(url="https://example.com/donate", text="click here", is_internal=True),
        ])
        issues = check_page(page)
        codes = _codes(issues)
        assert "ANCHOR_TEXT_GENERIC" in codes
        issue = next(i for i in issues if i.code == "ANCHOR_TEXT_GENERIC")
        assert issue.severity == "info"  # R3: descriptive-anchor effect small (impact 2 → info)
        assert issue.extra["count"] == 1
        assert issue.extra["examples"][0]["text"] == "click here"

    def test_normal_anchor_no_issue(self):
        """Page with descriptive link text should NOT emit ANCHOR_TEXT_GENERIC."""
        page = _page(links=[
            ParsedLink(url="https://example.com/services", text="View our services", is_internal=True),
        ])
        codes = _codes(check_page(page))
        assert "ANCHOR_TEXT_GENERIC" not in codes

    def test_generic_case_insensitive(self):
        """'Read More' (capitalized) should match generic anchor text."""
        page = _page(links=[
            ParsedLink(url="https://example.com/blog", text="Read More", is_internal=True),
        ])
        codes = _codes(check_page(page))
        assert "ANCHOR_TEXT_GENERIC" in codes

    def test_no_links_no_issue(self):
        """Page with empty links list should not emit ANCHOR_TEXT_GENERIC."""
        page = _page(links=[])
        codes = _codes(check_page(page))
        assert "ANCHOR_TEXT_GENERIC" not in codes

    def test_multiple_generic_links_counted(self):
        """Multiple generic links should be counted and limited to 5 examples."""
        page = _page(links=[
            ParsedLink(url=f"https://example.com/{i}", text="click here", is_internal=True)
            for i in range(7)
        ])
        issues = check_page(page)
        issue = next(i for i in issues if i.code == "ANCHOR_TEXT_GENERIC")
        assert issue.extra["count"] == 7
        assert len(issue.extra["examples"]) == 5  # capped at 5

    def test_noindex_page_skips_generic_anchor_check(self):
        """Noindex pages should not be checked for generic anchor text."""
        page = _page(
            is_indexable=False,
            links=[ParsedLink(url="https://example.com/donate", text="click here", is_internal=True)],
        )
        codes = _codes(check_page(page))
        assert "ANCHOR_TEXT_GENERIC" not in codes


# ---------------------------------------------------------------------------
# Phase 3: HEADING_EMPTY
# ---------------------------------------------------------------------------

class TestHeadingEmpty:
    def test_empty_heading_emits(self):
        """Heading with empty text should emit HEADING_EMPTY."""
        page = _page(
            h1_tags=["Main Heading"],
            headings_outline=[
                {"level": 1, "text": "Main Heading"},
                {"level": 2, "text": ""},
            ],
        )
        issues = check_page(page)
        codes = _codes(issues)
        assert "HEADING_EMPTY" in codes
        issue = next(i for i in issues if i.code == "HEADING_EMPTY")
        assert issue.severity == "info"  # R3: cosmetic template junk (impact 1 → info)
        assert "H2" in issue.extra["empty_levels"]

    def test_whitespace_heading_emits(self):
        """Heading with only whitespace should emit HEADING_EMPTY."""
        page = _page(
            h1_tags=["Main Heading"],
            headings_outline=[
                {"level": 1, "text": "Main Heading"},
                {"level": 3, "text": "   "},
            ],
        )
        codes = _codes(check_page(page))
        assert "HEADING_EMPTY" in codes

    def test_normal_headings_no_issue(self):
        """Normal headings with text should NOT emit HEADING_EMPTY."""
        page = _page(
            h1_tags=["Main Heading"],
            headings_outline=[
                {"level": 1, "text": "Main Heading"},
                {"level": 2, "text": "Sub Heading"},
                {"level": 3, "text": "Sub Sub Heading"},
            ],
        )
        codes = _codes(check_page(page))
        assert "HEADING_EMPTY" not in codes

    def test_multiple_empty_headings_all_listed(self):
        """Multiple empty headings should all be listed in extra."""
        page = _page(
            h1_tags=["Main Heading"],
            headings_outline=[
                {"level": 1, "text": "Main Heading"},
                {"level": 2, "text": ""},
                {"level": 3, "text": ""},
            ],
        )
        issues = check_page(page)
        issue = next(i for i in issues if i.code == "HEADING_EMPTY")
        assert len(issue.extra["empty_levels"]) == 2
        assert "H2" in issue.extra["empty_levels"]
        assert "H3" in issue.extra["empty_levels"]


# ---------------------------------------------------------------------------
# Fixability tagging (Step 5a)
# ---------------------------------------------------------------------------

_VALID_FIXABILITIES = {"wp_fixable", "content_edit", "developer_needed"}


class TestFixabilityTagging:
    """Tests for fixability field on issues."""

    def test_every_issue_has_fixability(self):
        """Every code in the catalogue should produce an issue with a valid fixability value."""
        for code in _CATALOGUE:
            issue = make_issue(code, page_url="https://example.com/test")
            assert issue.fixability in _VALID_FIXABILITIES, (
                f"{code} has invalid fixability: {issue.fixability!r}"
            )

    def test_wp_fixable_codes(self):
        """Key WordPress-fixable codes should have fixability='wp_fixable'."""
        wp_codes = [
            "TITLE_MISSING", "TITLE_TOO_SHORT", "TITLE_TOO_LONG",
            "META_DESC_MISSING", "META_DESC_TOO_SHORT", "META_DESC_TOO_LONG",
            "NOINDEX_META", "NOT_IN_SITEMAP",
            "TITLE_H1_MISMATCH",
            "BROKEN_LINK_404", "BROKEN_LINK_410",  # BROKEN_LINK_5XX -> content_edit (audit R5)
            "IMG_ALT_MISSING", "IMG_ALT_TOO_SHORT", "IMG_ALT_TOO_LONG",
            "IMG_ALT_GENERIC", "IMG_ALT_DUP_FILENAME",
        ]
        for code in wp_codes:
            issue = make_issue(code, page_url="https://example.com/test")
            assert issue.fixability == "wp_fixable", (
                f"{code} expected wp_fixable, got {issue.fixability!r}"
            )

    def test_content_edit_codes(self):
        """Key content-edit codes should have fixability='content_edit'."""
        content_codes = [
            "H1_MISSING", "H1_MULTIPLE", "HEADING_SKIP", "HEADING_EMPTY",
            "THIN_CONTENT", "LINK_EMPTY_ANCHOR", "ANCHOR_TEXT_GENERIC",
            "TITLE_DUPLICATE", "META_DESC_DUPLICATE", "SOCIAL_PREVIEW_METADATA_MISSING",
            "CONVERSATIONAL_H2_MISSING",
            "LLMS_TXT_MISSING", "LLMS_TXT_INVALID",
            "DOCUMENT_PROPS_MISSING",
            # audit R5: reclassified from their old (wrong) fixability
            "BROKEN_LINK_5XX", "ORPHAN_PAGE",
            "IMG_OVERSIZED", "IMG_FORMAT_LEGACY", "IMG_POOR_COMPRESSION",
            "IMG_OVERSCALED", "IMG_ALT_MISUSED",
        ]
        for code in content_codes:
            issue = make_issue(code, page_url="https://example.com/test")
            assert issue.fixability == "content_edit", (
                f"{code} expected content_edit, got {issue.fixability!r}"
            )

    def test_developer_needed_codes(self):
        """Key developer-needed codes should have fixability='developer_needed'."""
        dev_codes = [
            "HTTP_PAGE", "REDIRECT_LOOP", "REDIRECT_CHAIN", "REDIRECT_302",
            "ROBOTS_BLOCKED", "MIXED_CONTENT", "MISSING_HSTS",
            "CANONICAL_MISSING", "CANONICAL_EXTERNAL",
            "PAGE_TIMEOUT", "PAGE_SIZE_LARGE",
            "INTERNAL_NOFOLLOW",  # ORPHAN_PAGE -> content_edit (audit R5)
            "SEMANTIC_DENSITY_LOW", "JSON_LD_MISSING",
            "IMG_BROKEN", "IMG_SLOW_LOAD", "IMG_NO_SRCSET", "IMG_DUPLICATE_CONTENT",
        ]
        for code in dev_codes:
            issue = make_issue(code, page_url="https://example.com/test")
            assert issue.fixability == "developer_needed", (
                f"{code} expected developer_needed, got {issue.fixability!r}"
            )


# ---------------------------------------------------------------------------
# Adversarial Boundaries — AI Readiness Domain (QA Audit / Cycle L)
# ---------------------------------------------------------------------------
# Per docs/pending/2026-05-28_adversarial-audit-ai-readiness.md.
# These four cases probe the GEO/ai_readiness helpers extracted in Cycle K
# for brittle assumptions that the parser may not honour in the wild.

class TestAiReadinessAdversarial:
    def test_statistics_none_heading_text_does_not_crash(self):
        """V1: heading-outline entry has text=None. .get('text', '') returns
        None (key present), and " ".join([None, ...]) crashes with TypeError."""
        from api.crawler.checkers.ai_readiness import _count_statistics
        page = _page(headings_outline=[{"level": 2, "text": None}])
        count = _count_statistics("Some intro text", [], page)
        assert isinstance(count, int)

    def test_answer_signal_case_insensitivity_bug(self):
        """V2: _ANSWER_SIGNAL_RE uses re.I, which destroys the [A-Z]
        capitalisation requirement on the definition sub-pattern. A
        lowercase 'dog is a good boy' must NOT match; the original
        sentence-case 'Photosynthesis is a process used by plants' must."""
        from api.crawler.checkers.ai_readiness import _has_answer_signal
        text_that_should_fail = "dog is a good boy"
        assert _has_answer_signal(text_that_should_fail) is False
        text_that_should_pass = "Photosynthesis is a process used by plants"
        assert _has_answer_signal(text_that_should_pass) is True

    def test_schema_blocks_list_does_not_crash(self):
        """V3: JSON-LD allows the root @graph to be a list-of-objects.
        b.get('@type') on a list raises AttributeError, killing the crawl."""
        from api.crawler.checkers.ai_readiness import _run_geo_checks
        page = _page(is_indexable=True)
        page.schema_blocks = [[{"@type": "Article"}, {"@type": "Organization"}]]
        issues: list = []
        _run_geo_checks(page, "https://example.com", issues)
        assert isinstance(issues, list)

    def test_external_links_with_whitespace_are_counted(self):
        """V4: parsers sometimes leave leading whitespace on href values
        ('  https://x.com', '\\nhttp://y.com'). startswith('http') returns
        False, silently dropping valid external citations."""
        from api.crawler.checkers.ai_readiness import _count_external_body_links
        links = [
            ParsedLink(url="  https://external.com/article", text="Read", is_internal=False),
            ParsedLink(url="\nhttp://another.com", text="More", is_internal=False),
        ]
        count = _count_external_body_links(links, "https://example.com")
        assert count == 2


# ---------------------------------------------------------------------------
# Adversarial Boundaries — Crawlability Domain (QA Audit / Cycle N)
# ---------------------------------------------------------------------------
# Per docs/pending/2026-05-28_adversarial-audit-crawlability.md.

class TestCrawlabilityAdversarial:
    def test_long_paragraph_count_none_does_not_crash(self):
        """V1: getattr returns None when the attribute exists with an
        explicit None value (parser artifact for malformed data).
        `None > 0` raises TypeError and kills the crawl for that page."""
        from api.crawler.checkers.crawlability import _check_crawlability
        page = _page()
        page.long_paragraph_count = None  # Explicitly None
        issues: list = []
        _check_crawlability(page, issues)
        assert isinstance(issues, list)

    def test_robots_source_case_insensitivity(self):
        """V2: strict `== "header"` lets uppercase/title-case values fall
        through to the else branch and emit NOINDEX_META — the wrong
        diagnosis. Users then look for HTML meta tags when the actual
        cause is an X-Robots-Tag in the server config."""
        from api.crawler.checkers.crawlability import _check_crawlability
        page = _page(is_indexable=False)
        page.robots_source = "HEADER"  # Uppercase
        page.robots_directive = "noindex"
        issues: list = []
        _check_crawlability(page, issues)
        codes = [i.code for i in issues]

        # Should be NOINDEX_HEADER. Pre-fix, this falsely emits NOINDEX_META.
        assert "NOINDEX_HEADER" in codes
        assert "NOINDEX_META" not in codes


# ---------------------------------------------------------------------------
# Adversarial Boundaries — Cross-Page Domain (QA Audit / Cycle O)
# ---------------------------------------------------------------------------
# Per docs/pending/2026-05-28_adversarial-audit-cross-page.md.

class TestCrossPageAdversarial:
    def test_orphan_page_self_link_evasion(self):
        """V1: A genuinely orphan page that happens to link to itself
        (e.g., a 'Back to top' anchor or a logo link to the current URL)
        adds its own URL to the discovered-links bucket and silently
        evades ORPHAN_PAGE detection. A page linking to itself does NOT
        make it discoverable — only links from OTHER pages do."""
        home = _page(url="https://example.com/", links=[
            ParsedLink(url="https://example.com/about", text="About", is_internal=True),
        ])
        about = _page(url="https://example.com/about", links=[])

        # The orphan page only has a link to itself
        orphan = _page(url="https://example.com/orphan", links=[
            ParsedLink(url="https://example.com/orphan", text="Back to top", is_internal=True),
        ])

        issues = check_cross_page([home, about, orphan], start_url="https://example.com/")
        codes = [i.code for i in issues if i.page_url == "https://example.com/orphan"]
        assert "ORPHAN_PAGE" in codes

    def test_duplicate_titles_case_insensitivity(self):
        """V2: 'About Us' and 'ABOUT US' are semantically identical for
        search engines but pre-fix bucketed separately by exact string
        equality, evading TITLE_DUPLICATE detection."""
        pages = [
            _page(url="https://example.com/a", title="About Us"),
            _page(url="https://example.com/b", title="ABOUT US"),
        ]
        issues = check_cross_page(pages)
        codes = [i.code for i in issues]
        assert "TITLE_DUPLICATE" in codes


# ---------------------------------------------------------------------------
# Adversarial Boundaries — Headings Domain (QA Audit / Cycle P)
# ---------------------------------------------------------------------------
# Per docs/pending/2026-05-28_adversarial-audit-headings.md.

class TestHeadingsAdversarial:
    def test_empty_headings_none_value_does_not_crash(self):
        """V1: h.get('text', '') returns None when the key is present
        with an explicit None value (parser artifact for malformed
        heading tags). None.strip() then raises AttributeError and
        crashes the crawl during the empty-headings comprehension."""
        from api.crawler.checkers.headings import _check_headings
        page = _page(headings_outline=[{"level": 2, "text": None}])
        issues: list = []
        _check_headings(page, issues)
        codes = [i.code for i in issues]
        # A None-valued text counts as empty, so HEADING_EMPTY should fire.
        assert "HEADING_EMPTY" in codes

    def test_missing_text_key_does_not_cause_keyerror(self):
        """V2: strict h['text'] bracket access in the H1_MISSING and
        HEADING_SKIP diagnostic comprehensions throws KeyError when the
        parser omits the 'text' key entirely. The author knew the key
        might be missing (the empty-headings check uses .get()) — these
        formatters silently disagree."""
        from api.crawler.checkers.headings import _check_headings
        page = _page(
            h1_tags=[],  # Triggers H1_MISSING
            headings_outline=[
                {"level": 1},  # Missing 'text' key
                {"level": 3, "text": "Skip"}  # Skips from H1 to H3 → HEADING_SKIP
            ]
        )
        issues: list = []
        _check_headings(page, issues)
        assert isinstance(issues, list)


# ---------------------------------------------------------------------------
# Adversarial Boundaries — Images Domain (QA Audit / Cycle Q)
# ---------------------------------------------------------------------------
# Per docs/pending/2026-05-28_adversarial-audit-images-metadata.md.

class TestImagesAdversarial:
    def test_missing_content_type_does_not_crash(self):
        """V1: poorly-configured static asset servers sometimes omit the
        Content-Type header entirely. If the fetcher surfaces that as
        content_type=None, `"pdf" in None` raises TypeError and crashes
        the asset checker. The default is "" but nothing in the type
        system stops None from sneaking through."""
        from api.crawler.checkers.images import check_asset
        from api.crawler.fetcher import FetchResult
        result = FetchResult(
            url="https://example.com/asset",
            final_url="https://example.com/asset",
            status_code=200,
            content_type=None,  # Missing header
            headers={"content-length": "500000"},
        )
        issues = check_asset(result)
        assert isinstance(issues, list)


# ---------------------------------------------------------------------------
# Adversarial Boundaries — Metadata Domain (QA Audit / Cycle Q)
# ---------------------------------------------------------------------------
# Per docs/pending/2026-05-28_adversarial-audit-images-metadata.md.

class TestMetadataAdversarial:
    def test_empty_string_canonical_not_flagged_as_external(self):
        """V2: <link rel="canonical" href=""> yields canonical_url="".
        Pre-fix this passes the `is not None` guard and falls into
        is_same_domain("", url), which returns False, falsely emitting
        CANONICAL_EXTERNAL. The empty-string case is functionally
        equivalent to a missing tag and should hit the missing-canonical
        branch (which fires when the URL has query string params)."""
        from api.crawler.checkers.metadata import _check_canonical
        page = _page(url="https://example.com/page?query=1", canonical_url="")
        issues: list = []
        _check_canonical(page, issues)
        codes = [i.code for i in issues]
        assert "CANONICAL_EXTERNAL" not in codes
        assert "CANONICAL_MISSING" in codes

    def test_whitespace_padded_canonical_not_flagged_as_external(self):
        """V3: '  https://example.com/page  ' (leading/trailing
        whitespace from a sloppy CMS or templater) confuses URL parsing
        in is_same_domain, which then returns False and falsely flags a
        perfectly valid self-referencing canonical as
        CANONICAL_EXTERNAL."""
        from api.crawler.checkers.metadata import _check_canonical
        page = _page(
            url="https://example.com/page",
            canonical_url="  https://example.com/page  "
        )
        issues: list = []
        _check_canonical(page, issues)
        codes = [i.code for i in issues]
        assert "CANONICAL_EXTERNAL" not in codes


# ---------------------------------------------------------------------------
# Adversarial Boundaries — Links Domain (QA Audit / Cycle R)
# ---------------------------------------------------------------------------
# Per docs/pending/2026-05-28_adversarial-audit-links-security.md.

class TestLinksAdversarial:
    def test_two_hop_trailing_slash_redirect_emits_chain(self):
        """V1: len(redirect_chain) <= 1 allows a real 2-hop chain
        (A → B → A/) to masquerade as a harmless trailing-slash fix.
        A genuine intermediate hop (chain entry that isn't the final
        URL) must defeat the forgiveness branch and surface
        REDIRECT_CHAIN."""
        issues = issues_for_redirect(
            url="https://example.com/a",
            first_status=301,
            redirect_chain=["https://example.com/b"],  # 1 real intermediate
            final_url="https://example.com/a/",
        )
        codes = [i.code for i in issues]
        assert "REDIRECT_CHAIN" in codes
        assert "REDIRECT_TRAILING_SLASH" not in codes


# ---------------------------------------------------------------------------
# Adversarial Boundaries — URL Structure Domain (QA Audit / Cycle R)
# ---------------------------------------------------------------------------

class TestUrlStructureAdversarial:
    def test_literal_space_in_url_emits_has_spaces(self):
        """V2: strict '%20' check ignores literal ' ' characters that
        survive parsing of <a href="/about us"> in raw HTML. urlparse
        preserves the literal space; the existing check only matched
        the URL-encoded form."""
        from api.crawler.checkers.url_structure import check_url_structure
        issues = check_url_structure("https://example.com/about us")
        codes = [i.code for i in issues]
        assert "URL_HAS_SPACES" in codes


# ---------------------------------------------------------------------------
# Adversarial Boundaries — Security Domain (QA Audit / Cycle R)
# ---------------------------------------------------------------------------

class TestSecurityAdversarial:
    def test_uppercase_http_scheme_flagged_as_http_page(self):
        """V3: RFC 3986 says URL schemes are case-insensitive and
        httpx will happily fetch HTTP://. The strict
        startswith('http://') misses 'HTTP://example.com/...' and
        falsely treats it as an HTTPS page (then complains about
        MISSING_HSTS on an unencrypted URL — embarrassing)."""
        from api.crawler.checkers.security import _check_security
        page = _page(url="HTTP://example.com/page", has_hsts=False)
        issues: list = []
        _check_security(page, issues, hsts_checked_hosts=set())
        codes = [i.code for i in issues]
        assert "HTTP_PAGE" in codes
