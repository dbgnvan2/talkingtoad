"""The PDF report's per-section builders, and the order they run in.

Spec: docs/pending/2026-11-30_phase9-decomposition.md §5 (item 9.3, B5)

`generate_pdf_report` was 623 lines: nine sections already extracted as
`_render_*` functions and nine still inline. The nine inline ones are now
functions too, and the orchestrator is a call list of eighteen. (The module has
a tenth pre-existing renderer, `_render_issue_evidence`; the orchestrator never
calls it -- the detailed-issues section does.) `tests/test_report_output_survives_refactor.py` pins the rendered
text against a golden snapshot; this file pins what a per-section split can
break without changing any single section's content:

1. **Section order is the call order.** fpdf appends pages, so the sequence of
   calls IS the order of the document. `_ALL_CHAPTERS` records it, and is
   itself checked against every `chapter_title()` the module can emit -- an
   order assertion over a list is blind to a section the list omits.

2. **Which sections are unconditional.** Title, AI Readiness, Scope &
   Caveats and the disclaimer render for every job, including a clean one with
   no issues at all. That is E7.4: a reader who cannot see what was NOT
   checked assumes the audit was complete, so a section acquiring a guard by
   accident is the defect class this whole programme exists to remove. The
   `minimal` case here is a job with one key in its summary and nothing else.

3. **Two sections read data the filtered list cannot reach.** The llms.txt
   verdict reads `_all_issues`, not `issues` (F1) -- it is a fact about the
   site, not a row in a list, and reading the filtered list made it state the
   opposite of the truth. The detailed-issues section renders each group's own
   representative issue; an earlier version passed a variable that had leaked
   out of the checklist loop above it, which was in scope, raised nothing, and
   rendered another issue's evidence.

WHAT THIS DOES NOT COVER. The order fixture opens every chapter but Page
Blueprints (see `_FIXTURE_OMITS`), but opening a chapter is not testing its
body: Off-Site Authority's joins are `tests/test_offsite.py`, blueprints are
`tests/test_blueprints.py`, and the WordPress audit body is
`tests/test_wp_audit.py`. Those sections were already extracted before this
item and are unchanged by it.
"""
from __future__ import annotations

import ast
import inspect
import io
import re
from datetime import datetime, timezone

import pypdf
import pytest

from api.models.issue import Issue
from api.models.job import CrawlJob
from api.services import report_generator as RG
from api.services.prevalence import Prevalence
from api.services.report_generator import generate_pdf_report

TARGET = "https://example.com"

_ROWS = (
    ("metadata", "TITLE_MISSING", "critical"),
    ("heading", "H1_MISSING", "warning"),
    ("ai_readiness", "LLMS_TXT_MISSING", "info"),
)

# Every chapter heading this file knows about, in the order the document must
# put them. Measured, not guessed: a section that moves, disappears or gains a
# guard changes this sequence.
#
# These are matched as the FIRST LINE OF A PAGE, never as a substring of the
# document. The first version of this file searched the whole text, and three
# of its assertions failed -- correctly. The Scope & Caveats section NAMES each
# section it omitted ("Systemic Defects and Site Hygiene were omitted:
# prevalence could not be computed"), so a heading appears in the prose exactly
# when the section is absent. Substring matching cannot tell a rendered section
# from a disclosed omission, which is the distinction E7.4 is about.
# Every chapter the report can open, in the orchestrator's call order. The list
# is checked against the module itself by AST in TestTheChapterListIsComplete,
# because an order assertion over a hand-written list cannot see a section the
# list forgot -- and this list forgot two of them until gate 14 asked.
_ALL_CHAPTERS = [
    "TalkingToad",                      # the cover; not a chapter_title() call
    "Executive Summary",
    "Dashboard Summary",
    "Search Performance",
    "Core Web Vitals",
    "Off-Site Authority",
    "Priority Pages",
    "Top 10 Pages to Fix First",
    "Systemic Defects",
    "Remediation Roadmap",
    "What to Do Next",
    "AI Readiness: llms.txt Status",
    "Image Health Summary",
    "Proposed Page Copy",
    "WordPress Configuration",
    "Scope, Method and Caveats",
]

# What _everything() deliberately does not opt into. Page Blueprints needs an
# approved draft on the job AND include_blueprints=True -- two gates, one of
# them a human approval -- and tests/test_blueprints.py owns that path. Declared
# here rather than left out of _ALL_CHAPTERS, so the omission is a statement a
# test can falsify.
_FIXTURE_OMITS = ["Proposed Page Copy"]

_EXPECTED_ORDER = [c for c in _ALL_CHAPTERS if c not in _FIXTURE_OMITS]

# Rendered for every job, however empty. See E7.4 in the module docstring.
# Dashboard Summary is here because its figures are the audit's headline: a
# clean site still has a health score, a page count and a zero in every
# category, and the zero is a measurement.
_UNCONDITIONAL = [
    "TalkingToad",
    "Dashboard Summary",
    "AI Readiness: llms.txt Status",
    "Scope, Method and Caveats",
]

_RUNNING_HEADER = re.compile(r"^TalkingToad SEO Audit - \d{4}-\d{2}-\d{2}$")
_FOOTER = re.compile(r"^Page \d+/\d+$")


def _job() -> CrawlJob:
    job = CrawlJob(job_id="fixed-job", target_url=TARGET, status="complete",
                   started_at=datetime(2026, 11, 1, tzinfo=timezone.utc))
    job.llms_txt_custom = "# llms.txt body"
    job.images_seen_total = 40
    job.images_collected = 7
    job.web_vitals = {"rows": [{"url": f"{TARGET}/a", "source": "FIELD",
                                "lcp_ms": 2400, "inp_ms": 180, "cls": 0.08,
                                "performance_score": 71,
                                "unavailable_reason": None}]}
    job.wp_audit = {"plugins_total": 22, "plugins_active": 19,
                    "plugins_inactive": 3, "pending_updates": [],
                    "inactive_plugins": [], "inactive_themes": [],
                    "site_health": [], "overlaps": [], "not_inspected": []}
    return job


def _issues(job: CrawlJob) -> list[Issue]:
    return [Issue(job_id=job.job_id, page_url=f"{TARGET}/p{n}", category=c,
                  severity=s, issue_code=code,
                  description=f"{code} description here",
                  human_description=f"Human {code}",
                  recommendation="Fix it.")
            for n, (c, code, s) in enumerate(_ROWS)]


def _summary() -> dict:
    return {"health_score": 72, "agent_health_score": 64, "pages_crawled": 12,
            "total_issues": len(_ROWS),
            "by_severity": {"critical": 1, "warning": 1, "info": 1},
            "by_category_scored": {c: 1 for c, _, _ in _ROWS}}


def _prevalence() -> list[Prevalence]:
    return [Prevalence(code="TITLE_MISSING", human_description="Missing titles",
                       category="metadata", severity="critical", impact=3,
                       pages_affected=9, indexable_pages=12, share=0.75,
                       tier="systemic", tier_label="Systemic", tier_weight=3)]


def _performance() -> dict:
    return {"source": "GSC", "periods": ["2026-11"], "total_impressions": 1000,
            "total_clicks": 40, "site_ctr": 0.04, "total_sessions": 300,
            "total_conversions": 7, "total_ai_referral_sessions": 11,
            "pages_with_data": 25,
            "top_by_impressions": [{"url": f"{TARGET}/a", "impressions": 500,
                "clicks": 20, "ctr": 0.04, "position": 8.1, "sessions": 100,
                "conversions": 3, "health_score": 61, "period": "2026-11"}]}


def _priority() -> list[dict]:
    return [{"priority_rank": 1, "url": f"{TARGET}/a", "bucket": "fix_first",
             "health_score": 61, "citability_grade": "C",
             "gsc": {"clicks": 20, "impressions": 500, "ctr": 0.04,
                     "position": 8.1, "conversions": 3}}]


def _offsite() -> dict:
    """Search Console Links data, enough to open the Off-Site Authority chapter.

    The joins (links to broken targets, orphaned authority) stay empty; this
    fixture exists so the full-report order assertion sees the chapter at all.
    """
    return {"referring_domains": 18, "total_external_links": 240,
            "links_to_broken_targets": [], "earned_authority_poor_health": [],
            "orphaned_authority": [], "top_linking_sites": []}


def _everything() -> dict:
    job = _job()
    issues = _issues(job)
    return dict(job=job, issues=issues, summary=_summary(),
                top_pages=[{"url": f"{TARGET}/a", "issue_count": 3, "score": 61,
                            "issue_counts": {"critical": 1, "warning": 2,
                                             "info": 0, "info_excluded": 4}}],
                image_summary={"total_images": 40, "image_health_score": 58,
                               "total_size_kb": 2048, "avg_load_time_ms": 610,
                               "by_format": {"jpeg": 20},
                               "by_issue": {"IMG_ALT_MISSING": 12}},
                top_images=[{"overall_score": 41.2, "filename": "hero.jpg",
                             "issues": ["IMG_ALT_MISSING", "IMG_OVERSIZED"]}],
                executive_summary="An executive summary paragraph.",
                performance=_performance(), priority_pages=_priority(),
                prevalence=_prevalence(), offsite=_offsite(), all_issues=issues)


def _text(data: bytes) -> str:
    return " ".join(" ".join((p.extract_text() or "").split())
                    for p in pypdf.PdfReader(io.BytesIO(data)).pages)


def _page_headings(data: bytes) -> list[str]:
    """The first real line of every page, running header and footer removed."""
    out = []
    for page in pypdf.PdfReader(io.BytesIO(data)).pages:
        lines = [line.strip() for line in (page.extract_text() or "").split("\n")
                 if line.strip()]
        lines = [line for line in lines
                 if not _RUNNING_HEADER.match(line) and not _FOOTER.match(line)]
        out.append(lines[0] if lines else "")
    return out


def _order(data: bytes) -> list[str]:
    """The known section headings, in the order the document opens them.

    Only pages that OPEN a section count, so a continuation page and a mention
    in the caveats prose are both excluded.
    """
    seen = []
    for heading in _page_headings(data):
        if heading in _EXPECTED_ORDER and heading not in seen:
            seen.append(heading)
    return seen


def _opens_a_section(data: bytes, heading: str) -> bool:
    return heading in _page_headings(data)


class TestTheChapterListIsComplete:
    """The order assertion is only as good as the list it compares against.

    `_EXPECTED_ORDER` omitted Off-Site Authority and Proposed Page Copy for the
    whole of this item: both are chapters the module opens, both were invisible
    to the order check, and a reorder involving either would have passed. A
    hand-written list of what the code does is a claim, so it gets a test.
    """

    def _literal_chapter_titles(self) -> set[str]:
        """Every string literal passed to pdf.chapter_title() in the module."""
        tree = ast.parse(inspect.getsource(RG))
        found = set()
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "chapter_title"
                    and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)):
                found.add(node.args[0].value)
        return found

    def test_the_module_opens_no_chapter_the_list_does_not_name(self):
        unlisted = self._literal_chapter_titles() - set(_ALL_CHAPTERS)
        assert not unlisted, (
            f"these chapters are rendered but absent from _ALL_CHAPTERS, so "
            f"the order assertion cannot see them: {sorted(unlisted)}")

    def test_the_list_names_no_chapter_the_module_cannot_open(self):
        # "TalkingToad" is the cover page, written without chapter_title().
        extra = set(_ALL_CHAPTERS) - self._literal_chapter_titles() - {"TalkingToad"}
        assert not extra, (
            f"_ALL_CHAPTERS names chapters the module never opens, so the "
            f"order assertion pins fiction: {sorted(extra)}")

    def test_the_detailed_issues_chapter_titles_are_the_only_dynamic_ones(self):
        """One dynamic chapter_title is expected; a second would escape the list.

        The detailed-issues section titles its chapters from the category name,
        so those headings cannot be literals. Any OTHER computed title would be
        a chapter neither test above can see.
        """
        tree = ast.parse(inspect.getsource(RG))
        dynamic = [node.lineno for node in ast.walk(tree)
                   if (isinstance(node, ast.Call)
                       and isinstance(node.func, ast.Attribute)
                       and node.func.attr == "chapter_title"
                       and node.args
                       and not isinstance(node.args[0], ast.Constant))]
        assert len(dynamic) == 1, (
            f"expected exactly one computed chapter title (detailed issues); "
            f"found {len(dynamic)} at lines {dynamic}")

    @pytest.mark.asyncio
    async def test_a_declared_omission_really_is_omitted(self):
        """_FIXTURE_OMITS is a claim about the fixture, so it is falsifiable.

        If one of these chapters starts rendering, _EXPECTED_ORDER silently
        stops matching the document and the reason is this stale declaration.
        """
        data = await generate_pdf_report(**_everything())
        rendered = [c for c in _FIXTURE_OMITS if _opens_a_section(data, c)]
        assert not rendered, (
            f"_FIXTURE_OMITS says the full fixture does not open these, but it "
            f"does: {rendered}. Move them into _EXPECTED_ORDER's coverage.")


# A chapter heading is 18pt (TalkingToadReport.chapter_title's default). Direct
# set_font calls in the module run 8..14 for body text and sub-labels, and 24
# and 48 on the cover. Nothing sits between 15 and 23, so 15 is the lowest
# threshold that separates "a heading" from "emphasised body text" without
# guessing -- measured, not chosen.
_HEADING_PT = 15

# The one function allowed to draw a heading-sized font itself. The cover has no
# chapter title: it is the title.
_HAND_DRAWN_HEADING_IS_ALLOWED_IN = {"_render_title_page"}


class TestEveryChapterGoesThroughChapterTitle:
    """The invariant behind all three completeness checks, which they assumed.

    Those checks read `chapter_title()` calls, the orchestrator's call list, and
    the pages of two fixtures. Each one is satisfiable by a chapter that avoids
    it. Gate 16 found the combination that avoids all of them: a page and a
    heading drawn with set_font + multi_cell INSIDE `_render_blueprints_section`
    -- the one section no fixture here enumerates, because blueprints need a
    human-approved draft. Full suite green while the report grew a chapter.
    Gate 15 had found two cousins of it (a heading on an existing page, a
    chapter behind data no fixture supplies) and the answer each time was
    another fixture, which is the wrong shape of answer: a fixture can only see
    what it renders.

    This is a property of the module instead. Every heading-sized font in
    report_generator.py is drawn by `chapter_title`, which is the method the
    chapter-list test reads, so a chapter cannot exist without appearing there.
    The cover is the stated exception.

    WHAT IT DOES NOT CATCH. A heading set at 14pt or below passes, because 14 is
    in live use for sub-labels and excluding it would redden on correct code.
    So this closes the shape of every evasion found so far -- all of them used
    16 -- and not the whole class. Said plainly because the previous three
    attempts at this each claimed more than they measured.
    """

    def _heading_fonts(self) -> list[tuple[int, int, str]]:
        """(line, size, enclosing function) for every set_font >= _HEADING_PT."""
        tree = ast.parse(inspect.getsource(RG))
        owner: dict[int, str] = {}
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for line in range(node.lineno, node.end_lineno + 1):
                    owner.setdefault(line, node.name)
        found = []
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "set_font"):
                for arg in list(node.args) + [kw.value for kw in node.keywords]:
                    if (isinstance(arg, ast.Constant)
                            and isinstance(arg.value, int)
                            and arg.value >= _HEADING_PT):
                        found.append((node.lineno, arg.value, owner.get(node.lineno, "<module>")))
        return found

    def test_no_section_draws_its_own_heading(self):
        stray = [(line, size, fn) for line, size, fn in self._heading_fonts()
                 if fn not in _HAND_DRAWN_HEADING_IS_ALLOWED_IN]
        assert not stray, (
            f"heading-sized text drawn outside chapter_title(): {stray}. A "
            f"chapter drawn this way is invisible to every completeness test "
            f"here. Call pdf.chapter_title(...) and add the heading to "
            f"_ALL_CHAPTERS, or -- if this really is not a heading -- set it "
            f"below {_HEADING_PT}pt.")

    def test_the_exception_is_still_needed(self):
        """A stale allowance is as bad as a missing check (P6)."""
        drawn_in = {fn for _, _, fn in self._heading_fonts()}
        unused = _HAND_DRAWN_HEADING_IS_ALLOWED_IN - drawn_in
        assert not unused, (
            f"these functions are allowed to draw their own heading and no "
            f"longer do: {sorted(unused)}. Remove the allowance.")

    def test_the_threshold_still_separates_headings_from_body_text(self):
        """_HEADING_PT is justified by a gap in the sizes actually used.

        If a legitimate 15-17pt sub-label ever appears, the threshold stops
        meaning what the docstring says and this test is where that is noticed,
        rather than in a false failure someone silences.
        """
        tree = ast.parse(inspect.getsource(RG))
        sizes = {arg.value
                 for node in ast.walk(tree)
                 if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Attribute)
                 and node.func.attr == "set_font"
                 for arg in list(node.args) + [kw.value for kw in node.keywords]
                 if isinstance(arg, ast.Constant) and isinstance(arg.value, int)}
        assert not {s for s in sizes if 15 <= s <= 23}, (
            f"a font size between 15 and 23 is now in use ({sorted(sizes)}); "
            f"chapter_title's own size is 18, so the gap that makes "
            f"_HEADING_PT meaningful has closed. Re-justify it.")


class TestSectionOrderIsTheCallOrder:
    @pytest.mark.asyncio
    async def test_a_full_report_presents_the_sections_in_order(self):
        assert _order(await generate_pdf_report(**_everything())) == _EXPECTED_ORDER

    def test_the_orchestrator_calls_its_renderers_in_that_order(self):
        """Pin the call sequence, so a reorder is diagnosed and not just seen.

        The sections already extracted before this item are in the list too:
        the order of the whole document is one decision, and splitting it
        across "the old ones" and "the new ones" is how a reorder gets
        through.

        EVERY bare-name call is pinned, not just the ones named `_render_*`.
        The first version filtered on that prefix, and gate 15 walked through
        the gap: a renderer called `_site_hygiene_section`, called from this
        orchestrator, added a whole chapter to the document with the full suite
        still green. A filter on the naming convention tests the convention,
        not the call list. `getattr` is excluded because the three calls here
        read `job` attributes, not because getattr cannot draw: gate 16 showed
        a renderer dispatched THROUGH getattr is invisible to this test, which
        is a real hole in it and is covered instead by
        TestEveryChapterGoesThroughChapterTitle, since whatever that renderer
        is reached by, its heading still has to go through chapter_title().
        Adding another exclusion here should be an argued decision, which is
        why the set is named and short.
        """
        tree = ast.parse(inspect.getsource(generate_pdf_report))
        called = [node.func.id for node in ast.walk(tree)
                  if isinstance(node, ast.Call)
                  and isinstance(node.func, ast.Name)
                  and node.func.id not in {"getattr"}]
        assert called == [
            "TalkingToadReport",
            "_render_title_page",
            "_render_executive_summary_section",
            "_render_dashboard_section",
            "_render_performance_section",
            "_render_web_vitals_section",
            "_render_offsite_section",
            "_render_priority_pages_section",
            "_render_top_pages_section",
            "_render_systemic_defects_section",
            "_render_roadmap_section",
            "_render_action_checklist_section",
            "_render_ai_readiness_section",
            "_render_image_health_section",
            "_render_detailed_issues_section",
            "_render_blueprints_section",
            "_render_wp_audit_section",
            "_render_caveats_section",
            "_render_disclaimer",
        ]

    @pytest.mark.asyncio
    async def test_the_full_report_is_exactly_these_pages(self):
        """A closed-world pin, because every other check here is open-world.

        `_order()` ignores a page-leading line it does not recognise, and the
        completeness tests above read `chapter_title()` calls and the
        orchestrator's call list. Gate 15 built a mutant that evades all three:
        a second chapter rendered INSIDE `_render_systemic_defects_section`,
        headed with set_font + multi_cell the way the cover page is, guarded on
        prevalence so the golden fixture never renders it. Nothing was red.

        Enumerating the pages closes that. The four non-chapter entries are a
        continuation page of the dashboard and the three detailed-issues
        categories this fixture supplies. If a legitimate change moves these,
        re-measure deliberately -- a page appearing or vanishing here is the
        signal, so do not relax the assertion to a count.
        """
        headings = _page_headings(await generate_pdf_report(**_everything()))
        assert headings == [
            "TalkingToad",
            "Executive Summary",
            "Dashboard Summary",
            "Rendering: 0",
            "Search Performance",
            "Core Web Vitals",
            "Off-Site Authority",
            "Priority Pages",
            "Top 10 Pages to Fix First",
            "Systemic Defects",
            "Remediation Roadmap",
            "What to Do Next",
            "AI Readiness: llms.txt Status",
            "Image Health Summary",
            "Ai Readiness Details",
            "Heading Details",
            "Metadata Details",
            "WordPress Configuration",
            "Scope, Method and Caveats",
        ], "the document's pages changed; see this test's docstring"

    @pytest.mark.asyncio
    async def test_the_disclaimer_is_last(self):
        body = _text(await generate_pdf_report(**_everything()))
        assert "Disclaimer: TalkingToad is an automated tool" in body
        assert body.index("Disclaimer: TalkingToad") > body.index(
            "Scope, Method and Caveats")


class TestTheUnconditionalSectionsStayUnconditional:
    """E7.4 — a missing section must never read as a pass."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("heading", _UNCONDITIONAL)
    async def test_an_empty_job_still_renders(self, heading):
        data = await generate_pdf_report(
            CrawlJob(job_id="fixed-job", target_url=TARGET), [],
            {"health_score": 100})
        assert _opens_a_section(data, heading), _page_headings(data)

    @pytest.mark.asyncio
    async def test_an_empty_job_renders_the_disclaimer(self):
        data = await generate_pdf_report(
            CrawlJob(job_id="fixed-job", target_url=TARGET), [],
            {"health_score": 100})
        assert "Disclaimer: TalkingToad is an automated tool" in _text(data)

    @pytest.mark.asyncio
    async def test_a_clean_site_says_found_rather_than_omitting_the_section(self):
        """The llms.txt verdict is a measurement, so it is stated either way."""
        data = await generate_pdf_report(
            CrawlJob(job_id="fixed-job", target_url=TARGET), [],
            {"health_score": 100})
        body = _text(data)
        assert "FOUND - A file exists at your root domain." in body


class TestTheConditionalSectionsAreAbsentWithoutData:
    """The converse: a section with nothing to say does not appear empty."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("key,heading", [
        ("executive_summary", "Executive Summary"),
        ("performance", "Search Performance"),
        ("priority_pages", "Priority Pages"),
        ("top_pages", "Top 10 Pages to Fix First"),
        ("prevalence", "Systemic Defects"),
        ("image_summary", "Image Health Summary"),
    ])
    async def test_dropping_its_data_drops_the_section(self, key, heading):
        kw = _everything()
        kw[key] = None
        assert not _opens_a_section(await generate_pdf_report(**kw), heading)

    @pytest.mark.asyncio
    async def test_no_issues_drops_the_checklist(self):
        kw = _everything() | {"issues": [], "all_issues": []}
        assert not _opens_a_section(await generate_pdf_report(**kw),
                                    "What to Do Next")

    @pytest.mark.asyncio
    async def test_an_omitted_section_is_named_in_the_caveats(self):
        """E7.4, and the reason this class cannot use substring matching.

        Dropping prevalence removes the Systemic Defects chapter AND adds a
        line to Scope & Caveats saying it was omitted and why. Both halves
        matter: the first version of this file asserted the heading was absent
        from the whole document and failed, because the disclosure contains
        it.
        """
        kw = _everything() | {"prevalence": None}
        data = await generate_pdf_report(**kw)
        assert not _opens_a_section(data, "Systemic Defects")
        assert "Systemic Defects and Site Hygiene were omitted" in _text(data)


class TestTheVerdictReadsTheUnfilteredSet:
    """F1 — hiding a row is presentational; deciding a fact from its absence
    is not."""

    @pytest.mark.asyncio
    async def test_llms_txt_missing_survives_an_empty_filtered_list(self):
        job = _job()
        unfiltered = [i for i in _issues(job)
                      if i.issue_code == "LLMS_TXT_MISSING"]
        data = await generate_pdf_report(job, [], _summary(),
                                         all_issues=unfiltered)
        assert "MISSING - No /llms.txt file was detected" in _text(data)

    @pytest.mark.asyncio
    async def test_the_filtered_list_alone_would_say_found(self):
        """The adversarial half: prove the test above is not vacuous.

        Same call with `all_issues` defaulting to the empty `issues` list must
        say FOUND -- so the assertion above is reading the unfiltered set and
        not something that is true either way.
        """
        data = await generate_pdf_report(_job(), [], _summary())
        assert "FOUND - A file exists at your root domain." in _text(data)


class TestEachGroupRendersItsOwnIssue:
    """The leaked-loop-variable bug, pinned.

    `_render_detailed_issues_section` renders a representative issue per
    group. An earlier version used a name left over from the checklist loop,
    which was in scope and rendered the wrong issue's description.
    """

    @pytest.mark.asyncio
    async def test_every_code_renders_its_own_description(self):
        job = _job()
        issues = _issues(job)
        body = _text(await generate_pdf_report(job, issues, _summary(),
                                               all_issues=issues))
        for _, code, _ in _ROWS:
            assert f"{code} description here" in body, code

    @pytest.mark.asyncio
    async def test_each_category_gets_its_own_chapter(self):
        job = _job()
        issues = _issues(job)
        body = _text(await generate_pdf_report(job, issues, _summary(),
                                               all_issues=issues))
        for category, _, _ in _ROWS:
            assert f"{category.replace('_', ' ').title()} Details" in body


class TestTheRenderersAreCallableOnTheirOwn:
    """A section builder that needs the orchestrator's locals is not extracted."""

    def _pdf(self):
        pdf = RG.TalkingToadReport()
        pdf.alias_nb_pages()
        return pdf

    def test_the_title_page_renders_alone(self):
        pdf = self._pdf()
        RG._render_title_page(pdf, _job())
        assert "SEO Audit Report" in _text(pdf.output())

    def test_the_dashboard_renders_alone(self):
        pdf = self._pdf()
        RG._render_dashboard_section(pdf, _summary(), None)
        assert "Dashboard Summary" in _text(pdf.output())

    def test_the_dashboard_explains_hygiene_only_with_prevalence(self):
        """The note naming the difference between the two scores travels with
        the second score, never on its own."""
        bare = self._pdf()
        RG._render_dashboard_section(bare, _summary(), None)
        assert "Site Hygiene" not in _text(bare.output())

        withprev = self._pdf()
        RG._render_dashboard_section(withprev, _summary(), _prevalence())
        body = _text(withprev.output())
        assert "Site Hygiene" in body
        assert "Health Score is per-page quality" in body

    def test_the_image_section_discloses_partial_coverage(self):
        pdf = self._pdf()
        RG._render_image_health_section(
            pdf, _job(), {"total_images": 40, "image_health_score": 58}, None)
        assert "analysed 7 of 40 distinct images found" in _text(pdf.output())

    def test_the_top_pages_subtitle_names_the_ordering_applied(self):
        """E3.3: with ledger data the ranking changes, so the subtitle must."""
        ranked = self._pdf()
        RG._render_top_pages_section(
            ranked, [{"url": f"{TARGET}/a", "issue_counts": {}}], _priority())
        assert "Ranked by traffic, conversions and page health" in _text(ranked.output())

        plain = self._pdf()
        RG._render_top_pages_section(
            plain, [{"url": f"{TARGET}/a", "issue_counts": {}}], None)
        body = _text(plain.output())
        assert "highest concentration of issues" in body
        assert "Ranked by traffic" not in body

    def test_the_executive_summary_is_absent_without_text(self):
        pdf = self._pdf()
        pdf.add_page()   # fpdf cannot output a document with no pages
        RG._render_executive_summary_section(pdf, None)
        assert "Executive Summary" not in _text(pdf.output())

    def test_the_disclaimer_renders_alone(self):
        pdf = self._pdf()
        pdf.add_page()
        RG._render_disclaimer(pdf)
        assert "Please verify critical findings manually" in _text(pdf.output())


class TestTheOrchestratorIsStillACallList:
    """B5's point was weight. A guard so the split does not silently re-grow."""

    def test_no_renderer_is_longer_than_the_function_it_replaced(self):
        tree = ast.parse(inspect.getsource(RG))
        sizes = {n.name: n.end_lineno - n.lineno + 1 for n in tree.body
                 if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        assert sizes
        worst = max(sizes.items(), key=lambda kv: kv[1])
        assert worst[1] <= 200, (
            f"{worst[0]} is {worst[1]} lines. generate_pdf_report was 623 "
            f"before this split; a renderer over ~200 is on its way back. "
            f"Split it or raise this bound deliberately. "
            f"Largest: {sorted(sizes.items(), key=lambda kv: -kv[1])[:5]}"
        )

    def test_the_orchestrator_body_is_calls_and_comments(self):
        body = ast.parse(inspect.getsource(generate_pdf_report)).body[0].body
        non_calls = [type(s).__name__ for s in body
                     if not isinstance(s, (ast.Expr, ast.Assign, ast.Return))]
        assert not non_calls, (
            f"generate_pdf_report contains {non_calls}. It is meant to be two "
            f"assignments, a list of renderer calls and a return -- a branch "
            f"or a loop here is work that belongs in a renderer."
        )
        assert len(body) <= 26, (
            f"generate_pdf_report has {len(body)} statements, which is more "
            f"than one per section plus setup."
        )
