"""LX1/LX2/LX3 — a URL the fetcher cannot even build must not abort a crawl.

Spec: docs/functional-specification.md §4.3 (LX1–LX3, folded 2026-10-07)

Found on kcfamilysystems.org (2026-10-07). The site could not be scanned at all:
two jobs reached `checking_external_links` after successfully crawling 109 pages
and then died with

    Invalid non-printable ASCII character in URL, '\\n' at position 80.

causing the router to mark the job `failed`. `crawled_pages` held zero rows for
both, so every finding from those 109 pages was discarded. A whole-site audit
was lost to one character on one page.

The chain, each link verified against the live site:

* `https://www.kcfamilysystems.org/other-bowen-organizations/` contains an
  unclosed attribute quote — `<a href="http://www.csnsf.org/borderprograms>` —
  so the href swallowed 317 characters of surrounding markup, newlines included.
* `parser._extract_links` only calls `.strip()`, which trims the ends, not the
  interior; and `urljoin` PRESERVES the control character for a cross-scheme
  href (`http://` on an `https://` page) because that branch returns the raw
  string. A same-scheme href was cleaned before anything saw it, which is why
  exactly one link site-wide was affected.
* `is_same_domain` said external, so the malformed URL entered the external-link
  queue rather than the crawl frontier — the page crawl therefore completed.
* `httpx.InvalidURL` subclasses bare `Exception`, NOT `HTTPError` and NOT
  `RequestError`, so `fetch_page` (which caught only `TooManyRedirects` and
  `RequestError`) let it through, and it surfaced in the job-failure handler.

`HREF_AS_WRITTEN` below is the verbatim 317-character href from the live page,
not a paraphrase — a test that cannot fail against the defect it names is worse
than no test (P27).
"""

from __future__ import annotations

import ast
import httpx
import inspect
import pytest
import respx
import textwrap
from unittest.mock import patch

from api.crawler import engine
from api.crawler.engine import CrawlResult, CrawlSettings, _display_href, run_crawl
from api.crawler.fetcher import fetch_page, make_client

# ── The verbatim href from the live page (317 chars). ──────────────────────
HREF_AS_WRITTEN = (
    "http://www.csnsf.org/borderprograms>http://www.csnsf.org/borderprograms"
    "</a></li>\n</ul>\n<p>Please note: This website is now available in English"
    " and Spanish.</p>\n<h5>Vermont</h5>\n<h6><strong>Vermont Center for Family"
    " Studies</strong></h6>\n<ul>\n \t<li>Erik Thompson</li>\n \t<li>Essex"
    " Junction, Vermont</li>\n \t<li><a href="
)

# A host under the reserved `.test` TLD: never resolves, so the DNS leg of
# `is_ssrf_safe` fails fast (gaierror -> allow) and no test touches the network.
BAD_HOST = "malformed.test"
MALFORMED_HREF = f"http://{BAD_HOST}/borderprograms>http://{BAD_HOST}/more</a></li>\n<ul>\n\t<li><a href="

BASE = "https://example.com/"
ROBOTS = "https://example.com/robots.txt"


def _home(extra_anchors: str = "") -> str:
    return (
        "<!DOCTYPE html><html lang='en'><head>"
        "<title>A Page With A Perfectly Reasonable Title Here</title>"
        "<meta name='description' content='A description long enough to pass the checks.'>"
        "</head><body><h1>Organizations</h1>"
        f"<p>{'word ' * 60}</p>"
        f"{extra_anchors}"
        "</body></html>"
    )


def _site(mock: respx.MockRouter, html: str) -> None:
    mock.get(ROBOTS).mock(
        return_value=httpx.Response(200, text="User-agent: *\nAllow: /\n"))
    mock.get("https://example.com/sitemap.xml").mock(return_value=httpx.Response(404))
    mock.get(BASE).mock(return_value=httpx.Response(
        200, text=html, headers={"content-type": "text/html"}))
    mock.route(host="example.com").mock(return_value=httpx.Response(404))


async def _crawl(job: str) -> CrawlResult:
    return await run_crawl(job, BASE, CrawlSettings(crawl_delay_ms=0, max_pages=1))


def _handled_exception_names(func) -> set[str]:
    """The exception class names the OUTERMOST `except` clauses of *func* name.

    Read from the shipped source with `ast` so the structural test cannot drift
    from the code it is checking: a handler deleted from `fetch_page` changes
    this set, and the assertion fails.

    Only handlers that are not themselves nested inside another `try` count.
    `fetch_page` contains an inner `except (ValueError, TypeError)` around a
    Content-Length parse; that guard is a different contract and must not be
    read as part of the request's exception taxonomy.
    """
    tree = ast.parse(textwrap.dedent(inspect.getsource(func)))
    names: set[str] = set()

    def walk(node, inside_try: bool) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.Try):
                if not inside_try:
                    for handler in child.handlers:
                        if handler.type is None:
                            continue
                        targets = (handler.type.elts
                                   if isinstance(handler.type, ast.Tuple)
                                   else [handler.type])
                        for target in targets:
                            if isinstance(target, ast.Attribute):
                                names.add(target.attr)
                            elif isinstance(target, ast.Name):
                                names.add(target.id)
                walk(child, True)
            else:
                walk(child, inside_try)

    walk(tree, False)
    return names


# ── LX1: the fetcher itself ────────────────────────────────────────────────


class TestFetchPageNeverRaisesOnAnUnbuildableUrl:
    """`fetch_page`'s contract is "return a FetchResult, never raise". It held
    for `TooManyRedirects` and every `RequestError` and failed for
    `InvalidURL`, whose only fault is its parent class."""

    async def test_the_live_malformed_url_returns_a_result(self):
        """The exact failure string from the two failed jobs."""
        async with make_client() as client:
            result = await fetch_page(HREF_AS_WRITTEN, client)

        assert result.status_code == 0
        assert result.error is not None
        assert result.error.startswith("INVALID_URL"), (
            f"expected an INVALID_URL classification, got {result.error!r}")

    @pytest.mark.parametrize("char", ["\n", "\r", "\t"])
    async def test_every_control_character_is_contained(self, char):
        """The live case was `\\n`; `\\r` and `\\t` reach the same httpx guard."""
        async with make_client() as client:
            result = await fetch_page(f"http://{BAD_HOST}/a{char}b", client)
        assert result.status_code == 0
        assert result.error.startswith("INVALID_URL")

    async def test_an_absurdly_long_url_is_contained(self):
        """Adversarial sibling: 10 000 characters must not raise either."""
        async with make_client() as client:
            result = await fetch_page(f"http://{BAD_HOST}/{'a' * 10_000}\n", client)
        assert result.status_code == 0

    def test_no_httpx_exception_class_is_left_unhandled(self):
        """Structural: the handler set must cover httpx's WHOLE taxonomy (LX1).

        This is the test that generalises the fix. `fetch_page` caught only
        `TooManyRedirects` and `RequestError`; `InvalidURL` escaped because
        httpx parents it on `Exception` rather than on `HTTPError`. Listing two
        more names fixes today's bug; asserting the whole taxonomy is covered
        means a third name appearing in a future httpx release cannot silently
        reopen the hole — the suite fails and forces a decision instead.

        The handler set is read off the shipped function with `ast`, not
        restated here, so deleting a handler cannot leave this green (P32 — a
        test oracle computed from the code under test would be circular, but a
        test that PARSES the code under test and compares it to a fixed list of
        httpx classes is checking the thing in doubt).
        """
        handled = _handled_exception_names(fetch_page)
        assert handled == {
            "TooManyRedirects", "RequestError", "InvalidURL",
            "StreamError", "HTTPError",
        }, (
            f"the handler set in fetch_page changed: {sorted(handled)}. "
            "If a handler was removed, an httpx exception can escape and abort "
            "a whole crawl again (LX1).")

        # Anything NOT covered must be on this list, with a reason. A name that
        # fails this assertion is either a new hole or a deliberate exclusion
        # that belongs here.
        delegated_to_the_per_link_guard = {
            # Not reachable from this code path (no cookies API is used, and the
            # response is never consumed twice), so catching them here would
            # hide a real defect rather than contain a library failure. The
            # engine's per-link guard (LX2) is the backstop either way.
            "CookieConflict",
            "RequestNotRead",
        }
        handles = (httpx.TooManyRedirects, httpx.RequestError,
                   httpx.InvalidURL, httpx.StreamError, httpx.HTTPError)
        unhandled = [
            name for name in dir(httpx)
            if inspect.isclass(getattr(httpx, name))
            and issubclass(getattr(httpx, name), Exception)
            and not issubclass(getattr(httpx, name), handles)
            and name not in delegated_to_the_per_link_guard
        ]
        assert unhandled == [], (
            f"these httpx exceptions escape every handler in fetch_page and "
            f"would abort a crawl: {unhandled}")

    def test_display_href_flattens_and_bounds_the_value(self):
        """A 317-char href with newlines must not reach a surface raw."""
        shown = _display_href(HREF_AS_WRITTEN)
        assert all(c.isprintable() for c in shown)
        assert "\n" not in shown and "\t" not in shown
        assert len(shown) < 160, shown
        assert str(len(HREF_AS_WRITTEN)) in shown, (
            "the truncation must state the true length rather than hide it")


# ── LX2/LX3: the engine's external-link phase ──────────────────────────────


class TestAMalformedHrefCannotAbortTheCrawl:
    """LX2 — the phase that aborted. LX3 — how it is reported."""

    async def test_the_crawl_returns_instead_of_dying(self):
        """The regression itself: on the live site this raised out of run_crawl.

        `run_crawl` returning at all is the assertion — under the old code the
        coroutine propagated `httpx.InvalidURL` and the router wrote
        `status="failed"`.
        """
        anchors = f'<a href="{MALFORMED_HREF}">CSNSF Border Programs</a>'
        with respx.mock(assert_all_called=False) as mock:
            _site(mock, _home(anchors))
            result = await _crawl("job-malformed-href")

        assert result.cancelled is False
        assert result.pages_crawled == 1, (
            "the page crawl must still be reported; on the live site 109 pages "
            "were crawled and then thrown away")

    async def test_the_finding_is_not_filed_as_a_timeout(self):
        """LX3/P14. We never sent a request, so we must not report that the
        destination was slow or unavailable — a claim about a third party."""
        anchors = f'<a href="{MALFORMED_HREF}">CSNSF Border Programs</a>'
        with respx.mock(assert_all_called=False) as mock:
            _site(mock, _home(anchors))
            result = await _crawl("job-malformed-href-classified")

        codes = [i.code for i in result.issues]
        assert "EXTERNAL_LINK_TIMEOUT" not in codes, (
            f"an unattempted request was reported as a timeout: {codes}")
        assert "BROKEN_LINK_404" not in codes, (
            "we received no status code, so no 404 may be invented")

    async def test_the_unchecked_link_is_visible_rather_than_silent(self):
        """LX3 — skipped must not mean dropped (P2: a partial failure that
        leaves no trace is indistinguishable from a clean result)."""
        anchors = f'<a href="{MALFORMED_HREF}">CSNSF Border Programs</a>'
        with respx.mock(assert_all_called=False) as mock:
            _site(mock, _home(anchors))
            result = await _crawl("job-malformed-href-visible")

        skipped = [i for i in result.issues if i.code == "EXTERNAL_LINK_SKIPPED"]
        assert len(skipped) == 1, (
            f"the unchecked link vanished from the report: "
            f"{[i.code for i in result.issues]}")
        extra = skipped[0].extra or {}
        assert extra.get("not_checked_reason") == "malformed_url"
        assert extra.get("status_code") is None, (
            "no HTTP status exists for a request that was never sent")
        assert "not a usable URL" in (skipped[0].description or "")

    async def test_the_malformed_href_survives_collapsing_with_other_skips(self):
        """The live site's actual shape, and the reason LX3 says "visible".

        On kcfamilysystems.org the malformed href is ONE of five unverified
        links on the page (Facebook, Twitter, LinkedIn and another are skipped
        as bot-blocking), so the engine's per-page collapse folds all five into
        a single EXTERNAL_LINK_SKIPPED finding and replaces the description with
        an aggregate ("N links from this page are affected ...").

        The collapse rebuilds `extra` from the FIRST member of the group, so a
        per-issue key like `not_checked_reason` survives only when the issue
        happens to be first. That is pre-existing behaviour in shared scoring
        code and is not changed here. What this test pins is the property that
        must hold regardless: the offending href is still carried in the
        finding's evidence, so a malformed link is never silently dropped (P2).
        """
        anchors = (
            f'<a href="{MALFORMED_HREF}">CSNSF Border Programs</a>'
            # A bot-blocking destination: skipped before any request, so this
            # page ends up with two unverified links and the group collapses.
            '<a href="https://www.linkedin.com/company/example">LinkedIn</a>'
        )
        with respx.mock(assert_all_called=False) as mock:
            _site(mock, _home(anchors))
            result = await _crawl("job-malformed-collapsed")

        skipped = [i for i in result.issues if i.code == "EXTERNAL_LINK_SKIPPED"]
        assert len(skipped) == 1, (
            f"expected one collapsed finding, got {[i.code for i in result.issues]}")

        targets = (skipped[0].extra or {}).get("affected_targets") or []
        assert any(BAD_HOST in t for t in targets), (
            f"the malformed href vanished when its finding was collapsed with "
            f"other skipped links; evidence carried: {targets}")

        # The urljoin artifact is bounded on the way out (317 raw characters).
        shown = [t for t in targets if BAD_HOST in t][0]
        assert len(shown) < 200, shown
        assert "\n" not in shown and "\t" not in shown

        assert "EXTERNAL_LINK_TIMEOUT" not in [i.code for i in result.issues]

    async def test_the_guard_is_not_specific_to_invalid_url(self):
        """LX2's point. A novel exception type from ONE link must not take the
        job down — otherwise the fix is a patch for this bug, not for its class.

        The malformed link is replaced by a target whose check raises
        `RuntimeError`, which no handler in the fetcher mentions.
        """
        anchors = (
            f'<a href="https://boom.test/one">Boom</a>'
            f'<a href="https://fine.test/two">Fine</a>'
        )

        checked: list[str] = []

        async def _record_check(url, client):
            checked.append(url)
            if "boom.test" in url:
                raise RuntimeError("unanticipated failure from a third party")
            # A definite answer for the well-formed link.
            return engine.FetchResult(url=url, final_url=url, status_code=200)

        with respx.mock(assert_all_called=False) as mock:
            _site(mock, _home(anchors))
            with patch.object(engine, "_check_external_link", _record_check):
                result = await _crawl("job-novel-exception")

        assert "https://fine.test/two" in checked, (
            f"the well-formed link was never checked: {checked}")
        assert result.pages_crawled == 1
        assert result.cancelled is False
