# QA Gate — Phase 9 gate-fix batch (Q2, Q4) — fead42c (origin/main..HEAD)

**Verdict: APPROVED**

Independent verification of the 2 commits below, read-only git only (`log`,
`show`, `diff`, `status`). Temporary mutations for questions 1, 3, 6 and 7 were
written by hand and restored by rewriting the same edit; the tree was verified
clean (`git status --porcelain` empty, no `QA PROBE` residue) after every one.

```
QA GATE VERDICT: APPROVED

Range: origin/main..HEAD (2 commits: f74795a engine guard + robots tests,
       fead42c docs figures + three adjacents)
HEAD:  fead42c  docs: correct four figures the Phase 9 gate caught, and record
       three adjacents
Suite: 6506 passed, 3 skipped, 2 deselected (313.29s) — 0 failures
Engine set (8 files): 128 passed. Both new/changed test files: 21 passed.
Frontend: N/A — no .js/.jsx in the diff. Static scan: 0 findings.

Q2 is closed for the two exits that reach `_finish`: the 24th-field probe now
fails 10 of 16 instead of passing 16 of 16. Q4's five tests catch all three
mutations the batch claims to catch.

Non-blocking, for the next item (details in the report):
  * the new assert is not reached by the early-abort exit. `_nothing_measured`
    (engine.py:807) builds CrawlResult directly at engine.py:880 and has no
    bidirectional guard of its own, so §4.43's "The guard runs on every crawl"
    (docs/functional-specification.md:3669) is false as written. Reproduced:
    with a 24th field added and classified, all four
    `TestACrawlThatNeverStartedSaysSo` tests still passed.
  * the corrected line count is already stale: `run_crawl` is 1,548 lines at
    HEAD (851–2398), not the 1,535 the same batch wrote at
    docs/functional-specification.md:3680. 1,535 was the a2a5065 figure; the
    guard's own 13 lines are inside `run_crawl`.
  * the 26–28 range is right, the reason given for the spread is not. Both
    regions yield both numbers; 28 counts the comprehension targets (`norm`,
    `pu`) and the module constant, 26 does not.
  * 2 of 5 robots tests are blind: `strip()` → `lstrip()` passes all five, and
    so does a silent `stripped[:200]` truncation. Fixture has no trailing
    whitespace and no long line.
  * TODO.md:361 says "(16)"; the section it heads has 19 items (it had 16
    against a claimed 13 at origin/main — the off-by-3 is carried forward,
    not introduced).

Action: git push origin main. Correct the "runs on every crawl" sentence in the
same push if possible — it states a safety property the code does not have.
Nothing else in docs/pending/2026-11-30_phase9-decomposition.md is approved by
this gate.
```

---

## Evidence table

| # | Check | Command | Result |
|---|-------|---------|--------|
| 1 | Full backend suite (pristine tree, run before any probe) | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | `6506 passed, 3 skipped, 2 deselected, 22 warnings in 313.29s` — exit 0 |
| 2 | Engine test set, after restore | `./venv/bin/python -m pytest tests/test_crawl_engine.py tests/test_crawl_result_discloses_what_it_measured.py tests/test_preflight_extraction_changed_nothing.py tests/test_robots_rules_are_rules.py tests/test_crawl_scope.py tests/test_crawl_depth.py tests/test_sitemap_coverage.py tests/test_golden_site.py -p no:cacheprovider -q` | `128 passed in 43.26s` |
| 3 | The two new/changed test files | `... test_crawl_result_discloses_what_it_measured.py test_robots_rules_are_rules.py -q` | `21 passed in 5.95s` (16 + 5) |
| 4 | Test counts | `pytest --collect-only -q`; `grep -c "def test_"` | 9.2 file: **16 tests**; robots file: **5 tests** |
| 5 | Frontend / lint | `git diff --name-only origin/main..HEAD \| grep -E '\.(js\|jsx)$'` | none — N/A |
| 6 | Static scan, added lines | `git diff origin/main..HEAD -- '*.py' \| grep '^+' \| grep -E 'os\.system\|shell=True\|eval\(\|exec\(\|pickle\|password\|secret\|api_key\|subprocess\|f"\.\*SELECT'` | no hits (grep exit 1) |
| 7 | Q2 probe, guard present | 24th field + `_DISCLOSURE` entry, then the 9.2 file | `10 failed, 6 passed in 6.24s` — §Q1 |
| 8 | Q2 probe, guard disabled | `assert True or not omitted`, same probe | `16 passed in 5.67s` — §Q7 |
| 9 | Robots mutations | 5 mutations, one at a time, `-q --tb=line` | M1–M3 caught, M4–M5 missed — §Q3 |
| 10 | Filter deleted entirely | `# QA PROBE: filter deleted entirely` | `1 failed, 4 passed` — §Q7 |
| 11 | `robots_found` vs an empty rule list | direct `_preflight` calls, 4 fixtures | `True/[]` for comments-only, empty body and whitespace; `False/[]` for 404 — §Q4 |
| 12 | `run_crawl` length by AST | `ast` over `git show <ref>:api/crawler/engine.py` for a2a5065 / f74795a / HEAD | 1,535 / **1,548** / **1,548** — §Q5 |
| 13 | Seam B names by AST | assigned-in-region ∩ read-in-`_finish`, region 835–949 pre-extraction and 916–1030 at HEAD | 12 fields, exactly the documented list; crossings 28 (loose) / 26 (strict) in **both** regions — §Q5 |
| 14 | `-O` / PYTHONOPTIMIZE exposure | Dockerfile, `.github/workflows/tests.yml`, `railway.json`, repo-wide grep | no `-O`, no `PYTHONOPTIMIZE` — §Q2 |
| 15 | Adjacent 15, both halves | `sed -n '2540,2580p' api/routers/crawl.py`; `sed -n '614,622p' api/crawler/engine.py` | router caps at 10; engine does not — §Q8 |
| 16 | Adjacent 16 mechanism | `sed -n '80,130p'`/`'175,215p'` of the test file; `sed -n '1900,1930p' api/crawler/engine.py` | budget 0.1s at :93; control asserts complete result at :186; `asyncio.wait` + `task.cancel()` — §Q6 |
| 17 | Tree state | `git status --porcelain`; `git log origin/main..HEAD` | clean, repeatedly; 2 commits unpushed |

---

## Q1. Does the Q2 fix close Q2? — YES for the two `_finish` exits; the third exit was never covered

The guard, verbatim (`api/crawler/engine.py:1083-1086`):

```
            omitted = {f.name for f in dataclass_fields(CrawlResult)} - set(fields)
            assert not omitted, (
                f"_finish does not name these CrawlResult fields, so they would "
                f"be reported at their defaults: {sorted(omitted)}")
```

I repeated the previous gate's probe exactly: added
`qa_probe_24th_field: int = 0` to `CrawlResult` (after engine.py:505) and
`"qa_probe_24th_field"` to `_DISCLOSURE` in the 9.2 file, leaving `_finish`
alone. Where the previous gate measured **16 passed**, this batch measures:

```
FAILED ... TestTheHarnessReallyReachesEachPath::test_the_normal_path_crawls_pages_and_is_not_cancelled
FAILED ... TestTheHarnessReallyReachesEachPath::test_the_cancelled_path_stops_after_seeing_a_page
FAILED ... TestACancelledCrawlSaysHowMuchItSaw::test_it_reports_the_images_it_saw_not_zero
FAILED ... TestACancelledCrawlSaysHowMuchItSaw::test_collected_none_of_several_is_not_none_of_none
FAILED ... TestACancelledCrawlSaysHowMuchItSaw::test_it_says_which_analyses_it_was_running
FAILED ... TestACancelledCrawlSaysHowMuchItSaw::test_it_reports_the_pages_scope_excluded
FAILED ... TestACancelledCrawlSaysHowMuchItSaw::test_it_does_not_claim_an_orphan_check_it_never_ran
FAILED ... TestACancelledCrawlReportsTheSitemapItHadReached::test_it_says_how_many_declared_urls_it_reached
FAILED ... TestACancelledCrawlReportsTheSitemapItHadReached::test_it_does_not_claim_it_reached_none_of_them
FAILED ... TestNoDisclosureFieldIsLeftAtItsDefault::test_the_cancelled_path_measured_these_and_must_report_them
10 failed, 6 passed in 6.24s
```

with the message the design specifies:

```
api/crawler/engine.py:1085: AssertionError: _finish does not name these CrawlResult fields,
so they would be reported at their defaults: ['qa_probe_24th_field']
```

**That is Q2 closed**, and the count in LEARNINGS.md ("10 of 16 tests now fail")
is accurate.

**But the six that passed are the finding.** Their names are the
`TestACrawlThatNeverStartedSaysSo` class plus the three control/classification
tests — the *early-abort* exit. That exit does not go through `_finish` at all:

```
api/crawler/engine.py:880:        return _nothing_measured(job_id, settings)
api/crawler/engine.py:805:def _nothing_measured(job_id: str, settings: "CrawlSettings") -> CrawlResult:
```

`_nothing_measured` builds `CrawlResult` directly, naming all 23 fields by hand
(engine.py:821). It has no bidirectional assert, so a 24th field reaches the
result **at its dataclass default** on that path and every test stays green —
the identical failure mode Q2 described, on the third exit. The path is not
reachable through the HTTP API (the function's own docstring says so,
engine.py:810-812), which bounds the severity, but the canonical doc now claims
otherwise (Q2 below).

**The converse — no spurious firing.** Restored, the full suite is
`6506 passed, 3 skipped, 2 deselected in 313.29s` and the eight engine-heavy
files are `128 passed in 43.26s`. All three exits are exercised in that set:
normal (`test_the_normal_path_crawls_pages_and_is_not_cancelled`), cancelled
(`test_the_cancelled_path_stops_after_seeing_a_page`), early abort
(`test_the_early_abort_path_returns_without_crawling`). The assert does not fire
on any legitimate path.

## Q2. Is the assert in the right place, and is `assert` the right mechanism? — Position correct; `-O` strips it; nothing here runs `-O`

The two guards sit either side of one line:

```
api/crawler/engine.py:1072:            unknown = set(measured) - set(fields)
api/crawler/engine.py:1073:            assert not unknown, f"not a CrawlResult field: {sorted(unknown)}"
api/crawler/engine.py:1083:            omitted = {f.name for f in dataclass_fields(CrawlResult)} - set(fields)
api/crawler/engine.py:1087:            fields.update(measured)
```

`omitted` is computed from `fields` only, never from `measured`, and line 1073
has already asserted `measured ⊆ set(fields)`. Therefore `fields.update(measured)`
at 1087 can add **no new key**, and computing `omitted` on either side of it
yields the same set. The placement is correct and moving it below `update` would
change nothing.

A caller passing a valid subset cannot trip it: a subset of `fields` is invisible
to `omitted`. That is the property that matters — `_finish` is called with no
arguments on the normal exit (engine.py:2398) and with `cancelled=True` +
`orphan_detection=...` on the cancelled one (engine.py:1101-1109), and both are
green. A caller cannot mask a forgotten field by passing something, which is
what makes the guard independent of its callers.

The alias is necessary and correct: `fields` is rebound to a local `dict` at
engine.py:1045, so `from dataclasses import ... fields as dataclass_fields`
(engine.py:15) is the only way to reach the reflection helper inside `_finish`.

**Under `python -O` this guard disappears entirely** — `assert` is compiled out,
so `omitted` is computed and discarded and a forgotten field would again default
in silence. Nothing in this repo runs that way:

```
Dockerfile:74       CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 ..."]
railway.json        "startCommand": "uvicorn api.main:app --host 0.0.0.0 ..."
.github/workflows/tests.yml:66   run: pytest tests/ -q --strict-markers
repo-wide grep for PYTHONOPTIMIZE / "python -O"  ->  no hits
```

This is not a regression the batch introduced: the pre-existing `unknown` assert
at engine.py:1073 has exactly the same exposure, and `assert` is the established
idiom in this function. Worth recording as a known limitation, not a defect.

One wording nit: if a caller ever passes a name that *is* a `CrawlResult` field
but is not in `_finish`'s dict, line 1073 fires first and reports
`not a CrawlResult field: [...]`, which is false. The two asserts overlap on that
input and the earlier one gives the wrong reason.

## Q3. Do the robots tests hold up? — Three mutations caught as claimed; two more survive

The filter under test (`api/crawler/engine.py:617-621`):

```
    if _robots_found and robots_data and robots_data.raw_text:
        for line in robots_data.raw_text.splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                _robots_rules.append(stripped)
```

Each mutation applied alone, `tests/test_robots_rules_are_rules.py` run unchanged:

| # | Mutation | Result |
|---|---|---|
| M1 | `if stripped and not stripped.startswith("#"):` → `if stripped:` (drop comment check — the gate's own mutation) | **caught** — `3 failed, 2 passed` |
| M2 | drop the blank check → `if not stripped.startswith("#"):` | **caught** — `3 failed, 2 passed`; `assert [''] == []` |
| M3 | remove `.strip()` → `stripped = line` | **caught** — `4 failed, 1 passed`; `assert ['   # indented'] == []` |
| M4 | `line.strip()` → `line.lstrip()` | **NOT caught** — `5 passed` |
| M5 | `append(stripped)` → `append(stripped[:200])` | **NOT caught** — `5 passed` |

All three claimed mutations are real, and the batch's LEARNINGS claim ("Three
mutations applied, including the gate's own; all three caught") is accurate.

**The mutation they miss is M4**, and it changes user-visible output. Calling
`_preflight` on a robots.txt whose lines carry trailing spaces:

```
under lstrip():  rules as stored: ["'User-agent: *   '", "'Disallow: /private/   '"]
restored strip(): rules as stored: ["'User-agent: *'", "'Disallow: /private/'"]
```

That is the dashboard showing a directive with whitespace still attached —
precisely what `test_no_kept_line_is_blank_or_untrimmed`
(tests/test_robots_rules_are_rules.py:85) exists to forbid. It passes anyway
because its assertion is `all(r == r.strip() and r for r in ...)`, which is
trivially true over a list where no element has trailing whitespace: the fixture
`ROBOTS_TXT` (lines 33-43) has an indented comment and a whitespace-only line,
but no *directive* line with trailing spaces. The test states the rule; the
fixture cannot produce a violation of it.

M5 is the same shape and more relevant to TODO item 15's neighbourhood: a silent
per-line cap passes all five because no fixture line approaches 200 characters.

Cheap close for both: add `"Disallow: /private/   \n"` and one long
`"Disallow: /" + "a"*300 + "\n"` line to the fixture, and extend `EXPECTED`
accordingly. Not required for this batch to be correct — the shipped filter is
untouched and correct — but the file's stated guarantee is weaker than it reads.

## Q4. Is "found but empty" the real behaviour? — Yes, and not an artifact of the fixture

`robots_found` is derived from the raw text, not from the rule list
(`api/crawler/engine.py:615`):

```
    _robots_found = robots_data is not None and robots_data.raw_text is not None
```

and `fetch_robots` assigns `raw_text` unconditionally on a 200
(`api/crawler/robots.py:102`):

```
    raw_text = response.text
```

so rule count cannot influence found-ness. Four fixtures put through the real
`_preflight`:

```
200 comments-only: robots_found=True rules=[]
200 empty body   : robots_found=True rules=[]
200 whitespace   : robots_found=True rules=[]
404 (missing)    : robots_found=False rules=[]
```

The comments-only fixture in the test is therefore one instance of a structural
property, not a lucky one: any 200 with a body yields `robots_found=True`, and
`no rules` is carried independently in `robots_rules == []`. The distinction the
test protects ("no rules" ≠ "no robots.txt") is real, and it holds for an empty
file and a whitespace-only file as well. Verified.

## Q5. Are the corrected figures right? — 16 right, 12 right, 1,535 wrong, 26–28 right for the wrong reason

**Line count — WRONG.** By AST over `git show <ref>:api/crawler/engine.py`:

```
a2a5065  run_crawl 851-2385 = 1535
f74795a  run_crawl 851-2398 = 1548
  HEAD   run_crawl 851-2398 = 1548
```

`docs/functional-specification.md:3680` now reads "`run_crawl` is 1,535 lines."
1,535 was the a2a5065 figure; f74795a added 13 lines *inside* `run_crawl`
(`_finish` is nested at engine.py:1032). The batch corrected 1,536 → 1,535 in
the same range in which it made the figure 1,548. This is the third iteration of
this number: 1,536 (a2a5065) → 1,535 (fead42c) → actual 1,548.

**Test count — RIGHT.** `docs/functional-specification.md:3654` now says "16
tests"; `grep -c "    def test_\|    async def test_"` = 16 and
`--collect-only` collects 21 across both files (16 + 5). Correct.

**The twelve — RIGHT, exactly.** I computed it independently rather than reading
it: over the pre-extraction file, names assigned in the seam B region that
`_finish` reads as a closure (not a local, not a parameter). Result, 12 names,
identical to the documented list in order of discovery:

```
all_images, broken_link_sources, external_checked, external_dropped_job_cap,
external_dropped_page_cap, external_targets_seen, image_targets_seen,
images_measurable, images_measured, orphan_detection, scope_skipped_urls,
skip_reasons
```

`docs/functional-specification.md:3700-3705` lists exactly these. Confirmed.
The doc is also right that `truncated_by_max_pages` crosses but is not read by
`_finish`, and that `all_pages` / `all_issues` are excluded — they are assigned
at pre-extraction lines 664–665, above the region, so they do not cross seam B.
The previous gate's Q8 note is now correctly reflected in the canonical text.

**The 26–28 range — the numbers are right, the explanation is not.**
`docs/functional-specification.md:3691-3693` says "26 by the pre-extraction line
numbering above, 28 measured against the file as it now stands." Measured:

```
pre-extraction region 835-949   crossing=28   strict=26
HEAD region           916-1030  crossing=28   strict=26
```

Both regions produce both numbers. The spread is definitional, not positional:
28 includes the comprehension targets `norm` and `pu` and the module constant
`_IMAGE_URL_CAP_PER_JOB`; 26 excludes them. The doc hedges that the count "is
therefore not the load-bearing one", which is the right instinct — but the
attribution should be corrected or the sentence cut.

## Q6. The recorded flake — mechanism confirmed, one word wrong

```
tests/test_image_head_pass_keeps_its_partials.py:93:    monkeypatch.setattr("api.crawler.engine._IMAGE_HEAD_BUDGET_S", 0.1)
tests/test_image_head_pass_keeps_its_partials.py:186:   async def test_three_oversized_images_are_measured_and_flagged(self):
```

The control test asserts the complete result
(`assert _sizes(result) == [_IMG_SIZE] * 3`, `assert _oversized(result) == 3`),
and with `_no_dimension_pass` capping `_IMAGE_DIMENSION_MAX_COUNT` at 0 the HEAD
cache is the only source of a size. The budget is consumed here
(`api/crawler/engine.py:1906-1908`):

```
                        head_done, head_pending = await asyncio.wait(
                            head_pending, timeout=_IMAGE_HEAD_BUDGET_S)
                        head_timed_out = len(head_pending)
```

and whatever is still pending is cancelled rather than measured
(`api/crawler/engine.py:1922-1927`):

```
                    finally:
                        for task in head_pending:
                            task.cancel()
                        if head_pending:
                            await asyncio.gather(*head_pending, return_exceptions=True)
```

So the TODO's causal claim is correct: at 0.1 s, a HEAD that misses the budget
loses its size, and the control test — which asserts all three — fails on a
loaded machine while the budget tests around it do not care. The one inaccuracy
is the mechanism named: "The budget cancels the `asyncio.gather` on expiry."
`asyncio.gather` is the cleanup here; the canceller is `asyncio.wait`'s returned
`pending` set plus the explicit `task.cancel()` loop. The description is
materially right, the API named is wrong. Not fixed, as instructed.

## Q7. Vacuity — 4 of the 5 robots tests are vacuous against a deleted filter; the Q2 probe genuinely depends on the guard

**Robots file with the filter deleted entirely** (`_robots_rules` left as `[]`):

```
FAILED ... test_comments_and_blank_lines_are_not_rules
  AssertionError: assert [] == ['User-agent:... of the line']
1 failed, 4 passed in 0.55s
```

Only the exact-list test discriminates. The other four pass on a rule list that
is always empty:

- `test_no_kept_line_begins_with_a_comment_marker` — `offenders` over `[]` is `[]`.
- `test_no_kept_line_is_blank_or_untrimmed` — `all(...)` over `[]` is `True`.
- `test_a_robots_txt_of_nothing_but_comments_yields_no_rules` — passes trivially
  on the rules leg; its `robots_found is True` leg is the meaningful half and is
  unaffected by the filter.
- `test_a_missing_robots_txt_is_not_an_empty_rule_list` — never reaches the
  filter at all.

The file as a whole is not vacuous (it fails), but 4 of its 5 tests are, and the
one that carries the weight is the hand-written `EXPECTED` list. Any of the two
`all()`-shaped tests would be strengthened by asserting a non-empty list first.

**The Q2 guard's verification is not vacuous.** Disabling the new assert
(`assert True or not omitted`) and re-running the same 24th-field probe gives:

```
16 passed in 5.67s
```

i.e. the probe fails *because of* the guard and passes *without* it — the
verification discriminates. The reservation is that this verification lives
only in a gate report: no committed test mutates `CrawlResult`, so deleting the
assert leaves the suite green. That is inherent to the guard being a runtime
assert rather than a test, and the same is true of the `unknown` assert it
sits beside. Worth a note in TODO if the project wants the guard itself pinned.

## Q8. Adjacent item 15 — both halves verified; a third fact worth recording

**Router caps at 10, silently** (`api/routers/crawl.py:2558-2564`):

```
        robots_rules = []
        if robots_data.raw_text:
            for line in robots_data.raw_text.splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    robots_rules.append(line)
            robots_rules = robots_rules[:10]
```

No log, no count, no marker: a forty-directive robots.txt is stored as ten with
nothing recording the other thirty. Claim confirmed.

**Engine does not cap at all** (`api/crawler/engine.py:617-621`): the loop
appends every non-blank, non-comment line and nothing truncates afterwards. Claim
confirmed. The two paths therefore disagree on the same field, and the TODO's
P13 framing (one rule, two implementations) is exact — the filters are
character-for-character the same rule written twice, and only one of them has a
cap.

Third fact, not in the TODO entry: the two implementations also differ in how
they report the *failed* fetch. The router's `except` sets
`robots_found = None` (crawl.py:2567-2568), a third value, while the engine's
`robots_found` is a strict `bool` (`Preflight.robots_found: bool`,
engine.py:562). A consumer that tests `if not robots_found` sees the same thing,
but a consumer that tests `is False` does not. Not measured further; recorded
because it is the same field and the same duplication.

---

## Workflow compliance

- §4.43 and §4.44 folded into `docs/functional-specification.md`; no pending file
  added or deleted by this batch. `docs/pending/2026-11-30_phase9-decomposition.md`
  is still present, annotated `FOLDED` — the previous gate's observation 7 stands
  unchanged and is not this batch's doing.
- `LEARNINGS.md` gained a fix-log entry with the right pattern references (P6,
  P9) and a reproduced count ("10 of 16") that matches my probe exactly.
- `TODO.md` gained three adjacents at ordinals 14–16; item 15 (robots cap) and
  item 16 (flake) are both accurately described except for the `asyncio.gather`
  wording in item 16.
- `docs/thresholds.md`, `checkers/registry.py`, `frontend/src/data/issueHelp.js`
  and `docs/issue-codes.md` are untouched — correct: no codes, no numeric bounds,
  no endpoints, no GUI change.
- **No micro-spec was written for this batch.** CLAUDE.md requires a targeted
  pending snippet before "any implementation code or tests for a new feature,
  enhancement, or bug fix", and this batch contains both a bug fix (the guard)
  and new tests. `grep -rln "gate Q2\|gate Q4" docs/pending/ docs/specs/` returns
  nothing. Whether a gate-finding fix is governed by that rule or by the gate
  loop itself is a decision the repo has not written down; if the gate loop wins,
  say so in CLAUDE.md, because the current text reads absolute.
- `PLAN-V4.0.md` untouched — correct, nothing user-facing shipped.
- Tree clean at `fead42c`; 2 commits unpushed, which is the state this gate
  exists to certify.

## Non-blocking observations

1. **`_nothing_measured` has no bidirectional guard (Q1).** A field added to
   `CrawlResult` and forgotten in `_nothing_measured` defaults silently on the
   early-abort exit; four tests stay green, demonstrated. The same one-line
   assert would close it, or `_nothing_measured` could delegate to a named
   field builder.
2. **§4.43's "The guard runs on every crawl" is false as written**
   (`docs/functional-specification.md:3669`). True for every crawl that reaches
   `_finish`; false for the early abort. The sentence should be narrowed, since
   as written it states a safety property the code does not have.
3. **§4.44's line count is stale on arrival** (`:3680`): 1,535 stated, 1,548
   actual. The correction landed in the same range as the change that moved it.
4. **§4.44's 26/28 attribution is wrong** (`:3691-3693`): the spread is
   definitional (comprehension targets + module constant), not positional; both
   regions give both numbers. The range itself is fine and the 12 is right.
5. **Robots fixture cannot falsify its own rule (Q3).** `strip()`→`lstrip()`
   survives, as does a 200-char truncation. Two fixture lines fix both.
6. **4 of 5 robots tests are vacuous against a deleted filter (Q7).** The exact
   `EXPECTED` list is the only discriminating test; the `all()`-shaped pair need
   a non-empty guard clause to mean anything.
7. **TODO.md heading count is off by three** (`TODO.md:361`): "(16)" over a
   section of 19. Pre-existing (13 vs 16 at origin/main), carried forward and
   re-stamped by a commit that edited that exact line.
8. **Two asserts overlap with the wrong message (Q2).** A real field passed to
   `_finish` but not named in it trips `not a CrawlResult field`, which is untrue.
9. **No micro-spec for the batch** — see Workflow compliance. Needs a ruling in
   CLAUDE.md, not a fix.

## State

- Tree clean at `fead42c`; every probe restored by hand, verified with
  `git status --porcelain` (empty) and a grep for `QA PROBE` / `qa_probe`
  (0 hits in both files).
- Backend `6506 passed, 3 skipped, 2 deselected in 313.29s`; engine set `128
  passed`; the two changed test files `21 passed`.
- No frontend, no lint run needed: no JS in the diff. Static scan clean.
- 2 commits unpushed — the batch under review.

VERDICT: APPROVED
