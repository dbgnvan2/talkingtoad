"""
CrawlJob Pydantic models (spec §5.1).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from api.crawler.checkers.registry import SCORING_MODEL_VERSION, ISSUE_EMISSION_VERSION


class ContentScope(BaseModel):
    """Scan content-type scoping selection (partial-scan feature).

    Purpose: Restrict a crawl to a user-chosen subset of content types.
    Spec:    docs/functional-specification.md (Scan content-type scoping)
    Tests:   tests/test_crawl_scope.py

    ``mode="full"`` reproduces the whole-site crawl exactly (the default, so an
    omitted block is a no-op). ``mode="types"`` restricts the crawl to Pages,
    Posts, selected post Categories, and/or Custom Post Types. The resolved URL
    allowlist is computed server-side from the WordPress REST API or typed
    sitemaps at crawl-start — never trusted from the client and never guessed
    from URL patterns.
    """

    mode: Literal["full", "types"] = "full"
    type_keys: list[str] = Field(default_factory=list)      # e.g. ["page", "event"]
    category_ids: list[int] = Field(default_factory=list)   # posts-by-category


InfoDetail = Literal["all", "notable", "key", "none"]


class CrawlSettings(BaseModel):
    """Per-job crawler configuration (spec §5.1)."""

    max_pages: int = Field(default=500, ge=1, le=10_000)
    crawl_delay_ms: int = Field(default=500, ge=200)
    respect_robots: bool = True
    include_subdomains: list[str] = Field(default_factory=list)
    # Analysis toggles (v1.3 §3.1) — None means all categories enabled.
    # Accepted group names: "link_integrity", "seo_essentials",
    # "site_structure", "indexability". Each maps to a set of issue categories.
    enabled_analyses: list[str] | None = None
    # Image size threshold in KB — images larger than this are flagged as IMG_OVERSIZED.
    img_size_limit_kb: int = Field(default=200, ge=10, le=10_000)
    # H1 strings to suppress from heading checks — useful for theme-injected headings
    # (e.g. a sidebar or page-header template that repeats the same H1 on every post).
    suppress_h1_strings: list[str] = Field(default_factory=list)
    # When True, any H1 that shares no significant words with the page title is
    # treated as a banner/navigation heading and ignored in all H1 checks.
    # Handles themes (Salient, Avada, Divi, etc.) that inject a parent-page title
    # as an H1 banner on every sub-page without requiring explicit suppress strings.
    suppress_banner_h1: bool = True
    # Single-page mode: crawl only the exact URL given, no link following
    single_page: bool = False
    # Content-type scoping (partial scan). Default mode="full" = whole-site crawl.
    content_scope: ContentScope = Field(default_factory=ContentScope)
    # Report customization
    client_name: str = ""
    prepared_by: str = ""
    # Info detail (2026-09-01 spec): which info tiers this scan SHOWS and
    # SCORES. all = every info row (default, byte-identical to before the
    # setting existed) · notable = impact ≥ 2 · key = impact 3 only ·
    # none = critical + warning define the audit. Detection is unaffected —
    # every finding is still stored, so the excluded rows can be revealed.
    info_detail: InfoDetail = "all"


JobStatus = Literal["queued", "running", "complete", "failed", "cancelled"]
CrawlPhase = Literal["queued", "crawling_pages", "checking_external_links", "analyzing_images", "saving_results", "complete"]


class CrawlJob(BaseModel):
    """Persistent state for a single crawl job (spec §5.1)."""

    job_id: str = Field(default_factory=lambda: str(uuid4()))
    target_url: str
    sitemap_url: str | None = None
    status: JobStatus = "queued"
    pages_crawled: int = 0
    pages_total: int | None = None
    current_url: str | None = None   # most recently fetched URL (for progress display)
    phase: CrawlPhase = "queued"  # current phase of the crawl for detailed progress
    external_links_checked: int = 0  # number of external links checked
    external_links_total: int = 0    # total external links to check
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime | None = None
    error_message: str | None = None
    settings: CrawlSettings = Field(default_factory=CrawlSettings)
    # Crawl discovery results
    robots_txt_found: bool | None = None
    robots_txt_rules: list[str] | None = None  # summary of key rules
    sitemap_found: bool | None = None
    sitemap_url_found: str | None = None  # actual sitemap URL discovered
    sitemap_url_count: int | None = None  # number of URLs in sitemap
    # Persisted custom llms.txt content
    llms_txt_custom: str | None = None
    # AI-generated executive summary (cached after first generation)
    executive_summary: str | None = None
    # v2.1 GEO Analyzer report (cached after first generation)
    geo_report: dict | None = None
    # Fix Focus checklist snapshot (2026-08-13): frozen curated worklist +
    # per-item checked/verified state, so it's saved with the crawl and returned
    # to without re-scanning. Shape defined in api/services/fix_focus.py.
    fix_focus: dict | None = None
    # GSC priority seed (2026-08-14): the parsed, domain-guarded priority_pages
    # upload for this scan — orders the crawl (ii) and feeds the ledger (i).
    # Shape defined in api/services/gsc_priority.py (parse_priority_upload).
    priority_seed: dict | None = None
    # R5.6 (external spec §8.4) — the scoring-model version that produced this
    # audit. Defaults to the current SCORING_MODEL_VERSION so every new job is
    # stamped at creation from a single source of truth. Legacy audits saved
    # before this field existed read back as None.
    scoring_model_version: str | None = SCORING_MODEL_VERSION
    # D5: what the crawl EMITTED, so /comparison can refuse a delta that is a
    # change in the tool rather than in the site. Defaults to the current stamp
    # for a NEW job; a row read back from the store passes its own value (which
    # is None for every job crawled before the column existed) and must not
    # inherit this default — see `_row_to_job`.
    issue_emission_version: str | None = ISSUE_EMISSION_VERSION
    # E1.4 (2026-08-29) — image-cap disclosure. `images_seen_total` counts every
    # DISTINCT image URL the crawl found; `images_collected` is how many survived
    # the per-job cap and were analysed. When they differ, every surface must say
    # "analysed N of M" instead of implying full coverage (P9, rule 6). Legacy
    # audits read back as None, which surfaces render as "not recorded".
    images_seen_total: int | None = None
    images_collected: int | None = None
    # IM1 (2026-08-30) — dimension-measurement disclosure. `images_measurable`
    # is every collected image; `images_measured` is how many had their pixels
    # actually read. IMG_OVERSCALED / IMG_NO_SRCSET / IMG_DUPLICATE_CONTENT /
    # IMG_SLOW_LOAD / IMG_POOR_COMPRESSION are sound only over measured images,
    # so an unmeasured one is "not checked" and must never render as clean.
    images_measured: int | None = None
    images_measurable: int | None = None
    # Item 4.3 (2026-11-29) — external-link cap disclosure, the same shape as
    # the image pair above. `external_links_seen_total` counts every DISTINCT
    # external target the crawl found; `external_links_checked` is how many were
    # actually requested after the per-page and per-job caps;
    # `external_links_dropped` is the shortfall. `external_links_total` stays
    # what the progress bar divides by (the work this run will do), so the bar
    # still completes — the coverage claim is made by the seen/checked pair, not
    # by the bar. Legacy audits read back as None, rendered as "not recorded".
    external_links_seen_total: int | None = None
    external_links_dropped: int | None = None
    # O2 (2026-08-29) — whether ORPHAN_PAGE ran, and over how much of the site.
    # `status` is one of complete / skipped_partial_scan / skipped_truncated /
    # skipped_cancelled. ORPHAN_PAGE is an absence-proof, unsound over a partial
    # link graph (P31), so a narrowed crawl suppresses it — and "0 orphans" then
    # means "not checked", not "none found". Every surface must render the two
    # differently. Legacy audits read back as None ("not recorded").
    # Spec: docs/functional-specification.md §4.4 (ORPHAN_PAGE)
    orphan_detection: dict | None = None
    # AF10 (2026-08-30) — how much of what the sitemap declares was fetched:
    # {declared, crawled, not_crawled, reasons}. None on audits crawled before
    # this field existed. A shortfall must be shown, never silently absent.
    # Spec: docs/pending/2026-08-30_audit-fixes.md#AF10
    sitemap_coverage: dict | None = None
    # C1 (2026-08-30) — which analysis groups ran:
    # {mode, groups_enabled, groups_disabled, categories_checked, categories_unchecked}.
    # An unchecked category must render as "not checked", never as a clean 0.
    # Spec: docs/pending/2026-08-30_analysis-coverage-disclosure.md#C1
    analysis_coverage: dict | None = None
    # D2 (2026-08-29) — Core Web Vitals, collected by an opt-in post-scan step.
    # None means "not collected", which the report must render as such rather
    # than as "this site is fast".
    web_vitals: dict | None = None
    # D3 (2026-08-29) — WordPress configuration audit, an opt-in read-only step.
    # None means "not run", which the report renders as such rather than as a
    # clean WordPress install.
    wp_audit: dict | None = None
    # D4 (2026-08-29) — page blueprints. Drafts persist here with a status; only
    # an APPROVED draft may be exported. AI-drafted copy for a counselling
    # nonprofit needs a human between the model and the client PDF.
    blueprints: list | None = None
    # D1 (2026-08-29) — Search Console's own Links report, supplied by the
    # producer in the Performance Bundle's site section. Site-level, so it lives
    # on the job rather than in the per-URL ledger. None means "not supplied",
    # which the report states rather than rendering as "no links".
    offsite_links: dict | None = None
