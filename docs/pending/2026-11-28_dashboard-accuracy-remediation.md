---
title: Dashboard-accuracy remediation programme
status: pending
created: 2026-11-28
author: Claude Opus 5 (review) / Dave (approval)
source_review: CODE-REVIEW-2026-11-28.md (commit b169525)
gate_record: docs/cycles/2026-11-28_b169525-qa-gate.md
---

# Dashboard-accuracy remediation programme

## 1. Purpose and scope

`CODE-REVIEW-2026-11-28.md` verified a set of defects on the crawl-to-dashboard
path. This document is the implementation spec for fixing them, in order, with
the test that proves each fix. **21 are enumerated below** across Phases 1-7;
the review's §8 leads are handled separately in Phase 8, each confirmed before
anything is changed. It also records the bloat and efficiency
measurements taken across the same pass, and — equally load-bearing — records
the three efficiency suspicions that **measurement disproved**, so nobody
"fixes" them later.

This is a remediation spec, not a feature spec. It adds no product capability.
Every item either makes the dashboard agree with the crawled site or removes
code that nothing ships.

**Scope boundary.** Per `CLAUDE.md` this document is the targeted micro-spec
required before implementation. It is written per defect, with per-defect
acceptance criteria, so approving it authorises the phases below and nothing
else. Any defect found *during* implementation that is not listed here gets its
own `docs/pending/` entry — it is not folded in silently.

### Governing principle

> The dashboard's accuracy is the product. A defect is anything that makes the
> dashboard disagree with the real state of the crawled site. A confident wrong
> answer is worse than a crash, because the user acts on it.

Two corollaries decide every judgement call below:

1. **A silent drop and a false clean are the same bug.** "We did not look" must
   never render as "we found nothing".
2. **Almost every defect here biases the dashboard toward "nothing to fix".**
   That is the worst direction for this tool, and it is why these are ordered
   ahead of anything cosmetic.

### The shape of the problem

The defects are not scattered sloppiness. They cluster **one branch down from a
guard the author wrote deliberately**: the zero-image branch is correct and the
NULL-average branch beside it is not; `technical_score` returns `None` for "not
measured" and the column it lands in cannot store `None`; two rescan paths gate
on `_rescan_is_conclusive` and the third does not. The codebase already knows
the rule in each case. It is applied in one place and not in its sibling.

That is why Phase 0 comes first: the two cross-cutting tests below are what stop
this class from recurring, and they are cheaper than the 24 fixes they protect.

---

## 2. Phase 0 — the two tests that must land first

These are not fixes. They are the harness the rest of the programme is verified
against, and each one independently reproduces several Phase 1–3 defects before
any production line changes. **Land these first, red, and watch them go green as
the phases complete.**

### 0.1 Store round-trip assertion, per model field

**File:** `tests/test_store_roundtrip_contract.py` (new)

Three of the verified defects survived because the existing tests assert an
in-memory object against itself and never cross the SQLite boundary. The fix is
a single parametrised test: for each persisted model (`Page`, `Issue`, `Image`,
`Job`, performance records), build an instance with a **distinguishable
non-default value in every field**, save it, read it back, and assert field
equality — including the values the schema's defaults would mask: `0.0`,
`0`, `""`, `False`, and `None`.

```python
# Sentinel discipline: the value must differ from the column default, or the
# test passes on the default and proves nothing (P26).
@pytest.mark.parametrize("field,value", _every_field_of(Image))
async def test_image_field_survives_the_store(store, job, field, value): ...
```

**Acceptance:** the test enumerates fields by reflection over the Pydantic
model, not by a hand-written list, so a new field is covered the day it is
added. A field that genuinely cannot round-trip is named in an explicit
`_KNOWN_UNPERSISTED` set with a comment saying why — an empty set is the goal.

**This test must fail before Phase 1** on: the five `or 100.0` reads, the
`INSERT OR REPLACE` default substitution, and `confidence_label`.

### 0.2 "Exhaust the guard" rule

**File:** `tests/test_not_measured_vs_measured_clean.py` (new)

Wherever the code distinguishes *not measured* from *measured and clean*, assert
**both branches and the boundary**. One test per distinction, named for the
distinction rather than the function:

| Distinction | Not measured must yield | Measured clean must yield |
|---|---|---|
| Image performance, no `file_size_bytes` | `None` / "not measured" | a real score |
| Image technical, no measurable signal | `None` (AF6 already does this) | a real score |
| `image_health_score`, HTML-only scan | `None` | a real average |
| Single-page scan, page unreadable | a non-`complete` status | `complete` |
| Orphan detection unavailable | `status != "ok"` | a real list |
| AI analyser parse failure | an explicit failure flag | real scores |

**Acceptance:** every row has a test asserting the "not measured" side yields a
disclosure value, never a number a user could mistake for a measurement. A
defaulted number on the "not measured" side is a failure (P12/P31).

---

## 3. Phase 1 — score inflation

The highest-severity cluster: six paths that turn missing or worst-case data
into a good score. All six push the dashboard toward "nothing to fix".

| # | Site | Defect | Fix |
|---|---|---|---|
| 1.1 | `api/services/sqlite_store.py:2363-2367` | Five image score fields read with `or 100.0`. The columns are `REAL NOT NULL DEFAULT 100.0`, so `NULL` is impossible — the `or` fires **only on a genuine stored `0.0`**, inverting worst to best. Zero is reachable: `image_analyzer.py:511-521` alt penalties of -50/-30/-20 reach `max(0, …) = 0`. | Read the stored value. Remove the `or 100.0` on all five. |
| 1.2 | `api/services/job_store_base.py:812-816` | The five columns are `NOT NULL DEFAULT 100.0`, which is what makes 1.1 and 1.3 possible and makes "not measured" unrepresentable. | Migrate to nullable with **no default**. `NULL` means not measured; the read path returns `None`; the UI renders the disclosure, not a number. |
| 1.3 | `api/services/sqlite_store.py:1405-1419` | `INSERT OR REPLACE` + `NOT NULL DEFAULT` **silently stores the default for a bound `None`**. Reproduced: `INSERT OR REPLACE with None -> (100.0,)` where a plain `INSERT` raises `IntegrityError`. This defeats the deliberate AF6 fix at `image_analyzer.py:537-544`, which returns `technical_score = None` for "not measured". | Follows from 1.2. Add a regression test that binds `None` and asserts `None` comes back — the test, not the schema comment, is the guard. |
| 1.4 | `api/services/sqlite_store.py:1533` | `avg_score = row[0] if row and row[0] else 100` where the `AVG` is restricted to `WHERE … file_size_bytes IS NOT NULL`. An HTML-only scan yields `NULL` → **100**: a perfect image-health score for a site whose images were never weighed. | Return `None`, matching the zero-image branch at `:1486-1502`, which already does this correctly and cites P2/E7.4b for why. |
| 1.5 | `api/crawler/image_analyzer.py:507` | `perf = 0  # No data = no score` — the adjacent branch at `:537-544` returns `None` for the same condition, with an AF6 comment stating that storing `0` drew "not measured" as "terrible (P31)". The file contradicts itself three lines apart. | Return `None`. Adopt the sibling's rule, and the sibling's comment. |
| 1.6 | `api/crawler/image_analyzer.py:546-568` | `semantic = 100` is a hardcoded placeholder, yet carries its full 0.20 weight in `overall` unconditionally. **`overall` can therefore never fall below 20 regardless of the image.** | Exclude an unmeasured component from the weighted average and renormalise the remaining weights, so `overall` spans the real range. Record in `docs/thresholds.md` at completion. |

**Acceptance criteria for Phase 1**

- A stored `0.0` reads back as `0.0` (test 0.1).
- A stored `None` reads back as `None` through the `INSERT OR REPLACE` path (test 0.1).
- An HTML-only scan reports `image_health_score: None`, and the UI renders a
  disclosure rather than a figure (test 0.2).
- **Monotonicity:** a strictly worse image never scores higher. One property
  test over generated inputs, per `CLAUDE.md`'s scoring-function review rule.
- **Adversarial case:** the worst representable image scores near 0, not 100.
  This is the test that would have caught 1.1 on the day it was written.

---

## 4. Phase 2 — the GSC period bug (the only red test)

`tests/test_performance_fold.py::TestTheGscPathAdoptsItsSiblingsContract::test_both_ingest_paths_report_folded_urls`
fails: `assert [(150, 1500), (150, 1500)] == [(150, 1500)]`. `requirements.txt`
calls this "pre-existing". It is a real product bug, and the duplicate row in
the assertion is the symptom.

**Defect.** `api/routers/gsc.py:318` stamps `period = time.strftime("%Y-%m")` —
the local-time month *of the pull*. Its two siblings at
`api/routers/performance.py:234,308` use `period = bundle.period` — the month
the data *covers*. `performance_ledger` is `PRIMARY KEY (url, period)` with a
correct upsert, so one real month of data lands as **two rows** whenever those
differ, and every per-period aggregate double-counts.

**Compounding.** `api/services/gsc_client.py:134-147` queries a **rolling
30-day window** (`end_date = today`, `start_date = today - days*86400`, with
`days: int = 30` at `gsc.py:301`) and labels it with a single calendar-month
string. A pull on the 10th labels 20 days of the previous month as this one. No
GSC reporting-latency handling exists anywhere in the repo, so the most recent
days in every window are systematically incomplete.

**Fix, in order:**

1. Derive `period` from the data's own coverage, not the clock: adopt the
   sibling contract (`bundle.period`). This alone turns the failing test green.
2. Make the window and the label agree. Either query whole calendar months and
   label them, or keep the rolling window and stop labelling it as a month.
   **Decision required at approval — see §11.**
3. Account for GSC reporting latency explicitly: exclude the trailing days GSC
   has not settled, and disclose the covered range on the surface that shows the
   figure. An incomplete period rendered as a complete one is P12.

**Acceptance:** the named test passes; a second test pulls twice in one calendar
month with data covering a different month and asserts exactly one ledger row
per real month; a third asserts the disclosed coverage range matches the rows.

---

## 5. Phase 3 — parser silent drops

Every item here was **proven by executing `parse_page`**, not by reading it.
Each one makes a real page look clean.

| # | Site | Proven behaviour | Fix |
|---|---|---|---|
| 3.1 | `api/crawler/parser.py:711` | `if "noindex" in content.lower()` — `content="none"` yields `is_indexable: True` (should be `False`). This flag **gates roughly 30 downstream checks**, so one substring match silently disables a third of the catalogue for that page. | Parse the robots directive as a comma-separated token list and match tokens, not substrings. |
| 3.2 | `api/crawler/parser.py:591` | `soup.find("meta", attrs={"name": name})` is case-sensitive: `name="Description"` yields `meta_description: None` — reported as a missing description on a page that has one. | Match the attribute case-insensitively. HTML attribute names are not case-sensitive. |
| 3.3 | `api/crawler/parser.py:607` | `rel=lambda r: r and "canonical" in r` tests list membership case-sensitively: `rel="Canonical"` yields `canonical_url: None`. | Casefold before the membership test. |
| 3.4 | `api/crawler/parser.py` (absent) | **No `<base href>` handling anywhere in `api/`** (grep: zero hits). Proven: `<base href="https://example.org/shop/">` with `href="product/1"` resolves to `https://example.org/landing/product/1` — the wrong URL. Every link, canonical and image URL on such a page is wrong, which fabricates broken links and misses real ones. | Resolve relative URLs against `<base href>` where present, falling back to the page URL. One resolution helper, used by every extractor. |
| 3.5 | `api/crawler/parser.py:2271-2290` | `_extract_date_published` / `_extract_date_modified` inspect only top-level JSON-LD dicts and never flatten `@graph`. Proven on a stock Yoast payload: both return `None` while `schema_types: ['Article']` is found correctly — because `_extract_schema_blocks` **in the same file** flattens `@graph` properly. | Reuse the existing flattening helper. This is P13: one rule, two implementations, one of them wrong. |
| 3.6 | `api/crawler/parser.py:1021` | `log.info("cta_elements_capped", …)` — the module binds `logger` at line 19 and has no `log`. Proven: `NameError: name 'log' is not defined` once a page exceeds `_MAX_CTA_ELEMENTS = 300` (line 942). `engine.py:848-854` catches it, increments `pages_links_unread`, and `continue`s — **the page never reaches `all_pages`**, so a large page is dropped from the crawl by a typo in a log line. | Rename to `logger`. Then add a test that trips the cap, because the cap had no test — which is why a `NameError` on the cap path shipped. |

**Acceptance:** one adversarial test per row, each asserting the *wrong* result
is no longer produced — `content="none"` is not indexable, `name="Description"`
is found, `rel="Canonical"` is found, a `<base href>` page resolves correctly, a
Yoast `@graph` payload yields both dates, and a 301-CTA page reaches
`all_pages`. Per `CLAUDE.md`, a function without an adversarial test is not done.

---

## 6. Phase 4 — scan-status honesty

| # | Site | Defect | Fix |
|---|---|---|---|
| 4.1 | `api/routers/crawl.py:2490-2497` | `_run_single_page_scan` sets `status="complete", pages_crawled=1` **unconditionally** and never reads `check.page_unreadable`, which `crawl.py:378` sets for 401/403/405/429/451. A page the crawler could not read is reported as a successfully scanned page with no issues. Both sibling paths gate on `_rescan_is_conclusive` (`:1818`, `:2152`). | Adopt `_rescan_is_conclusive`. A 429 in particular is transient and must not become a permanent clean result (P1). |
| 4.2 | `api/routers/crawl.py:2857-2864` | `list_jobs_by_domain(domain, limit=2)` returns newest-first and the baseline is picked as "the other job", with **no `started_at < job.started_at` predicate**. Opening an older scan therefore makes a *newer* scan the baseline and **inverts every delta** — improvements render as regressions. | Select the newest job strictly older than the job being viewed. |
| 4.3 | `registry.py:2583` → `crawl.py:179` → consumers | `confidence_label` is produced and carried but **never persisted**: zero occurrences in `job_store_base.py` and `sqlite_store.py` — no column, no write in `_issue_to_row`, no read in `_row_to_issue`. Consumers always receive `None`, so `report_generator.py:1638` never prints its "Evidence:" line and `excel_generator.py:166` emits a blank column. A field computed and never rendered (P25). | Persist it: column, write, read. Test 0.1 covers it thereafter. |

**Acceptance:** an unreadable single-page scan reports a non-`complete` status
and the UI shows why; a comparison opened from an older job shows deltas in the
correct direction (test asserts the sign); `confidence_label` survives the store
round-trip and appears in both the PDF and the Excel column.

---

## 7. Phase 5 — AI analyser fabrication

**Defect.** `api/services/ai_analyzer.py:473-480`, on a parse failure, returns
fabricated mid-range numbers with no failure flag:

```python
return {"description": result_text, "suggested_alt": current_alt,
        "accuracy_score": 50, "quality_score": 50,
        "issues": ["AI_RESPONSE_PARSE_ERROR"], "semantic_score": 50}
```

`AI_RESPONSE_PARSE_ERROR` occurs **exactly once in the repo** — at its own
creation site. It is not in `_CATALOGUE`, so nothing renders it, and the three
50s flow to `crawl.py:3855` and render at `ImageAnalysisPanel.jsx:964` as
measurements. The sibling fallback at `:602-608` handles the identical case
correctly with `"success": False`.

Also `:463-465`: `(data.get("accuracy_score", 0) + data.get("quality_score", 0)) // 2`
yields `0` with no flag when the fields are absent — a fabricated worst score
rather than a fabricated middling one, equally undisclosed.

**Fix.** Adopt the sibling's contract: return `success: False` with a stated
reason and **no scores**. The surface renders "could not analyse", which is what
the global LLM standard in `CLAUDE.md` already requires ("a parse failure
degrades to a stated 'could not analyse', never to a fabricated finding").

**Acceptance:** a test feeding unparseable model output asserts no numeric score
is returned and the surface renders the failure. A test asserting absent fields
do not become `0`.

---

## 8. Phase 6 — SSRF and the sitemap fetch path

Found independently by two reviewers.

**Defect.** `api/routers/utility.py:131,171` use a bare
`async with httpx.AsyncClient() as client:` instead of
`make_ssrf_guarded_client()`, **which already exists** at
`api/crawler/fetcher.py:459`. `robots.py:71` then calls
`client.get(robots_url, timeout=_FETCH_TIMEOUT, follow_redirects=True)` on that
unguarded client, so redirects are followed without the per-hop check
`CLAUDE.md` requires. Child sitemap URLs are re-fetched unchecked at
`sitemap.py:341-342` → `:319`.

**Fix.**

1. Use `make_ssrf_guarded_client()` at both sites. This is a one-line
   substitution per site against a helper the codebase already ships.
2. Pass every child sitemap URL through `is_ssrf_safe()` before fetching it.
3. Add a **cycle/depth guard** to child sitemap recursion. A sitemap index that
   references itself currently recurses without a visited set.
4. Per global rule P5, **fix the class, not the instance**: add a test that
   fails if any `httpx.AsyncClient(` is constructed outside the guarded factory.
   That test is the fix; the two call sites are just today's violations.

**Acceptance:** the class-level test above; a redirect to a private IP is
refused on the hop, not just at the start; a self-referencing sitemap index
terminates.

---

## 9. Phase 7 — dead UI contracts

Three request/response mismatches, each of which makes a shipped feature do
nothing. All four rows of the table in §10 are the `CLAUDE.md`-required
integration tests, and **each must be written and passing before the
corresponding frontend or backend line changes.**

| # | Defect |
|---|---|
| 7.1 | `api/routers/crawl.py:1583` caps `limit` at `le=100`; `frontend/src/components/ByPagePanel.jsx:10` requests `limit: 200`. Result: 422 → `.catch(() => setData({ pages: [] }))` → **"no crawled pages" on the By Page tab for every job.** The catch-all turns a contract violation into a plausible empty state, which is why this shipped. |
| 7.2 | `frontend/src/api.js` sends `broken_url` to `POST /api/fixes/mark-broken-link-fixed`, which requires `target_url`; and `link_href` to `POST /api/fixes/mark-anchor-fixed`, which requires `anchor_href`. Both 422. **"Mark as fixed" does nothing in the UI.** |
| 7.3 | `api/routers/orphaned_media_router.py:82` returns `{"orphaned": [...], "count": N, "coverage": {...}}`; `CategoryPanel.jsx:289` and `ImageAnalysisPanel.jsx:279` read `orphanedMedia.orphaned_media.map(...)`. `OrphanedImagesPanel.jsx:107` has the same wrong key but is guarded with `|| []`, so it silently shows nothing instead of throwing. |

**Fix.** Decide the contract per endpoint, write the integration test, then
change exactly one side. For 7.1, raising the cap and lowering the request are
both defensible — **decision required at approval, see §11.** For 7.2 and 7.3
the server's names are the documented ones; the frontend moves.

**Also fix the mechanism, not just the three instances.** `.catch(() => setData({ pages: [] }))`
converting a 422 into an empty state is why all three survived. Replace
blanket catch-alls on these paths with an explicit error state, per
`CLAUDE.md`'s React rule ("explicit loading/error states for every API call").
A UI that cannot tell "no data" from "the request was rejected" will hide the
next one of these too.

---

## 10. API endpoint contract table (required by CLAUDE.md)

Every test below must be written and passing **before** the code it covers changes.

| Endpoint | Frontend expects | Test name | Status |
|---|---|---|---|
| `GET /api/crawl/{job_id}/pages` | serves the page size `ByPagePanel` actually requests; never 422 for an in-range UI call | `test_pages_endpoint_serves_the_limit_the_ui_requests` | Pending |
| `POST /api/fixes/mark-broken-link-fixed` | the field name `api.js` sends is the field the model requires | `test_mark_broken_link_fixed_accepts_the_ui_payload` | Pending |
| `POST /api/fixes/mark-anchor-fixed` | ditto, for the anchor field | `test_mark_anchor_fixed_accepts_the_ui_payload` | Pending |
| `GET /api/fixes/orphaned-media/{job_id}` | the list key the panels read, plus `count` and `coverage` | `test_orphaned_media_response_key_matches_the_panels` | Pending |
| `GET /api/crawl/{job_id}/results` | `confidence_label` non-`None` for a scored issue | `test_results_issues_carry_confidence_label` | Pending |
| `GET /api/crawl/{job_id}/images` | score fields reflect stored values; a stored `0.0` is not served as `100.0` | `test_images_endpoint_serves_stored_scores_not_defaults` | Pending |
| `GET /api/crawl/{job_id}/images/summary` | `image_health_score` is `None`, not `100`, on an HTML-only scan | `test_image_summary_discloses_unmeasured_health` | Pending |
| `POST /api/crawl/scan-page` | a non-`complete` status when the page was unreadable | `test_scan_page_does_not_report_complete_for_unreadable` | Pending |
| `GET /api/crawl/{job_id}/comparison` | deltas signed relative to the older scan, whichever job is open | `test_comparison_baseline_is_always_the_older_scan` | Pending |
| `POST /api/crawl/{job_id}/images/analyze-ai` | a parse failure returns a failure flag and **no** scores | `test_ai_image_analysis_parse_failure_returns_no_scores` | Pending |

---

## 11. Decisions required at approval

Three items cannot be settled without the product owner, and each changes what
gets built. **Everything else in this spec proceeds without further input.**

1. **GSC window semantics (§4.2).** Query whole calendar months and label them,
   or keep the rolling 30-day window and relabel it as a range? The first
   matches the `period` column's meaning; the second preserves today's freshness.
   *Recommendation: whole calendar months,* because the column is a primary key
   component and a month label on a rolling window cannot be made honest.
2. **Page-size contract (§9, 7.1).** Raise the API cap to 200, or lower the UI
   request to 100? *Recommendation: lower the UI request to 100* and paginate —
   the cap exists to bound response size, and a 200-row page is a UI choice, not
   a data requirement. This touches how the By Page tab pages through results,
   so under `CLAUDE.md`'s GUI rule it needs explicit sign-off.
3. **`overall` renormalisation (§3, 1.6).** Removing the `semantic = 100`
   placeholder from the weighted average **changes every image's overall score**.
   Existing stored scores become incomparable to new ones. Recompute on the next
   scan and disclose the change, or version the score? *Recommendation:
   recompute and disclose* — the old numbers were inflated by a placeholder and
   are not worth preserving. New bounds go to `docs/thresholds.md` at completion.

---

## 12. Bloat and efficiency: what was measured

The review pass measured the codebase rather than estimating it. The headline:
**69k lines of production code is not the problem; its distribution is.**

### 12.1 Where the lines are

| Bucket | Lines | Note |
|---|---|---|
| `api/` | 46,077 | services 21,685 · crawler 13,628 · routers 9,484 · models 884 |
| `frontend/src/` | 22,832 | |
| **Production total** | **68,909** | |
| `tests/` | 55,753 | **45% of the 124,662-line repo** |

All git-tracked. `archive/`, `scratch/`, `node_modules/`, `venv/` and `logs/`
contain **zero tracked files** — there is no junk bloat to delete. The earlier
"125K lines" figure was wrong because it counted tests as production code; the
corrected split is above.

### 12.2 The real finding: concentration, not bulk

- **Ten files hold 20,569 lines — 45% of the backend in 8% of its 129 files:**
  `crawl.py` 4,046 · `registry.py` 2,614 (data) · `parser.py` 2,568 ·
  `sqlite_store.py` 2,374 · `engine.py` 2,287 · `issue_help_data.py` 2,222
  (generated) · `report_generator.py` 1,732 · `issue_checker.py` 939 ·
  `cross_page.py` 895 · `job_store_base.py` 892.
- **52 functions exceed 100 lines and total 10,475 lines** — 23% of the backend
  in 5.5% of its 953 functions. Four exceed 300 lines:
  `run_crawl` **1,465** (`engine.py:435`), `check_page` **633**
  (`issue_checker.py:307`), `generate_pdf_report` **623**
  (`report_generator.py:1110`), `generate_excel_report` **517**
  (`excel_generator.py:10`).

This is the mechanism behind the defects, not a separate problem. `run_crawl` at
1,465 lines is where the single-page status bug hides in plain sight next to two
correct siblings; `parser.py` at 2,568 lines is where one `@graph` flattener is
correct and another is not. **A 1,465-line function cannot be reviewed, so its
branches are not.**

- **Duplication:** 85 distinct 8-line blocks repeated, 182 occurrences.
  Concentrated in two places: the four fix routers
  (`heading_router.py` / `image_router.py` / `link_router.py` / `title_router.py`)
  share an identical 4-way preamble, and the three AI providers
  (`providers/base.py` / `gemini.py` / `openai.py`) share a 3-way block.
- **Dead code: 429 lines in 22 functions.** Nine are referenced nowhere at all
  (`_fetch_image_full` 61 and `_get_wp_image_metadata` 70 in `engine.py`;
  `get_wp_post_cache`/`save_wp_post_cache` — an entire cache layer nothing
  calls; `_row_to_link`, `validate_batch`, `delete_media`, `_int`, `_float`).
  Thirteen are referenced **only by their own tests** and by no product path
  (`bulk_optimize`, `suggest_seo_keyword`, `extract_gps_coordinates`,
  `cleanup_expired_jobs`, `get_batch`, `cleanup_old_batches`, and others) — those
  tests pass while proving nothing about shipped behaviour.

For 69k lines, 429 lines of dead code is very little. **The repo is not padded;
it is lumpy.**

### 12.3 Efficiency

One real item, and it is minor: a URL linked from *N* pages is appended to the
crawl frontier *N* times (`engine.py:993-1007`) and deduplicated only on dequeue
(`engine.py:722`). There are **no duplicate fetches** — the `visited` check is
correct — so the cost is queue growth of order pages × average nav links. For a
500-page site that is tens of thousands of tuples: a wart, not a defect. A
`queued` set alongside `visited` fixes it in two lines. **Low priority; it
affects no number on the dashboard.**

### 12.4 Three suspicions that measurement disproved — do not "fix" these

Recorded so they are not re-raised:

1. **`_find_stacked_links` is not quadratic.** It looked it — two
   `body.find_all(True)` sweeps with a predicate per element. Timed across
   126→2,001 elements it is **linear at ~11 µs/element** (22 ms at 2,000
   elements). Leave it alone.
2. **The store has no N+1 pattern.** All six `await … execute()` calls inside
   loops in `sqlite_store.py` are one-time `ALTER TABLE` schema migrations
   (`:107, :149, :169, :186, :206`) plus the dead `cleanup_expired_jobs`
   (`:1055`). No per-row query on any read path.
3. **The export surfaces do not drift on info-tier filtering.** All four
   (`export_csv_full`, `export_csv_category`, `export_pdf_report`,
   `export_excel_report`) apply it — the CSVs via
   `_filter_issue_models_for_info_detail`, the PDF and Excel inside their
   generators via `by_category_scored` / `excluded_at_level`. The code is
   deliberately correct and carries `F1` and `P5.2/P16` comments explaining why.
   This is **verified good**; changing it would introduce the drift it prevents.

### 12.5 What to do about the bloat, and what not to

**Do not** start a refactor programme. Decomposing `run_crawl` is a
multi-thousand-line change to the single most defect-dense path in the product,
and doing it *before* Phase 0's tests exist would mean refactoring without a
safety net — the one way to turn a known defect list into an unknown one.

Proposed sequence, in this order:

| Step | Action | Cost | When |
|---|---|---|---|
| B1 | Delete the 9 never-referenced functions (**-429 lines** with B2) | Low | With Phase 1 |
| B2 | For the 13 test-only functions: delete each one *and its test*, or wire it to the product path it was written for. Decide per function — a test that exercises unreachable code is worse than no test, because it reads as coverage. | Low | With Phase 1 |
| B3 | Extract the 4-way fix-router preamble and the 3-way provider block into shared helpers | Low | With Phase 7 |
| B4 | Decompose `run_crawl` (1,465) and `check_page` (633) along the seams Phase 0's tests pin down — **only after** those tests are green | High | After Phases 0–4 |
| B5 | Decompose `generate_pdf_report` (623) and `generate_excel_report` (517) | Medium | After B4 |

B1–B3 are safe now and remove real weight. **B4 is the one that matters** —
it is where the defect density is — and it is explicitly gated on Phase 0,
because a test suite that asserts objects against themselves cannot protect a
refactor of the crawl loop.

A note on the test suite: 55,753 lines is not obviously too many for this
product, but Phase 0 exists because **volume is not coverage**. Three verified
defects survived a suite of 5,595 tests (5,593 passing, 1 failing, 1 skipped)
by never crossing the SQLite boundary, and thirteen functions have tests but no
caller. Both Phase 0 tests are small and
reflective, and they are worth more than their line count suggests.

---

## 13. Execution order and per-item completion

```
Phase 0  tests only, land red                    ← first, non-negotiable
Phase 1  score inflation            (6 defects)  + B1, B2
Phase 2  GSC period                 (1 defect, turns the red test green)
Phase 3  parser silent drops        (6 defects)
Phase 4  scan-status honesty        (3 defects)
Phase 5  AI analyser fabrication    (1 defect)
Phase 6  SSRF + sitemap cycle       (1 defect + class guard)
Phase 7  dead UI contracts          (3 defects) + B3
Phase 8  the review's §8 leads — confirm each before fixing; any that
         survives confirmation gets its own docs/pending/ entry
         ── COMPLETE 2026-11-30. All seven items shipped in the order §12
            set (1, 5, 2, 7, 4, 3, 6) and folded into §4.27 and
            §4.33-§4.42 of the functional specification. Its spec,
            docs/pending/2026-11-29_phase8-confirmed-leads.md, is deleted;
            its §10 (refuted leads — do not "fix" these) now lives in
            TODO.md and its §11 (why seventeen confirmed defects were all
            green) in LEARNINGS.md, because both outlive the spec.
Phase 9  B4, B5 decomposition               ← next
```

Per `CLAUDE.md`'s per-item completion workflow, **each phase** ends with:

1. The approved portion of this spec folded into
   `docs/functional-specification.md`, and any new numeric bound added to
   `docs/thresholds.md` (1.6 and 2.3 will add bounds).
2. `docs/issue-codes.md` regenerated if `_CATALOGUE` changed.
3. `PLAN-V4.0.md` updated where a phase ships user-facing behaviour.
4. A `LEARNINGS.md` fix-log entry per real bug fixed.
5. The `chdp` gate, then `git push origin main`.

This pending file is deleted when the last phase folds in.

## 14. What this spec does not do

- No new product capability, no new issue codes, no GUI structure or navigation
  changes (`CLAUDE.md` forbids the latter without explicit instruction; §11.2 is
  flagged for sign-off precisely because it touches paging behaviour).
- No WP URL changes and no automated image-link updates — both forbidden.
- No change to `docs/functional-specification.md` or `docs/thresholds.md` before
  per-item completion.
- No change to the info-tier filtering, the catalogue parity guards, the
  disclosure fields (`images_seen_total` / `images_collected`,
  `orphan_detection.status`, `checks_not_run`, the PDF Caveats section), or the
  React hook ordering. All verified correct; §12.4 says why.
