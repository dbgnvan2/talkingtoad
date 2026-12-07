"""Phase 9 item 9.2 — every exit path of `run_crawl` discloses what it measured.

Spec: docs/pending/2026-11-30_phase9-decomposition.md §4

`run_crawl` builds `CrawlResult` at more than one place, and each one passes a
different subset of the fields. The rest take the dataclass default. Sixteen of
the twenty-three fields are *disclosure* — "what we did and did not measure" —
rather than findings, and for those a default is not a blank. It is a confident
zero:

    images_seen_total = 0, images_collected = 0

reads "this site has no images", not "the image phase never ran". The field's
own docstring forbids exactly that (P9, rule 6: "every surface must say
'analysed N of M' rather than implying full coverage"), and the cancelled
construction site says so itself three lines above, for external links:

    Item 4.3: a cancelled crawl checked NO external links, so the honest pair
    is "checked 0 of N seen" -- not 0 of 0, which would read as a site with no
    outbound links.

Item 4.3 fixed that for external links at that site and left the image pair,
`analysis_coverage` and `scope_skipped` defaulting. Nothing failed, because no
test asserted the cancelled path's disclosure. This file is that test.

The field list is taken by reflection over the dataclass, not written out by
hand, so a field added later is covered the day it is added — the discipline
Phase 0.1 used for `_KNOWN_UNPERSISTED`, and for the same reason: an escape
hatch you have to write down is one you have to justify.
"""
from __future__ import annotations

import ast
import asyncio
import dataclasses
from pathlib import Path

import httpx
import pytest
import respx

from api.crawler import engine as engine_mod
from api.crawler.engine import CrawlResult, CrawlSettings, run_crawl

BASE = "https://example.com/"
ROBOTS = "https://example.com/robots.txt"
SITEMAP = "https://example.com/sitemap.xml"
TWO = "https://example.com/two"
THREE = "https://example.com/three"
FOUR = "https://example.com/four"

IMG_A = "https://example.com/a.jpg"
IMG_B = "https://example.com/b.jpg"

_HTML = (
    "<!DOCTYPE html><html lang='en'><head>"
    "<title>A Page Title Long Enough To Pass</title>"
    "<meta name='description' content='A description long enough to pass the "
    "metadata checks without tripping anything else.'>"
    "</head><body><h1>Heading</h1>"
    f"<img src='{IMG_A}' alt='A picture of one thing'>"
    f"<img src='{IMG_B}' alt='A picture of another thing'>"
    "<a href='/two'>two</a><a href='/three'>three</a>"
    "<a href='/four'>four</a>"
    "<p>" + ("word " * 300) + "</p></body></html>"
)

# Distinct image URLs the crawl can see on any page it reaches.
_IMAGES_ON_A_PAGE = {IMG_A, IMG_B}


# ---------------------------------------------------------------------------
# Which fields carry findings, and which carry disclosure.
#
# A payload field is the crawl's answer. A disclosure field is the crawl's
# account of its own coverage, and is the class this file guards: a payload
# field that is empty is visibly empty, while a disclosure field that is empty
# reads as a measurement of zero.
# ---------------------------------------------------------------------------

_PAYLOAD = {
    "job_id",
    "pages",
    "issues",
    "pages_crawled",
    "cancelled",
    "broken_link_sources",
    "images",
}

_DISCLOSURE = {
    "external_links_checked",
    "external_links_seen_total",
    "external_links_dropped",
    "robots_txt_found",
    "robots_txt_rules",
    "sitemap_found",
    "sitemap_url_found",
    "sitemap_url_count",
    "sitemap_coverage",
    "scope_skipped",
    "orphan_detection",
    "analysis_coverage",
    "images_seen_total",
    "images_collected",
    "images_measured",
    "images_measurable",
}


def _mock_site():
    respx.get(ROBOTS).mock(
        return_value=httpx.Response(200, text="User-agent: *\nAllow: /\n"))
    respx.get(SITEMAP).mock(return_value=httpx.Response(
        200, text=("<?xml version='1.0' encoding='UTF-8'?>"
                   "<urlset xmlns='http://www.sitemaps.org/schemas/sitemap/0.9'>"
                   f"<url><loc>{BASE}</loc></url>"
                   f"<url><loc>{TWO}</loc></url>"
                   f"<url><loc>{THREE}</loc></url>"
                   "</urlset>"),
        headers={"content-type": "application/xml"}))
    respx.get(url__regex=r"https://example\.com/.*").mock(
        return_value=httpx.Response(
            200, text=_HTML, headers={"content-type": "text/html"}))


def _distinct_images_seen(result) -> set[str]:
    """The image URLs the crawl demonstrably saw, read off its own pages."""
    return {u for page in result.pages
            for u in (getattr(page, "image_urls", None) or [])}


async def _crawl_normally() -> CrawlResult:
    with respx.mock:
        _mock_site()
        return await run_crawl("job-normal", BASE, CrawlSettings(crawl_delay_ms=0))


async def _crawl_cancelled_after_a_page(*, scope_urls=None) -> CrawlResult:
    """Cancel once a DISCOVERED page is being fetched.

    By then the homepage is parsed and appended and its images are registered,
    so the cancelled result has real coverage numbers available to report.
    Cancelling on the first fetch of any kind lands in the preflight phase
    instead, before a single page exists, which is the case the one existing
    cancellation test already covers and the case that cannot catch this.
    """
    cancel = asyncio.Event()
    with respx.mock:
        _mock_site()
        import unittest.mock as mock

        from api.crawler import engine as eng

        real_fetch = eng.fetch_page

        async def fetch_then_cancel(url, client, **kwargs):
            result = await real_fetch(url, client, **kwargs)
            if url.rstrip("/").endswith("/two"):
                cancel.set()
            return result

        with mock.patch("api.crawler.engine.fetch_page",
                        side_effect=fetch_then_cancel):
            return await run_crawl(
                "job-cancelled", BASE,
                CrawlSettings(crawl_delay_ms=0, scope_urls=scope_urls),
                cancel_event=cancel)


class TestTheFieldListIsNotHandWritten:
    def test_every_field_is_classified_as_payload_or_disclosure(self):
        actual = {f.name for f in dataclasses.fields(CrawlResult)}
        classified = _PAYLOAD | _DISCLOSURE
        assert actual == classified, (
            "a CrawlResult field is not classified in this file. A new field "
            "is covered the day it is added, or not at all: decide whether it "
            "is a finding or a disclosure and add it to _PAYLOAD or "
            f"_DISCLOSURE. Unclassified: {sorted(actual - classified)}; "
            f"no longer on the model: {sorted(classified - actual)}")

    def test_the_two_classes_do_not_overlap(self):
        assert not (_PAYLOAD & _DISCLOSURE)


class TestTheHarnessReallyReachesEachPath:
    """Every assertion below is worthless if the path was not taken."""

    @pytest.mark.asyncio
    async def test_the_normal_path_crawls_pages_and_is_not_cancelled(self):
        result = await _crawl_normally()
        assert result.cancelled is False
        assert result.pages_crawled > 0

    @pytest.mark.asyncio
    async def test_the_cancelled_path_stops_after_seeing_a_page(self):
        result = await _crawl_cancelled_after_a_page()
        assert result.cancelled is True
        assert result.pages_crawled > 0, (
            "cancelled before any page: this harness cannot see the defect")
        assert _distinct_images_seen(result), (
            "the fixture pages carry no images, so the image disclosure "
            "assertions below would pass on an empty set")

    @pytest.mark.asyncio
    async def test_the_early_abort_path_returns_without_crawling(self):
        result = await run_crawl("job-abort", "not a url at all")
        assert result.pages_crawled == 0
        assert result.pages == []


class TestACancelledCrawlSaysHowMuchItSaw:
    """The live defect. A cancelled crawl is shown on the dashboard: the router
    persists these numbers onto the job and sets status "cancelled"."""

    @pytest.mark.asyncio
    async def test_it_reports_the_images_it_saw_not_zero(self):
        result = await _crawl_cancelled_after_a_page()
        seen = _distinct_images_seen(result)
        assert result.images_seen_total == len(seen), (
            f"{len(seen)} distinct image URLs were seen, the result says "
            f"images_seen_total={result.images_seen_total}. Zero of zero reads "
            f"as a site with no images (P9, rule 6)")

    @pytest.mark.asyncio
    async def test_collected_none_of_several_is_not_none_of_none(self):
        result = await _crawl_cancelled_after_a_page()
        assert result.images_collected == 0, (
            "the image phase never ran on a cancelled crawl")
        assert result.images_seen_total > result.images_collected, (
            "the honest pair is 'collected 0 of N seen'; equal numbers claim "
            "full coverage of what was seen")

    @pytest.mark.asyncio
    async def test_it_says_which_analyses_it_was_running(self):
        result = await _crawl_cancelled_after_a_page()
        assert result.analysis_coverage, (
            "analysis_coverage is empty, so no surface can say which checks "
            "were switched on. It is derived from settings alone and is known "
            "at the moment of cancellation (C1)")

    @pytest.mark.asyncio
    async def test_it_reports_the_pages_scope_excluded(self):
        # /four is in scope and still queued when the cancel fires on /two, so
        # the loop cannot drain into the normal exit. Without it this test
        # passes on a crawl that completed, which asserts nothing.
        result = await _crawl_cancelled_after_a_page(
            scope_urls={BASE, TWO, FOUR})
        assert result.cancelled is True, (
            "the queue drained and the normal path ran: this asserts nothing")
        assert result.scope_skipped > 0, (
            "a link to /three was discovered and excluded by scope before "
            "cancellation, and the result reports scope_skipped=0 — which the "
            "field's docstring defines as 'no scoping active'")

    @pytest.mark.asyncio
    async def test_it_does_not_claim_an_orphan_check_it_never_ran(self):
        """The field that already does this right, as the control."""
        result = await _crawl_cancelled_after_a_page()
        assert result.orphan_detection["status"] == "skipped_cancelled"


class TestACancelledCrawlReportsTheSitemapItHadReached:
    """`sitemap_coverage` is computed from the pages fetched so far, not from a
    flat zero and not from a "declared N, crawled 0" that is equally untrue of
    a crawl which had already reached some of them."""

    @pytest.mark.asyncio
    async def test_it_says_how_many_declared_urls_it_reached(self):
        result = await _crawl_cancelled_after_a_page(
            scope_urls={BASE, TWO, FOUR})
        assert result.cancelled is True
        coverage = result.sitemap_coverage
        assert coverage["declared"] == 3, (
            "the fixture sitemap declares three URLs; a cancelled crawl still "
            "knows what the sitemap said")
        assert coverage["crawled"] == 2, (
            f"the crawl fetched / and /two before stopping, so it reached two "
            f"of the three declared URLs; it reports {coverage['crawled']}")
        assert coverage["not_crawled"] == 1

    @pytest.mark.asyncio
    async def test_it_does_not_claim_it_reached_none_of_them(self):
        result = await _crawl_cancelled_after_a_page(
            scope_urls={BASE, TWO, FOUR})
        assert result.sitemap_coverage["crawled"] > 0, (
            "'declared 3, crawled 0' is as untrue as 'declared 0': the crawl "
            "had fetched two of the declared URLs when it stopped")


class TestACrawlThatNeverStartedSaysSo:
    """The early-abort exit. Not reachable through the API -- the router
    returns 422 on an unusable URL first -- so the one caller who reaches it
    has no router in front of it to notice what the result claims."""

    @pytest.mark.asyncio
    async def test_it_reports_the_analyses_that_were_configured(self):
        result = await run_crawl("job-abort", "not a url at all")
        assert result.analysis_coverage, (
            "left at the dataclass default, so nothing can say what this job "
            "was set up to check")

    @pytest.mark.asyncio
    async def test_it_does_not_claim_a_completed_orphan_check(self):
        result = await run_crawl("job-abort", "not a url at all")
        assert result.orphan_detection["status"] != "complete"

    @pytest.mark.asyncio
    async def test_it_claims_no_coverage_of_anything(self):
        result = await run_crawl("job-abort", "not a url at all")
        for name in ("images_seen_total", "images_collected",
                     "external_links_seen_total", "external_links_checked",
                     "sitemap_url_count", "scope_skipped"):
            assert getattr(result, name) == 0, name


class TestNoDisclosureFieldIsLeftAtItsDefault:
    """The general rule, so the next field added cannot repeat this.

    A disclosure field whose value is identical to the dataclass default on a
    path where the crawl *did* measure something is the defect: it cannot be
    told apart from "not measured".
    """

    @staticmethod
    def _defaults() -> dict:
        out = {}
        for f in dataclasses.fields(CrawlResult):
            if f.default is not dataclasses.MISSING:
                out[f.name] = f.default
            elif f.default_factory is not dataclasses.MISSING:  # type: ignore[misc]
                out[f.name] = f.default_factory()  # type: ignore[misc]
        return out

    @pytest.mark.asyncio
    async def test_the_cancelled_path_measured_these_and_must_report_them(self):
        result = await _crawl_cancelled_after_a_page(
            scope_urls={BASE, TWO, FOUR})
        assert result.cancelled is True
        defaults = self._defaults()
        # Fields a cancelled crawl genuinely knows, because the phase that
        # produces each one runs before the cancellation check.
        known = [
            "images_seen_total",   # image_targets_seen, filled in the page loop
            "analysis_coverage",   # derived from settings alone
            "scope_skipped",       # scope_skipped_urls, filled in the page loop
            # §4.52 widened both to `bool | None` and made None the default,
            # so "not at the default" now means "not None". `_mock_site` serves
            # robots.txt and sitemap.xml as 200, so the preflight establishes
            # both as True and this still holds -- for a stricter reason than
            # before, when any value including a flattened False counted.
            "robots_txt_found",    # the preflight ran and reached both
            "sitemap_found",       # the preflight ran and reached both
        ]
        left_at_default = [
            name for name in known
            if getattr(result, name) == defaults.get(name)
        ]
        # robots/sitemap are reported today; the other three are the defect.
        assert not left_at_default, (
            "these disclosure fields were measurable at the moment of "
            f"cancellation and were left at the dataclass default: "
            f"{left_at_default}")


class TestEveryConstructionSiteIsGuarded:
    """Every `CrawlResult(...)` in `api/` must take its fields from `_complete`.

    Added 2026-11-30 after the second Phase 9 QA gate, which found the first
    completeness fix inside `_finish` while `_nothing_measured` built a result
    without it. The guard now lives in one module-level `_complete()` and both
    sites route through it (`LEARNINGS.md` P13).

    Written as an AST walk, not a text grep. The first version of this test
    kept source lines containing `"CrawlResult("` and required `"_complete("`
    on the same line, and the third gate broke it three ways:

    * a comment mentioning `_complete()` satisfied it, leaving the call
      unguarded;
    * `_FACTORY = CrawlResult` then `_FACTORY(**fields)` contained no
      `"CrawlResult("` text at all, so the site was invisible;
    * a correctly guarded call split over two lines FAILED it, pushing authors
      toward one-line calls to satisfy a grep.

    The AST sees calls, not characters, so none of those apply. The alias case
    cannot be seen in the call itself, so it is closed separately by refusing
    any assignment that binds the `CrawlResult` class to another name.

    Scope is every module under `api/`, not just `engine.py`: a result built in
    a router or a service would default its disclosure fields just as quietly,
    and today's two sites both being in `engine.py` is a fact about today.
    `tests/` is deliberately excluded -- `tests/test_crawl_engine.py` builds a
    bare all-defaults `CrawlResult` on purpose, to assert no surface renders a
    default as a measurement.
    """

    API_ROOT = Path(__file__).resolve().parent.parent / "api"

    @classmethod
    def _modules(cls) -> list[Path]:
        return sorted(cls.API_ROOT.rglob("*.py"))

    @staticmethod
    def _is_crawl_result(func: ast.expr) -> bool:
        """`CrawlResult(...)` or `something.CrawlResult(...)`."""
        if isinstance(func, ast.Name):
            return func.id == "CrawlResult"
        if isinstance(func, ast.Attribute):
            return func.attr == "CrawlResult"
        return False

    @staticmethod
    def _guarded(call: ast.Call) -> bool:
        """True when the fields come through a `_complete(...)` call.

        The shape is `CrawlResult(**_complete(...))`: `_complete` is the value
        of the double-star keyword, so it is a child of the call, not a parent.
        """
        for kw in call.keywords:
            if kw.arg is None and isinstance(kw.value, ast.Call):
                f = kw.value.func
                name = f.id if isinstance(f, ast.Name) else getattr(f, "attr", "")
                if name == "_complete":
                    return True
        return False

    @classmethod
    def _calls(cls) -> list[tuple[Path, ast.Call]]:
        found = []
        for mod in cls._modules():
            try:
                tree = ast.parse(mod.read_text())
            except SyntaxError:  # pragma: no cover - would fail the suite anyway
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and cls._is_crawl_result(node.func):
                    found.append((mod, node))
        return found

    def test_the_walk_finds_the_known_sites(self):
        """Anti-vacuity: a walk that finds nothing would pass every check."""
        calls = self._calls()
        assert len(calls) >= 2, (
            f"expected at least the two known CrawlResult construction sites, "
            f"found {len(calls)}. If the constructor was renamed, rename it in "
            f"_is_crawl_result too -- otherwise this test now guards nothing."
        )

    def test_every_site_routes_through_the_completeness_guard(self):
        unguarded = [
            f"{mod.relative_to(self.API_ROOT.parent)}:{call.lineno}"
            for mod, call in self._calls()
            if not self._guarded(call)
        ]
        assert not unguarded, (
            "a CrawlResult is built without the completeness guard at:\n  "
            + "\n  ".join(unguarded)
            + "\n\nEvery construction site must pass its fields through "
            "_complete(), or a field added to CrawlResult later will reach the "
            "dashboard at its dataclass default -- which for a disclosure "
            "count is a measurement of zero, not a blank. "
            "See docs/functional-specification.md Section 4.43."
        )

    # Every syntax that can bind the class to a second name. A plain
    # `from ... import CrawlResult` is NOT one of them -- that is how any
    # module other than engine.py legitimately reaches the class, and the
    # walk above recognises calls through it. Only the renaming form is.
    _ALIAS_SHAPES = ("assignment", "annotated assignment", "walrus", "import-as")

    @classmethod
    def _aliases(cls) -> list[str]:
        """Each place `CrawlResult` acquires a second name, with the shape.

        The first version of this test checked `ast.Assign` only, so three
        other spellings bound the class and still passed:

            from api.crawler.engine import CrawlResult as _CR
            _X: type = CrawlResult
            keep = (_W := CrawlResult)

        Each of those gives a name the call walk does not recognise, which is
        the whole evasion this test exists to refuse. Found by the third
        Phase 9 QA gate (R1).
        """
        found = []
        for mod in cls._modules():
            try:
                tree = ast.parse(mod.read_text())
            except SyntaxError:  # pragma: no cover
                continue
            where = mod.relative_to(cls.API_ROOT.parent)
            for node in ast.walk(tree):
                shape = names = None
                if isinstance(node, ast.Assign) and cls._is_crawl_result(node.value):
                    shape = "assignment"
                    names = [t.id for t in node.targets if isinstance(t, ast.Name)]
                elif (
                    isinstance(node, ast.AnnAssign)
                    and node.value is not None
                    and cls._is_crawl_result(node.value)
                ):
                    shape = "annotated assignment"
                    names = [node.target.id] if isinstance(node.target, ast.Name) else []
                elif isinstance(node, ast.NamedExpr) and cls._is_crawl_result(node.value):
                    shape = "walrus"
                    names = [node.target.id]
                elif isinstance(node, ast.ImportFrom):
                    renamed = [
                        a.asname
                        for a in node.names
                        if a.name == "CrawlResult" and a.asname
                    ]
                    if renamed:
                        shape, names = "import-as", renamed
                if shape:
                    found.append(f"{where}:{node.lineno} {shape} -> {names}")
        return found

    def test_the_class_is_not_aliased_to_another_name(self):
        """`_F = CrawlResult` then `_F(**fields)` would evade the walk above."""
        aliases = self._aliases()
        assert not aliases, (
            "CrawlResult is bound to another name, which lets a construction "
            f"site evade the guard check:\n  " + "\n  ".join(aliases)
        )

    @pytest.mark.parametrize(
        "source",
        [
            "from api.crawler.engine import CrawlResult as _CR",
            "_X: type = CrawlResult",
            "keep = (_W := CrawlResult)",
            "_F = CrawlResult",
        ],
        ids=["import-as", "annotated", "walrus", "assignment"],
    )
    def test_the_alias_walk_sees_each_binding_shape(self, source, tmp_path):
        """Adversarial: the walk must flag all four, not just `_F = ...`.

        Without this, `_aliases` could be narrowed back to `ast.Assign` and
        the suite would stay green, because no module under `api/` aliases the
        class today -- the real repo cannot distinguish a working walk from a
        walk that looks at one node type.
        """
        mod = tmp_path / "aliased.py"
        mod.write_text(source + "\n")

        class Probe(self.__class__):
            API_ROOT = tmp_path

        assert len(Probe._aliases()) == 1, (
            f"the alias walk did not flag {source!r}; a module could bind the "
            f"class this way and build an unguarded CrawlResult through it"
        )

    def test_the_guard_rejects_a_missing_field(self):
        """Called directly, the guard must refuse an incomplete dict."""
        short = {k: v for k, v in self._complete_dict().items() if k != "pages"}
        with pytest.raises(AssertionError) as exc:
            engine_mod._complete(short)
        assert "pages" in str(exc.value)

    def test_the_guard_rejects_an_unknown_field(self):
        with pytest.raises(AssertionError):
            engine_mod._complete({**self._complete_dict(), "not_a_field": 1})

    def test_the_guard_passes_a_complete_dict(self):
        """Otherwise the two tests above would pass on any exception at all."""
        d = self._complete_dict()
        assert engine_mod._complete(d) == d

    @staticmethod
    def _complete_dict() -> dict:
        """Key set only -- `_complete` inspects names, never values."""
        return {f.name: None for f in dataclasses.fields(CrawlResult)}
