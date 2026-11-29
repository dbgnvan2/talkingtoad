"""Phase 5 — an AI analysis that did not happen must not produce numbers.

Spec: docs/pending/2026-11-28_dashboard-accuracy-remediation.md §7

`analyze_image_with_ai` had five exits and four of them fabricated scores:

    SSRF_BLOCKED             → accuracy 0, quality 0, semantic 0
    IMAGE_FETCH_FAILED       → accuracy 0, quality 0, semantic 0
    NO_API_KEY               → accuracy 0, quality 0, semantic 0
    AI_ANALYSIS_ERROR        → accuracy 0, quality 0, semantic 0
    AI_RESPONSE_PARSE_ERROR  → accuracy 50, quality 50, semantic 50

None carried a failure flag, and `AI_RESPONSE_PARSE_ERROR` occurs exactly once
in the repo — at its own creation site. It is not in `_CATALOGUE`, so nothing
renders it as a finding; the three 50s rendered instead, as "Accuracy: 50/100".

The 50s were the worse half, because they are plausible. The zeros were worse
in a different way: `/images/analyze-ai` read the components back and filed
`IMG_ALT_INACCURATE` and `IMG_ALT_LOW_QUALITY` on `score < 70`, so every one of
these five failures wrote two findings and a score onto the stored image. A
missing API key produced an accessibility finding about a photograph nobody had
looked at.

The GEO sibling in the same module had the right contract from the start
(`success: False` plus a reason), which is the recurring shape: the defect is
one branch away from code that is already correct (P13).
"""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from api.models.image import ImageInfo
from api.services import ai_analyzer
from api.services.ai_analyzer import (
    _parse_image_analysis_response,
    analyze_image_with_ai,
)

SCORE_KEYS = ("accuracy_score", "quality_score", "semantic_score")


def _no_scores(out: dict, where: str) -> None:
    assert out.get("success") is False, f"{where}: no failure flag"
    for key in SCORE_KEYS:
        assert key not in out, (
            f"{where}: returned {key}={out[key]!r} for an analysis that did "
            "not happen — a number the UI cannot tell from a measurement"
        )


# ---------------------------------------------------------------------------
# The parse helper
# ---------------------------------------------------------------------------


class TestTheParseHelper:
    @pytest.mark.parametrize("text", [
        "I'm sorry, I can't help with that.",   # a refusal
        "",                                      # an empty completion
        "Here you go: accuracy 90, quality 85",  # prose, not JSON
        "```json\n{not json at all}\n```",       # fenced but broken
        "[1, 2, 3]",                             # valid JSON, wrong shape
        '"a string"',                            # valid JSON, wrong shape
    ])
    def test_unparseable_replies_return_no_scores(self, text):
        _no_scores(_parse_image_analysis_response(text, "alt"), repr(text[:30]))

    def test_the_reason_is_in_plain_words(self):
        out = _parse_image_analysis_response("nope", "alt")
        assert out["error"] and len(out["error"]) > 30
        assert "JSON" in out["error"] or "object" in out["error"]
        assert out["raw_response"] == "nope", (
            "the raw reply is what a person debugging a bad response needs; "
            "it must be labelled as unparsed, not dropped"
        )

    def test_no_suggested_alt_is_echoed_back_on_failure(self):
        """The defect that reached the button. `suggested_alt` used to be set
        to `current_alt`, which the panel printed in a green "Suggested Alt
        Text" box above "Apply to WordPress" — an offer to write the existing
        value back as a model's recommendation."""
        out = _parse_image_analysis_response("nope", "A photo of the garden")
        assert "suggested_alt" not in out, (
            f"the current alt text came back as a suggestion: "
            f"{out.get('suggested_alt')!r}"
        )

    def test_a_fenced_valid_reply_still_parses(self):
        out = _parse_image_analysis_response(
            '```json\n{"description": "d", "accuracy_score": 90, '
            '"quality_score": 80}\n```')
        assert out["success"] is True
        assert out["semantic_score"] == 85

    def test_semantic_score_is_the_mean_of_what_was_measured(self):
        both = _parse_image_analysis_response(
            '{"accuracy_score": 80, "quality_score": 70}')
        assert both["semantic_score"] == 75
        one = _parse_image_analysis_response('{"accuracy_score": 40}')
        assert one["semantic_score"] == 40, (
            "averaging in a zero for a field the model never sent reports a "
            "measured failure where there is no measurement (P31)"
        )
        neither = _parse_image_analysis_response('{"description": "d"}')
        assert neither["semantic_score"] is None

    def test_adversarial_a_boolean_is_not_a_score(self):
        """`isinstance(True, int)` is True in Python, so a reply carrying
        `"accuracy_score": true` would average to 1/100 — a measured-looking
        near-zero derived from a non-number."""
        out = _parse_image_analysis_response(
            '{"accuracy_score": true, "quality_score": 80}')
        assert out["semantic_score"] == 80, (
            f"a boolean was counted as a score: {out['semantic_score']!r}"
        )

    def test_adversarial_a_string_score_is_not_a_score(self):
        out = _parse_image_analysis_response('{"accuracy_score": "high"}')
        assert out["semantic_score"] is None

    def test_a_model_claiming_success_false_is_not_overridden(self):
        """`setdefault`, not assignment: if a reply says it failed, saying it
        succeeded on its behalf is the same fabrication one layer up."""
        out = _parse_image_analysis_response('{"success": false, "error": "x"}')
        assert out["success"] is False


# ---------------------------------------------------------------------------
# The four sibling failure paths
# ---------------------------------------------------------------------------


class TestEveryFailurePathSharesTheContract:
    async def test_a_private_address_is_refused_without_scores(self):
        out = await analyze_image_with_ai("http://169.254.169.254/latest/meta-data/")
        _no_scores(out, "SSRF_BLOCKED")
        assert out["issues"] == ["SSRF_BLOCKED"]

    async def test_a_fetch_failure_returns_no_scores(self):
        with patch.object(ai_analyzer, "_fetch_image_bytes",
                          AsyncMock(side_effect=ValueError("404 Not Found"))):
            out = await analyze_image_with_ai("https://e.test/missing.png")
        _no_scores(out, "IMAGE_FETCH_FAILED")
        assert "404 Not Found" in out["error"]

    async def test_a_missing_api_key_returns_no_scores(self):
        from api.services.ai_router import ProviderAuthError

        with patch.object(ai_analyzer, "_fetch_image_bytes",
                          AsyncMock(return_value=(b"\x89PNG", "image/png"))), \
             patch.object(ai_analyzer.ai_router, "call_vision",
                          AsyncMock(side_effect=ProviderAuthError("no key"))):
            out = await analyze_image_with_ai("https://e.test/a.png")
        _no_scores(out, "NO_API_KEY")
        assert out["issues"] == ["NO_API_KEY"]

    async def test_a_provider_error_returns_no_scores(self):
        with patch.object(ai_analyzer, "_fetch_image_bytes",
                          AsyncMock(return_value=(b"\x89PNG", "image/png"))), \
             patch.object(ai_analyzer.ai_router, "call_vision",
                          AsyncMock(side_effect=RuntimeError("502 upstream"))):
            out = await analyze_image_with_ai("https://e.test/a.png")
        _no_scores(out, "AI_ANALYSIS_ERROR")
        assert "502 upstream" in out["error"]

    async def test_the_happy_path_still_returns_scores(self):
        """The control. "Return no scores" is satisfied by returning none ever."""
        from types import SimpleNamespace

        with patch.object(ai_analyzer, "_fetch_image_bytes",
                          AsyncMock(return_value=(b"\x89PNG", "image/png"))), \
             patch.object(ai_analyzer.ai_router, "call_vision", AsyncMock(
                 return_value=SimpleNamespace(content=(
                     '{"description": "A garden bed", "suggested_alt": "Garden '
                     'bed in bloom", "accuracy_score": 60, "quality_score": 55,'
                     ' "issues": ["alt text too generic"]}')))):
            out = await analyze_image_with_ai("https://e.test/a.png", "garden")
        assert out["success"] is True
        assert out["semantic_score"] == 57
        assert out["suggested_alt"] == "Garden bed in bloom"


# ---------------------------------------------------------------------------
# The endpoint: a failed analysis must not write findings or scores
# ---------------------------------------------------------------------------


async def _stored_image(store, *, job_id="j", url="https://e.test/a.png"):
    from datetime import datetime, timezone

    from api.models.job import CrawlJob, CrawlSettings

    await store.create_job(CrawlJob(
        job_id=job_id, target_url="https://e.test", status="complete",
        pages_crawled=1, settings=CrawlSettings(),
        started_at=datetime(2026, 11, 1, tzinfo=timezone.utc)))
    await store.save_images([ImageInfo(
        url=url, page_url="https://e.test/p", job_id=job_id,
        alt="A photo of the garden", semantic_score=72.0, issues=[])])
    return url


class TestTheEndpointDoesNotInventFindings:
    @pytest.mark.parametrize("failure", [
        {"success": False, "error": "unparseable", "issues": ["AI_RESPONSE_PARSE_ERROR"]},
        {"success": False, "error": "no key", "issues": ["NO_API_KEY"]},
    ])
    async def test_a_failed_analysis_writes_nothing(
        self, failure, api_client, auth_headers, test_store
    ):
        """What a correct-looking but wrong result looked like: HTTP 200, two
        alt-text findings and semantic_score 50, from a reply nobody parsed."""
        url = await _stored_image(test_store)
        with patch("api.services.ai_analyzer.analyze_image_with_ai",
                   AsyncMock(return_value=failure)):
            r = await api_client.post(
                f"/api/crawl/j/images/analyze-ai?image_url={url}",
                headers=auth_headers)
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["analysis"]["success"] is False
        assert body["updated_scores"] is None, (
            "a failure reported updated scores, which is the claim that a "
            "measurement happened"
        )

        img = await test_store.get_image_by_url("j", url)
        assert img.semantic_score == 72.0, (
            f"the stored score was overwritten with {img.semantic_score!r} by "
            "an analysis that did not run"
        )
        assert img.issues == [], (
            f"findings invented from a failed analysis: {img.issues}"
        )

    async def test_a_real_low_score_still_files_its_findings(
        self, api_client, auth_headers, test_store
    ):
        """The control, and the behaviour the product needs: a genuine
        measurement below 70 must still produce both findings."""
        url = await _stored_image(test_store)
        good = {"success": True, "description": "d", "suggested_alt": "a",
                "accuracy_score": 40, "quality_score": 50, "semantic_score": 45,
                "issues": []}
        with patch("api.services.ai_analyzer.analyze_image_with_ai",
                   AsyncMock(return_value=good)):
            r = await api_client.post(
                f"/api/crawl/j/images/analyze-ai?image_url={url}",
                headers=auth_headers)
        assert r.status_code == 200, r.text
        img = await test_store.get_image_by_url("j", url)
        assert img.semantic_score == 45
        assert set(img.issues) == {"IMG_ALT_INACCURATE", "IMG_ALT_LOW_QUALITY"}

    async def test_a_reply_with_no_component_scores_files_no_findings(
        self, api_client, auth_headers, test_store
    ):
        """A well-formed reply can omit a score. `None < 70` used to be
        `0 < 70` here, so a missing score filed the finding a zero would."""
        url = await _stored_image(test_store)
        partial = {"success": True, "description": "d", "suggested_alt": "a",
                   "semantic_score": None, "issues": []}
        with patch("api.services.ai_analyzer.analyze_image_with_ai",
                   AsyncMock(return_value=partial)):
            r = await api_client.post(
                f"/api/crawl/j/images/analyze-ai?image_url={url}",
                headers=auth_headers)
        assert r.status_code == 200, r.text
        img = await test_store.get_image_by_url("j", url)
        assert img.issues == []
        assert img.semantic_score is None, (
            "a score the model did not return must stay unmeasured, not "
            "inherit the previous one as though it had been re-measured"
        )


class TestTheFabricatedCodeIsGone:
    def test_no_failure_path_returns_a_score_key(self):
        """Derived from the source, so a sixth failure path added later that
        fabricates scores turns this red without anyone remembering to."""
        import ast
        import inspect

        src = inspect.getsource(analyze_image_with_ai)
        tree = ast.parse(inspect.cleandoc(src))
        offenders = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Return) or not isinstance(node.value, ast.Dict):
                continue
            keys = {k.value for k in node.value.keys
                    if isinstance(k, ast.Constant)}
            if keys & set(SCORE_KEYS):
                offenders.append(sorted(keys & set(SCORE_KEYS)))
        assert not offenders, (
            f"a literal dict with score keys is returned from "
            f"analyze_image_with_ai: {offenders}"
        )
