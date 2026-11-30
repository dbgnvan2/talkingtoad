"""Item 2.2 / 2.3 — no external-link status is silently reported as working.

Spec:  the Phase 8 confirmed-leads spec (folded 2026-11-30) §4.2, §4.3
Tests: this file

Two defects, one rule: a request that failed, or that was refused for a reason
having nothing to do with the target, must not become a verdict about the
target — and it must not become silence either, because
``external_links_checked`` is incremented whatever happens, so the scan asserts
the link was checked and is fine.

**4.2 — HEAD only.** The GET fallback fired on 405 and nothing else. Measured
against a destination that always answers 200 to GET:

    HEAD 405 -> 200 (fallback used)    HEAD 404 -> 404 (no fallback)
    HEAD 501 -> 501 (no fallback)      HEAD 500 -> 500 (no fallback)
    full crawl: HEAD 501 -> BROKEN_LINK_5XX ; HEAD 404 -> BROKEN_LINK_404

501 is the one that matters. RFC 9110 §15.6.2 defines it as the server not
implementing the method, so the clearest possible "use GET instead" produced a
broken-link finding the owner acts on by editing a working link out of a page.

**4.3 — every other 4xx was silent.** Measured end-to-end, all HTTP mocked:

    404 -> BROKEN_LINK_404        403 -> EXTERNAL_LINK_SKIPPED
    410 -> BROKEN_LINK_410        429 -> EXTERNAL_LINK_SKIPPED
    400, 402, 405, 406, 407, 408, 409, 415, 451 -> no finding, no links row

**And the decision had two implementations.** ``api/routers/crawl.py`` runs its
own external-link pass with no unverifiable branch and no 429 branch, so a
rescan of a page reported nothing for an external 401, 403, 429 or 999 while
the full crawl of the same page reported EXTERNAL_LINK_SKIPPED. ``TestBothPaths``
below is the test that keeps them together; without it this fix would have
landed on one path and left the other contradicting it.
"""
from __future__ import annotations

import httpx
import pytest
import respx

from api.crawler.engine import CrawlSettings, run_crawl
from api.crawler.checkers.links import (
    EXTERNAL_UNVERIFIABLE_STATUSES,
    METHOD_REFUSED_STATUSES,
    external_link_issue,
)
from api.crawler.checkers.registry import _ISSUE_SCORING
from api.services.sqlite_store import SQLiteJobStore

BASE = "https://example.com/"
ROBOTS = "https://example.com/robots.txt"
SITEMAP = "https://example.com/sitemap.xml"
TARGET = "https://partner.org/apply"

_HTML = (
    "<!DOCTYPE html><html><head>"
    "<title>A Perfectly Reasonable Page Title Here</title>"
    '<meta name="description" content="A description long enough to satisfy the '
    'metadata checks without any trouble at all.">'
    '<link rel="canonical" href="https://example.com/">'
    "</head><body><h1>Home</h1>"
    f'<p>See <a href="{TARGET}">the application form</a>.</p>'
    "</body></html>"
)

# The statuses the fix is about: a 4xx that genuinely denies a visitor the page.
# 421-431 from the spec, minus 429 (a rate limit, which is unverifiable).
_REAL_4XX = [400, 402, 409, 412, 421, 422, 423, 425, 426, 428, 431]

# The family whose honest answer is "we could not verify this".
_UNVERIFIABLE = sorted(EXTERNAL_UNVERIFIABLE_STATUSES - METHOD_REFUSED_STATUSES)


@pytest.fixture(autouse=True)
def _no_backoff(monkeypatch):
    monkeypatch.setattr("api.crawler.fetcher._RETRY_BACKOFF_S", 0)


def _site(mock: respx.MockRouter) -> None:
    """The source site, plus every site-root probe URL.

    The probes are registered so respx's AllMockedAssertionError — an
    AssertionError, swallowed by each probe's bare `except` — cannot quietly
    stand in for a result.
    """
    mock.get(ROBOTS).mock(return_value=httpx.Response(200, text="User-agent: *\nDisallow:\n"))
    mock.get(SITEMAP).mock(return_value=httpx.Response(404))
    mock.get(BASE).mock(return_value=httpx.Response(
        200, text=_HTML, headers={"content-type": "text/html"}))
    mock.get("http://example.com/").mock(
        return_value=httpx.Response(301, headers={"location": BASE}))
    mock.get("https://www.example.com/").mock(
        return_value=httpx.Response(301, headers={"location": BASE}))
    mock.get("https://example.com/llms.txt").mock(return_value=httpx.Response(404))
    mock.get("https://example.com/ai.txt").mock(return_value=httpx.Response(404))


async def _crawl_with(head_status: int, get_status: int | None = None):
    """Crawl the site once, with the external target answering as given.

    `get_status` None means GET is not registered at all, so a GET retry that
    should not happen raises instead of passing silently.
    """
    with respx.mock as mock:
        _site(mock)
        head_route = mock.head(TARGET).mock(return_value=httpx.Response(head_status))
        get_route = (mock.get(TARGET).mock(return_value=httpx.Response(get_status))
                     if get_status is not None else None)
        result = await run_crawl("j", BASE, CrawlSettings(crawl_delay_ms=0, max_pages=3))
    return result, head_route, get_route


def _link_codes(result) -> list[str]:
    return sorted(i.code for i in result.issues
                  if i.code.startswith(("BROKEN_LINK", "EXTERNAL_LINK")))


# ---------------------------------------------------------------------------
# 4.2 — HEAD was refused, so ask again with GET
# ---------------------------------------------------------------------------


class TestAMethodRefusalIsNotAVerdict:
    @pytest.mark.parametrize("status", sorted(METHOD_REFUSED_STATUSES))
    async def test_a_destination_that_refuses_head_but_serves_get_is_not_broken(self, status):
        """The headline. 501 was BROKEN_LINK_5XX from a destination serving 200."""
        result, _, get_route = await _crawl_with(status, 200)
        assert _link_codes(result) == [], (
            f"HEAD {status} with GET 200 produced {_link_codes(result)}"
        )
        assert get_route.called, "the GET retry never happened"

    async def test_the_405_case_that_already_worked_still_works(self):
        """Control: the one status the old fallback handled."""
        result, _, get_route = await _crawl_with(405, 200)
        assert _link_codes(result) == []
        assert get_route.called

    @pytest.mark.parametrize("status", sorted(METHOD_REFUSED_STATUSES))
    async def test_a_destination_that_refuses_both_methods_is_unverified(self, status):
        """Adversarial: if GET is refused too, we learned nothing about the link.

        Reporting BROKEN_LINK_5XX for a 501 that survived a GET retry would be
        the original defect wearing a retry.
        """
        result, _, _ = await _crawl_with(status, status)
        assert _link_codes(result) == ["EXTERNAL_LINK_SKIPPED"], (
            f"HEAD {status} + GET {status} produced {_link_codes(result)}"
        )

    @pytest.mark.parametrize("status", [404, 410, 500, 502])
    async def test_a_definite_answer_is_not_retried(self, status):
        """Control: a 404 is an answer about the target, not about the method.

        GET is deliberately unregistered, so a retry raises rather than passing.
        """
        result, head_route, _ = await _crawl_with(status)
        assert head_route.called
        assert _link_codes(result), f"{status} produced no finding at all"


# ---------------------------------------------------------------------------
# 4.3 — the silent 4xx space
# ---------------------------------------------------------------------------


class TestNoStatusIsSilent:
    @pytest.mark.parametrize("status", _REAL_4XX)
    async def test_a_refused_4xx_is_reported(self, status):
        """These produced no finding and no links-table row."""
        result, _, _ = await _crawl_with(status)
        assert _link_codes(result) == ["BROKEN_LINK_4XX"], (
            f"{status} produced {_link_codes(result)}"
        )
        issue = next(i for i in result.issues if i.code == "BROKEN_LINK_4XX")
        assert issue.extra["status_code"] == status, (
            "the finding must carry the status it saw, or it cannot be audited"
        )

    @pytest.mark.parametrize("status", _UNVERIFIABLE)
    async def test_a_refusal_unrelated_to_the_target_is_an_explicit_skip(self, status):
        """Not silence, and not a broken-link claim either."""
        result, _, _ = await _crawl_with(status)
        assert _link_codes(result) == ["EXTERNAL_LINK_SKIPPED"], (
            f"{status} produced {_link_codes(result)}"
        )

    @pytest.mark.parametrize("status,expected", [
        (404, "BROKEN_LINK_404"),
        (410, "BROKEN_LINK_410"),
        (500, "BROKEN_LINK_5XX"),
        (502, "BROKEN_LINK_5XX"),
        (503, "EXTERNAL_LINK_SKIPPED"),
    ])
    async def test_the_statuses_that_already_worked_are_unchanged(self, status, expected):
        """Control. 503 is EXTERNAL_LINK_SKIPPED for an external host by BB3 —
        RFC 9110 §15.6.4 calls it temporary and it is what most bot walls send."""
        result, _, _ = await _crawl_with(status)
        assert _link_codes(result) == [expected]

    @pytest.mark.parametrize("status", [200, 204, 301, 302])
    async def test_a_working_link_still_produces_nothing(self, status):
        """The control that a blanket "always emit something" would break."""
        result, _, _ = await _crawl_with(status)
        assert _link_codes(result) == []

    @pytest.mark.parametrize("status", sorted(
        set(range(400, 452)) | {460, 499, 500, 503, 520, 599, 999}))
    def test_no_error_status_anywhere_in_the_range_routes_to_nothing(self, status):
        """The class guard, and the test that actually matters.

        Every behavioural case above names a status somebody thought of. This
        sweeps the whole space: if any status >= 400 returns None, the link is
        counted as checked and working, which is the defect. Run against the
        rule rather than through a crawl so it can afford to be exhaustive.
        """
        assert external_link_issue(status, TARGET) is not None, (
            f"HTTP {status} is silent — the link reads as checked and working"
        )

    @pytest.mark.parametrize("status", [200, 201, 204, 299, 301, 302, 304, 399])
    def test_a_success_or_redirect_routes_to_nothing(self, status):
        """The mirror of the sweep. A rule that emits for everything is not a fix."""
        assert external_link_issue(status, TARGET) is None

    def test_a_failed_request_is_left_to_the_timeout_branch(self):
        """status 0 is not this function's business: the engine files it as
        EXTERNAL_LINK_TIMEOUT (or SKIPPED for a malformed URL) with the error
        text attached, and returning a finding here would double-report it."""
        assert external_link_issue(0, TARGET) is None

    def test_the_bot_blocking_flag_overrides_a_real_4xx(self):
        """The engine passes this when `final_url` lands on a listed host; a
        shortener to a blocked retailer must not be called broken."""
        assert external_link_issue(400, TARGET, unverifiable=True).code == "EXTERNAL_LINK_SKIPPED"
        assert external_link_issue(400, TARGET).code == "BROKEN_LINK_4XX"

    def test_a_404_stays_broken_even_when_the_host_blocks_us(self):
        """Adversarial, and the BB1 rule: a deleted page is a definite answer
        even from a host that refuses automated checks, and calling it
        unverified drops it to impact 0."""
        assert external_link_issue(404, TARGET, unverifiable=True).code == "BROKEN_LINK_404"
        assert external_link_issue(410, TARGET, unverifiable=True).code == "BROKEN_LINK_410"

    def test_the_new_finding_is_not_a_ranking_claim(self):
        """Broken outbound links are not a ranking factor (test_r3_calibration)."""
        assert _ISSUE_SCORING["BROKEN_LINK_4XX"][0] <= 2
        assert _ISSUE_SCORING["EXTERNAL_LINK_SKIPPED"][0] == 0


# ---------------------------------------------------------------------------
# P13 — the two paths must not disagree
# ---------------------------------------------------------------------------


class TestBothPathsAgree:
    """A rescan of one page and a full crawl of the same page ran different
    routing. The rescan path had no unverifiable branch and no 429 branch, so it
    reported nothing at all for an external 401, 403, 429 or 999 — the full
    crawl's EXTERNAL_LINK_SKIPPED and the rescan's silence, about one link.
    """

    @pytest.fixture
    async def store(self, tmp_path):
        s = SQLiteJobStore(db_path=str(tmp_path / "t.db"))
        await s.init()
        try:
            yield s
        finally:
            await s.close()

    @pytest.mark.parametrize("status,expected", [
        (401, "EXTERNAL_LINK_SKIPPED"),
        (403, "EXTERNAL_LINK_SKIPPED"),
        (429, "EXTERNAL_LINK_SKIPPED"),
        (999, "EXTERNAL_LINK_SKIPPED"),
        (400, "BROKEN_LINK_4XX"),
        (409, "BROKEN_LINK_4XX"),
        (404, "BROKEN_LINK_404"),
    ])
    async def test_a_single_page_scan_reports_what_the_crawl_reports(
        self, store, status, expected
    ):
        from api.routers.crawl import scan_single_page

        with respx.mock(assert_all_mocked=False, assert_all_called=False) as mock:
            _site(mock)
            mock.head(TARGET).mock(return_value=httpx.Response(status))
            mock.get(TARGET).mock(return_value=httpx.Response(status))
            mock.route().mock(return_value=httpx.Response(404))
            resp = await scan_single_page(url=BASE, store=store)

        issues, _ = await store.get_issues(resp["job_id"])
        codes = sorted(i.issue_code for i in issues
                       if i.issue_code.startswith(("BROKEN_LINK", "EXTERNAL_LINK")))
        assert codes == [expected], (
            f"the rescan path reported {codes} where the crawl reports "
            f"[{expected!r}] for HTTP {status}"
        )
