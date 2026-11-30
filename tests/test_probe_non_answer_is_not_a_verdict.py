"""Item 2.1 — a site-root probe that got no answer must not become a finding.

Spec:  the Phase 8 confirmed-leads spec (folded 2026-11-30) §4.1
Tests: this file

`fetch_page` returns ``status_code=0`` with ``error`` set when a request fails,
rather than raising — the ``FetchResult`` docstring says so, and
tests/test_crawl_engine.py::test_fetch_returns_error_on_network_failure pins it.
So the ``except Exception: pass`` wrapped round each of the three site-root
probes could never fire for a timeout, and 0 flowed straight into conditions
written for a real HTTP status. Measured on a healthy mocked site with one probe
timing out:

    healthy (control)   -> site-root issues: none
    http root times out -> ['HTTPS_REDIRECT_MISSING']  extra={'redirected_to': 'http://example.com/'}
    llms.txt times out  -> ['LLMS_TXT_MISSING']        extra={'status_code': 0}
    ai.txt times out    -> ['AI_TXT_MISSING']          extra={'status_code': 0}

`HTTPS_REDIRECT_MISSING` is the heaviest site-root finding in the catalogue
(impact 6, effort 2 — priority_rank 48), and it told the owner to fix a redirect
that already worked. On a failed request `final_url` is the ``http://`` URL we
asked for, echoed back, so `redirects_to_https` was False for want of an answer.

The project database agrees. Of 39 LLMS_TXT_MISSING rows, 2 carry
``status_code: 0``; of 62 AI_TXT_MISSING rows, 2 carry 0 and one carries 400. Of
the four HTTPS_REDIRECT_MISSING rows, the three that carry `extra` all have a
``redirected_to`` byte-identical to their ``http_url`` — the echo — and none
carries a status at all, so they cannot be told apart after the fact. That gap
is closed here too: the finding now records the status either way.

The adjacent WWW check is the contrast showing this was not deliberate. It gates
on ``status_code == 200`` (engine.py) and stays silent on a timeout.
"""
from __future__ import annotations

import httpx
import pytest
import respx

from api.crawler.engine import CrawlSettings, run_crawl, _probe_is_conclusive
from api.crawler.checkers.registry import _ISSUE_SCORING

BASE = "https://example.com/"
ROBOTS = "https://example.com/robots.txt"
SITEMAP = "https://example.com/sitemap.xml"
HTTP_ROOT = "http://example.com/"
WWW_ROOT = "https://www.example.com/"
LLMS = "https://example.com/llms.txt"
AI_TXT = "https://example.com/ai.txt"

_HTML = (
    "<!DOCTYPE html><html><head>"
    "<title>A Perfectly Reasonable Page Title Here</title>"
    '<meta name="description" content="A description long enough to satisfy the '
    'metadata checks without any trouble at all.">'
    '<link rel="canonical" href="https://example.com/">'
    "</head><body><h1>Home</h1><p>Body text.</p></body></html>"
)

_PROBE_CODES = (
    "HTTPS_REDIRECT_MISSING", "HTTPS_REDIRECT_UNVERIFIED",
    "LLMS_TXT_MISSING", "LLMS_TXT_UNVERIFIED", "LLMS_TXT_INVALID",
    "AI_TXT_MISSING", "AI_TXT_UNVERIFIED",
    "WWW_CANONICALIZATION",
)


@pytest.fixture(autouse=True)
def _no_backoff(monkeypatch):
    """A failed probe is retried once; 0.5s of real sleep per probe is not needed."""
    monkeypatch.setattr("api.crawler.fetcher._RETRY_BACKOFF_S", 0)


def _healthy(mock: respx.MockRouter) -> None:
    """Every URL the site-root probes touch, answered as a well-configured site.

    Registering ALL of them matters. respx raises ``AllMockedAssertionError``
    for an unmocked host, which subclasses AssertionError and so is swallowed by
    each probe's bare ``except Exception`` — an unregistered URL therefore reads
    as "no finding" and would make a broken probe look fixed.
    """
    mock.get(ROBOTS).mock(return_value=httpx.Response(200, text="User-agent: *\nDisallow:\n"))
    mock.get(SITEMAP).mock(return_value=httpx.Response(404))
    mock.get(BASE).mock(return_value=httpx.Response(
        200, text=_HTML, headers={"content-type": "text/html"}))
    # http:// redirects to https:// — correct.
    mock.get(HTTP_ROOT).mock(return_value=httpx.Response(301, headers={"location": BASE}))
    # www redirects to the bare host — correct, so no WWW_CANONICALIZATION.
    mock.get(WWW_ROOT).mock(return_value=httpx.Response(301, headers={"location": BASE}))
    # Both AI files present and valid.
    mock.get(LLMS).mock(return_value=httpx.Response(
        200, text="# Example Org\n\n- [About](https://example.com/about)\n",
        headers={"content-type": "text/plain"}))
    mock.get(AI_TXT).mock(return_value=httpx.Response(
        200, text="User-agent: *\nAllow: /\n", headers={"content-type": "text/plain"}))


async def _crawl(job_id: str, overrides=None):
    """Run a crawl of the healthy site with zero or more probe URLs re-mocked.

    `overrides` maps a URL to either an httpx.Response or an Exception to raise.
    """
    with respx.mock:
        _healthy(respx.mock)
        for url, outcome in (overrides or {}).items():
            route = respx.get(url)
            if isinstance(outcome, BaseException):
                route.mock(side_effect=outcome)
            else:
                route.mock(return_value=outcome)
        return await run_crawl(job_id, BASE, CrawlSettings(crawl_delay_ms=0, max_pages=3))


def _codes(result) -> list[str]:
    return [i.code for i in result.issues if i.code in _PROBE_CODES]


def _one(result, code):
    found = [i for i in result.issues if i.code == code]
    assert len(found) == 1, f"expected exactly one {code}, got {len(found)}"
    return found[0]


# ---------------------------------------------------------------------------
# The control. Written first: it is the case every fix below must not break.
# ---------------------------------------------------------------------------


class TestTheHealthySiteIsStillSilent:
    async def test_a_well_configured_site_root_produces_no_probe_findings(self):
        """If this fails, the fixture is wrong and every test below is worthless."""
        result = await _crawl("ctl-healthy")
        assert _codes(result) == []


# ---------------------------------------------------------------------------
# 4.1a — the HTTPS redirect probe
# ---------------------------------------------------------------------------


class TestTheHttpsProbeNeedsAnAnswer:
    async def test_a_timing_out_http_root_is_not_a_missing_redirect(self):
        """The headline. A timeout used to produce the impact-6 finding."""
        result = await _crawl("https-timeout",
                              {HTTP_ROOT: httpx.ConnectTimeout("timed out")})
        assert "HTTPS_REDIRECT_MISSING" not in _codes(result), (
            "a connection failure was reported as a missing HTTPS redirect"
        )
        issue = _one(result, "HTTPS_REDIRECT_UNVERIFIED")
        assert issue.extra["status_code"] == 0
        assert issue.extra["error"], "an unverified probe must say why"

    async def test_the_unverified_finding_costs_the_site_nothing(self):
        """Adversarial: replacing a false defect with a cheap defect is not a fix.

        If the new code carried any impact at all, a site whose probe timed out
        would still score worse than an identical site whose probe answered —
        the same fabrication, discounted.
        """
        assert _ISSUE_SCORING["HTTPS_REDIRECT_UNVERIFIED"][0] == 0
        assert _ISSUE_SCORING["LLMS_TXT_UNVERIFIED"][0] == 0
        assert _ISSUE_SCORING["AI_TXT_UNVERIFIED"][0] == 0

    async def test_a_redirect_loop_on_the_http_root_is_also_unverified(self):
        """status 0 arrives by more than one road: REDIRECT_LOOP is the other."""
        result = await _crawl("https-loop", {HTTP_ROOT: httpx.TooManyRedirects("loop")})
        assert "HTTPS_REDIRECT_MISSING" not in _codes(result)
        assert _one(result, "HTTPS_REDIRECT_UNVERIFIED").extra["status_code"] == 0

    async def test_an_http_root_that_really_does_not_redirect_is_still_reported(self):
        """The control for 4.1a. The real defect must survive the fix."""
        result = await _crawl("https-real", {HTTP_ROOT: httpx.Response(
            200, text=_HTML, headers={"content-type": "text/html"})})
        issue = _one(result, "HTTPS_REDIRECT_MISSING")
        assert "HTTPS_REDIRECT_UNVERIFIED" not in _codes(result)
        assert issue.extra["redirected_to"] == HTTP_ROOT
        assert issue.extra["status_code"] == 200, (
            "the finding must record the status it observed — without it the "
            "four such rows in the project database cannot be audited"
        )

    async def test_an_http_root_that_answers_an_error_without_redirecting_is_reported(self):
        """500 is an answer: it did not redirect, and we saw that it did not."""
        result = await _crawl("https-500", {HTTP_ROOT: httpx.Response(500)})
        assert _one(result, "HTTPS_REDIRECT_MISSING").extra["status_code"] == 500
        assert "HTTPS_REDIRECT_UNVERIFIED" not in _codes(result)


# ---------------------------------------------------------------------------
# 4.1b / 4.1c — the two site-root file probes
# ---------------------------------------------------------------------------

# Every status that does NOT establish absence. 0 is a failed request; 403 is a
# refusal; 400 is our request rejected (one real AI_TXT_MISSING row carries it);
# 500/503 are the server failing.
_INCONCLUSIVE = [httpx.ConnectTimeout("timed out"), httpx.Response(400),
                 httpx.Response(401), httpx.Response(403), httpx.Response(408),
                 httpx.Response(429), httpx.Response(500), httpx.Response(503)]


class TestAFileProbeOnlyClaimsAbsenceOn404Or410:
    @pytest.mark.parametrize("outcome", _INCONCLUSIVE, ids=lambda o: (
        type(o).__name__ if isinstance(o, BaseException) else str(o.status_code)))
    async def test_no_inconclusive_answer_makes_llms_txt_missing(self, outcome):
        result = await _crawl("llms-inconclusive", {LLMS: outcome})
        assert "LLMS_TXT_MISSING" not in _codes(result), (
            f"{outcome!r} was reported as the file being absent"
        )
        assert "LLMS_TXT_INVALID" not in _codes(result)
        _one(result, "LLMS_TXT_UNVERIFIED")

    @pytest.mark.parametrize("outcome", _INCONCLUSIVE, ids=lambda o: (
        type(o).__name__ if isinstance(o, BaseException) else str(o.status_code)))
    async def test_no_inconclusive_answer_makes_ai_txt_missing(self, outcome):
        result = await _crawl("ai-inconclusive", {AI_TXT: outcome})
        assert "AI_TXT_MISSING" not in _codes(result), (
            f"{outcome!r} was reported as the file being absent"
        )
        _one(result, "AI_TXT_UNVERIFIED")

    @pytest.mark.parametrize("status", [404, 410])
    async def test_a_404_or_410_is_still_a_missing_llms_txt(self, status):
        """The control for 4.1b. 404 is the common real case — 10 of 39 rows."""
        result = await _crawl("llms-absent", {LLMS: httpx.Response(status)})
        assert _one(result, "LLMS_TXT_MISSING").extra["status_code"] == status
        assert "LLMS_TXT_UNVERIFIED" not in _codes(result)

    @pytest.mark.parametrize("status", [404, 410])
    async def test_a_404_or_410_is_still_a_missing_ai_txt(self, status):
        """The control for 4.1c. 59 of 62 real rows are a 404."""
        result = await _crawl("ai-absent", {AI_TXT: httpx.Response(status)})
        assert _one(result, "AI_TXT_MISSING").extra["status_code"] == status
        assert "AI_TXT_UNVERIFIED" not in _codes(result)

    async def test_a_present_but_invalid_llms_txt_is_still_invalid(self):
        """A 200 is conclusive, so the body check must still run on it."""
        result = await _crawl("llms-soft404", {LLMS: httpx.Response(
            200, text="<html><body>Not found</body></html>",
            headers={"content-type": "text/html"})})
        assert "LLMS_TXT_INVALID" in _codes(result)
        assert "LLMS_TXT_UNVERIFIED" not in _codes(result)
        assert "LLMS_TXT_MISSING" not in _codes(result)

    async def test_the_unverified_finding_names_the_file_it_could_not_check(self):
        """A note with no subject is a puzzle, not a disclosure."""
        result = await _crawl("llms-named", {LLMS: httpx.Response(503)})
        issue = _one(result, "LLMS_TXT_UNVERIFIED")
        assert issue.extra["expected_url"] == LLMS
        assert issue.extra["status_code"] == 503


# ---------------------------------------------------------------------------
# The rule itself, and what it must refuse
# ---------------------------------------------------------------------------


class TestTheConclusivenessRule:
    @pytest.mark.parametrize("status,expected", [
        (200, True), (204, True), (299, True),      # it exists
        (404, True), (410, True),                   # it does not
        (0, False),                                 # no answer at all
        (400, False), (401, False), (403, False), (405, False), (408, False),
        (409, False), (429, False), (451, False),   # a refusal, not an absence
        (500, False), (502, False), (503, False),   # the server failing
        (301, False),                               # unreachable: fetch follows
    ])
    def test_only_2xx_404_and_410_settle_whether_a_file_exists(self, status, expected):
        assert _probe_is_conclusive(status) is expected

    def test_the_rule_is_not_merely_not_zero(self):
        """Adversarial. `status_code != 0` passes every file-probe test above
        except the 4xx/5xx cases, and is the fix a reader would reach for first.
        This pins the stronger rule: a 403 is an answer, but not an answer to
        the question asked."""
        assert _probe_is_conclusive(403) is False
        assert _probe_is_conclusive(500) is False

    def test_the_rule_is_not_merely_a_2xx_check(self):
        """The mirror adversarial case: treating only 2xx as conclusive would
        turn every real 404 into "unverified" and lose the finding entirely —
        95% of the real AI_TXT_MISSING rows."""
        assert _probe_is_conclusive(404) is True
        assert _probe_is_conclusive(410) is True


class TestTheProbesDoNotInterfere:
    async def test_all_three_probes_failing_produces_three_notes_and_no_defects(self):
        """A site we could not probe at all must read as unmeasured, not as clean
        and not as broken."""
        result = await _crawl("all-down", {
            HTTP_ROOT: httpx.ConnectTimeout("t"),
            LLMS: httpx.ConnectTimeout("t"),
            AI_TXT: httpx.ConnectTimeout("t"),
        })
        codes = _codes(result)
        assert sorted(codes) == sorted([
            "HTTPS_REDIRECT_UNVERIFIED", "LLMS_TXT_UNVERIFIED", "AI_TXT_UNVERIFIED"])
        assert all(i.impact == 0 for i in result.issues if i.code in codes)
        assert all(i.severity == "info" for i in result.issues if i.code in codes)

    async def test_one_failing_probe_does_not_silence_the_others(self):
        """Adversarial: a single `return` or a widened try/except in the probe
        block would make one failure swallow the two checks after it."""
        result = await _crawl("llms-down-ai-absent", {
            LLMS: httpx.ConnectTimeout("t"),
            AI_TXT: httpx.Response(404),
        })
        codes = _codes(result)
        assert "LLMS_TXT_UNVERIFIED" in codes
        assert "AI_TXT_MISSING" in codes, "the ai.txt probe stopped running"
