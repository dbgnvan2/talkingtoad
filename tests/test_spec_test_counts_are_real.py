"""Every "(N tests)" the functional specification publishes is counted.

Spec: docs/functional-specification.md (section 4.47 records why this exists)

The specification names a test file and states how many tests it holds in seven
places. Each is a status claim about an artifact (LEARNINGS.md, P6), and three
QA gates in a row corrected one of them:

* the third gate found section 4.45 claiming 8 tests in a file that held 9 (R5);
* the fourth gate found the same section's four-mutation claim overstated (F4)
  and this file's own count stale again.

When the parity test for the seam figures was written, the lesson drawn was
narrow -- pin *those* integers. The count claims were left as prose, and
measuring all seven while fixing F5 found three more already wrong, in sections
nobody had touched: `test_issue_evidence.py` published as 51 when it held 61,
`test_web_vitals.py` as 46 when it held 43, and `test_wp_audit.py` as 27 when
it held 43. None was ever going to be caught by reading.

So the rule is the same one the seam table now follows: a published integer is
either measured by a test or it is not published. A claim about a count at an
earlier revision is exempt, and says so in the document with the words "at that
revision" -- otherwise a historical note could never be written down.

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

# ``        `tests/test_offsite.py` (21 tests)``, and the historical form
# ``(15 tests) at that revision``, which is exempt.
_CLAIM = re.compile(
    r"`tests/(?P<name>[a-z0-9_]+\.py)`[^.`]{0,40}?"
    r"\((?P<count>\d+) tests?\)"
    r"(?P<historical> at that revision)?",
)


def _claims() -> list[tuple[str, int]]:
    """(file name, published count) for every live claim in the spec."""
    return [
        (m.group("name"), int(m.group("count")))
        for m in _CLAIM.finditer(SPEC.read_text(encoding="utf-8"))
        if not m.group("historical")
    ]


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
    assert len(claims) >= 6, (
        f"parsed only {len(claims)} test-count claims out of the functional "
        f"specification; the pattern has stopped matching. Fix _CLAIM rather "
        f"than letting the checks below pass on an empty list."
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
    live = {n for n, _ in _claims()}
    all_matches = {m.group("name") for m in _CLAIM.finditer(text)}
    exempt = all_matches - live
    assert exempt <= {"test_robots_bom_and_groups.py"}, (
        f"unexpected files carry the historical marker: {sorted(exempt)}. "
        f"Each one is a published count nothing checks, so each needs a "
        f"reason in the document."
    )
    assert "at that revision" in text, (
        "the marker this test governs is not in the document at all, so the "
        "exemption branch above is untested"
    )
