# QA Gate 33 — panel discovery states ("not recorded" is not "not found") (2026-12-03)

**Verdict: REJECTED — documentation only. The component, the test file and the
rendered behaviour are APPROVED; no remaining finding is a hole any oracle
leaves open and no finding is a code defect.**

The fix does what §4.51 says for every arrival shape on both cards, the new
tests are adversarial rather than confirmatory (they redden on the real pre-fix
component and on seven mutants of the new one), no detail was lost from the
`true` branch, and the neutral state introduces no new disagreement with the
PDF or the export. What is not true is three published statements about
artifacts: one count in §4.51 (which is the class of claim
`tests/test_spec_test_counts_are_real.py` exists to catch), one sentence in
LEARNINGS about the frontend coverage that existed before the fix, and one
status claim in the commit message.

Range: `origin/main..HEAD`, one commit, `13845b6..9db370f`. Working tree clean
at the start (`git status --porcelain` empty) and clean at the end apart from
this file. Every mutant and probe ran in a copy under
`/Users/davemini/.hermes/cache/scratch/tt-gate-frontend`. No stash, checkout,
restore, reset, clean or worktree was run; no tracked file was touched.

---

## Paste-ready verdict for Claude Code

```
VERDICT: REJECTED — documentation only; no code change and no new test needed.

Range: origin/main..HEAD, 1 commit, 13845b6..9db370f (HEAD 9db370f).
Code: APPROVED. frontend/src/components/CategoryPanel.jsx and the new
CategoryPanelDiscovery.test.jsx are correct for all four arrival shapes on both
cards, verified independently of the shipped assertions.
Suite: backend 6942 passed / 3 skipped / 2 deselected (245.88s, exit 0);
frontend 437 passed in 56 files; ESLint exit 0 on both changed JS files;
test_spec_test_counts_are_real.py 19 passed; test_todo_adjacent_count_is_real.py
14 passed.

Adversarial check reproduced: the shipped test file run against the PRE-FIX
component (git show origin/main:frontend/src/components/CategoryPanel.jsx)
reddens exactly the four null / key-absent cases and leaves the six others
green. Seven live mutants of the new component were each caught by the test
that names their defect (table below). Independent render probe: true prints
"Sitemap found" + URL + "12 URLs in sitemap" and "robots.txt found" + "1 rules"
+ the disclosure body; false prints the negative; null, absent, undefined and 0
all print "Not recorded for this audit"; the wrapper-absent shape renders no
card at all.

Three untrue sentences remain, all documentation:
 1. docs/functional-specification.md:5044-5047 — "the eleven other frontend
    test files this document cites carry no published counts for the same
    reason." The document cites 21 other frontend test files (20 of them exist;
    `PagePriority.test.jsx` is a stale name for `PagePriorityPanel.test.jsx`),
    14 of them inside section 4. Three publish case counts today:
    ScanFailureIsVisible.test.jsx "(6 cases)", DeadUiContracts.test.jsx
    "(5 cases; 3 red)" and "(2 further cases)", WholeListCounts.test.jsx
    "(8 cases)". Section 4.51 itself publishes "Two further cases" two
    sentences after claiming no count is published. Suggested replacement:
    "the other frontend test files this document cites publish no `(N tests)`
    figure — the count checker reads backend `tests/*.py` only — though three
    of them publish `(N cases)` figures nothing measures."
 2. LEARNINGS.md:333 — "the frontend had tests for the card, none for the
    third state." There were no frontend tests for either discovery card at
    origin/main: no test file contains "Sitemap found", "robots.txt found" or
    "No sitemap found", and no test renders CategoryPanel with category key
    `sitemap` or `crawlability`. The gap is larger than the entry says — the
    third state was not the only unmeasured one.
 3. Commit message 9db370f — "so docs/pending/ is empty again." docs/pending
    holds 15 files. If the intended claim is "this cycle's pending snippet is
    folded and gone", say that.

If these three are corrected, re-gate; nothing else is open. Do not take up the
next item until that choice is made.
```

---

## 1. Evidence (every row from a command run in this gate)

| # | Check | Command | Result |
|---|---|---|---|
| 1 | Range is one commit | `git log --oneline origin/main..HEAD` | `9db370f fix(panel): "not recorded" is not "not found" on the discovery cards` |
| 2 | Tree clean at start | `git status --porcelain` | empty |
| 3 | Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | `6942 passed, 3 skipped, 2 deselected, 22 warnings in 245.88s`, exit 0 |
| 4 | Frontend suite | `cd frontend && npx vitest run` | `Test Files 56 passed (56)` / `Tests 437 passed (437)` |
| 5 | Lint | `npx eslint CategoryPanel.jsx CategoryPanelDiscovery.test.jsx` | no output, exit 0 |
| 6 | Spec count checker | `pytest tests/test_spec_test_counts_are_real.py -q` | 19 passed |
| 7 | TODO adjacent count | `pytest tests/test_todo_adjacent_count_is_real.py -q` | 14 passed (header 45 → 44 matches the removed item) |
| 8 | New test alone (control) | `npx vitest run src/components/__tests__/CategoryPanelDiscovery.test.jsx` in the scratch copy | 10 passed |
| 9 | Shipped tests vs pre-fix component | copy `git show origin/main:frontend/src/components/CategoryPanel.jsx` over the scratch copy, run the new test file | **4 failed / 6 passed**; the four are sitemap-null, sitemap-key-absent, robots-null, robots-key-absent |
| 10 | Store tri-state contract | `sed -n '894,906p' api/services/sqlite_store.py` | `"found": bool(row[0]) if row[0] is not None else None`, both facts; wrapper left `None` on `SELECT` failure |
| 11 | Another `found` producer? | `grep -rn '"sitemap":' --include=*.py api/` | one summary builder only (`sqlite_store.py:951`); `api/models/job.py` keeps `bool \| None = None` |
| 12 | PDF for `None` | `sed -n '966,972p' api/services/report_generator.py` | `if _found is not None:` — no line for `None` |
| 13 | Independent render matrix | scratch probe `ZZGateProbe.test.jsx` (not shipped) | see §3 |
| 14 | Mutation harness | scratch `tt-gate-mutate.py`, 7 mutants, each asserted live | see §4 |
| 15 | Static scan of added lines | `git diff origin/main..HEAD \| grep '^+'` (319 lines) then grep for `eval(`, `new Function`, `shell=True`, `os.system`, `pickle.`, `password`, `secret`, `api_key`, `Bearer` | no matches |
| 16 | Whitespace | `git diff origin/main..HEAD --check` | clean |
| 17 | Frontend test-file citations | script over `docs/functional-specification.md` | 22 distinct names (incl. the new file), 21 others, 20 exist, 14 in section 4, 1 stale name |

---

## 2. Question 1 — does the component do what §4.51 says, for both cards?

Yes, for every shape the API can emit, and for several it cannot.

`DiscoveryState` has three arms in the order truthy → `=== false` → everything
else, so `null`, `undefined`, an absent key and `0` all land on the neutral
arm, and anything falsy that is not exactly `false` cannot produce a negative.
The API's contract is closed — `sqlite_store.get_summary` casts with `bool(...)`
or emits `None`, and it is the only summary builder — so the reachable domain
is exactly `{true, false, null}` plus the absent key at the wrapper level.

One input does still print a positive claim for an unmeasured fact: the string
`"false"` is truthy and renders "Sitemap found" (probe row in §3). It is not
reachable — the store coerces, and SQLite would have to hold the *text* `false`
in an INTEGER column and survive `bool('false')` first — so this is not a
defect, but it does bound the docstrings' claim: they say falsy non-`false`
values fail toward claiming nothing, which is exactly true, and they do not
claim anything about truthy junk. They are correct as written.

The wrapper-absent shape (the `SELECT` raised) renders no card at all, as the
Limits paragraph says; the probe confirms the panel falls through to its
ordinary "No issues found in this category." state.

Both cards are the same component instance, so P13's drift cannot recur without
splitting the component, which M7/M8 show would be caught.

## 3. Independent render matrix (probe output, verbatim structure)

```
SITEMAP found=true:   Sitemap ✓ Sitemap found URL: https://x.org/sitemap.xml 12 URLs in sitemap
ROBOTS  found=true:   robots.txt ✓ robots.txt found 1 rules User-agent: *
SITEMAP found=false:  Sitemap ✗ No sitemap found
ROBOTS  found=false:  robots.txt ! No robots.txt found
SITEMAP found=null:   Sitemap – Not recorded for this audit
ROBOTS  found=null:   robots.txt – Not recorded for this audit
SITEMAP found=absent: Sitemap – Not recorded for this audit
ROBOTS  found=absent: robots.txt – Not recorded for this audit
SITEMAP found=undefined: Sitemap – Not recorded for this audit
SITEMAP found=0:      Sitemap – Not recorded for this audit
SITEMAP found="false": Sitemap ✓ Sitemap found 0 URLs in sitemap
SITEMAP found=1:      Sitemap ✓ Sitemap found URL: https://x.org/sitemap.xml 5 URLs in sitemap
SITEMAP found=true (no url, no count): Sitemap ✓ Sitemap found  URLs in sitemap
SITEMAP wrapper absent: No issues found in this category.
```

The penultimate row is a pre-existing cosmetic shape (the count `<p>` is
unconditional inside the true arm, unchanged by this commit): `found: true`
with no `url_count` prints "Sitemap found  URLs in sitemap". The store always
emits `row[4] or 0`, so it is unreachable from the API; noted, not charged to
this batch.

## 4. Question 2 — are the tests adversarial? (mutations, all asserted live)

Each mutant was applied to a fresh copy of the fixed component; the harness
asserted the anchor matched exactly once before running, so a no-op could not
read as "caught".

| # | Mutation | Red tests |
|---|---|---|
| M1 | *(control)* run the new tests against the real pre-fix component | 4: sitemap null, sitemap key-absent, robots null, robots key-absent |
| M2 | neutral arm also renders `{missingText}` (prints both) | 4 (3 distinct names): sitemap null, robots null, sitemap absent, robots absent |
| M3 | `if (found === false && !missingText)` — false arm unreachable | 2: sitemap `found: false`, robots `found: false` |
| M4 | `if (found !== false)` — null lands on the found arm | 4 (3 distinct names): null ×2, absent ×2 |
| M5 | delete the sitemap URL + count children | 1: "found: true still shows the URL and the count" |
| M6 | cap the robots count at 10 (`Math.min(10, …)`) | 1: "found: true still shows the rules disclosure with the true count" |
| M7 | sitemap card hardcodes `found={true}` | 3: sitemap false, null, absent |
| M8 | robots card collapses `null` to `false` via `!== null` | 3: robots false, null, absent |

Every row reddens the test that names its defect, the red sets are disjoint
where the mutations are, and M2 is the specific component the docstring claims
would pass a weaker assertion — it does not. The tests are adversarial, not
confirmatory.

The two "4 failed / 3 distinct names" rows are not a counting error: the test
name "the key absent is the same as null, not a negative" is used once in each
`describe`, so four failing tests carry three distinct names.

## 5. Question 3 — are the claims true?

| Claim | Verdict |
|---|---|
| §4.51 table (three arms, indicator colours, texts) | true — matches the component and the probe |
| "four arrival shapes — `true`, `false`, `null`, and the key absent" | true — 5 cases per card, 10 total |
| "the `null` and key-absent cases … fail on the pre-fix component" | true — M1, 4 red |
| "each asserts that the negative text is **absent**" | true for the null cases (both negative and positive asserted absent); the key-absent cases assert the negative absent plus the neutral text present |
| "Two further cases pin that the fix costs none of the `true` branch's detail" | true — M5 and M6 are each caught by those two cases |
| "the count section 4.49 stopped capping" | true — §4.49 is the robots-cap section; `crawl.py:2557-2580` no longer slices |
| "`CategoryPanel.jsx` held exactly two two-way ternaries on a tri-state summary field … the scan … found none" | **true** — the file reads no `summary.` field other than `sitemap` and `robots_txt`; the pre-fix file's only two summary ternaries were those two; the remaining ternary at :659 is a pluralisation on `sources.length` |
| "the store leaves the whole wrapper `None` … the card is suppressed by its guard" | true — both wrappers stay `None` on the caught `SELECT`/JSON error |
| "The Excel export still carries no discovery lines … the separate P25 question recorded in `TODO.md`" | true — `excel_generator.py` has no discovery lines; `TODO.md:525` carries it |
| "the eleven other frontend test files … carry no published counts" | **false** — see finding F1 |
| LEARNINGS "the frontend had tests for the card, none for the third state" | **false** — see F2 |
| LEARNINGS "§4.50's own change note … quoted 'No robots.txt found' as the contradicting surface" | true — `docs/functional-specification.md:4757` |
| PLAN-V4.0 row (the lesson, §4.51 reference, "no new issue code") | true — no registry change, no new code, row present in the tally |
| §4.51 "§4.50 removed a false negative from the PDF and left the same one on the panel … gate 30 N3, gate 32 restated it, TODO adjacent 44" | true — gate 30 N3 named it; gate 32 §3 question 4 restated it; the TODO item removed is the one the count moved for |

## 6. Question 4 — did the fix cost the true branch's detail?

No. The sitemap true arm still renders the URL (as a link on `target="_blank"
rel="noopener noreferrer"`) and the count line; the robots true arm still
renders the `<details>` disclosure with `{rules.length} rules` and the joined
directives in the `<pre>`, with no cap. Both were verified by rendering
(probe, "12 URLs in sitemap", "1 rules", "40 rules" under M6) and by mutation
M5/M6. The only structural change to the true arm is that its children are now
passed as `children` instead of inlined, which renders identically.

## 7. Question 5 — anything that makes the dashboard disagree with a real site?

Nothing new, and one pre-existing disagreement is now corrected.

The neutral state is strictly more accurate than what it replaced. Two real
paths that previously produced a false negative now produce the neutral state:

* `/scan-page` writes `robots_txt_found` but never `sitemap_found`
  (`api/routers/crawl.py:2707-2728`), so a single-page audit's sitemap fact is
  `NULL`. The card used to assert "No sitemap found" for a scan that never
  looked for one; it now says "Not recorded for this audit".
* `scan_page`'s robots check catches its own exception and sets
  `robots_found = None` (`crawl.py:2581`), which used to render "No robots.txt
  found"; it now renders the neutral state.

Cross-surface state after the fix:

| `found` | PDF (§4.50) | Excel | Panel (§4.51) |
|---|---|---|---|
| `true` | "robots.txt: found" | (none) | "robots.txt found" + rules |
| `false` | "robots.txt: not found" | (none) | "No robots.txt found" |
| `null` | no line | (none) | "Not recorded for this audit" |

The panel and the PDF differ in *form* for `null` and agree in *claim* — the
panel asserts that nothing was recorded, the PDF asserts nothing — which is the
argument §4.51 makes and the only option that neither claims a negative nor
renders a labelled heading with no body. I found no third surface reading these
fields: `grep` over `frontend/src` for `sitemap`/`robots_txt` outside tests
returns only `CategoryPanel.jsx`, and `report_generator.py` is the only PDF
consumer.

## 8. Findings

**F1 — false count in the canonical spec (real, must fix).**
`docs/functional-specification.md:5044-5047`. The document cites 21 other
frontend test files (20 existing on disk), 14 of them inside section 4; the
sentence says eleven. Three of them publish `(N cases)` figures
(`ScanFailureIsVisible.test.jsx` 6, `DeadUiContracts.test.jsx` 5 + 2,
`WholeListCounts.test.jsx` 8), and §4.51 publishes "Two further cases" two
sentences later, so "no published counts" is true only under the narrow
`(N tests)` spelling that the count checker itself defines. This is a P6 status
claim about an artifact sitting in the file whose count checker exists because
four earlier gates found exactly this. Classified as a **documentation defect**,
not a code defect: no behaviour depends on it, but the claim is checkable, is
wrong, and is the kind of number this repo has rejected three times before
(gate 31).

**F2 — false claim about prior coverage in LEARNINGS (wording, should fix).**
`LEARNINGS.md:333`: "the frontend had tests for the card, none for the third
state." At `origin/main` no frontend test contained the card's strings and none
rendered `CategoryPanel` with category key `sitemap` or `crawlability`;
`mockSummary` (which populates both wrappers) is used only by
`Results.test.jsx`, which does not mount `CategoryPanel`. The cards had no
tests at all. As written the entry understates the gap it is describing — the
lesson is stronger than it claims, but the sentence is false.

**F3 — false status claim in the commit message (wording, cosmetic).**
9db370f: "so docs/pending/ is empty again." `docs/pending/` holds 15 files.
Presumably "this cycle's pending snippet is gone" was meant; as written it is
checkably false. Commit messages are not part of the shipped artifact, so this
is the least consequential of the three.

**F4 — dangling spec pointer (non-blocking, precedent: gate 30 N4).**
`CategoryPanel.jsx:37` and the test docstring cite
`docs/pending/2026-12-03_panel-discovery-not-recorded.md`, which was never
committed and has been deleted. Gate 30 N4 settled the identical pattern
(snippet folded and deleted before the commit) as not worth a round. Recorded,
not charged.

**F5 — `found: true` with a missing `url_count` prints "… URLs in sitemap"
(non-blocking, pre-existing).** The count `<p>` is unconditional inside the
true arm and this commit did not change that; the store always emits a number,
so it is unreachable from the API. Recorded for the next touch.

**F6 — P5 is cited for a meaning its index row does not give it (non-blocking,
pre-existing).** LEARNINGS' pattern index defines P5 as "an outbound call
without SSRF guard, timeout, or bounded retry"; the new entry (and entries at
lines 358, 366, 441, 520) use it for "a rule fixed at one site and not its
sibling". The drift predates this batch and the usage is now the majority one;
fixing it is a vocabulary decision, not a defect in this fix.

## 9. Workflow compliance

| Rule | State |
|---|---|
| Micro-spec first, then approval | The snippet was never committed, so it cannot be diffed against the code; §4.51 is the folded record and it does describe the change actually made. The user's explicit instruction is the approval CLAUDE.md's GUI rule requires. |
| Folded into `functional-specification.md` at completion | yes, §4.51 at 4984 |
| Pending file deleted | yes — no `2026-12-03_*` file under `docs/pending/` |
| `thresholds.md` | unchanged; no numeric bound added |
| Issue codes / registry / `issueHelp.js` | unchanged; parity tests green in the full suite |
| Tests for new behaviour, adversarial | yes — 10 cases, mutation-verified |
| `LEARNINGS.md` fix-log entry | present (one false sentence, F2) |
| `PLAN-V4.0.md` worked-examples row | present |
| `TODO.md` adjacent count | 45 → 44, removed item matches, count test green |
| Push after item | **not done** — `main` is 1 ahead of `origin/main`; this is the user's step after the gate resolves |
| GUI change behind explicit instruction | yes, given 2026-12-03 as recorded |

## 10. State

Code: approved. Tests: approved. Behaviour: approved, and it removes a
pre-existing false negative for two real null-producing paths.

Blocking item: F1 only (one false count in the canonical spec). F2 and F3 are
wording corrections to be made at the same touch. F4–F6 are recorded and need
no action in this batch.

If F1–F3 are corrected, re-gate; nothing else is open.
