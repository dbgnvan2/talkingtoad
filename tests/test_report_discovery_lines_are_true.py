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
shape of the two facts, in both job shapes, within its own window. One compares the SET of (label,
claim) pairs for these two labels over the whole document. One compares the
complete list of bullets inside the "What this audit covered" block. One
compares the rest of the caveats chapter -- the chapter title to the end of the
document, with the covered block's own bullets replaced by a marker -- as a
single pinned string.

Ten rounds of external review rejected ten descriptions of that coverage,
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
8. The fix for that pinned the chapter as one text, title to end of document,
   and called it the whole region. One string is one RENDERING. Every cell
   rendered the same job, so every conditional branch of the chapter stood in
   the same state in all 36 cells, and four mutants emitting a false claim
   under `if performance:`, a measured `web_vitals`, `offsite` or `if limits:`
   were green across all 115.
9. The fix for that was the two job shapes, described as covering any claim
   conditional on a single branch. The conditions NEST: the three coverage
   notes are each their own `if` inside the Limits block, and a claim appended
   under one of them rendered in neither shape -- three more mutants at 0 of
   223. The same sentence also had the omissions block backwards; it is
   rendered in "plain" and absent in "rich", the opposite way round from every
   other branch.
10. The fix for that reached the three arms that cost nothing and stated the
   rest as limits -- and wrote that none of them is reachable from a correct
   implementation. All three are. `crawl.py:3468` sets `performance_failed`
   whenever the priority read raises, fresh priority data takes the not-stale
   arm, and a job predating the `scoring_model_version` column takes the
   absent arm; gate 30 rendered each one through the real
   `generate_pdf_report`. Declaring a hole is not the same as declaring it
   harmless, and the sentence told a maintainer not to bother closing the
   three most reachable states in the chapter. It also counted a combination
   across conditions as a fourth arm, which its own preceding clause excluded,
   and named one -- `if performance and not offsite:` -- that is not in the
   function at all.

The lesson, which is the reason this docstring is long: a pattern-shaped oracle
is a closed world one level up, an enumerating oracle is only as closed as its
enumeration, an oracle is only as wide as its window -- the far end included --
and a pinned text is only as wide as the states that render it. Each round of
narrowing was correct about the hole it had just closed and wrong about the one
it opened. What moves it forward is never a better sentence but removing the
choice: every oracle over the same generated grid, the chapter pinned as ONE
text rather than as a list of blocks a later edit can leave a gap between, the
job shape made part of the cell, which renders one more level of the chapter's
branch tree per axis value rather than all of it, and the arms neither shape
reaches stated as limits in the class docstrings instead of described as
covered -- and, once stated, described by what the product can actually
produce, since "unreachable" is a claim about the product and not about the
test.

Measured at the file's 223 tests, in a `git archive HEAD` copy, in one pass.
Every mutant any of the ten rounds produced is red, and every figure is the
mutation its own line names: gate 26 rejected two figures for being attached to
neighbouring mutants, gate 27 a third for naming a narrower body than the one
measured, and gate 28 a fourth for a number that belonged to a neighbouring
row.

    112  the pre-fix code restored verbatim
     82  the field read but the wrapper guarded
     73  the loop collapsed, both labels reporting the robots.txt fact
     72  a third line `llms.txt: found`, unconditional
     40  every discovery line twice
     72  a third label carrying punctuation
     72  a third label claiming in other words (`llms.txt: present`)
     48  a third line only when robots.txt is unmeasured
     64  either fact measured emits both lines
     56  an extra claim INSIDE the covered block, in the cells where exactly
         one of the two facts is measured
     56  the same claim AFTER the omissions block, same wording, same cells
     36  the same, worded "XML sitemap: present", on any unmeasured sitemap
         wrapper
     12  a claim after the omissions block contradicting the block above it
     81  a `None` WRAPPER, present or absent, read as "not found"
    131  the guard dropped altogether: every shape emits a line and every
         unmeasured fact reads "not found"
     44  only a present literal-`None` wrapper read as "not found"
     66  `summary.get(key, {})`, raising AttributeError into a 500
     36  a false claim printed between the chapter title and the covered heading
     36  the same below the "What the scores mean" list
     12  a duplicate of a TRUE claim below that list
     72  a third label below that list
     36  a false claim inside the Data sources block (`if performance:`)
     66  a false claim on the measured-`web_vitals` branch
     36  a false claim on the `offsite` branch
     36  a false claim inside the Limits block (`if limits:`)
     36  a false claim under `if _orphan_note:`
     36  a false claim under `if _sitemap_note:`
     36  a false claim under `if _analysis_note:`

The last three rows are round 9's probes -- the conditions nested inside the
Limits block, each its own `if` -- and the four above them round 8's, one for
each kind of block the job shape switches. The four before those are round 7's,
and round 6's two were green at 57. All of them were green until the window and
then the grid reached the state that renders them. Of the ten rounds, six found a hole in
what an oracle ran over, three -- rounds 1, 2 and 6 -- found one in how it
compared (a set deduplicates, and a pattern over two labels and two claim words
does not match a third wording), and round 10 found no oracle hole at all: the
grid was already correct, and what was wrong was the claim that the three arms
it does not render are unreachable.

What a figure here does and does not respond to, since four rounds have been
rejected over these numbers. Widening the window does not move a figure for a
mutation the window could not see: round 7's own commit message said four
figures "moved with the wider window", and re-measuring those four bodies at
the previous commit gave the same numbers. Adding fixture data does not move
one either -- round 9's enriched rich job left all 25 earlier figures
unchanged. What moves a figure is the cell count (the job axis doubled every
row that was already red, and turned four 0s into 36s and a 66) or a corrected
mutant body. Publish a figure at the scope it was measured at, for the body the
row names.

Spec: docs/functional-specification.md section 4.50
"""
from __future__ import annotations

import io
import re
from datetime import datetime, timezone

import pypdf
import pytest

from api.models.job import CrawlJob
from api.services.prevalence import Prevalence
from api.services.report_generator import generate_pdf_report

TARGET = "https://e.test"
_ABSENT = object()


# ---------------------------------------------------------------------------
# The two job shapes.
#
# Gate 28's hole, and the second axis that closes it. Every cell below used to
# render the same job: no performance data, no images, no prevalence, no
# off-site data, no web vitals, no WordPress audit and no filter note. Each of
# those switches a branch inside `_render_caveats_section`, so the pinned
# chapter text only ever covered one rendering of it, and a false discovery
# claim emitted under `if performance:` was invisible: the gate measured
# `_para("- XML sitemap: present")` under that branch at 0 of 115 while a
# performance job's PDF printed it for an unmeasured sitemap.
#
# So the job shape is part of the cell, and each shape carries its own pinned
# string because one string cannot describe both. "plain" is the chapter a job
# with no optional data produces -- the /scan-page shape this section exists
# for. "rich" turns on every conditional branch that data can switch: the
# Limits block and the three coverage notes nested inside it, the Data sources
# block, and the measured wording of all three conditional "did not check"
# caveats. It also removes the omissions block, whose polarity runs the other
# way -- that block is rendered in "plain" and absent in "rich", so between the
# two shapes it is covered in both states. Which arms neither shape renders is
# stated in `TestNothingElseInTheChapterMakesADiscoveryClaim`'s docstring, in
# full.
# ---------------------------------------------------------------------------

def _plain_job() -> CrawlJob:
    return CrawlJob(job_id="discovery-job", target_url=TARGET,
                    status="complete",
                    started_at=datetime(2026, 12, 1, tzinfo=timezone.utc))


def _rich_job() -> CrawlJob:
    """Every job-side caveats branch on, including the ones nested in a block.

    The first four switch a block or swap a caveat's wording. The last three
    are conditions nested INSIDE the Limits block -- each coverage note is its
    own `if` -- which gate 29 measured as a hole: a claim appended under one of
    them rendered in neither job shape. They cost no cells, only fixture data.
    """
    return CrawlJob(job_id="discovery-job-rich", target_url=TARGET,
                    status="complete",
                    started_at=datetime(2026, 12, 1, tzinfo=timezone.utc),
                    images_seen_total=40, images_collected=12,
                    web_vitals={"rows": [{"url": f"{TARGET}/"}], "requested": 5},
                    wp_audit={"plugins_total": 7},
                    orphan_detection={"status": "skipped_truncated",
                                      "pages_analysed": 4,
                                      "pages_out_of_scope": 11},
                    sitemap_coverage={"declared": 10, "crawled": 4,
                                      "not_crawled": 6,
                                      "reasons": {"/a": "not_reached",
                                                  "/b": "not_reached",
                                                  "/c": "not_reached",
                                                  "/d": "admin_path",
                                                  "/e": "admin_path",
                                                  "/f": "robots_blocked"}},
                    analysis_coverage={"mode": "partial",
                                       "categories_checked": ["metadata",
                                                              "headings"],
                                       "categories_unchecked": ["images",
                                                                "links"]})


_PREVALENCE = [Prevalence(code="TITLE_MISSING", human_description="Missing title",
                          category="metadata", severity="critical", impact=9,
                          pages_affected=3, indexable_pages=4, share=0.75,
                          tier="site_wide", tier_label="Site-wide",
                          tier_weight=3)]

# Every argument-side caveats branch on. `prevalence` has to be real
# `Prevalence` rows rather than dicts: the dashboard section calls
# `site_hygiene_score` on them before the caveats chapter is reached.
_RICH_KWARGS = dict(
    performance={"source": "Search Console + GA4", "periods": ["2026-10"],
                 "is_stale": True, "data_age_days": 45},
    image_summary={"total_images": 12},
    prevalence=_PREVALENCE,
    offsite={"referring_domains": 4},
    filter_note="This report shows the filtered list.",
)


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


async def _text(shape: str, robots, sitemap) -> str:
    """The whole rendered PDF as one line of text, for the given job shape."""
    job = _rich_job() if shape == "rich" else _plain_job()
    kwargs = _RICH_KWARGS if shape == "rich" else {}
    data = await generate_pdf_report(job=job, issues=[],
                                     summary=_summary(robots, sitemap),
                                     all_issues=[], **kwargs)
    return " ".join(" ".join((p.extract_text() or "").split())
                    for p in pypdf.PdfReader(io.BytesIO(data)).pages)


# Matched as a pair rather than as a bare word. The first draft of this file
# asserted `"robots.txt" not in text`, which fails on the fixed code for a
# reason that has nothing to do with the defect: the caveats prose says "any
# page excluded by robots.txt" and the category table has a "Sitemap" row. A
# whole-document "not in" assertion over a common word tests the document, not
# the claim. "not found" is first in the alternation so it wins at the same
# position.
_LINE = re.compile(r"(robots\.txt|XML sitemap): (not found|found)")


async def _lines(robots=_ABSENT, sitemap=_ABSENT,
                 shape: str = "plain") -> set[tuple[str, str]]:
    """The discovery lines the reader actually gets, as (label, claim) pairs.

    A set, so a test states the whole claim the document makes about these two
    facts rather than checking one substring at a time. It is closed over the
    two labels and deduplicates, which is why the two text comparisons over the
    caveats chapter exist alongside it; see the module docstring.
    """
    return set(_LINE.findall(await _text(shape, robots, sitemap)))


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
# The closed oracles.
#
# The first attempt at this enumerated pairs matching `(<label>): (not
# found|found)`. Gate 23 found three third-party lines that pass it: a label
# carrying punctuation outside its character class ("llms.txt (beta) [draft]:
# found"), a line emitted only in a state the test did not render, and a line
# using a different claim word ("llms.txt: present"). A pattern-shaped oracle
# is a closed world one level up -- it sees the lines it was told to look for,
# which is the mistake it was written to fix.
#
# So the two comparisons below compare TEXT, not matches: the complete bullet
# list of the "What this audit covered" block, and the rest of the caveats
# chapter as one string. Any additional bullet is an extra element whatever its
# label, punctuation or vocabulary.
# ---------------------------------------------------------------------------

_CHAPTER_TITLE = "Scope, Method and Caveats"
_COVERED_HEADING = "What this audit covered"
# The covered block's bound. Three headings can follow it, and which ones do
# depends on the job: "Limits reached during this crawl" and "Sections omitted
# from this report" are conditional, "What this audit did not check" is not, so
# there is always a bound. A fourth block inserted here and not listed would be
# swallowed into the covered block, where the bullet comparison reddens -- the
# miss is loud, not silent.
_COVERED_ENDS = ("Limits reached during this crawl",
                 "Sections omitted from this report",
                 "What this audit did not check")
# Page footers repeat the run date and the page number, which an added line may
# legitimately move; nothing else in the pinned region varies with a cell.
_FOOTER = re.compile(r"Page \d+/\d+|TalkingToad SEO Audit - \d{4}-\d{2}-\d{2}")
# Bullets whose value is a date or a version and so cannot be asserted
# literally; the label still must appear, and exactly once.
_VOLATILE = ("Crawl date", "Scoring model")


def _covered_span(text: str) -> tuple[int, int, int]:
    """(chapter start, end of the covered heading, start of the next block).

    The chapter title is located by `rindex` BEFORE the covered heading, not by
    `index` from the start: three other sections carry the cross-reference "see
    Scope, Method and Caveats", and on a rich job the first occurrence of that
    string is in the off-site section, which would start the pinned region
    several chapters too early.
    """
    ci = text.index(_COVERED_HEADING)
    start = text.rindex(_CHAPTER_TITLE, 0, ci)
    cut = ci + len(_COVERED_HEADING)
    resume = min(text.index(e, cut) for e in _COVERED_ENDS if e in text[cut:])
    return start, cut, resume


def _covered_bullets(text: str) -> list[str]:
    """The complete bullet list of the "What this audit covered" block.

    Split on " - " within the block only. Splitting the whole chapter that way
    glues each heading onto the last bullet above it, and one bullet further
    down contains " - " in its own prose ("Off-site authority - backlinks,
    ..."); inside this block no bullet value does.
    """
    _start, cut, resume = _covered_span(text)
    out = []
    for part in (b.strip() for b in text[cut:resume].split(" - ")):
        if not part:
            continue
        label = part.split(":", 1)[0].strip()
        out.append(label if label in _VOLATILE else part)
    return out


def _chapter_outside_covered(text: str) -> str:
    """The caveats chapter to the end of the document, minus those bullets."""
    start, cut, resume = _covered_span(text)
    region = text[start:cut] + " <<COVERED BLOCK>> " + text[resume:]
    return " ".join(_FOOTER.sub(" ", region).split())


# Measured from the rendered PDF and identical in every discovery cell of the
# grid below, for each job shape. A wrong character here reddens on the
# unmutated code, which is how both strings were checked.
_OUTSIDE_PLAIN = (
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
_OUTSIDE_RICH = (
    "Scope, Method and Caveats What this audit covered <<COVERED "
    "BLOCK>> Limits reached during this crawl - Images: analysed 12 of "
    "40 distinct images found. - Orphaned pages: NOT CHECKED - the "
    "crawl stopped at its page limit, so the rest of the site was never"
    " fetched (4 analysed, 11 not fetched). A page linked only from an "
    "unfetched page cannot be told apart from an orphan, so no result "
    "is reported rather than a misleading one. - Sitemap: 4 of 10 "
    "declared URLs were fetched. 6 were not - 3 because the crawl did "
    "not reach them; 2 because admin paths are never crawled; 1 because"
    " robots.txt disallows them. Findings say nothing about the pages "
    "that were not fetched. - Analyses: this was a PARTIAL scan. These "
    "categories were not checked and report nothing: images, links. A "
    "category that did not run shows no findings, which is not the same"
    " as having none. The health score therefore covers 2 of 4 "
    "categories and is not comparable with a full scan of the same "
    "site. - This report shows the filtered list. What this audit did "
    "not check - Third-party authority scores, full backlink graphs and"
    " directory-listing consistency. Search Console's own link data IS "
    "included (see Off-Site Authority); the rest needs a commercial "
    "index TalkingToad does not license. - Core Web Vitals were "
    "measured, but only for the top 5 pages of the priority queue, and "
    "only where enough real-user data exists. The rest of the site is "
    "unmeasured. - Server logs, hosting configuration and CDN "
    "behaviour. - CMS configuration was read (see WordPress "
    "Configuration), but only what the plugin, theme and Site Health "
    "APIs expose. Plugin-internal state - whether a backup has ever "
    "run, how a security plugin is configured - has no generic API and "
    "was not inspected. - WCAG conformance. Several accessibility "
    "signals are checked, but this is not an accessibility audit and "
    "must not be presented as one. - Anything behind a login, and any "
    "page excluded by robots.txt. Data sources - Traffic figures: "
    "Search Console + GA4, covering 2026-10. These are first-party "
    "measurements, not estimates. - That data is 45 days old and "
    "describes a past period, not current traffic. What the scores mean"
    " - Health Score: per-page quality, averaged across the site. - "
    "Agent Health Score: how readable the site is to AI assistants and "
    "answer engines. - Site Hygiene: breadth - how much of the "
    "indexable estate is touched by widespread defects. A site can "
    "score well on Health and poorly on Hygiene. - Citability grade: "
    "how quotable a page is likely to be to an answer engine. - All of "
    "these are prioritisation aids. None of them forecasts rankings, "
    "traffic, enquiries or revenue. Disclaimer: TalkingToad is an "
    "automated tool. Please verify critical findings manually."
)
_OUTSIDE = {"plain": _OUTSIDE_PLAIN, "rich": _OUTSIDE_RICH}


async def _outside(shape, robots, sitemap) -> str:
    return _chapter_outside_covered(await _text(shape, robots, sitemap))


async def _bullets(shape, robots, sitemap) -> list[str]:
    return _covered_bullets(await _text(shape, robots, sitemap))


# The grid: every shape each fact's wrapper can arrive in, crossed with each
# other and with the two job shapes.
#
# This enumeration has been rejected three times for being narrower than its
# description, so it is built from the shapes themselves rather than from a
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
# Gate 28 rejected the grid's own completeness: every cell rendered the same
# job, so every optional branch of the caveats chapter was off in all 36 of
# them and a false claim emitted under one of those branches was invisible.
# Hence the job-shape axis above.
#
# Where each wrapper shape comes from, since "every shape the store can
# produce" is the kind of sentence this file has been rejected for. `get_summary`
# produces three of them on its normal path -- a dict whose `found` is `True`,
# `False` or `None` -- and the literal `None` on a fault path, when the
# discovery SELECT raises `aiosqlite.DatabaseError` and the wrapper is left at
# the `None` it was initialised to while both keys are written anyway. The
# key missing it also produces, which gate 29 corrected: `get_summary` returns
# the bare `{}` for a job id it cannot find (api/services/sqlite_store.py), and
# in that summary both keys are absent. An empty dict in one key's place is the
# one shape no store path emits; it is here because this function takes a plain
# dict from any caller, and because the fixture of every other report test
# omits both keys. So the claim covers what the store emits as well as what the
# function can be CALLED with.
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
    (f"{job}-r-{rname}+s-{sname}", job, rwrap, swrap,
     [b for b in (rbullet, sbullet) if b is not None])
    for job in ("plain", "rich")
    for rname, (rwrap, rbullet) in _R_SHAPES.items()
    for sname, (swrap, sbullet) in _S_SHAPES.items()
]

# The covered block's non-discovery bullets, which neither job shape changes.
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
    72 cells, so a claim outside the block is caught wherever it is false.

    Two things it still cannot see, both deliberate. A claim under a label that
    is neither of these two, printed outside the chapter: `_LINE` names the two
    labels on purpose, since gate 23 showed that widening a label pattern only
    moves its boundary, and inside the chapter the two text comparisons already
    cover any label -- and the covered block is where a third discovery fact
    would be added. And a duplicate, because this is a set; duplication inside
    the covered block is the bullet comparison's job, and anywhere else in the
    chapter `TestNothingElseInTheChapterMakesADiscoveryClaim` pins the text, so
    a repeat of even a TRUE claim is a change to that string.
    """

    @pytest.mark.parametrize(
        "name,job,robots,sitemap,expected_tail",
        _STATES, ids=[c[0] for c in _STATES])
    @pytest.mark.asyncio
    async def test_no_other_claim_about_these_two_facts_appears(
            self, name, job, robots, sitemap, expected_tail):
        expected = {(b.split(": ", 1)[0], b.split(": ", 1)[1])
                    for b in expected_tail}
        assert await _lines(robots, sitemap, shape=job) == expected


class TestNothingElseInTheChapterMakesADiscoveryClaim:
    """The caveats chapter outside the covered block, as one text, every cell.

    Three rounds found holes here, and all three were holes in the WINDOW
    rather than in the comparison. Gate 26: the whole-document oracle is a
    pattern over two labels and two claim words, so "XML sitemap: present"
    emitted after the omissions block passed all 57 tests and told a
    /scan-page reader something nothing had measured. Gate 27: pinning the two
    blocks below the covered one left the chapter's two ends unpinned -- the gap
    above the covered heading, and the "What the scores mean" list below, which
    was only a bound -- and four mutants printing a false claim in those regions
    were green across all 115 tests. Gate 28: every cell rendered the same job,
    so the chapter's optional blocks were all absent and a claim emitted under
    one of them -- `if performance:`, a measured `web_vitals`, a present
    `wp_audit`, `offsite`, `limits` -- was green across all 115 too.

    So the window is the whole region, title to end of document, with the
    covered block's bullets replaced by a marker and page footers removed; and
    the cell carries the job shape, so each of those branches is rendered in
    half the cells and absent in the other half. An insertion anywhere in the
    region changes the string: any label, any wording, any claim, duplicate or
    not, inside a block or between two of them.

    What is still outside every oracle in this file, in full:

    - a discovery claim printed BEFORE the caveats chapter, either in wording
      `_LINE`'s two labels and two claim words do not match, or duplicating a
      claim the chapter already makes truthfully, since `_LINE` is a set.
      Nothing emits discovery facts earlier in the document, and a third
      discovery fact would be added to the covered block, where the bullet
      comparison covers any label;
    - a claim emitted only on an ARM of a condition that neither shape takes.
      Two shapes fix two values per condition, which is every arm of a plain
      `if` and of the omissions block (rendered in "plain", absent in "rich"),
      but not a third state and not a combination across conditions. THREE such
      arms are measured at 0 of 223, and all three are reachable from a correct
      implementation -- gate 30 rendered each one through the real
      `generate_pdf_report` from a state the product writes -- so a false claim
      planted in any of them reaches real readers with this file green:
      `if performance_failed:`, which `api/routers/crawl.py:3468` sets whenever
      the priority read raises and `report_generator.py:1014` branches on; the
      not-stale arm of Data sources, which any job with fresh priority data
      takes (`api/services/page_priority.py:366`); and the
      absent-`scoring_model_version` arm of the covered block, which a job
      written before that column existed takes (`api/models/job.py:118-120`).
      Closing them means one more pinned string per shape added, which is the
      trade this file has already made twice. An earlier draft of this bullet
      listed `if performance and not offsite:` as a fourth arm; it is not a
      branch of the function at all, and a combination across conditions is the
      case the sentence above already excludes. No instance of that case is
      known here, and the pairs these conditions can form are not enumerated;
    - the two values `_VOLATILE` reduces to labels, and the page footers and run
      date `_FOOTER` strips, since a cell may legitimately move those;
    - a bullet value in the covered block that itself contains the `" - "`
      separator the extractor splits that block on, which nothing the function
      renders does. That one is a false-red risk, not a false-green one.
    """

    @pytest.mark.parametrize(
        "name,job,robots,sitemap,expected_tail",
        _STATES, ids=[c[0] for c in _STATES])
    @pytest.mark.asyncio
    async def test_the_rest_of_the_chapter_is_unchanged(
            self, name, job, robots, sitemap, expected_tail):
        assert await _outside(job, robots, sitemap) == _OUTSIDE[job]


class TestTheCoveredBlockHoldsExactlyTheseBullets:
    """Every bullet in the block, in every cell of the grid.

    Not "every pair matching a phrase shape" but the complete list, so a
    bullet under any label, with any punctuation, making any claim in any
    wording shows up as an extra element. The cells are generated from the
    wrapper shapes and the two job shapes rather than chosen, so there is no
    sample to have picked badly.

    Two limits, both deliberate, and neither is covered by this class. The
    window starts at the block heading, so a bullet printed OUTSIDE the block
    is invisible here -- `TestNothingElseInTheChapterMakesADiscoveryClaim` and
    `TestTheWholeDocumentCarriesOnlyTheseClaims` run over the same cells for
    exactly that reason, and their docstrings state what THEY cannot see. And
    `_VOLATILE` reduces the `Crawl date` and `Scoring model` bullets to their
    labels, so those two are the only bullets in the block whose VALUE nothing
    here checks.
    """

    @pytest.mark.parametrize(
        "name,job,robots,sitemap,expected_tail",
        _STATES, ids=[s[0] for s in _STATES])
    @pytest.mark.asyncio
    async def test_the_block_holds_exactly_the_expected_bullets(
            self, name, job, robots, sitemap, expected_tail):
        assert await _bullets(job, robots, sitemap) == _FIXED + expected_tail

    @pytest.mark.asyncio
    async def test_the_extractor_finds_the_block_at_all(self):
        """Guards the guard: a parse that silently returned [] would make every
        case above pass in the "not measured" states and fail loudly nowhere."""
        assert await _bullets("plain", {"found": True, "rules": []},
                              {"found": True, "url": None,
                               "url_count": 0}) != []
