"""
Image analysis and issue detection module (v1.9image).

Analyzes images for:
- Accessibility (alt text presence and quality)
- Performance (size, compression, load time)
- Technical (format, responsiveness, broken status)

Returns issues and computed scores for each image.
"""

from __future__ import annotations

import re
from typing import Any

from api.models.image import ImageInfo
from api.models.issue import Issue
from api.crawler.issue_checker import make_issue


# ---------------------------------------------------------------------------
# Configuration Defaults
# ---------------------------------------------------------------------------

DEFAULT_CONFIG = {
    "max_image_size_kb": 200,
    "slow_load_threshold_ms": 1000,
    "bpp_threshold": 0.5,
    # 100x100. Below this, file overhead dominates and bpp says nothing about
    # compression quality. Our figure, not a published one.
    "min_pixels_for_bpp": 10_000,
    # A file this large is worth reporting whatever its pixel count. Our
    # figure, not a published one.
    "min_bytes_for_bpp": 50 * 1024,
    "alt_min_length": 5,
    "alt_max_length": 125,
    "overscale_ratio": 2.0,
    "legacy_format_threshold_kb": 50,
}

# Generic alt text terms that indicate poor quality
GENERIC_ALT_TERMS = {
    "image", "photo", "picture", "pic", "img", "graphic", "icon",
    "logo", "banner", "thumbnail", "placeholder", "untitled",
}


# ---------------------------------------------------------------------------
# Main Analysis Entry Point
# ---------------------------------------------------------------------------


# Item 4.5 — how many example URLs the coverage note carries. A bound, not a
# cap on the finding: `images_unchecked` always states the true total.
_UNCHECKED_URL_SAMPLE = 10


def analyze_image(
    img: ImageInfo,
    config: dict | None = None,
    job_id: str = "",
    lcp_urls: set[str] | None = None,
) -> tuple[list[Issue], dict]:
    """
    Analyze a single image and return issues + scores.

    Args:
        img: The ImageInfo to analyze
        config: Optional configuration overrides
        job_id: The crawl job ID for issue creation

    Returns:
        (list of Issue objects, scores dict)
    """
    cfg = {**DEFAULT_CONFIG, **(config or {})}
    issues = []

    # ALT TEXT ANALYSIS
    issues.extend(_check_alt_text(img, cfg, job_id))

    # SIZE & PERFORMANCE
    issues.extend(_check_performance(img, cfg, job_id, lcp_urls))

    # FORMAT ANALYSIS
    issues.extend(_check_format(img, cfg, job_id))

    # RESPONSIVE IMAGES
    issues.extend(_check_responsive(img, cfg, job_id))

    # BROKEN IMAGES
    issues.extend(_check_broken(img, job_id))

    # Calculate scores based on issues found
    scores = _calculate_scores(img, issues, cfg)

    return issues, scores


def analyze_batch(
    images: list[ImageInfo],
    config: dict | None = None,
    job_id: str = "",
) -> tuple[list[ImageInfo], list[Issue]]:
    """
    Analyze a batch of images and update their scores.

    Also checks for duplicates across the batch.

    Returns:
        (updated images list, all issues list)
    """
    all_issues = []

    # Likely-LCP heuristic (R2.x #3): the heaviest image per page is the best
    # no-render proxy for the Largest Contentful Paint element. Marked in the
    # performance-issue extras so the report can prioritise it.
    lcp_urls: set[str] = set()
    by_page: dict[str, ImageInfo] = {}
    for img in images:
        key = img.page_url or ""
        cur = by_page.get(key)
        if cur is None or (img.file_size_bytes or 0) > (cur.file_size_bytes or 0):
            by_page[key] = img
    lcp_urls = {im.url for im in by_page.values() if im.url}

    # Analyze each image individually
    for img in images:
        issues, scores = analyze_image(img, config, job_id, lcp_urls)
        all_issues.extend(issues)

        # Update image with scores
        img.performance_score = scores["performance_score"]
        img.accessibility_score = scores["accessibility_score"]
        img.semantic_score = scores["semantic_score"]
        img.technical_score = scores["technical_score"]
        img.overall_score = scores["overall_score"]

        # Track which issues affect this image
        img.issues = [i.code for i in issues]

    # Item 4.5: say which pages' image sizing could NOT be checked, before the
    # per-image findings are read as a complete verdict.
    all_issues.extend(_check_overscale_coverage(images, job_id))

    # Check for duplicates across all images
    duplicate_issues = _check_duplicates(images, job_id)
    all_issues.extend(duplicate_issues)

    # Update duplicate images with the new issue
    for issue in duplicate_issues:
        if issue.extra and "image_url" in issue.extra:
            for img in images:
                if img.url == issue.extra["image_url"]:
                    img.issues.append("IMG_DUPLICATE_CONTENT")
                    # Recalculate scores
                    _, scores = analyze_image(img, config, job_id)
                    img.technical_score = scores["technical_score"]
                    img.overall_score = scores["overall_score"]

    return images, all_issues


# ---------------------------------------------------------------------------
# ALT Text Analysis
# ---------------------------------------------------------------------------


def _check_alt_text(img: ImageInfo, cfg: dict, job_id: str) -> list[Issue]:
    """Check alt text issues."""
    issues = []
    alt = img.alt

    # IMG_ALT_MISSING - only for non-decorative images
    if not img.is_decorative:
        if alt is None or (isinstance(alt, str) and not alt.strip()):
            issues.append(make_issue(
                "IMG_ALT_MISSING", img.page_url,
                job_id=job_id,
                extra={"image_url": img.url, "filename": img.filename}
            ))
            return issues  # No point checking quality if missing

    # IMG_ALT_MISUSED - decorative image with meaningful alt
    if img.is_decorative and alt and alt.strip():
        issues.append(make_issue(
            "IMG_ALT_MISUSED", img.page_url,
            job_id=job_id,
            extra={
                "image_url": img.url,
                "reason": "decorative_with_alt",
                "alt": alt[:50],
            }
        ))

    if alt:
        alt_clean = alt.strip()

        # IMG_ALT_TOO_SHORT
        if 0 < len(alt_clean) < cfg["alt_min_length"]:
            issues.append(make_issue(
                "IMG_ALT_TOO_SHORT", img.page_url,
                job_id=job_id,
                extra={
                    "image_url": img.url,
                    "alt": alt_clean,
                    "length": len(alt_clean),
                    "min_length": cfg["alt_min_length"],
                }
            ))

        # IMG_ALT_TOO_LONG
        if len(alt_clean) > cfg["alt_max_length"]:
            issues.append(make_issue(
                "IMG_ALT_TOO_LONG", img.page_url,
                job_id=job_id,
                extra={
                    "image_url": img.url,
                    "alt": alt_clean[:50] + "...",
                    "length": len(alt_clean),
                    "max_length": cfg["alt_max_length"],
                }
            ))

        # IMG_ALT_GENERIC - alt is just a generic term
        if alt_clean.lower() in GENERIC_ALT_TERMS:
            issues.append(make_issue(
                "IMG_ALT_GENERIC", img.page_url,
                job_id=job_id,
                extra={
                    "image_url": img.url,
                    "alt": alt_clean,
                }
            ))

        # IMG_ALT_DUP_FILENAME - alt equals filename
        filename_base = img.filename.rsplit(".", 1)[0] if img.filename else ""
        if filename_base and _normalize_for_compare(alt_clean) == _normalize_for_compare(filename_base):
            issues.append(make_issue(
                "IMG_ALT_DUP_FILENAME", img.page_url,
                job_id=job_id,
                extra={
                    "image_url": img.url,
                    "alt": alt_clean,
                    "filename": img.filename,
                }
            ))

    return issues


# ---------------------------------------------------------------------------
# Performance Analysis
# ---------------------------------------------------------------------------


def _check_performance(
    img: ImageInfo, cfg: dict, job_id: str, lcp_urls: set[str] | None = None
) -> list[Issue]:
    """Check performance issues with consequence-precedence (audit R2.x #3).

    A single bad image previously emitted up to four codes. The root causes are
    IMG_OVERSIZED (file too big) and IMG_OVERSCALED (serving more pixels than
    displayed); IMG_SLOW_LOAD and IMG_POOR_COMPRESSION are usually *consequences*
    of those. We charge the root cause and suppress the consequence it explains,
    so one problem = one finding. ``lcp_urls`` marks the page's likely
    Largest-Contentful-Paint image so the report can prioritise it.
    """
    issues: list[Issue] = []
    is_lcp = bool(lcp_urls and img.url in lcp_urls)

    # ── Root cause: IMG_OVERSIZED (file weight) ──────────────────────────────
    oversized = bool(img.file_size_bytes and img.file_size_bytes > cfg["max_image_size_kb"] * 1024)
    if oversized:
        issues.append(make_issue(
            "IMG_OVERSIZED", img.page_url, job_id=job_id,
            extra={"image_url": img.url, "size_kb": round(img.file_size_bytes / 1024, 1),
                   "limit_kb": cfg["max_image_size_kb"], "likely_lcp": is_lcp},
        ))

    # ── Root cause: IMG_OVERSCALED (intrinsic ≫ rendered) ────────────────────
    overscaled = False
    if img.width and img.declared_width and img.declared_width > 0:
        ratio = img.width / img.declared_width
        if ratio > cfg["overscale_ratio"]:
            overscaled = True
            issues.append(make_issue(
                "IMG_OVERSCALED", img.page_url, job_id=job_id,
                extra={"image_url": img.url, "intrinsic_width": img.width,
                       "declared_width": img.declared_width, "ratio": round(ratio, 1),
                       "likely_lcp": is_lcp},
            ))

    # ── Consequence: IMG_SLOW_LOAD — suppressed if a root cause explains it ──
    if not (oversized or overscaled) and img.load_time_ms and img.load_time_ms > cfg["slow_load_threshold_ms"]:
        issues.append(make_issue(
            "IMG_SLOW_LOAD", img.page_url, job_id=job_id,
            extra={"image_url": img.url, "load_time_ms": img.load_time_ms,
                   "threshold_ms": cfg["slow_load_threshold_ms"], "likely_lcp": is_lcp},
        ))

    # ── Consequence: IMG_POOR_COMPRESSION — suppressed if already OVERSIZED ──
    if not oversized and img.file_size_bytes and img.width and img.height:
        pixels = img.width * img.height
        # Small images cannot amortise container/palette overhead across their
        # pixels, so bytes-per-pixel is meaningless for them: a 16x16 favicon of
        # 1 KB is 4.0 bpp against a 0.5 threshold — eight times over, and
        # correct. This check was dead until pixel dimensions started being
        # measured (IM1); without a floor it would fire on every icon, logo and
        # badge on every site the first time the crawler could see their size.
        # The pixel floor stops icons being reported, but on its own it also
        # silences a genuinely bloated small image: a 64x64 badge at 150 KB is
        # 37 bpp and sits under IMG_OVERSIZED's 200 KB, so nothing at all fired.
        # The absolute-weight escape catches those without reintroducing the
        # favicon false positives.
        big_enough = pixels >= cfg["min_pixels_for_bpp"]
        heavy_regardless = img.file_size_bytes >= cfg["min_bytes_for_bpp"]
        if big_enough or heavy_regardless:
            bpp = img.file_size_bytes / pixels
            if bpp > cfg["bpp_threshold"]:
                issues.append(make_issue(
                    "IMG_POOR_COMPRESSION", img.page_url, job_id=job_id,
                    extra={"image_url": img.url, "bpp": round(bpp, 2),
                           "threshold": cfg["bpp_threshold"], "likely_lcp": is_lcp},
                ))

    return issues


# ---------------------------------------------------------------------------
# Format Analysis
# ---------------------------------------------------------------------------


def _check_format(img: ImageInfo, cfg: dict, job_id: str) -> list[Issue]:
    """Check format issues."""
    issues = []

    legacy_formats = {"jpeg", "jpg", "png", "gif"}
    img_format = img.format.lower() if img.format else ""

    if img_format in legacy_formats:
        threshold_bytes = cfg["legacy_format_threshold_kb"] * 1024
        if img.file_size_bytes and img.file_size_bytes > threshold_bytes:
            issues.append(make_issue(
                "IMG_FORMAT_LEGACY", img.page_url,
                job_id=job_id,
                extra={
                    "image_url": img.url,
                    "format": img.format,
                    "size_kb": round(img.file_size_bytes / 1024, 1),
                }
            ))

    return issues


# ---------------------------------------------------------------------------
# Responsive Image Analysis
# ---------------------------------------------------------------------------


def _check_responsive(img: ImageInfo, cfg: dict, job_id: str) -> list[Issue]:
    """Check responsive image issues."""
    issues = []

    # IMG_NO_SRCSET - only flag if image is being scaled down
    if not img.has_srcset:
        if img.width and img.declared_width and img.width > img.declared_width:
            issues.append(make_issue(
                "IMG_NO_SRCSET", img.page_url,
                job_id=job_id,
                extra={
                    "image_url": img.url,
                    "intrinsic_width": img.width,
                    "declared_width": img.declared_width,
                }
            ))

    return issues


# ---------------------------------------------------------------------------
# Broken Image Analysis
# ---------------------------------------------------------------------------


def _check_broken(img: ImageInfo, job_id: str) -> list[Issue]:
    """Check for broken images."""
    issues = []

    if img.http_status >= 400:
        issues.append(make_issue(
            "IMG_BROKEN", img.page_url,
            job_id=job_id,
            extra={
                "image_url": img.url,
                "status_code": img.http_status,
            }
        ))

    return issues


# ---------------------------------------------------------------------------
# Duplicate Detection (Batch Level)
# ---------------------------------------------------------------------------


# Query parameters that vary the URL without varying the file: cache busters
# and CDN resize/format directives. Two URLs differing only in these are the
# same asset requested twice, not a duplicate upload to clean up.
_IMAGE_URL_NOISE_PARAMS = frozenset({
    "ver", "v", "version", "cache", "cachebust", "rev", "t", "ts", "time",
    "fit", "resize", "w", "h", "width", "height", "quality", "q", "ssl",
    "format", "fm", "auto", "crop", "dpr", "s", "sig",
})


def _image_identity(url: str) -> str:
    """The URL with cache-busting and CDN-sizing parameters removed.

    IMG_DUPLICATE_CONTENT asks "is this file uploaded more than once", which is
    a question about the asset, not the request. Images are queued by exact URL
    string, so `logo.png` and `logo.png?ver=6.4` are two entries; once the
    dimension pass started hashing bodies they hash identically and the check
    reported a duplicate the user cannot act on. The reference site's own
    library serves Photon URLs (`?fit=300%2C300`) of exactly this shape.

    Purpose: give the duplicate check a stable identity per asset.
    Spec:    docs/functional-specification.md (IM1)#IM1
    Tests:   tests/test_image_duplicate_identity.py
    """
    from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

    try:
        parts = urlsplit(url)
    except ValueError:
        return url
    kept = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
            if k.lower() not in _IMAGE_URL_NOISE_PARAMS]
    return urlunsplit((parts.scheme, parts.netloc, parts.path,
                       urlencode(kept), ""))


def _check_overscale_coverage(images: list[ImageInfo], job_id: str) -> list[Issue]:
    """One note per page for the images IMG_OVERSCALED could not be run on.

    Item 4.5 (2026-11-29). IMG_OVERSCALED needs two numbers: the file's
    intrinsic width (measured by the dimension pass) and the width the page
    declares for it. The second comes from the `width` HTML attribute and is
    absent on most modern markup — a responsive theme sizes images in CSS, and
    `width="100%"` parses to None. For those images the check cannot run, and
    before this it produced exactly what a correctly-sized image produces:
    nothing. Proven on a 2000px file in a 400px column — ratio 1.0, no finding,
    no record that nothing was checked.

    Reported per PAGE rather than per image on purpose: on a photo-heavy site
    the per-image form would be hundreds of impact-0 rows, and the reader's
    question is "was this page's image sizing checked?", not which of 40 images
    lacked an attribute. The image URLs travel in `extra` for anyone who wants
    them.

    Only images whose intrinsic width WAS measured are counted: an unmeasured
    image is already disclosed by `images_measured` / `images_measurable`, and
    counting it here as well would report one gap twice.

    Spec:  docs/functional-specification.md §4.39
    Tests: tests/test_overscale_coverage_is_declared.py
    """
    by_page: dict[str, list[ImageInfo]] = {}
    for img in images:
        if img.width and not img.declared_width:
            by_page.setdefault(img.page_url or "", []).append(img)

    issues: list[Issue] = []
    for page_url, imgs in by_page.items():
        if not page_url:
            continue
        issue = make_issue("IMG_OVERSCALE_UNCHECKED", page_url, job_id=job_id)
        issue.extra = {
            "images_unchecked": len(imgs),
            # Bounded: the reader needs examples, not a 400-URL blob in a
            # database column.
            "image_urls": [i.url for i in imgs[:_UNCHECKED_URL_SAMPLE]],
            "sample_of": len(imgs),
        }
        issues.append(issue)
    return issues


def _check_duplicates(images: list[ImageInfo], job_id: str) -> list[Issue]:
    """Check for duplicate images across the site (same content hash)."""
    issues = []
    hash_to_images: dict[str, list[ImageInfo]] = {}

    for img in images:
        if img.content_hash:
            if img.content_hash not in hash_to_images:
                hash_to_images[img.content_hash] = []
            hash_to_images[img.content_hash].append(img)

    for hash_val, imgs in hash_to_images.items():
        if len(imgs) > 1:
            # Same bytes under genuinely different assets, not the same
            # asset fetched under a cache-busted or resized URL.
            by_identity: dict[str, ImageInfo] = {}
            for img in imgs:
                by_identity.setdefault(_image_identity(img.url), img)
            if len(by_identity) > 1:
                distinct = list(by_identity.values())
                for img in distinct[1:]:
                    issues.append(make_issue(
                        "IMG_DUPLICATE_CONTENT", img.page_url,
                        job_id=job_id,
                        extra={
                            "image_url": img.url,
                            "duplicate_of": distinct[0].url,
                            "total_occurrences": len(distinct),
                        }
                    ))

    return issues


# ---------------------------------------------------------------------------
# Scoring Engine
# ---------------------------------------------------------------------------


def _calculate_scores(img: ImageInfo, issues: list[Issue], cfg: dict) -> dict:
    """Calculate image scores based on issues found.

    Returns dict with:
    - performance_score (0-100, or 0 if insufficient data)
    - accessibility_score (0-100)
    - semantic_score (0-100, or 0 if no AI analysis)
    - technical_score (0-100, or None when dimensions were never measured)
    - overall_score (0-100, weighted average of available scores)

    IMPORTANT: Scores default to 0 if we don't have the required data to evaluate.
    """
    issue_codes = {i.code for i in issues}

    # Performance score — file_size_bytes alone is enough to evaluate size issues.
    # load_time_ms adds slow-load detection but isn't required.
    has_perf_data = img.file_size_bytes is not None
    if has_perf_data:
        perf = 100
        if "IMG_OVERSIZED" in issue_codes:
            perf -= 30
        if "IMG_SLOW_LOAD" in issue_codes:
            perf -= 25
        if "IMG_POOR_COMPRESSION" in issue_codes:
            perf -= 20
        if "IMG_OVERSCALED" in issue_codes:
            perf -= 15
        if "IMG_FORMAT_LEGACY" in issue_codes:
            perf -= 10
        perf = max(0, perf)
    else:
        # None, not 0 -- the same rule the technical branch below already
        # applies (AF6). An image whose size was never fetched has no
        # performance score, and 0 draws a failing bar for something nobody
        # measured (P31). These two branches sat three lines apart stating
        # opposite rules. Remediation spec 2026-11-28, item 1.5.
        perf = None

    # Accessibility score - always calculable (based on alt text)
    access = 100
    if "IMG_ALT_MISSING" in issue_codes:
        access -= 50
    if "IMG_ALT_MISUSED" in issue_codes:
        access -= 30
    if "IMG_ALT_TOO_SHORT" in issue_codes:
        access -= 15
    if "IMG_ALT_TOO_LONG" in issue_codes:
        access -= 10
    if "IMG_ALT_GENERIC" in issue_codes:
        access -= 20
    if "IMG_ALT_DUP_FILENAME" in issue_codes:
        access -= 15
    access = max(0, access)

    # Technical score requires at least dimensions (width/height)
    # If we don't have this data, we can't evaluate technical quality → score = 0
    has_tech_data = img.width is not None and img.height is not None
    if has_tech_data:
        tech = 100
        if "IMG_BROKEN" in issue_codes:
            tech -= 50
        if "IMG_NO_SRCSET" in issue_codes:
            tech -= 20
        if "IMG_DUPLICATE_CONTENT" in issue_codes:
            tech -= 15
        tech = max(0, tech)
    else:
        # AF6: None, not 0. Dimensions are never collected on a HEAD-only scan,
        # so every image stored technical_score 0.0 and the UI drew an empty
        # bar — "not measured" rendered as "terrible" (P31: absence presented as
        # a measurement). The overall score already drops the component.
        # Spec:  docs/pending/2026-08-30_audit-fixes.md#AF6
        # Tests: tests/test_image_scores.py
        tech = None

    # Semantic is NOT measured at scan time. It is set only when AI image
    # analysis runs -- api/routers/crawl.py assigns image.semantic_score from
    # the analyser's result. It was hardcoded to 100 here and then given its
    # full 0.20 weight unconditionally, which put a floor under every image:
    # measured 2026-11-28, the worst image this function can describe scored
    # 23.0 out of 100. Remediation spec 2026-11-28, item 1.6.
    semantic = None

    # Overall weighted score -- MEASURED COMPONENTS ONLY, renormalised over
    # whatever was measured. Accessibility is always calculable (it is derived
    # from alt text, which is always present or always absent), so there is
    # always at least one component and `overall` is never None in practice.
    #
    # Renormalising rather than treating an unmeasured component as 0 is the
    # same choice the previous code made for performance and technical; the
    # only change is that semantic now follows the same rule instead of being
    # exempt from it.
    components = (
        (0.30, access),     # accessibility — always measured
        (0.30, perf),       # performance   — needs file_size_bytes
        (0.20, semantic),   # semantic      — needs AI analysis
        (0.20, tech),       # technical     — needs width/height
    )
    measured = [(w, sc) for w, sc in components if sc is not None]
    total_weight = sum(w for w, _ in measured)
    overall = (
        sum(w * sc for w, sc in measured) / total_weight
        if total_weight > 0
        else None
    )

    return {
        "performance_score": perf,
        "accessibility_score": access,
        "semantic_score": semantic,
        "technical_score": tech,
        "overall_score": round(overall, 1),
    }


# ---------------------------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------------------------


def _normalize_for_compare(s: str) -> str:
    """Normalize string for comparison (remove non-alphanumeric, lowercase)."""
    return re.sub(r'[^a-z0-9]', '', s.lower())
