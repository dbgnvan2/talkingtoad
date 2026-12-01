"""Re-run the BOM mutations recorded in functional-specification 4.47.

    ./venv/bin/python tests/tools/mutate_robots_bom.py

Takes no arguments, writes nothing permanent, and asserts before it exits that
`api/crawler/robots.py` holds exactly the text it started with. An uncommitted
change to that file is not at risk: the file is read into `original` once and
that same text is written back, on every exit path including a crash. The
earlier wording here claimed it was at risk, which the ninth QA gate noted was
wrong in the direction that makes people cautious rather than careless -- still
wrong. What this script does require is that no other process writes to the
file while it runs, and that no full test run is in progress against this tree,
since the mutated state is briefly real.

Why a mutation's identity here is its set of red tests and not its count: three
of these mutations redden exactly two tests each, at three different sites, with
three different pairs of tests. Section 4.46 twice cited one of them by another's
row because the counts matched -- caught by the seventh and eighth QA gates. The
script now checks the set where the count is ambiguous, and checks that no two
mutations produce the same set at all.

Why this exists as a committed script rather than a note of some numbers: the
numbers in section 4.47 are the only claims in it that no test can check, since
checking them means breaking the code on purpose. A script makes them
re-derivable, which is the same remedy `measure_seams.py` applies to the seam
figures (and the reason the third QA gate accepted that section).

Why the escape is built with `chr(92)`: writing the six characters
backslash-u-f-e-f-f through a shell heredoc or argument can yield the single
character U+FEFF instead, which silently turns every pattern here into one that
matches nothing -- and a mutation that matches nothing reports a green suite,
which reads exactly like a test gap that is not there. That happened twice
while these mutations were first measured. Building the text from a character
code cannot be re-interpreted by anything.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / "api" / "crawler" / "robots.py"
SUITE = "tests/test_robots_bom_and_groups.py"

_ESC = chr(92) + "ufeff"                  # the two-character text \ufeff
_RP = f'removeprefix("{_ESC}")'
_INIT = f'raw_text.removeprefix("{_ESC}") if raw_text is not None else None'
_CTOR = f'raw_text.removeprefix("{_ESC}")'   # the constructor site alone
_PARSE = f'text = text.removeprefix("{_ESC}")'   # the parse site alone.
# Note the assignment is part of the pattern: the bare call text is a substring
# of the constructor's, so replacing it without the `text = ` prefix hits both
# sites. Gate 8 flagged that trap.

# (id, label, what to replace, replacement, sites hit, red count, red set|None)
#
# `sites hit` is asserted before mutating. M7-M9 target both strip sites and
# so must match twice; M6, M10 and M11 name one site and must match once. An
# occurrence count that drifts means the pattern has stopped meaning what its
# label says, which is how a mutation becomes vacuous without failing.
#
# The red set is given for every mutation whose count is shared with another,
# because the count alone cannot identify it. Where it is None the count is
# unambiguous and the pairwise-distinctness check below still applies.
MUTATIONS = [
    ("M6", "the __init__ invariant removed, _parse_robots left intact",
     _INIT, "raw_text", 1, 8, None),
    ("M7", "lstrip instead of removeprefix, both sites",
     _RP, f'lstrip("{_ESC}")', 2, 2, {
         "test_a_second_leading_u_feff_is_kept_as_content",
         "test_only_one_bom_is_taken_at_the_front",
     }),
    ("M8", "lstrip with the classic typo that eats the U of User-agent",
     _RP, f'lstrip("{_ESC}U")', 2, 18, None),
    ("M9", "strip(), the wrong primitive entirely",
     _RP, "strip()", 2, 11, None),
    ("M10", "replace at the constructor site alone",
     _CTOR, f'raw_text.replace("{_ESC}", "")', 1, 2, {
         "test_the_constructor_leaves_an_interior_u_feff_alone",
         "test_only_one_bom_is_taken_at_the_front",
     }),
    # 4.46's "mutation four" -- the parse site, which at 1784070 was the only
    # strip in the file. 4.46 cited it first as M7's row and then as M10's;
    # both have the same count and neither has the same red set. The
    # adversarial criterion 4.46 names, test_a_non_leading_feff_is_not_stripped,
    # is red here and green under both of the others.
    ("M11", "replace at the parse site alone (4.46's mutation four)",
     _PARSE, f'text = text.replace("{_ESC}", "")', 1, 2, {
         "test_a_non_leading_feff_is_not_stripped",
         "test_a_second_leading_u_feff_is_kept_as_content",
     }),
]


def _red() -> set[str]:
    """The names of the tests this mutation turns red.

    The set, not the count, because three of these mutations redden two tests
    each and citing one by another's count is the defect this file now guards.
    """
    out = subprocess.run(
        [sys.executable, "-m", "pytest", SUITE, "-q", "-p", "no:cacheprovider"],
        cwd=ROOT, capture_output=True, text=True,
    )
    red = {
        line.split("::")[-1].strip()
        for line in out.stdout.splitlines()
        if line.startswith("FAILED") and "::" in line
    }
    summary = [
        ln for ln in out.stdout.splitlines()
        if " passed" in ln or " failed" in ln
    ]
    if not summary:
        raise AssertionError(f"no pytest summary:\n{out.stdout[-2000:]}")
    # A regex, not a word walk: the first version split the summary on each
    # digit-word, so "8" matched inside "18" and an 18-failure run was read as
    # 8. The cross-check below is what caught it.
    m = re.search(r"(\d+) failed", summary[-1])
    stated = int(m.group(1)) if m else 0
    if stated != len(red):
        raise AssertionError(
            f"pytest says {stated} failed but {len(red)} FAILED lines were "
            f"parsed; the summary and the names disagree, so neither can be "
            f"trusted:\n{out.stdout[-2000:]}"
        )
    return red


def main() -> int:
    original = TARGET.read_text(encoding="utf-8")
    bad = []
    try:
        seen: dict[frozenset[str], str] = {}
        for mid, label, old, new, sites, recorded, expected in MUTATIONS:
            found = original.count(old)
            if found != sites:
                bad.append(
                    f"{mid}: pattern occurs {found} times, the row says {sites}; "
                    f"the pattern no longer means what its label says"
                )
                continue
            TARGET.write_text(original.replace(old, new), encoding="utf-8")
            red = _red()
            ok = len(red) == recorded and (expected is None or red == expected)
            print(f"  {'ok ' if ok else 'DIFF'} {mid} {label}: "
                  f"{len(red)} failed (4.47 records {recorded})")
            if not red:
                bad.append(f"{mid}: no test caught it")
            if len(red) != recorded:
                bad.append(f"{mid}: {len(red)} failures, 4.47 says {recorded}")
            if expected is not None and red != expected:
                bad.append(
                    f"{mid}: red set is {sorted(red)}, recorded "
                    f"{sorted(expected)}"
                )
            key = frozenset(red)
            if key in seen:
                bad.append(
                    f"{mid} and {seen[key]} redden the same tests, so neither "
                    f"can be identified by its result; give them distinct "
                    f"sites or merge the rows"
                )
            else:
                seen[key] = mid
    finally:
        TARGET.write_text(original, encoding="utf-8")
        assert TARGET.read_text(encoding="utf-8") == original, (
            "FAILED TO RESTORE api/crawler/robots.py -- restore it from git"
        )
        print("  restored byte-identical")
    for line in bad:
        print(f"  !! {line}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
