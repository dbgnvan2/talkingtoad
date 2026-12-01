# Phase 9 gate 13 — independent QA gate (2026-12-01)

**VERDICT: APPROVED**

Range reviewed: `4e477fd..HEAD` = four commits, `5a67617`, `49e17a6`,
`b0ede7c`, `48bb563`. Ten files, no production code (`git diff --name-status`
shows nothing under `api/`; `48bb563` is one line of `LEARNINGS.md` plus the
gate-12 report).

Working tree clean before and after. Every mutation ran in a `git archive`
copy under `/Users/davemini/.hermes/cache/scratch/gate13/` (`harness`,
`baseline`, `widen`, `table`, `table2`). The repo was never written to:
`git status --porcelain` is empty at the end of this gate, and
`api/crawler/robots.py` still hashes to
`785bac44b4d86e04ae93f7c93e50d43a0250623b4319cb79a8eeda385ba951ee`, the HEAD
blob.

The deviation in `48bb563` is accepted on the merits. The one count that is
wrong in this batch is gate 12's own summary of its AST result — not a live
document — and it is corrected below.

---

## Paste-ready block for Claude Code

> **Gate 13: APPROVED.** Four commits, `4e477fd..HEAD` (`5a67617`, `49e17a6`,
> `b0ede7c`, `48bb563`); docs and tests only, no production code.
>
> **The deviation is the better fix, not an evasion.** Removing the module count
> from `LEARNINGS.md:333` instead of writing "three" satisfies the entry's own
> rule — *enumerate mechanically or not at all* — where "three" would have been
> a third unmeasured integer in the sentence whose subject is unmeasured
> integers. Nothing in the suite measures how many test modules read the field;
> the claim the number supported (test readers are outside the walk's scope by
> design) does not need a number; the sentence remains grammatical and makes no
> weaker claim than the code supports. Do not write "three".
>
> **Measured independently.** Over every tracked `tests/*.py` file, an
> `ast.Attribute` read of `.raw_text` appears in **3 modules at 10 sites**:
> `tests/test_robots.py` (135, 136),
> `tests/test_robots_bom_and_groups.py` (352, 370, 380, 391, 411, 412, 414),
> `tests/test_ssrf_guard_class.py` (188).
> `tests/test_agent_readiness_checks.py` passes `raw_text=` as a keyword at
> :222 and names the field in a comment; it is not an attribute read and is not
> in the count.
>
> **Gate 12's site figure was wrong; corrected here.** The gate-12 report added
> by `48bb563` says *"three modules at four sites"* in its paste block. Its own
> blocking-finding list contains the ten lines above; the "four" was gate 11's
> four citations, not an AST count. The module figure (three) was right; the
> site figure should be ten. `48bb563`'s commit message already says "ten
> sites", which is correct. The wrong figure survives only in the historical
> gate-12 record; this report is the correction.
>
> **P26 verified.** The entry containing `LEARNINGS.md:942` — the 2026-08-31
> cold-sweeps entry, lines 940–947 — ends at :947 with *"Pattern: P26 at the
> level of the guard rather than the fix."* `P13` is the shape, not the entry's
> label. `48bb563`'s correction of `b0ede7c`'s message is right.
>
> **Standing figures re-derived, not taken on trust:** suite **6607 passed, 3
> skipped, 2 deselected**, exit 0; frontend **55 files / 427 tests passed**;
> harness **M6..M11 = 8 / 2 / 18 / 11 / 2 / 2**, all `ok`, `api/crawler/robots.py`
> restored byte-identical with post-run sha256 `785bac44…951ee` = HEAD blob;
> **32 collected** in `tests/test_robots_bom_and_groups.py` against the
> published "(32 tests)"; **16** in the three new classes (9+3+4); **26** TODO
> adjacents with O2/O3/O4 retained. Corrupting "(32 tests)" to "(33)" and M7's
> published 2 to 3 each turns the relevant parity test red. Widening
> `_reads_raw_text` to also match the string literal turns
> `test_the_walk_cannot_see_indirect_reads` red (**1 failed / 31 passed**) from
> a **32 passed** baseline.
>
> **Non-blocking precision notes, no action required for push.** (1) *"this
> sentence has now published a wrong one twice"* — the earlier "four files"
> error is in the entry's preceding "What would have caught it" bullet, not in
> this sentence; "this entry" would be exact, and the substance (two wrong
> counts in the entry) is true. (2) *"no count is published here"* is true of
> the test-module count; the sentence still correctly publishes "a fifth
> reader" (four readers exist) and "the fourth copy"/"all four" (four homes), so
> it reads as scoped, not absolute. (3) The LEARNINGS list of invisible forms
> omits `operator.attrgetter`, which the test and §4.47 now include; the
> sentence says "cannot see `getattr`, `vars` or `__dict__`", not "only", so
> this is alignment, not a false completeness claim.
>
> **Approved to push.** When referring to the AST result, use **three modules
> at ten sites**; gate 12's "four sites" is an undercount.

---

## Judgment on 48bb563's deviation

Gate 12 asked for `four` → `three` at `LEARNINGS.md:333`. `48bb563` removed the
number instead. Judged on the merits, removal is the better answer:

1. **The rule in the same entry.** Ten lines above, the entry records that the
   "four files" count was wrong when the grep returned five, and draws the rule
   *enumerate mechanically or not at all*. Replacing one unmeasured integer
   with another is the "enumerate" half of a rule whose failure mode was the
   enumeration itself.
2. **Nothing measures it.** No test measures how many test modules read
   `.raw_text`; the AST walk in the test is scoped to `api/`. "Three" would be
   true today and false the moment a test module is added — a count with no
   guard, in the sentence that exists to say counts without guards are the
   defect.
3. **The claim does not need it.** The sentence's job is to say test readers
   are outside the walk's scope by design. That is true of the measured three
   and needs no cardinal. The sentence reads: *"test modules read it by
   attribute too and are outside the walk's scope by design; no count is
   published here…"* — grammatical, and no weaker than the code supports.
4. **It is not parity evasion.** The repo's rule is "measured, or not
   published"; removing a figure is the second half, and is permitted where the
   figure is incidental. This is not the "16 of them in three new classes" case,
   where the number carries meaning a reader would otherwise have to derive.

The one cost is that a reader cannot see "three" without running the scan. That
is acceptable: the scan is in this report, and the sentence no longer invites a
stale number.

---

## The AST count, settled

Command: an AST walk over `git ls-files 'tests/*.py'` (246 files), collecting
every `ast.Attribute` node with `attr == "raw_text"`, deduped per line.

| Module | Attribute sites | Lines |
|---|---|---|
| `tests/test_robots.py` | 2 | 135, 136 |
| `tests/test_robots_bom_and_groups.py` | 7 | 352, 370, 380, 391, 411, 412, 414 |
| `tests/test_ssrf_guard_class.py` | 1 | 188 |
| **Total** | **10** | **3 modules** |

`tests/test_agent_readiness_checks.py` contains `raw_text=` as an `ast.keyword`
at :222 and the word in a comment at :242; neither is an attribute node. It is
correctly excluded. The same scan over `api/` finds **5 modules at 13 sites**
(`engine.py` 3, `robots.py` 1, `crawl.py` 3, `utility.py` 1,
`ai_readiness.py` 5), of which 12 are Load and one (`robots.py:67`) is the
constructor Store. That matches `_KNOWN_CONSUMERS` (5 members) and explains
"a fifth reader" — four modules actually read the field; the fifth would be
caught by the set comparison.

Gate 12's contradiction: its blocking-finding list gives the ten lines above,
and its paste block says "three modules at four sites". The four were gate 11's
four citations (`test_robots.py:135`,
`test_robots_bom_and_groups.py:333/392`, `test_ssrf_guard_class.py:188`), which
were a sample, not the AST result. The module figure in both is right; the site
figure in the paste block is wrong. `48bb563`'s commit message gives ten, and
that is the figure to keep.

---

## Evidence (commands run in this gate)

| Claim | How measured | Result |
|---|---|---|
| Range is the four named commits | `git log --oneline 4e477fd..HEAD` | `48bb563`, `b0ede7c`, `49e17a6`, `5a67617` |
| No production code changed | `git diff --name-status 4e477fd..HEAD` | 10 files: `LEARNINGS.md`, `PLAN-V4.0.md`, `TODO.md`, 3 cycle reports, `docs/functional-specification.md`, 2 test files, 1 harness; nothing under `api/` |
| Working tree clean | `git status --porcelain` before / after | empty / empty |
| Repo `robots.py` untouched | `shasum -a 256 api/crawler/robots.py` vs `git show HEAD:...` | `785bac44…951ee` both |
| Full suite | `./venv/bin/python -m pytest tests/ -q -p no:cacheprovider --tb=short` | **6607 passed, 3 skipped, 2 deselected, 22 warnings in 313.96s**; exit 0 |
| Frontend | `cd frontend && npx vitest run` | **55 files / 427 tests passed**; exit 0 |
| Harness, M6..M11 | `git archive HEAD` copy; `./venv/bin/python tests/tools/mutate_robots_bom.py` | `ok` 8 / 2 / 18 / 11 / 2 / 2; `restored byte-identical`; exit 0 |
| Harness restore is byte-identical | sha256 before / after / HEAD blob in the copy | all `785bac44b4d86e04ae93f7c93e50d43a0250623b4319cb79a8eeda385ba951ee` |
| Published test count | `pytest tests/test_robots_bom_and_groups.py --collect-only -q` | **32 collected**; spec publishes "(32 tests)" |
| 16 in three new classes | collected node ids grouped by class | BomRule 9 + AiReadiness 3 + ThreeParsers 4 = **16**; all three classes introduced in `3edbbcf` |
| AST over tracked tests | own script, `git ls-files 'tests/*.py'` | **3 modules, 10 sites** (table above) |
| AST over `api/` | own script, `api/**/*.py` | **5 modules, 13 sites** (12 Load, 1 Store) |
| `_KNOWN_CONSUMERS` size | read `tests/test_robots_bom_and_groups.py` | 5 members; `test_the_consumer_walk_is_not_vacuous` floor `>= 5` |
| Test-module count is really 3 | same AST scan; keyword-only file excluded | `test_agent_readiness_checks.py` has `raw_text=` at :222 only |
| P26 label | `sed -n '935,950p' LEARNINGS.md` | entry lines 940–947; :947 ends `*Pattern:* **P26 at the level of the guard rather than the fix.**` |
| Line 942 is in that entry | `sed -n '942p' LEARNINGS.md` | the "six of my own guards" bullet |
| Four homes of the overclaim | `git grep -n -E "lists the readers mechanically|appear unnoticed|appear silently|without a test saying|fifth (reader|consumer)" 3edbbcf` | `LEARNINGS.md:333`, `PLAN-V4.0.md:159`, `docs/functional-specification.md:4209`, `tests/test_robots_bom_and_groups.py:403` — **four** |
| "four documents" in the failure message | `git grep -n "cannot appear"` at HEAD | spec :4217, PLAN :159, LEARNINGS :333, test :423 — four files |
| TODO adjacents | header vs `^- \[ \]` under the section | header **(26)**, **26** items; `G9-O2`, `G9-O3`, `G9-O4` retained |
| Parity file size | `pytest tests/test_mutation_table_matches_the_harness.py --collect-only -q` | **12 collected** |
| Count-check file size | `pytest tests/test_spec_test_counts_are_real.py --collect-only -q` | **13 collected** |
| The test-count pin can fail | archive `table`: `(32 tests)` → `(33 tests)`, run the count test | **1 failed, 12 passed**; failure names `test_robots_bom_and_groups.py-33` |
| The mutation-row pin can fail | archive `table2`: M7 published 2 → 3, run the parity test | **1 failed, 11 passed**; `published count != recorded count for [('M7', 3, 2)]` |
| The walk test is not testing its own copy | archive `widen`: `_reads_raw_text` also matches `ast.Constant "raw_text"`, run the robots file | **1 failed, 31 passed**; red = `test_the_walk_cannot_see_indirect_reads` |
| Same copy before the mutation | archive `baseline`: untouched HEAD copy, run the robots file | **32 passed** |
| Five `api/` files read `.raw_text` | `git grep -l "\.raw_text" HEAD -- api/` | engine, robots, crawl, utility, ai_readiness — **5** |
| Static scan, added Python lines | `git diff 4e477fd..HEAD -- '*.py' \| grep '^+' \| grep -E "os\.system\|shell=True\|eval\(\|exec\(\|pickle\|subprocess\|password\|secret\|api[_-]?key\|token\s*=\|f\"SELECT"` | **no hits** |

### Constructions (all in `git archive` copies, never in the repo)

- **harness** — untouched HEAD copy; the script's own site-count assertions ran
  (`M6` 1 occurrence, `M7`/`M8`/`M9` 2, `M10`/`M11` 1), so no mutation was a
  no-op; restore checked in the script's `finally` and by sha256 afterwards.
- **baseline** — untouched HEAD copy, 32 passed.
- **widen** — `_reads_raw_text`'s generator gained
  `or (isinstance(node, ast.Constant) and node.value == "raw_text")`; applied
  once (`s.count(orig) == 1`), the new line is at `:68`; 1 failed / 31 passed.
- **table** — `(32 tests)` → `(33 tests)` in the spec; count test red.
- **table2** — `| M7 … | 2 |` → `3`; parity test red.

---

## Count and completeness claims checked in the batch

| Claim (live document) | Measured | Status |
|---|---|---|
| AST walk lists every module under `api/` | 5 modules; set equality test enforces it | true |
| "a fifth reader written that way cannot appear silently" | 4 reader modules exist (engine, crawl, utility, ai_readiness); a fifth reader in a *new* module fails the set comparison | true for a new module; a second read inside an existing module is invisible (gate 10 N1) — see non-blocking 6 |
| "test modules read it by attribute too" (no count) | 3 modules, 10 sites | true, and deliberately uncounted |
| "This sentence was the fourth copy" / "all four" | 4 homes at `3edbbcf` | true |
| "Four files described this walk as catching any new reader" | 4 homes | true |
| "four documents describe the walk as attribute-only" | spec, PLAN, LEARNINGS, test comment | true |
| "two of four, twice" | corrections landed in `833ca05` (spec), `5a67617` (PLAN), `49e17a6` (LEARNINGS + test comment), totaling four; whether the two rounds each found two is a narrative, not a machine-checked figure | consistent with the commit history; not machine-checked |
| "the three-row paragraph above" | M7/M10/M11 table has 3 rows | true |
| "M7's count of 2 … only two tests distinguish a run" | harness M7 red set = exactly 2, both double-BOM tests | true |
| "the two consumer-level strips" | §4.45 and §4.46 | true |
| "Five mutations" (§4.46, at `1784070`) | five named, one deleted, M8/M11 still writable | true, historical and scoped |
| "32 tests" | 32 collected | true |
| "16 of them in three new classes" | 9+3+4 | true |
| "12 tests" (parity file) | 12 collected | true |
| "13 tests" (count-check file) | 13 collected | true |
| "(26)" TODO adjacents | 26 items | true |
| "five files" (`grep -rln "\.raw_text" api/`) | 5 files; 2 outside the §4.45/46 fix | true |
| "this sentence has now published a wrong one twice" | two wrong counts in the entry; the earlier one is in the preceding bullet | substance true; "this sentence" is loose — see non-blocking 1 |
| "no count is published here" | no test-module count is published; the sentence still has "a fifth reader", "the fourth copy", "all four" | true as scoped — see non-blocking 2 |

No other count or completeness claim in the batch's live documents was found
wrong. The one wrong figure in the batch is gate 12's "four sites", in the
historical cycle record, and it is corrected above.

---

## Non-blocking observations

1. **"this sentence" vs "this entry" in `LEARNINGS.md:333`.** The Fix sentence
   published a wrong count once — "four test modules" in `b0ede7c`. The earlier
   "four files" error is recorded in the entry's preceding "What would have
   caught it" bullet. The parenthetical's "twice" is true of the entry, not of
   the grammatical sentence; "this entry" would be exact. The substance — the
   entry has now published a wrong count twice — is what the fix is reasoning
   from, and it is true. Not blocking; no doc a maintainer acts on is misled.

2. **"no count is published here" is scoped, not absolute.** It is true of the
   test-module count, which is the subject of the parenthetical. The sentence
   still correctly publishes "a fifth reader" (four readers exist) and "the
   fourth copy"/"all four" (four homes). A reader who takes "no count" as
   covering the whole sentence can find counts; a reader who follows the
   parenthetical's subject cannot. Consider "the number of test modules is not
   published here" if the line is touched again.

3. **LEARNINGS' invisible-form list omits `operator.attrgetter`.** The test and
   §4.47 now include it; `LEARNINGS.md:333` says the walk "cannot see `getattr`,
   `vars` or `__dict__` access". The sentence does not say "only", so this is
   illustrative rather than a false completeness claim; aligning it would be
   tidy, not necessary.

4. **Gate 12's non-blocking item 3 quoted the pre-`b0ede7c` wording.** It says
   the failure message's *"Three documents"* survives a fair reading; at HEAD
   the message says *"four documents"* (changed in `b0ede7c`), and four is the
   correct file count. The note was stale, not the tree.

5. **`docs/cycles/*.md` is the cycle record.** It contains the rejected claims
   being discussed, including gate 12's "four sites", by design. This report
   corrects the figure; the record itself is not treated as a live claim, the
   same convention gate 10 used for the overclaim search.

6. **"a fifth reader … cannot appear silently" is module-granular (gate 10
   N1).** The recorded set is a set of module paths. A fifth reader in a new
   module fails the set comparison; a second `data.raw_text` read added inside
   an existing module changes no set entry and is invisible. Gate 10 measured
   this and recorded it as non-blocking because the spec's "consumer" is
   module-level and the constructor invariant makes the residue safe. The
   LEARNINGS word "reader" is looser than "module that reads it"; tightening it
   would close the reading. This batch did not introduce or worsen it, and it
   is not a reason to hold the push.

---

## State

- Verdict: **APPROVED** — the deviation is sound, every standing figure is
  re-derived, no live count claim in the batch is wrong, and the one overbroad
  completeness reading ("a fifth reader") is gate 10's recorded module-granular
  limit, unchanged by this batch.
- Working tree: clean before; this file is the only addition.
- Unpushed: exactly the four commits under review; none is a pending spec
  awaiting approval, so the workflow rule about unpushed specs does not apply.
- Micro-spec: not required — every change is a fix for a finding a QA gate
  already reported, inside the gate-loop waiver in `CLAUDE.md`.
- Next: push. When quoting the AST result, use **three modules at ten sites**;
  gate 12's "four sites" is the undercount.

---

**VERDICT: APPROVED**
