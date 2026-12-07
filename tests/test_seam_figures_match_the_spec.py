"""The seam figures in functional-specification 4.44 are checked, not asserted.

Spec: docs/functional-specification.md section 4.44

Three revisions of that section published these integers and a QA gate
corrected each one: once for pairing a pre-extraction line range with
current-file counts, once for a stability claim that did not hold, and once for
stating seam A's `_finish` column as 0 when it is 8. The numbers were measured
correctly each time and then drifted from the file they describe, because
nothing re-checked them.

This test closes that loop. `tests/tools/measure_seams.py` is the single source
of truth; section 4.44 publishes its output; this test asserts the two agree.
When `engine.py` changes above seam B's cut the figures move, this test goes
red, and the section gets re-measured -- which is the intended cost. A line
count is a claim with a date (LEARNINGS.md, P6).

Adversarial note: a test that merely re-ran the script and compared it to
itself would pass with any table at all, so the table is parsed from the real
document and every published integer is compared -- the four counts and, since
the fourth gate found them unchecked (F2), the two line numbers in the Region
column. The parse itself is asserted non-empty first, because "no row
disagrees" is also true of no rows.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from tests.tools.measure_seams import (
    SEAM_A_PROVENANCE,
    SEAM_A_RECORDED,
    SEAMS,
    _source,
    measure,
    seam_a_source_is_reachable,
)

SPEC = Path(__file__).resolve().parent.parent / "docs" / "functional-specification.md"

# `| A — preflight and discovery | 631–831, ... | 14 | 8 | 4 | **10** |`
#
# The Region column is CAPTURED, not skipped. The fourth Phase 9 gate (F2)
# changed the published ranges to 600-999 and 900-1200 and this file still
# reported 5 passed, because `[^|]*` swallowed the column -- so the docstring's
# "every published integer is compared" was false for exactly the two integers
# whose mispairing caused the error this test was written for.
_ROW = re.compile(
    r"^\|\s*(?P<seam>A|B)\s*[—-]\s*[^|]*\|"
    r"(?P<region>[^|]*)\|"
    r"\s*(?P<crossing>\d+)\s*\|"
    r"\s*\**(?P<finish>\d+)\**\s*\|"
    r"\s*\**(?P<written>\d+)\**\s*\|"
    r"\s*\**(?P<safe>\d+)\**\s*\|",
    re.M,
)

# `631–831, pre-extraction file` -> (631, 831). En dash or hyphen.
_RANGE = re.compile(r"(\d+)\s*[–-]\s*(\d+)")

_COLUMNS = {
    "crossing": "crossing",
    "finish": "read_by_finish",
    "written": "written_below",
    "safe": "handover_safe",
}


def _published_regions() -> dict[str, tuple[int, int]]:
    """The (lo, hi) line range each row publishes in its Region column."""
    out = {}
    for m in _ROW.finditer(SPEC.read_text()):
        rng = _RANGE.search(m.group("region"))
        assert rng, (
            f"seam {m.group('seam')}'s Region column has no line range in it: "
            f"{m.group('region')!r}. The range is a published claim and this "
            f"test exists to check it."
        )
        out[m.group("seam")] = (int(rng.group(1)), int(rng.group(2)))
    return out


def _published() -> dict[str, dict[str, int]]:
    rows = {
        m.group("seam"): {k: int(m.group(k)) for k in _COLUMNS}
        for m in _ROW.finditer(SPEC.read_text())
    }
    assert set(rows) == {"A", "B"}, (
        f"could not parse both seam rows out of section 4.44; found {sorted(rows)}. "
        f"If the table was reformatted, update _ROW -- a parse that finds no "
        f"rows would make every assertion below vacuously true."
    )
    return rows


def _seam_b_measured() -> dict[str, int]:
    """Seam B, measured live against the working tree on every run."""
    label, (kind, ref), lo, hi = next(s for s in SEAMS if s[0].startswith("B"))
    r = measure(_source(kind, ref), lo, hi)
    return {k: len(r[v]) for k, v in _COLUMNS.items()}


def _seam_a_recorded() -> dict[str, int]:
    return {k: SEAM_A_RECORDED[v] for k, v in _COLUMNS.items()}


class TestTheSeamTableIsTrue:
    def test_both_rows_parse(self):
        """Anti-vacuity: every test below says nothing without this one."""
        assert len(_published()) == 2

    def test_the_seam_b_row_matches_the_live_measurement(self):
        """Seam B describes the current `engine.py`, so it is measured, not recorded."""
        published, measured = _published()["B"], _seam_b_measured()
        assert published == measured, (
            f"section 4.44's seam B row disagrees with "
            f"tests/tools/measure_seams.py:\n"
            f"  published: {published}\n"
            f"  measured : {measured}\n\n"
            f"Re-run `./venv/bin/python tests/tools/measure_seams.py` and update "
            f"the table in docs/functional-specification.md section 4.44. If "
            f"`engine.py` changed above seam B's cut, the cut itself may need "
            f"restating -- the region is part of the claim, not a detail."
        )

    def test_the_seam_a_row_matches_the_recorded_measurement(self):
        """Seam A describes a commit that cannot change, so it is recorded.

        This still runs everywhere: it checks the published table against
        `SEAM_A_RECORDED`, which is the claim a reader of section 4.44 relies
        on. Only the re-derivation from git is conditional, below.
        """
        published, recorded = _published()["A"], _seam_a_recorded()
        assert published == recorded, (
            f"section 4.44's seam A row disagrees with SEAM_A_RECORDED in "
            f"tests/tools/measure_seams.py:\n"
            f"  published: {published}\n"
            f"  recorded : {recorded}\n\n"
            f"Provenance of the recorded figures: {SEAM_A_PROVENANCE}. Seam A's "
            f"input is a past commit, so a disagreement here means the table or "
            f"the record was edited, not that the code moved."
        )

    @pytest.mark.skipif(
        not seam_a_source_is_reachable(),
        reason="the pre-extraction commit 0136348^ is not in this clone "
               "(CI checks out at depth 1); SEAM_A_RECORDED is still asserted "
               "against the published table by the test above",
    )
    def test_the_recorded_seam_a_figures_still_come_from_that_commit(self):
        """The record must not drift from the source it names.

        Without this, `SEAM_A_RECORDED` would be four integers nobody checks,
        and editing them to match a wrong table would turn the test above into
        a tautology. It is skipped only where the commit is absent.
        """
        label, (kind, ref), lo, hi = next(s for s in SEAMS if s[0].startswith("A"))
        r = measure(_source(kind, ref), lo, hi)
        assert {k: len(v) for k, v in r.items()} == SEAM_A_RECORDED, (
            f"SEAM_A_RECORDED no longer matches {SEAM_A_PROVENANCE}; the record "
            f"was edited away from its own source"
        )

    def test_the_decision_the_section_rests_on_still_holds(self):
        """The qualitative claim, asserted separately from the integers.

        Section 4.44 concludes seam A was worth extracting and seam B is not,
        because seam A's crossing values are finished at the boundary and seam
        B's are not. That is a statement about the handover-safe column, and it
        would survive the integers moving by one or two -- so it is asserted as
        the inequality it actually is, not as the numbers it happens to have.
        """
        a, b = _seam_a_recorded(), _seam_b_measured()
        a_safe = a["safe"] / a["crossing"]
        b_safe = b["safe"] / b["crossing"]
        assert a_safe > 0.5 > b_safe, (
            f"seam A is {a_safe:.0%} handover-safe and seam B is {b_safe:.0%}. "
            f"Section 4.44 rests on A being mostly handover-safe and B being "
            f"mostly not; if that has changed, the extraction decision needs "
            f"revisiting rather than the test relaxing."
        )


def test_the_published_line_ranges_match_the_script():
    """The Region column, which until gate 4 nothing checked.

    The error this whole section exists to prevent was a *mispairing*: seam B's
    pre-extraction range published beside counts measured in the current file.
    Checking the counts while ignoring the range leaves that exact error
    possible, which the gate demonstrated by changing both ranges and watching
    this file still pass.
    """
    published = _published_regions()
    expected = {s[0][0]: (s[2], s[3]) for s in SEAMS}
    assert published == expected, (
        f"section 4.44's Region column disagrees with tests/tools/"
        f"measure_seams.py.\n  published: {published}\n  script:    {expected}\n"
        f"The counts beside a wrong range describe a region nobody measured."
    )


def test_the_region_check_would_notice_a_changed_range():
    """Anti-vacuity for the test above: it must not pass on any input.

    Without this, a `_RANGE` that silently matched nothing, or an `expected`
    built from the published text itself, would make the check above vacuous.
    """
    published = _published_regions()
    assert set(published) == {"A", "B"}, (
        f"only parsed regions for {sorted(published)}"
    )
    for seam, (lo, hi) in published.items():
        assert lo < hi, f"seam {seam}'s range {lo}-{hi} is not ascending"
        assert hi - lo > 50, (
            f"seam {seam}'s range {lo}-{hi} spans {hi - lo} lines, which is too "
            f"small to be one of these regions -- the parse is probably picking "
            f"up the wrong numbers"
        )
    a_lo, a_hi = published["A"]
    assert (a_lo, a_hi) != (600, 999), (
        "these are the values the gate substituted to prove this column was "
        "unchecked; if they are in the document now, something is wrong"
    )


# `| 991–1147 | 28 | both |` — the sensitivity table added when gate 4 (F3)
# corrected the claim that `images_measured` is "bound below this cut".
_SENSITIVITY = re.compile(
    r"^\|\s*991\s*[–-]\s*(?P<hi>\d+)[^|]*\|"
    r"\s*(?P<crossing>\d+)\s*\|"
    r"\s*(?P<which>[^|]*?)\s*\|",
    re.M,
)


def _sensitivity_rows() -> list[tuple[int, int, str]]:
    rows = [
        (int(m.group("hi")), int(m.group("crossing")), m.group("which"))
        for m in _SENSITIVITY.finditer(SPEC.read_text())
    ]
    assert len(rows) >= 5, (
        f"parsed only {len(rows)} rows of section 4.44's region-sensitivity "
        f"table; if it was reformatted, update _SENSITIVITY -- a parse that "
        f"finds nothing makes the check below vacuous"
    )
    return rows


def test_the_region_sensitivity_table_matches_the_script():
    """The table that explains F3 is itself measured, not asserted.

    Correcting an unchecked figure by publishing five more unchecked figures
    would reproduce the defect in the act of fixing it. Each row is re-measured
    here: the crossing count, and which of the two image counters crosses.
    """
    src = _source("tree", "api/crawler/engine.py")
    for hi, crossing, which in _sensitivity_rows():
        r = measure(src, 991, hi)
        assert len(r["crossing"]) == crossing, (
            f"section 4.44 publishes {crossing} crossing names for region "
            f"991-{hi}; the script measures {len(r['crossing'])}"
        )
        present = {n for n in r["crossing"] if n.startswith("images_measur")}
        if which == "both":
            expected = {"images_measured", "images_measurable"}
        elif which == "neither":
            expected = set()
        else:
            expected = {which.strip("`")}
        assert present == expected, (
            f"region 991-{hi}: the table says {which!r} crosses, the script "
            f"says {sorted(present) or 'neither'}"
        )


def test_the_published_cut_is_the_one_where_neither_counter_crosses():
    """The point of the table, asserted directly.

    F3's correction rests on this: at the published boundary both the binding
    and the read of the image counters are inside the region, so neither name
    crosses. If that stops being true the explanation above it is wrong.
    """
    _, (kind, ref), lo, hi = next(s for s in SEAMS if s[0].startswith("B"))
    r = measure(_source(kind, ref), lo, hi)
    assert not [n for n in r["crossing"] if n.startswith("images_measur")], (
        "an image counter now crosses seam B's published cut, so section "
        "4.44's F3 paragraph no longer describes the code"
    )
