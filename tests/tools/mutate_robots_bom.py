"""Re-run the BOM mutations recorded in functional-specification 4.47.

    ./venv/bin/python tests/tools/mutate_robots_bom.py

Takes no arguments, writes nothing permanent, and asserts that
`api/crawler/robots.py` is restored byte-identical before it exits. Run it on a
clean tree: it edits that one file in place and puts it back, so an unrelated
uncommitted change to it would be at risk.

Why this exists as a committed script rather than a note of four numbers: the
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

# (label, what to replace, replacement, failures recorded 2026-11-30)
MUTATIONS = [
    ("M6 the __init__ invariant removed, _parse_robots left intact",
     _INIT, "raw_text", 8),
    ("M7 lstrip instead of removeprefix, both sites",
     _RP, f'lstrip("{_ESC}")', 2),
    ("M8 lstrip with the classic typo that eats the U of User-agent",
     _RP, f'lstrip("{_ESC}U")', 18),
    ("M9 strip(), the wrong primitive entirely",
     _RP, "strip()", 11),
    # Added after gate 7. 4.46's "mutation four" is `replace` instead of the
    # strip, which is NOT the same as M7 even though both redden two tests:
    # M7 reddens a_second_leading_u_feff_is_kept_as_content, this reddens
    # the_constructor_leaves_an_interior_u_feff_alone, and only
    # only_one_bom_is_taken_at_the_front is common to both. 4.46 attributed
    # its figure to M7's row; measuring it is how that stops being possible.
    ("M10 replace instead of removeprefix at the constructor (4.46's mutation four)",
     _CTOR, f'raw_text.replace("{_ESC}", "")', 2),
]


def _failures() -> int:
    out = subprocess.run(
        [sys.executable, "-m", "pytest", SUITE, "-q", "-p", "no:cacheprovider"],
        cwd=ROOT, capture_output=True, text=True,
    )
    for line in reversed(out.stdout.splitlines()):
        if "failed" in line:
            return int(line.split()[0])
        if "passed" in line:
            return 0
    raise AssertionError(f"no pytest summary:\n{out.stdout[-2000:]}")


def main() -> int:
    original = TARGET.read_text(encoding="utf-8")
    bad = []
    try:
        for label, old, new, recorded in MUTATIONS:
            if original.count(old) < 1:
                bad.append(f"{label}: pattern absent, so this mutation is vacuous")
                continue
            TARGET.write_text(original.replace(old, new), encoding="utf-8")
            n = _failures()
            mark = "ok " if n == recorded else "DIFF"
            print(f"  {mark} {label}: {n} failed (4.47 records {recorded})")
            if n == 0:
                bad.append(f"{label}: no test caught it")
            elif n != recorded:
                bad.append(f"{label}: {n} failures, 4.47 says {recorded}")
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
