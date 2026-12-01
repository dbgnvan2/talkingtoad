# QA Gate — Phase 9 gate-2 fix batch — bf086e6 (origin/main..HEAD, 4 commits)

**Verdict: REJECTED**

The engine fix is correct and verified. The rejection is of three statements the
batch makes about its own work, all of them the same class this batch exists to
close (P6 — verify the claim against the artifact): `§4.43` asserts a guarantee
its new test does not provide, `§4.44` gives a false derivation for a number that
happens to be right, and the new TODO.md test passes with a real extra item
present. One live defect of the class the robots test file exists to prevent also
remains reachable. No engine logic change is required.

```
QA GATE VERDICT: REJECTED

Range: origin/main..HEAD (4 commits: f74795a + fead42c [already gated],
       49b3d84 engine completeness guard at both sites, bf086e6 docs figures
       + TODO count test)
HEAD:  bf086e6  docs: correct four figures the second gate caught, and pin one
       with a test
Suite: 6517 passed, 3 skipped, 2 deselected (372.91s) — 0 failures
Frontend: 427 passed / 55 files (no .js/.jsx in the diff)
Static scan on added lines: 0 findings. Tree clean; all mutations were run in a
scratch copy, never in the repo.

VERIFIED AS CLAIMED
  * `_complete()` is the single guard; both construction sites call it
    (engine.py:859 `_nothing_measured`, engine.py:1116 `_finish`). No third
    site exists (AST walk, `CrawlResult(` grep).
  * 24th-field probe: 14 failed / 7 passed, exactly as claimed (was 10 of 16).
  * Guard survives `python -O` (explicit `raise AssertionError`, `__debug__`
    False, still raises).
  * All five robots mutations the batch claims are caught: delete filter
    (4F/2P), strip→lstrip (2F/4P), [:200] (2F/4P), comment filter removed
    (4F/2P), blank lines kept (4F/2P).
  * `run_crawl` is 1,538 lines by AST (889–2426). TODO.md Adjacent = 19 items,
    header 19.

DEFECTS
  D1 (doc, false guarantee). §4.43 "A third construction site cannot bypass it
     quietly" / "Verified against a mutation ... caught" is false as a class
     claim. `TestEveryConstructionSiteIsGuarded` is a per-line substring grep:
       - an unguarded site whose line ends `# ... _complete()` passes 5/5;
       - an unguarded site built through `_FACTORY = CrawlResult` passes 5/5
         (the grep never sees a `CrawlResult(` at all);
       - conversely a correctly guarded two-line call
         `CrawlResult(\n    **_complete(fields))` FAILS the test.
  D2 (doc, false derivation). §4.44 "1,538 = 1,535 + the three the §4.43 guard
     added inside `_finish`". Measured by AST: 1,535 (a2a5065) → 1,548
     (f74795a, +13) → 1,538 (49b3d84, −10 as the check moved out to
     `_complete`). The total is right by coincidence; the provenance is wrong.
  D3 (test, under-counts). `tests/test_todo_adjacent_count_is_real.py` counts
     only `^- \[[ x]\] `. Add a real 20th item written `* [ ] ...` and all four
     tests pass with the header still saying 19.
  D4 (product, live). A robots.txt served with a UTF-8 BOM still presents a
     comment as a directive: `_preflight` returns
     ['\ufeff# a comment line', 'User-agent: *', ...]. No test covers it. This
     is the Q4 defect, still reachable.

NON-BLOCKING (carry, do not block on)
  * robots fixture still blind to: `[:300]` truncation (6/6 pass), dedupe of
    repeated rules (6/6), colon-less lines dropped (6/6), and every
    `Crawl-delay:` line dropped (6/6) — the last is a directive the same
    function parses into `crawl_delay_s`.
  * seam-B row: "12 read by `_finish`" requires the cut at/after line 950
    (`orphan_detection` is defined at 949); at the cut that yields the row's
    own 28, my count is 11. The "no single cause" hedge also drops the cause
    the previous gate had already isolated (comprehension targets + module
    constant). Record the method, not a hedge.
  * no `docs/pending/` micro-spec for either commit (previous gate's open
    ruling, still open).
  * all 4 commits authored `Your Name <you@example.com>` — repo-local git
    identity unset; fine for the suite, wrong for GitHub attribution.

DO NOT IMPLEMENT the pending spec in docs/pending/ until this is re-gated.

Required before re-gate: D1 (AST-based site check, or reword §4.43 down to
what the grep actually guarantees), D2 (real sequence), D3 (count every
top-level list-item form), D4 (strip the BOM, add the test).
```

Independent verification of the four commits below. Read-only git only (`log`,
`show`, `diff`, `status`). Every mutation was applied to a copy of `api/`,
`tests/`, `pytest.ini` and `TODO.md` under
`$HERMES_SCRATCH/gate-copy` and run there; the repo tree was never written to
and `git status --porcelain` was empty before and after. No `git stash`,
`checkout`, `restore`, `reset`, `clean` or `worktree` was run.

## Range and state

```
$ git log --oneline origin/main..HEAD
bf086e6 docs: correct four figures the second gate caught, and pin one with a test
49b3d84 fix(engine): one completeness guard, at every construction site (gate 2)
fead42c docs: correct four figures the Phase 9 gate caught, and record three adjacents
f74795a fix(engine): a completeness guard that only worked one way (gate Q2, Q4)
$ git rev-list --count origin/main..HEAD   -> 4
$ git status --porcelain                   -> (empty)
```

f74795a and fead42c were gated previously (`docs/cycles/2026-11-30_phase9-gate-fixes-qa-gate.md`,
APPROVED with findings). This gate weights 49b3d84 and bf086e6, the claimed
fixes for those findings, and re-checks the four claims made for them.

## Evidence

Every row is a command run in this gate.

| # | Claim / check | Command | Result |
|---|---|---|---|
| 1 | Full backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6517 passed, 3 skipped, 2 deselected**, 22 warnings, 372.91s |
| 2 | Frontend | `cd frontend && npx vitest run` | **427 passed / 55 files**, 53.73s |
| 3 | `run_crawl` length at HEAD | `ast` over `api/crawler/engine.py` | `run_crawl 889–2426 = 1538` ✔ matches §4.44 |
| 4 | Length at each commit in range | `ast` over `git show <ref>:api/crawler/engine.py` | 22b705b **1535**, a2a5065 **1535**, f74795a **1548**, fead42c **1548**, 49b3d84 **1538**, bf086e6 **1538** |
| 5 | Construction sites | grep + AST walk of the module | exactly 2: `859 CrawlResult(**_complete(dict(` and `1116 CrawlResult(**_complete(fields))` |
| 6 | 24th-field probe (add field + classify in `_DISCLOSURE`) | copy, `pytest tests/test_crawl_result_discloses_what_it_measured.py` | **14 failed, 7 passed** ✔ exactly as claimed; failures include `TestACrawlThatNeverStartedSaysSo` (early-abort path) |
| 7 | Guard under `python -O` | `./venv/bin/python -O -c "..._complete(...)"` | `AssertionError` raised, `__debug__ = False` ✔ |
| 8 | Unguarded site, comment mentions `_complete()` | copy, guard class | **5 passed** ✘ gap |
| 9 | Unguarded site via `_FACTORY = CrawlResult` | copy, guard class | **5 passed** ✘ gap |
| 10 | Correctly guarded, two-line call | copy, guard class | **1 failed** ✘ false positive |
| 11 | Robots: delete the filter | copy, `test_robots_rules_are_rules.py` | 4 failed, 2 passed ✔ caught |
| 12 | Robots: `strip()` → `lstrip()` | copy | 2 failed, 4 passed ✔ caught |
| 13 | Robots: `stripped[:200]` | copy | 2 failed, 4 passed ✔ caught |
| 14 | Robots: comment filter removed | copy | 4 failed, 2 passed ✔ caught |
| 15 | Robots: blank lines kept | copy | 4 failed, 2 passed ✔ caught |
| 16 | Robots: `stripped[:300]` | copy | **6 passed** ✘ (LONG_RULE is 253) |
| 17 | Robots: dedupe repeated identical rules | copy | **6 passed** ✘ |
| 18 | Robots: drop lines with no colon | copy | **6 passed** ✘ |
| 19 | Robots: drop all `Crawl-delay:` lines | copy | **6 passed** ✘ |
| 20 | Robots.txt with a UTF-8 BOM, through the real `_preflight` | copy, respx + `_preflight` | `['\ufeff# a comment line', 'User-agent: *', 'Disallow: /private/']` ✘ |
| 21 | TODO.md Adjacent count | three parsers (col-0 checkbox, any-indent checkbox, any bullet) | header **19**; 19 / 19 / 19 ✔ |
| 22 | TODO.md + a real 20th item as `* [ ]` | copy, `test_todo_adjacent_count_is_real.py` | **4 passed** with 20 items and header 19 ✘ |
| 23 | Seam B, one fixed rule (names defined in [835,b), read at ≥b) | `ast` over `git show 2eb6d10:api/crawler/engine.py` | b=947 **26**, b=949 **28** (+`external_checked`, +`external_dropped_job_cap`), read-by-`_finish` 9 / 11 / 12 at 947 / 949 / 950 |
| 24 | Static scan, added lines | `git diff origin/main..HEAD -- '*.py'` filtered for secrets, `os.system`, `shell=True`, `eval(`/`exec(`, `pickle`, SQL f-strings | 0 findings |
| 25 | Registry / issue codes / thresholds / GUI | `git diff --stat origin/main..HEAD -- …` | untouched — correct, nothing user-facing shipped |

## D1 — the construction-site test is a per-line substring grep

`TestEveryConstructionSiteIsGuarded._sites()` keeps lines containing
`"CrawlResult("` and asserts each such line also contains `"_complete("`. Two
independent evasions, both verified (rows 8–9 of the table):

```python
# 5/5 guard tests pass; unguarded.
def _legacy_result(**fields) -> CrawlResult:
    return CrawlResult(**fields)  # route through _complete() like the others

# 5/5 guard tests pass; no "CrawlResult(" line exists at all.
_FACTORY = CrawlResult

def _legacy_alias(**fields) -> CrawlResult:
    return _FACTORY(**fields)
```

And the inverse, row 10: a **correctly** guarded call written in the natural
multi-line form fails the test, because `_complete(` is on the continuation
line. That pushes authors toward one-line calls to satisfy a grep, which is the
opposite of what the test is for.

The claim under attack is §4.43's "A third construction site cannot bypass it
quietly." It can, quietly, two ways. The test's docstring says the same thing,
and the commit message's "verified against a mutation routing one site through
an unchecked passthrough: caught" is true only for the mutation shape that keeps
`CrawlResult(` and drops `_complete(` from one line.

Fix: walk the module AST for `ast.Call` nodes whose `func` resolves to the
`CrawlResult` name, and assert each call is the argument of a `_complete` call —
plus one check that no module-level name is assigned `CrawlResult` (closes the
alias). Or make it structural with a `__post_init__` sentinel, which no caller
can bypass. If neither is done, §4.43 must be reworded down to what the grep
actually guarantees.

## D2 — the line count is right, the derivation is not

§4.44: "`run_crawl` is 1,538 lines — 1,535 immediately after the extraction,
plus the three the §4.43 completeness guard added inside `_finish`."

Measured (row 4): 1,535 at a2a5065, **1,548** at f74795a (+13, the first,
`_finish`-only guard), **1,538** at 49b3d84 (−10: the same check was removed
from `_finish` and hoisted into a module-level `_complete` that lives *outside*
`run_crawl`). There was never a 1,535 + 3. The final number is correct and the
explanation is fabricated, which is worse than a wrong number: a reader
re-deriving it finds 1,548 and cannot tell whether the doc or the code is wrong.

This is the third consecutive wrong figure for this one function (1,536 →
1,535 → 1,548 actual → 1,538). The pattern is in `LEARNINGS.md` already: a line
count is a claim with a date. The fix is to state the number as of the commit
and, if history is given, give the real three-step sequence.

## D3 — the TODO count test can pass while the count is wrong

`_items()` is `re.findall(r"^- \[[ x]\] (.+)$", body, re.M)`. A new adjacent
written in any other top-level list form is invisible to it. Verified (row 22):

```
* [ ] **A twentieth adjacent item ...** detail long enough to pass the floor.
-> 4 passed; header 19; 20 items present.
```

The 19 today is real (row 21: three independent parsers agree, and every item
has a description over the 30-character floor). The claim "pinned by a test" is
true only for one bullet syntax; the test's own docstring says it protects
against the header drifting from the items, and it does not do that for an item
that is added in a different form. Cheap fix: count
`^\s{0,3}[-*+] \[[ x]\]` and assert no other `^\s{0,3}[-*+] ` line appears in
the section body, so a new top-level item in any shape is either counted or
flagged.

## D4 — the original robots defect is still reachable

The file exists because "a comment presented as a directive is a statement about
the user's site that is not true". A robots.txt served with a UTF-8 BOM — legal,
and what some generators emit — still produces exactly that (row 20), because
`"\ufeff".strip() == "\ufeff"`. The repo already knows this class: the llms.txt
check 100 lines earlier does `.lstrip("\ufeff")` for the same reason. No test in
the new file covers it. Fix: strip the BOM once from `robots_data.raw_text` (or
`stripped.lstrip("\ufeff")` in the filter) and add a seventh test asserting a
BOM'd comment is not kept and a BOM'd directive is.

## Non-blocking observations

1. **Robots fixture is still one input class wide.** Rows 16–19: `[:300]`
   truncation, dedupe, colon filter, and dropping every `Crawl-delay:` line all
   pass all six tests. `Crawl-delay` is the one worth writing: the same
   `_preflight` parses it into `crawl_delay_s` a few lines above the filter that
   would be dropping it from the reader's list. A `Crawl-delay: 10` line in the
   fixture, asserted present and whole, closes the most realistic of the four.
2. **The "12" is boundary-sensitive by one.** `orphan_detection` is defined at
   line 949, the last line of region B (835–949). Row 23: with one fixed
   scoping rule, b=947 gives 26 and b=949 gives 28, and read-by-`_finish` is 11
   at 949 and 12 at 950. The table's 26–28 and its 12 therefore do not come from
   the same cut. The previous gate had already isolated the cause of the spread
   (28 counts comprehension targets and the module constant, 26 does not); the
   new text replaces that with "no single cause", which is less informative and
   not what the earlier measurement found. The right fix is to state the scoping
   rule and the cut convention, not a hedge about causes.
3. **Duplicate rule check in `_finish`.** `assert not unknown` at
   `engine.py:1114` now duplicates `_complete`'s unknown check. It is harmless —
   it improves the message at that call site — but it is a second implementation
   of one rule (P13-adjacent); worth a comment saying it is a message shim, not
   the guard.
4. **Process: no micro-spec.** Neither 49b3d84 nor bf086e6 has a
   `docs/pending/` snippet. CLAUDE.md's rule reads absolute ("before any
   implementation code or tests for ... a bug fix"). The previous gate raised
   this as an open ruling (its report line 451) and it remains unresolved; if
   the gate loop supersedes the rule, CLAUDE.md should say so.
5. **Author identity.** All four commits are `Your Name <you@example.com>`.
   Repo-local `user.name`/`user.email` is unset. The suite does not care; GitHub
   attribution does, and this is the batch about to be pushed.
6. **4 commits unpushed**, which is the state this gate exists to certify, not a
   workflow violation. `PLAN-V4.0.md`, `docs/thresholds.md`,
   `checkers/registry.py`, `frontend/src/data/issueHelp.js` and
   `docs/issue-codes.md` untouched — correct: no codes, no numeric bounds, no
   endpoints, no GUI change.
7. **`docs/pending/2026-11-30_phase9-decomposition.md` retained** (annotated
   `FOLDED` for earlier items, still the live Phase 9 spec for 9.5+). Previous
   gate's observation 7 stands; not this batch's doing.

## What would change the verdict

Only D1–D4, and each is small:

- D1: AST-based construction-site test (plus alias check), or §4.43 reworded to
  the truth. If reworded, the test should be described as "catches a third site
  written in the same one-line shape", which is what it does.
- D2: replace the derivation with the measured sequence, or drop the history and
  state the number as of this commit.
- D3: widen the item regex and assert no uncounted top-level items.
- D4: strip the BOM, add the test.

Nothing in `api/crawler/engine.py`'s logic needs to change: the guard is correct
at both sites, it is the only guard, and it survives `-O`.
