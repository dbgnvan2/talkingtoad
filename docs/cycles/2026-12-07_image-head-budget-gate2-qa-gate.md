# QA gate (2) — §4.53 image-HEAD budget (2026-12-07)

**Date:** 2026-12-07
**Range:** `origin/main..HEAD` = `4b5eb3e..64ffc7b`, two commits: `df3c15e` (the
redesign) and `64ffc7b` (the previous gate report, committed unedited).
**Reader:** external gate, fresh context, read-only git. No working-tree
mutation; no stash/checkout/restore/reset/clean/worktree. Every mutant copy was
built with `git archive HEAD | tar -x` under
`/Users/davemini/.hermes/cache/scratch/gate-ihb2/`, outside the repo. The only
file this gate writes is this report.

---

## Verdict

```
REJECTED — the mechanism is correct and every behavioural claim reproduces, but two
published claims are false at this commit: the 22.7 s figure for the production-10 s
run (correct: 42.7 s), and "four bounds on the number, no comparison of a constant
with itself" (one of the four is exactly that comparison).

Range: origin/main..HEAD = df3c15e + 64ffc7b.  Files: tests/test_image_head_pass_keeps_its_partials.py,
docs/functional-specification.md, TODO.md, LEARNINGS.md, PLAN-V4.0.md, docs/cycles/ (the prior report).
No api/ or frontend/ change (git diff --name-status).  thresholds.md untouched.
Backend 6976 passed / 3 skipped / 2 deselected in 255.77 s (one run; count matches the
published 6976, time is this machine vs the published 247-249 s).  Frontend 437 passed /
56 files.  Static scan of added lines: no code hits.

B1. §4.53 line 5306-5307: "the production 10 s, which measured 22.7 s".  Measured here
    on a git-archive copy with _HEAD_BUDGET_S = 10.0: the file takes 42.73 s, because the
    four partial-result cases each wait the budget out (4 x 10 s).  22.7 s was the first
    draft's figure at a 5.0 s budget (the previous gate measured 22.84 s); it was carried
    into a claim about 10 s without re-measuring.  The same sentence in the test docstring
    (line 338) adds "and stayed green", which is also false at HEAD: at 10 s two guards
    fail (M4).  LEARNINGS.md:337 repeats 22.7 s for "the production value".

B2. §4.53 line 5283: "Four bounds on the number, no comparison of a constant with itself."
    One of the four, test_the_fixture_applies_the_module_budget, is exactly
    `engine._IMAGE_HEAD_BUDGET_S == _HEAD_BUDGET_S` — the comparison the paragraph
    criticises three sentences earlier.  It cannot fail from a change to the constant; it
    fails only when the fixture is removed (M5).  The class docstring (lines 313-321) says
    "Every assertion here is a bound on the number, never a comparison of a constant with
    itself" and then hosts that assertion as its first test; LEARNINGS:337 and the df3c15e
    message repeat "four bounds on the number"; §4.53:5317 says "four bounds on the budget".
    The guard set is sound (three numeric bounds + one fixture-wiring pin, each with a
    distinct red set under M3/M4/M5) — the defect is the claim, not the tests, so the
    remedy is prose-only: describe it as three bounds plus a wiring pin, or replace the
    wiring test with a fourth numeric relation.

Everything else reproduces exactly: 15 collected at HEAD vs 11 at origin/main; the file at
2.0 s runs 10.70 s vs 3.05 s at origin/main; test_spec_test_counts_are_real 21; TODO
Adjacent header (47) with 47 bullets; all five mutations (3/12, 8/7, 1, 2, 1) with the
published red names; delay tolerance 120 ms -> 15 pass, 1.5 s -> 15 pass, 2.5 s -> 7 fail.
No production code changed, so no dashboard surface can disagree with a crawl.

No pending spec is involved: docs/pending/2026-12-07_image-head-healthy-run-budget.md is
absent, and nothing outside docs/cycles/*.md references it.  The remedy is confined to
§4.53, LEARNINGS.md and the test docstring/class docstring — no test logic change is
required to pass this gate.  Do not take up another pending spec on the strength of this
reading; re-gate after the prose correction.
```

---

## Evidence

Every row was run in this gate. Times are this machine's.

| # | Command | Output |
|---|---|---|
| 1 | `git log --oneline origin/main..HEAD` | `64ffc7b`, `df3c15e` — two commits |
| 2 | `git diff --name-status origin/main..HEAD` | 6 files: LEARNINGS.md, PLAN-V4.0.md, TODO.md, docs/cycles/…qa-gate.md (A), docs/functional-specification.md, tests/test_image_head_pass_keeps_its_partials.py |
| 3 | `git diff origin/main..HEAD -- api/ frontend/` | empty |
| 4 | `./venv/bin/python -m pytest tests/ -q -p no:cacheprovider --tb=short` | `6976 passed, 3 skipped, 2 deselected, 22 warnings in 255.77s` |
| 5 | `cd frontend && npx vitest run` | `Test Files 56 passed (56)`, `Tests 437 passed (437)`, 6.76 s |
| 6 | `pytest tests/test_image_head_pass_keeps_its_partials.py --collect-only -q` | `15 tests collected` |
| 7 | same, in a `git archive origin/main` copy | `11 tests collected` |
| 8 | `pytest tests/test_spec_test_counts_are_real.py --collect-only -q` | `21 tests collected` |
| 9 | file alone at HEAD, `--durations=20` | `15 passed in 10.70s`; four partial-result cases 2.24–2.26 s each |
| 10 | file alone at origin/main | `11 passed in 3.05s` |
| 11 | `awk` over the TODO Adjacent section | header `(47)`, 47 bullets |
| 12 | `git ls-tree -r --name-only origin/main docs/pending/` vs `HEAD` | 28 / 28 — unchanged; the batch's pending file is not among them |
| 13 | grep for `image-head-healthy-run-budget`, `flaky on a loaded machine` outside docs/cycles | no hits; `TODO.md` has no image-head entry left |
| 14 | static scan of added lines (`os.system`, `shell=True`, `eval(`, `exec(`, `pickle`, `subprocess`, `SECRET`, `TOKEN`, `api_key`, `password`) | no code hits; only the prior gate report's own row 11 text matches |
| 15 | `sed -n 303,311p docs/thresholds.md` | HEAD metadata pass: 10 s, `TT_IMAGE_HEAD_BUDGET_S` |
| 16 | `sed -n 4258,4264p docs/functional-specification.md` | `tests/test_spec_test_counts_are_real.py` (21 tests) |
| 17 | `git rev-parse 9656a75^ df3c15e^ origin/main` | all three = `4b5eb3e`; df3c15e is an amended version of 9656a75, consistent with 64ffc7b's message |

### Mutations (each on a `git archive HEAD` copy, each asserted live before running)

| Id | Mutation | Site | Result |
|---|---|---|---|
| M1 | all-or-nothing `wait_for(gather(...))` restored | `api/crawler/engine.py` HEAD pass | **3 failed / 12 passed** (10.67 s) — the three names in the commit, in both files |
| M2a | HEAD entry kept, `file_size` forced to `None` | `engine.py` cache write | **7 failed / 8 passed** (10.69 s) |
| M2b | HEAD contributes no metadata at all | `engine.py` cache write | **8 failed / 7 passed** (10.78 s) |
| M3 | `_HEAD_BUDGET_S = 0.1` | `tests/…:105` | **1 failed** — `test_the_budget_is_far_above_the_work_it_times` (3.20 s) |
| M4 | `_HEAD_BUDGET_S = 10.0` | `tests/…:105` | **2 failed** — `test_the_budget_still_expires_before_the_slow_host_answers`, `test_the_budget_stays_below_the_production_default`; **42.73 s** |
| M5 | fixture applies nothing | `tests/…:123` | **1 failed** — `test_the_fixture_applies_the_module_budget`; 42.63 s |

M1's three: `test_a_hanging_host_leaves_the_other_sizes_intact`,
`test_a_hanging_host_does_not_hide_three_oversized_images`,
`test_the_pass_reports_what_it_attempted_and_answered` — the same three the
pre-fix file reddened.

M2b's eight are the completion-dependent set the commit names: both
`TestTheHealthyRun` cases, four of the five `TestOneSlowHost*` cases (all but
`test_the_slow_images_own_size_is_never_a_fabricated_zero`), and both
`TestTheShortfallIsRecorded` cases.  M2a reddens seven of the same eight:
`test_a_healthy_pass_reports_a_full_house` asserts `attempted == answered == 4`
and `timed_out == 0`, not a size, so a literal size-only mutation leaves it
green.  "Contribute no sizes" is therefore imprecise: the 8 needs "contributes
no metadata", and a size-only mutation gives 7.

### Disturbance tolerance (delay injected into the three FAST HEAD mocks)

| Delay | Result |
|---|---|
| 120 ms | 15 passed (11.59 s) |
| 1.5 s | 15 passed (19.89 s) |
| 2.5 s | 7 failed / 8 passed (22.89 s) — the same seven M2a reddens |

So the 2.0 s budget is not immunity to a stall; it is a 60x margin over the
slowest measured completing pass, and the published table is accurate.

---

## Point-by-point against the brief

**1. Are all eight completion-dependent cases covered?** Yes. One autouse
fixture (`tests/…:112-123`) sets `_IMAGE_HEAD_BUDGET_S = 2.0` for every test in
the module; the per-class mechanism (`_EXPIRING_BUDGET_S`, `_COMPLETING_BUDGET_S`,
the class override) is gone from the tree. No other test file patches the
constant (grep: only this file), and the four expiry cases expire against
`_HANG_S = 30`, not against a tiny budget. The residual is the one the design
states: a wall clock can always be lost, and a 2.5 s stall reddens seven — the
redesign widens the margin from 3x to 60x rather than removing the race.

**2. Is each of the four new guards a test that can fail?** All four can fail
under a mutation written against them (M3/M4/M5, distinct red sets), so none is
a tautology in the strict sense. But the first is a fixture-wiring pin, not a
bound on the number: it is the `engine attribute == test literal` comparison the
class docstring and §4.53 say was removed. That is B2 — the description is
wrong, the guard is useful.

**3. Does the file still detect the defect it exists for?** Yes, identically.
M1 gives 3 failed / 12 passed with the same three names the 11-test file
reddened, deterministically. The file grew by four guards, none of which changes
the defect's detection.

**4. Is every published figure true at this commit?**
- 15 collected vs 11 before — **true** (rows 6, 7); `(15 tests)` at §4.53:5316 true.
- `tests/test_spec_test_counts_are_real.py` (21 tests) at line 4261 — **true** (row 8).
- TODO Adjacent (47) with 47 bullets — **true** (row 11).
- "3 failed / 12 passed" (M1), "8 failed / 7 passed" (M2b), "1" (M3), "2" (M4),
  "1" (M5) — **all reproduce**.
- 120 ms / 1.5 s / 2.5 s table — **true**.
- 10.7 s at 2.0 s and 3.1 s before — **true** (10.70 / 3.05).
- **22.7 s for the production 10 s — false.  Correct: 42.73 s** (M4).  §4.53:5306,
  the test docstring at line 338 (which also says "stayed green"; it does not —
  two guards fail), and LEARNINGS:337 ("raising it to the production value",
  a figure that belongs to the first draft's 5.0 s run).
- **"Four bounds on the number" — false** (B2), in §4.53:5283 and :5317,
  LEARNINGS:337, and the df3c15e message.
- "Making the HEAD pass contribute no sizes reddens all eight" — the 8 is right
  for the completion set, but the mutation as described (no sizes) gives 7; the
  8 requires dropping the metadata entry (M2a vs M2b).
- "eight of its tests assert that the three well-behaved images are measured" —
  loose: five assert the three FAST sizes, one asserts the fourth image's size,
  one asserts `sized == 3`, one asserts all four answered.  Eight is the right
  count for "requires HEAD metadata", not for "asserts the three are measured".
- "Four of them assert both halves at once: the slow host's HEAD is cancelled
  while the other three survive" — only
  `test_the_pass_reports_what_it_attempted_and_answered` asserts both halves;
  the erroring and 404 cases involve no cancellation at all.  The four
  partial-result cases each assert one half or the other.
- The instrumented 3.5 ms–33 ms range is an authored measurement this gate did
  not reproduce; the derived 3x/60x arithmetic follows from it, and nothing else
  in the batch depends on it.

**5. Did completion leave anything dangling?** The batch's pending file is gone,
`TODO.md` has no image-head entry, and no file outside `docs/cycles/*.md`
references the deleted pending file or the removed flake entry (row 13).
`docs/pending/` is *not* empty — it holds 28 tracked pending specs — but it held
the same 28 at `origin/main`; this batch neither added nor removed any, so
nothing of this batch dangles.  (The same "empty" wording appeared in the
previous gate report and was equally untrue of the tree; it is a standing repo
state, not this batch's residue.)

**6. Can anything here make the dashboard disagree with a crawled site?** No.
The range touches only tests and docs; `api/`, `frontend/`, `registry.py`,
`issueHelp.js` and `thresholds.md` are untouched (rows 2, 3, 15).  The claim
holds.

---

## Findings

**Blocking.**

- **B1 — wrong measured figure in the canonical spec.** §4.53:5306-5307 says the
  production-10 s run of this file "measured 22.7 s"; it measures **42.73 s**
  (M4), because all four partial-result cases now wait the module-wide budget
  out.  The same 22.7 s is in the test docstring (line 338), where "stayed
  green" is also false at HEAD (M4 reddens two guards), and in LEARNINGS:337,
  where the figure is attributed to the production value but was measured at
  5.0 s on the superseded first draft (previous gate: 22.84 s).
- **B2 — false description of the guard set.** "Four bounds on the number, no
  comparison of a constant with itself" (§4.53:5283; also :5317, LEARNINGS:337,
  df3c15e) is contradicted by
  `test_the_fixture_applies_the_module_budget`, which is exactly that
  comparison and cannot fail from a change to the constant.  The class docstring
  (313-321) makes the same claim immediately above its own first test.  The
  three numeric bounds plus the wiring pin are sound; the sentence must say so.

**Non-blocking, named.**

- N1. "Making the HEAD pass contribute no sizes reddens all eight" — 7 under a
  size-only mutation (M2a), 8 only when the metadata entry is dropped (M2b).
- N2. "Eight of its tests assert that the three well-behaved images are
  measured" — five assert the sizes; eight is the metadata-dependence set.
- N3. "Four of them assert both halves at once" — one does; see above.
- N4. `test_the_budget_stays_below_the_production_default` hard-codes `10.0`
  rather than deriving it from the production default, so the bound silently
  stops tracking `TT_IMAGE_HEAD_BUDGET_S` if that moves.  (The previous gate's
  N3, still present.)
- N5. Pre-existing, outside this diff:
  `test_the_budget_and_concurrency_are_not_magic_constants` ends with
  `assert "TT_IMAGE_HEAD_BUDGET_S" not in os.environ or True`, which can never
  fail.  Not introduced here; worth a separate touch.
- N6. The class docstring says "three relations" and the suite has four tests;
  harmless, but it is the same sentence that contains B2.

---

## State

- Verdict: **REJECTED** (two blocking findings, both prose; no test logic or
  production code is in question, and every behavioural figure reproduces).
- Working tree: clean before and after; this gate's only addition is this file,
  untracked.
- Next: correct §4.53 (22.7 -> 42.73; "four bounds on the number" -> three
  numeric bounds plus a fixture-wiring pin), the matching test docstrings, and
  LEARNINGS:337, then re-gate.  Nothing awaits approval in `docs/pending/` for
  this batch.
