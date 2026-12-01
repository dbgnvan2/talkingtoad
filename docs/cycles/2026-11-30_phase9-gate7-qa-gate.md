# Phase 9 Gate 7 — QA gate, `origin/main..HEAD` (12 commits)

**Range:** `f74795a fead42c 49b3d84 bf086e6 4b9089c e236ec4 7853dab 1a81849 1784070 3edbbcf 833ca05 e5f8195`
**HEAD:** `e5f819570f8882f8b04a16bc6aa9aee6efed2381`
**Reviewer:** external QA gate (read-only `git`; every mutation run in a `git archive` scratch copy outside the repo; no tracked file modified)
**Verdict:** **REJECTED** — code unchanged and correct; N1 and N2 are fixed; B1's load-bearing claim is now true, but the replacement sentence introduces one new false claim about a measurement: it names §4.47's row two as mutation four, and row two measures a different mutation.

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED
Range: origin/main..HEAD (12 commits, f74795a..e5f8195)
Suite:   6592 passed, 3 skipped, 2 deselected — ./venv/bin/python, EXIT 0 (303.23s)
Frontend: 427 passed / 55 files — EXIT 0
Static scan: 0 findings on added *.py lines (no api/ or frontend/ file in HEAD)
Mutation script: 8 / 2 / 18 / 11 in a scratch archive; restored byte-identical

The narrow questions, answered:

1. B1 — PARTLY FIXED. The falsehood gate 6 named is gone:
     "only mutation three is unwritable"      TRUE — crawl.py has 0 occurrences
                                              of "ufeff"; its rescan strip is gone.
     "mutations four and five are writable"   TRUE — M4 (`replace`) 2 red at its
                                              single site, 4 over both; M5
                                              (lstrip \ufeffU) 10 single, 18 both.
     "15 tests -> 31, primitive removeprefix" TRUE — collect-only gives 15 at
                                              1784070 and 31 at HEAD; robots.py
                                              uses removeprefix at both sites.
   But the replacement introduces one new false measurement claim:

   B1-residual. functional-spec 4.46:4128-4132 says mutations four and five
   "are rows two and three of §4.47's table, which measures them at 2 and 18
   red", and line 4131 says "§4.47's table carries the current figures".
   Row two of that table is "`lstrip` instead of `removeprefix`, both sites",
   not 4.46's mutation four, "`replace` instead of `lstrip`". Measured at HEAD
   in a scratch archive:
     row two (lstrip, both sites)        -> 2 failed:
         test_a_second_leading_u_feff_is_kept_as_content
         test_only_one_bom_is_taken_at_the_front
     mutation four (`replace`, 1 site)   -> 2 failed:
         test_a_non_leading_feff_is_not_stripped
         test_a_second_leading_u_feff_is_kept_as_content
     mutation four (`replace`, both)     -> 4 failed
   The count coincides; the mutation, the failing tests and the reason do not.
   The test 4.46 itself calls mutation four's whole point -- "the adversarial
   criterion", test_a_non_leading_feff_is_not_stripped -- is GREEN under row
   two. A reader who checks mutation four by running the row named for it gets
   2 red for the wrong reason and never sees the test that mutation exists for.
   §4.46's own text two lines above calls the mutation `replace`, so the
   document refutes the pointer. The table has no `replace` row (it has never
   had one: 833ca05 and HEAD have the same four rows).

   One-clause fix, no new prose, no code, no test:
     "they are rows two and three of §4.47's table, which measures them at 2
      and 18 red"
   -> "§4.47's table measures mutation five at 18 red (row three); mutation
       four is not in that table and measures 2 red at its single site."
   and, if the next sentence is kept, "§4.47's table carries the current
   figures" -> "§4.47's table carries the current figure for mutation five".

2. N1 — FIXED. Self-claim assert now at :133, floor at :140. Deleting the
   spec's "(12 tests)" claim in a scratch copy fails on "the specification no
   longer publishes a count for this file" (verified: 1 failed, Parsed: eight
   file names). A wholly broken pattern also reads as broken: with the regex
   forced to match nothing, the same test fails with "If the list below is
   empty the pattern has stopped matching instead. Parsed: []" (verified:
   pattern matches = 0, 1 failed).

3. N2 — FIXED. `grep "published integer" tests/test_spec_test_counts_are_real.py`
   returns no match; the message at :181 now says "published test count".

4. Nothing else regressed. Suite green, frontend green, static scan clean, HEAD
   changes only three files (two docs, one test), no new unmeasured integer:
   the four new figures (15, 31, 2, 18) all reproduce by measurement. The only
   new false statement is the row attribution above. Gate 6's verified findings
   were not re-litigated, per instruction.

Fix the one clause and re-run this gate. Do not touch the code: it is correct
as it stands, and it has not changed since gate 5.
```

---

## Evidence

Every row is a command run in this gate: the repo read-only, mutations in
`git archive` copies under `~/.hermes/cache/scratch/`.

| Check | Command | Result |
|---|---|---|
| Range | `git log --oneline origin/main..HEAD` | 12 commits, `f74795a` .. `e5f8195` |
| Working tree before | `git status --porcelain` | empty |
| Working tree after | `git status --porcelain` | only this gate file (untracked) |
| HEAD scope | `git show --name-only e5f8195` | 3 files: functional-specification.md, tests/test_spec_test_counts_are_real.py, gate 6 record; no `api/`, no `frontend/` |
| Full suite | `./venv/bin/python -m pytest tests/ -q --strict-markers -p no:cacheprovider` | `6592 passed, 3 skipped, 2 deselected, 22 warnings in 303.23s`; exit 0 |
| Frontend | `cd frontend && npx vitest run` | `Test Files 55 passed (55)`, `Tests 427 passed (427)` |
| Static scan | added `*.py` lines vs secrets / `os.system` / `shell=True` / `eval(` / `exec(` / `pickle` | 0 matches |
| Mutation script | `git archive e5f8195` → `tests/tools/mutate_robots_bom.py` | `8`, `2`, `18`, `11`; "restored byte-identical"; exit 0 |
| Restore proof | `shasum -a 256 api/crawler/robots.py` before/after | `785bac44…b951ee` both times |
| **B1** M3 site | `grep -i ufeff api/routers/crawl.py` | 0 matches (exit 1) — unwritable confirmed |
| **B1** M1 site | `grep -n 'text = text.removeprefix' api/crawler/robots.py` | line 178 — writable |
| **B1** M2 site | `grep -n 'startswith("#")' api/crawler/robots.py` | line 213 — writable |
| **B1** primitive | `grep -n removeprefix api/crawler/robots.py` | lines 68 and 178 — `removeprefix` at both sites |
| **B1** 15 tests | `git archive 1784070` → collect-only | `15 tests collected` |
| **B1** 31 tests | collect-only at HEAD | `31 tests collected` |
| **B1** M4 measured | scratch: `replace` instead of the strip | single site 2 failed; both sites 4 failed |
| **B1** M5 measured | scratch: `lstrip("\ufeffU")` | single site 10 failed; both sites 18 failed |
| **B1-residual** row two | scratch: `lstrip` instead of `removeprefix`, both sites | 2 failed: `test_a_second_leading_u_feff_is_kept_as_content`, `test_only_one_bom_is_taken_at_the_front` |
| **B1-residual** M4 tests | scratch: `replace` at the parse site | 2 failed: `test_a_non_leading_feff_is_not_stripped`, `test_a_second_leading_u_feff_is_kept_as_content` |
| **B1-residual** table text | `functional-specification.md:4247-4250` | rows are: invariant removed 8 / `lstrip` 2 / `lstrip("\ufeffU")` 18 / `strip()` 11 — no `replace` row |
| **B1-residual** history | `git show 833ca05:docs/functional-specification.md` | same four rows; the table has never had a `replace` row |
| **N1** order | `grep -n "assert any(n == Path(__file__)"` etc. | self-claim :133, floor :140, well-formedness :148 |
| **N1** probe A | scratch: delete the spec's `(12 tests)` claim, run the file | 1 failed — "the specification no longer publishes a count for this file … Parsed: [8 names]" |
| **N1** probe B | scratch: `_CLAIM` prefixed `(?!)` so it matches nothing | pattern matches = 0; 1 failed — "… If the list below is empty the pattern has stopped matching instead. Parsed: []" |
| **N1** restore | `shasum -a 256 -c` after both probes | spec and test OK; baseline re-run 12 passed |
| **N2** vocabulary | `grep -n "published integer" tests/test_spec_test_counts_are_real.py` | no match (exit 1); :181 says "published test count" |
| **Claims surface** | import the test module, print `_claims()` | 9 live claims; self-claim `(12 tests)` present; historical `{('test_robots_bom_and_groups.py', 15)}` |
| **New integers** | `git show e5f8195 -- docs/functional-specification.md \| grep -oE "[0-9]+"` | new figures: 2, 18, 15, 31 — all reproduce (2 = M4 single site, 18 = M5 both sites / row three, 15/31 = collect-only at the two revisions) |

---

## Blocking finding

### B1-residual — mutation four is attributed to a table row that measures a different mutation

`docs/functional-specification.md:4126-4133` (the replacement written for gate 6's B1):

> One of those five no longer exists: mutation three, whose site §4.47 deleted
> from `api/routers/crawl.py`. Mutations four and five are still writable against
> the current code — they are rows two and three of §4.47's table, which measures
> them at 2 and 18 red. What changed is the count, not the expressibility: the
> test file grew from 15 tests to 31 and the primitive became `removeprefix`, so
> the same mutation turns a different number of tests red. §4.47's table carries
> the current figures; this paragraph is kept because it is the evidence for the
> fix as it was reviewed, not a current measurement.

§4.46's mutation four is "`replace` instead of `lstrip` (1 red, the adversarial
criterion)". §4.47's row two is "`lstrip` instead of `removeprefix`, both sites"
(2). They are different mutations, and the measurement says so:

| Mutation at HEAD | Tests red | Which tests |
|---|---|---|
| §4.47 row two — `lstrip` for `removeprefix`, both sites | 2 | `test_a_second_leading_u_feff_is_kept_as_content`, `test_only_one_bom_is_taken_at_the_front` |
| §4.46 mutation four — `replace` for the strip, one site | 2 | `test_a_non_leading_feff_is_not_stripped`, `test_a_second_leading_u_feff_is_kept_as_content` |
| §4.46 mutation four — `replace`, both sites | 4 | the two above plus `test_the_constructor_leaves_an_interior_u_feff_alone`, `test_only_one_bom_is_taken_at_the_front` |

The two sets share one test. The test that mutation four exists to prove —
`test_a_non_leading_feff_is_not_stripped`, which the mutation record calls "the
one the criterion exists for" — is **green** under row two. So a reader who
takes the sentence at its word and runs "mutation four, row two" gets the
published 2 red, and gets it for the wrong reason, without exercising the
adversarial case. That is the failure shape this whole batch is about: a check
that passes for the wrong reason.

The table has never had a `replace` row — `833ca05` and HEAD have the same four
rows — so "§4.47's table carries the current figures" is also not true for
mutation four. Only mutation five is exact: `lstrip("\ufeffU")` is row three,
measuring 18, which the committed script reproduces.

Nothing about this reinstates gate 6's B1: the code is writable, the count 2 is
real, and the "cannot be written at all" falsehood is gone. It is a one-clause
misattribution of a measurement, in the sentence whose job was to remove one.

**Fix:** replace "they are rows two and three of §4.47's table, which measures
them at 2 and 18 red" with "§4.47's table measures mutation five at 18 red (row
three); mutation four is not in that table and measures 2 red at its single
site", and, if the following sentence keeps the plural, "§4.47's table carries
the current figures" → "… the current figure for mutation five". The commit
message repeats the same attribution and would be worth correcting in the same
pass.

---

## Non-blocking observations

**N1 verified, with one consequence worth knowing.** The self-claim assert now
precedes the floor, so the exact deletion case names its own cause
(`test_spec_test_counts_are_real.py:133`). Because it runs first, it is *also*
what fires when `_CLAIM` matches nothing; the message's second sentence ("If the
list below is empty the pattern has stopped matching instead") and
`Parsed: []` make that readable, which is what gate 6 asked for. No action.

**N2 verified.** No assert message in the file says "published integer"; the
surviving hits for that phrase elsewhere (`test_seam_figures_match_the_spec.py`
line 20/48, LEARNINGS 335 history, TODO 425's carried gap, spec 3782) are about
other claim families or quote the withdrawn wording. No action.

**N3 carry-forward, unchanged (gates 5 and 6).**
`tests/tools/mutate_robots_bom.py` edits a tracked file in place and restores in
`finally`. This gate ran it only inside a `git archive` copy. Not new, not a
reason to reject.

**The "15 tests to 31" phrasing is outside the tested claim form.**
`_CLAIM` requires a backticked `tests/<file>.py` within 40 characters of the
count, so "the test file grew from 15 tests to 31" is not parsed as a claim.
Both numbers are true (collect-only at `1784070` and at HEAD), and 31 is
separately a live claim at :4201, so nothing false is published; but this
sentence is protected by neither the parity test nor the exemption bookkeeping.
Consistent with the documented scope in the same section ("N cases" and "N red"
are also unchecked), so no action — noted because the B1 fix is where it entered.

---

## What this gate did not cover

- **Findings gate 6 had already verified** — F1, F2, O1, O2, O4, O5, the
  structural cut-down of 4.47 and the scope narrowing — were not re-litigated,
  per the task's instruction. The suite that pins most of them is green.
- **Integration-marked tests** were deselected by `pytest.ini`, as CI does.
- **§4.45's nine mutations and §4.43's 14-of-26 mutation** were not re-run;
  neither section changed in this range's last three commits.
- **The "N cases" and "N red" integers** in the specification remain unchecked
  by any test, as the document says; TODO adjacent 23 carries the gap.
- **Frontend behaviour** was not reviewed: no JS/TS file changed (427/55 is the
  standing baseline, re-run green).
- **WordPress/GUI rules** were checked only by changed-path inspection; nothing
  in either area changed.
