# QA gate (3) — §4.53 image-HEAD budget (2026-12-07)

**Date:** 2026-12-07
**Range:** `origin/main..HEAD` = `4b5eb3e..b6d8d64`, two commits: `644c45e` (the
redesign, replacing the never-pushed `df3c15e` + `64ffc7b`) and `b6d8d64` (the two
prior gate reports, committed unedited).
**Reader:** external gate, fresh context, read-only git. No working-tree mutation; no
`stash`/`checkout`/`restore`/`reset`/`clean`/`worktree`. Every pre-change and mutant
copy was built with `git archive <ref> | tar -x` under
`/Users/davemini/.hermes/cache/scratch/gate-ihb3/`, outside the repo. The only file
this gate writes is this report.

---

## Verdict

```
REJECTED — the mechanism, the capture and the sensitivity are all correct and every
behavioural figure reproduces. One published count is false at this commit: the test
file says SIX tests depend on the HEAD metadata arriving. Eight do (measured: dropping
the metadata entry reddens 8 of 15 by name), and §4.53:5247 in the same commit says
eight. The same "six" is published three more times as the pre-change file's effect,
where the measured count is SEVEN.

Range: origin/main..HEAD = 644c45e + b6d8d64.  Files: tests/test_image_head_pass_keeps_its_partials.py,
docs/functional-specification.md, TODO.md, LEARNINGS.md, PLAN-V4.0.md, docs/cycles/ (two prior reports).
No api/ or frontend/ change (empty diff).  thresholds.md untouched.
Backend 6976 passed / 3 skipped / 2 deselected in 255.47 s (count matches the published
6976; 255 s vs the published 247-249 s is this machine, not a claim).  Frontend 437 passed / 56 files.
Static scan of added lines: no code hits.

B1. "six tests here depend on the mocked HEADs finishing, not two" (test file:127) and
    "six tests here go back to failing intermittently" (test file:343) are both false at
    HEAD: EIGHT tests depend on that metadata arriving — four assert the three FAST sizes,
    one the oversized count, one the fourth image's size, two the answered/sized counts.
    Measured: removing the metadata entry reddens exactly those eight (8 failed / 7 passed,
    names in row 12).  Correct: eight depend; seven of them redden under the 120 ms probe;
    at a 0.1 s budget the probe also reddens the floor guard, so eight fail there
    (measured, row 16).  Six is the count from the superseded 9656a75 draft, where two of
    the eight had already been moved to 5.0 s — gate 1's report measured 6/8 on that draft.
    The same six is published as the pre-change file's effect (test file:97, §4.53:5282,
    LEARNINGS.md:337), where the measured count is SEVEN (row 15) — or scope the sentence
    explicitly to the 9656a75 draft.  Prose only; no test logic changes.

Everything else reproduces: 15 collected at HEAD vs 11 at origin/main; 10.78 s against
3.18 s; 42.78 / 42.82 s at a 10 s budget with the two guards the table names; the
mutation set 3/12, 8/7, 7/8, 1, 2, 1 with the published red names; delay tolerance
120 ms and 1.5 s -> 15 passed, 2.5 s -> 7 failed; TODO Adjacent (47) with 47 bullets.
_PRODUCTION_DEFAULT_S reads the shipped 10.0 at import, not the patched value (row 17).
No production code changed, so no dashboard surface can disagree with a crawl.

Do not take up another pending spec on the strength of this reading; re-gate after the
count correction.
```

---

## Evidence (every row a command run in this gate)

| # | Check | Result |
|---|---|---|
| 1 | `git status --porcelain`; `git log --oneline origin/main..HEAD`; `git rev-parse 644c45e^` | clean tree; `b6d8d64`, `644c45e`; parent `4b5eb3e` = `origin/main` |
| 2 | `git diff --stat origin/main..HEAD -- api/ frontend/` | empty — test precondition only |
| 3 | `./venv/bin/python -m pytest tests/ -q -p no:cacheprovider` | **6976 passed, 3 skipped, 2 deselected**, 22 warnings in 255.47 s |
| 4 | `cd frontend && npx vitest run` | **437 passed / 56 files** in 6.82 s |
| 5 | `pytest <file> --collect-only` on `git archive HEAD` / `origin/main` | **15** collected / **11** collected |
| 6 | `pytest <file>` baseline, HEAD copy / origin copy | **15 passed in 10.78 s** / **11 passed in 3.18 s** |
| 7 | `_HEAD_BUDGET_S = 10.0`, two runs | **2 failed / 13 passed**, 42.82 s and 42.78 s; failed: `test_the_budget_still_expires_before_the_slow_host_answers`, `test_the_budget_stays_below_the_production_default` |
| 8 | `_HEAD_BUDGET_S = 0.1` | **1 failed / 14 passed**, 3.20 s; failed: `test_the_budget_is_far_above_the_work_it_times` |
| 9 | engine env default `"10"` -> `"1"` | **1 failed / 14 passed**; failed: `test_the_budget_stays_below_the_production_default` |
| 10 | fixture `setattr` removed (`return`) | **1 failed / 14 passed**, 42.82 s; failed: `test_the_fixture_applies_the_module_budget` |
| 11 | all-or-nothing `wait_for(gather(...))` restored | **3 failed / 12 passed**, 10.81 s; `test_a_hanging_host_leaves_the_other_sizes_intact`, `test_a_hanging_host_does_not_hide_three_oversized_images`, `test_the_pass_reports_what_it_attempted_and_answered` — same names as the 11-test file |
| 12 | HEAD cache never populated (metadata entry dropped) | **8 failed / 7 passed**, 10.85 s; the eight are the completion set: `test_three_oversized_images_are_measured_and_flagged`, `test_the_small_fourth_image_is_not_flagged`, `..._hanging_host_leaves_the_other_sizes_intact`, `..._hanging_host_does_not_hide_three_oversized_images`, `..._erroring_host_leaves_the_other_sizes_intact`, `..._404_on_one_image_leaves_the_others_intact`, `..._pass_reports_what_it_attempted_and_answered`, `..._healthy_pass_reports_a_full_house` |
| 13 | entry kept, `file_size` only nulled | **7 failed / 8 passed**, 10.83 s; survivor `test_a_healthy_pass_reports_a_full_house` (asserts counts, not a size) |
| 14 | delay on the three good HEADs at 2.0 s: 120 ms / 1.5 s / 2.5 s | **15 passed** 11.62 s / **15 passed** 19.89 s / **7 failed / 8 passed** 22.92 s |
| 15 | **origin/main file**, same 120 ms delay | **7 failed / 4 passed**, 3.91 s — the pre-change count is seven, not six |
| 16 | HEAD file, budget 0.1 + 120 ms delay | **8 failed / 7 passed** — the seven of row 15 plus the floor guard |
| 17 | `_PRODUCTION_DEFAULT_S` at import; `TT_IMAGE_HEAD_BUDGET_S=1 pytest -k production_default` | `10.0` float; env=1 -> **1 failed** (ceiling), default env -> 1 passed |
| 18 | `awk` count of `- [ ]` under the Adjacent heading | header **(47)**, **47** bullets |
| 19 | static scan of added lines (`os.system`, `shell=True`, `eval(`, `exec(`, `pickle`, `subprocess`, `secret`, `token`, `api_key`, `password`) | no code hits; only the two committed gate reports' own table text matches |
| 20 | grep for the deleted pending spec / flake entry outside `docs/cycles/` | no hits; no live pending file for this batch |

**Liveness of the delay mutants.** The first build used `asyncio.sleep("0.12")` (a string)
and produced the identical 7-failed set at all three delays — a no-op looks exactly like a
mutation nothing catches. Rebuilt with numeric arguments; the runtimes then separate —
19.89 s at 1.5 s, 22.92 s at 2.5 s, 11.62 s at 120 ms against 10.78 s undelayed — so the
sleep is live and the pass/fail split is caused by it, not by an exception in the mock.

---

## Findings

**Blocking.**

- **B1 — the count "six" is the superseded draft's, published as this file's.**
  - `tests/test_image_head_pass_keeps_its_partials.py:127` — "six tests here depend on
    the mocked HEADs finishing, not two". At HEAD **eight** depend (row 12, by name),
    which is what §4.53:5247 and LEARNINGS.md:331 say; the two documents in one commit
    disagree about the size of the dependency set. The intended meaning is "six *more*
    than the two that were moved", which is a count of what the first attempt left behind,
    not of what depends.
  - `...:343` — "six tests here go back to failing intermittently". At a 0.1 s budget the
    120 ms probe reddens **seven** of the eight dependent tests, and **eight** fail once
    the floor guard is counted (row 16).
  - `...:97`, `§4.53:5282`, `LEARNINGS.md:337` — "a measured 120 ms stall reddened six of
    them" / "the disturbance that reddened six tests before this change" / "which reddened
    six tests before". Six is gate 1's count on the 14-test `9656a75` draft, where two of
    the eight already had a 5.0 s budget; on the file this batch replaces the same
    disturbance reddens **seven** (row 15). Either correct it to seven or say "on the
    first attempt, where two of the eight had already been moved".
  - Correct figures: eight depend at HEAD; seven of them redden under the 120 ms probe;
    eight fail at 0.1 s including the floor guard. Prose only — the guard set and the
    test logic are approved.

**Non-blocking, named.**

- **N1.** `PLAN-V4.0.md:166` — "the eight cases that depend on the well-behaved images
  being measured". The count is right, but one of the eight
  (`test_a_healthy_pass_reports_a_full_house`) survives with `file_size` nulled (row 13),
  so it depends on the HEADs *answering*, not on a size being measured. §4.53:5248 has
  the precise phrasing; this row did not get it.
- **N2.** `§4.53:5295` — "Each mutation is caught by exactly the guard written for it".
  The 10 s mutant fails two guards (the row names both, so the table is right; the
  sentence's "exactly" is not).
- **N3.** The ceiling reads the engine attribute at import, so it tracks an ambient
  `TT_IMAGE_HEAD_BUDGET_S`: with the env var at 1 the guard goes red (row 17). A red, not
  a silent pass, and the repo's `.env` does not set it — but it is the one input that
  moves this test's comparand.
- **N4.** Pre-existing, unchanged by this batch: `...:377`
  `assert "TT_IMAGE_HEAD_BUDGET_S" not in os.environ or True` can never fail (gate 2's
  N5). It now sits exactly where an "the env var is unset" assertion would belong, given
  N3. Worth the separate touch it was already owed.
- **N5.** The instrumented 3.5 ms–33 ms range (and the derived 3x / 60x) is an authored
  measurement this gate did not reproduce: it is machine- and load-dependent and the
  arithmetic from it is correct. Accepted as gate 2 accepted it.
- **N6.** Suite wall time 255.47 s against the published 247–249 s across ten runs — same
  count, this machine's load, not a discrepancy.

---

## Answers to the five questions

1. **Any claim still false?** Yes — B1, the "six" count at five sites. Every other figure
   in §4.53, the commit messages, LEARNINGS, PLAN-V4.0 and TODO reproduces exactly:
   42.8 s (42.78 / 42.82), 10.7 s vs 3.1 s (10.78 / 3.18), 15 vs 11, 47 bullets,
   8/7 and 7/8, 3/12, and the four-row mutation table.
2. **Is `_PRODUCTION_DEFAULT_S` correct and not fragile?** Yes. It is captured at module
   import, and pytest runs fixtures after collection, so it holds the shipped 10.0; only
   this module patches `_IMAGE_HEAD_BUDGET_S` and `monkeypatch` restores it, so no
   collection order can leave a patched value behind (row 17, plus a repo-wide grep: the
   only other references are the engine's definition and its one use). A lowered engine
   default moves it — verified by the env-default mutation (row 9).
3. **Unchanged sensitivity?** Yes. The all-or-nothing restore reddens the same three cases
   by name (row 11), 3 failed / 12 passed, exactly as on the 11-test file.
4. **Tautology or misdescription?** The wiring pin is not a tautology (row 10 reddens it)
   and is now correctly described; the `or True` line is still a tautology (N4, N5 in
   gate 2, pre-existing). B1 is the remaining misdescription.
5. **Can the dashboard disagree with a real crawl?** No. `api/` and `frontend/` are
   byte-identical to `origin/main` (row 2), `thresholds.md` is untouched, and the changed
   test file is not imported by any production path.

---

## State

- Verdict: **REJECTED** — one blocking finding, prose only.
- Working tree: clean before and after; this gate's only addition is this file.
- Next: correct the five "six" sites (two to "eight", three to "seven" or scoped to the
  `9656a75` draft), optionally fix N1's phrasing and N4's vacuous assertion in the same
  touch, then re-gate. Nothing in `docs/pending/` is involved in this batch.
