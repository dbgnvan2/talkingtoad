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
explicitly, and `TestTheCoveredBlockHoldsExactlyTheseBullets` renders the
whole 3x3 of the values the two facts can hold rather than a chosen sample of
it.

Assertions are against text extracted from the generated PDF rather than the
`covered` list, which is a local: the claim being guarded is what the reader
sees.

What the per-state tests do and do not see: each compares the SET of (label,
claim) pairs for these two labels, so a wrong claim for either fails as loudly
as a missing one, and nothing else is in their scope. A set is blind to a
duplicate and the pattern names the two labels, so a line under any third
label is invisible to them -- measured by the QA gate: appending
`covered.append("llms.txt: found")` unconditionally passed all six.

The first attempt at closing that gap replaced the per-label pattern with a
general one -- a bounded label character class followed by `: ` and one of two
claim words -- over the whole document, and called that closed over any
label. It was not: the gate found three extra lines that passed it -- a label
carrying punctuation outside that character class, a claim word outside the
two it allowed, and a line emitted only in a state the test never rendered.
A pattern-shaped oracle is the same closed world one level up, which is the
mistake it was written to fix.

`TestTheCoveredBlockHoldsExactlyTheseBullets` is the replacement, and it
compares the complete list of bullets in the block instead of any pattern over
them. Its first form parametrised over five chosen states, and gate 24
rejected that in turn: the two columns are written on different code paths, so
a /scan-page job reaches this function with robots.txt measured and the sitemap
`None`, which was not among the five -- and a plausible refactor exploiting the
hole told such a reader their site had no sitemap when nothing had looked. The
parametrisation is now the whole 3x3 grid plus the keys-absent case, so there
is no sample left to have chosen wrongly. Of the file's 17 tests, gate 23's
three escape mutants redden 10, 10 and 4; gate 24's redden 4, all four of them
the mixed states; duplicated lines redden 8.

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


# ---------------------------------------------------------------------------
# The closed oracle.
#
# The first attempt at this enumerated pairs matching `(<label>): (not
# found|found)`. Gate 23 found three third-party lines that pass it: a label
# carrying punctuation outside its character class ("llms.txt (beta) [draft]:
# found"), a line emitted only in a state the test did not render, and a line
# using a different claim word ("llms.txt: present"). A pattern-shaped oracle
# is a closed world one level up -- it sees the lines it was told to look for,
# which is the mistake it was written to fix.
#
# So this compares the COMPLETE list of bullets in the "What this audit
# covered" block instead. Any additional bullet is an extra element whatever
# its label, punctuation or vocabulary, and the comparison is parametrised over
# the states each fact can be in, so a line that appears in only one of them
# cannot hide. The remaining assumption is that no bullet VALUE contains " - ",
# which would split one bullet into two; nothing the block renders does.
# ---------------------------------------------------------------------------

_BLOCK_START = "What this audit covered"
_BLOCK_END = "Sections omitted from this report"
# Bullets whose value is a date or a version and so cannot be asserted
# literally; the label still must appear, and exactly once.
_VOLATILE = ("Crawl date", "Scoring model")


def _covered_bullets(text: str) -> list[str]:
    seg = text[text.index(_BLOCK_START):text.index(_BLOCK_END)]
    seg = seg.split(_BLOCK_START, 1)[1]
    out = []
    for part in seg.split(" - "):
        part = part.strip()
        if not part:
            continue
        label = part.split(":", 1)[0].strip()
        out.append(label if label in _VOLATILE else part)
    return out


async def _bullets(robots, sitemap) -> list[str]:
    job = _job()
    data = await generate_pdf_report(job=job, issues=[],
                                     summary=_summary(robots, sitemap),
                                     all_issues=[])
    text = " ".join(" ".join((p.extract_text() or "").split())
                    for p in pypdf.PdfReader(io.BytesIO(data)).pages)
    return _covered_bullets(text)


_FIXED = ["Pages crawled: 4", "Findings recorded: 0",
          "Crawl date", "Scoring model"]

# The joint grid, not a hand-picked sample of it.
#
# Gate 24 rejected the previous five-state set. Each fact can be `True`,
# `False` or `None`, and the two columns are written on DIFFERENT code paths:
# a full crawl writes both, while `_run_single_page_scan`
# (api/routers/crawl.py) writes the robots.txt columns and never touches the
# sitemap ones, so `get_summary` maps the untouched column to `None`. A
# /scan-page job therefore arrives here as (measured, not measured) -- a state
# the product produces and exports, and one the five-state set did not render.
# The gate's mutant exploited exactly that hole: collect both facts, and if
# EITHER is measured emit both lines. It renders identically to HEAD in all
# five states that were tested, and tells a single-page scan its site has no
# XML sitemap when nothing ever looked -- the P31 false negative this section
# exists to prevent.
#
# So the parametrisation is now the whole 3x3 of the values each fact can take,
# plus the summary carrying neither key. Nothing is sampled, so nothing is left
# to argue about: a mutation that is wrong for any combination of the two
# facts is wrong in a case that runs. Each expected bullet list is written out
# literally rather than derived from the rule under test, which would make the
# oracle a copy of the implementation.
_R = {True: {"found": True, "rules": ["User-agent: *"]},
      False: {"found": False, "rules": []},
      None: {"found": None, "rules": []}}
_S = {True: {"found": True, "url": "https://e.test/s.xml", "url_count": 3},
      False: {"found": False, "url": None, "url_count": 0},
      None: {"found": None, "url": None, "url_count": 0}}

_STATES = [
    ("found+found", _R[True], _S[True],
     ["robots.txt: found", "XML sitemap: found"]),
    ("found+notfound", _R[True], _S[False],
     ["robots.txt: found", "XML sitemap: not found"]),
    # /scan-page: robots.txt measured, sitemap column never written.
    ("found+unmeasured", _R[True], _S[None],
     ["robots.txt: found"]),
    ("notfound+found", _R[False], _S[True],
     ["robots.txt: not found", "XML sitemap: found"]),
    ("notfound+notfound", _R[False], _S[False],
     ["robots.txt: not found", "XML sitemap: not found"]),
    # /scan-page on a site that publishes no robots.txt.
    ("notfound+unmeasured", _R[False], _S[None],
     ["robots.txt: not found"]),
    ("unmeasured+found", _R[None], _S[True],
     ["XML sitemap: found"]),
    ("unmeasured+notfound", _R[None], _S[False],
     ["XML sitemap: not found"]),
    # An audit crawled before either column existed.
    ("unmeasured+unmeasured", _R[None], _S[None], []),
    ("keys-absent", _ABSENT, _ABSENT, []),
]


class TestTheCoveredBlockHoldsExactlyTheseBullets:
    """The oracle that is actually closed.

    Not "every pair matching a phrase shape" but "every bullet in the
    block", so a line under any label, with any punctuation, making any claim
    shows up as an extra element -- in every combination of the values the two
    facts can hold, because the cases below are the full grid and not a sample
    of it.

    Two limits, both deliberate. The window starts at the block heading, so a
    claim printed OUTSIDE the block is invisible here; the whole-document
    tests above are what cover that, which is why they are not redundant (the
    QA gate measured two such probes against them). And `_VOLATILE` reduces
    the `Crawl date` and `Scoring model` bullets to their labels, so those two
    are the only bullets in the block whose VALUE nothing here checks.
    """

    @pytest.mark.parametrize(
        "name,robots,sitemap,expected_tail",
        _STATES, ids=[s[0] for s in _STATES])
    @pytest.mark.asyncio
    async def test_the_block_holds_exactly_the_expected_bullets(
            self, name, robots, sitemap, expected_tail):
        assert await _bullets(robots, sitemap) == _FIXED + expected_tail

    @pytest.mark.asyncio
    async def test_the_extractor_finds_the_block_at_all(self):
        """Guards the guard: a parse that silently returned [] would make every
        case above pass in the "not measured" states and fail loudly nowhere."""
        assert await _bullets({"found": True, "rules": []},
                              {"found": True, "url": None,
                               "url_count": 0}) != []
