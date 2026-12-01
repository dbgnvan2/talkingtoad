"""The Excel export's per-sheet builders, and the two invariants of the split.

Spec: docs/pending/2026-11-30_phase9-decomposition.md §5 (item 9.3, B5)

`generate_excel_report` was one 517-line function and is now an orchestrator
over ten builders, nine of which it calls: `_sheet_image_details` is called by
`_sheet_images`, because in the original the details sheet was created inside
the Images guard and hoisting it changes the output (see below). The PDF side
of this item published a count of what was called as a count of what exists,
twice, and this is the same count in its other home. `tests/test_report_output_survives_refactor.py` pins the
*output* against a golden snapshot, which is what the spec's acceptance
criterion asks for. This file pins the two things that snapshot cannot see,
because the fixture it uses does not reach them:

1. **Tab order.** openpyxl appends each `create_sheet` to the end, so the
   order of calls in the orchestrator IS the order of tabs. Nothing about a
   per-sheet function makes that visible, and a reordered call list produces a
   workbook that is correct cell by cell and wrong to use. `_EXPECTED_TABS`
   records the order explicitly so a reorder is red.

2. **"Image Details" is nested inside the Images guard.** In the original the
   details sheet was created *inside*
   `if image_summary and total_images > 0:`. The obvious decomposition gives
   each builder its own guard and calls both from the orchestrator -- which
   silently adds a sheet for a job that has an image list and no image
   summary. `test_image_details_is_absent_without_an_image_summary` is the
   adversarial case: it fails against that version and passes against this
   one.

WHAT IS DELIBERATELY PINNED AS-IS. The `ai_readiness` category sheet collides
with the "AI Readiness" tab, so openpyxl renames it "Ai Readiness1". That is
pre-existing behaviour, not something the split introduced, and a reader
hunting for AI-readiness rows has to know to open a tab with a stray digit on
it. It is recorded in TODO.md as an adjacent and pinned here so that fixing it
is a decision someone makes rather than a diff someone notices.
"""
from __future__ import annotations

import ast
import inspect
import io
from pathlib import Path

import openpyxl
import pytest
from openpyxl import Workbook

from api.models.issue import Issue
from api.models.job import CrawlJob
from api.services import excel_generator as EG
from api.services.excel_generator import generate_excel_report
from api.services.prevalence import Prevalence

TARGET = "https://example.com"

# The tab order a full workbook produces, and therefore the order the
# orchestrator must call its builders in. The trailing names are the
# per-category sheets, sorted, with the collision noted in the docstring.
_EXPECTED_TABS = [
    "Summary", "AI Readiness", "Roadmap", "Web Vitals", "Prevalence",
    "Performance", "Priority Pages", "Images", "Image Details",
    "Ai Readiness1", "Heading", "Metadata",
]

_ROWS = (
    ("metadata", "TITLE_MISSING", "critical"),
    ("heading", "H1_MISSING", "warning"),
    ("ai_readiness", "LLMS_TXT_MISSING", "info"),
)


def _job() -> CrawlJob:
    job = CrawlJob(target_url=TARGET)
    job.llms_txt_custom = "# llms.txt body"
    job.images_seen_total = 40
    job.images_collected = 7
    job.web_vitals = {"rows": [{"url": f"{TARGET}/a", "source": "FIELD",
                                "lcp_ms": 2400, "inp_ms": 180, "cls": 0.08,
                                "performance_score": 71,
                                "unavailable_reason": None}]}
    return job


def _issues(job: CrawlJob) -> list[Issue]:
    return [Issue(job_id=job.job_id, page_url=f"{TARGET}/p{n}", category=c,
                  severity=s, issue_code=code, description=f"{code} here",
                  recommendation="Fix it")
            for n, (c, code, s) in enumerate(_ROWS)]


def _summary() -> dict:
    return {"health_score": 72, "agent_health_score": 64, "pages_crawled": 12,
            "total_issues": len(_ROWS),
            "by_category_scored": {c: 1 for c, _, _ in _ROWS}}


def _prevalence() -> list[Prevalence]:
    return [Prevalence(code="TITLE_MISSING", human_description="Missing titles",
                       category="metadata", severity="critical", impact=3,
                       pages_affected=9, indexable_pages=12, share=0.75,
                       tier="systemic", tier_label="Systemic", tier_weight=3)]


def _performance() -> dict:
    return {"source": "GSC", "periods": ["2026-11"], "is_stale": True,
            "data_age_days": 5, "total_impressions": 1000, "total_clicks": 40,
            "site_ctr": 0.04, "total_sessions": 300, "total_conversions": 7,
            "total_ai_referral_sessions": 11, "pages_with_data": 25,
            "top_by_impressions": [{"url": f"{TARGET}/a", "impressions": 500,
                                    "clicks": 20, "ctr": 0.04, "position": 8.1,
                                    "sessions": 100, "conversions": 3,
                                    "health_score": 61, "period": "2026-11"}],
            "low_ctr_high_impression": [{"url": f"{TARGET}/b", "impressions": 400,
                                         "clicks": 2, "ctr": 0.005,
                                         "position": 12.0, "sessions": 40,
                                         "conversions": 0, "health_score": 48,
                                         "period": "2026-11"}]}


def _priority() -> list[dict]:
    return [{"priority_rank": 1, "url": f"{TARGET}/a", "bucket": "fix_first",
             "health_score": 61, "citability_grade": "C",
             "gsc": {"clicks": 20, "impressions": 500, "ctr": 0.04,
                     "position": 8.1, "conversions": 3},
             "review_flag": {"reasons": ["stale", "thin"]}}]


def _image_summary() -> dict:
    return {"total_images": 40, "image_health_score": 58, "total_size_kb": 2048,
            "avg_load_time_ms": 310, "by_format": {"jpeg": 20, "png": 15},
            "by_issue": {"IMG_ALT_MISSING": 12}}


def _images() -> list[dict]:
    return [{"overall_score": 61.4, "filename": "a.jpg", "url": f"{TARGET}/a.jpg",
             "alt": "", "file_size_bytes": 204800, "width": 1200, "height": 800,
             "format": "jpeg", "load_time_ms": 220, "issues": ["IMG_ALT_MISSING"]}]


def _everything() -> dict:
    job = _job()
    issues = _issues(job)
    return dict(job=job, issues=issues, summary=_summary(),
                image_summary=_image_summary(), images=_images(),
                performance=_performance(), priority_pages=_priority(),
                prevalence=_prevalence(), priority_pages_for_roadmap=_priority(),
                filter_note="Showing example.com only", all_issues=issues)


def _tabs(data: bytes) -> list[str]:
    return openpyxl.load_workbook(io.BytesIO(data)).sheetnames


class TestTabOrderIsTheCallOrder:
    """The one property a per-sheet split can break without changing a cell."""

    def test_a_full_workbook_has_the_recorded_tab_order(self):
        assert _tabs(generate_excel_report(**_everything())) == _EXPECTED_TABS

    def test_the_orchestrator_calls_its_builders_in_that_order(self):
        """Pin the call sequence itself, not only its effect.

        The test above fails on a reorder, but so would a dozen unrelated
        changes. This one says what the orchestrator is supposed to look like,
        so a reorder is diagnosed rather than merely detected.
        """
        tree = ast.parse(inspect.getsource(generate_excel_report))
        called = [node.func.id for node in ast.walk(tree)
                  if isinstance(node, ast.Call)
                  and isinstance(node.func, ast.Name)
                  and node.func.id.startswith("_sheet_")]
        assert called == [
            "_sheet_summary", "_sheet_ai_readiness", "_sheet_roadmap",
            "_sheet_web_vitals", "_sheet_prevalence", "_sheet_performance",
            "_sheet_priority_pages", "_sheet_images",
            "_sheet_issue_categories",
        ]

    def test_image_details_is_not_called_by_the_orchestrator(self):
        """It is called by _sheet_images. See the next class for why."""
        source = inspect.getsource(generate_excel_report)
        assert "_sheet_image_details" not in source

    def test_summary_takes_over_the_default_sheet(self):
        """`wb.active` is renamed, so no empty "Sheet" tab survives."""
        tabs = _tabs(generate_excel_report(**_everything()))
        assert "Sheet" not in tabs
        assert tabs[0] == "Summary"


class TestImageDetailsStaysNestedInsideImages:
    """The adversarial case for the obvious-but-wrong decomposition."""

    def test_image_details_is_absent_without_an_image_summary(self):
        """A job with images and no summary gets NEITHER sheet.

        Hoisting `_sheet_image_details` to the orchestrator with its own
        `if images:` guard turns this red, which is the point of it.
        """
        kw = _everything() | {"image_summary": None}
        tabs = _tabs(generate_excel_report(**kw))
        assert "Images" not in tabs
        assert "Image Details" not in tabs

    def test_image_details_is_absent_when_the_summary_counts_zero(self):
        kw = _everything() | {"image_summary": {"total_images": 0}}
        tabs = _tabs(generate_excel_report(**kw))
        assert "Images" not in tabs
        assert "Image Details" not in tabs

    def test_images_appears_without_a_details_sheet_when_the_list_is_empty(self):
        """The converse: a summary with no per-image list is one sheet."""
        kw = _everything() | {"images": []}
        tabs = _tabs(generate_excel_report(**kw))
        assert "Images" in tabs
        assert "Image Details" not in tabs

    def test_both_appear_when_both_are_present(self):
        tabs = _tabs(generate_excel_report(**_everything()))
        assert tabs.index("Images") + 1 == tabs.index("Image Details")


class TestEachBuilderOwnsItsGuard:
    """Absent data means no sheet, and the builder decides that, not the caller."""

    @pytest.mark.parametrize("builder,args", [
        (EG._sheet_web_vitals, (None,)),
        (EG._sheet_web_vitals, ({"rows": []},)),
        (EG._sheet_prevalence, ([],)),
        (EG._sheet_performance, (None,)),
        (EG._sheet_performance, ({},)),
        (EG._sheet_priority_pages, ([],)),
        (EG._sheet_image_details, ([],)),
    ], ids=lambda v: getattr(v, "__name__", str(v))[:40])
    def test_no_data_creates_no_sheet(self, builder, args):
        wb = Workbook()
        before = list(wb.sheetnames)
        builder(wb, *args)
        assert wb.sheetnames == before

    def test_roadmap_is_absent_with_no_issues(self):
        wb = Workbook()
        before = list(wb.sheetnames)
        EG._sheet_roadmap(wb, [], prevalence=None, priority_pages=None,
                          priority_pages_for_roadmap=None)
        assert wb.sheetnames == before

    def test_images_is_absent_with_no_summary(self):
        wb = Workbook()
        before = list(wb.sheetnames)
        EG._sheet_images(wb, _job(), None, _images())
        assert wb.sheetnames == before

    def test_ai_readiness_is_created_even_with_no_ai_issues(self):
        """Unlike the rest: "FOUND" is a measurement that must be stated.

        F1 — the llms.txt verdict reads the UNFILTERED set, so a workbook with
        the AI tab missing would be a scan that never said whether the file is
        there.
        """
        wb = Workbook()
        job = _job()
        EG._sheet_ai_readiness(wb, job, [], all_issues=[])
        assert "AI Readiness" in wb.sheetnames
        assert wb["AI Readiness"]["B3"].value == "FOUND"

    def test_ai_readiness_says_missing_from_the_unfiltered_set_only(self):
        """The filtered list must not be able to flip the verdict.

        `issues` is what gets listed; `all_issues` is what the sheet reasons
        from. An empty filtered list with LLMS_TXT_MISSING in the unfiltered
        one still reads MISSING.
        """
        wb = Workbook()
        job = _job()
        missing = [i for i in _issues(job) if i.issue_code == "LLMS_TXT_MISSING"]
        EG._sheet_ai_readiness(wb, job, [], all_issues=missing)
        assert wb["AI Readiness"]["B3"].value == "MISSING"


class TestTheBuildersWriteWhatTheirSheetClaims:
    """One assertion per builder that the data reached the cells."""

    def test_summary_states_the_scores_and_the_filter_note(self):
        wb = Workbook()
        job = _job()
        EG._sheet_summary(wb, job, _summary(), all_issues=_issues(job),
                          filter_note="Showing example.com only")
        ws = wb["Summary"]
        assert ws["B4"].value == 72
        assert ws["B5"].value == 64
        assert ws["D6"].value == "Showing example.com only"

    def test_web_vitals_carries_the_not_measured_reason_column(self):
        wb = Workbook()
        rows = {"rows": [{"url": f"{TARGET}/b", "source": "LAB", "lcp_ms": None,
                          "inp_ms": None, "cls": None, "performance_score": None,
                          "unavailable_reason": "no field data"}]}
        EG._sheet_web_vitals(wb, rows)
        ws = wb["Web Vitals"]
        assert ws.cell(row=4, column=7).value == "Not measured because"
        assert ws.cell(row=5, column=7).value == "no field data"

    def test_prevalence_rounds_the_share_to_four_places(self):
        wb = Workbook()
        EG._sheet_prevalence(wb, _prevalence())
        assert wb["Prevalence"].cell(row=6, column=7).value == 0.75

    def test_performance_labels_the_cap_when_more_pages_have_data(self):
        """One row shown against 25 with data must say so (rule 6)."""
        wb = Workbook()
        EG._sheet_performance(wb, _performance())
        text = [c.value for c in wb["Performance"]["A"] if isinstance(c.value, str)]
        assert "Top 1 pages by impressions (of 25 pages with data)" in text

    def test_performance_uses_one_key_order_for_both_tables(self):
        """The two tables share `_PERF_ROW_KEYS`; a drift between them would
        put clicks under impressions in the second one only."""
        wb = Workbook()
        EG._sheet_performance(wb, _performance())
        ws = wb["Performance"]
        urls = {c.row: c.value for c in ws["A"]
                if isinstance(c.value, str) and c.value.startswith(TARGET)}
        assert len(urls) == 2, urls
        for row in urls:
            # impressions in column 2, clicks in column 3, for both tables
            assert isinstance(ws.cell(row=row, column=2).value, int)
            assert ws.cell(row=row, column=2).value > ws.cell(row=row, column=3).value
        assert len(EG._PERF_ROW_KEYS) == 9

    def test_priority_pages_joins_the_review_reasons(self):
        wb = Workbook()
        EG._sheet_priority_pages(wb, _priority())
        assert wb["Priority Pages"].cell(row=4, column=11).value == "stale; thin"

    def test_images_discloses_partial_coverage(self):
        wb = Workbook()
        EG._sheet_images(wb, _job(), _image_summary(), [])
        assert wb["Images"]["D3"].value == "Coverage: analysed 7 of 40 images found"

    def test_image_details_renders_a_missing_size_as_zero_not_blank(self):
        wb = Workbook()
        EG._sheet_image_details(wb, [{"filename": "b.png", "url": f"{TARGET}/b.png",
                                      "file_size_bytes": None, "width": 0,
                                      "height": 0, "format": "", "issues": []}])
        ws = wb["Image Details"]
        assert ws.cell(row=2, column=5).value == 0
        assert ws.cell(row=2, column=6).value == ""

    def test_issue_categories_makes_one_sorted_tab_per_category(self):
        wb = Workbook()
        job = _job()
        EG._sheet_issue_categories(wb, _issues(job))
        # "Sheet" is the untouched default here; the builder adds the rest.
        added = [n for n in wb.sheetnames if n != "Sheet"]
        assert added == ["Ai Readiness", "Heading", "Metadata"]
        assert wb["Metadata"].cell(row=2, column=1).value == "CRITICAL"


class TestTheCollidingCategoryTabIsKnown:
    """Pinned, not fixed. TODO.md carries it as an adjacent."""

    def test_the_ai_readiness_category_tab_gets_a_digit_appended(self):
        """openpyxl de-duplicates "Ai Readiness" against the "AI Readiness"
        sheet case-insensitively, so the issue rows land on "Ai Readiness1".

        If this ever starts passing with a clean name, the collision was fixed
        and the recorded adjacent should be closed with it.
        """
        tabs = _tabs(generate_excel_report(**_everything()))
        assert "Ai Readiness1" in tabs
        assert "Ai Readiness" not in tabs


class TestTheModuleIsStillSmall:
    """B5's point was weight. A guard so the split does not silently re-grow."""

    def test_no_builder_is_longer_than_the_function_it_replaced(self):
        source = Path(EG.__file__).read_text(encoding="utf-8")
        tree = ast.parse(source)
        sizes = {node.name: node.end_lineno - node.lineno + 1
                 for node in tree.body if isinstance(node, ast.FunctionDef)}
        assert sizes, "no module-level functions found"
        worst = max(sizes.items(), key=lambda kv: kv[1])
        assert worst[1] <= 120, (
            f"{worst[0]} is {worst[1]} lines. The function this split replaced "
            f"was 517; a builder over ~120 is on its way back to that. Split it "
            f"or raise this bound deliberately. Sizes: {sorted(sizes.items())}"
        )

    def test_the_orchestrator_is_a_call_list(self):
        body = ast.parse(inspect.getsource(generate_excel_report)).body[0].body
        assert len(body) <= 15, (
            f"generate_excel_report has {len(body)} statements. It is meant to "
            f"be a docstring, two assignments, nine builder calls, the buffer "
            f"assignment, wb.save() and a return -- fifteen, which is what the "
            f"bound is. A tenth sheet means raising it by one deliberately, in "
            f"the same change that adds the builder. Work belongs in a builder."
        )
