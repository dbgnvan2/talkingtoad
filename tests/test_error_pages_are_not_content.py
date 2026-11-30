"""Phase 8 item 1 — an error page is not content.

Spec: §4.27 of docs/functional-specification.md

`engine.py` states the intent plainly at the HTML branch — "Skip SEO checks on
4xx/5xx pages — they are error pages, not real content" — and that line sits 47
lines AFTER the `all_pages.append(page)` that puts the page into the cross-page
population. A themed 404 carries a title, a meta description and an H1, so it
passed the title/meta/h1 filter and was compared against the real pages.

Seven dead internal links therefore produced, for that one defect:

    BROKEN_LINK_404      x 7
    TITLE_DUPLICATE      x 7   <- invented
    META_DESC_DUPLICATE  x 7   <- invented
    CANONICAL_MISSING    x 7   <- invented

with `duplicate_urls` on each row citing the six other nonexistent URLs as the
pages it duplicates. Measured in the project database before the fix: 158
TITLE_DUPLICATE rows sitting on a page the crawl itself recorded as 4xx, across
29 jobs.

The asset branch received exactly this fix in D1 ("ten broken <img> tags
returning the same error page would hash identically and fabricate
IMG_DUPLICATE_CONTENT on nine of them"). The page-level duplicate checks never
did.

Every test here drives `run_crawl`. The defect survived a 5946-test suite
because no cross-page test ever built a 4xx page: the fixtures are all
status 200, so the filter they were testing was never the one that mattered.

Two adversarial partners, because the cheap way to pass the first test is to
stop reporting duplicates at all:
  * genuinely duplicate titles on two 200-status pages are still reported;
  * a page whose only inbound link lives ON the 404 page is still not an
    orphan — withholding content assessment must not remove the error page's
    anchors from the link graph.
"""

from __future__ import annotations

import httpx
import pytest
import respx

from api.crawler.engine import CrawlSettings, run_crawl

BASE = "https://example.com/"
ROBOTS = "https://example.com/robots.txt"
SITEMAP = "https://example.com/sitemap.xml"
ALLOW = "User-agent: *\nAllow: /\n"

# One themed error page, served for every dead URL — the realistic case. Its
# title and description are identical on all of them, which is what made them
# bucket together as duplicates of one another.
ERROR_TITLE = "Page Not Found | Example Charity"
ERROR_DESC = "Sorry, we could not find the page you were looking for. Try our homepage."


def _html(title: str, desc: str, h1: str, body: str = "", canonical: str | None = None) -> str:
    link = f"<link rel='canonical' href='{canonical}'>" if canonical else ""
    return ("<!DOCTYPE html><html lang='en'><head>"
            f"<title>{title}</title>"
            f"<meta name='description' content='{desc}'>"
            f"{link}</head><body><h1>{h1}</h1>"
            f"<p>{'word ' * 80}</p>{body}</body></html>")


def _ok(text: str, status: int = 200) -> httpx.Response:
    return httpx.Response(status, text=text, headers={"content-type": "text/html; charset=utf-8"})


# No trailing slashes: normalise_url strips them on every path but the root,
# so a fixture registered at /dead-1/ is never the URL the crawler requests.
DEAD = [f"https://example.com/dead-{n}" for n in range(1, 8)]


def _error_page() -> httpx.Response:
    """A themed 404: real title, real meta description, real H1. Status 404."""
    return _ok(_html(ERROR_TITLE, ERROR_DESC, "Oops"), status=404)


async def _crawl(job: str, wire, *, max_pages: int = 25):
    with respx.mock(assert_all_called=False) as mock:
        mock.get(ROBOTS).mock(return_value=httpx.Response(200, text=ALLOW))
        mock.get(SITEMAP).mock(return_value=httpx.Response(404))
        wire(mock)
        mock.route(host="example.com").mock(return_value=httpx.Response(404))
        return await run_crawl(job, BASE, CrawlSettings(
            crawl_delay_ms=0, max_pages=max_pages))


def _count(issues, code: str) -> int:
    return sum(1 for i in issues if i.code == code)


def _codes_on(issues, url: str) -> set[str]:
    return {i.code for i in issues if i.page_url == url}


# ── The one that matters ────────────────────────────────────────────────────

class TestSevenDeadLinksAreOneDefect:
    """Seven broken links report seven broken links, and nothing else."""

    @staticmethod
    def _wire(mock):
        body = "".join(f"<a href='{u}'>More</a>" for u in DEAD)
        mock.get(BASE).mock(return_value=_ok(
            _html("Example Charity — Home", "The homepage description, long enough to pass.",
                  "Welcome", body)))
        for u in DEAD:
            mock.get(u).mock(return_value=_error_page())

    async def test_each_dead_link_is_reported_broken(self):
        res = await _crawl("job-dead-reported", self._wire)
        assert _count(res.issues, "BROKEN_LINK_404") == 7

    async def test_the_error_pages_invent_no_duplicate_content(self):
        res = await _crawl("job-dead-no-dupes", self._wire)
        for code in ("TITLE_DUPLICATE", "META_DESC_DUPLICATE", "CANONICAL_MISSING"):
            assert _count(res.issues, code) == 0, (
                f"{code} fired on a page that does not exist: "
                f"{[i.page_url for i in res.issues if i.code == code]}")

    async def test_the_only_finding_on_a_dead_url_is_that_it_is_dead(self):
        # Beyond the three duplicate codes: a URL that returns 404 must not
        # collect thin-content, heading, canonical or AI-readiness findings
        # either. The internal-HTML branch files BROKEN_LINK_404 against the
        # dead URL itself (its linking pages are in `extra.sources`), so that
        # one code is expected here and nothing else is.
        res = await _crawl("job-dead-clean", self._wire)
        for u in DEAD:
            assert _codes_on(res.issues, u) == {"BROKEN_LINK_404"}, \
                f"findings filed against the nonexistent {u}: {_codes_on(res.issues, u)}"

    async def test_the_page_is_still_crawled_and_its_status_still_recorded(self):
        # The fix withholds CONTENT ASSESSMENT, not the page. Dropping the row
        # would be the opposite error: the operator would lose the record that
        # the URL was reached and what it answered.
        res = await _crawl("job-dead-stored", self._wire)
        by_url = {p.url: p for p in res.pages}
        for u in DEAD:
            assert u in by_url, f"{u} was crawled but not recorded"
            assert by_url[u].status_code == 404


# ── A 5xx is the same rule ──────────────────────────────────────────────────

class TestServerErrorsToo:
    async def test_two_500_pages_are_not_duplicates_of_each_other(self):
        def wire(mock):
            a, b = "https://example.com/a", "https://example.com/b"
            mock.get(BASE).mock(return_value=_ok(_html(
                "Example Charity — Home", "The homepage description, long enough to pass.",
                "Welcome", f"<a href='{a}'>A</a><a href='{b}'>B</a>")))
            for u in (a, b):
                mock.get(u).mock(return_value=_ok(
                    _html("500 Server Error", ERROR_DESC, "Error"), status=500))

        res = await _crawl("job-5xx", wire)
        assert _count(res.issues, "BROKEN_LINK_5XX") == 2
        assert _count(res.issues, "TITLE_DUPLICATE") == 0


# ── Adversarial partner 1: the filter is not a blanket off-switch ───────────

class TestRealDuplicatesAreStillReported:
    """The cheap way to pass the test above is to stop reporting duplicates."""

    @staticmethod
    def _wire(mock):
        a, b = "https://example.com/fees", "https://example.com/pricing"
        mock.get(BASE).mock(return_value=_ok(_html(
            "Example Charity — Home", "The homepage description, long enough to pass.",
            "Welcome", f"<a href='{a}'>Fees</a><a href='{b}'>Pricing</a>")))
        # Two REAL pages, status 200, genuinely sharing a title and description.
        for u in (a, b):
            mock.get(u).mock(return_value=_ok(_html(
                "Our Counselling Fees", "What our counselling sessions cost and how to pay.",
                "Fees")))

    async def test_two_live_pages_sharing_a_title_still_report_it(self):
        res = await _crawl("job-real-dupes", self._wire)
        assert _count(res.issues, "TITLE_DUPLICATE") == 2, \
            "the status filter suppressed a real duplicate-content finding"

    async def test_two_live_pages_sharing_a_description_still_report_it(self):
        res = await _crawl("job-real-desc-dupes", self._wire)
        assert _count(res.issues, "META_DESC_DUPLICATE") == 2

    async def test_a_live_page_beside_error_pages_is_still_assessed(self):
        # Mixed site: the error pages are withheld, the live duplicates are not.
        def wire(mock):
            a, b = "https://example.com/fees", "https://example.com/pricing"
            body = ("".join(f"<a href='{u}'>More</a>" for u in DEAD)
                    + f"<a href='{a}'>Fees</a><a href='{b}'>Pricing</a>")
            mock.get(BASE).mock(return_value=_ok(_html(
                "Example Charity — Home", "The homepage description, long enough to pass.",
                "Welcome", body)))
            for u in DEAD:
                mock.get(u).mock(return_value=_error_page())
            for u in (a, b):
                mock.get(u).mock(return_value=_ok(_html(
                    "Our Counselling Fees", "What our counselling sessions cost and how to pay.",
                    "Fees")))

        res = await _crawl("job-mixed", wire)
        assert _count(res.issues, "BROKEN_LINK_404") == 7
        # Exactly the two real pages, and neither of the seven dead ones.
        dup_urls = {i.page_url for i in res.issues if i.code == "TITLE_DUPLICATE"}
        assert dup_urls == {"https://example.com/fees", "https://example.com/pricing"}


# ── Adversarial partner 2: the link graph keeps the error page's anchors ────

class TestWithholdingAssessmentDoesNotManufactureAnOrphan:
    """An error page contributes no content and all of its links.

    A 404 page's nav is real markup. If excluding the page from the content
    population also removed it from the link graph, every page reachable only
    through it would become an invented ORPHAN_PAGE — trading one false
    positive for another.
    """

    async def test_a_page_linked_only_from_a_404_page_is_not_an_orphan(self):
        target = "https://example.com/newsletter"

        def wire(mock):
            dead = "https://example.com/dead-1"
            mock.get(BASE).mock(return_value=_ok(_html(
                "Example Charity — Home", "The homepage description, long enough to pass.",
                "Welcome", f"<a href='{dead}'>Gone</a>")))
            # The themed 404 carries the site nav, including the only link to
            # the target page.
            mock.get(dead).mock(return_value=_ok(_html(
                ERROR_TITLE, ERROR_DESC, "Oops",
                f"<a href='{target}'>Newsletter</a>"), status=404))
            mock.get(target).mock(return_value=_ok(_html(
                "Our Newsletter", "Sign up for occasional news from the charity.",
                "Newsletter")))

        res = await _crawl("job-orphan-via-404", wire)
        orphans = {i.page_url for i in res.issues if i.code == "ORPHAN_PAGE"}
        assert target not in orphans, \
            "the error page's anchors were dropped from the link graph"
