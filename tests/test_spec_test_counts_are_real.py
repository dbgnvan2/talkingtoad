"""Every test count the functional specification publishes is counted.

Spec: docs/functional-specification.md (section 4.47 records why this exists)

The specification names a test file and states how many tests it holds in a
number of places, in two spellings -- `(N tests)` and `-- N tests`. The number
is deliberately not written here: it changes whenever a claim is added, and an
unmeasured integer in the file that exists to measure integers is the defect
this file is named after. Each is a status claim
about an artifact (LEARNINGS.md, P6), and four QA gates in a row corrected one
of them:

* the third gate found section 4.45 claiming 8 tests in a file that held 9 (R5);
* the fourth gate found the same section's four-mutation claim overstated (F4)
  and this file's own count stale again;
* the fifth gate found a claim this test had skipped, because its pattern
  required the parenthesis and the claim used a dash. It was wrong too: 16
  published against 26 collected (O4). A parity check that reads one of two
  spellings reports a clean class it never looked at.

When the parity test for the seam figures was written, the lesson drawn was
narrow -- pin *those* integers. The count claims were left as prose, and
measuring the seven parenthesised ones while fixing F5 found three more already
wrong, in sections nobody had touched: `test_issue_evidence.py` published as 51 when it held 61,
`test_web_vitals.py` as 46 when it held 43, and `test_wp_audit.py` as 27 when
it held 43. None was ever going to be caught by reading.

So the rule is the same one the seam table now follows, scoped to what this
file can actually measure: a published *test count* is either measured by a
test or it is not published. It does not extend to the document's other
integers -- "N cases", "N red", line ranges -- which nothing here reads; saying
otherwise would be the same overreach as the counts this exists to catch, and
the gap is carried in TODO.md.

A claim about a count at an earlier revision is exempt and says so in the
document with the words "at that revision" -- otherwise a historical note could
never be written down. Which claims may do that is recorded in `_EXEMPT` by
`(file, count)` pair rather than by file, because exempting a file lets the
marker be moved onto the live claim about that same file (O2).

This file's own count is one of the claims it checks, which makes it a fixed
point rather than a paradox: `test_a_published_test_count_matches_the_file` is
parametrized over the claims, so adding or removing a claim anywhere in the
document changes this file's collected count by one and the claim about this
file has to be re-measured with the rest. Editing the integer does not move it.

Counting rule: pytest's own collected-item count for the file, so a
parametrized test counts once per case, which is what "N tests" means to
someone who runs the file. Collection is done in-process through
`pytest --collect-only -q` rather than by walking the AST, because the AST
cannot see how many cases a `parametrize` produces.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "docs" / "functional-specification.md"

# Two forms occur in the document:
#   `tests/test_offsite.py` (21 tests)
#   `tests/test_crawl_result_discloses_what_it_measured.py` — 16 tests
# The parenthesis is therefore optional. The first version of this regex
# required it, and the fifth gate found the em-dash claim it had skipped was
# wrong (16 published against 26 collected, O4) -- a parity test that covers
# one of two spellings reports a clean class it never read.
#
# The historical form `(15 tests) at that revision` is exempt, and which
# claims may use it is recorded in _EXEMPT below rather than being a property
# of the file they name.
_CLAIM = re.compile(
    r"`tests/(?P<name>[a-z0-9_]+\.py)`[^.`]{0,40}?"
    r"\(?(?P<count>\d+) tests?\)?"
    r"(?P<historical> at that revision)?",
)

# (file, published count) pairs allowed to carry the historical marker. Keyed
# on the pair, not the file, because the fifth gate pointed out (O2) that
# exempting a file lets the marker swallow any live claim about it -- including
# the current one.
_EXEMPT = {("test_robots_bom_and_groups.py", 15)}


def _claims() -> list[tuple[str, int]]:
    """(file name, published count) for every live claim in the spec."""
    return [
        (m.group("name"), int(m.group("count")))
        for m in _CLAIM.finditer(SPEC.read_text(encoding="utf-8"))
        if not m.group("historical")
    ]


def _marked_historical() -> set[tuple[str, int]]:
    return {
        (m.group("name"), int(m.group("count")))
        for m in _CLAIM.finditer(SPEC.read_text(encoding="utf-8"))
        if m.group("historical")
    }


def _collected(name: str) -> int:
    """How many tests pytest collects from `tests/<name>`."""
    out = subprocess.run(
        [sys.executable, "-m", "pytest", f"tests/{name}",
         "--collect-only", "-q", "-p", "no:cacheprovider"],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert out.returncode == 0, (
        f"could not collect tests/{name}:\n{out.stdout[-2000:]}\n{out.stderr[-2000:]}"
    )
    return sum(1 for line in out.stdout.splitlines() if "::" in line)


def test_the_claims_parse():
    """Anti-vacuity: "no claim disagrees" is also true of no claims.

    If the document is reformatted so `_CLAIM` matches nothing, every
    assertion below becomes vacuously true -- which is the failure this whole
    family of tests exists to prevent.
    """
    claims = _claims()

    # The self-claim is checked before the floor. The sixth gate pointed out
    # (N1) that with the floor first, deleting the specification's claim about
    # *this* file failed on "parsed only 8" -- red, but naming the wrong cause.
    # The specific diagnosis goes first; the floor still catches the general
    # case, and an empty parse is visible in this message's own claim list.
    assert any(n == Path(__file__).name for n, _ in claims), (
        f"the specification no longer publishes a count for this file, so the "
        f"fixed point described in the module docstring is gone and nothing "
        f"re-measures this file when a claim is added elsewhere. If the list "
        f"below is empty the pattern has stopped matching instead. Parsed: "
        f"{sorted({n for n, _ in claims})}"
    )
    assert len(claims) >= 9, (
        f"parsed only {len(claims)} test-count claims out of the functional "
        f"specification; the pattern has stopped matching. Fix _CLAIM rather "
        f"than letting the checks below pass on a short list. The floor was "
        f"6 against 8 live claims until the fifth gate pointed out (O1) that "
        f"this left room for the self-claim to vanish while seven others "
        f"still passed."
    )
    assert all(n.startswith("test_") and c > 0 for n, c in claims), claims


def test_every_named_test_file_exists():
    missing = [n for n, _ in _claims() if not (ROOT / "tests" / n).exists()]
    assert not missing, (
        f"the specification names test files that do not exist: {missing}"
    )


@pytest.mark.parametrize("name,published", _claims(), ids=lambda v: str(v))
def test_a_published_test_count_matches_the_file(name, published):
    actual = _collected(name)
    assert actual == published, (
        f"the functional specification says tests/{name} holds {published} "
        f"tests; pytest collects {actual}. Re-measure and update the "
        f"document -- a count is a claim with a date."
    )


def test_a_historical_claim_is_exempt_only_when_it_says_so():
    """The exemption must be narrow enough to be useless as a loophole.

    Marking a claim "at that revision" removes it from the check, so the
    marker has to be explicit in the document and must not match a live claim
    by accident.
    """
    text = SPEC.read_text(encoding="utf-8")
    marked = _marked_historical()
    assert marked == _EXEMPT, (
        f"the set of claims carrying the historical marker changed.\n"
        f"  appeared: {sorted(marked - _EXEMPT)}\n"
        f"  gone:     {sorted(_EXEMPT - marked)}\n"
        f"Each exempt claim is a published test count nothing measures, so "
        f"each is recorded here by (file, count) and needs a reason in the "
        f"document. Keying on the file alone would let the marker be moved "
        f"onto the live claim about that same file."
    )
    assert "at that revision" in text, (
        "the marker this test governs is not in the document at all, so the "
        "exemption branch above is untested"
    )

    live = set(_claims())
    assert not (live & _EXEMPT), (
        f"a claim is both live and exempt: {sorted(live & _EXEMPT)}. That is "
        f"the ambiguity O2 described -- the same (file, count) pair appearing "
        f"twice makes the exemption unverifiable."
    )
