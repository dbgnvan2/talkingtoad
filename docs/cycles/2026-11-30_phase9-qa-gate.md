# QA Gate — Phase 9 items 9.1, 9.2, 9.3 net, 9.4 seam A (b42b610~1..a2a5065)

**Verdict: APPROVED**

Independent verification of the 7 commits below, read-only git only
(`log`, `show`, `diff`, `status`). Temporary mutations for questions 2, 4, 5 and
6 were written by hand and restored by rewriting the same file; the tree was
verified clean after every one (`git status --porcelain` empty).

```
QA GATE VERDICT: APPROVED

Range: b42b610~1..a2a5065 (7 commits: spec, red test, 9.1 fix, 9.1 exit
       computation, 9.3 net, 9.4 seam A, docs fold)
HEAD:  a2a5065  docs: fold Phase 9 item 9.4, and record why seam B was dropped
Suite: 6500 passed, 3 skipped, 2 deselected (326.37s) — 0 failures
Frontend: 427 passed / 55 files. Static scan: 0 findings.

One assembly point confirmed (engine.py:821 and :1075 only; exits at 880, 1088,
2385). Preflight extraction is behaviour-neutral: outside the moved block and
its call site, engine.py matches the pre-extraction file line for line (modulo
trailing whitespace and blank lines).

Non-blocking, for the next item (details in the report):
  * `_finish` guards unknown kwargs but not omission: a field classified in the
    9.2 test and never named in `_finish` passes all 16 tests.
  * `robots_txt_rules` content is pinned by no test; a comment-filter mutation
    survives both the equivalence net and the whole suite.
  * §4.43 says the 9.2 file has 14 tests; it has 16 since 21d773c.
  * a2a5065's message says "the crossing count was seven, not fourteen";
    §4.44 says the reverse (spec said seven, measured fourteen).

Action: git push origin main. Do not implement the 9.3 decomposition or any
further seam until this batch is pushed. Nothing further from
docs/pending/2026-11-30_phase9-decomposition.md is approved by this gate.
```

---

## Evidence table

| # | Check | Command | Result |
|---|-------|---------|--------|
| 1 | Full backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | `6500 passed, 3 skipped, 2 deselected, 22 warnings in 326.37s` — exit 0 |
| 2 | The three new test files | `./venv/bin/python -m pytest tests/test_crawl_result_discloses_what_it_measured.py tests/test_preflight_extraction_changed_nothing.py tests/test_report_output_survives_refactor.py -p no:cacheprovider -q` | `26 passed in 8.92s` (16 + 5 + 5) |
| 3 | Frontend suite | `cd frontend && npx vitest run` | `Test Files 55 passed (55)`, `Tests 427 passed (427)` |
| 4 | Lint changed JSX | `git diff --name-only b42b610~1..HEAD -- '*.jsx' '*.js'` | none — N/A |
| 5 | Static scan, added lines | `git diff b42b610~1..HEAD -- '*.py' \| grep '^+' \| grep -E 'os.system\|shell=True\|eval\(\|exec\(\|pickle\|password\|secret\|api_key'` | no hits |
| 6 | `CrawlResult` construction sites | `grep -n "CrawlResult(" api/crawler/engine.py`; `grep -rn "CrawlResult(" api/` | `821` and `1075`, engine.py only |
| 7 | Fields at each assembly site | AST + `dataclasses.fields` | `_nothing_measured` names 23/23; `_finish` dict has 23 keys = the 23 fields, 0 extra |
| 8 | Seam A equivalence (static) | normalised diff, `git show 2eb6d10:api/crawler/engine.py` vs HEAD | only the sanctioned differences — §Q3 |
| 9 | Mutation run on the equivalence net | 5 mutations, one at a time | 3 caught, 2 not — §Q4 |
| 10 | Mutation run on the 9.3 net | heading + number + unexercised heading | all as documented — §Q5 |
| 11 | Vacuity: 9.2 vs pre-fix engine | swapped `b42b610:engine.py` in, ran the 16 tests | `8 failed, 8 passed` — §Q6 |
| 12 | Workflow | `git show --stat`, `git diff --name-only` | §4.43 + §4.44 folded; `PLAN-V4.0.md` +1 row; `docs/api.md` +2 lines; thresholds / registry / `issueHelp.js` / `issue-codes.md` unchanged; pending file annotated, not deleted |
| 13 | Tree state | `git status --porcelain`; `git log origin/main..HEAD` | clean; 7 commits unpushed |

---

## Q1. One assembly point — PASS

Two `CrawlResult` constructions remain in the file, and they are the two
assembly points, not exit paths:

```
api/crawler/engine.py:821:    return CrawlResult(            # inside _nothing_measured
api/crawler/engine.py:1075:            return CrawlResult(**fields)   # inside _finish
```

Every exit from `run_crawl` routes through one of them:

```
api/crawler/engine.py:880:        return _nothing_measured(job_id, settings)
api/crawler/engine.py:1088:                return _finish(          # cancelled, inside the loop
api/crawler/engine.py:2385:        return _finish()                 # normal completion
```

No other `return` in `run_crawl` returns a result; the remaining returns are in
nested helpers (`_in_scope`, `_host_of`, `_check_one*`, the fetch closures) and
return tuples/bools. `_nothing_measured` names all 23 fields — checked by AST
against `dataclasses.fields(CrawlResult)`: `23 missing: none`. `_finish`'s
`dict(...)` has 23 keys, none unknown, none of the 23 fields absent.

## Q2. Completeness in both directions — HOLE (non-blocking)

`_finish` is one-directional:

```
api/crawler/engine.py:1072:            unknown = set(measured) - set(fields)
api/crawler/engine.py:1073:            assert not unknown, f"not a CrawlResult field: {sorted(unknown)}"
```

That rejects a keyword that is not a field. Nothing rejects a **field that is
not in `fields`** — an omission compiles, runs, and takes the dataclass default,
which is the exact defect 9.1 exists to remove.

Reproduced. I added a 24th field `qa_probe_24th_field: int = 0` to
`CrawlResult` and ran the two files. Two tests fail, both by field reflection:

```
FAILED test_crawl_result_discloses_what_it_measured.py::TestTheFieldListIsNotHandWritten::test_every_field_is_classified_as_payload_or_disclosure
  AssertionError: a CrawlResult field is not classified in this file. A new field
  is covered the day it is added, or not at all: decide whether it is a finding
  or a disclosure and add it to _PAYLOAD or _DISCLOSURE.
  Unclassified: ['qa_probe_24th_field']

FAILED test_preflight_extraction_changed_nothing.py::TestTheComparisonIsWorthMaking::test_the_golden_covers_every_field_of_crawlresult
  AssertionError: the golden no longer matches CrawlResult's fields;
  missing from golden: ['qa_probe_24th_field'], stale in golden: []
```

Then I added `qa_probe_24th_field` to `_DISCLOSURE` in the 9.2 file **without
touching `_finish`** — a field that was never measured anywhere. All 16 tests of
9.2 pass:

```
16 passed in 5.45s
```

So the guard is a shape guard: it forces a decision when a field is added, but
once the decision is written down, omission from `_finish` is invisible. The
only remaining signal is the golden-key test, and it fails because the JSON
lacks the key — not because the value was defaulted; regenerating the golden
would bake the zero in. A bidirectional assert inside `_finish`
(`set(fields) == {f.name for f in dataclasses.fields(CrawlResult)}`) would close
this at the one place it can be closed, and would keep working when the
classification test is edited. Not required for this batch to be correct today —
all 23 are present now — but the net does not yet do what §4.43 says it does.

Both probe edits were reverted; `git status --porcelain` empty afterwards.

## Q3. The extraction is behaviour-neutral — PASS

Method. Extracted the original preflight block (`git show 2eb6d10:api/crawler/engine.py`,
lines 624–831) and the HEAD `_preflight` body (engine.py 590–801), then diffed
with (a) indentation stripped, (b) indentation **kept** so block nesting is
compared, (c) whitespace-only lines kept out of the second pass.

With indentation kept, the only opcodes across the 198-line block are:

1. The seven-line `# ── 1. Fetch robots.txt` / Phase 6 comment replaced by the
   docstring close and `issues: list[Issue] = []` (the comment is not lost — it
   is at HEAD engine.py:885–891, above the new call).
2. Deletion of the four accumulators:
   ```
   - all_pages: list[ParsedPage] = []
   - all_issues: list[Issue] = []
   - favicon_emitted = False
   - hsts_checked_hosts: set[str] = set()
   ```
   They are now engine.py:908–911.
3. `all_issues` → `issues`: 11 occurrences in the block (1 initialisation +
   10 appends/extends), all accounted for.
4. The appended `return Preflight(...)` with 10 keywords.

Nothing else. No condition, comparison, URL, timeout, issue code or argument
changed. In particular `host = parsed_start.netloc` is still there at HEAD
engine.py:674 and still feeds `alt_host`/`alt_url` (675–679); it was dropped
from the *returned record*, not from the block.

Whole-file check. Removing the two seam regions (before 624–831, HEAD 545–802)
and comparing the remainder leaves exactly two hunks: the new `@dataclass`
decorator and the new call site (comment + `preflight = await _preflight(...)`
+ 10 field reads + 4 accumulator initialisations). Every other line of
engine.py — page loop, external-link phase, image phase, aggregation — is
identical to the pre-extraction file modulo trailing whitespace.

Size check by AST: `run_crawl` at 2eb6d10 is lines 590–2304 = **1,715 lines**;
at HEAD lines 851–2385 = **1,535 lines**. §4.44 and the commit message say
1,536 — an off-by-one in the documented figure, not in the code.

## Q4. Is the equivalence test real? — Mostly; two blind spots

`tests/fixtures/crawl_result_before_seam_a.json` provenance cannot be verified
from the repo (no generator script, no recorded command). I did not treat the
claim as evidence; I attacked sensitivity instead. Five mutations, each applied
alone, the file restored by rewriting it:

| # | Mutation | Result of `tests/test_preflight_extraction_changed_nothing.py` |
|---|---|---|
| M1 | sitemap normalisation: `sitemap_url_set.add(normalise_url(_su))` → `... + "/"` | **caught** — `5 field(s) changed ... sitemap_coverage` |
| M2 | llms status comparison: `elif llms_res.status_code != 200:` → `!= 204:` | **caught** — 1 failed, 4 passed |
| M3 | drop an issue append: `issues.extend(ai_bot_issues)` → `issues.extend([])` | **caught** — 1 failed, 4 passed |
| M4 | www check: `alt_url = f"{parsed_start.scheme}://{alt_host}{parsed_start.path}"` → `normalised_start` | **NOT caught** — 5 passed |
| M5 | robots rule filter: `if stripped and not stripped.startswith("#"):` → `if stripped:` | **NOT caught** — 5 passed |

M4 is caught elsewhere: `tests/test_crawl_engine.py::TestWwwCanonicalization`
gives `1 failed, 1 passed` under the same mutation. The fixture never produces
`WWW_CANONICALIZATION` (the golden's issue list has no such code), so the
equivalence net cannot see that branch — acceptable while a dedicated behavioural
test exists.

M5 is caught by **nothing**. The mutation changes real output: a crawl against a
robots.txt carrying `# a comment line` returns

```
without M5: ROBOTS_RULES: ['User-agent: *', 'Disallow: /private']
with M5:    ROBOTS_RULES: ['# a comment line', 'User-agent: *', 'Disallow: /private']
```

`robots_txt_rules` is a field `_finish` discloses (engine.py:1054), and no test
in the suite asserts its contents — the only references are shape/serialisation
tests (`tests/test_read_path_keeps_written_fields.py:98`,
`tests/test_store_roundtrip_contract.py:34`). The fixture robots.txt has no
comments, so the golden is silent on the branch. This is a limitation of both
nets, not a defect in the shipped extraction (the filter was preserved — see
Q3). It is the one mutation I could not get any test in the suite to catch.

## Q5. Is the 9.3 net real? — Yes for what the fixture renders

| # | Mutation | 9.3 net | Claimed covering test |
|---|---|---|---|
| X1 | `pdf.chapter_title("Executive Summary")` → `"Executive Summary CHANGED"` | **caught** — `AssertionError: PDF page 2 changed` | — |
| X2 | `ws_summary["B4"] = summary.get("health_score", 0)` → `+ 1` | **caught** — `AssertionError: sheet 'Summary' changed` | — |
| X3 | `pdf.chapter_title("Search Performance")` → `"Site Performance"` (section the fixture does not render) | 5 passed — not caught, as the docstring says | `tests/test_performance_report.py::TestRenderedExports` → `1 failed, 5 passed` |

So at least one "covered by another file" claim is real and verified. A naive
first attempt is worth recording: changing the heading to
`"Search Performance CHANGED"` passed **both** the net and the covering test,
because the covering assertion is `assert "Search Performance" in text`
(`tests/test_performance_report.py:315`) — a substring. The phrase also occurs
in the Caveats omission sentence on PDF page 14 of the golden
(`"Search Performance and Priority Pages were omitted..."`), so any
substring-based section-presence check can be satisfied by a caveat rather than
by a rendered section. The golden byte comparison is the load-bearing part; the
`_PDF_SECTIONS` list is weaker than it looks.

Doc inconsistency, non-blocking: the docstring says
`It does NOT reach: ... Image Details -- needs a populated image list`
(`tests/test_report_output_survives_refactor.py:27-28`), but `"Image Details"`
is in `_PDF_SECTIONS` (line 71) and the golden's page 12 does contain an
`Image Details` heading — the issue-detail section, not the image-list section
the bullet means. The two are different sections sharing a title; the wording
should say which.

## Q6. Vacuity across the batch — 8 tests pass on the pre-fix engine, none of them by pretending to be a guard

I swapped `b42b610:api/crawler/engine.py` (the pre-9.1 engine) into place and
ran the 16-test 9.2 file unchanged: `8 failed, 8 passed`. The eight failures are
the defect assertions (`images_seen_total`, `images_collected`, `analysis_coverage`,
`scope_skipped`, both sitemap-coverage tests, the early-abort analysis test, and
the no-default-on-the-cancelled-path test). The eight that pass are:

```
TestTheFieldListIsNotHandWritten::test_every_field_is_classified_as_payload_or_disclosure
TestTheFieldListIsNotHandWritten::test_the_two_classes_do_not_overlap
TestTheHarnessReallyReachesEachPath::test_the_normal_path_crawls_pages_and_is_not_cancelled
TestTheHarnessReallyReachesEachPath::test_the_cancelled_path_stops_after_seeing_a_page
TestTheHarnessReallyReachesEachPath::test_the_early_abort_path_returns_without_crawling
TestACancelledCrawlSaysHowMuchItSaw::test_it_does_not_claim_an_orphan_check_it_never_ran
TestACrawlThatNeverStartedSaysSo::test_it_does_not_claim_a_completed_orphan_check
TestACrawlThatNeverStartedSaysSo::test_it_claims_no_coverage_of_anything
```

Six are harness/classification/control tests and are not supposed to
discriminate; the abort-path orphan check is a seventh control (that field
already defaulted to `not_run` before 9.1, which is the point of citing it).
`test_it_claims_no_coverage_of_anything` passes on the old code because that
path's fields *were* zeros and zeros are correct for a crawl that never started
— it asserts honest zeros, not the defect. None of the eight claims to catch
9.1, so no test is vacuous in the sense of a green guard over a reverted fix.

The 9.4 file (5 tests) passes if the extraction is reverted, by design — it
asserts equality with pre-extraction output. Its value is sensitivity to logic
changes, measured in Q4, not discrimination of the seam. The 9.3 file is a net
for work not in this batch; the batch changes no production code under it, so
reversion does not apply.

## Q7. The dropped `host` — verified dead, no live read

The name is still bound inside `_preflight` for its own www check
(engine.py:674), and there are exactly two non-comment reads of the bare name
below the seam:

```
api/crawler/engine.py:1556:            host = _host_of(ext["target_url"])      # first line of _check_one_unguarded
api/crawler/engine.py:2583:    host = (urlparse(url).hostname or "").lower()  # local to _is_bot_blocking_domain
```

The first is a binding, not a read of an outer value, inside
`_check_one_unguarded` (def at 1555). The second is a separate module-level
function with its own local (`_is_bot_blocking_domain`, def at 2581). No read in
`run_crawl` or `_finish` reaches a preflight `host`. Removing the field from
`Preflight` is correct; nothing in this batch reads it. The comment at
engine.py:568–573 says the same thing and is accurate.

## Q8. Seam B — 26 / 12 reproduced; one example in the prose is not a `_finish` field

I counted independently over the pre-extraction file, region 833–950, with
`ast`: names assigned in the block and read after it, excluding nested function
names, loop targets and the block-local constant. Result: **26 state names
cross**, and **12 of them are named directly in `_finish`'s body**:

```
all_images, broken_link_sources, external_checked, external_dropped_job_cap,
external_dropped_page_cap, external_targets_seen, image_targets_seen,
images_measurable, images_measured, orphan_detection, scope_skipped_urls,
skip_reasons
```

The other 14 are `depth_map`, `discovered_from`, `discovered_from_all`,
`external_link_queue`, `external_per_page_count`, `external_target_sources`,
`image_data_queue`, `pages_links_unread`, `queue`, `scope_urls`,
`truncated_by_max_pages`, `unfetched_at_truncation`, `variant_tracker`,
`visited`. So the 26 and the 12 are right under the definition §4.44 states.

One inaccuracy inside the prose: the example list at
`docs/functional-specification.md:3684-3685` includes `truncated_by_max_pages`
as one of the values that "are exactly the fields `_finish` reports". It is not
named in `_finish`; it feeds `orphan_detection` in the aggregation phase. Its
sibling `unfetched_at_truncation` is in the same position and is not mentioned.
Counting disclosure *inputs* rather than direct fields gives 14, not 12. The
decision does not move — 12 of 26 or 14 of 26 both make the boundary
disclosure-bearing — but the canonical sentence should either drop that example
or say "fields and the values behind them".

## Q9. Adjacent — other multi-site constructions with per-site field lists

Reported only, nothing fixed.

- `FetchResult` — `api/crawler/fetcher.py:352, 381, 451, 459, 478, 501` (error
  shape: `url`, `final_url`, `status_code`, `error`) vs `:430` (success shape:
  13 keywords). Same class as 9.1: every error exit leaves the success-only
  fields at their defaults; consumers must read `error`/`status_code` to know
  which shape they hold.
- `ParsedPage` — `api/crawler/parser.py:355` (non-HTML early return, 5 fields)
  vs `:557` (full page, ~86 keywords). The early exit leaves flags such as
  `is_indexable`, `has_hsts`, `ai_bot_blocked` and `is_spa_shell` at defaults.
- `_PageCheckResult` — `api/routers/crawl.py:371` (adds `page_unreadable`) vs
  `:482` (does not). Defaulted on the normal path rather than the error path.
- `SitemapResult` — `api/crawler/sitemap.py:151, 223, 331, 441, 425`, with
  `reachable` on two sites and `grouped` on one.
- `CrawlJob` — constructed at `api/routers/crawl.py:1298` and `:2461` with
  different field sets (different purposes: launch vs single-page scan), and
  reconstructed from the row at `api/services/sqlite_store.py:2222`.

The `Issue` name collision recorded as TODO adjacent 13 in a2a5065 is visible in
the same scan (`api/crawler/checkers/registry.py:2775` uses `code`;
`api/routers/crawl.py:161` and `sqlite_store.py:2425` use `issue_code`). Already
recorded; not re-reported as new.

---

## Non-blocking observations

1. **`_finish` omission hole (Q2).** One-directional assert. Today's 23/23
   coverage is correct by inspection, but nothing keeps it correct. Add
   `assert set(fields) == {f.name for f in dataclasses.fields(CrawlResult)}` in
   `_finish`, or a test that mutates one field's source and expects a change.
2. **`robots_txt_rules` content unpinned (Q4/M5).** No test asserts the values;
   a comment-filter mutation survives the equivalence net and the full suite.
   Cheap fix: one assertion on rules content in the engine tests.
3. **Test count in the canonical doc.** `docs/functional-specification.md:3654`
   says "14 tests"; the file has 16 (`grep -c` count; the 2 sitemap-coverage
   tests arrived in 21d773c). The pending spec repeats "14 tests" in §4.
4. **Commit message contradicts the doc.** `a2a5065` says "the crossing count
   was seven, not fourteen"; `docs/functional-specification.md:3701-3702` says
   the spec counted seven and the measured figure is fourteen. The doc is the
   correct one; the commit message has the correction inverted.
5. **`_PDF_SECTIONS` is weaker than it looks (Q5).** Substring presence can be
   satisfied by Caveats prose. The golden comparison is what actually pins the
   output; consider asserting a heading's page position rather than substring.
6. **`Image Details` docstring ambiguity (Q5).** Two different sections share
   the title; the "not reached" bullet should say "the image-list section".
7. **Pending spec retained, annotated.** `docs/pending/2026-11-30_phase9-decomposition.md`
   carries a `FOLDED 2026-11-30` note but was not deleted, while CLAUDE.md's
   completion workflow says the pending file is deleted after folding. Repo
   practice keeps older pending specs, so this may be deliberate; record which
   rule wins.
8. **Line-count figure.** `run_crawl` is 1,535 lines by AST (851–2385), not
   1,536 as committed. Cosmetic.

## State

- Tree clean at `a2a5065`; no uncommitted changes.
- 7 commits unpushed: `b42b610` … `a2a5065` (all of the range). Not a workflow
  violation — the batch has not been pushed yet, which is what this gate is for.
- Backend `6500 passed, 3 skipped, 2 deselected`; frontend `427 passed`.
- No thresholds, registry, `issueHelp.js` or `issue-codes.md` change, and none
  was needed (no codes, no numeric bounds, no endpoints, no GUI change).
- §4.43 and §4.44 folded; `PLAN-V4.0.md` row added for 9.1; `docs/api.md` note
  added for cancelled-job coverage numbers.

VERDICT: APPROVED
