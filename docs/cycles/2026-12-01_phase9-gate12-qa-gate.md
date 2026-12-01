# Phase 9 gate 12 — independent QA gate (2026-12-01)

**VERDICT: REJECTED**

Range reviewed: `4e477fd..HEAD` = three commits, `5a67617`, `49e17a6`,
`b0ede7c`. Nine files, no production code (`git diff --name-status` shows
nothing under `api/`).

Working tree clean before and after. Every mutation ran in a `git archive`
copy under `/Users/davemini/.hermes/cache/scratch/gate12/` — `head`, `prefix`
(`49e17a6`), `gutted`, `harness`, `table`. The repo was never written to:
`git status --porcelain` is empty at the end of this gate.

The four things gate 11 rejected this batch for are **all fixed and all
re-measured**. The rejection is for a new, different false count introduced by
the head commit.

---

## Paste-ready block for Claude Code

> **Gate 12: REJECTED.** Three commits, `5a67617..b0ede7c`; docs and tests only.
>
> **What is fixed, proven by measurement rather than accepted:**
>
> 1. **One predicate, two callers.** `_reads_raw_text` is defined once
>    (`tests/test_robots_bom_and_groups.py:53`) and called by the blind-spot
>    test (`:458`, `:468`) and by the walk (`:481`). No second inline copy
>    exists in the file (`git grep _reads_raw_text` returns one `def`).
> 2. **The pin works in both directions.** In a `git archive` copy of HEAD,
>    widening the shared predicate to also match `ast.Constant "raw_text"`
>    gives **1 failed / 31 passed**, and the single red test is
>    `test_the_walk_cannot_see_indirect_reads` (`+ where True =
>    _reads_raw_text('value = getattr(data, "raw_text")\n')`). Gutting the
>    predicate to `return False` gives **3 failed / 29 passed** (blind-spot,
>    consumer-list, vacuity).
> 3. **The pre-fix control.** The same widening applied to `49e17a6`'s walk —
>    whose test kept its own inline `reads()` — gives **32 passed**. That is
>    the claim `b0ede7c` corrects `49e17a6` for, reproduced.
> 4. **Harness:** M6..M11 = **8 / 2 / 18 / 11 / 2 / 2**, all six `ok`,
>    `restored byte-identical`, post-run sha256 `785bac44…51ee` = the HEAD blob.
> 5. **Counts:** `tests/test_robots_bom_and_groups.py` collects **32**, matching
>    §4.47's published "(32 tests)"; the three classes hold 9+3+4 = **16**.
>    Corrupting the published figure to 33 turns
>    `test_spec_test_counts_are_real.py` red, naming the file.
> 6. **The parity test can fail.** Changing M7's published count from 2 to 3
>    turns `test_each_published_count_matches_the_recorded_count` red.
> 7. **The four homes are corrected**, and no fifth copy of the completeness
>    claim survives: `git grep "cannot appear"` at HEAD finds only the scoped
>    statements plus `api/crawler/robots.py:34`, whose claim is about the
>    constructor invariant and is true of indirect readers.
> 8. **Suite:** 6607 passed, 3 skipped, 2 deselected, exit 0. **Frontend:**
>    55 files / 427 tests passed. No secrets, no `eval`/`exec`/`shell=True`,
>    no SQL string-building in the 90 added Python lines.
>
> **Blocking: `LEARNINGS.md:333` publishes a module count that is wrong.**
>
> It now says *"four test modules read it by attribute too and are outside the
> walk's scope by design"*. Measured over tracked `tests/**.py` by AST: **three**
> modules contain an `ast.Attribute` read of `.raw_text` —
> `tests/test_robots.py` (135, 136), `tests/test_robots_bom_and_groups.py`
> (352, 370, 380, 391, 411, 412, 414), `tests/test_ssrf_guard_class.py` (188).
>
> The fourth thing gate 11 counted was a second **line** in a file it had
> already cited (`4e477fd:392`), not a fourth module; `b0ede7c` copied gate 11's
> wording into the live fix log. The honest figure is three modules at four
> sites. `tests/test_agent_readiness_checks.py` passes `raw_text=` as a keyword
> argument (`:222`) and mentions the field in a comment (`:242`) — it does not
> read it by attribute and does not belong in the count.
>
> Fix: `four` → `three` in `LEARNINGS.md:333`, and — since `b0ede7c`'s own
> message repeats the claim — note the correction in the next commit's message
> the way `b0ede7c` itself corrected `49e17a6`. No code change, no test change.
> Re-gate.
>
> Do not implement the next pending spec until this is approved.

---

## Evidence (commands run in this gate)

| Claim | How measured | Result |
|---|---|---|
| Range is the three named commits | `git log --oneline 4e477fd..HEAD` | `b0ede7c`, `49e17a6`, `5a67617` |
| No production code changed | `git diff --name-status 4e477fd..HEAD` | only `LEARNINGS.md`, `PLAN-V4.0.md`, `TODO.md`, 2 cycle docs, `docs/functional-specification.md`, 2 test files, 1 harness |
| Full suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider -q` (clean run, nothing else on the machine) | **6607 passed, 3 skipped, 2 deselected**, 329.12s |
| Frontend | `cd frontend && npx vitest run` | **55 files / 427 tests passed** |
| Static scan, added lines | `git diff 4e477fd..HEAD -- '*.py'` (90 added lines) | no secrets, `os.system`, `shell=True`, `eval`, `exec`, `pickle`, SQL f-strings |
| One definition of the predicate | `git grep -n "_reads_raw_text"` | one `def` at `:53`; calls at `:458`, `:468`, `:481` |
| Widening turns it red | archive `head`, predicate widened to match `ast.Constant "raw_text"` | **1 failed, 31 passed**; red = `test_the_walk_cannot_see_indirect_reads`, `+ where True = _reads_raw_text('value = getattr(data, "raw_text")\n')` |
| Gutting turns it red | archive `gutted`, predicate `return False` | **3 failed, 29 passed**; red = blind-spot, `test_the_consumer_list_is_complete`, `test_the_consumer_walk_is_not_vacuous` |
| The pre-fix version did not catch it | archive `prefix` = `49e17a6`, walk widened the same way | **32 passed** |
| Harness figures | archive `harness`, `tests/tools/mutate_robots_bom.py` | `ok` 8 / 2 / 18 / 11 / 2 / 2; `restored byte-identical` |
| Harness restore | sha256 before and after | `785bac44b4d86e04ae93f7c93e50d43a0250623b4319cb79a8eeda385ba951ee` = `git show HEAD:api/crawler/robots.py` |
| Published test count | `--collect-only -q` | **32 collected**, spec publishes "(32 tests)" |
| "16 in three new classes" | AST per class + parametrize expansion | 9 + 3 + 4 = **16** |
| The count claim is really pinned | archive `table`, published 32 → 33 | **1 failed**, `test_a_published_test_count_matches_the_file[test_robots_bom_and_groups.py-33]` |
| A wrong published mutation row fails | archive `table`, M7 row 2 → 3 | **1 failed**, `test_each_published_count_matches_the_recorded_count` |
| Published table values | `grep "^| M[0-9]" docs/functional-specification.md` | M6 8, M7 2, M8 18, M9 11, M10 2, M11 2 |
| TODO count | `grep -n "Adjacent — found while fixing" TODO.md`; `pytest tests/test_todo_adjacent_count_is_real.py` | header says (26); 14 tests pass |
| Four homes, one command | `git grep -n -E "cannot appear" 3edbbcf` | `LEARNINGS.md:333`, `PLAN-V4.0.md:159`, `docs/functional-specification.md:4209`, `tests/test_robots_bom_and_groups.py:403` (plus 2 unrelated `issue_help` hits) — **four**, as claimed |
| Gate 10 saw PLAN-V4 already corrected | `sed -n '1,10p' docs/cycles/2026-12-01_phase9-gate10-qa-gate.md` | range was `5a67617` exactly, so §4.47's "corrected here and in `PLAN-V4.0.md`" is accurate |
| LEARNINGS.md:942 is the entry cited | `sed -n '942p' LEARNINGS.md` | "re-implemented the walk in its own body … it was checking its own copy" |
| **Test modules reading `.raw_text` by attribute** | AST over every tracked `tests/**.py` | **3 modules**: `test_robots.py`, `test_robots_bom_and_groups.py`, `test_ssrf_guard_class.py` |
| Working tree untouched | `git status --porcelain` | empty |

### Constructions (all in `git archive` copies, never in the repo)

- **A — widening at HEAD.** `_reads_raw_text`'s generator replaced with one that
  also matches `isinstance(node, ast.Constant) and node.value == "raw_text"`.
  Applied with `s.count(orig) == 1` asserted; the new line is visible at `:68`
  (`grep -n ast.Constant`) and the pre-mutation baseline in the same copy was
  32 passed, so the mutation is live and not a no-op.
- **B — gutting at HEAD.** Same site replaced with `return False`; verified at
  `:66` before the run.
- **C — widening at `49e17a6`.** The walk's inline `if isinstance(node,
  ast.Attribute) and node.attr == "raw_text":` replaced with an `or
  ast.Constant` clause; applied once (`s.count == 1`), and the test's own inline
  `reads()` confirmed still present, so only the walk was touched.
- **D — wrong published count.** `| M7 … | 2 |` → `3` in an archive spec; also
  `(32 tests)` → `(33 tests)` in a second run of the same copy.
- **E — harness.** Run in the `harness` archive; sha256 checked before and after.

Control for the mutation method itself: **A** and **B** are opposite mutations
at the same site and produce disjoint red sets (1 vs 3 failures, with the
blind-spot test the only common member in the direction that matters), so
"all green" is not being read off a mutation that never applied.

---

## Blocking finding

### 1. `LEARNINGS.md:333` says four test modules read the field by attribute; three do

> an AST walk listing every module **under `api/`** that reads `raw_text`
> through ordinary attribute access (four test modules read it by attribute too
> and are outside the walk's scope by design)

Measured, tracked `tests/` only, by AST over `ast.Attribute` with
`attr == "raw_text"`:

```
tests/test_robots.py:                     lines [135, 136]
tests/test_robots_bom_and_groups.py:      lines [352, 370, 380, 391, 411, 412, 414]
tests/test_ssrf_guard_class.py:           lines [188]
MODULE COUNT: 3
```

The fourth citation comes from gate 11's report, which listed
`tests/test_robots.py:135`, `tests/test_robots_bom_and_groups.py:333`, `:392`
and `tests/test_ssrf_guard_class.py:188` — **four lines across three modules**,
then wrote them up as "at least four modules outside `api/`"
(`docs/cycles/2026-12-01_phase9-gate11-qa-gate.md:163`). `b0ede7c` carried the
count into the live fix log without re-measuring it. The 4th line of the four
(`4e477fd:392`) was in a file already in the list.

`tests/test_agent_readiness_checks.py` is almost certainly the file that made a
grep look like four: it mentions `raw_text` at `:222` (as a keyword argument to
the constructor) and `:242` (inside a comment). Neither is an attribute read,
and the paragraph is specifically about attribute reads.

Why this blocks, given everything else passed: this is a published integer in
the file `CLAUDE.md` points reviewers to as the live fix log, and it is wrong in
the batch's own recurring direction — a count written from a gate's enumeration
rather than measured. The same entry, ten lines earlier, already records being
caught for publishing "four files" when the grep returned five. Correcting
"the enumeration is the defect" with a new unmeasured enumeration is the defect.

Cost of the fix: one word, and a forward note in the next commit's message.

---

## Verified as claimed (each of the five brief items)

1. **One predicate, both callers.** `def _reads_raw_text` at `:53`; the walk
   (`_modules_reading_raw_text`, `:481`) and the blind-spot test (`:458`,
   `:468`) both call it; `git grep` shows no other inline
   `isinstance(node, ast.Attribute)` predicate in the file. The old walk body
   and the old test-local `reads()` are both gone.
2. **Widening turns the test red; gutting turns it red.** Numbers above.
   Both directions were run against a copy whose baseline was 32 passed, so
   the result is attributable to the mutation.
3. **The correction in `b0ede7c`'s message is true.** `49e17a6`'s walk, widened
   identically, leaves its suite green at 32 passed. The pre-fix test could not
   see the widening; the post-fix one can. Judgement on the process question is
   under "Non-blocking", item 1.
4. **The completeness overclaim has no fifth home.** Searched rather than
   trusted: patterns for "every module … raw_text", "lists the readers
   mechanically", "cannot appear unnoticed/silently", "catch/cover every
   reader", "no reader … without". Survivors are all correctly scoped:
   `docs/functional-specification.md:4217` and `:4223`,
   `PLAN-V4.0.md:159`, the test comment at `:420-432`, and
   `api/crawler/robots.py:34` ("a new consumer cannot forget to"), which is a
   claim about `__init__` holding the invariant and is true of `getattr`
   readers too. `LEARNINGS.md:333` states api/-only scope, attribute-only
   matching, and the constructor as the reason indirect readers are safe.
   The only false statement in the family is the count, above.
5. **§4.47's bullet is true of the code.** "It calls `_reads_raw_text`, the
   same predicate the walk itself uses" — verified by the call graph;
   "Verified by widening the predicate in an archive copy: the test now goes
   red" — verified by construction A. The bullet's claim about the tenth gate
   finding two further files is accurate (`PLAN-V4.0.md` was already corrected
   when gate 10 ran on `5a67617`).

Also re-derived without taking the brief's word: suite 6607/3/2; frontend 427;
harness 8/2/18/11/2/2 with a byte-identical restore; 32 collected against 32
published; and the parity test red under a wrong row.

---

## Non-blocking observations

1. **Was correcting `49e17a6` forward the right call rather than amending?**
   Yes. Amending would have changed a commit gate 11 had already read, so its
   evidence would no longer map to the tree it describes, and the batch lands
   on `main` where rewriting is not the house style. The correction is in the
   immediately following message, so `git log` shows both. This is the same
   practice `b0ede7c` uses for `49e17a6`, and it is why the wrong count above
   should be fixed in the doc *and* acknowledged in the next message rather
   than by rewriting `b0ede7c`.

2. **"filed as P13" in `b0ede7c`'s message is imprecise.** The entry at
   `LEARNINGS.md:942` ends with `*Pattern:* **P26 at the level of the guard
   rather than the fix.**` The *shape* is P13 (two implementations of one rule)
   and the entry records it, but the entry is not filed as P13. The spec's
   wording — "(P13, and a shape `LEARNINGS.md` had already recorded)" — is
   correct, so only the commit message overstates. Not blocking: no document a
   maintainer acts on carries the wrong claim.

3. **`def _reads_raw_text` is not separated from `CLEAN = (...)` by blank
   lines** (PEP 8 E302; `CLEAN` ends at `:52`, the `def` is `:53`). The repo has
   no Python lint configuration (`pyproject.toml`/`setup.cfg`/`.flake8` all
   absent), so nothing enforces it; cosmetic only.

4. **One suite test is load-sensitive and failed once in this gate.**
   `tests/test_image_head_pass_keeps_its_partials.py::TestOneSlowHostCostsOnlyItsOwnImage::test_a_hanging_host_does_not_hide_three_oversized_images`
   failed in the first full run with `images_measured=0` while two other pytest
   processes and `vitest` were running: the global HEAD budget
   (`_IMAGE_HEAD_BUDGET_S`, default 10s) elapsed for every image. It passes 3/3
   in isolation (2.1s, 2.1s, 1.8s) and in the clean full run. Pre-existing
   timing sensitivity, unrelated to this batch — no production code changed
   here — but worth knowing before reading a lone red in a loaded CI box as a
   regression.

5. **"16 of them in three new classes" remains unmeasured by any test.** It is
   correct (9+3+4), and gate 11 noted the same gap; `_CLAIM` in
   `test_spec_test_counts_are_real.py` reads only `tests/<file>.py … N tests`.
   Carrying it in TODO.md is the right disposition, not a fix now.

6. **`_IMAGE_HEAD_BUDGET_S` is env-overridable** (`TT_IMAGE_HEAD_BUDGET_S`), so
   the flake in item 4 can be made deterministic in CI if it ever bites there.
   Recorded, not requested.

---

## State

- Verdict: **REJECTED** — one wrong published count in the live fix log. Every
  fix gate 11 asked for is present and proven in both directions.
- Working tree: clean before; this file is the only addition.
- Unpushed: exactly the three commits under review; none is a pending spec
  awaiting approval, so the workflow rule about unpushed specs does not apply.
- Micro-spec: not required for this batch — every change is a fix for a finding
  a QA gate already reported, which is inside the gate-loop waiver in
  `CLAUDE.md`. Nothing here is adjacent scope.
- Next: `four` → `three` at `LEARNINGS.md:333`, correct the claim in the next
  commit message, re-gate. No further code or test change is wanted.
