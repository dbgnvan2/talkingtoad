"""The PDF's robots.txt and sitemap lines say what the summary says.

`_render_caveats_section` builds a "What this audit covered" list and used to
append `f"robots.txt: {'found' if robots else 'not found'}"`, where `robots` is
the dict `get_summary` builds as `{"found": ..., "rules": [...]}`. A dict with
keys is always truthy, so the `'not found'` branch was unreachable: the chapter
whose stated job is to say what the audit covered asserted that robots.txt and
the sitemap existed on every audit. `CategoryPanel.jsx` renders "No robots.txt
found" from the same summary, so the report contradicted the dashboard about a
fact about the reader's own site.

The `if ... is not None` guard above it was written for audits that predate the
column, where `found` is None, and the identical error defeated it -- the thing
tested for None was the wrapper, not the value -- so "not measured" was
reported as "found" too (P31).

Why no existing test caught it: `_summary()` in
tests/test_pdf_section_builders.py sets neither key, so `summary.get(...)`
returns None and the lines never render in any of that file's cases. The branch
was not under-tested, it was unreached. A fixture only sees what it renders
(the lesson of the Phase 9 gate-16 round), so these tests set the keys
explicitly in every state the store can produce.

Assertions are against text extracted from the generated PDF rather than the
`covered` list, which is a local: the claim being guarded is what the reader
sees.

What the per-state tests do and do not see: each compares the SET of (label,
claim) pairs for these two labels, so a wrong claim for either fails as loudly
as a missing one. A set is blind to a duplicate, and the pattern is a closed
alternation over the two labels, so a line under any third label is invisible
to it -- measured by the QA gate: appending `covered.append("llms.txt:
found")` unconditionally passed all six of those tests. Since the whole
rationale for routing both labels through one expression is the next discovery
fact added here, that blind spot was the one that mattered, and
`TestNoOtherDiscoveryLineIsEmitted` closes it over any label.

Spec: docs/functional-specification.md section 4.50
"""
from __future__ import annotations

import io
import re
from datetime import datetime, timezone

import pypdf
import pytest

from api.models.job import CrawlJob
from api.services.report_generator import generate_pdf_report

TARGET = "https://e.test"


def _job() -> CrawlJob:
    return CrawlJob(job_id="discovery-job", target_url=TARGET,
                    status="complete",
                    started_at=datetime(2026, 12, 1, tzinfo=timezone.utc))


def _summary(robots, sitemap) -> dict:
    """A summary in the shape `SQLiteJobStore.get_summary` returns.

    `robots`/`sitemap` are passed through verbatim so a test can supply the
    wrapper shapes the store really produces -- `{"found": None, ...}` for an
    audit older than the column -- as well as the degenerate ones.
    """
    summary = {"health_score": 70, "pages_crawled": 4, "total_issues": 0,
               "by_severity": {"critical": 0, "warning": 0, "info": 0},
               "by_category_scored": {}}
    if robots is not _ABSENT:
        summary["robots_txt"] = robots
    if sitemap is not _ABSENT:
        summary["sitemap"] = sitemap
    return summary


_ABSENT = object()


# Matched as a pair rather than as a bare word. The first draft of this file
# asserted `"robots.txt" not in text`, which fails on the fixed code for a
# reason that has nothing to do with the defect: the caveats prose says "any
# page excluded by robots.txt" and the category table has a "Sitemap" row. A
# whole-document "not in" assertion over a common word tests the document, not
# the claim. "not found" is first in the alternation so it wins at the same
# position.
_LINE = re.compile(r"(robots\.txt|XML sitemap): (not found|found)")


async def _lines(robots=_ABSENT, sitemap=_ABSENT) -> set[tuple[str, str]]:
    """The discovery lines the reader actually gets, as (label, claim) pairs.

    A set, so a test states the whole claim the chapter makes about these two
    facts rather than checking one substring at a time. It is closed over the
    two labels and deduplicates, which is why the label-closure test below
    exists; see the module docstring.
    """
    job = _job()
    data = await generate_pdf_report(job=job, issues=[],
                                     summary=_summary(robots, sitemap),
                                     all_issues=[])
    text = " ".join(" ".join((p.extract_text() or "").split())
                    for p in pypdf.PdfReader(io.BytesIO(data)).pages)
    return set(_LINE.findall(text))


class TestTheLineMatchesTheFact:
    @pytest.mark.asyncio
    async def test_a_site_with_neither_is_told_so(self):
        """The defect, stated as the reader experiences it."""
        assert await _lines(
            robots={"found": False, "rules": []},
            sitemap={"found": False, "url": None, "url_count": 0},
        ) == {("robots.txt", "not found"), ("XML sitemap", "not found")}

    @pytest.mark.asyncio
    async def test_a_site_with_both_is_still_told_so(self):
        """So the fix cannot be a constant that flipped the bug over."""
        assert await _lines(
            robots={"found": True, "rules": ["User-agent: *"]},
            sitemap={"found": True, "url": f"{TARGET}/s.xml", "url_count": 9},
        ) == {("robots.txt", "found"), ("XML sitemap", "found")}

    @pytest.mark.asyncio
    async def test_one_of_each_is_reported_as_one_of_each(self):
        """The case a shared loop could collapse to a single answer."""
        assert await _lines(
            robots={"found": True, "rules": []},
            sitemap={"found": False, "url": None, "url_count": 0},
        ) == {("robots.txt", "found"), ("XML sitemap", "not found")}


class TestNotMeasuredIsNotAFinding:
    @pytest.mark.asyncio
    async def test_an_audit_older_than_the_column_says_nothing(self):
        """`found: None` emits no line -- and in particular not "not found".

        A fact nobody recorded is not a negative finding about the site. This
        is the case the `is not None` guard was written for and could not
        reach, because it tested the wrapper.
        """
        assert await _lines(
            robots={"found": None, "rules": []},
            sitemap={"found": None, "url": None, "url_count": 0},
        ) == set()

    @pytest.mark.asyncio
    async def test_an_empty_wrapper_is_not_measured_either(self):
        """Adversarial: `{}` is what truthiness would read as "not found".

        `.get("found")` reads it as "not measured". The test states which
        reading is intended rather than inheriting whichever the code happens
        to do, because the two differ in what the reader is told: a line
        claiming the file is absent, or no claim at all.
        """
        assert await _lines(robots={}, sitemap={}) == set()

    @pytest.mark.asyncio
    async def test_a_summary_missing_the_keys_entirely_says_nothing(self):
        """The shape every existing report test uses, asserted rather than assumed.

        tests/test_pdf_section_builders.py's fixture omits both keys, which is
        why 55 tests never executed this branch. Pinning the behaviour here
        means that fixture's silence is now a documented state and not an
        accident.
        """
        assert await _lines() == set()

# Deliberately NOT closed over the two known labels: any short token followed
# by ": found" or ": not found". Probed against the real document and it finds
# the two discovery lines and nothing else -- no other prose in the report has
# that shape. The leading fragment the text extraction glues onto the first
# match (e.g. "r6 - robots.txt") is trimmed at the last "- ".
_ANY_LINE = re.compile(r"([A-Za-z][A-Za-z0-9.\- ]{0,28}): (not found|found)")


async def _all_discovery_pairs(robots, sitemap) -> list[tuple[str, str]]:
    """Every "<something>: (not) found" pair in the document, in order.

    A list rather than a set, and over any label rather than the two: this is
    the assertion the per-state tests cannot make.
    """
    job = _job()
    data = await generate_pdf_report(job=job, issues=[],
                                     summary=_summary(robots, sitemap),
                                     all_issues=[])
    text = " ".join(" ".join((p.extract_text() or "").split())
                    for p in pypdf.PdfReader(io.BytesIO(data)).pages)
    return [(label.rsplit("- ", 1)[-1].strip(), claim)
            for label, claim in _ANY_LINE.findall(text)]


class TestNoOtherDiscoveryLineIsEmitted:
    @pytest.mark.asyncio
    async def test_exactly_these_two_lines_and_each_exactly_once(self):
        """Closes the two blind spots the set comparisons have.

        Catches a third discovery label (the case the one-expression fix is
        justified by, and which passed all six other tests), a duplicated
        line, and a dropped line -- in one assertion, because it compares the
        ordered list of every pair of that shape in the document.
        """
        pairs = await _all_discovery_pairs(
            robots={"found": True, "rules": []},
            sitemap={"found": False, "url": None, "url_count": 0})
        assert pairs == [("robots.txt", "found"),
                         ("XML sitemap", "not found")]
