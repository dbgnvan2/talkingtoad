# Phase 9 Gate 4 — QA gate, `origin/main..HEAD` (9 commits)

**Range:** `f74795a fead42c 49b3d84 bf086e6 4b9089c e236ec4 7853dab 1a81849 1784070`
**HEAD:** `1784070e0dfe8d684f8187c3bbe8a64f25711abd`
**Reviewer:** external QA gate (read-only on tracked files; scratch copies outside the repo)
**Verdict:** **REJECTED**

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED
Range: origin/main..HEAD (9 commits, f74795a..1784070)
Suite:   6557 passed, 3 skipped, 2 deselected — ./venv/bin/python, EXIT 0
Frontend: 427 passed / 55 files — EXIT 0
Static scan: 0 findings (no JS/TS changed, so no eslint run)

Blocking findings (3):
F1. api/services/ai_readiness.py:104-151 reads robots_data.raw_text without
    stripping a leading BOM. _parse_robots strips only its local copy and
    fetch_robots stores the unstripped response.text (robots.py:102,118), so
    check_ai_bot_access (engine.py:746, crawl.py:2554) reports
    AI_BOT_NO_AI_DIRECTIVES where a clean file reports
    AI_BOT_BLANKET_DISALLOW / AI_BOT_TRAINING_DISALLOWED. Verified through
    _preflight end to end. The claim that this was the "third and last site"
    (robots.py:144-145) and "all three places this rule is applied"
    (functional-spec 4.46:4013-4015) is false: a fourth consumer is still
    disarmed. Fix at the raw_text boundary (fetch_robots) or in both
    extractors; add a BOM test; correct both sentences.
F2. tests/test_seam_figures_match_the_spec.py:20 says "every published integer
    is compared". It is not: _ROW consumes the Region column with [^|]* and
    captures only the four count columns. Replacing 631–831 with 600–999 and
    959–1127 with 900–1200 in a clone leaves the test at 5 passed. The spec's
    "asserts that the table below still equals the script's output"
    (4.44:3769-3771) is therefore also false for the Region column — the very
    pairing a previous gate found wrong. Compare the region against SEAMS, or
    narrow both claims.
F3. functional-spec 4.44:3807-3809: images_measured/images_measurable are
    bound at engine.py:1073-1074, INSIDE the published 959–1127 cut, and
    their only reads are at 1116-1117, also inside it; they are not crossing
    at this cut. "Bound below this cut" and "counted only when the region is
    drawn to include the image-budget initialisation" both misdescribe the
    measurement. They cross (and give 12) only for a cut ending 1080–1115.
    Rewrite, or move the cut and re-publish every column.

Also fix (same class, not independently load-bearing):
F4. functional-spec 4.46 example (3984-3989) includes a blank line, so after
    the fix it still parses delay=None. The deliberate blank-line reset is
    what drops it. Use the no-blank shape the test docstring uses, or say the
    blank line is the remaining cause.
F5. tests/test_robots_bom_and_groups.py:127-136: "a fixture whose first
    character after the BOM is one that appears in no sensible strip set" —
    the first character is "U", the exact character the sentence says
    lstrip("\ufeffU") would eat. The test catches M5 (prose only), but the
    sentence and the test name both overclaim.
F6. tests/test_todo_adjacent_count_is_real.py:18-21: "any Markdown bullet
    marker" / "a new item in any shape is either counted or reported".
    _MARKER is (?:[-*+]|\d+\.); a "1) [ ] item" is neither counted nor
    reported (both scanners return empty). Add \d+[.)] or narrow the claim.
F7. functional-spec 4.44:3790 ("both sit above it ... straddles the cut") is
    self-contradictory; 4.44:3864 ("cost curve ... rises monotonically") is an
    undefined, unmeasured claim.
F8. functional-spec 4.43:3689-3691: "the three newly-caught ones are the
    early-abort path" is the NET difference (14-11), not the set. Four
    early-abort tests are newly caught, and the single-site variant
    additionally fails
    TestEveryConstructionSiteIsGuarded::test_every_site_routes_through_the_completeness_guard,
    which the two-site variant passes. Say "four, offset by the guard test".

The declared deviation (robots micro-spec implemented before re-gating) is
accepted: the user approved the spec and the defect was real; it is not a
reject reason on its own.
Do not implement the next pending spec. Fix, add tests, re-run this gate.
```

---

## Evidence

Every row below is a command run in this gate.

| Check | Command | Result |
|---|---|---|
| Range | `git log --oneline origin/main..HEAD` | 9 commits, as named above |
| Working tree | `git status --porcelain` (before and after) | empty for tracked files; only this new gate file is added |
| Full suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | `6557 passed, 3 skipped, 2 deselected, 22 warnings in 330.06s`; `EXIT:0` |
| Frontend | `cd frontend && npx vitest run` | `Test Files 55 passed`, `Tests 427 passed`, `EXIT:0` |
| Lint | `git diff --name-only origin/main..HEAD -- '*.js' '*.jsx' '*.ts' '*.tsx'` | empty — nothing to lint |
| Static scan | added py lines vs secrets / `os.system` / `shell=True` / `eval` / `exec` / `pickle` / SQL f-string | 0 findings |
| Seam figures | `./venv/bin/python tests/tools/measure_seams.py` | A: 14 crossing / 8 `_finish` / 4 written / 10 safe; B: 26 / 10 / 23 / 3 |
| Seam A source | `git show 0136348^:api/crawler/engine.py` region 631–831 | is the preflight block (line 631 first `robots_data` line; 831 ends before queue setup) |
| `run_crawl` lengths | AST over `git show <rev>:api/crawler/engine.py` | 1715 (`0136348^`), 1535 (`a2a5065`), 1548 (`f74795a`), 1538 (`49b3d84`), 1544 (`4b9089c`) |
| `_finish` span | AST | 1079–1131; straddles cut 1127 by 4 |
| `CrawlResult` | dataclasses + test constant | 23 fields, `_DISCLOSURE` 16, payload 7 |
| `Preflight` | dataclasses | 10 fields (8 seam-A handover-safe + `crawl_delay_s` + `issues`) |
| 4.43 mutation | scratch copy: add 24th field + classify | `14 failed, 12 passed` (26 collected) |
| 4.43 single-site variant | scratch: same + `_nothing_measured` bypasses `_complete` | `11 failed, 15 passed`; set diff vs 14: **+4** early-abort (`TestACrawlThatNeverStartedSaysSo` × 3 and `test_the_early_abort_path_returns_without_crawling`), **−1** `test_every_site_routes_through_the_completeness_guard` |
| 4.43 historical count | `git show 49b3d84:...` | 21 test functions (no params) — matches "21" |
| 4.45 new mutations | scratch: dedupe / colon-filter / `[:300]` | `5 failed`, `5 failed`, `3 failed` respectively |
| BOM strip M4 | scratch: `lstrip` → `replace` | `1 failed, 14 passed` |
| BOM behaviour | `RobotFileParser` on clean vs BOM'd | clean blocks `/wp-admin/`; BOM'd `can_fetch` True for `/wp-admin/` and `/private/x` |
| `_parse_robots` | clean / BOM / spec example | 2.0 / 2.0 / **None** (the 4.46 fenced example) |
| BOM does not survive httpx? | `httpx.Response(200, content=UTF-8-BOM, ...)` | `response.text` starts with `\ufeff` with and without `charset=utf-8` |
| AI-readiness defect | `_extract_all_agents` / `_extract_disallowed_paths` / `check_ai_bot_access` | clean `agents={'*'}`, `AI_BOT_BLANKET_DISALLOW`; BOM'd `agents=set()`, `AI_BOT_NO_AI_DIRECTIVES`; GPTBot clean `AI_BOT_TRAINING_DISALLOWED`, BOM'd `AI_BOT_NO_AI_DIRECTIVES` |
| AI-readiness end to end | `_preflight` with mocked robots (200) and everything else 404 | clean `['AI_BOT_BLANKET_DISALLOW']`; BOM'd `['AI_BOT_NO_AI_DIRECTIVES', 'AI_BOT_TABLE_STALE']` |
| Seam table region check | clone, change Region to 600–999 / 900–1200, run seam test | `5 passed` — the region integers are unread |
| TODO scanner | direct call on `1) [ ] item` | `_items=[]`, `_non_item_bullets=[]` |
| Issue-code parity | registry untouched in range; suite green | n/a — no catalogue change |
| WP/GUI rules | `git diff --name-only` | no WP router, no frontend, no GUI change |

---

## Findings

### F1 — BLOCKING: the BOM class is not closed; a fourth consumer is still disarmed

`api/services/ai_readiness.py:104-151` reads `robots_data.raw_text` with
`line.strip()` and then `startswith("user-agent:")` / `startswith("disallow:")`.
As the range's own comment says, `.strip()` does not remove U+FEFF, so a BOM'd
file makes the first `User-agent` line fail both tests.

The parser fix does not help here: `api/crawler/robots.py:102` sets
`raw_text = response.text`, `_parse_robots` strips only its local `text`
(immutable string), and line 118 stores the unstripped `raw_text` on
`RobotsData`. Both call sites hand that object straight to the AI checks:
`api/crawler/engine.py:746` (crawl preflight) and
`api/routers/crawl.py:2554` (single-page rescan).

Measured consequence (same robots.txt, one byte different):

| File | `_extract_all_agents` | `_extract_disallowed_paths` | issue codes |
|---|---|---|---|
| clean `User-agent: * / Disallow: /` | `{'*'}` | `{'*': ['/']}` | `AI_BOT_BLANKET_DISALLOW` |
| BOM + same text | `set()` | `{}` | `AI_BOT_NO_AI_DIRECTIVES`, `AI_BOT_TABLE_STALE` |
| clean `User-agent: GPTBot / Disallow: /` | `{'gptbot'}` | `{'gptbot': ['/']}` | `AI_BOT_TRAINING_DISALLOWED` |
| BOM + same text | `set()` | `{}` | `AI_BOT_NO_AI_DIRECTIVES` |

Reproduced end to end through `_preflight`, not just the helpers. The report
therefore tells the user their site has no AI directives when it has a blanket
disallow — the same "checked and found nothing" failure the range set out to
kill.

The completeness claims are false in two places:

- `api/crawler/robots.py:143-145`: "The same rule was already applied to
  llms.txt ... and to the robots display filter ...; this is the third and last
  site (P5 -- fix the class, not the instance)." The rescan filter is also
  fixed in the same commit, so it is not the last; and `ai_readiness` is not
  touched at all.
- `docs/functional-specification.md:4013-4015`: "With `_preflight` (§4.45) and
  `_parse_robots`, that is all three places this rule is applied — P5, fix the
  class rather than the instance." There is a fourth.

The rule the gate applies is the repo's own: P5, fix the class. This is the
class.

**Fix:** strip once where `robots_data.raw_text` is created (`fetch_robots`,
`robots.py:102`) so every consumer gets clean text — or strip in both
extractors — add a BOM'd-robots test on the AI-readiness codes, and correct
both sentences. If the boundary is changed, note that `RobotsData.raw_text` is
documented as the raw body "for debugging"; stripping a BOM is still the same
document.

### F2 — BLOCKING: the seam table's Region column is published but not checked

`tests/test_seam_figures_match_the_spec.py:20` claims "every published integer
is compared". `_ROW` (lines 37-42) skips the Region column:

```python
r"^\|\s*(?P<seam>A|B)\s*[—-]\s*[^|]*\|[^|]*\|"
```

Two `[^|]*` fields are consumed and only the crossing/finish/written/safe
columns are captured. `SEAMS` hardcodes `(959, 1127)` and `(631, 831)` in the
script, and no test compares the spec's region to those numbers.

Proof: in a full clone (`git clone --local`, no working-tree mutation), change
the table to `| 600-999, pre-extraction file |` and `| 900-1200, ... |`; the
file still reports **5 passed**. So the piece of the table that a previous gate
found paired with the wrong file can drift again without a red test, despite
the paragraph at 4.44:3769-3771 saying "asserts that the table below still
equals the script's output".

**Fix:** have `measure()` expose or accept the region and assert the parsed
Region column against `SEAMS`; or state precisely that only the four count
columns are machine-checked. The former is preferable — the region is the
pairing that caused the earlier error.

### F3 — BLOCKING: 4.44's explanation of the "twelve" is wrong for the published cut

`docs/functional-specification.md:3807-3809`:

> `images_measured` and `images_measurable` are bound below this cut and are
> counted only when the region is drawn to include the image-budget
> initialisation.

Measured with the range's own script:

- They are first bound at `engine.py:1073-1074`, which is **inside** the
  published `959–1127` region, not below its end.
- Their only reads are at `1116-1117`, also inside the region, so they are not
  "read below the cut" and do not cross at 1127.
- They do cross, giving the historical 12 `_finish` reads, only for a cut that
  ends between 1075 and 1115: bound inside, read below. Measured counts:

| cut end | crossing | `_finish` |
|---|---|---|
| 1074 | 25 | 8 |
| 1080 | 28 | 12 |
| 1115 | 28 | 12 |
| 1117 | 26 | 10 |
| 1127 | 26 | 10 |

So "counted only when the region is drawn to include the image-budget
initialisation" is not true of the region as published (it includes the
initialisation and still counts 10), and "bound below this cut" is false.
This is the same family as R6 — an explanation of a figure that the figure no
longer supports.

**Fix:** replace with the actual rule: a cut ending between the initialisation
(1074) and the first `_finish` read (1116) counts them; the published cut ends
at 1127, after those reads, which is why the table says 10.

### F4 — The 4.46 illustrative file still loses its delay

`docs/functional-specification.md:3984-3989` shows:

```
User-agent: *
Disallow: /wp-admin/

# Please crawl gently
Crawl-delay: 10
```

`_parse_robots` on that exact text returns `crawl_delay=None` after the fix.
The comment fix skips the comment, but the blank line is still a record
separator by the deliberately unchanged rule in the next paragraph, so the
`Crawl-delay` is still dropped. The test docstring
(`tests/test_robots_bom_and_groups.py:17`) uses the no-blank shape, so the test
and the spec are describing different fixtures.

The spec does say the blank-line case is unchanged, so this is not a false
statement about code; it is a misleading example. Use the no-blank shape for
the fixed defect, or move the blank line into the explanation of what still
fails.

### F5 — BOM test docstring and name overclaim

`tests/test_robots_bom_and_groups.py:127-136`:

> Pinning it against a fixture whose first character after the BOM is one that
> appears in no sensible strip set.

The fixture is `CLEAN`, whose first character is `U` — the exact character the
previous sentence says `lstrip("\ufeffU")` would eat. The sentence is
self-contradicting. The test name
(`test_only_one_leading_bom_worth_of_text_is_removed`) also promises a
multiple-BOM check the body does not make; it asserts delay and a non-empty
blocked set.

The mutation it is meant to catch does fail (M5, recorded as 7 red; M4
reproduced here as 1 failed / 14 passed), so this is prose only.

### F6 — TODO scanner's "any shape" is false for `1)`

`tests/test_todo_adjacent_count_is_real.py:18-21` says the count "accepts any
Markdown bullet marker" and "a new item in any shape is either counted or
reported". `_MARKER` is `(?:[-*+]|\d+\.)`. CommonMark ordered lists may use
`1.` or `1)`; the latter matches neither `_ITEM` nor `_BULLET`. Measured:

```
'1) [ ] an ordered-paren item'   items=[]  non_item=[]
'1. [ ] an ordered-dot item'     items=['an ordered-dot item']  non_item=[]
```

A `1)` item is silently invisible — the exact failure the test exists to
prevent, one marker later than the first fix. TODO.md does not use `1)` today,
so this is a claim bug, not a current drift.

**Fix:** `\d+[.)]`, add it to the parametrization, or say "any unordered marker
and `1.`".

### F7 — Two 4.44 prose points

- 3790: "where both sit above it (`_finish` spans 1079–1131 and **straddles**
  the cut by four lines)" — "sit above" and "straddles" cannot both be true.
  Say `_in_scope` sits above and `_finish` straddles.
- 3864: "The cost curve across the whole region rises monotonically: there is
  no cut point that is naturally cheap." No cost function is defined or
  measured; the script measures counts, not cost. Cut it or define it.

### F8 — 4.43's "three newly-caught ones" is a net, not a set

`docs/functional-specification.md:3689-3691` says the 24th-field mutation fails
14 of 26, "where the same mutation against the single-site guard fails 11; the
three newly-caught ones are the early-abort path the first fix could not
reach."

Both headline numbers reproduce (14/26 and 11/26). The derived sentence does
not. The set difference between the two failure lists is **four gained, one
lost**:

- gained: `TestACrawlThatNeverStartedSaysSo::test_it_claims_no_coverage_of_anything`,
  `::test_it_does_not_claim_a_completed_orphan_check`,
  `::test_it_reports_the_analyses_that_were_configured`, and
  `TestTheHarnessReallyReachesEachPath::test_the_early_abort_path_returns_without_crawling`;
- lost: `TestEveryConstructionSiteIsGuarded::test_every_site_routes_through_the_completeness_guard`,
  which fails in the single-site variant (the bypassed `_complete` call is what
  the AST test exists to find) and passes in the two-site variant.

So there are four newly-caught early-abort tests, not three; the net of three
comes from the guard test swapping the other way. The claim is directionally
right and arithmetically convenient, which is exactly the shape gate 3
rejected.

**Fix:** say "four early-abort tests are newly caught, and the single-site
variant additionally fails the construction-site guard, so the net is three."

---

## Non-blocking observations

- **4.43 test count.** "16 tests over all three exits" is exactly the 16
  disclosure-path tests (2 + 3 + 5 + 2 + 3 + 1); the file collects 26 cases,
  and the later paragraph says 26. Accurate as qualified, but a reader skimming
  for "the file's test count" will trip. "16 disclosure tests" would remove the
  ambiguity.
- **Declared deviation.** Gate 3 asked for a re-gate before implementing the
  robots micro-spec; the user approved the spec and it was implemented in this
  batch. The defect was real and severe, and the user's approval is the
  authority the rule requires. I do not treat the sequencing as a reject
  reason, but it should be recorded as a deviation in the next gate file, not
  silently absorbed.
- **Seam A in CI.** The source-reachability test skips at depth 1 while the
  table is still asserted against `SEAM_A_RECORDED`. That is the documented
  trade-off and is acceptable; the record itself was re-derived here from
  `0136348^` and matches.
- **`lstrip` scope.** `lstrip("\ufeff")` once at the top is correct for the
  stated input: it strips repeated leading BOMs, leaves a U+FEFF elsewhere
  alone, and does not use a broader character set. A server that serves
  UTF-8-with-BOM under `charset=iso-8859-1` would decode the prefix as `ï»¿`
  and still break, but that is a mislabelled response outside the spec's
  "robots.txt is UTF-8" premise. No action required.
- **`measure_seams` module-constant exclusion** is by name intersection, so a
  local that ever shadows a module constant would be dropped. Today the
  intersection is empty; harmless, but the rule is broader than its docstring.
- **4.45's nine mutations** are supported: six are in the gate-2 record and the
  three new ones reproduce 5/5/3 red. The spec's sentence is fair.

---

## What this gate did not cover

- **Integration-marked tests** (`-m integration`) were not run; `pytest.ini`
  deselects them by default and they make live LLM calls.
- **ESLint** was not run: the range changes no `.js`/`.jsx`/`.ts`/`.tsx` file.
- **The six earlier 4.45 mutations at HEAD** were not re-run individually; only
  the three new ones and M4 were. The three reproduce the recorded 5/5/3 and M4
  reproduces 1 failed.
- **A real depth-1 CI clone** was not made. The seam-A skip branch was
  exercised with a `git archive` copy without `.git` (4 passed, 1 skipped);
  the reachable branch was exercised in the normal repo and a full local clone.
- **Historical figures in the three cycle records** (`gate-fixes`,
  `gate2-fixes`, `gate3-fixes`) were read for the findings they record but not
  independently re-derived; they are records of prior gates, not current
  claims, except where the current spec repeats them.
- **The rest of the app's robots consumers** beyond the grep for
  `raw_text` were not audited: `/api/utility/robots` returns `raw_text` as raw
  text, which is arguably correct for a debug view; it is not a filter and was
  not counted as a defect.

---

## Verdict

The suite is green and the numeric core of the range survives independent
re-derivation: `run_crawl`'s four lengths, `CrawlResult`'s 23/16 split,
`Preflight`'s 10 fields, both seams' four columns, the 14/26 and 11 failure
counts, the 5/5/3 and M4 mutations. That part of gate 3's R1-R6 response holds.
The sentence built on the 14/11 pair does not (F8), and the seam table's
Region column is not checked at all (F2).

But the same class of defect the range exists to kill is still live in a
fourth robots.txt consumer, and it produces the opposite finding on the AI
blocking checks; the two sentences that declare the class closed are false.
Separately, the machine-checked seam table does not check its Region column
despite saying every published integer is compared, and 4.44's explanation of
the twelve is wrong for the published cut. Those are substantive, testable
defects, not stylistic notes.

**VERDICT: REJECTED**
