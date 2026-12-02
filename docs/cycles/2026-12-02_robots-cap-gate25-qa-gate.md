# Robots-rule cap + report discovery lines — QA gate 25, `origin/main..HEAD` (10 commits)

**Range:** `origin/main` (`7571b20`, which is also `ee758ef^`) .. `HEAD` (`2c610fa`) —
`ee758ef`, `bd40e02`, `ec0c45f`, `93c62f2`, `72dad07`, `c79cd8c`, `17c234b`, `bd11eeb`,
`6db834a`, `2c610fa`.
**HEAD:** `2c610fa`. **Base:** `7571b20`.
**Reviewer:** external QA gate. Read-only on the live tree: no
`stash`/`reset`/`checkout`/`restore`/`clean`/`worktree`, no tracked file written.
Every mutant was built in a `git archive HEAD | tar -x` copy under
`~/.hermes/cache/scratch/gate25/`, each anchor asserted to occur exactly once and each
mutant asserted to differ from the source before it ran. The live tree was clean before
the review; afterwards the only change is this untracked report.

**Verdict: REJECTED — one blocking finding, and it is a claim, not code. The shipped
code, the suite, all nine §4.50 mutant figures and their red sets, the `/scan-page`
premise, the spec fold and every workflow rule are verified. But the sentence that says
the whole-document tests cover claims printed outside the block is false in the four
mixed cells: those six tests render none of them. A discovery claim printed after the
block window in a mixed state passes all 17 tests and tells a `/scan-page` reader
"XML sitemap: not found" when nothing looked.**

This is the fifth round on the batch and the fifth rejection on a published claim.
The code has been correct since `93c62f2`. Gate 24's B1 is applied as option (a): the
grid is real, the mixed cells are the four that kill gate 24's mutant, and every figure
in the table reproduces. What remains is the *window × grid* corner: the block oracle
sees every state only inside its window, and the whole-document oracle sees outside its
window only in the six states it renders.

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED — one finding, on a claim. Code, suite, all nine §4.50 figures and
         their red sets, gate 24's premise and the workflow are APPROVED. Nothing in
         api/ needs to change.

Range:    origin/main 7571b20..HEAD 2c610fa (10 commits)
Suite:    6736 passed, 3 skipped, 2 deselected, 22 warnings, EXIT 0, 371.27s on a
          clean re-run. First run (under concurrent frontend + mutant load) had one
          failure, tests/test_fix_focus_concurrency.py::
          test_a_tick_made_during_a_verify_is_not_discarded — a timing test with
          sleep(0.05)/sleep(0.15); 5/5 passes in isolation, green on the unloaded run.
          Not in the range; see N3.
Frontend: 55 files / 427 tests passed, EXIT 0 (no frontend file in the range).
Figures:  all nine §4.50 rows reproduce exactly at the 17-test scope — 12, 7, 7, 10,
          8, 10, 10, 4, 4 — and each red set is the one the prose describes.
Premise:  re-derived, not taken on trust. update_job on the scan-page path writes the
          robots.txt columns only (api/routers/crawl.py:2722-2729); get_summary maps
          the untouched sitemap column to found=None (sqlite_store.py:899-906). A
          real-store probe returns robots_txt={'found': True, ...},
          sitemap={'found': None, 'url': None, 'url_count': 0}.

B1 (THIS GATE) — the block window is not covered by the whole-document tests in the
  four mixed cells.
  Measured: the six whole-document tests (3 in TestTheLineMatchesTheFact, 3 in
  TestNotMeasuredIsNotAFinding) render (F,F), (T,T), (T,F), (None,None), ({},{}),
  keys-absent. None renders (T,None), (F,None), (None,T), (None,F).
  Mutant (17/17 green): after the "Sections omitted" block, emit
      if (_r is None) != (_s is None):
          _para(f"- XML sitemap: {'found' if _s else 'not found'}")
  On the measured /scan-page summary the generated PDF contains
  "XML sitemap: not found"; every probe in the file passes.
  False claims in docs: functional-specification.md:4842-4846 ("the six whole-document
  tests are what cover that"), :4837-4839 ("Nothing is sampled"), :4903-4908 ("What
  ended it ... no sample whose boundary can be described wrongly"), and the class
  docstring at tests/test_report_discovery_lines_are_true.py:305-310.

REQUIRED BEFORE RE-GATE — either
  (a) make the whole-document oracle cover the grid too: parametrise a set comparison
      over _STATES (the same ten cells). Verified here in a copy: HEAD 27 passed;
      the mutant above is red in found+unmeasured and notfound+unmeasured — the two
      cells where it states something false. The other two mixed cells emit a claim
      that duplicates the true one, so no oracle can call them wrong. This changes
      17 -> 27 tests: re-measure all nine figures at the new scope, in one pass, and
      move the file docstring roster, the §4.50 table and the LEARNINGS figures with
      them. Do not move denominators without numerators; that is the round-2 defect.
      The "Four rounds of review ... four claims" sentence becomes five.
  or
  (b) narrow the sentences to what is measured: the whole-document tests cover a claim
      outside the block in the six states they render; a claim outside the block in a
      mixed state is covered by nothing. State that as a third limit beside the window
      and _VOLATILE sentences. No test count changes under (b).

N1 (also fix the sentence, not blocking on its own) — the grid is over values, not over
  the wrappers that carry them. `_R[None]`/`_S[None]` are dicts with found=None; the
  store can also produce the key PRESENT with value None (sqlite_store.py:890-909
  initialise both to None; :950-951 always include both keys). Two mutants pass 17/17:
  present-None read as "not found" (false claim), and summary.get(key, {}).get(...)
  (AttributeError -> 500 REPORT_ERROR). I could not reach that shape through any
  product route: get_job parses the same JSON first (sqlite_store.py:2252), so the
  only routes are a mid-call DatabaseError on the discovery SELECT or the row vanishing
  between the two reads. "Two limits remain" is therefore a closed enumeration missing
  a third; add one present-None cell and say so, or narrow the sentence.

NEXT: do not take up a new item until this is re-gated. No pending spec is open in this
batch; nothing here is awaiting approval. The batch is unpushed, as the gate loop
expects. Code is approved and need not be touched.
```

---

## Evidence (every row from this gate's own runs)

| # | Check | Command | Result |
|---|---|---|---|
| 1 | Tree clean, scope | `git status --porcelain`, `git log --oneline origin/main..HEAD` | 0 modified; 10 commits `ee758ef..2c610fa`; base `7571b20` = `ee758ef^` |
| 2 | Diff shape | `git diff --stat origin/main..HEAD` | 13 files, +2235/−36; code is the 26-line caveats hunk (`report_generator.py`) and the 7-line cap deletion (`crawl.py`) |
| 3 | Full suite, unloaded | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6736 passed, 3 skipped, 2 deselected, 22 warnings, 371.27s, EXIT 0** — matches the claim |
| 4 | First full-suite run (loaded) | same, concurrent with `vitest` and mutant runs | **1 failed, 6735 passed, 3 skipped, 2 deselected, 450.21s** — the failure is `test_fix_focus_concurrency.py::...::test_a_tick_made_during_a_verify_is_not_discarded`; 5/5 passes in isolation; not in the range (N3) |
| 5 | Frontend | `cd frontend && npx vitest run` | **55 files / 427 tests passed**, 67.01s; no frontend file in the range |
| 6 | Lint | — | no `.jsx`/`.js` file in the range; nothing to lint |
| 7 | Static scan, added lines | `git diff origin/main..HEAD` over the four `.py` files for `os.system`, `shell=True`, `eval(`, `exec(`, `pickle`, `subprocess`, `AKIA`, private keys, f-string SQL | clean in all four; the repo-wide hits are gate-report prose quoting the patterns |
| 8 | Parity surfaces | `git diff --stat origin/main..HEAD -- docs/thresholds.md docs/issue-codes.md api/crawler/checkers/registry.py frontend/src/data/issueHelp.js` | empty — no numeric bound, no issue code, no parity surface changed |
| 9 | Test count | `pytest tests/test_report_discovery_lines_are_true.py --collect-only -q` | **17 tests collected**; the file's roster (6 whole-document + 10 block + 1 guard) matches |
| 10 | §4.50's nine figures | nine mutants in `git archive HEAD` copies, each run only against this file | **12, 7, 7, 10, 8, 10, 10, 4, 4 of 17** — every row matches the table (detail below) |
| 11 | Red sets as described | same runs, `-rf` | M3 red in the whole-document `one_of_each` plus six differing-value cells; M4/M5/M6/M7 red **only** in the block tests; M8 red in the three robots-unmeasured cells + keys-absent; M9 red in exactly the four mixed cells; M5 red in the eight cells with at least one line |
| 12 | `/scan-page` premise | real store probe (below) | robots `{'found': True, 'rules': ['User-agent: *']}`, sitemap `{'found': None, 'url': None, 'url_count': 0}` |
| 13 | Micro-spec lifecycle | `git log --name-status origin/main..HEAD -- docs/pending/` | `bd40e02` added `2026-12-01_report-discovery-truthiness.md`; `93c62f2` deleted it; §4.50 folded into the functional spec |
| 14 | Completion docs | `git diff origin/main..HEAD -- PLAN-V4.0.md CLAUDE.md TODO.md LEARNINGS.md` | V4 rows for §4.49/§4.50; pattern range widened P1–P33; P33 fix-log entry; adjacent items; TODO's "(42)" heading counts **42** items |
| 15 | Scope since the gate-24 rejections | `git log --oneline --stat 93c62f2..HEAD`, `git diff --stat 93c62f2..HEAD -- api/` | `bd11eeb` and `2c610fa` touch only `LEARNINGS.md`, the spec and the test file; **no source change since `93c62f2`** |
| 16 | Pushes | `git log origin/main..HEAD --oneline` | 10 commits unpushed — expected in the gate loop, nothing awaiting approval |

### §4.50's nine mutant figures — every row reproduced at 17

Built in `git archive HEAD` copies; each ran only
`tests/test_report_discovery_lines_are_true.py`.

| Mutation | Published | Measured | Red set (as characterised in the spec) |
|---|---|---|---|
| M1 original truthiness bug restored | 12 of 17 | **12** | 4 whole-document (both found / one of each / None-audit / empty wrapper) + 8 block cells |
| M2 field read, **wrapper** guarded | 7 of 17 | **7** | None-audit, empty wrapper + 5 block cells (all unmeasured-bearing states incl. the four mixed) |
| M3 loop collapsed to the robots fact | 7 of 17 | **7** | `one_of_each` + the 6 cells where the two facts differ — the row caught by both groups |
| M4 third line `llms.txt: found` | 10 of 17 | **10** | all 10 block cells |
| M5 every discovery line twice | 8 of 17 | **8** | the 8 cells with at least one line |
| M6 punctuated third label | 10 of 17 | **10** | all 10 block cells |
| M7 third line `llms.txt: present` | 10 of 17 | **10** | all 10 block cells |
| M8 third line only when robots not measured | 4 of 17 | **4** | unmeasured+found, unmeasured+notfound, unmeasured+unmeasured, keys-absent |
| M9 either fact measured emits both | 4 of 17 | **4** | found+unmeasured, notfound+unmeasured, unmeasured+found, unmeasured+notfound |

The file docstring's roster also holds as published: gate 23's three escape mutants
redden 10, 10 and 4; gate 24's reddens 4, all four mixed; duplication reddens 8.

---

## Findings

### B1 — "the whole-document tests are what cover that" is false in the four mixed cells

The claim, in three places:

- `docs/functional-specification.md:4842-4846` — "The comparison window starts at the
  block heading, so a claim printed outside the block is invisible to it — **the six
  whole-document tests are what cover that**".
- `tests/test_report_discovery_lines_are_true.py:305-310` — the class docstring's "a
  claim printed OUTSIDE the block is invisible here; the whole-document tests above are
  what cover that".
- `docs/functional-specification.md:4903-4908` — "What ended it was removing the
  judgement call — rendering the whole grid, so there is **no sample whose boundary can
  be described wrongly**."

The six whole-document tests render `(False,False)`, `(True,True)`, `(True,False)`,
`(None,None)`, `({},{})` and keys-absent. They render **no mixed state**, which is the
very state the grid was rebuilt to cover; the block test renders all four but cannot see
outside its window. The corner is therefore unowned: a claim printed after the
"Sections omitted from this report" heading, in a mixed state, is invisible to every
one of the 17 tests.

Measured mutant (17/17 green, `~/.hermes/cache/scratch/gate25/M12_outside_window_mixed`):

```python
    _r = (summary.get("robots_txt") or {}).get("found")
    _s = (summary.get("sitemap") or {}).get("found")
    if (_r is None) != (_s is None):
        _para(f"- XML sitemap: {'found' if _s else 'not found'}", gap=1)
```

inserted immediately after the omissions block (`report_generator.py:1039-1043`). Its
red set: none of 17. On the measured `/scan-page` summary the generated PDF contains
`"XML sitemap: not found"` while HEAD contains neither sitemap line — the P31 false
negative §4.50 exists to prevent, told to the one reader the grid was rebuilt for.

This is gate 24's finding transposed: there the false claim was inside the block in a
state the block oracle did not render; here it is outside the block in a state the
whole-document oracle does not render. The oracle now discriminates labels,
punctuation and vocabulary, so the remaining axis is placement × state, and each oracle
holds only one of the two axes.

**The bar — either (a) or (b), measured here.**

(a) Add a whole-document set comparison parametrised over `_STATES`. Verified in a copy
of HEAD's test file: 27 passed on the base, and the mutant above is red in exactly
`found+unmeasured` and `notfound+unmeasured` — the two cells where it states something
false. The other two mixed cells emit a line identical to the true claim, so no oracle
can call them wrong, and the gate does not claim otherwise. Adding ten tests moves the
denominator from 17 to 27: **all nine figures must be re-measured in one pass**, and the
module-docstring roster, the §4.50 table and the LEARNINGS paragraph must move with
them. The sentence "Four rounds of review on this section rejected four claims and no
code" becomes five.

(b) Narrow the three sentences above to what is measured: the whole-document tests
cover a claim outside the block in the six states they render, and a claim outside the
block in a mixed state is covered by nothing. Add that beside the existing window and
`_VOLATILE` limits. No count changes; no figure moves.

Either satisfies the gate. Leaving the sentences as they are does not: they are the
exact form of claim gates 21-24 rejected.

### N1 — the grid is over values, not over the wrappers that carry them (sentence fix, not blocking alone)

`_R[None]` and `_S[None]` are `{"found": None, ...}` dicts. The store's contract also
allows the key **present with value `None`**: `get_summary` initialises
`robots_info = sitemap_info = None` and, if the discovery `SELECT` raises
`aiosqlite.DatabaseError`, leaves them there while unconditionally writing both keys
into the summary (`sqlite_store.py:890-909`, `:950-951`). No cell renders that shape,
and two plausible changes pass 17/17:

- present-`None` read as a negative finding (17/17 green; emits `"robots.txt: not found"`
  and `"XML sitemap: not found"` for a summary whose columns could not be read);
- `summary.get(key, {}).get("found")` (17/17 green; raises `AttributeError`, which the
  router turns into **500 `REPORT_ERROR`**).

Honesty about reachability: I could not produce that shape through any product route.
`get_summary` calls `get_job` first, which parses the same `robots_txt_rules` JSON at
`sqlite_store.py:2252`, so corrupting the column raises there and never reaches the
caveats section. The remaining routes are a `DatabaseError` on the discovery SELECT and
the row disappearing between the two reads — fault paths, not states a reader reaches in
normal use. So this is a gap in the claim, not a demonstrated falsehood: "Two limits
remain, both stated in the test file" (`functional-specification.md:4842`) is a closed
enumeration missing this third case. One present-`None` cell plus a clause is enough;
it need not block on its own, but if (a) is taken anyway it is nearly free.

### N2 — dangling spec pointer (cosmetic)

`api/routers/crawl.py:2577` cites `docs/pending/2026-12-01_rescan-robots-rule-cap.md`,
deleted at the fold in `93c62f2`. The canonical text is §4.49. Other comments in the
range cite the functional specification directly; this one is the outlier.

### N3 — the first suite run's single failure was load, and the evidence is in this gate

Run 1 was concurrent with `vitest` and nine mutant runs; it failed
`test_a_tick_made_during_a_verify_is_not_discarded`, which holds a 0.05 s tick against a
0.15 s patched rescan. The file passes 7/7 in isolation (2.62 s), the single test passes
5/5 in isolation, and run 2 with no competing load is 6736/3/2 green. The test file was
last touched 2026-09-04 and `fix_focus` is outside this range. Reporting it because a
suite with a failure is not "green", and because the mechanism — wall-clock sleeps under
parallel load — is the same class the batch already flagged for
`test_regex_performance.py`.

---

## What this gate approves

- The fix itself (`report_generator.py:952-971`): both labels through one expression,
  `(_info or {}).get("found")`, `None` emits no line. Correct for every shape I could
  construct, including the present-`None` one (no exception; renders nothing).
- Gate 24's B1, applied as option (a): the ten-cell grid, literal expected lists,
  the four mixed cells, and the red set of the either-measured mutant (4, exactly the
  mixed cells).
- All nine published figures and every red-set characterisation in the §4.50 table,
  the module docstring and LEARNINGS.
- The `/scan-page` premise, re-derived: the scan path writes only the robots.txt
  columns; the store maps the untouched sitemap column to `found=None`; a real-store
  probe returns the mixed state.
- Workflow: pending spec added then deleted at the fold, §4.50 in the functional spec,
  `thresholds.md` untouched (no numeric bound changed), parity surfaces untouched,
  V4/LEARNINGS/TODO updated, TODO's "(42)" heading counts 42.

**State.** REJECTED on B1. Code approved and need not be touched. No pending spec open,
nothing awaiting approval. Do not take up a new item, and do not push, until the claim
is closed or narrowed and the batch is re-gated.
