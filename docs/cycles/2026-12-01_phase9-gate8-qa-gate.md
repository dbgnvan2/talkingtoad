# Phase 9 Gate 8 — QA gate, `origin/main..HEAD` (13 commits)

**Range:** `f74795a fead42c 49b3d84 bf086e6 4b9089c e236ec4 7853dab 1a81849 1784070 3edbbcf 833ca05 e5f8195 7fc08bc`
**HEAD:** `7fc08bce50095b21330b696db857fed2b6003aac`
**Reviewer:** external QA gate (read-only `git`; every mutation run in a `git archive` scratch copy outside the repo; no tracked file modified — `git status --porcelain` empty before and after)
**Verdict:** **REJECTED** — the harness, the table and the suite are all correct; the new prose in §4.46 repeats the defect the commit set out to remove, now with a different mutation. Row five of §4.47 is a constructor-site `replace`, which is *not* §4.46's mutation four (a parse-site `replace`, `robots.py:178`); the two redden the same count and different tests.

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED
Range: origin/main..HEAD (13 commits, f74795a..7fc08bc)
Suite:   6592 passed, 3 skipped, 2 deselected — ./venv/bin/python, EXIT 0 (340.94s)
Frontend: 427 passed / 55 files — EXIT 0
Static scan: 0 findings on added lines (only docs + tests/tools/mutate_robots_bom.py changed in HEAD)
Mutation script: 8 / 2 / 18 / 11 / 2 in a git-archive copy; restored byte-identical
                 (sha256 785bac44…b951ee before and after)

Verified true this gate (do not re-open):
  * M10 is live, not vacuous: pattern `raw_text.removeprefix("\ufeff")` occurs
    once, is code (robots.py:68), and after mutation the AST shows one
    `raw_text.replace` call while `text.removeprefix` at robots.py:178 survives.
    M10 reddens exactly 2: test_the_constructor_leaves_an_interior_u_feff_alone,
    test_only_one_bom_is_taken_at_the_front.
  * Row two (M7) reddens exactly 2: test_a_second_leading_u_feff_is_kept_as_content,
    test_only_one_bom_is_taken_at_the_front. Rows two and five share only
    test_only_one_bom_is_taken_at_the_front. test_the_constructor_leaves_an_interior_u_feff_alone
    is green under row two.
  * §4.47's table has five rows, its preamble says five, counts are
    8 / 2 / 18 / 11 / 2, and no pair other than rows two and five shares a count.
  * No production code changed in the last two commits; suite and frontend green.

Still false, and it is the same defect class:
  "mutation four is row five (2 red)"                    FALSE
  "the two share only test_only_one_bom_…"               FALSE of mutation four
  "test_the_constructor_… is the adversarial case
   mutation four exists to justify"                      FALSE

Measured here, in scratch archives, one mutation at a time:
  §4.46 mutation four = `text.replace` at robots.py:178 alone
      (the site gate 6 pinned at :178 and gate 7 re-measured; the mutation
      record's M4)
      2 failed: test_a_non_leading_feff_is_not_stripped,
                test_a_second_leading_u_feff_is_kept_as_content
      test_the_constructor_leaves_an_interior_u_feff_alone: PASSES
  Row five / new M10 = `raw_text.replace` at the constructor alone
      2 failed: test_the_constructor_leaves_an_interior_u_feff_alone,
                test_only_one_bom_is_taken_at_the_front
  Row two = `lstrip` at both sites
      2 failed: test_a_second_leading_u_feff_is_kept_as_content,
                test_only_one_bom_is_taken_at_the_front

Mutation four and row two share test_a_second_leading_u_feff_is_kept_as_content,
not test_only_one_bom_is_taken_at_the_front. Row five is a sibling of mutation
four, not mutation four: same count, different site, different red set. That is
precisely "a true number attributed to the wrong measurement", and the new
paragraph's own warning — "equal counts in this table do not imply equal
mutations" — applies to the row it now cites.

Fix, in one pass:
  1. Add M11 to tests/tools/mutate_robots_bom.py: at robots.py:178 only,
     `text.removeprefix("\ufeff")` -> `text.replace("\ufeff", "")`, recorded 2.
     Recorded red set: test_a_non_leading_feff_is_not_stripped,
     test_a_second_leading_u_feff_is_kept_as_content.
     (A bare str.replace on `text.removeprefix("...")` also hits the substring
     inside `raw_text.removeprefix(...)`; apply it to the line, not the string.)
  2. §4.46: "mutation four is row five" -> point at the M11 row. Keep or drop
     row five, but if kept, relabel it: it is not §4.46's mutation four.
  3. Correct the two dependent sentences: the shared test with row two is
     test_a_second_leading_u_feff_is_kept_as_content, and the adversarial test
     mutation four exists to justify is test_a_non_leading_feff_is_not_stripped
     (per docs/cycles/2026-11-30_robots-bom-parser-mutations.md, M4).
  4. Fix the "(§4.46's mutation four)" label in the table and the M10 comment
     in the harness.
  5. Re-run the script (expected 8 / 2 / 18 / 11 / 2 / 2) and the suite.

Do not implement any pending spec until a gate re-reads this batch.
```

---

## Evidence table

Every row below is a command run in this gate, in this session.

| # | Check | Command (all from repo root unless noted) | Observed |
|---|---|---|---|
| 1 | Tree untouched | `git status --porcelain` before and after | empty both times |
| 2 | Range | `git rev-list --count origin/main..HEAD`; `git rev-parse HEAD` | 13; `7fc08bc…` |
| 3 | HEAD content | `git show --stat HEAD` | docs/cycles gate7, docs/functional-specification.md, tests/tools/mutate_robots_bom.py only |
| 4 | Backend suite | `./venv/bin/python -m pytest tests/ -q --strict-markers -p no:cacheprovider --tb=short` | **6592 passed, 3 skipped, 2 deselected**, 22 warnings, 340.94s, EXIT 0 |
| 5 | Frontend suite | `cd frontend && npx vitest run` | **55 files / 427 tests passed**, EXIT 0 |
| 6 | Archive copy | `git archive HEAD \| tar -x -C $SCRATCH` (outside repo) | sha256 `785bac44…b951ee`, same as commit message |
| 7 | Harness | `./venv/bin/python $SCRATCH/tests/tools/mutate_robots_bom.py` | M6 8 ok, M7 2 ok, M8 18 ok, M9 11 ok, **M10 2 ok**; "restored byte-identical"; EXIT 0; post-run sha256 identical |
| 8 | M10 not vacuous | pattern count; AST of mutated copy | `raw_text.removeprefix("\ufeff")` count 1 at robots.py:68 (code); after apply: 1 `raw_text.replace`, 1 `text.removeprefix` (parse site intact) |
| 9 | M10 red set | mutated copy, `pytest tests/test_robots_bom_and_groups.py -q --tb=no -rf` | 2 failed: `test_the_constructor_leaves_an_interior_u_feff_alone`, `test_only_one_bom_is_taken_at_the_front` (29 passed) |
| 10 | Row two red set | restore, `removeprefix`→`lstrip` twice, same pytest | 2 failed: `test_a_second_leading_u_feff_is_kept_as_content`, `test_only_one_bom_is_taken_at_the_front` |
| 11 | Constructor test under row two | `pytest …::test_the_constructor_leaves_an_interior_u_feff_alone` | 1 passed |
| 12 | Mutation four red set | restore, line 178 only: `text.removeprefix`→`text.replace`, same pytest | 2 failed: `test_a_non_leading_feff_is_not_stripped`, `test_a_second_leading_u_feff_is_kept_as_content`; constructor test **passes** |
| 13 | Table shape | `sed -n '4240,4265p' docs/functional-specification.md` | five rows; preamble "These five"; counts 8, 2, 18, 11, 2 |
| 14 | Production code frozen | `git diff --stat 833ca05..HEAD -- api/` | empty |
| 15 | Static scan, added lines | `git diff origin/main..HEAD \| grep '^+' \| grep -E 'AKIA\|sk-…\|os\.system\|shell=True\|eval\(\|exec\(\|pickle\|f".*SELECT'` | only gate-record markdown quoting the scan; 0 findings in code |
| 16 | Frontend untouched in range | `git diff --name-only origin/main..HEAD \| grep -c '^frontend/'` | 0 (frontend suite run anyway, #5) |

## B1 — mutation four is still attributed to a row that measures a different mutation

The commit replaced the row-two pointer with row five and wrote prose to match
the substitute. Both rows show 2, which is the coincidence this batch exists to
stop treating as identity. What distinguishes them is the red set, and the
sets are disjoint apart from `test_only_one_bom_is_taken_at_the_front`:

| Mutation at HEAD | Site | Red | Which tests |
|---|---|---|---|
| §4.46 mutation four (M4) | robots.py:178, `text.replace` | 2 | `test_a_non_leading_feff_is_not_stripped`, `test_a_second_leading_u_feff_is_kept_as_content` |
| §4.47 row five (new M10) | robots.py:68, `raw_text.replace` | 2 | `test_the_constructor_leaves_an_interior_u_feff_alone`, `test_only_one_bom_is_taken_at_the_front` |
| §4.47 row two (M7) | both sites, `lstrip` | 2 | `test_a_second_leading_u_feff_is_kept_as_content`, `test_only_one_bom_is_taken_at_the_front` |

The provenance of "mutation four" is not a matter of reading: the mutation
record (`docs/cycles/2026-11-30_robots-bom-parser-mutations.md`, M4) defines it
as `text.replace("\ufeff", "")` instead of `lstrip` inside `_parse_robots`, names
`test_a_non_leading_feff_is_not_stripped` as "the one the criterion exists for",
and gate 6 pinned the current site as `robots.py:178`
(`text = text.removeprefix("\ufeff")`). At `1784070` the constructor held
`self.raw_text = raw_text` unstripped, so a constructor-site `replace` was not
mutation four then and is not it now — it is a new, sixth mutation.

Against that referent, the three sentences added by `7fc08bc`:

1. "mutation four is row five (2 red)" — **false**. Row five is the constructor
   site; mutation four is the parse site. Same count, different tests.
2. "the two share only `test_only_one_bom_is_taken_at_the_front`" — **false as a
   statement about mutation four**. Row two and mutation four share
   `test_a_second_leading_u_feff_is_kept_as_content`. The sentence is true only
   for the substitute row five.
3. "`test_the_constructor_leaves_an_interior_u_feff_alone` — the adversarial case
   mutation four exists to justify" — **false**. That test is green under
   mutation four (row 12). The record names `test_a_non_leading_feff_is_not_stripped`.

The failure shape is the one gate 7 described, one site over: a reader who runs
"mutation four" now gets 2 red and the published figure, for the wrong mutation.
The new prose explicitly warns about this ("Equal counts in this table do not
imply equal mutations") while committing it.

Nothing about this reinstates gate 6's B1: mutation four is writable, its count
is 2, and the "cannot be written" falsehood remains gone. It is a one-row
misidentification supported by three false dependent clauses.

## Non-blocking observations

1. **Harness docstring drift.** `tests/tools/mutate_robots_bom.py:10` still says
   "rather than a note of four numbers"; the table has five rows, and after the
   B1 fix it will have six. One word.
2. **No parity test between the §4.47 table and the harness list.** The script
   checks its own recorded integers, not the document's table; the label
   "(§4.46's mutation four)" and the table's row count are hand-maintained. A
   test that parses the table rows and compares `(label, count)` against
   `MUTATIONS` would have caught this gate's finding mechanically. Candidate for
   the next cycle, not a reason on its own to hold this one.
3. **Console warns `PytestCollectionWarning`-free, 22 deprecation warnings** from
   fpdf2 in `api/routers/crawl.py` — pre-existing, unrelated.
4. **Skill baseline stale:** the gate skill records the vitest baseline as
   ~378/47; the actual tree is 427/55 (also at gate 7). Recorded for the skill,
   not the repo.

## State

- Gate file: this file. Working tree clean; no tracked file modified.
- 13 commits remain unpushed, pending this verdict; the next step is a push
  either way, after the B1 fix and a re-gate.
- No pending spec is approved or implemented by this gate.
