"""Phase 9 item 9.3 — the report generators' output, pinned before decomposition.

Spec: docs/pending/2026-11-30_phase9-decomposition.md §5 (B5)

`generate_pdf_report` (623 lines) and `generate_excel_report` (517) are being
broken into one function per section. The acceptance criterion for that work is
that the output does not change, so it needs pinning BEFORE a line is moved.

Raw bytes will not serve as the comparison. The PDF embeds a generation date
and openpyxl writes zip entry timestamps, so two identical runs differ as
bytes. This pins the *content* instead: the text of every PDF page, and every
sheet name with its cell values. That is also the better assertion -- it
compares what a reader sees, not the container.

The golden file is `tests/fixtures/report_golden.json`. It is regenerated only
when `TT_REGENERATE_REPORT_GOLDEN=1` is set, never automatically: a snapshot
test that rewrites its own expectation when it fails is not a test.

WHAT THIS COVERS, AND WHAT IT DOES NOT. The fixture renders 14 PDF pages and 9
worksheets: 9 of the report's 16 chapters, plus the 5 per-category chapters of
the detailed-issues section.

The seven chapters it does not reach are in `_UNREACHED_CHAPTERS` below, with
the test that does cover each. That mapping is not a prose list -- gate 14
found this docstring claiming to name every unreached section while two of them
(Off-Site Authority and WordPress Configuration) went unnamed, because a list
written by hand drifts from the code it describes. The set is now derived:
`test_the_unreached_list_is_exactly_what_the_fixture_misses` renders the
fixture, subtracts its chapters from the full chapter list, and fails if the
mapping and the measurement disagree in either direction.

"Image Details" is not in that mapping and is not an unreached chapter: this
fixture opens it as one of the five detailed-issues chapters (asserted below),
and it is separately a worksheet name, which is why the old prose list carried
it. The worksheet is covered by `tests/test_excel_sheet_builders.py`. The
sentence this replaces said it was a worksheet rather than a chapter and named
`tests/test_excel_generator.py`; gate 15 found both halves false.

Those chapters are protected through the refactor by the tests named there, not
by this file. The section list below is asserted explicitly so that a fixture
which quietly stops exercising a section fails here rather than leaving a
green test guarding nothing.
"""
from __future__ import annotations

import io
import json
import os
import re
from pathlib import Path

import openpyxl
import pypdf
import pytest

from api.models.issue import Issue
from api.models.job import CrawlJob
from api.services.excel_generator import generate_excel_report
from api.services.report_generator import generate_pdf_report

# The full chapter list and the page-leading-line reader live with the section
# tests; one list of the report's chapters, checked against the module there.
from tests.test_pdf_section_builders import _ALL_CHAPTERS, _page_headings

GOLDEN = Path(__file__).parent / "fixtures" / "report_golden.json"
REGENERATE = os.getenv("TT_REGENERATE_REPORT_GOLDEN") == "1"

TARGET = "https://example.com"

# Sections the fixture must keep reaching. A heading that stops appearing means
# the fixture changed, not that the report improved.
_PDF_SECTIONS = [
    "SEO Audit Report",
    "Executive Summary",
    "Dashboard Summary",
    "Top 10 Pages to Fix First",
    "Remediation Roadmap",
    "What to Do Next",
    "AI Readiness: llms.txt Status",
    "Image Health Summary",
    "Ai Readiness Details",
    "Broken Link Details",
    "Heading Details",
    "Image Details",
    "Metadata Details",
    "Scope, Method and Caveats",
]

# The chapters this fixture does not open, and the file that does reach each.
#
# BOTH SIDES ARE CHECKED, for different things, and neither check is the other.
# The keys are measured against a rendered report
# (test_the_unreached_list_is_exactly_what_the_fixture_misses), so an unnamed
# omission or a stale entry fails. The values are checked only for *mention* --
# the file exists and names the chapter or its renderer
# (test_every_named_file_mentions_the_chapter_it_claims). That is weak on
# purpose and the weakness is stated rather than implied: a mention is not an
# assertion, so this catches a value pointing at the wrong file (gate 15 found
# "Core Web Vitals" pointing at a file with no occurrence of "vital" in it) and
# does not prove the named file tests anything.
_UNREACHED_CHAPTERS = {
    "Search Performance": "tests/test_performance_report.py",
    # The chapter is opened by the order fixture in test_pdf_section_builders.py.
    # tests/test_web_vitals.py covers the DATA (D2) and names the chapter only in
    # its own docstring, so naming it here would be the same false attribution in
    # a quieter form.
    "Core Web Vitals": "tests/test_pdf_section_builders.py",
    "Off-Site Authority": "tests/test_offsite.py",
    "Priority Pages": "tests/test_performance_report.py",
    "Systemic Defects": "tests/test_report_roadmap.py",
    "Proposed Page Copy": "tests/test_blueprints.py",
    "WordPress Configuration": "tests/test_wp_audit.py",
}

# What a value may be checked against: the chapter heading itself, or the
# renderer that draws it.
_CHAPTER_RENDERERS = {
    "Search Performance": "_render_performance_section",
    "Core Web Vitals": "_render_web_vitals_section",
    "Off-Site Authority": "_render_offsite_section",
    "Priority Pages": "_render_priority_pages_section",
    "Systemic Defects": "_render_systemic_defects_section",
    "Proposed Page Copy": "_render_blueprints_section",
    "WordPress Configuration": "_render_wp_audit_section",
}

_XLSX_SHEETS = [
    "Summary", "AI Readiness", "Roadmap", "Images",
    "Ai Readiness1", "Broken Link", "Heading", "Image", "Metadata",
]

_ISSUE_ROWS = (
    ("metadata", "TITLE_MISSING", "critical"),
    ("heading", "H1_MISSING", "warning"),
    ("broken_link", "BROKEN_LINK_INTERNAL", "critical"),
    ("image", "IMG_ALT_MISSING", "warning"),
    ("ai_readiness", "LLMS_TXT_MISSING", "info"),
)


def _fixture():
    """One job, five issues across five categories, and a summary to match.

    Deterministic by construction except for the job id and the generation
    date, both of which `_normalise` removes.
    """
    job = CrawlJob(target_url=TARGET)
    issues = [
        Issue(job_id=job.job_id, page_url=f"{TARGET}/p",
              category=category, severity=severity, issue_code=code,
              description=f"{code} happened here",
              recommendation="Fix it")
        for category, code, severity in _ISSUE_ROWS
    ]
    summary = {
        "health_score": 72,
        "pages_crawled": 12,
        "total_issues": len(issues),
        "by_category": {category: 1 for category, _, _ in _ISSUE_ROWS},
    }
    return job, issues, summary


_DATE_PATTERNS = (
    # "2026-11-30"
    (re.compile(r"\d{4}-\d{2}-\d{2}"), "<DATE>"),
    # "November 30, 2026"
    (re.compile(r"(?:January|February|March|April|May|June|July|August|"
                r"September|October|November|December) \d{1,2}, \d{4}"), "<DATE>"),
    # a job id
    (re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"),
     "<JOB_ID>"),
)


def _normalise(value):
    """Strip the two things that legitimately differ between runs."""
    if not isinstance(value, str):
        return value
    for pattern, placeholder in _DATE_PATTERNS:
        value = pattern.sub(placeholder, value)
    return value


def _pdf_snapshot(data: bytes) -> list[str]:
    pages = pypdf.PdfReader(io.BytesIO(data)).pages
    return [_normalise(" ".join((page.extract_text() or "").split()))
            for page in pages]


def _xlsx_snapshot(data: bytes) -> dict:
    workbook = openpyxl.load_workbook(io.BytesIO(data))
    return {
        name: [[_normalise(cell) for cell in row]
               for row in workbook[name].iter_rows(values_only=True)]
        for name in workbook.sheetnames
    }


async def _snapshot() -> dict:
    job, issues, summary = _fixture()
    pdf = await generate_pdf_report(
        job, issues, summary,
        executive_summary="An executive summary paragraph.",
        image_summary={"total_images": 4},
        include_blueprints=True,
        top_pages=[{"url": f"{TARGET}/a", "issue_count": 3, "score": 61,
                    "critical": 1, "warning": 2}],
    )
    xlsx = generate_excel_report(
        job, issues, summary, image_summary={"total_images": 4})
    return {"pdf_pages": _pdf_snapshot(pdf), "xlsx_sheets": _xlsx_snapshot(xlsx)}


class TestTheSnapshotIsWorthComparing:
    """A golden file is only a net if it is stable and if it covers something."""

    @pytest.mark.asyncio
    async def test_two_runs_produce_the_same_snapshot(self):
        first, second = await _snapshot(), await _snapshot()
        assert first == second, (
            "the snapshot is not deterministic, so 'unchanged by the refactor' "
            "could not be asserted against it")

    @pytest.mark.asyncio
    async def test_the_fixture_still_reaches_every_named_pdf_section(self):
        snapshot = await _snapshot()
        text = " ".join(snapshot["pdf_pages"])
        missing = [s for s in _PDF_SECTIONS if s not in text]
        assert not missing, (
            f"the fixture no longer renders these sections, so the golden "
            f"stopped guarding them: {missing}")

    @pytest.mark.asyncio
    async def test_the_unreached_list_is_exactly_what_the_fixture_misses(self):
        """The coverage claim in this module's docstring, measured.

        Deriving it is the point. The previous version was a prose list that
        named five of the seven unreached chapters, in four bullets, and read as
        though it named all of them. Off-Site Authority and WordPress
        Configuration were the two it missed. That is the defect class --
        absence presented as a measurement -- that this whole phase exists to
        remove, and the first rewrite of this docstring got the count of it
        wrong, which is why it is spelled out here.
        """
        job, issues, summary = _fixture()
        data = await generate_pdf_report(
            job, issues, summary,
            executive_summary="An executive summary paragraph.",
            image_summary={"total_images": 4},
            include_blueprints=True,
            top_pages=[{"url": f"{TARGET}/a", "issue_count": 3, "score": 61,
                        "critical": 1, "warning": 2}])
        headings = _page_headings(data)
        opened = set(headings)
        measured = {c for c in _ALL_CHAPTERS if c not in opened}
        claimed = set(_UNREACHED_CHAPTERS)
        assert measured == claimed, (
            f"_UNREACHED_CHAPTERS disagrees with the rendered report. "
            f"Unreached but unnamed: {sorted(measured - claimed)}; "
            f"named but actually reached: {sorted(claimed - measured)}")

        # The other half of the coverage sentence: 9 chapters + 5 per-category
        # detail chapters = the 14 pages pinned above. Asserted rather than
        # inferred from the page count, because a sixth category plus a lost
        # page would leave the total at 14 and say nothing.
        assert len([h for h in headings if h in _ALL_CHAPTERS]) == 9
        assert sorted(h for h in headings if h not in _ALL_CHAPTERS) == [
            "Ai Readiness Details", "Broken Link Details", "Heading Details",
            "Image Details", "Metadata Details",
        ], ("the pages that open no known chapter should be exactly the five "
            "detailed-issues categories this fixture supplies")

    @pytest.mark.parametrize("chapter", sorted(_UNREACHED_CHAPTERS))
    def test_every_named_file_mentions_the_chapter_it_claims(self, chapter):
        """The values of the mapping, checked for the one thing a file can prove.

        Gate 14 rejected the prose list this mapping replaced. Gate 15 then
        found the replacement derived on the key side and hand-written on the
        value side, with one value -- "Core Web Vitals" -> a performance file
        containing no occurrence of "vital" -- simply false. A mapping half
        measured is still a claim.

        This asserts only that the named file exists and mentions either the
        chapter or the renderer that draws it. It does NOT assert that the file
        covers the chapter; see the note on the mapping.
        """
        root = Path(__file__).resolve().parent.parent
        named = root / _UNREACHED_CHAPTERS[chapter]
        assert named.exists(), f"{named} does not exist"

        # The renderer name is checked against the module FIRST and on its own.
        # Written as part of the `or` below it was dead whenever the chapter
        # string matched, so a typo in _CHAPTER_RENDERERS passed all seven of
        # these -- gate 16 verified that. A hand-typed map needs its own check.
        renderer = _CHAPTER_RENDERERS[chapter]
        module = (root / "api" / "services" / "report_generator.py").read_text(
            encoding="utf-8")
        assert f"def {renderer}(" in module, (
            f"_CHAPTER_RENDERERS maps {chapter!r} to {renderer}, which "
            f"report_generator.py does not define.")

        body = named.read_text(encoding="utf-8")
        assert chapter in body or renderer in body, (
            f"{_UNREACHED_CHAPTERS[chapter]} is named as the file reaching "
            f"{chapter!r}, but it mentions neither that heading nor "
            f"{renderer}. Name the file that does.")

    @pytest.mark.asyncio
    async def test_the_fixture_still_writes_every_named_sheet(self):
        snapshot = await _snapshot()
        missing = [s for s in _XLSX_SHEETS if s not in snapshot["xlsx_sheets"]]
        assert not missing, f"sheets no longer written: {missing}"

    @pytest.mark.asyncio
    async def test_the_pdf_has_the_page_count_the_fixture_implies(self):
        snapshot = await _snapshot()
        assert len(snapshot["pdf_pages"]) == 14, (
            f"14 pages were pinned; this fixture renders "
            f"{len(snapshot['pdf_pages'])}")


class TestTheOutputHasNotChanged:
    @pytest.mark.asyncio
    async def test_both_reports_match_the_golden_file(self):
        snapshot = await _snapshot()
        if REGENERATE or not GOLDEN.exists():
            if not REGENERATE:
                pytest.fail(
                    f"{GOLDEN} is missing. Regenerate it deliberately with "
                    f"TT_REGENERATE_REPORT_GOLDEN=1, having checked that the "
                    f"current output is what you mean to pin.")
            GOLDEN.parent.mkdir(parents=True, exist_ok=True)
            GOLDEN.write_text(json.dumps(snapshot, indent=1, sort_keys=True),
                              encoding="utf-8")
            pytest.skip(f"regenerated {GOLDEN}")
        golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
        assert len(snapshot["pdf_pages"]) == len(golden["pdf_pages"]), (
            "the PDF changed page count")
        for index, (now, before) in enumerate(
                zip(snapshot["pdf_pages"], golden["pdf_pages"]), 1):
            assert now == before, f"PDF page {index} changed"
        assert (set(snapshot["xlsx_sheets"]) == set(golden["xlsx_sheets"])), (
            "the workbook's sheets changed")
        for name, rows in golden["xlsx_sheets"].items():
            # JSON turns tuples into lists; compare like for like.
            assert [list(r) for r in snapshot["xlsx_sheets"][name]] == \
                   [list(r) for r in rows], f"sheet {name!r} changed"
