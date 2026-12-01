# Phase 9 Gate 9 — QA gate, `origin/main..HEAD` (14 commits)

**Range:** `f74795a fead42c 49b3d84 bf086e6 4b9089c e236ec4 7853dab 1a81849 1784070 3edbbcf 833ca05 e5f8195 7fc08bc 3688e65`
**HEAD:** `3688e651be1f5fdc8eb4beb13a511a27666c8044`
**Reviewer:** external QA gate (read-only `git`; every mutation run in a `git archive` scratch copy outside the repo; no tracked file modified — `git status --porcelain` empty before and after)
**Verdict:** **APPROVED** — the harness rewrite, the new parity test and every figure in §4.46/§4.47 re-derive by measurement. Mutation four is M11; `a_non_leading_feff_is_not_stripped` is red under M11 and green under M7 and M10. The six counts (8/2/18/11/2/2), the three red sets, the two test-count claims (12, 13) and the 1784070 one-strip evidence all reproduce independently.

---

## Paste-ready block for Claude Code

```
VERDICT: APPROVED
Range: origin/main..HEAD (14 commits, f74795a..3688e65, HEAD 3688e65)
Suite:   6606 passed, 3 skipped, 2 deselected — ./venv/bin/python --strict-markers, EXIT 0 (340.61s)
Frontend: 427 passed / 55 files — EXIT 0
Static scan: 0 findings on added .py lines
Mutation script: 8 / 2 / 18 / 11 / 2 / 2 in a git-archive copy, EXIT 0,
                 robots.py restored (sha256 785bac44…b951ee before and after)
New test: 12 collected; test_spec_test_counts_are_real.py 13 collected — both match the spec

Verified true this gate (do not re-open):
  * M11 is live and non-vacuous: `text = text.removeprefix("\ufeff")` occurs once,
    at robots.py:178 inside _parse_robots; the bare call occurs twice, so the
    `text = ` prefix is load-bearing. M6/M7/M8/M9/M10 patterns occur 1/2/2/2/1,
    exactly as their rows say.
  * Three mutations redden two tests each, three different pairs:
      M7  lstrip, both sites      -> a_second_leading_u_feff_is_kept_as_content,
                                     only_one_bom_is_taken_at_the_front
      M10 replace, constructor    -> the_constructor_leaves_an_interior_u_feff_alone,
                                     only_one_bom_is_taken_at_the_front
      M11 replace, parse site     -> a_non_leading_feff_is_not_stripped,
                                     a_second_leading_u_feff_is_kept_as_content
  * a_non_leading_feff_is_not_stripped: red under M11, PASSES under M7, PASSES under M10
    (single-test runs, not inference from the red sets).
  * At 1784070, robots.py had exactly one strip: `text = text.lstrip("\ufeff")`
    at line 147, inside _parse_robots (def at 122). The constructor invariant did
    not exist. Mutation four cannot be the constructor. §4.46's attribution to M11
    is therefore correct by measurement.
  * The new test is not vacuous and is correctly scoped: it goes red when a
    harness mutation has no published row (fabricated M12), when a published row
    has no harness mutation (M11 row deleted), and when a count-sharing mutation
    records no red set (M7 set -> None). Importing the harness executes no
    mutation (robots.py sha unchanged).
  * The harness restores on the failure paths: missing suite -> `_red()` raises,
    finally restores, EXIT 1, sha unchanged; drifted site counts -> all rows
    flagged, EXIT 1, restored.
  * §4.47's counts table parses to exactly 6 rows (M6–M11), and the published
    three-way red-set breakdown matches the measured sets rows for row.
  * The disclaimer is accurate: the new test never reads §4.46's prose. Confirmed
    by A–E attacks, none of which touch 4.46.
  * Gate 8's O1 (docstring "four numbers") is fixed: now "a note of some numbers".

Non-blocking (none blocks the push):
  G9-O1  Anti-vacuity floor `len(rows) >= 6` equals the current row count exactly.
         A legitimate row removal fails with "the row pattern has stopped
         matching… Fix _ROW, not this floor", which misdirects the maintainer.
  G9-O2  "checks this table" (§4.47:4279) has an ambiguous referent: the table
         immediately above is the red-set breakdown, but the enumerated checks are
         of the counts table. The breakdown and the row labels are not compared to
         the harness, so a label swap between two same-count rows would pass. This
         is consistent with the published disclaimer, not a false claim.
  G9-O3  test_the_specification_names_every_mutation_id passes if the id appears
         anywhere in the spec, including the table itself; it catches a rename,
         not a wrong reference. Correctly described as "catches a stale id".
  G9-O4  _red() assumes the short-summary line carries no " - reason" suffix. On
         this pytest it does not. A future pytest that appends one fails loudly
         (recorded-set equality), so there is no silent-wrong path.
  G9-O5  Harness docstring says an unrelated uncommitted change to robots.py
         "would be at risk". It would not: the file is read into `original` and
         that exact text is restored. The restore assert is text equality while
         the claim is byte-identical; measured byte-identical here. Prose only.
  G9-O6  §4.47:4288 "The second is small because only two tests…" now dangles
         after the new three-row paragraph; "the second" (M7's row) has no
         antecedent left. Prose only.

Nothing here requires a code change before the push.
```

---

## What this gate reviewed

Gates 5–8 each rejected on a single claim. This batch is different in kind: HEAD
replaces prose with mechanism, adding `tests/test_mutation_table_matches_the_harness.py`
(134 lines, 12 tests) and rewriting `tests/tools/mutate_robots_bom.py` (174 lines).
It was reviewed as new test code. Prior-verified items (F1, F2, O1, O2, O4, O5, the
4.47 cut-down, the scope narrowing, N1, N2) were not re-litigated.

### The harness

- **Restores byte-identical.** Re-run in `git archive HEAD` copy outside the repo:
  `8 / 2 / 18 / 11 / 2 / 2`, `EXIT 0`, `restored byte-identical`, sha256
  `785bac44…b951ee` before and after.
- **Restores on error too.** With the suite deleted, `_red()` raises, `finally`
  writes `original` back, `restored byte-identical` prints, `EXIT 1`, sha unchanged.
- **No vacuous mutation.** Pattern counts measured against the file, not accepted:
  `_INIT` 1, `_RP` 2, `_CTOR` 1, `_PARSE` (with `text = `) 1, bare
  `text.removeprefix("\ufeff")` 2. With the parse-site strip removed, the runner
  flags M7/M8/M9/M11 with "pattern occurs N times, the row says M" and exits 1 —
  the count assertion is the anti-vacuity guard it claims to be.
- **The `text = ` prefix is load-bearing.** The bare call matches twice (inside
  `raw_text.removeprefix` at :68 and at :178); the prefixed pattern matches once.
  Dropping the prefix would either fail the row's count or corrupt the constructor
  site.
- **`_red()` summary parser.** Old bug (`"8"` inside `"18"`) is gone: the regex
  `(\d+) failed` reads 18 from `18 failed, 13 passed`; M8 reported 18 in the live
  run. The cross-check `stated != len(red)` raises rather than reporting a wrong
  number, and a FAILED line whose leaf name is duplicated would shrink the set and
  trip it. No silent-wrong path found. It fails loudly on a missing suite, a
  collection error, duplicate leaf names and a changed summary format.

### The new test (`tests/test_mutation_table_matches_the_harness.py`, 12 tests)

Collected 12. Importing the harness is side-effect free (robots.py sha unchanged).
`_published()` returns exactly the six counts rows — the three red-set breakdown
rows do not match `_ROW` because their second cell is not an integer.

Attacks, each on a fresh copy:

| Attack | Result |
|---|---|
| A. Delete M11's published row (harness runs it) | 2 failed: `test_every_mutation_the_script_runs_is_published`, `test_the_parse_is_not_vacuous` |
| B. Publish fabricated M12 (harness does not run it) | 1 failed: `test_every_published_row_is_a_mutation_the_script_runs` |
| C. M7 set to `None` while sharing count 2 | 1 failed: `test_mutations_that_share_a_count_record_their_red_set` |
| D. Break the row separator, parser matches nothing | 2 failed: `test_the_parse_is_not_vacuous`, `test_every_mutation_the_script_runs_is_published` |
| E. Duplicate M7 row with contradictory count 99 | 1 failed: `test_each_published_count_matches_the_recorded_count` |

Both conditions the commit claims to close are red by default. The floor is real
(D), though coupled to the exact row count (G9-O1).

### The attribution, by measurement

Independent script (does not reuse the harness parser), one mutation per fresh
copy of the archive:

| Mutation | Site | Red | Red tests |
|---|---|---|---|
| M7 | `lstrip` both sites | 2 | `a_second_leading_u_feff_is_kept_as_content`, `only_one_bom_is_taken_at_the_front` |
| M10 | `raw_text.replace` constructor | 2 | `the_constructor_leaves_an_interior_u_feff_alone`, `only_one_bom_is_taken_at_the_front` |
| M11 | `text.replace` parse site | 2 | `a_non_leading_feff_is_not_stripped`, `a_second_leading_u_feff_is_kept_as_content` |

Single-test runs: `test_a_non_leading_feff_is_not_stripped` → **1 passed** under M7,
**1 passed** under M10, **1 failed** under M11. §4.46's claim is true.

At `1784070`, `git show 1784070:api/crawler/robots.py` has exactly one strip:
`text = text.lstrip("\ufeff")` at line 147; `def _parse_robots` is at line 122,
`RobotsData.__init__` at 35. No constructor invariant existed. Mutation four cannot
be the constructor-site mutation.

### The table and the counts

`_published()` → `[('M6', 8), ('M7', 2), ('M8', 18), ('M9', 11), ('M10', 2), ('M11', 2)]`.
Independent re-measurement of the three not covered above: M6 8, M8 18, M9 11.
All six figures reproduce. The published three-way breakdown matches the measured
sets exactly.

Collect-only: `test_mutation_table_matches_the_harness.py` **12**;
`test_spec_test_counts_are_real.py` **13**. The spec's "(12 tests)" and "(13 tests)"
are both real, and the 12 is itself pinned by the 13 via
`test_a_published_test_count_matches_the_file[…-12]`.

### Scope honesty

§4.47 says the new test does not check §4.46's prose. Accurate: the test parses
only the counts table and the harness list; it never reads 4.46, and no attack on
it (A–E) involves 4.46. The sentence does not over-claim coverage of 4.47's own
red-set table either — that table is also unchecked (G9-O2), and the paragraph's
"so that a reader has something to run" correctly leaves it to a human. Not an
under- or over-statement.

---

## Evidence table

| # | Check | Command (from repo root unless noted) | Observed |
|---|---|---|---|
| 1 | Tree untouched | `git status --porcelain` before and after | 0 lines both times |
| 2 | Range | `git rev-list --count origin/main..HEAD`; `git rev-parse HEAD` | 14; `3688e65…` |
| 3 | HEAD content | `git show --stat 3688e65` | gate-8 doc, `docs/functional-specification.md`, new test (134 lines), harness (143 lines) |
| 4 | Backend suite | `./venv/bin/python -m pytest tests/ -q --strict-markers -p no:cacheprovider` | **6606 passed, 3 skipped, 2 deselected**, 22 warnings, 340.61s, EXIT 0 |
| 5 | Frontend suite | `cd frontend && npx vitest run` | **55 files / 427 tests passed**, EXIT 0 |
| 6 | Archive copy | `git archive HEAD \| tar -x -C $SCRATCH` (outside repo) | sha256 `785bac44…b951ee`, same as commit message |
| 7 | Harness | `./venv/bin/python $SCRATCH/tests/tools/mutate_robots_bom.py` | M6 8 ok, M7 2 ok, M8 18 ok, M9 11 ok, M10 2 ok, M11 2 ok; "restored byte-identical"; EXIT 0; post-run sha identical |
| 8 | Occurrence counts | `grep`/`str.count` on `robots.py` | `_INIT` 1, `_RP` 2, `_CTOR` 1, `_PARSE` 1, bare call 2 |
| 9 | Independent M7/M10/M11 | fresh copy per mutation, `pytest tests/test_robots_bom_and_groups.py -q` | 2 failed each; sets as in the table above |
| 10 | Named test under each | `pytest …::test_a_non_leading_feff_is_not_stripped` | M7 1 passed; M10 1 passed; M11 1 failed |
| 11 | 1784070 evidence | `git show 1784070:api/crawler/robots.py \| grep -n 'lstrip\|^def '` | one strip at :147; `_parse_robots` at :122 |
| 12 | Independent M6/M8/M9 | fresh copies, same suite | 8 / 18 / 11 failed |
| 13 | New-test count | `pytest … --collect-only -q` | 12 collected |
| 14 | Spec-count test | same | 13 collected |
| 15 | Attacks A–E | `pytest tests/test_mutation_table_matches_the_harness.py` in mutated copies | as tabulated above |
| 16 | Import side-effect | sha256 of `robots.py` around `exec_module` | unchanged (`785bac44…`) |
| 17 | Restore on error | suite deleted / parse strip removed, rerun harness | EXIT 1, "restored byte-identical", sha unchanged |
| 18 | Suite delta | collect-only at `7fc08bc` vs HEAD, `comm` | 6595 → 6609 (+14 = 12 new tests + 2 count-claim parametrizations; 1 rename shows as remove+add) |
| 19 | Static scan | `git diff origin/main..HEAD -- '*.py' \| grep '^+' \| grep -F …` | 0 hits (fixed-string scan, exit 1) |
| 20 | Table parses to 6 | `_published()` via the test's own `_ROW` | `M6 8, M7 2, M8 18, M9 11, M10 2, M11 2` |
| 21 | Gate-8 gap named | `grep -n 'no test compares\|MUTATIONS' docs/cycles/2026-12-01_phase9-gate8-qa-gate.md` | :155–159, "No parity test between the §4.47 table and the harness list" |
| 22 | No pending item left | `ls docs/pending/2026-11-30_robots-bom-parser.md` | absent (deleted at completion) |
| 23 | Numeric bounds unchanged | `git diff --name-only origin/main..HEAD \| grep thresholds` | none |
| 24 | Prior O1 fixed | `grep -n 'some numbers' tests/tools/mutate_robots_bom.py` | :17, "a note of some numbers" |

## Workflow compliance

- Gate waiver applies: gate 8's report is the specification of this defect
  ("no test compares the 4.47 table to the MUTATIONS list"), so no `docs/pending/`
  snippet was required. The waiver's scope rule is respected — the new test and the
  harness rewrite are that finding, not adjacent work.
- The functional-specification edits are corrections of false statements (§4.46's
  attribution, §4.47's 12→13, five→six, the row table); the protected files were
  otherwise untouched, and `docs/thresholds.md` did not change.
- `TODO.md` and `LEARNINGS.md` were updated earlier in the range; `PLAN-V4.0.md`
  gains its line. No production code changed in this commit.
- 14 commits remain unpushed pending this verdict; the next step is the push.

## State

- Gate file: this file. Working tree clean; no tracked file modified. All mutation
  work ran in `~/.hermes/cache/scratch/gate9-*` copies outside the repo.
- No pending spec is approved or implemented by this gate.
