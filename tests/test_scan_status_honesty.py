"""Phase 4 — a scan that learned nothing must not be recorded as a finished scan.

Spec: docs/pending/2026-11-28_dashboard-accuracy-remediation.md §6 (Phase 4)

Three defects, one subject: the job record and the dashboard built from it said
things the crawl had not established.

4.1  `_run_single_page_scan` set `status="complete", pages_crawled=1`
     unconditionally. `_fetch_and_check_page` already computed
     `page_unreadable` for every 4xx that `issue_for_status` has no finding for
     (401, 403, 405, 429, 451 …) and both sibling paths gate on
     `_rescan_is_conclusive`; this path consulted neither. A Cloudflare block
     or a rate limit was therefore stored as a successfully scanned page with
     zero issues — and zero issues is what a perfect page looks like. The 429
     case is the worst of them, because it is transient: a temporary block
     became a permanent clean result (P1).

     The same branch discarded the reason. The JSONResponse path wrote
     `error_message="Fetch/parse failed"` over a message that already said
     "Page timed out after 30s", and Progress.jsx printed "The crawl failed.
     Please try again." over whatever was stored — wrong advice for a 401
     (needs credentials) and for a 403 (needs the firewall opened).

4.2  `/comparison` asked for the newest TWO jobs for the domain and took
     whichever was not the one being viewed, with no ordering predicate at
     all. Open the older of two scans and the NEWER one becomes the baseline,
     which inverts the sign of every delta: a site that got worse reads as
     improved. Hence the sign assertions below — a test that only checked
     "a baseline was chosen" passes against the defect.

4.3  `confidence_label` was produced by the registry and carried through the
     router to a column that did not exist. No write, no read, so every
     consumer got None: `report_generator.py` never printed its "Evidence:"
     line and `excel_generator.py` emitted a blank column. A field computed
     and never rendered is evidence nobody can check (P25).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import httpx
import pytest
import respx

from api.models.issue import Issue
from api.models.job import CrawlJob, CrawlSettings
from api.models.page import CrawledPage
from api.routers.crawl import (
    _message_from_error_response,
    _rescan_is_conclusive,
    _unreadable_page_reason,
    get_crawl_comparison,
    scan_single_page,
)

BASE = "https://honesty.test"
# No trailing slash: the normaliser strips one, and the scan fetches the
# normalised URL. A fixture mocking the slashed form matched nothing, fell
# through to the catch-all route and quietly tested a 200.
PAGE = f"{BASE}/a-page"

# A page with nothing wrong with it. Used as the control: the point is that a
# 200 with no findings must still come back `complete`, so that the `failed`
# assertions below are about readability and not about issue count.
CLEAN_HTML = (
    "<!DOCTYPE html><html lang='en'><head>"
    "<title>A Perfectly Reasonable Page Title For Testing</title>"
    "<meta name='description' content='"
    + "A sufficiently long and entirely unremarkable meta description. " * 2
    + "'></head><body><h1>A Perfectly Reasonable Heading</h1>"
    "<p>" + " ".join(["word"] * 400) + "</p></body></html>"
)

# What a bot-blocked page actually serves: a real HTML body, with real SEO
# faults in it. The adversarial case for 4.1 — the scan CAN parse this and
# will find things wrong, so "we got issues" is not evidence we read the page.
BLOCK_PAGE_HTML = (
    "<!DOCTYPE html><html><head><title>Attention Required! | Cloudflare"
    "</title></head><body><h2>Please enable cookies.</h2>"
    "<img src='/cf.png'></body></html>"
)


async def _scan(store, *, status, html=BLOCK_PAGE_HTML, headers=None):
    with respx.mock(assert_all_mocked=False, assert_all_called=False) as rx:
        rx.get(PAGE).mock(return_value=httpx.Response(
            status, text=html,
            headers=headers or {"content-type": "text/html"}))
        rx.route().mock(return_value=httpx.Response(200, text="ok"))
        return await scan_single_page(url=PAGE, authenticated=False, store=store)


# ---------------------------------------------------------------------------
# 4.1 — an unreadable page is not a clean page
# ---------------------------------------------------------------------------


class TestAnUnreadablePageIsNotAFinishedScan:
    # Every status for which `_fetch_and_check_page` sets page_unreadable:
    # a 4xx that `issue_for_status` has no finding of its own for.
    @pytest.mark.parametrize("status", [401, 403, 405, 429, 451])
    async def test_unreadable_status_fails_the_job(self, status, test_store):
        resp = await _scan(test_store, status=status)

        assert resp["status"] == "failed", (
            f"HTTP {status} told us nothing about the page and the scan "
            f"reported {resp['status']!r}"
        )
        assert resp["page_unreadable"] is True
        assert resp["status_code"] == status
        assert str(status) in resp["reason"] or status == 0, (
            "the reason must name the status the operator will see in their "
            f"own logs; got {resp['reason']!r}"
        )

        job = await test_store.get_job(resp["job_id"])
        assert job.status == "failed"
        assert job.error_message == resp["reason"], (
            "the reason has to be STORED, not just returned — Progress.jsx "
            "and /status read it off the job"
        )
        assert job.pages_crawled == 0, (
            "pages_crawled=1 for a page nobody could read is the claim that "
            "produced the clean dashboard"
        )

    @pytest.mark.parametrize("status", [401, 403, 429])
    async def test_adversarial_findings_from_the_block_page_are_not_a_result(
        self, status, test_store
    ):
        """What would a correct-looking but wrong result look like?

        A Cloudflare interstitial is valid HTML with a real <title>, no meta
        description, an <h2> and no <h1>, and an <img> with no alt. Run the
        checkers over it and you get a plausible-looking set of findings about
        a page you never saw. The job must be `failed` even though the fetch
        produced parseable content and the checkers had plenty to say.
        """
        resp = await _scan(test_store, status=status)
        assert resp["status"] == "failed"
        assert resp["issues"] == 0, (
            "findings derived from a block page describe the block page, not "
            "the site"
        )
        issues = await test_store.get_all_issues(resp["job_id"])
        codes = {i.issue_code for i in issues}
        # The interstitial has no <h1>, no meta description and an <img> with
        # no alt. Those are the three findings a checker run over it would
        # invent, and every one of them would be a statement about Cloudflare's
        # template. (Findings about the DOMAIN are a different matter:
        # robots.txt was fetched successfully, so AI_BOT_* are measured facts
        # and stay. They do not describe the page.)
        fabrications = {"H1_MISSING", "META_DESC_MISSING", "IMG_ALT_MISSING",
                        "TITLE_TOO_SHORT", "THIN_CONTENT"}
        assert not (codes & fabrications), (
            f"findings about the block page, stored against the site's URL: "
            f"{sorted(codes & fabrications)}"
        )
        assert not any(i.page_url == PAGE for i in issues), (
            f"a finding was attributed to a page nobody read: "
            f"{[i.issue_code for i in issues if i.page_url == PAGE]}"
        )

    async def test_a_clean_200_still_completes(self, test_store):
        """The control. Without it, every assertion above is satisfied by a
        scan that fails on everything."""
        resp = await _scan(test_store, status=200, html=CLEAN_HTML)
        assert resp["status"] == "complete"
        assert resp.get("page_unreadable") in (None, False)
        job = await test_store.get_job(resp["job_id"])
        assert job.pages_crawled == 1
        assert job.error_message is None

    @pytest.mark.parametrize("status", [404, 410])
    async def test_a_gone_page_stays_conclusive_and_keeps_its_finding(
        self, status, test_store
    ):
        """404 and 410 are NOT unreadable: the answer is "this page does not
        exist", which is a finding and a true one. Folding them in with the
        403s would delete a real result to fix a false one."""
        assert _rescan_is_conclusive(status) is True
        resp = await _scan(test_store, status=status)
        assert resp["status"] == "complete", (
            "a 404 is an answer, not a failure to get one"
        )
        issues = await test_store.get_all_issues(resp["job_id"])
        assert any(i.issue_code.startswith("BROKEN_LINK") for i in issues), (
            "the one finding a 404 scan exists to produce has gone missing"
        )

    async def test_a_failed_fetch_stores_the_real_reason(self, test_store):
        """The JSONResponse path. A connection failure returns status 0 and
        never reaches the unreadable branch; its reason used to be flattened
        to "Fetch/parse failed"."""
        with respx.mock(assert_all_mocked=False, assert_all_called=False) as rx:
            rx.get(PAGE).mock(side_effect=httpx.ConnectError("nope"))
            rx.route().mock(return_value=httpx.Response(200, text="ok"))
            await scan_single_page(url=PAGE, authenticated=False,
                                   store=test_store)

        jobs = await test_store.list_recent_jobs(limit=5)
        job = next(j for j in jobs if j.target_url == PAGE)
        assert job.status == "failed"
        assert job.error_message, "a failed job with no reason is a dead end"
        assert job.error_message != "Fetch/parse failed", (
            "the specific reason _fetch_and_check_page composed was discarded"
        )
        assert job.pages_crawled == 0


class TestTheReasonCopyIsUsable:
    @pytest.mark.parametrize("status", [401, 403, 405, 429, 451, 500, 503, 418])
    async def test_every_reason_names_the_status(self, status):
        reason = _unreadable_page_reason(status)
        assert str(status) in reason, (
            f"HTTP {status} produced {reason!r}, which the operator cannot "
            "match to anything they can see"
        )
        assert len(reason) > 40, "a reason has to say something"

    async def test_transient_and_permanent_causes_read_differently(self):
        """The actionable difference between these is whether re-running
        helps. A reason that does not distinguish them is decoration."""
        transient = _unreadable_page_reason(429)
        permanent = _unreadable_page_reason(401)
        assert "temporary" in transient.lower() or "wait" in transient.lower()
        assert "temporary" not in permanent.lower(), (
            "a login wall is not temporary; telling the operator to wait "
            "sends them to do nothing"
        )

    async def test_message_extraction_survives_a_body_it_does_not_expect(self):
        """`_message_from_error_response` runs inside a failure path, so it
        must not raise. An unparseable body degrades to a stated generic, not
        to a crash and not to a fabricated cause."""
        from fastapi.responses import JSONResponse

        from api.services.error_responses import _err

        assert _message_from_error_response(
            _err("FETCH_ERROR", "Page timed out after 30s", 502)
        ) == "Page timed out after 30s"
        for junk in (JSONResponse(status_code=500, content={"nope": 1}),
                     JSONResponse(status_code=500, content=[1, 2]),
                     JSONResponse(status_code=500, content={"error": {}})):
            out = _message_from_error_response(junk)
            assert isinstance(out, str) and out


# ---------------------------------------------------------------------------
# 4.2 — the baseline is the previous scan, not "the other one"
# ---------------------------------------------------------------------------


async def _completed_job(store, *, job_id, when, findings):
    """A complete site crawl with `findings` warnings against it."""
    await store.create_job(CrawlJob(
        job_id=job_id, target_url=BASE, status="complete", pages_crawled=5,
        settings=CrawlSettings(), started_at=when))
    await store.save_pages([CrawledPage(
        job_id=job_id, url=f"{BASE}/p{i}", status_code=200, title="t",
        crawled_at=when) for i in range(5)])
    if findings:
        await store.save_issues([Issue(
            job_id=job_id, page_url=f"{BASE}/p{i % 5}", category="heading",
            severity="warning", issue_code="H1_MISSING", description="d",
            recommendation="r", impact=4) for i in range(findings)])


@pytest.fixture
async def three_scans(test_store):
    """Oldest to newest: 2 issues, then 6, then 1. The site got worse, then
    much better — so the correct deltas have different signs and a baseline
    picked off the wrong end cannot accidentally agree."""
    t0 = datetime(2026, 11, 1, 12, 0, tzinfo=timezone.utc)
    await _completed_job(test_store, job_id="old", when=t0, findings=2)
    await _completed_job(test_store, job_id="mid",
                         when=t0 + timedelta(days=7), findings=6)
    await _completed_job(test_store, job_id="new",
                         when=t0 + timedelta(days=14), findings=1)
    return test_store


class TestTheComparisonBaselineIsTheScanBefore:
    async def test_newest_compares_against_the_middle_scan(self, three_scans):
        c = await get_crawl_comparison("new", store=three_scans)
        assert c["comparison_available"] is True
        assert c["previous"]["job_id"] == "mid"
        # 1 issue now, 6 before: a real improvement, so the delta is negative.
        assert c["delta"]["total_issues"] == -5, c["delta"]
        assert c["delta"]["total_issues"] < 0, (
            "an improvement rendered as a regression"
        )

    async def test_middle_compares_against_the_oldest_not_the_newest(
        self, three_scans
    ):
        """The defect, exactly. Old code asked for the newest two jobs ("new",
        "mid"), dropped the one being viewed and used "new" — a scan that had
        not happened yet when "mid" ran."""
        c = await get_crawl_comparison("mid", store=three_scans)
        assert c["previous"]["job_id"] == "old", (
            f"baseline {c['previous']['job_id']!r} is NEWER than the scan "
            "being viewed"
        )
        # 6 issues now, 2 before: the site got worse, so the delta is positive.
        assert c["delta"]["total_issues"] == 4, c["delta"]
        assert c["delta"]["total_issues"] > 0, (
            "a regression rendered as an improvement — the sign is inverted, "
            "which is the whole defect"
        )

    async def test_the_oldest_scan_has_no_baseline(self, three_scans):
        """Nothing came before it. Under the old form it compared against
        "new", two weeks in its future."""
        c = await get_crawl_comparison("old", store=three_scans)
        assert c["comparison_available"] is False, (
            f"the first ever scan was compared against "
            f"{c.get('previous', {}).get('job_id')!r}"
        )

    async def test_health_score_delta_carries_the_same_sign(self, three_scans):
        """total_issues is one number on a dashboard full of them. If the
        baseline is wrong, every derived delta is wrong together — so pin a
        second one, and pin that they disagree in direction (more issues,
        lower score)."""
        c = await get_crawl_comparison("mid", store=three_scans)
        assert c["delta"]["total_issues"] > 0
        assert c["delta"]["health_score"] < 0, (
            "six findings scored no worse than two"
        )

    async def test_an_incomplete_scan_is_never_the_baseline(self, test_store):
        """A running or failed job has partial counts. Comparing against one
        would report a fictional improvement — and after 4.1 there are more
        failed jobs around than there used to be."""
        t0 = datetime(2026, 11, 1, 12, 0, tzinfo=timezone.utc)
        await _completed_job(test_store, job_id="base", when=t0, findings=5)
        await test_store.create_job(CrawlJob(
            job_id="halfway", target_url=BASE, status="running",
            pages_crawled=1, settings=CrawlSettings(),
            started_at=t0 + timedelta(days=1)))
        await _completed_job(test_store, job_id="latest",
                             when=t0 + timedelta(days=2), findings=5)

        c = await get_crawl_comparison("latest", store=test_store)
        assert c["previous"]["job_id"] == "base"
        assert c["delta"]["total_issues"] == 0


class TestTheStoreAnswersTheQuestionAsked:
    async def test_before_excludes_the_instant_itself(self, three_scans):
        """Strictly earlier. Two jobs created in the same millisecond would
        otherwise each be the other's baseline."""
        job = await three_scans.get_job("mid")
        rows = await three_scans.list_jobs_by_domain(
            "honesty.test", limit=10, before=job.started_at)
        assert [j.job_id for j in rows] == ["old"]

    async def test_without_before_the_behaviour_is_unchanged(self, three_scans):
        rows = await three_scans.list_jobs_by_domain("honesty.test", limit=10)
        assert [j.job_id for j in rows] == ["new", "mid", "old"]


# ---------------------------------------------------------------------------
# 4.3 — confidence_label reaches the reader
# ---------------------------------------------------------------------------


class TestConfidenceLabelSurvivesToTheReader:
    async def test_it_survives_the_store(self, test_store):
        await _completed_job(test_store, job_id="j", findings=0,
                             when=datetime(2026, 11, 1, tzinfo=timezone.utc))
        await test_store.save_issues([Issue(
            job_id="j", page_url=f"{BASE}/p0", category="ai_readiness",
            severity="warning", issue_code="H1_MISSING", description="d",
            recommendation="r", impact=4, confidence_label="Reasonable proxy")])
        back = await test_store.get_all_issues("j")
        assert [i.confidence_label for i in back] == ["Reasonable proxy"]

    async def test_an_unrecorded_tier_stays_unrecorded(self, test_store):
        """None means "no tier was recorded". A default here would make every
        row written before this column claim a tier nobody measured (P12)."""
        await _completed_job(test_store, job_id="k", findings=0,
                             when=datetime(2026, 11, 1, tzinfo=timezone.utc))
        await test_store.save_issues([Issue(
            job_id="k", page_url=f"{BASE}/p0", category="heading",
            severity="warning", issue_code="H1_MISSING", description="d",
            recommendation="r", impact=4)])
        back = await test_store.get_all_issues("k")
        assert back[0].confidence_label is None

    async def test_it_reaches_the_pdf_evidence_line(self, test_store):
        """report_generator.py prints "Evidence: <label>" only when the field
        is truthy. Before 4.3 it was always None, so that line had never once
        been printed in production — the branch existed and was unreachable.

        Asserting the bytes are a valid PDF would pass against the defect, so
        this reads the text back out and looks for the line.
        """
        from io import BytesIO

        from pypdf import PdfReader

        from api.services.report_generator import generate_pdf_report

        when = datetime(2026, 11, 1, tzinfo=timezone.utc)
        await _completed_job(test_store, job_id="pdf", findings=0, when=when)
        await test_store.save_issues([Issue(
            job_id="pdf", page_url=f"{BASE}/p0", category="ai_readiness",
            severity="warning", issue_code="LLMS_TXT_MISSING",
            description="No llms.txt was served.", recommendation="r",
            impact=4, human_description="No llms.txt file",
            confidence_label="Reasonable proxy")])
        job = await test_store.get_job("pdf")
        pdf = await generate_pdf_report(
            job=job,
            issues=await test_store.get_all_issues("pdf"),
            summary=await test_store.get_summary("pdf"))
        text = "".join(p.extract_text() or ""
                       for p in PdfReader(BytesIO(pdf)).pages)
        assert "Evidence: Reasonable proxy" in text, (
            "the evidence tier never reaches the page the client reads"
        )

    async def test_it_reaches_the_excel_column(self, test_store):
        from io import BytesIO

        from openpyxl import load_workbook

        from api.services.excel_generator import generate_excel_report

        when = datetime(2026, 11, 1, tzinfo=timezone.utc)
        await _completed_job(test_store, job_id="xl", findings=0, when=when)
        await test_store.save_issues([Issue(
            job_id="xl", page_url=f"{BASE}/p0", category="ai_readiness",
            severity="warning", issue_code="LLMS_TXT_MISSING",
            description="d", recommendation="r", impact=4,
            confidence_label="Reasonable proxy")])
        job = await test_store.get_job("xl")
        xlsx = generate_excel_report(
            job=job,
            issues=await test_store.get_all_issues("xl"),
            summary=await test_store.get_summary("xl"))
        wb = load_workbook(BytesIO(xlsx))
        found = any("Reasonable proxy" in str(c.value)
                    for ws in wb.worksheets
                    for row in ws.iter_rows() for c in row)
        assert found, (
            "the Confidence column in the workbook the client opens is blank"
        )
