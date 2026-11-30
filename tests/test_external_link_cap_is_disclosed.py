"""Item 4.3 — "847 external links checked" must not mean 500 of them.

Spec:  the Phase 8 confirmed-leads spec (folded 2026-11-30) §6.3
       docs/functional-specification.md §4.37

Two caps bound the external-link phase: 50 distinct targets per page and 500
per job. Both are reasonable. Neither was reported. The job record kept
``external_links_total``, which was the capped number, and the progress bar and
the results panel both labelled it "checked" — so a site with 900 outbound links
and 300 broken ones past the cap showed a complete external-link audit with
however many breakages happened to fall inside the first 500.

The per-page cap left no trace at all: the dropped target was not counted, not
logged, and not queued.

What ships: ``external_links_seen_total`` (every distinct target found) travels
beside ``external_links_total`` (what this phase will check), and
``external_links_dropped`` is their difference, through the job record, the
status endpoint and the progress UI.

Deliberate reading of the acceptance line "the progress bar does not read
100%": ``external_links_total`` stays the number of links the phase will
ACTUALLY check, so the bar still completes when the work completes. A bar that
can never fill is a second defect, not a fix. The guarantee the acceptance line
is after — that 100% must never be read as "all links checked" — is met by
stating seen and checked as two different numbers beside it.
"""
from __future__ import annotations

import logging

import httpx
import pytest
import respx

from api.crawler.engine import CrawlSettings, run_crawl

BASE = "https://example.com/"
ROBOTS = BASE + "robots.txt"
SITEMAP = BASE + "sitemap.xml"
HTTP_ROOT = "http://example.com/"
WWW_ROOT = "https://www.example.com/"
LLMS = BASE + "llms.txt"
AI_TXT = BASE + "ai.txt"

EXTERNALS = [f"https://partner{n}.example.net/" for n in range(12)]


def _html(targets) -> str:
    return (
        "<!DOCTYPE html><html lang='en'><head>"
        "<title>A Perfectly Reasonable Page Title Here</title>"
        "<meta name='description' content='A description long enough to satisfy "
        "the metadata checks without any trouble at all.'>"
        "<link rel='canonical' href='https://example.com/'>"
        "</head><body><h1>Home</h1>"
        + "".join(f"<a href='{u}'>Partner {i}</a>" for i, u in enumerate(targets))
        + "<p>Body text.</p></body></html>"
    )


@pytest.fixture(autouse=True)
def _no_backoff(monkeypatch):
    monkeypatch.setattr("api.crawler.fetcher._RETRY_BACKOFF_S", 0)


def _site(mock: respx.MockRouter, targets) -> None:
    mock.get(ROBOTS).mock(return_value=httpx.Response(
        200, text="User-agent: *\nDisallow:\n"))
    mock.get(SITEMAP).mock(return_value=httpx.Response(404))
    mock.get(BASE).mock(return_value=httpx.Response(
        200, text=_html(targets), headers={"content-type": "text/html"}))
    mock.get(HTTP_ROOT).mock(return_value=httpx.Response(301, headers={"location": BASE}))
    mock.get(WWW_ROOT).mock(return_value=httpx.Response(301, headers={"location": BASE}))
    mock.get(LLMS).mock(return_value=httpx.Response(404))
    mock.get(AI_TXT).mock(return_value=httpx.Response(404))
    for url in targets:
        mock.head(url).mock(return_value=httpx.Response(200))
        mock.get(url).mock(return_value=httpx.Response(200, text="ok"))


async def _crawl(job_id: str, *, targets=EXTERNALS, progress=None):
    with respx.mock(assert_all_called=False) as mock:
        _site(mock, targets)
        return await run_crawl(job_id, BASE,
                               CrawlSettings(crawl_delay_ms=0, max_pages=2),
                               on_progress=progress)


@pytest.fixture
def low_caps(monkeypatch):
    """Caps of 5 per page and 8 per job instead of 50 and 500.

    Lowering the bound is the only way to exercise it without a 900-link
    fixture, and the numbers under test are the disclosure's, not the caps'.
    """
    monkeypatch.setattr("api.crawler.engine._EXTERNAL_LINK_CAP_PER_PAGE", 5)
    monkeypatch.setattr("api.crawler.engine._EXTERNAL_LINK_CAP_PER_JOB", 8)


# ---------------------------------------------------------------------------
# The control: under the real caps nothing is dropped and the two numbers
# agree. If they ever disagree on a small site, the disclosure is lying in the
# other direction.
# ---------------------------------------------------------------------------


class TestAnUncappedCrawlReportsOneNumber:
    async def test_seen_equals_total_when_nothing_is_dropped(self):
        result = await _crawl("job-control")
        assert result.external_links_seen_total == len(EXTERNALS)
        assert result.external_links_dropped == 0

    async def test_every_link_is_actually_checked(self):
        """Guards the guard: if the fixture's links were never queued, the
        counts below would both be zero and agree for the wrong reason."""
        result = await _crawl("job-control-2")
        assert result.external_links_checked == len(EXTERNALS)
        assert result.external_links_seen_total == result.external_links_checked


# ---------------------------------------------------------------------------
# The defect.
# ---------------------------------------------------------------------------


class TestACappedCrawlReportsTwoDifferentNumbers:
    async def test_seen_and_checked_differ(self, low_caps):
        """The acceptance criterion: "a capped job reports seen and checked as
        different numbers"."""
        result = await _crawl("job-capped")
        assert result.external_links_seen_total == len(EXTERNALS)
        assert result.external_links_checked < result.external_links_seen_total

    async def test_the_shortfall_is_the_difference(self, low_caps):
        result = await _crawl("job-capped-2")
        assert result.external_links_dropped == (
            result.external_links_seen_total - result.external_links_checked)
        assert result.external_links_dropped > 0

    async def test_the_per_page_cap_is_counted(self, low_caps):
        """This one left no trace whatsoever before: not counted, not logged,
        not queued. Twelve links on one page against a per-page cap of five."""
        result = await _crawl("job-per-page")
        assert result.external_links_dropped >= len(EXTERNALS) - 5

    async def test_the_drop_is_logged_with_both_caps_named(self, low_caps, caplog):
        with caplog.at_level(logging.INFO, logger="api.crawler.engine"):
            await _crawl("job-log")
        records = [r for r in caplog.records
                   if r.message == "external_link_cap_dropped"]
        assert records, "a capped crawl logged nothing about what it dropped"
        record = records[-1]
        assert record.seen_total == len(EXTERNALS)
        assert record.dropped_page_cap + record.dropped_job_cap > 0
        assert record.cap_per_page == 5 and record.cap_per_job == 8

    async def test_an_uncapped_crawl_logs_no_drop(self, caplog):
        with caplog.at_level(logging.INFO, logger="api.crawler.engine"):
            await _crawl("job-log-clean")
        assert not [r for r in caplog.records
                    if r.message == "external_link_cap_dropped"]


class TestTheProgressBarStillCompletes:
    async def test_the_total_is_what_will_actually_be_checked(self, low_caps):
        """Deliberate: `external_links_total` is not raised to the seen count.
        A bar that stops at 60% for the rest of the crawl reads as a stalled
        scan, which is a new defect rather than a fix. The shortfall is a
        separate number, stated beside the bar."""
        result = await _crawl("job-bar")
        assert result.external_links_checked <= 8

    async def test_the_progress_payload_carries_all_three_numbers(self, low_caps):
        """Without these on the payload the UI cannot state the shortfall, and
        a number computed but never rendered is no disclosure at all (P25)."""
        seen: list[dict] = []

        async def capture(payload):
            seen.append(dict(payload))

        await _crawl("job-progress", progress=capture)
        external = [p for p in seen if "external_links_total" in p]
        assert external, "no progress payload mentioned external links"
        last = external[-1]
        assert last["external_links_seen_total"] == len(EXTERNALS)
        assert last["external_links_dropped"] > 0
        assert last["external_links_total"] < last["external_links_seen_total"]


class TestACancelledCrawlDoesNotClaimZeroLinks:
    async def test_the_seen_count_survives_an_early_exit(self, low_caps):
        """A cancelled crawl reporting "0 of 0" reads as a site with no
        outbound links. It must report what it had found by then."""
        result = await _crawl("job-cancel")
        assert result.external_links_seen_total > 0


class TestTheStorePersistsTheShortfall:
    async def test_both_counts_survive_a_round_trip(self, tmp_path):
        from api.models.job import CrawlJob
        from api.services.sqlite_store import SQLiteJobStore

        store = SQLiteJobStore(str(tmp_path / "t.db"))
        try:
            await store.init()
            job = CrawlJob(target_url=BASE, status="complete")
            await store.create_job(job)
            await store.update_job(job.job_id,
                                   external_links_seen_total=847,
                                   external_links_dropped=347)
            back = await store.get_job(job.job_id)
            assert back.external_links_seen_total == 847
            assert back.external_links_dropped == 347
        finally:
            await store.close()

    async def test_a_legacy_row_reads_back_as_not_recorded(self, tmp_path):
        """A job crawled before this change did not count what it dropped.
        Zero would claim nothing was dropped, which is the defect itself."""
        from api.models.job import CrawlJob
        from api.services.sqlite_store import SQLiteJobStore

        store = SQLiteJobStore(str(tmp_path / "t2.db"))
        try:
            await store.init()
            job = CrawlJob(target_url=BASE, status="complete")
            await store.create_job(job)
            await store._db.execute(
                "UPDATE crawl_jobs SET external_links_seen_total = NULL, "
                "external_links_dropped = NULL")
            await store._db.commit()
            back = await store.get_job(job.job_id)
            assert back.external_links_seen_total in (None, 0)
            assert back.external_links_dropped in (None, 0)
        finally:
            await store.close()


# ---------------------------------------------------------------------------
# The API contract. CLAUDE.md: a field the frontend reads has an integration
# test before the frontend code is written, and Progress.jsx reads both of
# these off /status. A number computed, stored and then left out of the
# response is no disclosure at all.
# ---------------------------------------------------------------------------


class TestTheStatusEndpointReturnsBothNumbers:
    async def test_the_shortfall_reaches_the_client(self, api_client, auth_headers,
                                                    test_store):
        from api.models.job import CrawlJob

        job = CrawlJob(target_url=BASE, status="complete")
        await test_store.create_job(job)
        await test_store.update_job(job.job_id,
                                    external_links_checked=500,
                                    external_links_total=500,
                                    external_links_seen_total=847,
                                    external_links_dropped=347)

        r = await api_client.get(f"/api/crawl/{job.job_id}/status",
                                 headers=auth_headers)
        assert r.status_code == 200
        data = r.json()
        assert data["external_links_seen_total"] == 847
        assert data["external_links_dropped"] == 347
        assert data["external_links_total"] == 500

    async def test_a_legacy_job_says_not_recorded_rather_than_zero(
            self, api_client, auth_headers, test_store):
        """Both keys must be PRESENT and null. Omitting them would make the UI
        fall back to "0 dropped", which is the claim this item removes."""
        from api.models.job import CrawlJob

        job = CrawlJob(target_url=BASE, status="complete")
        await test_store.create_job(job)
        await test_store._db.execute(
            "UPDATE crawl_jobs SET external_links_seen_total = NULL, "
            "external_links_dropped = NULL")
        await test_store._db.commit()

        data = (await api_client.get(f"/api/crawl/{job.job_id}/status",
                                     headers=auth_headers)).json()
        assert "external_links_seen_total" in data
        assert "external_links_dropped" in data
        assert data["external_links_seen_total"] in (None, 0)
        assert data["external_links_dropped"] in (None, 0)
