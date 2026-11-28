"""
"Not measured" and "measured and clean" must never render the same.

Spec:  docs/pending/2026-11-28_dashboard-accuracy-remediation.md §2.2
Why:   this is the single rule the reviewed defects break most often. A score
       defaulted to 100, an average defaulted to 100, a component defaulted to
       0, a status defaulted to "complete" and a parse failure defaulted to 50
       all say the same thing to the reader: we looked, and this is the answer.
       Four of the five had never looked.

The discipline here is EXHAUSTING THE GUARD. Wherever the code distinguishes
"not measured" from "measured and clean", this file asserts BOTH branches and
the boundary between them. A test that only covers the measured branch leaves
the defaulted branch free to lie, which is how every one of these shipped.

Each test names the distinction, not the function, because the distinction is
what must survive refactoring.
"""

from __future__ import annotations

import pytest

from api.crawler.image_analyzer import DEFAULT_CONFIG, _calculate_scores
from api.models.image import ImageInfo
from api.models.job import CrawlJob
from api.services.job_store import SQLiteJobStore


JOB_ID = "guard-job"
PAGE_URL = "https://example.org/p"


@pytest.fixture
async def store():
    async with SQLiteJobStore(db_path=":memory:") as s:
        await s.create_job(CrawlJob(job_id=JOB_ID, target_url="https://example.org"))
        yield s


def _img(**over) -> ImageInfo:
    base = dict(url="https://example.org/i.jpg", page_url=PAGE_URL, job_id=JOB_ID,
                alt="A clear and descriptive alt text for this photograph")
    base.update(over)
    return ImageInfo(**base)


# ---------------------------------------------------------------------------
# Distinction 1 — image performance: no file size vs. a measured file size
# ---------------------------------------------------------------------------

class TestPerformanceNotMeasuredVsClean:
    """`image_analyzer.py:507` returns `perf = 0` for "no data".

    Three lines below it, the technical branch returns `None` for the same
    condition and carries an AF6 comment saying that storing 0 drew "not
    measured" as "terrible (P31)". The file contradicts itself.
    """

    def test_no_file_size_is_not_measured(self):
        scores = _calculate_scores(_img(file_size_bytes=None), [], DEFAULT_CONFIG)
        assert scores["performance_score"] is None, (
            "an image whose size was never fetched must report 'not measured', "
            f"not {scores['performance_score']!r} — 0 renders as a failing bar"
        )

    def test_a_measured_clean_image_scores_well(self):
        scores = _calculate_scores(
            _img(file_size_bytes=40_000, width=800, height=600), [], DEFAULT_CONFIG)
        assert scores["performance_score"] is not None
        assert scores["performance_score"] > 50, (
            "a small, fast, well-formed image must score well — otherwise the "
            "'measured' branch is as uninformative as the defaulted one"
        )

    def test_the_two_branches_are_distinguishable(self):
        """The boundary. If both sides render alike, the guard is pointless."""
        unmeasured = _calculate_scores(_img(file_size_bytes=None), [], DEFAULT_CONFIG)
        measured = _calculate_scores(_img(file_size_bytes=40_000), [], DEFAULT_CONFIG)
        assert unmeasured["performance_score"] != measured["performance_score"]


# ---------------------------------------------------------------------------
# Distinction 2 — image technical: no dimensions vs. measured dimensions
# This one is ALREADY CORRECT (AF6). It is the positive control: if it ever
# fails, this file's own helpers are wrong rather than the product.
# ---------------------------------------------------------------------------

class TestTechnicalNotMeasuredVsClean:

    def test_no_dimensions_is_not_measured(self):
        scores = _calculate_scores(_img(width=None, height=None), [], DEFAULT_CONFIG)
        assert scores["technical_score"] is None

    def test_measured_dimensions_produce_a_score(self):
        scores = _calculate_scores(_img(width=800, height=600), [], DEFAULT_CONFIG)
        assert scores["technical_score"] is not None


# ---------------------------------------------------------------------------
# Distinction 3 — the overall score must span its real range
# ---------------------------------------------------------------------------

class TestOverallScoreRange:
    """`semantic = 100` is a hardcoded placeholder (`image_analyzer.py:546-568`)
    that carries its full 0.20 weight unconditionally, so `overall` cannot fall
    below 20 no matter how bad the image is."""

    # Every penalty the analyser can apply.
    _ALL_PENALTIES = [
        "IMG_ALT_MISSING", "IMG_ALT_MISUSED", "IMG_ALT_TOO_SHORT",
        "IMG_ALT_TOO_LONG", "IMG_ALT_GENERIC", "IMG_ALT_DUP_FILENAME",
        "IMG_OVERSIZED", "IMG_SLOW_LOAD", "IMG_POOR_COMPRESSION",
        "IMG_OVERSCALED", "IMG_FORMAT_LEGACY", "IMG_BROKEN",
        "IMG_NO_SRCSET", "IMG_DUPLICATE_CONTENT",
    ]

    def test_the_worst_image_is_not_floored(self):
        """Measured 2026-11-28: the worst image scores 23.0, and 32.9 when its
        size was never fetched. `semantic = 100` holds the floor up."""
        worst = _scores_with_codes(self._ALL_PENALTIES)
        assert worst["semantic_score"] != 100 or worst["overall_score"] < 20, (
            f"the worst representable image scores {worst['overall_score']} "
            f"with semantic_score pinned at {worst['semantic_score']} — a "
            "placeholder weighted at 0.20 puts a floor under every image, so "
            "'overall' can never report how bad anything is"
        )

    def test_an_unmeasured_component_does_not_prop_the_score_up(self):
        """The renormalisation already exists for perf and tech; semantic is
        the one component included unconditionally."""
        worst = _scores_with_codes(self._ALL_PENALTIES)
        assert worst["overall_score"] < 20, (
            f"overall is {worst['overall_score']} for an image failing every "
            "check the analyser has"
        )

    def test_more_failure_never_scores_higher(self):
        """Monotonicity, per CLAUDE.md's scoring-function review rule.

        This PASSES today (measured: 100 -> 95.5 -> 70.5 -> 23.0). It is here
        as a regression guard, because renormalising the weights in Phase 1.6
        is exactly the kind of change that can break monotonicity silently.
        """
        few = _scores_with_codes(["IMG_ALT_TOO_SHORT"])
        many = _scores_with_codes(["IMG_ALT_TOO_SHORT", "IMG_ALT_GENERIC",
                                   "IMG_OVERSIZED", "IMG_BROKEN"])
        assert many["overall_score"] <= few["overall_score"], (
            f"adding four defects RAISED the overall score from "
            f"{few['overall_score']} to {many['overall_score']}"
        )


def _scores_with_codes(codes: list[str], **img_over) -> dict:
    """Score an image whose issue codes are supplied directly.

    Built with the registry's `make_issue`, not `api.models.issue.Issue`.
    There are TWO classes named Issue — the Pydantic one in api/models with
    `.issue_code`, and the registry's with `.code` — and `_calculate_scores`
    reads `.code`. The analyser's own type annotations name the models one
    (image_analyzer.py:18), which is misleading but harmless at runtime;
    a probe built on the annotation rather than the behaviour fails in the
    TEST and looks like a product bug.
    """
    from api.crawler.checkers.registry import make_issue
    issues = [make_issue(c, page_url=PAGE_URL, job_id=JOB_ID) for c in codes]
    base = dict(file_size_bytes=500_000, width=800, height=600)
    base.update(img_over)
    return _calculate_scores(_img(**base), issues, DEFAULT_CONFIG)


# ---------------------------------------------------------------------------
# Distinction 4 — image_health_score: an HTML-only scan vs. a measured one
# ---------------------------------------------------------------------------

class TestImageHealthNotMeasuredVsClean:
    """`sqlite_store.py:1533` reads `row[0] if row and row[0] else 100`, and the
    AVG it reads is restricted to `WHERE file_size_bytes IS NOT NULL`. A scan
    that collected images but weighed none therefore reports 100.

    The zero-image branch at `:1486-1502` gets this right and cites P2/E7.4b.
    """

    async def test_images_collected_but_none_measured_is_not_measured(self, store):
        await store.save_images([_img(file_size_bytes=None, data_source="html_only")])
        summary = await store.get_image_summary(JOB_ID)
        assert summary["avg_score"] is None, (
            f"avg_score is {summary['avg_score']!r} for a scan that weighed no "
            "image — 100 reads as 'your images are perfect'"
        )
        assert summary["image_health_score"] is None, (
            f"image_health_score is {summary['image_health_score']!r} for a scan "
            "that weighed no image"
        )

    async def test_no_images_at_all_is_already_correct(self, store):
        """The branch the author wrote deliberately — the positive control."""
        summary = await store.get_image_summary(JOB_ID)
        assert summary["image_health_score"] is None
        assert summary["avg_score"] is None

    async def test_a_measured_scan_reports_a_real_average(self, store):
        await store.save_images([
            _img(url="https://example.org/a.jpg", file_size_bytes=40_000,
                 width=800, height=600, overall_score=82.0,
                 data_source="full_fetch"),
        ])
        summary = await store.get_image_summary(JOB_ID)
        assert summary["avg_score"] is not None, (
            "a scan that DID weigh its images must report a real average — "
            "otherwise this fix has broken the measured branch"
        )
        assert 0 <= summary["avg_score"] <= 100


# ---------------------------------------------------------------------------
# Distinction 5 — AI image analysis: a parse failure vs. a real analysis
# ---------------------------------------------------------------------------

class TestAiParseFailureVsRealAnalysis:
    """`ai_analyzer.py:473-480` returns `accuracy_score: 50, quality_score: 50,
    semantic_score: 50` when the model's output will not parse, flagged only by
    an `AI_RESPONSE_PARSE_ERROR` string that appears nowhere else in the repo
    and is not in `_CATALOGUE`, so nothing renders it. The three 50s reach
    `ImageAnalysisPanel.jsx:964` and read as measurements.

    The sibling fallback at `:602-608` handles the identical case correctly
    with `success: False`.
    """

    def _parse(self, text: str) -> dict:
        from api.services import ai_analyzer
        fn = getattr(ai_analyzer, "_parse_image_analysis_response", None)
        if fn is None:
            pytest.fail(
                "ai_analyzer has no _parse_image_analysis_response: the parse "
                "block at :455-480 is still inline inside the async "
                "analyze_image_with_ai, so the fabricated-50s fallback cannot "
                "be reached without mocking the vision call, the image fetch "
                "and the model pick. Phase 5 of the remediation spec extracts "
                "it as a pure helper; this test is its contract.\n"
                "Note two sibling fallbacks in the same function fabricate "
                "zeros the same way: NO_API_KEY (:440) and AI_ANALYSIS_ERROR "
                "(:446) both return semantic_score 0 with no success flag."
            )
        return fn(text, current_alt="alt")

    def test_unparseable_output_reports_failure_not_scores(self):
        out = self._parse("I'm sorry, I can't help with that.")
        assert out.get("success") is False, (
            "a parse failure must say so explicitly; instead it returned "
            f"{ {k: v for k, v in out.items() if 'score' in k} }"
        )
        for key in ("accuracy_score", "quality_score", "semantic_score"):
            assert out.get(key) is None, (
                f"{key} is {out.get(key)!r} after a parse failure — a fabricated "
                "number the UI cannot distinguish from a real one"
            )

    def test_valid_output_still_scores(self):
        out = self._parse('{"description": "d", "suggested_alt": "a", '
                          '"accuracy_score": 80, "quality_score": 70}')
        assert out.get("success") is not False
        assert out["semantic_score"] == 75

    def test_absent_score_fields_are_not_silently_zero(self):
        """`:463-465` averages two `.get(..., 0)` calls, so a response missing
        both fields scores 0 with no flag — a fabricated worst case."""
        out = self._parse('{"description": "d", "suggested_alt": "a"}')
        assert out.get("semantic_score") != 0, (
            "a response with no score fields reported semantic_score 0, which "
            "renders as a measured failure rather than as missing data"
        )
