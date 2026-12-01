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
import sys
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


def _with_blueprints() -> dict:
    """The full fixture plus the one chapter `_everything()` cannot open.

    Page Blueprints has two gates -- an approved draft on the job AND
    `include_blueprints=True` -- so no other fixture here renders it, which is
    exactly why gate 16 chose `_render_blueprints_section` to hide a chapter in
    and why gates 17 and 18 kept using it. A runtime check only sees what it
    renders, so the section has to be rendered.
    """
    kw = _everything()
    kw["job"].blueprints = [{
        "url": f"{TARGET}/a", "status": "approved",
        "proposed_title": "A proposed title", "proposed_meta_description": "A meta.",
        "proposed_h1": "A proposed H1", "proposed_lead": "An opening paragraph.",
    }]
    kw["include_blueprints"] = True
    return kw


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


_HEADING_PT = 15

# The chapter-heading helper, and the one function allowed to draw a heading
# without it: the cover has no chapter title, it IS the title.
_HEADING_HELPER = "chapter_title"
_HAND_DRAWN_HEADING_IS_ALLOWED_IN = {"_render_title_page"}
_SANCTIONED = _HAND_DRAWN_HEADING_IS_ALLOWED_IN | {_HEADING_HELPER}

# Heading-sized font calls the cover is allowed to MAKE, which is not the same
# as the headings it DRAWS: gate 19 drew a third heading by reusing a font the
# cover had already set, so this number did not move. The output class owns the
# bound now, as the exact list below; this one survives as a source-level check
# on the sizes the cover sets.
_COVER_HEADING_FONTS = 2

# Exactly what the cover draws at _HEADING_PT or above, in order. A closed
# world, because every heading drawn here is exempt from the invariant.
_COVER_HEADINGS = [(48.0, "TalkingToad"), (24.0, "SEO Audit Report")]


def _innermost_function(tree) -> dict[int, str]:
    """line -> innermost enclosing function name (nested helpers included)."""
    owner: dict[int, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for line in range(node.lineno, node.end_lineno + 1):
                owner[line] = node.name          # later = more deeply nested
    return owner


# Every route fpdf2 offers to a font size. Derived from the library in
# `test_the_scan_covers_every_route_to_a_font_size`, not trusted as a literal:
# a size set through a route this scan does not read is a chapter it cannot see,
# which is the whole class of defect gate 17 found.
_SIZE_CALLS = {"set_font", "set_font_size"}
_SIZE_ATTRS = {"font_size", "font_size_pt"}


def _set_font_size_expressions(tree) -> list[tuple[int, str, ast.expr]]:
    """(line, innermost function, the size expression) for every font sizing."""
    owner = _innermost_function(tree)
    out = []

    def record(node, expr):
        out.append((node.lineno, owner.get(node.lineno, "<module>"), expr))

    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in _SIZE_CALLS):
            args = [a for a in node.args
                    if not (isinstance(a, ast.Constant) and isinstance(a.value, str))]
            args += [kw.value for kw in node.keywords if kw.arg == "size"]
            if args:
                record(node, args[-1])
        # pdf.font_size = 18 sets the size without calling anything.
        elif isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Attribute) and target.attr in _SIZE_ATTRS:
                    record(node, node.value if node.value is not None else target)
    return out


def _resolve_size(expr: ast.expr, function: str, tree) -> int | None:
    """The largest size this expression can take, or None if unanalysable.

    None is a FAILURE, not a pass. That inversion is the whole point of this
    helper: the version gate 17 broke collected integer literals and ignored
    everything else, so `_gate_pt = 16; set_font(..., _gate_pt)` drew a chapter
    with the full suite green, and so did a helper with `size=18` in its
    signature -- which is the shape of `chapter_title` itself.
    """
    if isinstance(expr, ast.Constant) and isinstance(expr.value, int):
        return expr.value
    if not isinstance(expr, ast.Name):
        return None

    # A parameter of the enclosing function: bounded by its default and by
    # every literal its callers pass. One non-literal caller and it is unknown.
    targets = [node for node in ast.walk(tree)
               if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
               and node.name == function]
    if len(targets) != 1:
        return None          # ambiguous or absent: resolve nothing (fail closed)
    spec = targets[0].args
    names = [a.arg for a in spec.posonlyargs + spec.args], [a.arg for a in spec.kwonlyargs]
    if expr.id not in names[0] + names[1]:
        return None

    candidates: list[int] = []
    if expr.id in names[1]:
        defaults = dict(zip(names[1], spec.kw_defaults))
    else:
        padded = [None] * (len(names[0]) - len(spec.defaults)) + list(spec.defaults)
        defaults = dict(zip(names[0], padded))
    default = defaults.get(expr.id)
    if not (isinstance(default, ast.Constant) and isinstance(default.value, int)):
        return None
    candidates.append(default.value)

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        named = ((isinstance(func, ast.Name) and func.id == function)
                 or (isinstance(func, ast.Attribute) and func.attr == function))
        if not named:
            continue
        passed = [kw.value for kw in node.keywords if kw.arg == expr.id]
        if expr.id in names[0]:
            index = names[0].index(expr.id)
            if len(node.args) > index:
                passed.append(node.args[index])
        for value in passed:
            if not (isinstance(value, ast.Constant) and isinstance(value.value, int)):
                return None
            candidates.append(value.value)
    return max(candidates)


class TestEveryChapterGoesThroughChapterTitle:
    """The static half of the invariant: a cheap net over recognised syntax.

    This class resolves every `set_font` / `set_font_size` / `font_size`
    assignment in report_generator.py and requires the size, outside
    `chapter_title` and the cover, to resolve below `_HEADING_PT`. A size it
    cannot resolve fails rather than passes, which is what gate 17's
    `_gate_pt = 16` and `_gate_heading(size=18)` mutants walked through.

    WHAT THIS CLASS IS NOT. It is not a proof that every heading goes through
    `chapter_title`, and an earlier version of this docstring said it was.
    Gate 18 drew real chapters past it four ways: `local_context(font_size=...)`,
    `write_html` (which chooses 24pt for `<h1>` itself), a size inside a dict
    that the argument filter dropped, and `font_size_pt = 10` followed by
    `+= 8`. A static scan over sizing syntax cannot be finished -- fpdf2 offers
    unboundedly many routes to a large font and a new version may add more --
    so the invariant proper is asserted about the rendered output in
    `TestNoHeadingIsDrawnOutsideChapterTitle`, which reads the size off each
    fragment as it is drawn and does not care how it was set. This class is
    kept because it is fast, needs no fixture, and names the offending line.
    """

    def _tree(self):
        return ast.parse(inspect.getsource(RG))

    def test_no_section_draws_its_own_heading(self):
        tree = self._tree()
        stray = []
        for line, function, expr in _set_font_size_expressions(tree):
            if function in _SANCTIONED:
                continue
            size = _resolve_size(expr, function, tree)
            if size is None or size >= _HEADING_PT:
                stray.append((line, function, ast.unparse(expr),
                              "unresolvable" if size is None else size))
        assert not stray, (
            f"heading-sized or unanalysable font size outside "
            f"{sorted(_SANCTIONED)}: {stray}. A chapter drawn this way is "
            f"invisible to every completeness test here. Call "
            f"pdf.chapter_title(...) and add the heading to _ALL_CHAPTERS; if "
            f"this is not a heading, pass a literal below {_HEADING_PT}.")

    def test_the_heading_helper_still_draws_a_heading(self):
        """`chapter_title(size=18)` is the floor the threshold rests on.

        Gate 17 changed that default to 12 and nothing went red, so the one
        number the whole argument depends on could move silently.
        """
        tree = self._tree()
        sizes = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == _HEADING_HELPER:
                spec = node.args
                padded = [None] * (len(spec.args) - len(spec.defaults)) + list(spec.defaults)
                for name, default in zip([a.arg for a in spec.args], padded):
                    if name == "size":
                        assert isinstance(default, ast.Constant), (
                            f"{_HEADING_HELPER}'s size default is not a literal")
                        sizes.append(default.value)
        assert sizes, f"{_HEADING_HELPER} no longer takes a size"
        # Positional too: gate 18 called chapter_title("...", 12) and this
        # test, which read keywords only, stayed green with a 12pt chapter.
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == _HEADING_HELPER):
                continue
            passed = [kw.value for kw in node.keywords if kw.arg == "size"]
            if len(node.args) > 1:          # (title, size) on a bound method
                passed.append(node.args[1])
            for value in passed:
                assert isinstance(value, ast.Constant), (
                    f"a {_HEADING_HELPER} call passes a non-literal size at "
                    f"line {node.lineno}; the floor below stops meaning anything")
                sizes.append(value.value)
        assert min(sizes) >= _HEADING_PT, (
            f"{_HEADING_HELPER} draws chapters at {min(sizes)}pt, below "
            f"_HEADING_PT ({_HEADING_PT}), so a chapter is now body-sized and "
            f"test_no_section_draws_its_own_heading cannot see one. Sizes: "
            f"{sorted(set(sizes))}")

    def test_the_threshold_sits_in_a_real_gap(self):
        """_HEADING_PT is derived from the module, not asserted about it.

        Body text and headings have to be separable by size for this class to
        work at all. The bound is checked against both sides: no body-sized
        call may reach it, and no heading may fall below it.
        """
        tree = self._tree()
        body, heading = [], []
        for line, function, expr in _set_font_size_expressions(tree):
            size = _resolve_size(expr, function, tree)
            if size is None:
                continue                      # the test above owns this case
            (heading if function in _SANCTIONED and size >= _HEADING_PT
             else body).append(size)
        assert body and heading, "nothing to compare the threshold against"
        assert max(body) < _HEADING_PT <= min(heading), (
            f"_HEADING_PT ({_HEADING_PT}) no longer separates the sizes in "
            f"use: body reaches {max(body)}, headings start at {min(heading)}. "
            f"Re-derive it rather than nudging it.")

    def test_the_cover_sets_exactly_these_heading_fonts(self):
        """An exemption with no number on it is a hole with a comment on it.

        A second heading inside _render_title_page passes the invariant at any
        size -- gate 17 drew one at 18pt and got nothing red.
        """
        tree = self._tree()
        drawn = []
        for line, function, expr in _set_font_size_expressions(tree):
            if function not in _HAND_DRAWN_HEADING_IS_ALLOWED_IN:
                continue
            size = _resolve_size(expr, function, tree)
            # `or 0` here was fail-open: gate 18 put a module-constant 20pt
            # heading in the cover and this test stayed green, because an
            # unresolvable size counted as 0. Inside an exempt function an
            # unanalysable size is the thing being counted.
            if size is None or size >= _HEADING_PT:
                drawn.append((line, ast.unparse(expr),
                              "unresolvable" if size is None else size))
        assert len(drawn) == _COVER_HEADING_FONTS, (
            f"the cover makes {len(drawn)} heading-sized font calls, not "
            f"{_COVER_HEADING_FONTS}: {drawn}. A heading added here is exempt "
            f"from the invariant, so the count is the only thing holding it.")

    def test_the_scan_covers_every_route_to_a_font_size(self):
        """A route the scan does not read is a chapter it cannot see.

        `set_font` was the only one it read. fpdf2 also exposes
        `set_font_size()` and settable `font_size` / `font_size_pt` properties,
        so a heading could be drawn through any of three routes while this class
        looked at one -- the same gap as gate 17's, one level out. The set is
        derived from the installed fpdf2 rather than written down, so a new
        route in a future version reddens here instead of opening the hole
        again silently.
        """
        import fpdf

        offered = {name for name in dir(fpdf.FPDF) if name.startswith("set_font")}
        assert offered == _SIZE_CALLS, (
            f"fpdf2 {fpdf.__version__} offers {sorted(offered)} for setting a "
            f"font, and this scan reads {sorted(_SIZE_CALLS)}. Add the "
            f"difference to _SIZE_CALLS or the invariant has a blind route.")

        settable = {name for name in dir(fpdf.FPDF)
                    if "font_size" in name
                    and getattr(getattr(fpdf.FPDF, name, None), "fset", None)}
        assert settable == _SIZE_ATTRS, (
            f"fpdf2 {fpdf.__version__} lets these attributes be assigned: "
            f"{sorted(settable)}; this scan reads {sorted(_SIZE_ATTRS)}.")

    def test_the_exemption_is_still_needed(self):
        """A stale allowance is as bad as a missing check (P6)."""
        tree = self._tree()
        drawing = {function
                   for _, function, expr in _set_font_size_expressions(tree)
                   if (_resolve_size(expr, function, tree) or 0) >= _HEADING_PT}
        unused = _HAND_DRAWN_HEADING_IS_ALLOWED_IN - drawing
        assert not unused, (
            f"these functions are exempt from the invariant and no longer draw "
            f"a heading at all: {sorted(unused)}. Remove the allowance.")


# Where fpdf2 actually puts glyphs on a page. `_render_styled_text_line` is the
# fragment renderer every styled path funnels into -- cell, multi_cell, write,
# write_html and the text-region API all reach it -- and `text()` is the one
# low-level call that does not. Two points, not a list of ways to set a size:
# `_TEXT_DRAWERS` used to name four public methods and gate 18 walked past it
# with write_html, which draws through text regions instead.
#
# The size is read off each FRAGMENT, not off the document. For
# `write_html("<h1>")` the fragment carries 24pt while `self.font_size_pt` is
# still 12, so reading the document would have missed exactly that mutant.
_OBSERVED = ("_render_styled_text_line", "text")


def _calling_functions(depth: int = 24) -> set[str]:
    functions, frame = set(), sys._getframe(2)
    for _ in range(depth):
        if frame is None:
            break
        functions.add(frame.f_code.co_name)
        frame = frame.f_back
    return functions


def _observe(record):
    """Patch the two drawing points; returns the undo list."""
    import fpdf

    patched = []

    def styled(original):
        def render(self, text_line, *args, **kwargs):
            for fragment in getattr(text_line, "fragments", ()) or ():
                size = float(getattr(fragment, "font_size_pt", 0) or 0)
                if size >= _HEADING_PT:
                    text = "".join(getattr(fragment, "characters", None)
                                   or getattr(fragment, "string", "") or "")
                    record(size, text, _calling_functions())
            return original(self, text_line, *args, **kwargs)
        return render

    def low_level(original):
        def draw(self, x, y, text="", *args, **kwargs):
            size = float(getattr(self, "font_size_pt", 0) or 0)
            if size >= _HEADING_PT:
                record(size, text, _calling_functions())
            return original(self, x, y, text, *args, **kwargs)
        return draw

    for name, wrap in zip(_OBSERVED, (styled, low_level)):
        owner = next((klass for klass in fpdf.FPDF.__mro__ if name in vars(klass)), None)
        assert owner is not None, (
            f"fpdf2 no longer has {name}(); this class is watching a drawing "
            f"point that does not exist, so it cannot see a heading at all")
        original = vars(owner)[name]
        patched.append((owner, name, original))
        setattr(owner, name, wrap(original))
    return patched


async def _headings_drawn(kwargs) -> list[tuple[float, str, str | None]]:
    """(size, text, the sanctioned function that drew it or None) per heading.

    Observes the size of each text fragment as it is drawn, so it does not care
    how that size was set. That is the point: `set_font`, `set_font_size()`,
    assigning `font_size_pt`, `local_context(font_size=...)`, a composed `+=`,
    a size inside a dict, and the sizes `write_html` picks for `<h1>` itself
    all arrive here as one number on one fragment.
    """
    drawn: list[tuple[float, str, str | None]] = []

    def record(size, text, functions):
        drew = sorted(functions & _SANCTIONED)
        drawn.append((round(size, 2), " ".join(text.split())[:60],
                      drew[0] if drew else None))

    patched = _observe(record)
    try:
        await generate_pdf_report(**kwargs)
    finally:
        for owner, name, original in patched:
            setattr(owner, name, original)
    return drawn


class TestNoHeadingIsDrawnOutsideChapterTitle:
    """The invariant as a property of the output, not of the syntax.

    `TestEveryChapterGoesThroughChapterTitle` resolves size expressions in the
    source, and gate 18 showed that cannot be finished: fpdf2 reaches a font
    size through `set_font`, `set_font_size()`, two settable properties,
    `local_context(font_size=...)`, `write_html` (which picks its own sizes for
    `<h1>`), and arithmetic across statements -- and the next version may add
    another. Enumerating routes is a losing position, so this class stops
    enumerating. It renders the report with every text-drawing call observed,
    reads the size in effect at each draw, and requires any draw at
    `_HEADING_PT` or above to have come through `chapter_title` or the cover.
    A heading is caught by what it looks like on the page, whatever drew it.

    WHAT THIS DOES NOT CATCH, stated because the static class's version of this
    sentence was wrong twice and this one was wrong once. It sees only sections
    a fixture renders -- and with `_with_blueprints()` that is every chapter the
    orchestrator opens, all sixteen in `_ALL_CHAPTERS`, asserted by name in
    `test_the_observer_sees_the_real_chapter_headings`. An earlier version of
    this docstring sent the reader to `_UNREACHED_CHAPTERS` in
    `tests/test_report_output_survives_refactor.py` for the chapters still
    unreached; that list describes the golden fixture in that file, not this
    class, which reaches all of them. What is genuinely uncaught: a heading
    below `_HEADING_PT`, since 14pt is in live use for sub-labels, and the two
    routes that put text on a page with no fragment at all, declared and
    measured in `test_the_routes_this_class_cannot_see_are_the_ones_declared`.
    """

    @pytest.mark.parametrize("route", [
        "cell", "multi_cell", "write", "text", "write_html", "text_columns",
        "table"])
    def test_the_observation_points_cover_every_drawing_route(self, route):
        """Each way fpdf2 draws text, exercised, not assumed.

        The previous version of this class patched four public methods and
        asserted that was everything. `write_html` draws through the
        text-region API instead and walked straight past it. So every route is
        run here and the observer has to fire on each one; if a future fpdf2
        changes how one of them draws, this reddens instead of the invariant
        silently going blind to it.
        """
        import fpdf

        seen = []
        patched = _observe(lambda size, text, functions: seen.append((size, text)))
        try:
            pdf = fpdf.FPDF()
            pdf.add_page()
            pdf.set_font("helvetica", "B", _HEADING_PT + 3)
            if route == "cell":
                pdf.cell(0, 10, "Gate", new_x="LMARGIN", new_y="NEXT")
            elif route == "multi_cell":
                pdf.multi_cell(100, 10, "Gate")
            elif route == "write":
                pdf.write(10, "Gate")
            elif route == "text":
                pdf.text(20, 20, "Gate")
            elif route == "write_html":
                pdf.write_html("<h1>Gate</h1>")
            elif route == "text_columns":
                with pdf.text_columns() as columns:
                    columns.write("Gate")
            elif route == "table":
                with pdf.table() as table:
                    table.row().cell("Gate")
        finally:
            for owner, name, original in patched:
                setattr(owner, name, original)

        assert seen, (
            f"a heading drawn with pdf.{route}() was not observed. "
            f"{list(_OBSERVED)} no longer covers that route, so a chapter "
            f"drawn with it is invisible to this class.")

    def test_attribution_tells_a_sanctioned_drawer_from_any_other(self):
        """The other half of the observer, which nothing tested.

        `test_the_observer_sees_the_real_chapter_headings` proves the observer
        is not blind. It does not prove the observer is not lying: gate 19
        faked the attribution so every draw looked sanctioned, added a stray
        `write_html` heading, and that test stayed green. Attribution is half
        the mechanism, so both of its answers are checked here. The function
        name is literally the mechanism -- the stack walk looks for a frame
        named in `_SANCTIONED` -- so these two local functions exercise it
        exactly as the renderer does.
        """
        import fpdf

        seen = []
        patched = _observe(lambda size, text, functions: seen.append(
            (text, sorted(functions & _SANCTIONED))))
        try:
            pdf = fpdf.FPDF()
            pdf.add_page()
            pdf.set_font("helvetica", "B", _HEADING_PT + 3)

            def chapter_title():
                pdf.cell(0, 10, "sanctioned", new_x="LMARGIN", new_y="NEXT")

            def _render_some_other_section():
                pdf.cell(0, 10, "stray", new_x="LMARGIN", new_y="NEXT")

            chapter_title()
            _render_some_other_section()
        finally:
            for owner, name, original in patched:
                setattr(owner, name, original)

        assert ("sanctioned", ["chapter_title"]) in seen, (
            f"a heading drawn inside chapter_title was not attributed to it, "
            f"so every real chapter would read as a stray: {seen}")
        assert ("stray", []) in seen, (
            f"a heading drawn outside {sorted(_SANCTIONED)} was attributed to "
            f"one anyway, so the invariant passes whatever draws a heading: "
            f"{seen}")

    @pytest.mark.parametrize("route", ["free_text_annotation", "image"])
    def test_the_routes_this_class_cannot_see_are_the_ones_declared(self, route):
        """The exclusions, measured rather than promised.

        Section 4.48 claimed any route arrives "as one number on one fragment".
        Gate 19 showed two that put visible text on a page with no fragment at
        all: `free_text_annotation()`, which writes an annotation rather than
        page content, and `image()` of an image that already contains text.
        Neither can be seen by reading fragments, and no reading of fpdf2's
        text machinery will ever see the second -- to the PDF it is a picture.
        They are declared here, with the measurement, so the claim in the spec
        is bounded by a test instead of by a sentence. Both are also outside
        what this module does: `report_generator.py` calls neither.
        """
        import fpdf

        seen = []
        patched = _observe(lambda size, text, functions: seen.append(text))
        try:
            pdf = fpdf.FPDF()
            pdf.add_page()
            pdf.set_font("helvetica", "B", _HEADING_PT + 9)
            if route == "free_text_annotation":
                pdf.free_text_annotation("Gate", x=20, y=20, w=80, h=20)
            else:
                png = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
                       b"\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
                       b"\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01"
                       b"\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82")
                pdf.image(io.BytesIO(png), x=20, y=20, w=40)
        finally:
            for owner, name, original in patched:
                setattr(owner, name, original)

        assert not seen, (
            f"pdf.{route}() now produces a text fragment ({seen}), so it is no "
            f"longer an exclusion. Add it to the covered routes and delete it "
            f"from this list and from the spec's stated exclusions.")

        source = inspect.getsource(RG)
        assert f".{route}(" not in source, (
            f"report_generator.py calls pdf.{route}(), which this class states "
            f"it cannot see. Either the call draws no text, or the exclusion "
            f"has stopped being safe to declare.")

    async def test_the_observer_sees_the_real_chapter_headings(self):
        """A broken observer would pass every other test in this class.

        The whole class asserts an absence, so it has to prove it is looking at
        something first (P31: absence presented as measurement).
        """
        drawn = await _headings_drawn(_with_blueprints())
        assert drawn, "no heading-sized draw was observed at all"
        seen = {text for _, text, _ in drawn}
        missing = [c for c in _ALL_CHAPTERS if c not in seen]
        assert not missing, (
            f"the observer did not see these chapters drawn: {missing}. It is "
            f"not watching the calls that draw them, so the absence the rest "
            f"of this class asserts means nothing. Observed: {sorted(seen)}")

    @pytest.mark.parametrize("fixture", ["_everything", "_with_blueprints"])
    async def test_every_heading_on_the_page_came_through_chapter_title(self, fixture):
        drawn = await _headings_drawn(globals()[fixture]())
        stray = [(size, text) for size, text, drew in drawn if drew is None]
        assert not stray, (
            f"{fixture}() draws text at {_HEADING_PT}pt or more without going "
            f"through {sorted(_SANCTIONED)}: {stray}. A chapter drawn this way "
            f"is invisible to every chapter-list test here, however its size "
            f"was set. Call pdf.chapter_title(...) and add the heading to "
            f"_ALL_CHAPTERS.")

    async def test_the_cover_draws_exactly_these_two_headings(self):
        """The exemption, bounded by what the cover puts on the page.

        The first version of this test selected the draws whose text was
        "TalkingToad" or "SEO Audit Report" and then counted them, so it
        answered its own question. Gate 19 added a 24pt "Installation Summary"
        cell to the cover that reused the 24pt font already set -- no new
        sizing call, so the font-call bound missed it, and not one of the two
        expected strings, so this test filtered it out. Page 1 rendered it and
        the full suite was green. The cover is exempt from the invariant, so
        this closed world is the only thing holding it.
        """
        drawn = await _headings_drawn(_with_blueprints())
        by_cover = [(size, text) for size, text, drew in drawn
                    if drew in _HAND_DRAWN_HEADING_IS_ALLOWED_IN]
        assert by_cover == _COVER_HEADINGS, (
            f"the cover draws {by_cover}, not {_COVER_HEADINGS}. Every heading "
            f"the cover draws is exempt from the invariant, so adding one here "
            f"needs this list extended deliberately in the same change.")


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
