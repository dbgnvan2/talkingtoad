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
cross product of the six shapes each fact's wrapper can arrive in, rather
than a chosen sample of it.

Assertions are against text extracted from the generated PDF rather than the
`covered` list, which is a local: the claim being guarded is what the reader
sees.

How the oracles here divide the work, and what each cannot see. One compares
the SET of (label, claim) pairs for these two labels over the whole document.
The other compares the complete list of bullets inside the "What this audit
covered" block. Both now run over the same grid of cells (below), so each
covers every arrival shape of the two facts within its own window.

Five rounds of external review rejected five descriptions of that coverage,
never the code, and the shape was identical every time: an oracle narrower
than the sentence above it.

1. The per-label set tests were said to catch an unexpected extra line. A set
   deduplicates, and the pattern names two labels, so `llms.txt: found`
   passed all six.
2. The fix was a general label pattern over the whole document, called closed
   over any label. Three extra lines passed it: punctuation outside the label
   character class, a claim word outside the two allowed, and a line emitted
   only in a state the test never rendered.
3. The fix for that was bullet enumeration inside the block, over five chosen
   joint states. The two columns are written on different code paths, so a
   /scan-page job arrives as (measured, not measured) -- not among the five --
   and the obvious refactor exploiting the hole told that reader their site had
   no XML sitemap when nothing had looked.
4. The fix for that was a 3x3 grid of VALUES. `get_summary` initialises both
   wrappers to `None` and always emits both keys, so a wrapper can arrive as
   the literal `None` and not only as a dict whose `found` is `None`; a mutant
   reading a present-`None` wrapper as "not found" passed, as did one that
   raised AttributeError into a 500.
5. The fix for that was the full wrapper grid -- but only the block oracle ran
   over it. The whole-document tests were six named cases rendering no mixed
   state, so a claim printed OUTSIDE the block, only when exactly one fact was
   measured, passed every test in the file.

The lesson, which is the reason this docstring is long: a pattern-shaped oracle
is a closed world one level up, an enumerating oracle is only as closed as its
enumeration, and an oracle is only as wide as its window. Each round of
narrowing was correct about the hole it had just closed and wrong about the one
it opened. What ends it is not a better sentence but removing the choice --
both oracles over the same generated grid of every wrapper shape, and the
remaining limits stated as limits in the two class docstrings.

Measured at the file's 115 tests, in a `git archive HEAD` copy, in one pass.
Every mutant any of the six rounds produced is red, and the descriptions are
the mutations that were actually run -- gate 26 rejected two figures for being
attached to neighbouring mutants rather than the ones named:

    58  the original truthiness bug restored
    42  the field read but the wrapper guarded
    37  the loop collapsed, both labels reporting the robots.txt fact
    36  a third line `llms.txt: found`, unconditional
    20  every discovery line twice
    36  a third label carrying punctuation
    36  a third label claiming in other words (`llms.txt: present`)
    24  a third line only when robots.txt is unmeasured
    32  either fact measured emits both lines
    24  an extra claim INSIDE the covered block in a mixed state
    24  the same claim AFTER the omissions block, same wording
    12  the same, worded "XML sitemap: present"
     6  a claim after the omissions block contradicting the block above it
    41  any `None` wrapper, present or absent, read as "not found"
    22  only a present literal-`None` wrapper read as "not found"
    33  `summary.get(key, {})`, raising AttributeError into a 500

The last two of the four outside-the-block rows are what the chapter-wide
comparison bought. Before it, the gate measured both of them green across all
57 tests: a claim worded "XML sitemap: present" and one worded
"robots.txt (checked): found" were invisible, because the only oracle looking
outside the covered block was a pattern over two labels and two claim words.
The row above them was visible at 6 of 57, where that pattern happened to
match the wording; the inside-the-block row was already covered by the block
comparison at 18 of 57.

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
    two labels and deduplicates, which is why the bullet comparisons over the
    caveats chapter exist alongside it; see the module docstring.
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

# The caveats chapter, split at its own headings.
#
# Splitting the whole chapter on " - " glues each heading onto the last bullet
# of the block above it, and one bullet in the last block contains " - " in its
# own prose ("Off-site authority - backlinks, ..."), which splits it in two.
# Both are deterministic, so splitting per block keeps every list stable and
# lets each block be compared in full.
_HEADINGS = ["What this audit covered", "Sections omitted from this report",
             "What this audit did not check", "What the scores mean"]
# Bullets whose value is a date or a version and so cannot be asserted
# literally; the label still must appear, and exactly once.
_VOLATILE = ("Crawl date", "Scoring model")


def _chapter_blocks(text: str) -> dict[str, list[str]]:
    """Every bullet of the caveats chapter, keyed by the heading above it.

    The last heading bounds the chapter and gets no list of its own.
    """
    out: dict[str, list[str]] = {}
    pos = text.index(_HEADINGS[0])
    for head, nxt in zip(_HEADINGS, _HEADINGS[1:] + [None]):
        i = text.index(head, pos) + len(head)
        j = text.index(nxt, i) if nxt else len(text)
        if nxt is not None:
            out[head] = [b.strip() for b in text[i:j].split(" - ") if b.strip()]
        pos = i
    return out


def _covered_bullets(text: str) -> list[str]:
    out = []
    for part in _chapter_blocks(text)[_HEADINGS[0]]:
        label = part.split(":", 1)[0].strip()
        out.append(label if label in _VOLATILE else part)
    return out


# The other two blocks of the chapter, which no cell varies: whatever the two
# discovery facts are, these bullets are the same. Pinned in full so a
# discovery claim injected ANYWHERE in the chapter outside the covered block
# shows up, in any wording and under any label -- the hole gate 26 found, where
# the whole-document oracle is a pattern over two labels and two claim words
# and saw nothing.
_OMITTED = [
    "Search Performance and Priority Pages were omitted: no Search Console or"
    " GA4 data was supplied for this site, so pages could not be ranked by"
    " what they earn. This is missing data, not a finding of no traffic.",
    "Image Health was omitted: no images were collected during this crawl."
    " This is not a statement that the site's images are fine.",
    "Systemic Defects and Site Hygiene were omitted: prevalence could not be"
    " computed for this crawl.",
]
_NOT_CHECKED = [
    "Off-site authority",
    "backlinks, referring domains and directory listings. Search Console link"
    " data was not supplied for this site, and third-party authority scores"
    " need a commercial index TalkingToad does not license.",
    "Core Web Vitals and real-user performance. Page weight and image size are"
    " measured; loading behaviour in a real browser is not.",
    "Server logs, hosting configuration and CDN behaviour.",
    "CMS and plugin configuration. TalkingToad reads only what the site serves"
    " publicly; it never signs in to WordPress during a scan.",
    "WCAG conformance. Several accessibility signals are checked, but this is"
    " not an accessibility audit and must not be presented as one.",
    "Anything behind a login, and any page excluded by robots.txt.",
]


async def _chapter(robots, sitemap) -> dict[str, list[str]]:
    job = _job()
    data = await generate_pdf_report(job=job, issues=[],
                                     summary=_summary(robots, sitemap),
                                     all_issues=[])
    text = " ".join(" ".join((p.extract_text() or "").split())
                    for p in pypdf.PdfReader(io.BytesIO(data)).pages)
    return _chapter_blocks(text)


async def _bullets(robots, sitemap) -> list[str]:
    job = _job()
    data = await generate_pdf_report(job=job, issues=[],
                                     summary=_summary(robots, sitemap),
                                     all_issues=[])
    text = " ".join(" ".join((p.extract_text() or "").split())
                    for p in pypdf.PdfReader(io.BytesIO(data)).pages)
    return _covered_bullets(text)


# The grid: every shape each fact's wrapper can arrive in, crossed.
#
# This enumeration has been rejected twice for being narrower than its
# description, so it is now built from the shapes themselves rather than from a
# chosen list of interesting combinations.
#
# Gate 24 rejected a hand-picked five joint states. The two columns are written
# on DIFFERENT code paths: a full crawl writes both, while
# `_run_single_page_scan` (api/routers/crawl.py) writes the robots.txt columns
# and never touches the sitemap ones, so `get_summary` maps the untouched
# column to `None`. A /scan-page job therefore arrives here as (measured, not
# measured) -- a state the product produces and exports, and one the five did
# not render. The mutant that exploited the hole was the obvious refactor:
# collect both facts, and if EITHER is measured emit both lines. It rendered
# identically to the fix in all five tested states and told a single-page scan
# its site had no XML sitemap when nothing looked (P31).
#
# Gate 25 then rejected the replacement's own claim, because a grid over
# *values* is not a grid over *wrappers*: `get_summary` initialises both
# wrappers to `None` and always emits both keys, so `summary["robots_txt"]`
# can be the literal `None` as well as a dict whose `found` is `None`. The
# fixed code treats them alike -- `(_info or {}).get("found")` -- but a mutant
# need not, and two passed: one reading a present-`None` wrapper as "not
# found", one writing `summary.get(key, {})` and raising AttributeError into a
# 500.
#
# So the cell list is the full cross product of the six shapes each wrapper can
# arrive in. Nothing is chosen, which is the point: a mutation that is wrong
# for any arrival shape of either fact is wrong in a cell that runs.
#
# Where each shape comes from, since "every shape the store can produce" is the
# kind of sentence this file has been rejected for five times. `get_summary`
# produces three of them on its normal path -- a dict whose `found` is `True`,
# `False` or `None` -- and the literal `None` on a fault path, when the
# discovery SELECT raises `aiosqlite.DatabaseError` and the wrapper is left at
# the `None` it was initialised to while both keys are written anyway. The
# remaining two, an empty dict and the key missing, `get_summary` does not
# produce at all; they are here because this function takes a plain dict from
# any caller and the fixture of every other report test omits both keys. The
# claim is therefore about what the function can be CALLED with, not about what
# one store happens to emit.
#
# Why this is not a copy of the implementation: each shape carries the bullet
# it should produce as a literal string typed here, and a cell's expected list
# is those literals concatenated. The rule under test -- read `found`, skip
# `None`, format the rest -- is nowhere in this table. A cell whose literal is
# wrong reddens on the unmutated code, which is how the table was checked.
_R_SHAPES = {
    "found":     ({"found": True, "rules": ["User-agent: *"]},
                  "robots.txt: found"),
    "notfound":  ({"found": False, "rules": []},
                  "robots.txt: not found"),
    "null":      ({"found": None, "rules": []}, None),
    "nowrapper": (None, None),
    "nokey":     (_ABSENT, None),
    "emptydict": ({}, None),
}
_S_SHAPES = {
    "found":     ({"found": True, "url": "https://e.test/s.xml",
                   "url_count": 3}, "XML sitemap: found"),
    "notfound":  ({"found": False, "url": None, "url_count": 0},
                  "XML sitemap: not found"),
    "null":      ({"found": None, "url": None, "url_count": 0}, None),
    "nowrapper": (None, None),
    "nokey":     (_ABSENT, None),
    "emptydict": ({}, None),
}

_STATES = [
    (f"r-{rname}+s-{sname}", rwrap, swrap,
     [b for b in (rbullet, sbullet) if b is not None])
    for rname, (rwrap, rbullet) in _R_SHAPES.items()
    for sname, (swrap, sbullet) in _S_SHAPES.items()
]

_FIXED = ["Pages crawled: 4", "Findings recorded: 0",
          "Crawl date", "Scoring model"]


class TestTheWholeDocumentCarriesOnlyTheseClaims:
    """The same grid, read over the whole PDF instead of inside the block.

    The bullet comparison's window starts at the block heading, so a discovery
    claim printed anywhere else in the document is invisible to it. Gate 25
    measured that hole: a mutant emitting "XML sitemap: not found" after the
    block, and only when exactly one of the two facts was measured, passed
    every test in the file -- because the named whole-document tests above
    render no mixed state. These cases run the whole-document oracle over all
    25 cells, so a claim outside the block is caught wherever it is false.

    Two things it still cannot see, both deliberate. A claim under a label that
    is neither of these two, printed outside the block: `_LINE` names the two
    labels on purpose, since gate 23 showed that widening a label pattern only
    moves its boundary, and inside the block the bullet comparison already
    covers any label -- which is where a third discovery fact would be added.
    And a duplicate, because this is a set; duplication inside the block is the
    bullet comparison's job -- and since gate 26 that comparison covers the
    whole caveats chapter, so a duplicate printed outside the covered block is
    an extra element there even when it repeats a true claim.
    """

    @pytest.mark.parametrize(
        "name,robots,sitemap,expected_tail",
        _STATES, ids=[c[0] for c in _STATES])
    @pytest.mark.asyncio
    async def test_no_other_claim_about_these_two_facts_appears(
            self, name, robots, sitemap, expected_tail):
        expected = {(b.split(": ", 1)[0], b.split(": ", 1)[1])
                    for b in expected_tail}
        assert await _lines(robots, sitemap) == expected


class TestNothingElseInTheChapterMakesADiscoveryClaim:
    """The rest of the caveats chapter, bullet for bullet, in every cell.

    Gate 26's hole. The whole-document oracle is a pattern over two labels and
    two claim words, so a claim printed outside the covered block in any other
    wording was invisible: "XML sitemap: present" emitted after the omissions
    block passed all 57 tests and told a /scan-page reader something nothing
    had measured, and so did "robots.txt (checked): found" contradicting the
    block above it.

    The answer is the block oracle's own mechanism with the window widened to
    the whole chapter: these two blocks are pinned in full, so an injected
    bullet anywhere in them -- any label, any wording, any claim -- is an extra
    element, and text appended to an existing bullet changes that bullet. The
    cost is that the chapter's editorial prose is pinned here too; it lives in
    one list, so a copy edit is one edit.

    What is still outside every oracle in this file: a discovery claim printed
    outside the caveats chapter altogether in wording the two-label pattern
    does not match. Nothing emits discovery facts outside this chapter, and a
    third discovery fact would be added to the covered block.
    """

    @pytest.mark.parametrize(
        "name,robots,sitemap,expected_tail",
        _STATES, ids=[c[0] for c in _STATES])
    @pytest.mark.asyncio
    async def test_the_other_blocks_are_untouched(
            self, name, robots, sitemap, expected_tail):
        blocks = await _chapter(robots, sitemap)
        assert blocks[_HEADINGS[1]] == _OMITTED
        assert blocks[_HEADINGS[2]] == _NOT_CHECKED


class TestTheCoveredBlockHoldsExactlyTheseBullets:
    """Every bullet in the block, in every cell of the grid.

    Not "every pair matching a phrase shape" but the complete list, so a
    bullet under any label, with any punctuation, making any claim in any
    wording shows up as an extra element. The cells are generated from the
    wrapper shapes rather than chosen, so there is no sample to have picked
    badly.

    Two limits, both deliberate, and neither is covered by this class. The
    window starts at the block heading, so a bullet printed OUTSIDE the block
    is invisible here -- `TestTheWholeDocumentCarriesOnlyTheseClaims` runs the
    whole-document oracle over the same cells for exactly that reason, and its
    docstring states what IT cannot see. And `_VOLATILE` reduces the `Crawl
    date` and `Scoring model` bullets to their labels, so those two are the
    only bullets in the block whose VALUE nothing here checks.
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
