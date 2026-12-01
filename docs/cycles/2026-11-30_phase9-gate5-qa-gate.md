# Phase 9 Gate 5 — QA gate, `origin/main..HEAD` (10 commits)

**Range:** `f74795a fead42c 49b3d84 bf086e6 4b9089c e236ec4 7853dab 1a81849 1784070 3edbbcf`
**HEAD:** `3edbbcfd310fe755473768d799540444efa61956`
**Reviewer:** external QA gate (read-only `git`; scratch copies outside the repo; no tracked file modified)
**Verdict:** **REJECTED** — code APPROVED, two claim defects in the new commit.

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED
Range: origin/main..HEAD (10 commits, f74795a..3edbbcf)
Suite:   6591 passed, 3 skipped, 2 deselected — ./venv/bin/python, EXIT 0 (346.97s)
Frontend: 427 passed / 55 files — EXIT 0
Static scan: 0 findings (no JS/TS changed, so no eslint run)
Mutation script: 8 / 2 / 18 / 11 expected and measured; restored byte-identical; EXIT 0

The live defect (gate 4 F1) is fixed and independently verified. Clean and
BOM'd robots.txt now produce the same AI-readiness codes; RobotsData.__init__
is the only construction point in api/; both consumer strips are gone; the
AI-readiness equivalence test's anti-vacuity assertion fires before the
comparison. All eight gate-4 findings (F1-F8) are addressed and the figures
they introduced re-measure correctly.

Blocking findings (claims only; no code change required):
F1. LEARNINGS.md:332 says `grep -rn "\.raw_text" api/` finds "four files, one
    of them not in the fix". The command finds FIVE files:
      api/crawler/engine.py, api/crawler/robots.py, api/routers/crawl.py,
      api/routers/utility.py, api/services/ai_readiness.py
    Two of them were not touched by the fix: utility.py only serialises the
    field, and ai_readiness.py was the missed parser. The same commit's
    functional-spec 4.47:4225 lists five consumers. This is the first
    violation of the rule 4.47 introduces: "a published integer is either
    measured by a test or it is not published." Correct the sentence to five
    files and name ai_readiness.py as the one the fix had missed.

F2. functional-spec 4.47:4209: "so a fifth consumer cannot appear without a
    red test naming it." False. test_the_consumer_list_is_complete walks for
    `ast.Attribute`, so a consumer reading the field as
      getattr(data, "raw_text")
      vars(data)["raw_text"]
      data.__dict__["raw_text"]
    appears silently. Demonstrated against the walk's own predicate (attribute
    read seen=True; the three forms seen=False). The invariant still makes such
    a consumer BOM-safe, so this is not a live defect — the claim is what is
    wrong. Either narrow it to "a fifth consumer that reads the attribute
    directly" or extend the walk to constant-string getattr/vars/__dict__ reads.

Also fix (same class, not independently load-bearing):
O1. tests/test_spec_test_counts_are_real.py: the anti-vacuity floor is
    `len(claims) >= 6` while the document currently has 8 live claims. Remove
    or reformat the self-claim (`test_spec_test_counts_are_real.py` (11 tests))
    and the file collects 10, every remaining assertion passes, and the fixed
    point that was supposed to protect the family disappears. Pin the claim
    count (== 8) or assert the self-claim is present.
O2. The "at that revision" exemption cannot move to a new file (the subset
    check blocks that), but it can swallow any live claim in
    test_robots_bom_and_groups.py; the only other guard is that the phrase
    exists somewhere in the document. That file legitimately changes count, so
    the hole is small — but it is a hole.
O3. functional-spec 4.46 still presents `text = text.lstrip("\ufeff")`
    (line 4078) and its five mutation counts (3/2/1/1/7, line 4119) in the
    present tense. The counts are CORRECT at 1784070 (re-measured in a scratch
    archive this gate), but the code is `removeprefix` now and the rescan strip
    no longer exists, so one of the five mutations is no longer expressible.
    Mark the paragraph "at that revision" or point it at 4.47.
O4. 4.43:3654 "16 tests over all three exits" against 26 collected in the same
    file (the same section says 26 at 3689). 16 is the non-guard subset, but
    only 13 of those exercise an exit; the sentence reads as a file count.
O5. 4.47:4199 "three new classes (31 tests)": the three new classes collect 15;
    the file collects 31. Say which number is the file.

Do not implement the next pending spec. Correct F1/F2 and O1, decide O3-O5,
then re-run this gate. Do not rework the code: it is correct as it stands.
```

---

## Evidence

Every row below is a command run in this gate, on the committed tree.

| Check | Command | Result |
|---|---|---|
| Range | `git log --oneline origin/main..HEAD` | 10 commits, `f74795a` .. `3edbbcf` |
| Working tree | `git status --porcelain` before and after | empty before; only this gate file after |
| Full suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | `6591 passed, 3 skipped, 2 deselected, 22 warnings in 346.97s`; exit 0 |
| Frontend | `cd frontend && npx vitest run` | `Test Files 55 passed (55)`, `Tests 427 passed (427)`; exit 0 |
| Lint | `git diff --name-only f74795a..HEAD -- '*.js' '*.jsx' '*.ts' '*.tsx'` | 0 files — nothing to lint |
| Static scan | added `*.py` lines vs secrets / `os.system` / `shell=True` / `eval` / `exec` / `pickle` / SQL f-strings | 0 findings; only `subprocess` in test tooling, no shell |
| Mutation script | `./venv/bin/python tests/tools/mutate_robots_bom.py` | `8`, `2`, `18`, `11` failed — all match 4.47; `restored byte-identical`; exit 0 |
| Restore proof | `sha256` before / after + `cmp` | `785bac44…51ee` identical; `git status` empty |
| Seam figures | `./venv/bin/python tests/tools/measure_seams.py` | A: 14 / 8 / 4 / 10; B: 26 / 10 / 23 / 3 |
| `run_crawl` lengths | AST over `git show <rev>:api/crawler/engine.py` | 1715 (`0136348^`), 1535 (`a2a5065`), 1548 (`f74795a`), 1538 (`49b3d84`), 1544 (`4b9089c`), 1544 (`3edbbcf`) |
| Seam B spans | AST on current `engine.py` | `run_crawl` 898–2441; `_in_scope` 991–992; `_finish` 1079–1131 (straddles 1127 by 4) |
| Sensitivity table | `measure()` at ends 1073/1074/1115/1116/1127 | 24 (`images_measured`), 25 (both), 28 (both), 27 (`images_measurable`), 26 (neither) — matches 4.44 exactly |
| `CrawlResult` | `dataclasses.fields` + `_DISCLOSURE` in the test | 23 fields, 16 disclosure |
| 4.43 collected | `pytest --collect-only -q tests/test_crawl_result_discloses_what_it_measured.py` | 26 tests; guard class 10, exit/disclosure 16 |
| Test-count claims | `pytest --collect-only -q` per named file | `test_spec_test_counts_are_real.py` 11; `test_issue_evidence.py` 61; `test_web_vitals.py` 43; `test_wp_audit.py` 43; `test_robots_bom_and_groups.py` 31; `test_robots_rules_are_rules.py` 11; `test_offsite.py` 21; `test_blueprints.py` 27 |
| 4.46 historical count | `git show 1784070:tests/test_robots_bom_and_groups.py` | 15 test functions — matches "(15 tests) at that revision" |
| 4.46 mutation counts | scratch archive of `1784070`, five mutations, one file | remove `_parse_robots` strip 3; comment-as-separator 2; remove rescan strip 1; `replace` 1; `lstrip("\ufeffU")` 7 — all match 4.46 |
| 4.46 illustration | `_parse_robots` on the two fenced examples | no-blank `10.0`; blank `None` — matches the corrected text |
| BOM constructor | `RobotsData(... raw_text=BOM + ...)` | `User-agent: *\n`; interior and second leading `U+FEFF` kept; `None` stays `None` |
| BOM fetch end to end | `fetch_robots` with a mocked BOM'd body | `raw_text` BOM-free; `is_allowed` blocks `/wp-admin/` |
| AI-readiness equivalence | clean vs BOM'd, blanket and GPTBot | clean and BOM'd both `{AI_BOT_BLANKET_DISALLOW}`; both `{AI_BOT_TABLE_STALE, AI_BOT_TRAINING_DISALLOWED}`; anti-vacuity `assert expected in clean` precedes the comparison |
| AI `TABLE_STALE` date | `validate_table_freshness()` | stale today, so it appears in BOTH sets; cannot mask a clean/BOM difference |
| Construction points | `grep -rn "RobotsData(" api/` and `.raw_text =` | only `fetch_robots` (4 returns) and tests; no subclass, no post-construction write in `api/` |
| Consumer files | `grep -rln "\.raw_text" api/` | 5 files: engine, robots, crawl, utility, ai_readiness |
| Consumer walk evasion | synthetic sources through the test's own predicate | attribute `True`; `getattr`, `vars()`, `__dict__`, `setattr` `False` |
| Three-parser divergence | fixture `GPTBot / /a / blank / /b / Crawl-delay: 7` | `RobotFileParser` blocks `/b`; walker sees `["/a","/b"]`; manual pass `delay=None` — matches 4.47 |
| TODO count | header + `_items` | header 22, test green |
| Issue-code parity | `registry.py` untouched in range; suite green | n/a — no catalogue change |
| WP/GUI rules | `git diff --name-only` | no WP router, no frontend, no GUI change |

---

## Findings

### F1 — blocking claim: the new commit publishes a count its own grep contradicts

`LEARNINGS.md:332` (added by `3edbbcf`) says:

> `grep -rn "\.raw_text" api/` — four files, one of them not in the fix.

The command returns five files. Measured this gate:

```
api/crawler/engine.py
api/crawler/robots.py
api/routers/crawl.py
api/routers/utility.py
api/services/ai_readiness.py
```

The same commit's functional-spec 4.47:4225 lists all five as "Recorded
consumers at this revision", so the document contradicts itself. The sentence
also undercounts "not in the fix": `utility.py` was untouched (it only
serialises the field) and `ai_readiness.py` was the missed parser. The
defensible sentence is: five files; `ai_readiness.py` was the missed reader;
`utility.py` only serialises.

This is a fresh P6 violation — a status claim about an artifact — in the commit
that introduces the rule "a published integer is either measured by a test or
it is not published." It is exactly the class the range has been corrected for
three times.

### F2 — blocking claim: the consumer guard is not complete, and 4.47 says it is

`docs/functional-specification.md:4205-4210` says the AST walk exists

> so a fifth consumer cannot appear without a red test naming it.

It cannot see a consumer that reads the field through a call or a dict:

| Form | Seen by `test_the_consumer_list_is_complete` |
|---|---|
| `data.raw_text` | **yes** |
| `getattr(data, "raw_text")` | no |
| `vars(data)["raw_text"]` | no |
| `data.__dict__["raw_text"]` | no |
| `setattr(data, "raw_text", "...")` | no |

Demonstrated by running the test's own predicate (`isinstance(node,
ast.Attribute) and node.attr == "raw_text"`) over synthetic modules. The
invariant in `RobotsData.__init__` still protects those consumers, so the code
is safe; the sentence is not. Narrow the claim, or extend the walk to
constant-string `getattr`/`vars`/`__dict__` access.

---

## Non-blocking observations

**O1 — the count-parity test's anti-vacuity floor is weaker than it needs to be.**
`test_the_claims_parse` requires `len(claims) >= 6`; the document has 8 live
claims and the test file's own count (11 = 3 + 8) is one of them. While that
self-claim is matched, the fixed point is real: adding or removing any claim
changes the file's collected count and forces a re-measure. If the self-claim
is removed or reformatted out of `_CLAIM`, the file collects 10, there is no
claim about the file, and the remaining 7 claims all pass. Two further claims
can then fall out before the `>= 6` floor fires. Pin `== 8` (or assert the
self-claim is present). The fixed point is genuine; its guard is one integer
too loose.

**O2 — the historical exemption is narrow across files, wide within one.**
`exempt <= {"test_robots_bom_and_groups.py"}` stops the marker moving to a new
file. But any live claim naming that file can be marked "at that revision" and
skipped, and the only other check is that the phrase exists somewhere in the
document. That file's count legitimately moves, so the hole is small; it is
still a hole. A count that changes every commit should perhaps not be published
as a live count at all.

**O3 — 4.46's mutation figures are correct but presented as current.**
Re-measured in a scratch `git archive` of `1784070`: 3 / 2 / 1 / 1 / 7, exactly
as 4.46:4119 says. But 4.46 is written in the present tense, and at HEAD the
code is `removeprefix`, the rescan strip no longer exists (so "removing the
strip from the rescan path" is not expressible), and 4.47 records different
mutations with different counts. The figures are historical facts; mark them
"at that revision" or point them at 4.47. `text = text.lstrip("\ufeff")` at
4.46:4078 has the same problem: it is a code excerpt that no longer matches the
code. 4.47 does say "both strips changed primitive", so the document read in
order is not misleading; a reader entering at 4.46 is.

**O4 — 4.43's "16 tests" is a subset, not the file count.**
Line 3654: "`tests/test_crawl_result_discloses_what_it_measured.py` — 16 tests
over all three exits." The file collects 26 (line 3689 says so). The 16 is the
six non-guard classes; of those, 13 exercise an exit and 3 classify/reflect.
The sentence is defensible as a partition but reads as a file count. Say "16
exit/disclosure tests (26 in the file; 10 are the construction-site guard)."

**O5 — 4.47's "three new classes (31 tests)" conflates two numbers.**
The three new classes collect 15; the file collects 31. The count-parity test
reads the parenthetical as the file count and passes. Reword.

**O6 — the new invariant is genuinely centralised.**
`grep -rn "RobotsData(" api/` finds only the four `fetch_robots` returns;
`grep -rn "\.raw_text\s*="` finds only `RobotsData.__init__` in `api/` (the
other hit is an old worktree under `.claude/`, not the package). No subclass,
no post-construction write, no bypass. Deleting the two consumer strips is
therefore correct: they could not fire. The invariant covers readers that the
AST walk cannot see, which is the stronger argument.

**O7 — `removeprefix` and the double-BOM test.**
`test_a_second_leading_u_feff_is_kept_as_content` pins a double-BOM file to
`delay=None` and no blocked paths. The Unicode argument is coherent: a BOM is
only the first character, so the second is a ZWNBSP. The operational
consequence is that a double-BOM robots.txt is ignored — the permissive
direction — but that is the same outcome as any malformed file whose first
field does not parse. Defensible, and now pinned. Note it is a judgement, not
a fact: `lstrip` would have parsed it, and the test's phrase "reporting it as
parsed would be the wrong answer" is a choice of strictness, not a theorem.

**O8 — the mutation script edits a tracked file in place.**
`tests/tools/mutate_robots_bom.py` restores in a `finally` block, which covers
exceptions but not SIGKILL or power loss; the tree would be left with a mutated
`api/crawler/robots.py`. It ran correctly here (hash identical, exit 0), and
the docstring warns. Given this repo's history with a stash that destroyed
uncommitted work, a copy-to-scratch design would remove the hazard entirely.

**O9 — `test_no_consumer_re_implements_the_strip` is same-line only.**
It catches a consumer that mentions `raw_text` and `ufeff` on one line
(`text = robots_data.raw_text.lstrip("\ufeff")`). A two-line version
(`text = robots_data.raw_text` then `text = text.lstrip("\ufeff")`) passes.
The spec says "on the same line", so the claim is honest; the guard is narrow.

---

## Was F1 of gate 4 actually fixed?

Yes, and at the right level. Independent measurements this gate:

- `check_ai_bot_access` on `User-agent: * / Disallow: /`:
  clean `{AI_BOT_BLANKET_DISALLOW}`, BOM'd `{AI_BOT_BLANKET_DISALLOW}`.
- `check_ai_bot_access` on `User-agent: GPTBot / Disallow: /`:
  clean `{AI_BOT_TABLE_STALE, AI_BOT_TRAINING_DISALLOWED}`, BOM'd the same.
- `RobotsData.__init__` strips exactly one leading BOM; an interior `U+FEFF`
  and a second leading one are kept; `None` stays `None`.
- `fetch_robots` with a mocked BOM'd body returns BOM-free `raw_text` and the
  parser blocks what the file disallows.
- The AI-readiness parametrized test asserts the clean fixture produces the
  expected code before comparing it with the BOM'd set, so "the two agree" is
  not satisfied by two equally wrong sets.
- `AI_BOT_TABLE_STALE` is date-dependent (`LAST_REVIEWED` vs now), but it is
  appended to both the clean and BOM'd sets when the roster is stale and to
  neither when it is fresh (the blanket-disallow path returns before the
  roster check). It cannot make the equality pass for the wrong reason.

The `_parse_robots` strip also changed to `removeprefix`, and the mutation
script shows why the primitive matters: `lstrip("\ufeff")` leaves 2 tests
distinguishing a run from one, `lstrip("\ufeffU")` leaves 18, `strip()` 11,
and removing the `__init__` invariant while leaving the parser strip in place
(the state 4.46 shipped) now fails 8.

---

## Does the pattern mean this should ship, be cut down, or something else?

The **code** has converged. The live defect is fixed at the type boundary, the
invariant is the only construction point, the consumer strips are gone, the
mutation counts reproduce exactly, and the full backend and frontend suites are
green. Further code loops on this item would buy nothing and risk churn.

The **prose** has not converged, and the reason is structural rather than
carelessness. The functional specification is being used as a narrative
changelog: each fix explains itself, the explanation publishes new integers and
universals, and the parity tests only cover the integer shapes someone thought
to pin. Four of the five gates on this range have now rejected on claims, and
the new commit adds two more (`four files`; `a fifth consumer cannot appear`)
while introducing the rule that published integers must be measured. The
marginal value of a fifth full fix loop is close to zero: the next gate will
find the next unmeasured sentence, because the document invites them.

So: **cut the range down, not the code.** Land the code and tests as they
stand. Reduce 4.47 to the three things a test measures — the defect, the
invariant, the mutation table — and move the narrative ("why the enumeration
failed twice", the grep story) to `docs/cycles/`, which is not canonical and is
not gated as specification. Correct F1 and F2 and O1. Then stop adding prose
sections to the functional specification for this item. If narrative must stay
in the canonical spec, the rule needs to be mechanical: every integer is either
in a test or inside a fenced "historical, at that revision" block, and every
universal ("cannot", "all", "every") is either tested or deleted. Otherwise
gate 6 will find the next one, and the cap the repo already exceeded will mean
even less.

---

## What this gate did not cover

- **Integration-marked tests** were deselected by `pytest.ini`, as CI does; no
  live LLM/network integration path was exercised.
- **4.43's 14-of-26 / 11 failure mutation** was not re-run here. The test file
  is unchanged in `3edbbcf` and gate 4 measured the set difference; this gate
  re-counted the file (26 collected) and the field split (23 / 16), not the
  mutation.
- **4.45's nine mutations** were not re-run individually. The test file is
  unchanged in `3edbbcf` (11 collected), and gates 3 and 4 recorded the six
  original and three added mutations; this gate re-counted the file, not the
  mutations.
- **4.46's five mutations were re-run at `1784070`, not at HEAD.** At HEAD one
  of them ("remove the rescan strip") is no longer expressible because the
  strip is deleted; the other four could be re-measured against the 31-test
  file but would not test the historical claim. That is why O3 asks for a
  historical marker, not a code change.
- **Every "N cases" claim** in the functional specification (e.g. "18 cases",
  "49 cases", "33 cases") was not checked. The new parity test deliberately
  covers only the `(N tests)` form; 4.47's generalised sentence ("a published
  integer is either measured by a test or it is not published") is broader
  than the test. If that sentence is meant literally, the "cases" family is a
  known gap and should be narrowed or covered.
- **Frontend behaviour** was not reviewed in detail: no JS/TS file changed in
  the range, and the frontend suite is the existing 427/55 baseline.
- **WordPress/GUI rules** were checked only by changed-path inspection; no WP
  or GUI file appears in the range.
