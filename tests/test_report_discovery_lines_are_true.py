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

How the oracles here divide the work, and what each cannot see. Three of them
run over the same generated grid of cells (below), so each covers every arrival
shape of the two facts within its own window. One compares the SET of (label,
claim) pairs for these two labels over the whole document. One compares the
complete list of bullets inside the "What this audit covered" block. One
compares the rest of the caveats chapter -- the chapter title to the end of the
document, with the covered block's own bullets replaced by a marker -- as a
single pinned string.

Seven rounds of external review rejected seven descriptions of that coverage,
never the code, and the shape was identical every time: an oracle narrower than
the sentence above it. A round here is one rejected description, not one gate:
one gate raised two of them, and other gates in the sequence rejected figures
rather than descriptions.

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
6. The fix for that was the whole-document oracle run over every cell, called
   an oracle that sees a false claim wherever in the document it is printed. It
   is a pattern over two labels and two claim words, so a claim printed after
   the omissions block worded "XML sitemap: present" passed all 57 tests, and
   so did one worded "robots.txt (checked): found".
7. The fix for that pinned the two blocks BELOW the covered one, bullet for
   bullet, and called an injected bullet anywhere else in the chapter an extra
   element. The chapter has two ends that list of blocks did not reach: the gap
   between the chapter title and the covered heading, and everything after
   "What this audit did not check", which was only a bound. Four mutants
   printing a false claim in those two regions were green across all 115 tests.

The lesson, which is the reason this docstring is long: a pattern-shaped oracle
is a closed world one level up, an enumerating oracle is only as closed as its
enumeration, and an oracle is only as wide as its window -- the far end of the
window included. Each round of narrowing was correct about the hole it had just
closed and wrong about the one it opened. What ends it is not a better sentence
but removing the choice -- every oracle over the same generated grid of every
wrapper shape, the chapter pinned as ONE text rather than as a list of blocks a
later edit can leave a gap between, and the remaining limits stated as limits
in the class docstrings.

Measured at the file's 115 tests, in a `git archive HEAD` copy, in one pass.
Every mutant any of the seven rounds produced is red, and every figure is the
mutation its own line names: gate 26 rejected two figures for being attached to
neighbouring mutants, and gate 27 a third for naming a narrower body than the
one measured.

    58  the pre-fix code restored verbatim
    42  the field read but the wrapper guarded
    37  the loop collapsed, both labels reporting the robots.txt fact
    36  a third line `llms.txt: found`, unconditional
    20  every discovery line twice
    36  a third label carrying punctuation
    36  a third label claiming in other words (`llms.txt: present`)
    24  a third line only when robots.txt is unmeasured
    32  either fact measured emits both lines
    28  an extra claim INSIDE the covered block, in the 16 cells where exactly
        one of the two facts is measured
    28  the same claim AFTER the omissions block, same wording, same 16 cells
    18  the same, worded "XML sitemap: present", on any unmeasured sitemap
        wrapper -- the body gate 27 measured, which the row it replaces named
        more narrowly and published at 12
    16  a claim after the omissions block contradicting the block above it
    41  a `None` WRAPPER, present or absent, read as "not found"
    67  the guard dropped altogether: every shape emits a line and every
        unmeasured fact reads "not found"
    22  only a present literal-`None` wrapper read as "not found"
    33  `summary.get(key, {})`, raising AttributeError into a 500
    18  a false claim printed between the chapter title and the covered heading
    18  the same below the "What the scores mean" list
     6  a duplicate of a TRUE claim below that list
    36  a third label below that list

The last four rows are gate 27's escape probes, and the four above the wrapper
rows are gate 26's: both sets were green before the window moved, and both were
holes in the WINDOW rather than in the comparison. Gate 26 measured "XML
sitemap: present" and "robots.txt (checked): found" green across all 57 tests,
because the only oracle then looking outside the covered block was a pattern
over two labels and two claim words. Gate 27 measured four more green across
all 115, because pinning the two blocks below the covered one left the
chapter's two ends unpinned.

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

# The caveats chapter, pinned outside the covered block.
#
# Gate 26's answer to a claim printed outside the covered block was to pin the
# two blocks below it, bullet for bullet. Gate 27 measured what that still left
# open: the chapter has two ends nothing pinned -- the gap between the chapter
# title and the covered heading, and everything after "What this audit did not
# check", which was only a bound. Four mutants printing a false discovery claim
# in those regions were green across all 115 tests.
#
# So this pins the chapter as ONE text instead of as a list of blocks. The
# region runs from the chapter title to the end of the document, with the
# covered block's own bullets replaced by a marker (they are the only part any
# cell varies, and `TestTheCoveredBlockHoldsExactlyTheseBullets` compares them
# in full). Any text inserted, removed or appended anywhere else in it changes
# the string, whatever its label, punctuation or vocabulary, and there is no
# heading list for a future edit to leave a gap between.
#
# Only page footers are removed before comparing: they repeat the run date and
# a page number, both of which a cell may legitimately move. Everything else in
# the region is editorial prose that no cell varies, which is why it can be
# asserted literally at all. The cost is that the prose is pinned in a test; it
# lives in one string, so a copy edit is one edit.
_CHAPTER_TITLE = "Scope, Method and Caveats"
_COVERED_HEADING = "What this audit covered"
_OMITTED_HEADING = "Sections omitted from this report"
_FOOTER = re.compile(r"Page \d+/\d+|TalkingToad SEO Audit - \d{4}-\d{2}-\d{2}")

# Bullets whose value is a date or a version and so cannot be asserted
# literally; the label still must appear, and exactly once.
_VOLATILE = ("Crawl date", "Scoring model")


def _covered_bullets(text: str) -> list[str]:
    """The complete bullet list of the "What this audit covered" block.

    Split on " - " within the block only. Splitting the whole chapter that way
    glues each heading onto the last bullet above it, and one bullet further
    down contains " - " in its own prose ("Off-site authority - backlinks,
    ..."); inside this block no bullet value does.
    """
    i = text.index(_COVERED_HEADING) + len(_COVERED_HEADING)
    j = text.index(_OMITTED_HEADING, i)
    out = []
    for part in (b.strip() for b in text[i:j].split(" - ")):
        if not part:
            continue
        label = part.split(":", 1)[0].strip()
        out.append(label if label in _VOLATILE else part)
    return out


def _chapter_outside_covered(text: str) -> str:
    """The caveats chapter to the end of the document, minus those bullets."""
    a = text.index(_CHAPTER_TITLE)
    cut = text.index(_COVERED_HEADING, a) + len(_COVERED_HEADING)
    resume = text.index(_OMITTED_HEADING, cut)
    region = text[a:cut] + " <<COVERED BLOCK>> " + text[resume:]
    return " ".join(_FOOTER.sub(" ", region).split())


# Measured from the rendered PDF and identical in every cell of the grid
# below. A wrong character here reddens on the unmutated code.
_OUTSIDE = (
    "Scope, Method and Caveats What this audit covered <<COVERED "
    "BLOCK>> Sections omitted from this report - Search Performance and"
    " Priority Pages were omitted: no Search Console or GA4 data was "
    "supplied for this site, so pages could not be ranked by what they "
    "earn. This is missing data, not a finding of no traffic. - Image "
    "Health was omitted: no images were collected during this crawl. "
    "This is not a statement that the site's images are fine. - "
    "Systemic Defects and Site Hygiene were omitted: prevalence could "
    "not be computed for this crawl. What this audit did not check - "
    "Off-site authority - backlinks, referring domains and directory "
    "listings. Search Console link data was not supplied for this site,"
    " and third-party authority scores need a commercial index "
    "TalkingToad does not license. - Core Web Vitals and real-user "
    "performance. Page weight and image size are measured; loading "
    "behaviour in a real browser is not. - Server logs, hosting "
    "configuration and CDN behaviour. - CMS and plugin configuration. "
    "TalkingToad reads only what the site serves publicly; it never "
    "signs in to WordPress during a scan. - WCAG conformance. Several "
    "accessibility signals are checked, but this is not an "
    "accessibility audit and must not be presented as one. - Anything "
    "behind a login, and any page excluded by robots.txt. What the "
    "scores mean - Health Score: per-page quality, averaged across the "
    "site. - Agent Health Score: how readable the site is to AI "
    "assistants and answer engines. - Site Hygiene: breadth - how much "
    "of the indexable estate is touched by widespread defects. A site "
    "can score well on Health and poorly on Hygiene. - Citability "
    "grade: how quotable a page is likely to be to an answer engine. - "
    "All of these are prioritisation aids. None of them forecasts "
    "rankings, traffic, enquiries or revenue. Disclaimer: TalkingToad "
    "is an automated tool. Please verify critical findings manually."
)


async def _outside(robots, sitemap) -> str:
    job = _job()
    data = await generate_pdf_report(job=job, issues=[],
                                     summary=_summary(robots, sitemap),
                                     all_issues=[])
    text = " ".join(" ".join((p.extract_text() or "").split())
                    for p in pypdf.PdfReader(io.BytesIO(data)).pages)
    return _chapter_outside_covered(text)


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
    36 cells, so a claim outside the block is caught wherever it is false.

    Two things it still cannot see, both deliberate. A claim under a label that
    is neither of these two, printed outside the block: `_LINE` names the two
    labels on purpose, since gate 23 showed that widening a label pattern only
    moves its boundary, and inside the block the bullet comparison already
    covers any label -- which is where a third discovery fact would be added.
    And a duplicate, because this is a set; duplication inside the covered
    block is the bullet comparison's job, and anywhere else in the chapter
    `TestNothingElseInTheChapterMakesADiscoveryClaim` pins the text, so a
    repeat of even a TRUE claim is a change to that string.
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
    """The caveats chapter outside the covered block, as one text, every cell.

    Two rounds found holes here, and both were holes in the WINDOW rather than
    in the comparison. Gate 26: the whole-document oracle is a pattern over two
    labels and two claim words, so "XML sitemap: present" emitted after the
    omissions block passed all 57 tests and told a /scan-page reader something
    nothing had measured. Gate 27: pinning the two blocks below the covered one
    left the chapter's two ends unpinned -- the gap above the covered heading,
    and the "What the scores mean" list below, which was only a bound -- and
    four mutants printing a false claim in those regions were green across all
    115 tests.

    So the window is now the whole region, title to end of document, with the
    covered block's bullets replaced by a marker and page footers removed. An
    insertion anywhere in it changes the string: any label, any wording, any
    claim, duplicate or not, inside a block or between two of them.

    What is still outside every oracle in this file: a discovery claim printed
    BEFORE the caveats chapter, in wording `_LINE`'s two labels and two claim
    words do not match. Nothing emits discovery facts earlier in the document,
    and a third discovery fact would be added to the covered block, where the
    bullet comparison covers any label.
    """

    @pytest.mark.parametrize(
        "name,robots,sitemap,expected_tail",
        _STATES, ids=[c[0] for c in _STATES])
    @pytest.mark.asyncio
    async def test_the_rest_of_the_chapter_is_unchanged(
            self, name, robots, sitemap, expected_tail):
        assert await _outside(robots, sitemap) == _OUTSIDE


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
