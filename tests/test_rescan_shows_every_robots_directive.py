"""A rescan shows every robots.txt directive, as a full crawl already does.

`robots_txt_rules` is built twice from one rule -- keep every non-blank,
non-comment line -- by `_preflight` (`api/crawler/engine.py`) and again inline
by the single-page scan endpoint (`api/routers/crawl.py`). The scan copy ended
with `robots_rules = robots_rules[:10]`; `_preflight` has never capped it.

Both write `crawl_jobs.robots_txt_rules`, which `get_summary` returns as
`summary["robots_txt"]["rules"]`, which `CategoryPanel.jsx:372-378` renders
behind a disclosure control reading `{rules.length} rules`. That string is a
count of the site's directives, not a "first ten" marker, so a rescan of a
forty-directive robots.txt made the dashboard state "10 rules" about a site
that published forty: P13 (one rule, two implementations) and P31 (a truncated
list presented as a measurement), not merely P2/P9.

Spec: docs/pending/2026-12-01_rescan-robots-rule-cap.md
"""
from __future__ import annotations

import logging

import httpx
import pytest
import respx

from api.crawler.engine import CrawlSettings, _preflight
from api.routers.crawl import scan_single_page
from api.services.sqlite_store import SQLiteJobStore

BASE = "https://e.test"
PAGE = BASE + "/a-page/"

# Forty directives. The number is not decorative: the cap this file exists to
# catch was ten, and a fixture OF ten passes under both the capped and the
# uncapped code. test_the_fixture_is_bigger_than_the_cap_it_catches asserts
# that this stays true of whatever the fixture is later edited to.
_PATH_RULES = [f"Disallow: /section-{n:02d}/" for n in range(1, 39)]
_DIRECTIVES = ["User-agent: *", *_PATH_RULES,
               f"Sitemap: {BASE}/sitemap.xml"]

ROBOTS_TXT = (
    "# a comment, which is not a directive\n"
    + "\n".join(_DIRECTIVES)
    + "\n\n# a trailing comment\n"
)

COMMENTS_ONLY = "# one\n#two\n\n   # three\n"

CLEAN_HTML = (
    "<!DOCTYPE html><html lang='en'><head>"
    "<title>A Perfectly Reasonable Page Title For Testing</title>"
    "<meta name='description' content='"
    + "A sufficiently long and entirely unremarkable meta description. " * 2
    + "'></head><body><h1>A Perfectly Reasonable Heading</h1>"
    "<p>" + " ".join(["word"] * 400) + "</p></body></html>"
)


@pytest.fixture
async def store(tmp_path):
    s = SQLiteJobStore(db_path=str(tmp_path / "t.db"))
    await s.init()
    try:
        yield s
    finally:
        await s.close()


async def _rescan_rules(store, robots_text: str) -> list[str]:
    """The rules the DASHBOARD gets after a single-page rescan.

    Read back through `get_summary` rather than off the endpoint's return
    value, because the summary is what the panel renders. A cap reintroduced
    anywhere between the filter and the summary reddens here.
    """
    with respx.mock(assert_all_mocked=False, assert_all_called=False) as rx:
        rx.get(f"{BASE}/robots.txt").mock(
            return_value=httpx.Response(200, text=robots_text))
        rx.get(PAGE).mock(return_value=httpx.Response(
            200, text=CLEAN_HTML, headers={"content-type": "text/html"}))
        rx.route().mock(return_value=httpx.Response(404, text="not found"))
        result = await scan_single_page(url=PAGE, authenticated=False,
                                        store=store)
    summary = await store.get_summary(result["job_id"])
    return summary["robots_txt"]["rules"]


async def _preflight_rules(robots_text: str) -> list[str]:
    """The rules a FULL CRAWL keeps, from the other implementation."""
    with respx.mock(assert_all_mocked=False, assert_all_called=False) as rx:
        rx.get(f"{BASE}/robots.txt").mock(
            return_value=httpx.Response(200, text=robots_text))
        rx.route().mock(return_value=httpx.Response(404, text="not found"))
        async with httpx.AsyncClient() as client:
            preflight = await _preflight(
                BASE, CrawlSettings(crawl_delay_ms=0), client, 0.0,
                logging.getLogger("test"))
    return preflight.robots_rules


class TestTheRescanKeepsEveryDirective:
    @pytest.mark.asyncio
    async def test_a_rescan_shows_all_forty_directives(self, store):
        assert await _rescan_rules(store, ROBOTS_TXT) == _DIRECTIVES

    @pytest.mark.asyncio
    async def test_the_count_the_panel_prints_is_the_sites_real_count(self, store):
        """The panel renders `{rules.length} rules`, so the length IS a claim.

        Asserted separately from the list because a future change could keep
        the full list in the column and trim what the summary returns; the
        reader would still be told a false count.
        """
        rules = await _rescan_rules(store, ROBOTS_TXT)
        assert len(rules) == len(_DIRECTIVES) == 40

    @pytest.mark.asyncio
    async def test_the_last_directive_in_the_file_survives(self, store):
        """Names the failure mode directly: a head-slice drops the tail.

        The `Sitemap:` line is last in the fixture and is the directive whose
        loss matters most -- a reader told their robots.txt declares no
        sitemap has a reason to go and add one that is already there.
        """
        rules = await _rescan_rules(store, ROBOTS_TXT)
        assert rules[-1] == f"Sitemap: {BASE}/sitemap.xml"
        assert "Disallow: /section-38/" in rules


class TestTheTwoImplementationsAgree:
    @pytest.mark.asyncio
    async def test_a_rescan_and_a_crawl_keep_the_same_list(self, store):
        """P13. One rule, two implementations, asserted equal element by element.

        After this change parity is held by a test rather than guaranteed by
        construction -- the shared filter is not extracted (out of scope, see
        TODO.md). So this is the test that reddens if either side moves,
        whichever side it is.
        """
        assert await _rescan_rules(store, ROBOTS_TXT) == \
            await _preflight_rules(ROBOTS_TXT)

    @pytest.mark.asyncio
    async def test_neither_implementation_caps_the_list(self, store):
        """Both sides measured against the file, not against each other.

        Two implementations that agree can agree on the wrong answer: if a cap
        were added to `_preflight` as well, the parity test above would stay
        green. This one fails in that case.
        """
        assert len(await _preflight_rules(ROBOTS_TXT)) == 40
        assert len(await _rescan_rules(store, ROBOTS_TXT)) == 40


class TestTheTestsCannotPassVacuously:
    def test_the_fixture_is_bigger_than_the_cap_it_catches(self):
        """A fixture of ten passes with or without `[:10]`.

        This guards the fixture rather than the code: the defect was a cap of
        ten, so any fixture at or below ten would have been green against it.
        """
        assert len(_DIRECTIVES) > 10

    def test_the_fixture_holds_lines_a_broken_filter_would_keep(self):
        """So "forty rules" cannot be reached by a filter that stopped filtering.

        Derived, not counted by hand: the first draft of this test asserted
        three comment lines when the fixture has two, which is the same
        hand-mirrored-number mistake the filter tests exist to catch. The
        property that matters is that the raw file has MORE lines than it has
        directives, so an implementation returning `raw_text.splitlines()`
        gives a different number and the equality tests above fail.
        """
        raw = ROBOTS_TXT.splitlines()
        assert len(raw) > len(_DIRECTIVES)
        assert any(line.lstrip().startswith("#") for line in raw)
        assert any(not line.strip() for line in raw)

    @pytest.mark.asyncio
    async def test_a_robots_txt_of_only_comments_still_yields_nothing(self, store):
        """The filter is still a filter.

        Without this, every assertion above is satisfiable by `robots_rules =
        raw_text.splitlines()`, which would show the reader comments as
        directives -- the defect the 2026-11-30 BOM work closed.
        """
        assert await _rescan_rules(store, COMMENTS_ONLY) == []
        assert await _preflight_rules(COMMENTS_ONLY) == []
