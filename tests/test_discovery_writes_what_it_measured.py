"""The write side: a discovery fact the crawl never established is stored as None.

Spec: docs/pending/2026-12-05_discovery-tri-state-on-the-write-side.md (§4.52)

Two earlier fixes taught the two *renderers* that `None` means "not recorded":
§4.50 for the PDF caveats section, §4.51 for the Sitemap and robots.txt cards.
Both are read-side. Neither reaches `api/crawler/engine.py`, which flattened
every outcome of discovery into a two-valued bool before the store saw it, so
the renderers were handed `False` and faithfully printed a finding.

`api/crawler/engine.py` said so itself, where `_nothing_measured` built a result
for a crawl that never started:

    Not "checked and absent": never looked at. There is no third value
    for a bool, so the honest signal a caller has is pages_crawled == 0.

There was a third value the whole time. `api/models/job.py` types both fields
`bool | None`, the two SQLite columns are INTEGER with no default, the read path
preserves all three states, and `/scan-page` already wrote None on a robots
failure. Only the full crawl flattened.

This file is the write-side mirror of
`tests/test_report_discovery_lines_are_true.py` (§4.50) and
`frontend/src/components/__tests__/CategoryPanelDiscovery.test.jsx` (§4.51), and
it asserts the value that reaches `CrawlResult` -- the one place all three
surfaces read from.

The adversarial case this file exists for is the SITEMAP_MISSING pair. A fix
that suppressed the issue whenever a sitemap was absent would pass any test that
only checked the unreachable case, while silently deleting a real finding from
every site that genuinely has no sitemap. So the two cases are asserted
together: unreachable emits nothing, reached-and-absent still emits.
"""
from __future__ import annotations

import ast
from pathlib import Path

import httpx
import pytest
import respx

from api.crawler.engine import (
    CrawlResult,
    CrawlSettings,
    _nothing_measured,
    run_crawl,
)
from api.crawler.robots import _ABSENT_STATUSES, fetch_robots

BASE = "https://example.com/"
ROBOTS = "https://example.com/robots.txt"
SITEMAP = "https://example.com/sitemap.xml"

_HTML = (
    "<html><head><title>A page title of a reasonable length</title>"
    "<meta name='description' content='"
    + ("d" * 120)
    + "'></head><body><h1>Heading</h1><p>Body text.</p></body></html>"
)

_SITEMAP_XML = (
    "<?xml version='1.0' encoding='UTF-8'?>"
    "<urlset xmlns='http://www.sitemaps.org/schemas/sitemap/0.9'>"
    f"<url><loc>{BASE}</loc></url>"
    "</urlset>"
)

# A robots.txt with no `Sitemap:` directive, so /sitemap.xml is the ONLY
# candidate `fetch_sitemap_recursive` tries. A second candidate would let a
# sitemap case pass or fail on the wrong fetch.
_ROBOTS_TXT = "User-agent: *\nAllow: /\n"


def _mock_pages() -> None:
    """The catch-all page route. Define discovery routes BEFORE calling this."""
    respx.get(url__regex=r"https://example\.com/.*").mock(
        return_value=httpx.Response(
            200, text=_HTML, headers={"content-type": "text/html"}))


async def _crawl(*, robots, sitemap, settings=None) -> CrawlResult:
    """Run a real crawl with the two discovery fetches mocked.

    `robots` / `sitemap` are each an `httpx.Response` to return, an exception to
    raise, or None to leave the route unmocked (which the catch-all then serves
    as an HTML page -- used by no case here, so each is always given).
    """
    with respx.mock:
        for url, outcome in ((ROBOTS, robots), (SITEMAP, sitemap)):
            if isinstance(outcome, Exception):
                respx.get(url).mock(side_effect=outcome)
            elif outcome is not None:
                respx.get(url).mock(return_value=outcome)
        _mock_pages()
        return await run_crawl(
            "job-discovery", BASE,
            settings or CrawlSettings(crawl_delay_ms=0))


def _ok_sitemap() -> httpx.Response:
    return httpx.Response(200, text=_SITEMAP_XML,
                          headers={"content-type": "application/xml"})


class TestRobotsTxtStoresWhatItEstablished:
    """At least one case per row of the §4.52 robots table -- all six, now.

    The SSRF-refusal row had no case when this file was first written, while
    this docstring and §4.52 both claimed every row was covered. Found by the
    first gate on §4.52.
    """

    @pytest.mark.asyncio
    async def test_a_parsed_200_is_found(self):
        result = await _crawl(robots=httpx.Response(200, text=_ROBOTS_TXT),
                              sitemap=_ok_sitemap())
        assert result.robots_txt_found is True
        assert result.robots_txt_rules, "a found robots.txt reports its rules"

    @pytest.mark.asyncio
    @pytest.mark.parametrize("status", sorted(_ABSENT_STATUSES))
    async def test_the_server_saying_it_does_not_exist_is_a_finding(self, status):
        """404 and 410 are the only statuses that assert absence.

        Parametrised off `_ABSENT_STATUSES` itself, so every member is
        covered. That is NOT a guard against the set growing -- the first gate
        on §4.52 pointed out that the expectation is derived from the same set,
        so adding 451 would simply add a passing case. The guard is
        `test_the_absence_set_is_exactly_the_two_statuses_that_assert_absence`
        below, which pins the membership; this one pins the behaviour.
        """
        result = await _crawl(robots=httpx.Response(status),
                              sitemap=_ok_sitemap())
        assert result.robots_txt_found is False
        assert result.robots_txt_rules == []

    @pytest.mark.asyncio
    @pytest.mark.parametrize("status", [500, 502, 503, 429, 403, 401])
    async def test_any_other_non_200_established_nothing(self, status):
        """The defect. Each of these stored False and printed "not found".

        503 and 429 are transient (P1 -- a retry may well find the file). 403
        and 401 mean the server refused to show it, which is not the same claim
        as "it is not there". None of the four is a fact about the site's SEO.
        """
        result = await _crawl(robots=httpx.Response(status),
                              sitemap=_ok_sitemap())
        assert result.robots_txt_found is None, (
            f"HTTP {status} on robots.txt is not evidence that the site has "
            "no robots.txt")
        assert result.robots_txt_rules == []

    def test_the_absence_set_is_exactly_the_two_statuses_that_assert_absence(self):
        """Adding a status here is a decision about what we claim, not a tweak.

        404 and 410 are the only HTTP statuses that assert the resource does
        not exist. A 403 or 451 means the server would not show it, which is a
        different thing to tell the user. Pinned as a literal so widening the
        set has to be argued for in a diff rather than inherited by a
        parametrised test that derives its expectation from the set.
        """
        assert _ABSENT_STATUSES == frozenset({404, 410})

    @pytest.mark.asyncio
    async def test_a_transport_error_established_nothing(self):
        """A DNS failure is a fact about our network, not about their site."""
        result = await _crawl(robots=httpx.ConnectError("no route to host"),
                              sitemap=_ok_sitemap())
        assert result.robots_txt_found is None

    @pytest.mark.asyncio
    async def test_an_ssrf_refusal_established_nothing(self):
        """Row 4 of the table, and the row that nearly shipped unpinned.

        The first gate on §4.52 found that no test in the suite asserted
        `found` for an SSRF refusal: `tests/test_ssrf_guard_class.py` exercises
        the branch but asserts only `raw_text` and `sitemap_urls`, so flipping
        this return site to `found=False` left both suites green -- on one of
        the four outcomes the whole cycle exists to fix. "One case per row" was
        a claim about this file, and it was false until this case existed.

        `is_ssrf_safe` is patched on `api.crawler.robots` only, so the page
        fetches and the sitemap's own `_sitemap_url_is_safe` are unaffected and
        the crawl still runs.
        """
        import unittest.mock as mock
        with mock.patch("api.crawler.robots.is_ssrf_safe", return_value=False):
            result = await _crawl(
                robots=httpx.Response(200, text=_ROBOTS_TXT),
                sitemap=_ok_sitemap())
        assert result.robots_txt_found is None, (
            "a refused fetch establishes nothing: we never read the file")
        assert result.robots_txt_rules == []
        # The refusal must not take the sitemap with it, or this case would
        # pass while measuring the wrong thing.
        assert result.sitemap_found is True

    @pytest.mark.asyncio
    async def test_fetch_robots_itself_reports_a_refusal_as_nothing(self):
        """The same row one layer down, where the value is decided."""
        import unittest.mock as mock
        with respx.mock:
            respx.get(ROBOTS).mock(
                return_value=httpx.Response(200, text=_ROBOTS_TXT))
            with mock.patch("api.crawler.robots.is_ssrf_safe",
                            return_value=False):
                async with httpx.AsyncClient() as client:
                    data = await fetch_robots(BASE, client)
        assert data.found is None
        assert data.raw_text is None
        assert data.is_allowed(BASE) is True, (
            "a refusal stays permissive for crawling -- only the reported "
            "fact changes")

    @pytest.mark.asyncio
    async def test_robots_never_fetched_established_nothing(self):
        """`respect_robots=False`: the user turned the fetch off themselves.

        The worst reading of the old behaviour. The dashboard told the user
        their site had no robots.txt because they had asked us not to look.
        """
        result = await _crawl(
            robots=httpx.Response(200, text=_ROBOTS_TXT),
            sitemap=_ok_sitemap(),
            settings=CrawlSettings(crawl_delay_ms=0, respect_robots=False))
        assert result.robots_txt_found is None
        assert result.robots_txt_rules == []


class TestTheSitemapStoresWhatItEstablished:
    @pytest.mark.asyncio
    async def test_a_parsed_sitemap_is_found(self):
        result = await _crawl(robots=httpx.Response(200, text=_ROBOTS_TXT),
                              sitemap=_ok_sitemap())
        assert result.sitemap_found is True
        assert result.sitemap_url_found == SITEMAP

    @pytest.mark.asyncio
    async def test_reached_and_absent_is_a_finding(self):
        """A 404 from a site we reached is the real SITEMAP_MISSING case."""
        result = await _crawl(robots=httpx.Response(200, text=_ROBOTS_TXT),
                              sitemap=httpx.Response(404))
        assert result.sitemap_found is False
        assert result.sitemap_url_found is None
        codes = [i.code for i in result.issues]
        assert "SITEMAP_MISSING" in codes, (
            "a site that answered and has no sitemap must still be told so -- "
            "this is the half of the fix that is easy to break by suppressing "
            "the issue unconditionally")

    @pytest.mark.asyncio
    async def test_unreachable_established_nothing_and_emits_no_finding(self):
        """The defect, and the one case where it reached the issue list.

        `SitemapResult.reachable` has carried this distinction since SD2.3;
        `engine.py` read `.found` and discarded it. So an unreachable site got
        a scored SITEMAP_MISSING -- `_ISSUE_SCORING` gives it (2, 2) -- in the
        list the user works from, for a sitemap nobody ever looked at.
        """
        result = await _crawl(robots=httpx.Response(200, text=_ROBOTS_TXT),
                              sitemap=httpx.ConnectError("no route to host"))
        assert result.pages_crawled >= 1, (
            "`_nothing_measured` also returns sitemap_found=None with no "
            "issues, so without this the case cannot tell 'the sitemap was "
            "unreachable' from 'the crawl never ran' -- raised as N2 by the "
            "first gate on §4.52")
        assert result.sitemap_found is None
        assert result.sitemap_url_found is None, (
            "nothing established means no sitemap URL to show: this is the "
            "truthiness test at engine.py that §4.52 deliberately did NOT "
            "change, pinned so that 'it happens to be falsy' stays true")
        codes = [i.code for i in result.issues]
        assert "SITEMAP_MISSING" not in codes, (
            "a sitemap we could not fetch is not a sitemap the site lacks")

    @pytest.mark.asyncio
    async def test_a_5xx_is_unreachable_not_absent(self):
        """P1 at the sitemap layer: a retryable status is not a negative."""
        result = await _crawl(robots=httpx.Response(200, text=_ROBOTS_TXT),
                              sitemap=httpx.Response(503))
        assert result.sitemap_found is None
        assert "SITEMAP_MISSING" not in [i.code for i in result.issues]


class TestTheCrawlThatNeverStarted:
    def test_nothing_measured_establishes_neither_fact(self):
        """`_nothing_measured` passed False under a comment regretting it.

        Not reachable through the HTTP API (`_normalise_and_validate_target`
        returns 422 first), so no user has seen this -- which is exactly why it
        is worth a test: the one caller who reaches it is a script or a test
        with no router in front of it to notice.
        """
        result = _nothing_measured("job-x", CrawlSettings())
        assert result.robots_txt_found is None
        assert result.sitemap_found is None

    def test_the_dataclass_default_is_not_a_finding(self):
        """A field nobody assigned has established nothing, not "absent"."""
        assert CrawlResult.robots_txt_found is None
        assert CrawlResult.sitemap_found is None


class TestEveryRobotsDataNamesWhatItEstablished:
    """`found` is keyword-only with a default, so a caller CAN omit it.

    The default is the safe one -- None, "nothing established" -- but a
    production site that omits it reports nothing where it may have known
    something. Test helpers that only exercise parsing legitimately omit it, so
    the rule is scoped to `api/`: eleven test construction sites stay as they
    are, and the four that feed the dashboard must say what they established.

    This is the discipline `_KNOWN_UNPERSISTED` and
    `TestEveryConstructionSiteIsGuarded` already use in this suite: an escape
    hatch you have to write down is one you have to justify.
    """

    def test_every_api_construction_site_passes_found(self):
        # Anchored to this file rather than the CWD: `Path("api")` yields
        # nothing when pytest runs from elsewhere, and a walk that finds no
        # nodes passes every assertion below it (N3, first gate on §4.52).
        api_dir = Path(__file__).resolve().parent.parent / "api"
        assert api_dir.is_dir(), f"no api/ directory at {api_dir}"
        offenders: list[str] = []
        sites = 0
        for path in sorted(api_dir.rglob("*.py")):
            tree = ast.parse(path.read_text())
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                func = node.func
                name = (func.attr if isinstance(func, ast.Attribute)
                        else getattr(func, "id", None))
                if name != "RobotsData":
                    continue
                sites += 1
                if not any(kw.arg == "found" for kw in node.keywords):
                    offenders.append(f"{path}:{node.lineno}")
        assert sites >= 4, (
            f"found only {sites} RobotsData construction sites under "
            f"{api_dir}; `fetch_robots` alone has four, so a lower count means "
            "this walk is not seeing the code it claims to check")
        assert not offenders, (
            "these RobotsData constructions under api/ do not say what the "
            "fetch established, so they silently report 'not recorded': "
            f"{offenders}")


class TestTheTwoLayersAgree:
    """`fetch_robots` is the only thing that decides robots `found`.

    `engine.py` reads `robots_data.found` and must not re-derive it. A second
    implementation of the same rule is how §4.50's defect survived into §4.51
    and this one: the rule lived in each renderer instead of in one place.
    """

    @pytest.mark.asyncio
    @pytest.mark.parametrize("outcome,expected", [
        (httpx.Response(200, text=_ROBOTS_TXT), True),
        (httpx.Response(404), False),
        (httpx.Response(410), False),
        (httpx.Response(503), None),
        (httpx.Response(403), None),
        (httpx.ConnectError("boom"), None),
    ])
    async def test_fetch_robots_and_the_crawl_report_the_same_thing(
            self, outcome, expected):
        with respx.mock:
            if isinstance(outcome, Exception):
                respx.get(ROBOTS).mock(side_effect=outcome)
            else:
                respx.get(ROBOTS).mock(return_value=outcome)
            async with httpx.AsyncClient() as client:
                data = await fetch_robots(BASE, client)
        assert data.found is expected

        crawl = await _crawl(robots=outcome, sitemap=_ok_sitemap())
        assert crawl.robots_txt_found is expected, (
            "the engine disagreed with fetch_robots about the same fetch")
