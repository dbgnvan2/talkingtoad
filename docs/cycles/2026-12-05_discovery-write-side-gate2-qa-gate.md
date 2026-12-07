# QA gate (re-gate) — discovery write side (§4.52)

**Range:** `origin/main..HEAD` — two commits: `44b906e` (the amended fix) and `1eef608`
(the gate-37 report). Tree clean at gate start.
**Gate run:** 2026-12-05, read-only over committed state. The only file written by this gate
is this report; all mutation work was done in copies under
`~/.hermes/cache/scratch/gate38/`, outside the repo.

---

## Paste-ready verdict for Claude Code

```
VERDICT: REJECTED — code APPROVED (and unchanged), one published claim is false in
two places.

Range: origin/main..HEAD — 44b906e + 1eef608.
Suites: backend 6970 passed / 3 skipped / 2 deselected (256.29s);
        frontend 437 passed / 56 files (9.43s); eslint src --quiet exit 0.
        Both exactly as expected.
Code drift dd533a6 -> 44b906e: none. `git diff dd533a6 44b906e -- api/` is empty;
       the only files touched are LEARNINGS.md, TODO.md, the spec, and the test file.

F1/F2/F3 are fixed, and fixed where they were wrong:
  F1 two cases exist; an independently applied mutation (SSRF return site
     found=None -> found=False, in a copy) now reddens exactly those two cases
     and nothing else: 2 failed, 6967 passed, 4 skipped.
  F2 TODO now cites api/crawler/content_discovery.py:377, which is that line's
     text and the only read of `reachable` outside this change.
  F3 the Excel bullet now says what the file does: neither field is mentioned,
     the only sitemap text is sitemap_coverage_note(job).
N1-N5 are all fixed, and N1's new docstring sentence is true.

Fix this one sentence, then re-gate. Do not take up any pending spec.

§4.52 (docs/functional-specification.md:5160) and 44b906e's message both say:
  "Against the pre-fix tree the file fails 19 of its first 24 cases and passes
   exactly the five true-positive guards."
That is the 24-case file's figure, moved onto a 27-case file. Reproduced in a
copy: with api/ reverted to 784dcaa and `_ABSENT_STATUSES` declared so the module
imports, the current file gives 21 failed / 6 passed, and its first 24 collected
cases give 18 failed / 6 passed. The six passing are the five true-positive
guards PLUS the `_ABSENT_STATUSES` membership pin (collection position 10) --
so "exactly the five" is also wrong. As written the sentence cannot run at all:
the unmodified pre-fix robots.py has no `_ABSENT_STATUSES`, so the test module
fails to import before any case is collected.
Either cite 21 of 27 (six passing: the five guards plus the membership pin), or
keep 19 of 24 and attach it to the file as it was first written, stating that it
was measured on that 24-case version rather than on "its first 24 cases".
```

---

## Evidence (every row from a command run in this gate)

| Check | Command | Result |
|---|---|---|
| Range / tree | `git status --porcelain`, `git log --format='%h %p %s' -6` | clean; HEAD `1eef608`, parent `44b906e`, parent `784dcaa` = `origin/main` |
| Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6970 passed, 3 skipped, 2 deselected** in 256.29s — matches |
| Frontend suite | `cd frontend && npx vitest run` | **437 passed / 56 files** in 9.43s — matches |
| Build lint gate | `npx eslint src --ext .js,.jsx --quiet` | exit 0 |
| Case count | `pytest tests/test_discovery_writes_what_it_measured.py --collect-only -q` | **27 tests collected** — matches "27 cases" |
| Code drift | `git diff --name-status dd533a6 44b906e` | 4 files, none under `api/`: LEARNINGS.md, TODO.md, functional-specification.md, tests/test_discovery_writes_what_it_measured.py |
| Seam identity | `diff <(git show 784dcaa:api/crawler/engine.py \| sed -n '959,1127p') <(sed -n '991,1159p' api/crawler/engine.py)` | **empty** — identical 169 lines |
| Seam arithmetic | `git diff --numstat 784dcaa 44b906e -- api/crawler/engine.py`; hunk headers | +44/−12 = **+32 net**, last hunk at old line 880 — all 32 above seam B's cut, matching "the 32 lines added above seam B's cut" |
| Seam B figures | `./venv/bin/python tests/tools/measure_seams.py` | `B - queue and budget setup  26 10 23 3` — identical to the published row |
| F1 mutation (independent) | copy of HEAD at `$S/head`; `robots.py:140` `found=None` → `found=False`; full suite from `$S/head` | **2 failed** — `test_an_ssrf_refusal_established_nothing` and `test_fetch_robots_itself_reports_a_refusal_as_nothing` — 6967 passed, 4 skipped, 2 deselected in 290.92s |
| Pre-fix reproduction | copy of `784dcaa` at `$S/pre` + HEAD's test file + `_ABSENT_STATUSES` declared; focused run | **21 failed, 6 passed**; first 24 collected cases: **18 failed, 6 passed** |
| The 19/5 figure's provenance | same `$S/pre`, with `dd533a6`'s 24-case test file | **19 failed, 5 passed** — the amended sentence's number is this artefact's, not the current file's |
| `reachable` readers | `grep -rn "\.reachable" api/` | `sitemap.py:115` (assignment), `engine.py:651`, `engine.py:826` (both added by this change), `content_discovery.py:377` (the only one outside) |
| Excel fields | `grep -ni "sitemap" api/services/excel_generator.py`; grep for both field names | no `robots_txt_found`, no `sitemap_found`; only `sitemap_coverage_note` at :96/:101, over `job.sitemap_coverage` (`api/services/coverage_notes.py:63-75`) |
| Health-score claim | `sed -n '364,410p' api/services/job_store_base.py` | `if not page_norm_urls: return 100, 0` — the empty-crawl arm is exactly as described |
| `crawl.py:937` | `grep -n "sitemap_found=result.sitemap_found" api/routers/crawl.py` | `937:` — "writes whatever the preflight established" is the right description |
| Card renders null | `frontend/src/components/CategoryPanel.jsx:67` | `"Not recorded for this audit"` on the null arm — "which this card already renders" is true |
| SSRF branch's old assertions | `sed -n '165,195p' tests/test_ssrf_guard_class.py` | asserts `raw_text` and `sitemap_urls` only — the claim about why the row looked covered is true |
| Copy-skip artefact | `grep -rn "skipif" tests/test_seam_figures_match_the_spec.py` | seam-A provenance test skips without `.git`; that is why the archive copy reads 6969/4, not 6970/3 |

---

## What the gate attacked

### 1. F1 — the SSRF row is now pinned, and the pin kills the mutation (PASS)

- The two new cases are real and land on different layers:
  `test_an_ssrf_refusal_established_nothing` patches `api.crawler.robots.is_ssrf_safe` only,
  crawls, and asserts `robots_txt_found is None`, `robots_txt_rules == []`, and — the assertion
  that stops it measuring the wrong thing — `sitemap_found is True`;
  `test_fetch_robots_itself_reports_a_refusal_as_nothing` asserts `data.found is None`,
  `raw_text is None`, and `is_allowed(...) is True`.
- Independent mutation, applied in a copy, not by reading: `robots.py:140` `found=None` →
  `found=False`. The full suite reddens **exactly two tests, both of them the new cases**, and
  nothing else. `tests/test_ssrf_guard_class.py` stays green, which is precisely the hole the
  first gate found. The diff was asserted live (old/new line printed, the other three
  `found=None` sites still present).
- The spec's "Two cases now pin it, at `fetch_robots` and through `CrawlResult`" is accurate.
  So is "the mutation was run to confirm both fail on it".

### 2. F2 — the retryability consumer (PASS)

`api/crawler/content_discovery.py:377` is
`definitive_none = rest_outcome == "absent" and sitemap.reachable`, and it is the only read of
`.reachable` outside this change (`engine.py:651` and `:826` are both added by §4.52;
`sitemap.py:115` is the assignment). The TODO paragraph now cites it, quotes it, and records the
correction.

### 3. F3 — the Excel export (PASS)

`api/services/excel_generator.py` mentions neither `robots_txt_found` nor `sitemap_found`; its
only sitemap text is `sitemap_coverage_note(job)` over `job.sitemap_coverage`. "So it inherits
nothing from this change, correct or otherwise" is now true, and the bullet no longer contradicts
the clause in front of it.

### 4. The five non-blocking notes (all fixed; N1's new sentence is true)

- **N1.** The parametrised test derives its expectation from `_ABSENT_STATUSES`, so it cannot
  catch a widening of that set; the new
  `test_the_absence_set_is_exactly_the_two_statuses_that_assert_absence` (line 154) pins the
  literal frozenset. The rewritten docstring says exactly this — "the guard is [the membership
  test] … this one pins the behaviour" — and both halves are true.
- **N2.** `assert result.pages_crawled >= 1` is in the unreachable-sitemap case, so it can no
  longer be satisfied by `_nothing_measured`. The case still passes.
- **N3.** The AST walk is anchored to `Path(__file__).resolve().parent.parent / "api"`, asserts
  the directory exists, and floors `sites` at 4. `fetch_robots` alone has four return sites, so
  the floor's own justification is true.
- **N4.** §4.51's "writes a bool" is now "writes whatever the preflight established", with the
  correction stated. `crawl.py:937` is that line, `None` is a reachable value there, and the
  card renders it as "Not recorded for this audit".
- **N5.** §4.52's health-score sentence now conditions on a crawl that reached a page and states
  why the empty crawl is unchanged (`compute_impact_health` returns `100, 0` before scoring).

### 5. The new sentences, one at a time

| Sentence | Where | Verdict |
|---|---|---|
| "the 32 lines added above seam B's cut … two independent anchors, both +32" | 44b906e | true: net +32, every hunk above the cut, 959→991 and 1127→1159 |
| "The gate independently diffed old 959-1127 against new 991-1159" | 44b906e | true: reproduced, empty output |
| "27 cases" | 44b906e | true: 27 collected |
| "19 of its first 24 cases … exactly the five true-positive guards" | 44b906e + §4.52:5160 | **false** — see B1 |
| "6967 tests green" (pre-fix mutation) | 44b906e, LEARNINGS | true for the `dd533a6` suite, which gate 37 measured at 6967 passed |
| "§4.51's now-stale 'writes a bool'" and its replacement | §4.51:5014 | true |
| "true only where the crawl reached pages" / the rewritten health sentence | §4.52:5136 | true (`if not page_norm_urls: return 100, 0`) |
| TODO's corrected path and its parenthetical | TODO.md adjacent 1 | true |
| "the six-row table above is a claim about the test file, and one row had no case" | LEARNINGS.md | true |
| "the expectation comes from the same set … the membership is a separate literal pin now" | LEARNINGS.md | true |
| "All five non-blocking notes were fixed rather than carried" | 1eef608 | true |
| "the thirteenth gate in this class and the twelfth rejection" | 1eef608 | not reproducible from the gate files — see observation O3 |

### 6. Code drift between `dd533a6` and `44b906e` (none)

`git diff --name-status dd533a6 44b906e` lists four files and **no `api/` path**:
`LEARNINGS.md`, `TODO.md`, `docs/functional-specification.md`,
`tests/test_discovery_writes_what_it_measured.py`. The two new cases are cases; the three
test-strength fixes are in that same file; the rest is documentation. Nothing else moved.

### 7. Suites

Backend 6970 / 3 skipped / 2 deselected and frontend 437 / 56 files, both exactly the published
figures. `eslint src --quiet` exits 0, so "Build lint gate exit 0" holds.

---

## Findings

### Blocking

**B1 — a figure measured on a 24-case file is published as "its first 24 cases" of a 27-case
file, in two places.**

§4.52 (`docs/functional-specification.md:5160`) and 44b906e's message both say: "Against the
pre-fix tree the file fails 19 of its first 24 cases and passes exactly the five true-positive
guards." (The message's line is a re-wording of the previous message's "fails 19 of 24"; the
number is unchanged, the referent changed.)

Reproduced in a copy of `784dcaa` with HEAD's test file:

- The sentence cannot run as written: pre-fix `robots.py` has no `_ABSENT_STATUSES`, and the test
  module imports it, so collection fails before any case runs. Any execution needs that constant
  declared, which is a concession the sentence does not admit.
- With it declared, the current file gives **21 failed / 6 passed** (27 cases), not 19 of 27.
- The first 24 collected cases give **18 failed / 6 passed**, not 19 of 24. The six that pass are
  collection positions 1 (parsed 200), 2 and 3 (404, 410), **10 (the `_ABSENT_STATUSES`
  membership pin)**, 15 (parsed sitemap) and 16 (reached-and-absent). "Exactly the five
  true-positive guards" is therefore also false: the membership pin, added this round, is a sixth
  pass.
- 19/5 is the **24-case file** — the file as first written. Run `dd533a6`'s version of the test
  file against the same pre-fix code and it gives exactly **19 failed / 5 passed**. The figure
  was right for that artefact and was moved, unchanged, onto a different one — the same shape as
  gate 3's "a right number pinned to the commit before the file changed".

Both places need the same correction. The accurate form is one of:

- "Against the pre-fix code the file fails 21 of 27 cases; the six that pass are the five
  true-positive guards plus the `_ABSENT_STATUSES` membership pin." or
- "The file as first written (24 cases) fails 19 of 24 against the pre-fix tree and passes
  exactly the five true-positive guards." — with the 24-case version named as what was measured.

### Non-blocking observations

- **O1.** §4.52:5169 still says "A test count is not published here", six lines after publishing
  "19 of its first 24 cases". That contradiction predates this round (it followed "fails 19 of
  24" too) but the re-wording kept it. One of the two should go.
- **O2.** 44b906e's "27 cases -- one per robots outcome, the sitemap's three states,
  `_nothing_measured`, the dataclass defaults, a literal pin … and an AST check" does not
  partition the 27 it announces. Under the most generous reading ("one per robots outcome"
  counting the parametrised cases) the inventory names 19; it omits the six
  `TestTheTwoLayersAgree` cases outright, the sitemap's fourth case (a 5xx, the second `None`
  state) and the second SSRF-layer case. "27 cases, including …" would be true; the em-dash
  inventory is not.
- **O3.** "This is the thirteenth gate in this class and the twelfth rejection" (1eef608) is not
  reproducible from `docs/cycles`: the thirteen most recent gate files up to and including the
  gate-37 report (robots-cap 25–32, four panel-discovery, discovery-write-side) contain
  **eleven** REJECTED verdicts — the approvals are robots-cap gate 32 and panel-discovery gate 4.
  Whatever window makes 13/12 correct should be named, or the count dropped. The rest of the
  sentence — "none of them ever on the shipped code" — holds for every gate file read.
- **O4.** The health sentence's precise condition is "the start URL is among the crawled pages",
  because `compute_impact_health` averages over `page_norm_urls` and the `SITEMAP_MISSING` row is
  written against `normalised_start`. A start URL that redirects to a differently stored final
  URL would not be charged. Not reproduced; noted only because the sentence says "at least one
  page" rather than "the start page".

---

## State

- The shipped code is correct on every point this re-gate was asked to attack, and it did not
  change at all between `dd533a6` and `44b906e`. F1 was a real hole, it is closed, and the
  closure is a mutation-killing pin rather than an assertion that happens to be green.
- F2 and F3 are corrected where they were wrong, not merely softened. N1–N5 are fixed and N1's
  replacement sentence is true.
- One published claim added this round is false in both places it appears (B1). Under the
  standing precedent for this class — code approved, a sentence rejected — the verdict is
  **REJECTED**.
- Working tree untouched apart from this report; all mutation and pre-fix work happened in copies
  under `~/.hermes/cache/scratch/gate38/`.
