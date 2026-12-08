"""Item 4.1 — one slow image host must not erase every other image's size.

Spec:  the Phase 8 confirmed-leads spec (folded 2026-11-30) §6.1
       docs/functional-specification.md §4.37

The HEAD metadata pass was one ``asyncio.wait_for`` around one unbounded
``asyncio.gather``. On expiry asyncio cancels every child, so a single slow host
emptied the cache for every image in the job — and an empty cache is
indistinguishable from a site whose images are all small:

    all hosts fast   file_size x3 = 3145728   IMG_OVERSIZED 3
    one slow host    file_size x3 = None      IMG_OVERSIZED 0

Three genuinely oversized images disappeared because of a fourth, unrelated
one. The emptied cache also defeats the dimension pass below it, which budgets
its downloads by reading these sizes.

The dimension pass ~60 lines further down already did this correctly, and its
own comment names the anti-pattern as removed *there* — one rule with two
implementations and only one of them fixed (P13). This pass now matches it:
bounded concurrency, a wall-clock budget, every finished result KEPT, and the
shortfall counted and logged rather than inferred from an empty cache.
"""
from __future__ import annotations

import asyncio

import httpx
import pytest
import respx

import api.crawler.engine as _engine

from api.crawler.engine import CrawlSettings, run_crawl

BASE = "https://example.com/"
ROBOTS = BASE + "robots.txt"
SITEMAP = BASE + "sitemap.xml"
HTTP_ROOT = "http://example.com/"
WWW_ROOT = "https://www.example.com/"
LLMS = BASE + "llms.txt"
AI_TXT = BASE + "ai.txt"

FAST = [f"https://cdn.example.com/big{n}.jpg" for n in range(3)]
SLOW = "https://slow.example.net/unrelated.jpg"

# A genuinely oversized JPEG, not a small body wearing a big content-length.
# The dimension pass downloads every image at or above the limit and records the
# bytes it actually read, so a lying fixture reports its real 67 bytes and the
# first draft of this file failed with [67, 67, 67] — correct behaviour, wrong
# test (and the same lesson as the oversized-PDF fixtures in
# tests/test_non_html_asset_checks.py).
_LIMIT_KB = 100


def _real_jpeg(target_bytes: int) -> bytes:
    from io import BytesIO

    from PIL import Image

    buf = BytesIO()
    Image.new("RGB", (900, 900), (120, 60, 30)).save(buf, format="JPEG", quality=95)
    body = buf.getvalue()
    # Pillow ignores bytes after the EOI marker, so padding keeps the image
    # readable while putting it over the limit.
    return body + b"\x00" * max(0, target_bytes - len(body))


_IMG_BYTES = _real_jpeg(150 * 1024)
_IMG_SIZE = len(_IMG_BYTES)

_HTML = (
    "<!DOCTYPE html><html lang='en'><head>"
    "<title>A Perfectly Reasonable Page Title Here</title>"
    "<meta name='description' content='A description long enough to satisfy "
    "the metadata checks without any trouble at all.'>"
    "<link rel='canonical' href='https://example.com/'>"
    "</head><body><h1>Home</h1>"
    + "".join(f"<img src='{u}' alt='A big photograph of something' "
              f"width='800'>" for u in FAST)
    + f"<img src='{SLOW}' alt='Another photograph entirely' width='800'>"
    + "<p>Body text.</p></body></html>"
)


@pytest.fixture(autouse=True)
def _no_backoff(monkeypatch):
    monkeypatch.setattr("api.crawler.fetcher._RETRY_BACKOFF_S", 0)


#: The image-HEAD wall-clock budget every test in this file runs on.
#:
#: Measured rather than chosen, and every figure below is declared in
#: `docs/measurements/4.53-image-head-budget.yml` (see spec §4.54), which is
#: why each carries a key. Instrumenting the `asyncio.wait` in the HEAD pass
#: across a full suite run recorded every completing pass between 3.5 ms
#: [M:image-head/fastest-pass-ms] and 33 ms [M:image-head/slowest-pass-ms], the
#: 33 ms being the 150-image case. The old value, 0.1 s, left a
#: 3x margin over that, so an event-loop stall of about 70 ms was enough to
#: cancel requests that eight [M:image-head/dependent-tests] tests in this file
#: depend on finishing; a measured 120 ms stall on the pre-change file reddened
#: seven [M:image-head/reddened-at-120ms] of them (the eighth,
#: `test_the_small_fourth_image_is_not_flagged`, reads a size from the one HEAD
#: that stall does not delay). That is what the flake was: recorded in
#: TODO.md on 2026-11-30 at one failure in four full-suite runs, and three in ten
#: during the §4.52 batch.
#:
#: 2.0 s [M:image-head/budget-s] is 60x the slowest measured pass and a fifth
#: of the production default (`TT_IMAGE_HEAD_BUDGET_S`, 10 s
#: [M:image-head/production-default-s]), so a pass that genuinely stops completing
#: still fails these tests rather than finishing late.
#:
#: Not larger, because the four cases that assert a partial result each wait the
#: budget out: raising it is paid four times over on every run of this file.
_HEAD_BUDGET_S = 2.0

#: How long the unanswering host sleeps. Must stay well clear of the budget, or
#: the cases asserting a partial result have nothing left to cancel.
_HANG_S = 30

#: The shipped budget this one must stay under, READ from the engine rather than
#: copied: `docs/thresholds.md` owns that number (10 s
#: [M:image-head/production-default-s], `TT_IMAGE_HEAD_BUDGET_S`)
#: and this file must not hold a second copy of it. Captured at import, before
#: the autouse fixture below patches the attribute.
_PRODUCTION_DEFAULT_S = _engine._IMAGE_HEAD_BUDGET_S


@pytest.fixture(autouse=True)
def _head_budget(monkeypatch):
    """One budget for the whole module.

    An earlier version of this fix gave only the two observed-failing tests a
    larger budget and left the module default at 0.1 s. The gate on §4.53
    showed why that was wrong: eight [M:image-head/dependent-tests] tests here
    depend on the mocked HEADs finishing, not two, and with all eight moved
    there is nothing left that needs
    the small value -- the expiry cases expire on `_HANG_S` exceeding the
    budget, not on the budget being tiny.
    """
    monkeypatch.setattr("api.crawler.engine._IMAGE_HEAD_BUDGET_S", _HEAD_BUDGET_S)


@pytest.fixture(autouse=True)
def _no_dimension_pass(monkeypatch):
    """Take the dimension pass's count cap to zero, so the HEAD cache is the
    only thing that knows an image's size.

    This is the fix's real reach, and finding it took a mutation run. The first
    draft of this file let the dimension pass run, and it DOWNLOADS every
    candidate and records the bytes it read — so the sizes were populated
    whether or not the HEAD cache survived, and nine of ten tests passed with
    the all-or-nothing shape restored. They were measuring the dimension pass.

    On a real photo-heavy site most images fall past this cap
    (TT_IMAGE_DIMENSION_MAX_COUNT, 150) or past the byte budget, and for every
    one of those the HEAD cache is the only source of a size. That is where an
    emptied cache turns a 3 MB image into no size at all, and no IMG_OVERSIZED.
    """
    monkeypatch.setattr("api.crawler.engine._IMAGE_DIMENSION_MAX_COUNT", 0)


def _site(mock: respx.MockRouter) -> None:
    """Every URL the crawl touches, answered.

    respx raises ``AllMockedAssertionError`` for an unmocked host, and that
    subclasses AssertionError — so it is swallowed by the bare ``except
    Exception`` in the HEAD helper, and an unregistered image reads as "no
    metadata" exactly as a broken pass would. Registering everything is what
    makes the measurements below mean anything.
    """
    mock.get(ROBOTS).mock(return_value=httpx.Response(
        200, text="User-agent: *\nDisallow:\n"))
    mock.get(SITEMAP).mock(return_value=httpx.Response(404))
    mock.get(BASE).mock(return_value=httpx.Response(
        200, text=_HTML, headers={"content-type": "text/html"}))
    mock.get(HTTP_ROOT).mock(return_value=httpx.Response(301, headers={"location": BASE}))
    mock.get(WWW_ROOT).mock(return_value=httpx.Response(301, headers={"location": BASE}))
    mock.get(LLMS).mock(return_value=httpx.Response(404))
    mock.get(AI_TXT).mock(return_value=httpx.Response(404))
    # Three genuinely oversized images on a well-behaved host.
    for url in FAST:
        mock.head(url).mock(return_value=httpx.Response(
            200, headers={"content-length": str(_IMG_SIZE),
                          "content-type": "image/jpeg"}))
        mock.get(url).mock(return_value=httpx.Response(
            200, content=_IMG_BYTES, headers={"content-type": "image/jpeg"}))


def _settings() -> CrawlSettings:
    return CrawlSettings(crawl_delay_ms=0, max_pages=2,
                         img_size_limit_kb=_LIMIT_KB)


async def _crawl(job_id: str, slow_outcome) -> object:
    """Crawl the site with the fourth image's HEAD behaving as given.

    `slow_outcome` is an httpx.Response, an Exception to raise, or the string
    "hang" for a host that never answers inside the budget.
    """
    with respx.mock(assert_all_called=False) as mock:
        _site(mock)
        route = mock.head(SLOW)
        if slow_outcome == "hang":
            async def never(_request):
                await asyncio.sleep(_HANG_S)
                return httpx.Response(200)
            route.mock(side_effect=never)
        elif isinstance(slow_outcome, BaseException):
            route.mock(side_effect=slow_outcome)
        else:
            route.mock(return_value=slow_outcome)
        mock.get(SLOW).mock(return_value=httpx.Response(
            200, content=_real_jpeg(0), headers={"content-type": "image/jpeg"}))
        return await run_crawl(job_id, BASE, _settings())


def _sizes(result) -> list[int | None]:
    by_url = {i.url: i for i in result.images}
    return [by_url[u].file_size_bytes if u in by_url else "MISSING" for u in FAST]


def _oversized(result) -> int:
    return sum(1 for i in result.issues if i.code == "IMG_OVERSIZED")


# ---------------------------------------------------------------------------
# The control. Every assertion below is a comparison against this run, so if
# this one is wrong none of them mean anything.
# ---------------------------------------------------------------------------


class TestTheHealthyRun:
    async def test_three_oversized_images_are_measured_and_flagged(self):
        result = await _crawl("job-control", httpx.Response(
            200, headers={"content-length": "40000", "content-type": "image/jpeg"}))
        assert _sizes(result) == [_IMG_SIZE] * 3
        assert _oversized(result) == 3

    async def test_the_small_fourth_image_is_not_flagged(self):
        """Adversarial: a genuinely small image must still pass.

        Its size comes from its HEAD, which answered; the dimension pass is
        capped off in this module."""
        result = await _crawl("job-control-2", httpx.Response(
            200, headers={"content-length": "40000", "content-type": "image/jpeg"}))
        small = next((i for i in result.images if i.url == SLOW), None)
        assert small is not None
        assert small.file_size_bytes == 40000
        assert not any(i.code == "IMG_OVERSIZED"
                       and (i.extra or {}).get("image_url") == SLOW
                       for i in result.issues)


# ---------------------------------------------------------------------------
# The defect.
# ---------------------------------------------------------------------------


class TestTheHeadCacheIsTheOnlySizeHere:
    async def test_the_dimension_pass_measured_nothing(self):
        """Guards the guard. If the cap stopped being honoured, the dimension
        pass would supply the sizes and every test in the class below would
        pass without the HEAD cache contributing anything."""
        result = await _crawl("job-guard", httpx.Response(
            200, headers={"content-length": "40000", "content-type": "image/jpeg"}))
        assert all(i.width is None for i in result.images), (
            "the dimension pass ran despite the count cap — these tests are "
            "no longer measuring the HEAD pass"
        )


class TestOneSlowHostCostsOnlyItsOwnImage:
    async def test_a_hanging_host_leaves_the_other_sizes_intact(self):
        """The acceptance criterion's first line. Before the fix this returned
        [None, None, None]."""
        result = await _crawl("job-hang", "hang")
        assert _sizes(result) == [_IMG_SIZE] * 3

    async def test_a_hanging_host_does_not_hide_three_oversized_images(self):
        result = await _crawl("job-hang-2", "hang")
        assert _oversized(result) == 3

    async def test_an_erroring_host_leaves_the_other_sizes_intact(self):
        result = await _crawl("job-error", httpx.ConnectError("refused"))
        assert _sizes(result) == [_IMG_SIZE] * 3
        assert _oversized(result) == 3

    async def test_a_404_on_one_image_leaves_the_others_intact(self):
        result = await _crawl("job-404", httpx.Response(404))
        assert _sizes(result) == [_IMG_SIZE] * 3

    async def test_the_slow_images_own_size_is_never_a_fabricated_zero(self):
        """The HEAD for this image never answered, so nothing knows its size.
        None is the honest answer; a 0 would be a default masquerading as a
        measurement (P12) and would read on the dashboard as "0 KB"."""
        result = await _crawl("job-hang-3", "hang")
        slow = next((i for i in result.images if i.url == SLOW), None)
        assert slow is not None
        assert slow.file_size_bytes is None, (
            "a size appeared for an image whose HEAD never answered"
        )


class TestTheShortfallIsRecorded:
    async def test_the_pass_reports_what_it_attempted_and_answered(self, caplog):
        import logging
        with caplog.at_level(logging.INFO, logger="api.crawler.engine"):
            await _crawl("job-log", "hang")
        records = [r for r in caplog.records if r.message == "image_head_metadata"]
        assert records, "the HEAD pass logged nothing about its own coverage"
        record = records[-1]
        assert record.attempted == 4
        assert record.answered == 3
        assert record.sized == 3
        assert record.timed_out + record.errored >= 1

    async def test_a_healthy_pass_reports_a_full_house(self, caplog):
        import logging
        with caplog.at_level(logging.INFO, logger="api.crawler.engine"):
            await _crawl("job-log-2", httpx.Response(
                200, headers={"content-length": "40000",
                              "content-type": "image/jpeg"}))
        record = [r for r in caplog.records
                  if r.message == "image_head_metadata"][-1]
        assert record.attempted == record.answered == 4
        assert record.timed_out == 0 and record.errored == 0


class TestTheBudgetIsNeitherRacedNorInert:
    """Adversarial: the budget has to satisfy three relations at once, and a
    green run of the rest of this file checks none of them.

    Three of the four assertions below are bounds on the number -- a floor, a
    ceiling, and the margin against `_HANG_S` -- each one a relation the
    constant can fail. The fourth is NOT a bound and is not described as one:
    `engine._IMAGE_HEAD_BUDGET_S == _HEAD_BUDGET_S` stays true whatever
    `_HEAD_BUDGET_S` becomes, because the fixture sets the one from the other.
    It is here for the single failure the bounds cannot see -- the fixture no
    longer reaching the engine -- and it is the only assertion that catches
    that. The first draft of this guard had that comparison and nothing else,
    and a mutation raising the constant left the file green and merely slow.
    """

    def test_the_fixture_applies_the_module_budget(self):
        """A wiring pin, not a bound: it fails when the fixture stops being
        applied, and cannot fail from a change to the budget itself."""
        assert _engine._IMAGE_HEAD_BUDGET_S == _HEAD_BUDGET_S

    def test_the_budget_is_far_above_the_work_it_times(self):
        """The slowest HEAD pass measured across a full suite run was 33 ms
        [M:image-head/slowest-pass-ms]. Below about 1 s the margin stops
        absorbing an event-loop stall, and the eight
        [M:image-head/dependent-tests] tests that need the mocked HEADs to
        finish go back to failing intermittently in full-suite runs while
        passing in isolation -- seven [M:image-head/reddened-at-120ms] of them
        under the 120 ms stall measured on the pre-change file."""
        assert _HEAD_BUDGET_S >= 1.0

    def test_the_budget_still_expires_before_the_slow_host_answers(self):
        """Raise the budget far enough and the four partial-result cases stop
        testing cancellation: the host answers first and there is nothing to
        cancel. Measured at the other extreme -- with the budget raised to the
        production default this file takes 42.8 s
        [M:image-head/runtime-at-production-s], each of those four cases waiting
        the budget out; §4.53 states that against the file's normal runtime.
        This assertion and the one below it are what makes that a red run
        rather than merely a slow one."""
        assert _HANG_S > _HEAD_BUDGET_S * 5

    def test_the_budget_stays_below_the_production_default(self):
        """Or a HEAD pass that has genuinely stopped completing still has time
        to finish, and the healthy-run cases stop detecting it."""
        assert _HEAD_BUDGET_S < _PRODUCTION_DEFAULT_S


class TestTheBoundsAreConfigurable:
    def test_the_budget_and_concurrency_are_not_magic_constants(self):
        """The budget was a bare 10.0 inline. Promoted (P4) so a slow site can
        be given more time without a code change, and so the numbers appear in
        docs/thresholds.md where the rest of them live."""
        import api.crawler.engine as engine
        assert isinstance(engine._IMAGE_HEAD_BUDGET_S, float)
        assert isinstance(engine._IMAGE_HEAD_CONCURRENCY, int)
        assert engine._IMAGE_HEAD_CONCURRENCY >= 1
        src = __import__("inspect").getsource(engine)
        assert 'os.getenv("TT_IMAGE_HEAD_BUDGET_S"' in src
        assert 'os.getenv("TT_IMAGE_HEAD_CONCURRENCY"' in src
