"""Image / asset checks: per-asset file-size limits for PDFs and images.

The per-page image-alt issue and the per-image IMG_* alt-quality checks live
elsewhere — this module handles the standalone check_asset() called by the
engine for non-HTML fetches.

Extracted from api/crawler/issue_checker.py in v2.6 M9.1 (Cycle K).
Zero-logic move — function body is byte-identical to the original
check_asset().
"""

from api.crawler.fetcher import FetchResult, SIZE_UNREPORTED, resolve_size

from api.crawler.checkers.registry import (
    Issue,
    _IMAGE_SIZE_LIMIT_KB,
    _PDF_SIZE_LIMIT,
    make_issue,
)


def check_asset(result: FetchResult, *, img_size_limit_kb: int = _IMAGE_SIZE_LIMIT_KB) -> list[Issue]:
    """Run checks appropriate for a non-HTML asset (PDF, image, etc.).

    HTML-specific checks (title, meta, headings) are intentionally skipped.
    Checks the asset's file size, taken from the measured body when one was
    read and from Content-Length otherwise. When neither is available the size
    verdict is not silently skipped: the asset gets IMG_SIZE_UNREPORTED /
    PDF_SIZE_UNREPORTED instead (item 4.4).

    Args:
        result: The fetch result for the asset.
        img_size_limit_kb: Flag images larger than this many KB as IMG_OVERSIZED.

    Spec:  docs/functional-specification.md §4.38
    Tests: tests/test_asset_size_is_measured_or_declared.py
    """
    issues: list[Issue] = []
    # Defensive: FetchResult.content_type is typed `str` and defaults to
    # "", but the fetcher can still pass None when the server omits the
    # Content-Type header (common for poorly-configured static-asset
    # servers). `"pdf" in None` raises TypeError and crashes the checker.
    # Coalesce to "" so the downstream `in` and .startswith() calls see
    # a string in every case.
    ct = result.content_type or ""
    # Item 4.4 (2026-11-29): this read the header itself and coalesced a missing
    # one to 0, then gated both limits on `size > 0` — so an asset whose size
    # nobody reported passed BOTH checks in silence, and the same 0 reached the
    # page record, where the UI prints "Size: 0 KB". Measured on one 8 MB image:
    # with Content-Length it produced IMG_OVERSIZED; served chunked, the same
    # bytes produced no finding at all. `resolve_size` is now the only place the
    # question is answered, and None means unknown, never zero (P31).
    size, size_source = resolve_size(result)
    is_image = ct.startswith("image/")
    is_pdf = "pdf" in ct

    img_limit_bytes = img_size_limit_kb * 1024

    # Only a response that actually delivered the asset can be missing a size.
    # A 404 or a 500 has nothing to weigh, and the status is already reported by
    # its own finding — saying "size not reported" there would be the Phase 8
    # item 1 defect in miniature: a fetch failure dressed as a fact about the
    # file.
    delivered = 200 <= result.status_code < 300
    if size is None and delivered and (is_image or is_pdf):
        # The check could not run. Reported as its own impact-0 note, in the
        # category where the reader would have looked for the size verdict,
        # rather than left as the absence of a finding (item 2's pattern).
        # The code is written out in each branch rather than chosen into a
        # variable: two CI guards (the dead-code sweep in
        # tests/test_class1_invariants.py and the cross-page emitter walk in
        # tests/test_single_page_scan_discloses_inert_checks.py) find emission
        # sites by looking for a literal inside make_issue(...), and a code
        # assembled in a variable is invisible to both.
        if is_image:
            issue = make_issue("IMG_SIZE_UNREPORTED", result.url)
            issue.extra = {"size_source": SIZE_UNREPORTED,
                           "limit_kb": img_size_limit_kb}
        else:
            issue = make_issue("PDF_SIZE_UNREPORTED", result.url)
            issue.extra = {"size_source": SIZE_UNREPORTED,
                           "limit_kb": _PDF_SIZE_LIMIT // 1024}
        issues.append(issue)
        return issues

    if is_pdf and size and size > _PDF_SIZE_LIMIT:
        size_kb = round(size / 1024, 1)
        issue = make_issue("PDF_TOO_LARGE", result.url)
        issue.description = f"PDF file is {size_kb} KB (exceeds 10 MB limit)"
        issue.extra = {"size_kb": size_kb, "limit_kb": _PDF_SIZE_LIMIT // 1024,
                       "size_source": size_source}
        issues.append(issue)
    elif is_image and size and size > img_limit_bytes:
        issue = make_issue("IMG_OVERSIZED", result.url)
        # Override description to show the actual threshold used
        size_kb = round(size / 1024, 1)
        issue.description = f"Image file is {size_kb} KB (exceeds {img_size_limit_kb} KB limit)"
        issue.extra = {"size_kb": size_kb, "limit_kb": img_size_limit_kb,
                       "size_source": size_source}
        issues.append(issue)

    return issues
