"""The mutation table in functional-specification 4.47 matches the harness.

Spec: docs/functional-specification.md 4.47 (the mutation table and the
three-rows-show-2 table beneath it)

Section 4.46 cited its "mutation four" against the wrong row twice: once as
`lstrip`-both-sites and once as `replace`-at-the-constructor. Each time the
count matched, each time the mutation was a different one at a different site,
and each time the error was found by a QA gate reading the document rather than
by anything in the suite. The eighth gate named the gap directly: nothing
compared the published table to the list the script actually runs.

So this file compares them. It does not re-run the mutations -- that is
`tests/tools/mutate_robots_bom.py`, which needs to break the code on purpose
and so cannot live in the suite. It checks that the two descriptions of the
same set of mutations agree, which is the part that drifted.
"""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "docs" / "functional-specification.md"
HARNESS = ROOT / "tests" / "tools" / "mutate_robots_bom.py"

# `| M7 — label | 2 |`, with either dash and any spacing.
_ROW = re.compile(r"^\|\s*(?P<mid>M\d+)\s*[—-]\s*(?P<label>[^|]+?)\s*\|\s*(?P<red>\d+)\s*\|", re.M)


def _harness_mutations() -> list[tuple]:
    """Import the harness without running it."""
    spec = importlib.util.spec_from_file_location("_mut_harness", HARNESS)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return list(mod.MUTATIONS)


def _published() -> list[tuple[str, int]]:
    return [
        (m.group("mid"), int(m.group("red")))
        for m in _ROW.finditer(SPEC.read_text(encoding="utf-8"))
    ]


class TestThePublishedTableMatchesWhatTheScriptRuns:
    def test_the_parse_is_not_vacuous(self):
        rows = _published()
        assert len(rows) >= 6, (
            f"parsed only {len(rows)} mutation rows out of the specification. "
            f"Two different causes land here and the fix differs: either _ROW "
            f"has stopped matching the table's formatting, in which case fix "
            f"_ROW and not this floor, or a row was legitimately removed, in "
            f"which case lower the floor in the same change that removes it. "
            f"The floor exists because every check below would pass on an "
            f"empty list. Parsed ids: {[mid for mid, _ in rows]}"
        )

    def test_every_published_row_is_a_mutation_the_script_runs(self):
        published = dict(_published())
        harness = {m[0] for m in _harness_mutations()}
        orphans = set(published) - harness
        assert not orphans, (
            f"4.47 publishes rows {sorted(orphans)} that the harness does not "
            f"run, so their counts are unmeasured integers in the document "
            f"that forbids them."
        )

    def test_every_mutation_the_script_runs_is_published(self):
        published = dict(_published())
        missing = [m[0] for m in _harness_mutations() if m[0] not in published]
        assert not missing, (
            f"the harness runs {missing} but 4.47 does not list them. A "
            f"mutation the script measures and the document omits is how 4.46 "
            f"came to cite one row for another: there was no row to cite."
        )

    def test_each_published_count_matches_the_recorded_count(self):
        published = dict(_published())
        wrong = [
            (mid, published[mid], recorded)
            for mid, _label, _old, _new, _sites, recorded, _red in _harness_mutations()
            if mid in published and published[mid] != recorded
        ]
        assert not wrong, (
            f"published count != recorded count for {wrong} "
            f"(id, published, harness). Run "
            f"./venv/bin/python tests/tools/mutate_robots_bom.py and publish "
            f"what it measures."
        )


class TestACountIsNotAnIdentity:
    def test_mutations_that_share_a_count_record_their_red_set(self):
        """The defect itself: two mutations, same count, cited as one row."""
        mutations = _harness_mutations()
        counts: dict[int, list[tuple]] = {}
        for m in mutations:
            counts.setdefault(m[5], []).append(m)
        shared = [group for group in counts.values() if len(group) > 1]
        assert shared, (
            "no two mutations share a count any more, so this test is no "
            "longer exercising anything. If that is deliberate, delete it; if "
            "a row was dropped, put it back."
        )
        for group in shared:
            for mid, label, _old, _new, _sites, recorded, red in group:
                assert red is not None, (
                    f"{mid} ({label}) shares its count of {recorded} with "
                    f"{[g[0] for g in group if g[0] != mid]} but records no "
                    f"red set, so it cannot be told apart from them by result. "
                    f"That ambiguity is what let 4.46 cite the wrong row twice."
                )

    def test_no_two_recorded_red_sets_are_equal(self):
        seen: dict[frozenset[str], str] = {}
        for mid, _label, _old, _new, _sites, _recorded, red in _harness_mutations():
            if red is None:
                continue
            key = frozenset(red)
            assert key not in seen, (
                f"{mid} and {seen[key]} record the same red set, so the set "
                f"has stopped being an identity too."
            )
            seen[key] = mid


@pytest.mark.parametrize("mid", [m[0] for m in _harness_mutations()])
def test_the_specification_names_every_mutation_id(mid: str):
    """A row can exist and still not be referenced; this catches a stale id."""
    assert mid in SPEC.read_text(encoding="utf-8"), (
        f"{mid} is run by the harness but its id appears nowhere in the "
        f"functional specification"
    )
