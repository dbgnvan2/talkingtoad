"""Phase 8 item 5.2 — a finding's score comes from the catalogue, not the caller.

Spec: §4.28 of docs/functional-specification.md

`SITEMAP_MISSING` was hand-built as `Issue(code=..., category=..., severity=...,
description=..., page_url=None)` instead of `make_issue("SITEMAP_MISSING", url)`.
Every scored field therefore took the dataclass default:

    field              hand-built    registry
    impact             0             2
    effort             0             2
    priority_rank      0             8
    human_description  ""            "No Sitemap"
    page_url           None          the homepage

Two consequences, both of which hide the finding rather than mis-score it:

  * the site-health query is `... FROM issues WHERE job_id = ? AND page_url IS
    NOT NULL`, and `page_url` was None — so a missing sitemap never moved the
    score by any amount;
  * `info_tier` is derived from the STORED impact by design, and `info_tier(0)`
    is "low" where `info_tier(2)` is "medium" — so the row was filtered out at
    `info_detail="notable"` purely because of how it was constructed.

The four sibling site-root checks a few lines above it in `engine.py` —
HTTPS_REDIRECT_MISSING, WWW_CANONICALIZATION, LLMS_TXT_MISSING, AI_TXT_MISSING —
all call `make_issue()` with the homepage URL. The correct contract was next
door and this one call site never adopted it (P13).

The class guard matters more than the single fix. A hand-built `Issue` is not a
syntax error and not a test failure: it produces a finding that looks complete
and scores zero. The static walk below is what stops the next one, and it has
its own test so that narrowing the walk fails loudly instead of reporting a
clean class — the lesson from the SSRF class guard, which as first written
matched async clients only and walked straight past the one sync construction.
"""

from __future__ import annotations

import ast
import pathlib

import httpx
import pytest
import respx

from api.crawler.checkers.registry import _ISSUE_SCORING, info_tier, make_issue
from api.crawler.engine import CrawlSettings, run_crawl

API_ROOT = pathlib.Path(__file__).resolve().parent.parent / "api"

# Files allowed to construct the registry Issue directly, each with the reason.
_DIRECT_CONSTRUCTION_ALLOWED = {
    # The catalogue itself: make_issue() is defined here and builds the Issue.
    "crawler/checkers/registry.py": "defines make_issue(); this IS the factory",
}

# The modules that export the registry dataclass. A file that imports `Issue`
# from either of these and then calls `Issue(...)` is hand-building a FINDING.
_REGISTRY_ISSUE_MODULES = {
    "api.crawler.checkers.registry",
    "api.crawler.issue_checker",          # the facade re-exports it
}


def _direct_issue_constructions() -> list[tuple[str, int]]:
    """Every construction of the REGISTRY `Issue` under api/, as (path, line).

    Resolved by import, not by name, because two different classes are called
    `Issue`:

      * `api.crawler.checkers.registry.Issue` — the dataclass a CHECKER emits.
        Built by hand, its impact/effort/priority_rank default to 0 and the
        finding scores nothing. This is the class this guard is about.
      * `api.models.issue.Issue` — the Pydantic row. `_row_to_issue`,
        `_engine_issue_to_model` and `_registry_to_model_issue` construct it
        legitimately and carry `impact` forward from the thing they convert.

    The first version of this walk matched the bare name and flagged all three
    conversions. Conflating them would have meant either three false findings
    or — far worse — allowlisting three files and thereby exempting them from
    the guard that matters.

    An AST walk rather than a grep: `make_issue(`, `_IssueSpec(` and
    `OrphanedMediaResult(` all contain the substring, and a comment mentioning
    `Issue(` is not a construction.
    """
    found: list[tuple[str, int]] = []
    for path in sorted(API_ROOT.rglob("*.py")):
        rel = str(path.relative_to(API_ROOT))
        try:
            tree = ast.parse(path.read_text())
        except SyntaxError:  # pragma: no cover - the syntax tests would fail first
            continue

        # Which local names refer to the registry dataclass in this file?
        names: set[str] = set()
        if rel == "crawler/checkers/registry.py":
            names.add("Issue")                      # defined here, not imported
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module in _REGISTRY_ISSUE_MODULES:
                for alias in node.names:
                    if alias.name == "Issue":
                        names.add(alias.asname or "Issue")
        if not names:
            continue

        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                    and node.func.id in names:
                found.append((rel, node.lineno))
    return found


class TestNoFindingIsHandBuilt:
    """The class guard."""

    def test_every_direct_issue_construction_is_allowlisted(self):
        offenders = [(f, ln) for f, ln in _direct_issue_constructions()
                     if f not in _DIRECT_CONSTRUCTION_ALLOWED]
        assert offenders == [], (
            "Issue(...) built directly instead of via make_issue(), so impact, "
            "effort, priority_rank and human_description all default to 0/empty "
            f"and the finding scores nothing: {offenders}")

    def test_the_allowlist_has_no_stale_entries(self):
        # An allowlist that outlives its reason is a licence nobody reviewed.
        seen = {f for f, _ in _direct_issue_constructions()}
        stale = set(_DIRECT_CONSTRUCTION_ALLOWED) - seen
        assert stale == set(), f"allowlisted but no longer constructs an Issue: {stale}"

    def test_the_walk_can_actually_see_a_construction(self):
        # The predicate needs its own test. A walk narrowed to nothing reports a
        # clean class — exactly how the SSRF class guard first passed while
        # walking past the one sync client in the repo.
        seen = _direct_issue_constructions()
        assert seen, "the walk found no registry Issue() construction anywhere"
        assert any(f == "crawler/checkers/registry.py" for f, _ in seen), \
            "the walk cannot even see make_issue's own construction"

    def test_the_walk_does_not_confuse_the_pydantic_row_with_a_finding(self):
        # Two classes are named `Issue`. These three functions construct the
        # Pydantic ROW from something that already carries a score, which is
        # legitimate; flagging them would have pushed three files onto the
        # allowlist and exempted them from the guard that matters.
        seen = {f for f, _ in _direct_issue_constructions()}
        for conversion in ("routers/citations.py", "routers/crawl.py",
                           "services/sqlite_store.py"):
            assert conversion not in seen, (
                f"{conversion} builds api.models.issue.Issue, not a finding — "
                "the walk is matching on the name instead of the import")


# ── The finding this started from ───────────────────────────────────────────

BASE = "https://example.com/"
ROBOTS = "https://example.com/robots.txt"


def _page() -> httpx.Response:
    return httpx.Response(200, headers={"content-type": "text/html"}, text=(
        "<!DOCTYPE html><html lang='en'><head><title>Example Charity Home</title>"
        "<meta name='description' content='A description long enough to pass the checks.'>"
        f"</head><body><h1>Welcome</h1><p>{'word ' * 80}</p></body></html>"))


async def _crawl_without_sitemap():
    with respx.mock(assert_all_called=False) as mock:
        mock.get(ROBOTS).mock(return_value=httpx.Response(200, text="User-agent: *\nAllow: /\n"))
        mock.get(BASE).mock(return_value=_page())
        mock.route(host="example.com").mock(return_value=httpx.Response(404))
        return await run_crawl("job-sitemap", BASE, CrawlSettings(
            crawl_delay_ms=0, max_pages=1))


class TestSitemapMissingIsScored:
    async def test_it_carries_the_impact_the_catalogue_declares(self):
        res = await _crawl_without_sitemap()
        found = [i for i in res.issues if i.code == "SITEMAP_MISSING"]
        assert len(found) == 1
        declared_impact, declared_effort = _ISSUE_SCORING["SITEMAP_MISSING"]
        assert found[0].impact == declared_impact
        assert found[0].effort == declared_effort

    async def test_it_is_attributed_to_a_page_so_the_health_score_can_see_it(self):
        # `WHERE page_url IS NOT NULL` is the health-score query's own filter.
        # A None here is not a lower score, it is no score at all.
        res = await _crawl_without_sitemap()
        found = next(i for i in res.issues if i.code == "SITEMAP_MISSING")
        assert found.page_url == BASE

    async def test_it_carries_its_display_label(self):
        res = await _crawl_without_sitemap()
        found = next(i for i in res.issues if i.code == "SITEMAP_MISSING")
        assert found.human_description == "No Sitemap"

    async def test_it_is_not_filtered_out_of_the_notable_view(self):
        # info_tier is derived from the stored impact. At impact 0 the tier is
        # "low" and the row vanishes from info_detail="notable".
        res = await _crawl_without_sitemap()
        found = next(i for i in res.issues if i.code == "SITEMAP_MISSING")
        assert info_tier(found.impact) == "medium"
        assert info_tier(0) == "low", "the premise of this test changed"

    async def test_the_sitemap_modules_own_wording_is_not_lost(self):
        res = await _crawl_without_sitemap()
        found = next(i for i in res.issues if i.code == "SITEMAP_MISSING")
        assert "sitemap" in (found.extra or {}).get("detail", "").lower()

    async def test_a_site_with_a_sitemap_reports_nothing(self):
        # The control. A fix that emits the code unconditionally would pass
        # every test above.
        sitemap = ("<?xml version='1.0' encoding='UTF-8'?>"
                   "<urlset xmlns='http://www.sitemaps.org/schemas/sitemap/0.9'>"
                   f"<url><loc>{BASE}</loc></url></urlset>")
        with respx.mock(assert_all_called=False) as mock:
            mock.get(ROBOTS).mock(return_value=httpx.Response(200, text="User-agent: *\nAllow: /\n"))
            mock.get("https://example.com/sitemap.xml").mock(return_value=httpx.Response(
                200, text=sitemap, headers={"content-type": "application/xml"}))
            mock.get(BASE).mock(return_value=_page())
            mock.route(host="example.com").mock(return_value=httpx.Response(404))
            res = await run_crawl("job-sitemap-ok", BASE, CrawlSettings(
                crawl_delay_ms=0, max_pages=1))
        assert [i for i in res.issues if i.code == "SITEMAP_MISSING"] == []
