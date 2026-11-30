"""Phase 8 item 5.4 — one missing canonical tag is one finding.

Spec: §4.29 of docs/functional-specification.md

`check_page` already states the rule:

    # Only emit if CANONICAL_MISSING hasn't already fired — that issue is
    # more specific and actionable; emitting both on the same page is redundant.
    if page.canonical_url is None and not any(i.code == "CANONICAL_MISSING" for i in issues):

`issues` there is the PER-PAGE list, so the guard sees only the query-string
emission in `metadata.py`. The near-duplicate emission comes from
`check_cross_page`, which runs after the whole crawl — the guard is not weak
there, it is structurally blind, and its comment claims a completeness it cannot
have. 14 pages in the project database carry both codes: impact 6 plus impact 2,
and two rows, for one `<link rel="canonical">`.

The adversarial partner is the point of the pair: `CANONICAL_SELF_MISSING` must
still fire on an ordinary page that simply has no canonical tag. Suppressing it
everywhere would pass the first test and delete a real check.
"""

from __future__ import annotations

import httpx
import pytest
import respx

from api.crawler.engine import CrawlSettings, run_crawl

BASE = "https://example.com/"
ROBOTS = "https://example.com/robots.txt"
A, B = "https://example.com/fees", "https://example.com/pricing"

# Long enough to clear the thin-content and duplicate-detection floors.
BODY = " ".join(f"sentence number {n} about counselling fees and payment" for n in range(40))

DUP_TITLE = "Our Counselling Fees"
DUP_DESC = "What our counselling sessions cost, how to pay, and our sliding scale."


def _html(title: str, desc: str, h1: str, body: str, canonical: str | None = None) -> str:
    link = f"<link rel='canonical' href='{canonical}'>" if canonical else ""
    return ("<!DOCTYPE html><html lang='en'><head>"
            f"<title>{title}</title><meta name='description' content='{desc}'>"
            f"{link}</head><body><h1>{h1}</h1><p>{body}</p></body></html>")


def _ok(text: str) -> httpx.Response:
    return httpx.Response(200, text=text, headers={"content-type": "text/html; charset=utf-8"})


async def _crawl(job: str, wire):
    with respx.mock(assert_all_called=False) as mock:
        mock.get(ROBOTS).mock(return_value=httpx.Response(200, text="User-agent: *\nAllow: /\n"))
        mock.get("https://example.com/sitemap.xml").mock(return_value=httpx.Response(404))
        wire(mock)
        mock.route(host="example.com").mock(return_value=httpx.Response(404))
        return await run_crawl(job, BASE, CrawlSettings(crawl_delay_ms=0, max_pages=10))


def _codes_on(issues, url: str) -> list[str]:
    return [i.code for i in issues if i.page_url == url]


NAV = f"<a href='{A}'>Fees</a><a href='{B}'>Pricing</a>"


def _near_duplicate_site(mock):
    """Two near-duplicate pages, neither carrying a canonical tag."""
    mock.get(BASE).mock(return_value=_ok(_html(
        "Example Charity Home", "The homepage description, long enough to pass.",
        "Welcome", BODY + NAV, canonical=BASE)))
    for u in (A, B):
        mock.get(u).mock(return_value=_ok(_html(DUP_TITLE, DUP_DESC, "Fees", BODY)))


class TestTheNearDuplicateCondition:
    async def test_the_near_duplicate_condition_really_fires(self):
        # The premise. Without CANONICAL_MISSING there is nothing to supersede
        # and the test below would pass for the wrong reason.
        res = await _crawl("job-canon-premise", _near_duplicate_site)
        assert "CANONICAL_MISSING" in _codes_on(res.issues, A)

    async def test_a_page_is_charged_for_one_missing_tag_once(self):
        res = await _crawl("job-canon-once", _near_duplicate_site)
        for u in (A, B):
            codes = _codes_on(res.issues, u)
            assert "CANONICAL_SELF_MISSING" not in codes, (
                f"{u} was charged twice for one missing <link rel='canonical'>: "
                f"{[c for c in codes if c.startswith('CANONICAL')]}")

    async def test_the_impact_charged_is_the_parents_alone(self):
        res = await _crawl("job-canon-impact", _near_duplicate_site)
        canon = [i for i in res.issues
                 if i.page_url == A and i.code.startswith("CANONICAL")]
        assert len(canon) == 1
        assert canon[0].impact == 6, "the surviving row must be the warning, not the info one"


class TestTheSelfReferenceCheckStillWorks:
    """Adversarial: suppressing the child everywhere would pass the tests above."""

    async def test_an_ordinary_page_with_no_canonical_still_reports_it(self):
        def wire(mock):
            mock.get(BASE).mock(return_value=_ok(_html(
                "Example Charity Home", "The homepage description, long enough to pass.",
                "Welcome", BODY + f"<a href='{A}'>Fees</a>", canonical=BASE)))
            # One page, distinct title and description, no canonical tag, and no
            # query string — so nothing triggers CANONICAL_MISSING.
            mock.get(A).mock(return_value=_ok(_html(
                "Our Counselling Fees", "What our counselling sessions cost and how to pay.",
                "Fees", BODY)))

        res = await _crawl("job-canon-self", wire)
        codes = _codes_on(res.issues, A)
        assert "CANONICAL_SELF_MISSING" in codes
        assert "CANONICAL_MISSING" not in codes

    async def test_suppression_is_per_page_not_site_wide(self):
        # A near-duplicate pair plus an unrelated page that only lacks the
        # self-reference. The unrelated page must keep its finding: the
        # retraction is keyed on page_url, and a site-wide set would silence it.
        other = "https://example.com/about"

        def wire(mock):
            _near_duplicate_site(mock)
            mock.get(BASE).mock(return_value=_ok(_html(
                "Example Charity Home", "The homepage description, long enough to pass.",
                "Welcome", BODY + NAV + f"<a href='{other}'>About</a>", canonical=BASE)))
            mock.get(other).mock(return_value=_ok(_html(
                "About Our Charity", "Who we are, where we work and how we are funded.",
                "About", BODY)))

        res = await _crawl("job-canon-mixed", wire)
        assert "CANONICAL_SELF_MISSING" in _codes_on(res.issues, other)
        assert "CANONICAL_SELF_MISSING" not in _codes_on(res.issues, A)
