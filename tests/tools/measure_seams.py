"""Reproduce the Phase 9 seam figures published in §4.44 of the functional spec.

Run it with no arguments, from the repo root:

    ./venv/bin/python tests/tools/measure_seams.py

It takes the pre-extraction `engine.py` from git (`0136348^`, the commit before
seam A was extracted) and the current one from the working tree, so there is
nothing to stage and nothing to keep in sync by hand.

ONE RULE, applied to both seams, stated here and in §4.44:

  A name CROSSES a seam when its FIRST binding in `run_crawl`'s own scope falls
  inside the region, and some statement below the region reads it. "Own scope"
  excludes bindings made inside nested definitions. Comprehension targets and
  module-level constants are excluded. Reads below the region count wherever
  they occur, including inside a nested definition.

  READ BY `_finish` counts reads anywhere in `_finish`'s body, independent of
  the cut, so the column means the same thing for both seams.

  A crossing name is HANDOVER-SAFE when nothing below the region writes it:
  not rebound, not mutated through append/extend/add/update/setdefault/pop/
  clear, and not assigned through a subscript. Only a handover-safe name can be
  returned in a record; the rest must stay in the caller's scope.

Why this exists: three revisions of §4.44 published these integers without the
rule that produced them, and a later QA gate corrected each one. The figures
are code now, not prose. See LEARNINGS.md, the 2026-11-30 R1-R6 entry.
"""
from __future__ import annotations

import ast
import subprocess

MUTATORS = {"append", "extend", "add", "update", "setdefault", "pop", "clear"}

# (label, source, region). Regions are the cut points section 4.44 names.
SEAMS = [
    ("A - preflight and discovery", ("git", "0136348^:api/crawler/engine.py"), 631, 831),
    ("B - queue and budget setup", ("tree", "api/crawler/engine.py"), 959, 1127),
]

# Seam A's input is a commit that will never change again, so its figures are
# recorded here rather than re-measured on every run. This is not a shortcut:
# CI checks out at depth 1 (`actions/checkout@v5` default), so `0136348^` is
# not present there and a live measurement would fail in CI while passing on
# every developer machine -- the same shape of bug as a dependency the code
# needs and does not declare. The values below were produced by this script's
# own `measure()` against that commit, and
# `tests/test_seam_figures_match_the_spec.py` re-derives them from git whenever
# the commit IS reachable, so the record cannot quietly drift from its source.
SEAM_A_RECORDED = {
    "crossing": 14,
    "read_by_finish": 8,
    "written_below": 4,
    "handover_safe": 10,
}
SEAM_A_PROVENANCE = "0136348^:api/crawler/engine.py, lines 631-831, measured 2026-11-30"


def seam_a_source_is_reachable() -> bool:
    """False in a shallow clone, where the pre-extraction commit is absent."""
    return subprocess.run(
        ["git", "cat-file", "-e", "0136348^:api/crawler/engine.py"],
        capture_output=True,
    ).returncode == 0


def _source(kind: str, ref: str) -> str:
    if kind == "git":
        return subprocess.run(
            ["git", "show", ref], capture_output=True, text=True, check=True
        ).stdout
    with open(ref, encoding="utf-8") as fh:
        return fh.read()


def measure(src: str, lo: int, hi: int) -> dict[str, list[str]]:
    tree = ast.parse(src)
    run_crawl = next(
        n for n in ast.walk(tree)
        if isinstance(n, ast.AsyncFunctionDef) and n.name == "run_crawl"
    )
    finish = next(
        (n for n in ast.walk(run_crawl)
         if isinstance(n, ast.FunctionDef) and n.name == "_finish"),
        None,
    )
    module_consts = {
        n.targets[0].id for n in tree.body
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
    }

    first: dict[str, int] = {}
    every: dict[str, list[int]] = {}

    def own_scope(node: ast.AST) -> None:
        """Walk `run_crawl` without descending into nested definitions."""
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                continue
            if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
                first.setdefault(child.id, child.lineno)
                every.setdefault(child.id, []).append(child.lineno)
            own_scope(child)

    own_scope(run_crawl)

    comp_targets = {
        t.id
        for n in ast.walk(run_crawl)
        if isinstance(n, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp))
        for g in n.generators
        for t in ast.walk(g.target)
        if isinstance(t, ast.Name)
    }
    read_below = {
        t.id for t in ast.walk(run_crawl)
        if isinstance(t, ast.Name) and isinstance(t.ctx, ast.Load) and t.lineno > hi
    }

    crossing = {n for n, ln in first.items() if lo <= ln <= hi} & read_below
    crossing -= comp_targets | module_consts

    written_below = {n for n in crossing if any(l > hi for l in every.get(n, []))}
    for n in ast.walk(run_crawl):
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                and n.func.attr in MUTATORS and n.lineno > hi
                and isinstance(n.func.value, ast.Name)
                and n.func.value.id in crossing):
            written_below.add(n.func.value.id)
        if (isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Store)
                and n.lineno > hi and isinstance(n.value, ast.Name)
                and n.value.id in crossing):
            written_below.add(n.value.id)

    finish_reads = (
        {t.id for t in ast.walk(finish)
         if isinstance(t, ast.Name) and isinstance(t.ctx, ast.Load)}
        if finish else set()
    )
    return {
        "crossing": sorted(crossing),
        "read_by_finish": sorted(crossing & finish_reads),
        "written_below": sorted(written_below),
        "handover_safe": sorted(crossing - written_below),
    }


def main() -> None:
    if not seam_a_source_is_reachable():
        print(f"NOTE: {SEAM_A_PROVENANCE.split(',')[0]} is not in this clone "
              f"(shallow checkout?); seam A is shown from SEAM_A_RECORDED.\n")
    print(f"{'Seam':<30} {'cross':>5} {'_finish':>8} {'written':>8} {'safe':>5}")
    results = {}
    for label, (kind, ref), lo, hi in SEAMS:
        if label.startswith("A") and not seam_a_source_is_reachable():
            counts = dict(SEAM_A_RECORDED)
            results[label] = None
        else:
            r = results[label] = measure(_source(kind, ref), lo, hi)
            counts = {k: len(v) for k, v in r.items()}
        print(f"{label:<30} {counts['crossing']:5} {counts['read_by_finish']:8} "
              f"{counts['written_below']:8} {counts['handover_safe']:5}")
    for label, r in results.items():
        if r is None:
            continue
        print(f"\n{label}")
        for key in ("crossing", "read_by_finish", "written_below", "handover_safe"):
            print(f"  {key:<16} {len(r[key]):3}  {r[key]}")


if __name__ == "__main__":
    main()
