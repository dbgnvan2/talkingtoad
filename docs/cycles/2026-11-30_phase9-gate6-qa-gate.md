# Phase 9 Gate 6 — QA gate, `origin/main..HEAD` (11 commits)

**Range:** `f74795a fead42c 49b3d84 bf086e6 4b9089c e236ec4 7853dab 1a81849 1784070 3edbbcf 833ca05`
**HEAD:** `833ca051fdcee674221802c2494f2fb362a51226`
**Reviewer:** external QA gate (read-only `git`; every mutation run in a `git archive` scratch copy outside the repo; no tracked file modified)
**Verdict:** **REJECTED** — code unchanged and correct; one false claim in the new commit (B1). Every other correction in the commit verifies true.

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED
Range: origin/main..HEAD (11 commits, f74795a..833ca05)
Suite:   6592 passed, 3 skipped, 2 deselected — ./venv/bin/python, EXIT 0 (293.11s)
Frontend: 427 passed / 55 files — EXIT 0
Static scan: 0 findings (no api/ file and no JS/TS file changed in HEAD)
Mutation script: 8 / 2 / 18 / 11 measured in a scratch archive; restored byte-identical

Everything gate 5 asked for is done and true except one sentence:
F1 (LEARNINGS five files)      TRUE — grep finds exactly the five named, utility.py
                                      and ai_readiness.py are the two outside the fix.
F2 (AST walk wording)          TRUE — the walk sees ast.Attribute only; the new
                                      paragraph says exactly that and states the
                                      construction invariant as the real protection.
O1 (floor 9, self-claim)       DONE — 9 live claims, floor 9, self-claim (12) present.
O2 ((file,count) exemption)    TRUE — moving the marker onto the live (31) claim
                                      turns 2 tests red.
O4 (both spellings, 26 = 13/13) TRUE — regex matches both; 26 collected, split 13/13.
O5 (15 of 31)                  TRUE — three new classes collect 8 + 3 + 4 = 15.
Structural (4.47 cut down)     DONE — 128 -> 123 lines; narrative moved to
                                      docs/cycles/2026-11-30_robots-bom-enumeration.md.
Scope narrowing               ACCURATE — "published test count" in spec, LEARNINGS,
                                      docstring; TODO 23 header == 23 items.

One blocking finding, one sentence, no new prose and no code change:

B1. functional-spec 4.46:4126-4128 says "Three of those five no longer exist.
    §4.47 deleted the rescan-path strip and replaced `lstrip` with `removeprefix`,
    so mutations three, four and five cannot be written against the current code
    at all."
    FALSE. Only mutation three is unwritable. At HEAD (measured in a scratch
    archive of HEAD):
      M1 remove the _parse_robots strip   -> writable, 4 red (was 3 at 1784070)
      M2 comment-as-separator             -> writable (the `startswith("#")`
                                             branch is at robots.py:213)
      M3 remove the rescan-path strip     -> NOT writable: crawl.py has 0
                                             occurrences of "ufeff"
      M4 `replace` instead of the strip   -> writable, 2 red single-site (was 1)
      M5 `lstrip("\ufeffU")`              -> writable, 10 red single-site / 18
                                             both sites (was 7) — and this is
                                             exactly §4.47's own table row 3
                                             (line 4246), which the committed
                                             script measures as M8 = 18.
    So the sentence is false for M4 and M5, and it contradicts the table four
    paragraphs below it in the same section-pair. The real reason 4.46's figures
    are historical is that the file grew from 15 to 31 tests and the primitive
    changed — not that the mutations cannot be written.

Correct it to one of:
  (a) "One of those five no longer exists: §4.47 deleted the rescan-path strip,
      so mutation three cannot be written against the current code. Mutations four
      and five target the same line and still fire, at 2 and 10 red single-site
      (18 for both sites), against a file that has doubled in size."
  (b) "Only mutation three is now inexpressible; the other four are writable and
      4.47's table records them against the current code."

Non-blocking (do not restructure; optional):
N1. The named self-claim assert at tests/test_spec_test_counts_are_real.py:136 is
    shadowed by the floor at :127 for the exact deletion case — deleting the (12
    tests) claim fires the floor first (8 claims). The suite still goes red, so
    the protection is real; the commit message's "asserted by name" is true as a
    code statement but that assert is not what fires in that scenario.
N2. tests/test_spec_test_counts_are_real.py:174 still says "a published integer"
    where the narrowed vocabulary is "published test count". Cosmetic.

Do not implement the next pending spec. Fix B1's sentence and re-run this gate.
Do not touch the code: it is correct as it stands.
```

---

## Evidence

Every row is a command run in this gate, on the committed tree at `833ca05`.

| Check | Command | Result |
|---|---|---|
| Range | `git log --oneline origin/main..HEAD` | 11 commits, `f74795a` .. `833ca05` |
| Working tree | `git status --porcelain` before and after | empty before; only this gate file after |
| Production code touched | `git show --name-only HEAD`, grep `^api/` | no `api/` file changed; changed: LEARNINGS.md, TODO.md, 2 cycle records, functional-specification.md, tests/test_spec_test_counts_are_real.py |
| Full suite | `./venv/bin/python -m pytest tests/ -q --strict-markers -p no:cacheprovider --tb=short` | `6592 passed, 3 skipped, 2 deselected, 22 warnings in 293.11s`; exit 0 |
| Frontend | `cd frontend && npm test` | `Test Files 55 passed (55)`, `Tests 427 passed (427)`; exit 0 |
| Static scan | added `*.py` lines vs secrets / `os.system` / `shell=True` / `eval` / `exec` / `pickle` | 0 findings |
| Mutation script | scratch `git archive HEAD` + `tests/tools/mutate_robots_bom.py` | `8`, `2`, `18`, `11` failed — all match §4.47; `restored byte-identical`; exit 0 |
| Restore proof | `shasum -a 256` before / after | `785bac44…b951ee` identical in scratch |
| **F1** consumer grep | `grep -rln "\.raw_text" api/`; `grep -rln ... \| wc -l` | 5 files: engine, robots, crawl, utility, ai_readiness |
| **F1** naming | `sed -n '332p' LEARNINGS.md` | names all five; `utility.py` "only passes the text through to a response"; `ai_readiness.py` "was the missed parser" |
| **F1** utility usage | `grep -n raw_text api/routers/utility.py` | single hit, line 154: `"raw_text": data.raw_text,` — pass-through confirmed |
| **F2** walk predicate | read `test_the_consumer_list_is_complete` / `_modules_reading_raw_text` | `isinstance(node, ast.Attribute) and node.attr == "raw_text"` — nothing else |
| **F2** wording | `sed -n '4207,4216p' docs/functional-specification.md` | states ast.Attribute only; names getattr/vars/`__dict__` as invisible; says those reads stay BOM-free because the invariant is at construction |
| **O4** both spellings | regex against 5 synthetic forms | `(21 tests)` → match; `— 16 tests` → match; `-- 16 tests` → match; `(15 tests) at that revision` → match + historical flag |
| **O4** claim surface | enumerate `_CLAIM.finditer` over the spec | 10 matches: 9 live + 1 historical; all 9 are genuine file-count claims, no spurious match |
| **O4** count | `pytest --collect-only -q tests/test_crawl_result_discloses_what_it_measured.py` | 26 collected |
| **O4** split | per-class collection | exits: 3 + 5 + 2 + 3 = 13; field list/guard: 2 + 1 + 10 = 13 |
| **O1** live count | module `_claims()` == parametrize ids | 9 live claims |
| **O1** self-claim | collected ids | includes `test_spec_test_counts_are_real.py-12`; file collects 12 tests |
| **O1** floor | scratch: delete the (12 tests) claim | 1 failed — floor `len(claims) >= 9` fires at 8 claims (named assert not reached) |
| **O2** marker move | scratch: move "at that revision" onto the live (31) claim | 2 failed (`test_a_historical_claim_is_exempt_only_when_it_says_so`, and the `[15]` param) |
| **O3** 4.46 figures at 1784070 | scratch archive of `1784070`, five mutations, one file | 3 / 2 / 1 / 1 / 7 failed — matches 4.46; unmutated 15 passed |
| **O3** writability at HEAD | scratch archive of HEAD, one mutation at a time | M1 4 red; M4 2 red single-site (4 both sites); M5 10 red single-site (18 both sites); M3 target absent |
| **O5** three new classes | per-class collection | `TestTheBomRuleLivesInOnePlace` 8, `TestTheAiReadinessChecksSeeThroughABom` 3, `TestTheThreeParsersDisagreeAboutBlankLines` 4 = 15; file 31 |
| **Structural** | AST/section span at HEAD^ vs HEAD | §4.47: 128 → 123 lines; "Why the enumeration failed twice" and "The fix is to stop enumerating" gone |
| **Structural** | `ls docs/cycles/2026-11-30_robots-bom-enumeration.md` | present, 6 sections, declares itself non-canonical |
| **Scope narrowing** | `grep -rn "published integer"` | rule statements use "published *test count*"; remaining hits are unrelated (seam test docstring, cycle records, TODO adjacent) |
| **TODO count** | header vs `^- \[ \]` under `## Adjacent` | header 23, 23 items |
| **Carry-forward** | `__new__` / `object.__setattr__` in `api/` | none — constructor invariant cannot be bypassed that way |
| **Issue-code parity** | `registry.py` not in HEAD; suite green | n/a — no catalogue change |
| **WP/GUI rules** | `git show --name-only HEAD` | no WP router, no frontend, no GUI change |

---

## Blocking finding

### B1 — 4.46 publishes a writability claim its own next paragraph refutes

`docs/functional-specification.md:4126-4128`:

> Three of those five no longer exist. §4.47 deleted the rescan-path strip and
> replaced `lstrip` with `removeprefix`, so mutations three, four and five cannot
> be written against the current code at all.

The first half is a correct observation about *why the counts changed*; the
conclusion is wrong. Measured against HEAD, in a scratch archive:

| 4.46 mutation | Writable at HEAD? | Red at HEAD | Red at 1784070 |
|---|---|---|---|
| M1 remove the `_parse_robots` strip | yes — line 178 exists | 4 | 3 |
| M2 comment-as-separator | yes — `startswith("#")` branch at robots.py:213 | not re-measured | 2 |
| M3 remove the rescan-path strip | **no** — `api/routers/crawl.py` has 0 `ufeff` | — | 1 |
| M4 `replace` instead of the strip | yes | 2 (single site) / 4 (both) | 1 |
| M5 `lstrip("\ufeffU")` | yes | 10 (single site) / 18 (both) | 7 |

Only M3's site was deleted. M4 and M5 are ordinary one-line substitutions at a
line that still exists (`robots.py:178`,
`text = text.removeprefix("\ufeff")`), and both fire.

The sentence also contradicts the document four paragraphs later. §4.47's table
(4242-4247) lists

> | `lstrip("\ufeffU")`, the typo that eats the `U` of `User-agent` | 18 |

and the committed script produces exactly that: M8 = 18, measured this gate,
byte-identical restore. That is 4.46's mutation five, written against the current
code, with a figure. A reader is told on line 4127 that it cannot be written and
on line 4246 what it measures.

This is the fifth recurrence of the same defect class in this range — a status
claim about an artifact, asserted without running the thing that would refute it —
and it was introduced by the commit whose subject is that class. It is not a
prose preference: it is a checkable false statement in the canonical spec.

**Fix:** one sentence. Say that only mutation three is inexpressible (its site was
deleted), and that four and five remain writable at different counts because the
file grew from 15 to 31 tests; 4.47's table already carries the current numbers.
No new narrative, no code, no test change.

---

## Non-blocking observations

**N1 — the named self-claim assert is shadowed by the floor in the exact case it
guards.** `tests/test_spec_test_counts_are_real.py:127` asserts `len(claims) >= 9`
before `:136` asserts that the self-claim is present. Deleting the spec's
`(12 tests)` claim leaves 8 claims, so the floor fails first and the named assert
is never reached. The file still goes red, so the fixed point holds; only the
credit in the commit message ("the self-claim asserted by name") overstates which
assertion does the work in that scenario. Verified in a scratch copy: 1 failed,
`parsed only 8 test-count claims`.

**N2 — vocabulary drift in one message.** `tests/test_spec_test_counts_are_real.py:174`
still says "Each exempt claim is a published integer nothing measures" while the
rule was narrowed everywhere else to "published test count". The exempt claim is a
test count, so the sentence is not false; it is only looser than the rule above it.

**N3 — carry-forward from gate 5 (not new).** `tests/tools/mutate_robots_bom.py`
still edits a tracked file in place and restores in `finally`. This gate ran it in
a `git archive` scratch copy so that no tracked file was ever written; the hazard
noted in gate 5 O8 is unchanged and is not a reason to reject.

**N4 — "Every claim … is checked" is qualified, not false.** §4.47:4220 begins
"Every claim in this document of the form … is checked", and the next sentence
carves out the historical exemption and pins it to a `(file, count)` pair. Read as
a paragraph it is accurate; read as one line it is a universal a strict gate could
attack. Not blocking, because the exception is stated and enforced.

---

## Every correction in this commit, checked

| Claim in the commit | Verdict | Evidence |
|---|---|---|
| F1: the grep finds five files; all five named; `utility.py` and `ai_readiness.py` are the two outside the fix | **true** | 5 files; utility.py:154 is `"raw_text": data.raw_text`; ai_readiness.py is the missed parser |
| F2: the walk sees `ast.Attribute` only; getattr/vars/`__dict__` invisible but BOM-safe via construction | **true** | predicate read; new paragraph says exactly this; `__init__` is the only construction site and no `__new__` bypass exists |
| O4: `_CLAIM` accepts both spellings; the corrected count is 26, split 13/13; nothing else matches spuriously | **true** | 5 synthetic forms match; 10 matches total, 9 live + 1 exempt, all genuine; 26 collected, 13 + 13 |
| O1: floor raised to 9; self-claim asserted | **true** | 9 live claims, floor 9; self-claim collected as `…-12`; N1 notes which assert fires |
| O2: exemption keyed on `(file, count)`, exact-set equality, plus no-pair-both-live assert | **true** | moving the marker onto the live (31) claim → 2 red |
| O3 numbers: five figures true at 1784070; three no longer exist | numbers **true** / sentence **false** | 3/2/1/1/7 reproduced at 1784070; only one of five is unwritable at HEAD → **B1** |
| O5: "(31 tests), 15 of them in three new classes" | **true** | 31 collected; classes 8 + 3 + 4 = 15 |
| Structural: 4.47 reduced; narrative moved to `docs/cycles/` | **true** | 128 → 123 lines; both narrative headings gone; new file present and non-canonical |
| Scope narrowing: "a published test count", not "a published integer"; TODO carries the gap | **true** | spec/LEARNINGS/docstring all narrowed; TODO header 23 = 23 items |
| LEARNINGS "seven parenthesised, an eighth after a dash" | **true** | at 1784070: 7 parenthesised + 1 dash = 8 |
| No production code change | **true** | `git show --name-only HEAD` has no `api/` path |

---

## What this gate did not cover

- **Integration-marked tests** were deselected by `pytest.ini`, as CI does.
- **M2 at HEAD** was confirmed writable (the branch exists) but not re-measured
  singly; the point it supports — that four of five mutations are writable — is
  already established by M1, M4 and M5.
- **§4.45's nine mutations** were not re-run. That section and its test file are
  unchanged in `833ca05`.
- **§4.43's 14-of-26 mutation** was not re-run; only the 26 count and the 13/13
  split were re-measured.
- **The "N cases" and "N red" integers** in the specification remain unchecked by
  any test, as the commit now states; TODO adjacent 23 carries that gap.
- **Frontend behaviour** was not reviewed: no JS/TS file changed, and 427/55 is
  the standing baseline.
- **WordPress/GUI rules** were checked only by changed-path inspection; nothing in
  either area changed.
