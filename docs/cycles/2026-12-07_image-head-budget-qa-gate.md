# QA gate — §4.53 image-HEAD budget (2026-12-07)

**Date:** 2026-12-07
**Range:** `origin/main..HEAD` — `9656a75` (one commit: test file + four docs)
**Reader:** external gate, fresh context, read-only git. No working-tree mutation; no
stash/checkout/restore/reset/clean/worktree. Pre-fix and mutant copies built with
`git archive <ref> | tar -x` into `/tmp`, outside the repo.

---

## Verdict

```
REJECTED — the mechanism is right and every mutation figure reproduces, but the fix is
scoped to the two tests that were observed failing and one published count is wrong.

Range: origin/main..HEAD = 9656a75 only.  Files: tests/test_image_head_pass_keeps_its_partials.py,
docs/functional-specification.md, TODO.md, LEARNINGS.md, PLAN-V4.0.md.  No api/ change.
Backend 6975 passed / 3 skipped / 2 deselected — three runs, 250.22 / 247.04 / 247.68 s
(the commit publishes 240-245 s; the difference is this machine, not the claim).
Frontend 437 passed / 56 files.  Static scan on added lines: clean.  thresholds.md untouched.

B1. The file still races its own budget, in six tests.  §4.53 diagnoses the defect as "a
    class that asserts every HEAD finishes" and fixes one class.  The shipped file has a
    second test asserting exactly that:
    TestTheShortfallIsRecorded::test_a_healthy_pass_reports_a_full_house asserts
    `attempted == answered == 4` and `timed_out == 0` on the 0.1 s default — the same
    completion assertion, on the same racing value.  Six tests in total depend on four mocked
    HEADs finishing inside 0.1 s.  Measured on an archive copy: a 120 ms delay on those mocked
    responses (20 % past the budget, a smaller disturbance than the event-loop starvation that
    produced the observed [None, None, None]) gives 6 failed / 8 passed — exactly those six,
    while the two moved to 5.0 stay green.  The fix is real for the two cases it touches and
    leaves the file's exposure largely in place; "the suite is green" is still a probabilistic
    claim for this file, which is the thing §4.53 says the fix restores.

B2. The commit message publishes "3 failed / 10 passed" for the 14-case file.  Measured, three
    consecutive runs: 3 failed / **11** passed.  14 − 3 = 11, and the same message says the
    file "goes from 11 collected to 14"; 3 + 10 = 13 contradicts both.  (The 11-case file's
    "3 failed / 8 passed" is correct.)

Everything else in the message and in §4.53 reproduces: 14 collected against 11 at origin/main;
test_spec_test_counts_are_real 20 -> 21; TODO Adjacent 48 -> 47 with 47 bullets counted;
the wait_for(gather(...)) mutation reddens the same three cases in both files, 3 of 3 runs
identical, 3 failed / 8 passed on the 11-case file; fixture-ignores-the-class-attribute reddens
1 of 14; a HEAD pass that contributes no sizes reddens both healthy-run cases; raising the
default to 5.0 reddens exactly the two new guards and takes the file 22.84 s against 3.02 s
(the published 22.7 / 3.1).

Non-blocking, named:
(N1) §4.53's "measured, raising the default to the completing value leaves the file green and
     merely slow ... and nothing else in the file notices" is present tense and false at HEAD:
     raising it reddens two tests — the guards added for it.  It describes the superseded
     13-test intermediate, and LEARNINGS.md:336 says the same thing in the past tense correctly.
(N2) The `== _EXPIRING_BUDGET_S` assertion was not replaced; it survives three lines above the
     numeric bound, in the other arm.  The pair is sound (one pins the fixture's fallback, the
     other pins the magnitude — see M1/M3 below), but "the guard now asserts <= 0.5" is a
     supplement, not a replacement, and the `==` still cannot fail from a change to the constant.
(N3) 0.5 and 10.0 are bare literals in the test file with no stated derivation, and 10.0
     duplicates the production default as a literal rather than deriving it.
(N4) docs/pending/2026-12-07_image-head-healthy-run-budget.md was never committed (it was an
     untracked file at gate 13, gone now); previous cycles committed their pending files and
     deleted them.  Nothing dangles, but the approval leaves no trace in git.

Remedy is small and inside this file: give the completing budget to every test that asserts
completion rather than expiry (TestTheShortfallIsRecorded::test_a_healthy_pass_reports_a_full_house
at minimum, and decide deliberately for the four TestOneSlowHost* cases, which need the budget
short enough to expire against a 30 s hang and long enough for three fast mocks — 1.0 s does
both), or keep the TODO adjacent that says the residual remains.  Do not widen the claim.
```

---

## Evidence

Every row below was run in this gate. Times are this machine's.

| # | Command | Output |
|---|---|---|
| 1 | `git log --oneline origin/main..HEAD` | `9656a75 test(images): give the healthy-run case a budget it is not racing` — one commit |
| 2 | `git status --porcelain` | empty at session start (clean tree) |
| 3 | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` ×3 | `6975 passed, 3 skipped, 2 deselected` — 250.22 s, 247.04 s, 247.68 s |
| 4 | `cd frontend && npx vitest run` | `Test Files 56 passed (56)`, `Tests 437 passed (437)`, 6.98 s |
| 5 | `pytest tests/test_image_head_pass_keeps_its_partials.py --collect-only -q` (HEAD) | `14 tests collected` |
| 6 | same, in a `git archive origin/main` copy | `11 tests collected` |
| 7 | `pytest tests/test_spec_test_counts_are_real.py --collect-only -q` (HEAD / origin) | `21` / `20` |
| 8 | `awk` over the TODO Adjacent section (HEAD / origin) | header `(47)` with 47 bullets / header `(48)` with 48 bullets |
| 9 | file alone ×8, whole file | `14 passed` each, 2.92–3.13 s |
| 10 | `git diff --name-only origin/main..HEAD` | 5 files; none under `api/`; `docs/thresholds.md` absent |
| 11 | static scan of added lines (`os.system`, `shell=True`, `eval(`, `exec(`, `pickle`, `subprocess`, `SECRET`, `TOKEN`, `api_key`, `password`) | no hits |
| 12 | `git log --all --name-status -- docs/pending/*` | every prior pending file is `A` then `D`; `2026-12-07_image-head-healthy-run-budget.md` has no history at all |
| 13 | grep for stale siblings of the corrected sentences (`_EXPIRING_BUDGET_S`, `image_head_budget_s`, `flaky on a loaded machine`) across `*.md`/`*.py` | only the shipped test file, §4.53, LEARNINGS — no standing copy of the old wording |

### Mutations (each on a `git archive` copy, each verified live before running)

| Id | Mutation | Site | Result |
|---|---|---|---|
| M0 | all-or-nothing `wait_for(gather(...))` restored | `api/crawler/engine.py:1980` (HEAD copy) | **3 failed / 11 passed**, 3 of 3 runs, same three names |
| M0′ | same mutation | origin/main copy (11-case file) | **3 failed / 8 passed**, 3 of 3 runs, same three names |
| M1 | fixture ignores the class attribute | `tests/…:110` | **1 failed / 13 passed** — only `TestTheHealthyRun::test_this_class_is_not_racing_its_own_budget` |
| M2 | `_EXPIRING_BUDGET_S` raised to 5.0 (the completing value) | `tests/…:91` | **2 failed / 12 passed**, 22.84 s — both new guards (`test_this_class_is_not_racing_its_own_budget`, `test_the_default_is_short_enough_to_expire`) |
| M3 | fixture fallback swapped to `_COMPLETING_BUDGET_S` | `tests/…:110` | **1 failed / 13 passed**, 22.61 s — `test_a_class_without_the_attribute_gets_the_expiring_budget` |
| M4 | HEAD pass contributes no sizes | `api/crawler/engine.py:1972` | `TestTheHealthyRun` alone: **2 failed / 1 passed** — both healthy-run cases |
| P0 | control: 0 ms delay on mocked FAST HEADs | archive copy of the test file | 14 passed |
| P1 | 120 ms delay on the same mocked FAST HEADs (budget 100 ms) | archive copy | **6 failed / 8 passed** |
| P2 | 150 ms delay | archive copy | same **6 failed / 8 passed** |

The three M0 names are `test_a_hanging_host_leaves_the_other_sizes_intact`,
`test_a_hanging_host_does_not_hide_three_oversized_images`,
`test_the_pass_reports_what_it_attempted_and_answered` — the same three the commit names,
and the same three at origin/main.

The six P1/P2 names are those three plus
`test_an_erroring_host_leaves_the_other_sizes_intact`,
`test_a_404_on_one_image_leaves_the_others_intact` and
`TestTheShortfallIsRecorded::test_a_healthy_pass_reports_a_full_house`.  Of the other eight,
two are indifferent only because this commit moved them to 5.0, and the rest either assert
`None` (which expiry also produces) or measure nothing about sizes.  This is the finding: the
completion precondition is shared by six tests, and the fix grants it to two.

---

## Point-by-point against the brief

**Does it fix the flake or widen the window?** For the two cases it touches, it converts a
100 ms precondition into a 5 s one — a 50× widening, which in practice is a fix; whether it
holds cannot be proved, and the three full-suite runs plus eight isolated runs found no
failure. For the file, it is a widening of two windows out of eight: six tests keep the
100 ms precondition, so the file can still fail intermittently for the same reason, on a
different test name. TODO's entry is removed as "fixed"; the honest state is "narrowed".

**Does the file still detect the defect it exists for?** Yes, and identically. M0 and M0′
redden the same three cases; the 14-case file gives 3 failed / 11 passed on three consecutive
runs, the 11-case file 3 failed / 8 passed on three. Sensitivity unchanged, red set
deterministic.

**Does the raised budget hide anything else, or make a cancellation case pass wrongly?**
No. The override applies to `TestTheHealthyRun` only, which has no cancellation case; the
cancellation classes keep 0.1 and their assertions still turn on a real expiry (the 30 s host
is cancelled at 100 ms either way). M4 shows the healthy-run cases still fail when the pass
stops contributing sizes, so 5.0 did not buy them a completed pass they should not have.
The residual problem is the mirror image of a hidden case: six tests the fix does not cover.

**Are the two new guards real tests?** Yes, each with a distinct red set (M1, M2, M3). The
numeric bound `_EXPIRING_BUDGET_S <= 0.5` is not the old mistake in another form: M2 reddens
it, so it is a number the constant can fail. The `==` assertion that the commit says was
replaced is still there in the same class, in the other arm — see N2. It is a fixture-wiring
pin (M3, not M1/M2), and the magnitude is pinned by its sibling, so the pair is sound.

**Is every published figure true at this commit?** 14 collected ✓ · 11 before ✓ · 20 -> 21 ✓ ·
48 -> 47 ✓ · 22.7 s against 3.1 s ✓ (22.84 / 22.61 against 2.92–3.19) · 3 failed / 8 passed ✓ ·
**3 failed / 10 passed ✗ (11)** · "ten consecutive full-suite runs at 6975" — three of them
reproduced here, the other seven are not re-runnable and were not claimed otherwise.

**Did the completion step leave anything dangling?** §4.53 is folded and reads as a section
(line 5236, before `## 5.`); the TODO entry is gone and the header count is right; LEARNINGS
has the fix-log entry, newest-first, with the P4/P6 definitions it cites; PLAN-V4.0 has the
worked-example row. No sibling copy of a corrected sentence survives in the tree. The pending
file is absent and was never committed (N4) — nothing dangles, the trail is just not in git.
`docs/thresholds.md` is untouched, correctly: the production budget is still
`TT_IMAGE_HEAD_BUDGET_S`, 10 s.

---

## State

- Verdict: **REJECTED** (two blocking findings, both inside this batch's own files; no
  production code is in question, and the four mutations the commit publishes all hold).
- Working tree: the only addition from this gate is this file, untracked.
- Next: fix B1 and B2 in the same batch — B1 by extending the completing budget or by keeping
  a TODO entry for the residual, B2 by correcting or dropping the passed-count figure — then
  re-gate. `docs/pending/` is empty; nothing awaits approval.
