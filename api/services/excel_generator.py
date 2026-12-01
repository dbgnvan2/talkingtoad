"""Excel export: one function per worksheet.

Spec: docs/pending/2026-11-30_phase9-decomposition.md §5 (item 9.3, B5)

`generate_excel_report` was a single 517-line function. It is now an
orchestrator that calls one builder per sheet. Nothing about the output
changed, and that is the acceptance criterion the decomposition was specified
against: `tests/test_report_output_survives_refactor.py` pins every sheet name
and cell value against a golden snapshot taken before a line was moved.

Two properties of the original are load-bearing and easy to lose, so they are
stated here and asserted in `tests/test_excel_sheet_builders.py`:

* **Tab order is the call order.** openpyxl appends each `create_sheet` to the
  end, so the sequence of calls in `generate_excel_report` *is* the order of
  tabs a reader sees. Reordering the calls reorders the workbook.
* **"Image Details" is nested inside the "Images" guard, not beside it.** In
  the original, the details sheet was created inside
  `if image_summary and total_images > 0:`, so a job with an image list but no
  image summary got neither sheet. Hoisting it to the orchestrator with its
  own `if images:` would silently add a sheet in that case. `_sheet_images`
  therefore calls `_sheet_image_details` itself.

The style objects are module constants rather than per-call locals. openpyxl
interns a style on assignment (`cell.font = f` appends to the workbook's font
table and stores an index; the Font is never mutated), so sharing one instance
across sheets and across calls is equivalent to building it each time -- the
original already shared `label_font` across every sheet.

Each builder takes the workbook plus exactly the data its sheet reads, returns
None, and either creates its sheet or does not. The guard lives in the builder
so that "this sheet is absent because there was no data" is one decision in one
place rather than a condition in the orchestrator and a body somewhere else.
"""
import io
import logging

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from api.models.issue import Issue
from api.models.job import CrawlJob

logger = logging.getLogger(__name__)

# Shared styles. See the module docstring on why these are safe as constants.
_HEADER_FONT = Font(bold=True, size=14)
_LABEL_FONT = Font(bold=True)
_SECTION_FONT = Font(bold=True, size=12)
_HEADER_FILL = PatternFill(start_color="E5E7EB", end_color="E5E7EB", fill_type="solid")
_MINI_HEADER_FILL = PatternFill(start_color="F3F4F6", end_color="F3F4F6", fill_type="solid")

# The nine columns of the two performance tables, in order.
_PERF_ROW_KEYS = ["url", "impressions", "clicks", "ctr", "position",
                  "sessions", "conversions", "health_score", "period"]


def _sheet_summary(wb, job, summary, *, all_issues, filter_note) -> None:
    """The Summary tab: headline figures, coverage notes, category totals.

    This is the only sheet that uses `wb.active` rather than `create_sheet`:
    openpyxl hands a new Workbook one sheet already, and renaming it keeps it
    first in the tab order.
    """
    ws_summary = wb.active
    ws_summary.title = "Summary"

    ws_summary["A1"] = "TalkingToad SEO Audit"
    ws_summary["A1"].font = _HEADER_FONT

    ws_summary["A3"] = "Target URL:"
    ws_summary["B3"] = job.target_url
    ws_summary["A3"].font = _LABEL_FONT

    ws_summary["A4"] = "Health Score:"
    ws_summary["B4"] = summary.get("health_score", 0)
    ws_summary["A4"].font = _LABEL_FONT

    ws_summary["A5"] = "Agent Health Score:"
    ws_summary["B5"] = summary.get("agent_health_score", 0)
    ws_summary["A5"].font = _LABEL_FONT

    ws_summary["A6"] = "Total Pages:"
    ws_summary["B6"] = summary.get("pages_crawled", 0)
    ws_summary["A6"].font = _LABEL_FONT

    ws_summary["A7"] = "Total Issues:"
    ws_summary["B7"] = summary.get("total_issues", 0)
    ws_summary["A7"].font = _LABEL_FONT

    # O2 (P25 — every export surface, not just the PDF): a suppressed orphan
    # check contributes zero crawlability rows, so a workbook with no note reads
    # as "no orphaned pages" for a scan that never looked (P31).
    from api.services.coverage_notes import (analysis_coverage_note,
                                             orphan_coverage_note,
                                             sitemap_coverage_note)
    _orphan_note = orphan_coverage_note(job)
    if _orphan_note:
        ws_summary["D3"] = _orphan_note
        ws_summary["D3"].font = _LABEL_FONT
    _sitemap_note = sitemap_coverage_note(job)   # AF10
    if _sitemap_note:
        ws_summary["D4"] = _sitemap_note
        ws_summary["D4"].font = _LABEL_FONT
    _analysis_note = analysis_coverage_note(job)   # C2
    if _analysis_note:
        ws_summary["D5"] = _analysis_note
        ws_summary["D5"].font = _LABEL_FONT
    # F1 — this workbook shows the on-screen (filtered) list. Stated beside the
    # other coverage notes, because the person who opens the file is often not
    # the one who set the filter.
    if filter_note:
        ws_summary["D6"] = filter_note
        ws_summary["D6"].font = _LABEL_FONT

    # Category totals table
    ws_summary["A9"] = "Issues by Category"
    ws_summary["A9"].font = _SECTION_FONT

    ws_summary.append([])  # spacer
    ws_summary.append(["Category", "Count"])
    # Bold the mini-header
    for cell in ws_summary[ws_summary.max_row]:
        cell.font = _LABEL_FONT
        cell.fill = _MINI_HEADER_FILL

    # P5.2: the scored map, so the sheet agrees with the health score and with
    # the workbook's own issue list. `by_category` (stored) is the fallback for a
    # summary produced before the scored map existed.
    from api.services.info_tier_filter import excluded_at_level

    _cats = summary.get("by_category_scored") or summary.get("by_category", {})
    _excluded = summary.get("by_category_excluded") or {}
    for cat, count in _cats.items():
        # A category whose rows the level ALL excluded scores 0 and would drop
        # out of the table silently, taking its disclosure with it. Keep the row
        # whenever anything was found there, and say what was left out — the
        # tiles and the PDF do (P16).
        excl = _excluded.get(cat, 0)
        if count > 0 or excl > 0:
            ws_summary.append([
                cat.replace('_', ' ').title(), count,
                excluded_at_level(excl, summary.get("info_detail", "all")),
            ])

    # Adjust widths
    ws_summary.column_dimensions['A'].width = 25
    ws_summary.column_dimensions['B'].width = 50


def _sheet_ai_readiness(wb, job, issues, *, all_issues) -> None:
    """The AI Readiness tab: llms.txt status, proposed content, issue table.

    Unconditional — unlike every other sheet here, this one is created even
    with no AI-readiness issues, because its headline claim ("MISSING" or
    "FOUND") is a measurement that has to be stated either way.
    """
    ws_ai = wb.create_sheet(title="AI Readiness")
    ws_ai["A1"] = "AI Readiness Report"
    ws_ai["A1"].font = _HEADER_FONT

    ws_ai["A3"] = "Live /llms.txt status:"
    ws_ai["A3"].font = _LABEL_FONT

    # F1 — derived from the UNFILTERED set. Hiding a row is
    # presentational; deciding a FACT about the site from the absence
    # of a row is not. LLMS_TXT_MISSING is `info`, so the headline
    # 'hide all info' rule made this assert the opposite of the truth.
    is_missing = any(i.issue_code == "LLMS_TXT_MISSING" for i in all_issues)
    ws_ai["B3"] = "MISSING" if is_missing else "FOUND"

    ws_ai["A5"] = "Proposed /llms.txt Content:"
    ws_ai["A5"].font = _LABEL_FONT

    # Put content in a single cell, wrap it
    proposed = job.llms_txt_custom or "Not generated yet."
    ws_ai["A6"] = proposed
    ws_ai["A6"].alignment = Alignment(wrap_text=True, vertical="top")
    ws_ai.merge_cells("A6:E20")  # Give it some space

    ws_ai.column_dimensions['A'].width = 30
    ws_ai.column_dimensions['B'].width = 50
    ws_ai.column_dimensions['C'].width = 20
    ws_ai.column_dimensions['D'].width = 60
    ws_ai.column_dimensions['E'].width = 60

    # AI Readiness issue table with Confidence column
    ai_readiness_issues = [i for i in issues if i.category == "ai_readiness"]
    if ai_readiness_issues:
        start_row = 22  # after merged llms.txt block (A6:E20) + gap row
        headers = ["Code", "Severity", "Confidence", "Page URL", "Description"]
        for col_idx, header in enumerate(headers, 1):
            cell = ws_ai.cell(row=start_row, column=col_idx, value=header)
            cell.font = _LABEL_FONT
            cell.fill = _HEADER_FILL

        for row_offset, issue in enumerate(ai_readiness_issues, 1):
            row = start_row + row_offset
            ws_ai.cell(row=row, column=1, value=issue.issue_code or "")
            ws_ai.cell(row=row, column=2, value=(issue.severity or "").upper())
            ws_ai.cell(row=row, column=3, value=issue.confidence_label or "")
            ws_ai.cell(row=row, column=4, value=issue.page_url or "")
            ws_ai.cell(row=row, column=5, value=issue.description or "")


def _sheet_roadmap(wb, issues, *, prevalence, priority_pages,
                   priority_pages_for_roadmap) -> None:
    """The Roadmap tab (E7.1), absent when the roadmap builder yields nothing.

    Same columns as the PDF roadmap: every surface offers the option, or the
    decision not to offer it there is a recorded one (P25).
    """
    if not issues:
        return
    try:
        from api.services.remediation import build_roadmap

        # Uncapped: the PDF points the reader here for the full list, so it
        # has to hold it. A cap here would make that promise false (F2/F6).
        roadmap_items, _weighted, _totals = build_roadmap(
            issues, prevalence=prevalence,
            priority_pages=priority_pages_for_roadmap or priority_pages,
            limit_per_phase=10**6,
        )
    except Exception:
        roadmap_items = []
    if not roadmap_items:
        return

    ws_road = wb.create_sheet(title="Roadmap")
    ws_road["A1"] = "Remediation Roadmap"
    ws_road["A1"].font = _HEADER_FONT
    headers = ["Phase", "Issue", "Code", "Category", "Owner", "Impact",
               "Effort", "Pages affected", "Done when"]
    for col, h in enumerate(headers, 1):
        ws_road.cell(row=3, column=col, value=h).font = _LABEL_FONT
    row = 4
    for item in roadmap_items:
        values = [item.phase_title, item.title, item.code, item.category,
                  item.owner, item.impact, item.effort_label,
                  item.pages_affected, item.done_when]
        for col, v in enumerate(values, 1):
            ws_road.cell(row=row, column=col, value=v)
        row += 1


def _sheet_web_vitals(wb, vitals) -> None:
    """The Web Vitals tab (D2), absent when the job carries no CWV rows."""
    if not vitals or not vitals.get("rows"):
        return

    ws_cwv = wb.create_sheet(title="Web Vitals")
    ws_cwv["A1"] = "Core Web Vitals"
    ws_cwv["A1"].font = _HEADER_FONT
    ws_cwv["A2"] = ("FIELD = 75th percentile across real Chrome users, last 28 days. "
                    "LAB = one synthetic run. Only field data raises a finding.")
    headers = ["URL", "Source", "LCP (ms)", "INP (ms)", "CLS",
               "Lighthouse score", "Not measured because"]
    for col, h in enumerate(headers, 1):
        ws_cwv.cell(row=4, column=col, value=h).font = _LABEL_FONT
    row = 5
    for r in vitals["rows"]:
        values = [r.get("url"), r.get("source"), r.get("lcp_ms"), r.get("inp_ms"),
                  r.get("cls"), r.get("performance_score"),
                  r.get("unavailable_reason")]
        for col, v in enumerate(values, 1):
            ws_cwv.cell(row=row, column=col, value=v)
        row += 1
    ws_cwv.column_dimensions['A'].width = 70
    ws_cwv.column_dimensions['G'].width = 50


def _sheet_prevalence(wb, prevalence) -> None:
    """The Prevalence tab (E4.3): how much of the estate each defect touches.

    Scoring is unchanged; this is the breadth lens.
    Spec: docs/pending/2026-08-29_E4-site-prevalence-escalation.md
    """
    if not prevalence:
        return
    from api.services.prevalence import site_hygiene_score

    ws_prev = wb.create_sheet(title="Prevalence")
    ws_prev["A1"] = "Site Prevalence"
    ws_prev["A1"].font = _HEADER_FONT
    ws_prev["A2"] = "Site Hygiene:"
    ws_prev["B2"] = site_hygiene_score(prevalence)
    ws_prev["A2"].font = _LABEL_FONT
    ws_prev["A3"] = "Systemic defects:"
    ws_prev["B3"] = sum(1 for p in prevalence if p.tier == "systemic")
    ws_prev["A3"].font = _LABEL_FONT

    headers = ["Issue", "Code", "Category", "Severity", "Pages affected",
               "Indexable pages", "Share", "Tier"]
    for col, h in enumerate(headers, 1):
        ws_prev.cell(row=5, column=col, value=h).font = _LABEL_FONT
    row = 6
    for p in prevalence:
        values = [p.human_description, p.code, p.category, p.severity,
                  p.pages_affected, p.indexable_pages, round(p.share, 4), p.tier]
        for col, v in enumerate(values, 1):
            ws_prev.cell(row=row, column=col, value=v)
        row += 1


def _sheet_performance(wb, performance) -> None:
    """The Performance tab (E3.4): site totals, top pages, seen-but-not-clicked.

    Excel parity with the PDF: the same ranking must be reachable from every
    export surface, not just the one that happened to be wired first (P25).
    Spec: docs/pending/2026-08-29_E3-performance-data-in-report.md#E3.4
    """
    if not performance:
        return

    ws_perf = wb.create_sheet(title="Performance")
    ws_perf["A1"] = "Search Performance"
    ws_perf["A1"].font = _HEADER_FONT
    ws_perf["A2"] = performance.get("source", "")
    ws_perf["A3"] = "Periods:"
    ws_perf["B3"] = ", ".join(performance.get("periods") or [])
    ws_perf["A3"].font = _LABEL_FONT
    if performance.get("is_stale"):
        ws_perf["A4"] = "Data age (days):"
        ws_perf["B4"] = performance.get("data_age_days")
        ws_perf["A4"].font = _LABEL_FONT

    site_rows = [
        ("Impressions", performance.get("total_impressions", 0)),
        ("Clicks", performance.get("total_clicks", 0)),
        ("Average CTR", performance.get("site_ctr", 0.0)),
        ("GA4 sessions", performance.get("total_sessions", 0)),
        ("Conversions", performance.get("total_conversions", 0)),
        ("AI-assistant sessions", performance.get("total_ai_referral_sessions", 0)),
        ("Pages with data", performance.get("pages_with_data", 0)),
    ]
    row = 6
    for label, value in site_rows:
        ws_perf.cell(row=row, column=1, value=label).font = _LABEL_FONT
        ws_perf.cell(row=row, column=2, value=value)
        row += 1

    row += 1
    shown = len(performance.get("top_by_impressions") or [])
    with_data = performance.get("pages_with_data", shown)
    label = (f"Top {shown} pages by impressions (of {with_data} pages with data)"
             if with_data > shown else "Pages by impressions")
    ws_perf.cell(row=row, column=1, value=label).font = _LABEL_FONT
    row += 1
    headers = ["URL", "Impressions", "Clicks", "CTR", "Avg position",
               "Sessions", "Conversions", "Health", "Period"]
    for col, h in enumerate(headers, 1):
        ws_perf.cell(row=row, column=col, value=h).font = _LABEL_FONT
    row += 1
    # NOTE: this list arrives already capped at `top_n` by
    # build_performance_summary. The count above says so rather than letting
    # the sheet imply completeness (rule 6) — an earlier comment here claimed
    # "uncapped on purpose", which was simply untrue.
    for r in performance.get("top_by_impressions") or []:
        for col, key in enumerate(_PERF_ROW_KEYS, 1):
            ws_perf.cell(row=row, column=col, value=r.get(key))
        row += 1

    if performance.get("low_ctr_high_impression"):
        row += 1
        ws_perf.cell(row=row, column=1,
                     value="Seen but not clicked (above-median impressions, "
                           "below-average CTR)").font = _LABEL_FONT
        row += 1
        for col, h in enumerate(headers, 1):
            ws_perf.cell(row=row, column=col, value=h).font = _LABEL_FONT
        row += 1
        for r in performance["low_ctr_high_impression"]:
            for col, key in enumerate(_PERF_ROW_KEYS, 1):
                ws_perf.cell(row=row, column=col, value=r.get(key))
            row += 1


def _sheet_priority_pages(wb, priority_pages) -> None:
    """The Priority Pages tab (E3.4): the ranked work queue."""
    if not priority_pages:
        return

    ws_pri = wb.create_sheet(title="Priority Pages")
    ws_pri["A1"] = "Page Priority Work Queue"
    ws_pri["A1"].font = _HEADER_FONT
    headers = ["Rank", "URL", "Bucket", "Health", "Citability",
               "Clicks", "Impressions", "CTR", "Position", "Conversions",
               "Review flags"]
    for col, h in enumerate(headers, 1):
        ws_pri.cell(row=3, column=col, value=h).font = _LABEL_FONT
    row = 4
    for r in priority_pages:
        gsc = r.get("gsc") or {}
        flag = r.get("review_flag") or {}
        reasons = flag.get("reasons") if isinstance(flag, dict) else getattr(flag, "reasons", None)
        values = [
            r.get("priority_rank"), r.get("url"), r.get("bucket"),
            r.get("health_score"), r.get("citability_grade"),
            gsc.get("clicks"), gsc.get("impressions"), gsc.get("ctr"),
            gsc.get("position"), gsc.get("conversions"),
            "; ".join(reasons) if reasons else "",
        ]
        for col, v in enumerate(values, 1):
            ws_pri.cell(row=row, column=col, value=v)
        row += 1


def _sheet_image_details(wb, images) -> None:
    """The Image Details tab: one row per image.

    Called by `_sheet_images`, not by the orchestrator. See the module
    docstring: in the original this sheet was created inside the Images guard,
    so a job with an image list but no image summary got neither sheet.
    """
    if not images or len(images) == 0:
        return

    ws_img_list = wb.create_sheet(title="Image Details")
    img_headers = ["Score", "Filename", "URL", "Alt Text", "Size (KB)",
                   "Dimensions", "Format", "Load Time (ms)", "Issues"]
    ws_img_list.append(img_headers)

    for cell in ws_img_list[1]:
        cell.font = _LABEL_FONT
        cell.fill = _HEADER_FILL
        cell.alignment = Alignment(horizontal="center")

    for img in images:
        # Normalize to dict if ImageInfo object
        d = img.to_dict() if hasattr(img, 'to_dict') else img if isinstance(img, dict) else {}
        score = d.get('overall_score', 0)
        filename = d.get('filename', '')
        url = d.get('url', '')
        alt = d.get('alt', '')
        size_bytes = d.get('file_size_bytes')
        size_kb = round(size_bytes / 1024, 1) if size_bytes else 0
        width = d.get('width', 0)
        height = d.get('height', 0)
        fmt = d.get('format', '')
        load_time = d.get('load_time_ms', 0)
        issues_list = d.get('issues', [])

        dimensions = f"{width}x{height}" if width and height else ""
        issues_str = ", ".join(issues_list) if issues_list else ""

        ws_img_list.append([
            round(score) if score else 0,
            filename or "",
            url or "",
            alt or "",
            size_kb or 0,
            dimensions,
            (fmt or "").upper(),
            load_time or 0,
            issues_str
        ])

    ws_img_list.column_dimensions['A'].width = 8
    ws_img_list.column_dimensions['B'].width = 30
    ws_img_list.column_dimensions['C'].width = 60
    ws_img_list.column_dimensions['D'].width = 40
    ws_img_list.column_dimensions['E'].width = 12
    ws_img_list.column_dimensions['F'].width = 15
    ws_img_list.column_dimensions['G'].width = 10
    ws_img_list.column_dimensions['H'].width = 15
    ws_img_list.column_dimensions['I'].width = 50

    ws_img_list.auto_filter.ref = ws_img_list.dimensions


def _sheet_images(wb, job, image_summary, images) -> None:
    """The Images tab: health score, coverage, formats, top issues.

    Ends by calling `_sheet_image_details`, which is deliberately nested
    inside this sheet's guard rather than standing beside it.
    """
    if not (image_summary and image_summary.get("total_images", 0) > 0):
        return

    ws_img = wb.create_sheet(title="Images")
    ws_img["A1"] = "Image Health Report"
    ws_img["A1"].font = _HEADER_FONT

    ws_img["A3"] = "Image Health Score:"
    ws_img["B3"] = f"{image_summary.get('image_health_score', 0)}%"
    ws_img["A3"].font = _LABEL_FONT

    # E1.4 (P25/rule 6): the coverage disclosure must reach every surface,
    # not just the PDF — a bare "Total Images: 150" over a 1,284-image site
    # is the exact shape E1 was fixing.
    seen = getattr(job, "images_seen_total", None)
    collected = getattr(job, "images_collected", None)
    if seen and collected is not None and seen > collected:
        ws_img["D3"] = f"Coverage: analysed {collected} of {seen} images found"
        ws_img["D3"].font = _LABEL_FONT

    ws_img["A4"] = "Total Images:"
    ws_img["B4"] = image_summary.get("total_images", 0)
    ws_img["A4"].font = _LABEL_FONT

    ws_img["A5"] = "Total Size:"
    ws_img["B5"] = f"{image_summary.get('total_size_kb', 0)} KB"
    ws_img["A5"].font = _LABEL_FONT

    ws_img["A6"] = "Avg Load Time:"
    ws_img["B6"] = f"{image_summary.get('avg_load_time_ms', 0)}ms"
    ws_img["A6"].font = _LABEL_FONT

    # Format breakdown
    ws_img["A8"] = "Images by Format"
    ws_img["A8"].font = _SECTION_FONT
    row_num = 9
    for fmt, count in sorted(image_summary.get("by_format", {}).items(), key=lambda x: -x[1]):
        ws_img[f"A{row_num}"] = fmt.upper()
        ws_img[f"B{row_num}"] = count
        row_num += 1

    # Top issues
    row_num += 1
    ws_img[f"A{row_num}"] = "Top Image Issues"
    ws_img[f"A{row_num}"].font = _SECTION_FONT
    row_num += 1
    for code, count in sorted(image_summary.get("by_issue", {}).items(), key=lambda x: -x[1])[:10]:
        ws_img[f"A{row_num}"] = code.replace('IMG_', '').replace('_', ' ').title()
        ws_img[f"B{row_num}"] = count
        row_num += 1

    ws_img.column_dimensions['A'].width = 30
    ws_img.column_dimensions['B'].width = 20

    _sheet_image_details(wb, images)


def _sheet_issue_categories(wb, issues) -> None:
    """One tab per issue category, in sorted order, each with an auto-filter."""
    from collections import defaultdict

    by_cat = defaultdict(list)
    for i in issues:
        by_cat[i.category].append(i)

    # Sort categories for consistent tab order
    sorted_cats = sorted(by_cat.keys())

    from api.services.issue_evidence import evidence_for_excel

    for cat in sorted_cats:
        # Excel titles must be < 31 chars
        sheet_name = cat.replace('_', ' ').title()[:30]
        ws = wb.create_sheet(title=sheet_name)

        # E2: linking pages travel with broken-link rows so the "full list is in
        # the spreadsheet export" line in the UI and the PDF is actually true.
        headers = ["Severity", "URL", "Issue Code", "Description", "Recommendation",
                   "What to look for", "Linking pages", "Linking pages (total)"]
        ws.append(headers)

        # Style headers
        for cell in ws[1]:
            cell.font = _LABEL_FONT
            cell.fill = _HEADER_FILL
            cell.alignment = Alignment(horizontal="center")

        for issue in by_cat[cat]:
            extra = getattr(issue, "extra", None) or {}
            linking = extra.get("occurrence_urls") or []
            # Uncapped on purpose, and this time verifiably so: the PDF caps its
            # evidence list and points the reader here for the rest.
            try:
                evidence = evidence_for_excel(issue.issue_code, extra)
            except Exception:
                evidence = ""
            ws.append([
                issue.severity.upper(),
                issue.page_url or "Site-wide",
                issue.issue_code,
                issue.description,
                issue.recommendation,
                evidence,
                "\n".join(linking) if linking else "",
                extra.get("occurrence_urls_total") if linking else None,
            ])

        # Formatting
        ws.column_dimensions['A'].width = 12
        ws.column_dimensions['B'].width = 60
        ws.column_dimensions['C'].width = 25
        ws.column_dimensions['D'].width = 60
        ws.column_dimensions['E'].width = 60
        ws.column_dimensions['F'].width = 70
        ws.column_dimensions['G'].width = 70
        ws.column_dimensions['H'].width = 20

        # Add auto-filter
        ws.auto_filter.ref = ws.dimensions


def generate_excel_report(
    job: CrawlJob,
    issues: list[Issue],
    summary: dict,
    image_summary: dict = None,
    images: list = None,
    performance: dict | None = None,
    priority_pages: list[dict] | None = None,
    prevalence: list | None = None,
    priority_pages_for_roadmap: list[dict] | None = None,
    filter_note: str | None = None,
    all_issues: list[Issue] | None = None,
) -> bytes:
    """Generate a multi-sheet Excel workbook from crawl data.

    `issues` is what gets LISTED (filtered for this domain, if rules exist).
    `all_issues` is what the workbook REASONS FROM — defaults to `issues`, so
    an unfiltered caller is unaffected.

    The call order below is the workbook's tab order. Each builder decides for
    itself whether its sheet exists; see the module docstring.
    """
    all_issues = issues if all_issues is None else all_issues
    wb = Workbook()

    _sheet_summary(wb, job, summary, all_issues=all_issues, filter_note=filter_note)
    _sheet_ai_readiness(wb, job, issues, all_issues=all_issues)
    _sheet_roadmap(wb, issues, prevalence=prevalence,
                   priority_pages=priority_pages,
                   priority_pages_for_roadmap=priority_pages_for_roadmap)
    _sheet_web_vitals(wb, getattr(job, "web_vitals", None))
    _sheet_prevalence(wb, prevalence)
    _sheet_performance(wb, performance)
    _sheet_priority_pages(wb, priority_pages)
    _sheet_images(wb, job, image_summary, images)
    _sheet_issue_categories(wb, issues)

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
