"""Phase 2 — the GSC ledger period must come from the data, not the clock.

Measured before the fix (`api/routers/gsc.py:318`, `api/services/gsc_client.py:144`):

    period     = time.strftime("%Y-%m")            # the month of the PULL
    start_date = today - days*86400, end_date = today   # a ROLLING window

`performance_ledger` is `PRIMARY KEY (url, period)`, so that label is not a
caption — it decides which row a pull overwrites. Two consequences, both of
which make the dashboard disagree with the site:

* A pull on the 10th sent twenty days of the previous month to the ledger under
  this month's key. A second pull on the 25th overwrote it with a different
  twenty days. Nothing in the ledger or the response could show that a month's
  traffic had been replaced by a fortnight's.
* The sibling path (`/api/performance/ingest`) uses `bundle.period` — the month
  the data covers. One ledger, two meanings for one column, so a page ingested
  through both paths held two rows for one real month and every per-period
  aggregate double-counted it (P13).

The fix queries whole calendar months and labels them (owner decision, §11.1 of
docs/pending/2026-11-28_dashboard-accuracy-remediation.md), and discloses the
covered days and whether GSC has settled them.

Every test here injects `today`. The clock dependency is not incidental: the red
test this phase fixes passed in September 2026 and failed in November, because
`time.strftime("%Y-%m")` happened to equal a literal in the fixture.
"""

from __future__ import annotations

import importlib.util
from datetime import date, datetime, timezone
from unittest.mock import AsyncMock, patch

import pytest

from api.models.job import CrawlJob, CrawlSettings
from api.models.page import CrawledPage
from api.models.performance import PerformanceRecord
from api.services.gsc_client import (
    GSC_SETTLE_LAG_DAYS,
    period_is_settled,
    resolve_period_window,
)

BASE = "https://e.com"
PAGE = f"{BASE}/about"

_HAS_GOOGLE = importlib.util.find_spec("google") is not None
requires_google = pytest.mark.skipif(
    not _HAS_GOOGLE, reason="optional google-* packages not installed")


# ---------------------------------------------------------------------------
# 2.1/2.2 — the window resolver, at the unit, with the clock injected
# ---------------------------------------------------------------------------


class TestTheWindowIsAlwaysAWholeMonth:
    def test_the_window_spans_the_whole_labelled_month(self):
        """The label and the days asked for are one decision, not two."""
        assert resolve_period_window("2026-09", today=date(2026, 11, 28)) == (
            "2026-09", "2026-09-01", "2026-09-30")
        assert resolve_period_window("2026-10", today=date(2026, 11, 28)) == (
            "2026-10", "2026-10-01", "2026-10-31")

    def test_february_in_a_leap_year_ends_on_the_29th(self):
        """A month-length table hardcoded at 28 or 30 would lose real days."""
        assert resolve_period_window("2024-02", today=date(2026, 1, 1))[2] == "2024-02-29"
        assert resolve_period_window("2026-02", today=date(2026, 11, 1))[2] == "2026-02-28"

    def test_the_default_month_is_one_gsc_has_finished_settling(self):
        """Adversarial: the default must never be the month in progress.

        `time.strftime("%Y-%m")` returned exactly that, which is how an
        eleven-day November was stored as November's total.

        1-3 November is the settling lag itself: October ended on the 31st and
        GSC has not finished it, so September is the right answer there, not a
        conveniently rounder one.
        """
        for day in (1, 2):
            assert resolve_period_window(today=date(2026, 11, day))[0] == "2026-09"
        for day in (3, 5, 15, 28, 30):
            period, start, end = resolve_period_window(today=date(2026, 11, day))
            assert period == "2026-10", f"on 2026-11-{day:02d} the default was {period}"
            assert (start, end) == ("2026-10-01", "2026-10-31")

    def test_the_default_is_always_a_settled_month(self):
        """The resolver and `period_is_settled` must not drift: the default
        must satisfy the predicate on every day of a four-year span, not just
        on the days a test happens to name."""
        import datetime as _dt
        day = date(2024, 1, 1)
        while day < date(2028, 1, 1):
            period = resolve_period_window(today=day)[0]
            assert period_is_settled(period, today=day), (
                f"default {period} is not settled on {day.isoformat()}"
            )
            day += _dt.timedelta(days=1)

    def test_the_month_just_ended_is_not_offered_until_the_lag_has_passed(self):
        """The boundary, stated exactly. November 2026 ends on the 30th, so
        with a 3-day settling lag it is whole on 3 December and not before."""
        assert resolve_period_window(today=date(2026, 12, 1))[0] == "2026-10"
        assert resolve_period_window(today=date(2026, 12, 2))[0] == "2026-10"
        assert resolve_period_window(today=date(2026, 12, 3))[0] == "2026-11"
        assert GSC_SETTLE_LAG_DAYS == 3, (
            "the boundary above is stated in terms of the configured lag"
        )

    def test_a_january_default_crosses_the_year(self):
        assert resolve_period_window(today=date(2026, 1, 1))[0] == "2025-11"
        assert resolve_period_window(today=date(2026, 1, 20))[0] == "2025-12"

    def test_a_one_digit_month_is_rejected_not_silently_accepted(self):
        """Adversarial, and the reason the length check exists.

        `date(2026, 9, 1)` accepts "2026-9" happily, so a lenient parse would
        store the label "2026-9" — a DIFFERENT primary key from "2026-09" for
        the same month. One real month, two ledger rows, which is the defect
        this phase exists to remove.
        """
        with pytest.raises(ValueError):
            resolve_period_window("2026-9", today=date(2026, 11, 28))

    @pytest.mark.parametrize("bad", ["", "2026", "2026-13", "2026-00", "nope",
                                     "2026/09", "26-09", None.__class__.__name__])
    def test_a_malformed_period_raises_rather_than_pulling_some_other_month(self, bad):
        with pytest.raises(ValueError):
            resolve_period_window(bad, today=date(2026, 11, 28))

    def test_a_month_that_has_not_started_is_rejected(self):
        with pytest.raises(ValueError):
            resolve_period_window("2027-06", today=date(2026, 11, 28))

    def test_settled_is_monotonic_in_time(self):
        """More elapsed time never un-settles a month."""
        seen_true = False
        for day in range(1, 29):
            now = date(2026, 12, day)
            settled = period_is_settled("2026-11", today=now)
            if settled:
                seen_true = True
            assert not (seen_true and not settled), f"un-settled on 2026-12-{day:02d}"
        assert seen_true
        assert not period_is_settled("2026-11", today=date(2026, 11, 28)), (
            "a month still in progress reported as settled"
        )


# ---------------------------------------------------------------------------
# 2.1/2.3 — through the endpoint and into the ledger
# ---------------------------------------------------------------------------


def _rows():
    return [{"url": PAGE, "clicks": 100, "impressions": 1000,
             "ctr": 0.1, "position": 5.0}]


async def _job_with_one_page(store, job_id="j"):
    await store.create_job(CrawlJob(
        job_id=job_id, target_url=BASE, status="complete", pages_crawled=1,
        settings=CrawlSettings(), started_at=datetime.now(timezone.utc)))
    await store.save_pages([CrawledPage(
        job_id=job_id, url=PAGE, status_code=200, title="t",
        crawled_at=datetime.now(timezone.utc))])


async def _ingest(api_client, auth_headers, store, period=None, rows=None,
                  job_id="j"):
    fetch = AsyncMock(return_value=_rows() if rows is None else rows)
    q = f"/api/gsc/ingest?site_url={BASE}&job_id={job_id}"
    if period is not None:
        q += f"&period={period}"
    with patch("api.routers.gsc._require_gsc_configured"), \
         patch("api.routers.gsc._load_creds", return_value='{"token":"x"}'), \
         patch("google.oauth2.credentials.Credentials.from_authorized_user_info",
               return_value=object()), \
         patch("api.routers.gsc.fetch_page_performance", fetch), \
         patch("api.routers.gsc._get_store", return_value=store):
        r = await api_client.post(q, headers=auth_headers)
    return r, fetch


@requires_google
class TestTheLedgerKeepsOneRowPerRealMonth:
    async def test_two_pulls_in_one_calendar_month_for_two_real_months_keep_both(
        self, api_client, auth_headers, test_store
    ):
        """The spec's second acceptance test.

        Both pulls happen in the same calendar month. Under the clock-derived
        period they were stamped with the SAME label, so the second overwrote
        the first and one of the two real months vanished from the ledger.
        """
        await _job_with_one_page(test_store)
        r1, _ = await _ingest(api_client, auth_headers, test_store, period="2026-09")
        assert r1.status_code == 200, r1.text
        r2, _ = await _ingest(api_client, auth_headers, test_store, period="2026-10",
                              rows=[{"url": PAGE, "clicks": 7, "impressions": 70,
                                     "ctr": 0.1, "position": 9.0}])
        assert r2.status_code == 200, r2.text

        recs = await test_store.get_performance_records(url=PAGE)
        assert [(x.period, x.gsc_clicks_mo) for x in recs] == [
            ("2026-09", 100), ("2026-10", 7)
        ], "one real month overwrote the other"

    async def test_two_pulls_of_the_same_month_stay_one_row(
        self, api_client, auth_headers, test_store
    ):
        """The other half of the same contract: re-pulling a month corrects it
        in place rather than adding a second row for it."""
        await _job_with_one_page(test_store)
        await _ingest(api_client, auth_headers, test_store, period="2026-09")
        await _ingest(api_client, auth_headers, test_store, period="2026-09",
                      rows=[{"url": PAGE, "clicks": 140, "impressions": 1400,
                             "ctr": 0.1, "position": 4.0}])
        recs = await test_store.get_performance_records(url=PAGE)
        assert [(x.period, x.gsc_clicks_mo) for x in recs] == [("2026-09", 140)]

    async def test_both_ingest_paths_agree_on_what_period_means(
        self, api_client, auth_headers, test_store
    ):
        """P13 — one ledger column, one meaning. The GSC path and the bundle
        path ingesting the same page for the same month must produce one row,
        not one each."""
        await _job_with_one_page(test_store)
        await _ingest(api_client, auth_headers, test_store, period="2026-09")

        bundle = {
            "bundle_version": 1, "site_url": BASE, "period": "2026-09",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "sources": ["gsc"],
            "pages": [{"url": PAGE, "gsc": {"clicks": 100, "impressions": 1000,
                                            "ctr": 0.1, "position": 5.0}}],
        }
        with patch("api.routers.performance._get_store", return_value=test_store):
            r = await api_client.post("/api/performance/ingest?job_id=j",
                                      json=bundle, headers=auth_headers)
        assert r.status_code == 200, r.text
        recs = await test_store.get_performance_records(url=PAGE)
        assert [x.period for x in recs] == ["2026-09"], (
            f"one month, {len(recs)} rows: {[x.period for x in recs]}"
        )


@requires_google
class TestTheResponseDisclosesWhatItCovers:
    async def test_the_disclosed_range_matches_the_days_that_were_queried(
        self, api_client, auth_headers, test_store
    ):
        """The spec's third acceptance test. The response said "2026-06" while
        the query asked for a rolling window ending today; nothing on the
        surface could tell them apart."""
        await _job_with_one_page(test_store)
        r, fetch = await _ingest(api_client, auth_headers, test_store,
                                 period="2026-09")
        body = r.json()
        assert body["period"] == "2026-09"
        assert body["coverage_start"] == "2026-09-01"
        assert body["coverage_end"] == "2026-09-30"
        assert fetch.await_args.kwargs["start_date"] == "2026-09-01", (
            "the label and the queried days disagree"
        )
        assert fetch.await_args.kwargs["end_date"] == "2026-09-30"

    async def test_the_stored_rows_carry_the_disclosed_period(
        self, api_client, auth_headers, test_store
    ):
        await _job_with_one_page(test_store)
        r, _ = await _ingest(api_client, auth_headers, test_store, period="2026-09")
        recs = await test_store.get_performance_records(url=PAGE)
        assert {x.period for x in recs} == {r.json()["period"]}

    async def test_an_unsettled_month_is_named_as_unsettled(
        self, api_client, auth_headers, test_store
    ):
        """P12 — a month GSC has not finished is still fetchable, but the
        response must not present it as complete."""
        await _job_with_one_page(test_store)
        this_month = date.today().strftime("%Y-%m")
        r, _ = await _ingest(api_client, auth_headers, test_store, period=this_month)
        assert r.status_code == 200, r.text
        assert r.json()["period_settled"] is False

    async def test_the_default_pull_is_a_settled_month(
        self, api_client, auth_headers, test_store
    ):
        await _job_with_one_page(test_store)
        r, _ = await _ingest(api_client, auth_headers, test_store)
        body = r.json()
        assert body["period_settled"] is True
        assert body["period"] != date.today().strftime("%Y-%m"), (
            "the default pull labelled the month in progress"
        )

    async def test_a_malformed_period_is_a_400_not_a_silent_substitution(
        self, api_client, auth_headers, test_store
    ):
        await _job_with_one_page(test_store)
        r, fetch = await _ingest(api_client, auth_headers, test_store,
                                 period="2026-9")
        assert r.status_code == 400, r.text
        assert fetch.await_count == 0, "GSC was queried for an unparseable month"


@requires_google
class TestTheLedgerIsNotTouchedWhenTheMonthIsRejected:
    async def test_no_rows_are_written_for_a_rejected_period(
        self, api_client, auth_headers, test_store
    ):
        await _job_with_one_page(test_store)
        await _ingest(api_client, auth_headers, test_store, period="2026-09")
        before = await test_store.get_performance_records(url=PAGE)
        await _ingest(api_client, auth_headers, test_store, period="2027-12")
        after = await test_store.get_performance_records(url=PAGE)
        assert [(x.period, x.gsc_clicks_mo) for x in before] == \
               [(x.period, x.gsc_clicks_mo) for x in after]


class TestPerformanceRecordStillAcceptsTheLabel:
    def test_the_resolver_output_is_a_valid_record_period(self):
        """A guard against the resolver and the model drifting apart."""
        period, _, _ = resolve_period_window(today=date(2026, 11, 28))
        rec = PerformanceRecord(url=PAGE, period=period)
        assert rec.period == period
