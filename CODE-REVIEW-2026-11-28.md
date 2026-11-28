# Critical review — TalkingToad, 2026-11-28

**Mandate:** the dashboard's accuracy is the product. A defect is anything that makes the
dashboard disagree with the real state of the crawled site — whether it hides a real
problem, invents one, or shows a number that doesn't reconcile. Crashes are secondary;
a confident wrong answer is worse than an error message.

**Method:** six parallel read-only reviewers over engine/fetcher, checkers/registry,
store/models, routers, frontend, and parser. **Every finding below was then verified
against the code by hand**; the ones marked **PROVEN** were additionally reproduced by
executing the code. Reviewer claims I could not independently confirm are segregated in
§8 rather than mixed in with the rest.

**Baseline:** `./venv/bin/python -m pytest tests/ -q` → **1 failed, 5593 passed, 1 skipped**
in 157s. The failure is real and is finding **3.1** below.

---

## 1. Verdict

The codebase is *better* than its bug list suggests. It has an unusual and genuinely good
discipline: it repeatedly distinguishes "we did not look" from "we looked and found
nothing" — `images_seen_total`/`images_collected`, `info_scored`/`info_excluded`,
`orphan_detection.status`, `checks_not_run`, the PDF's always-rendered Caveats section
whose docstring says a data gap "can never read as a clean bill of health". The P1–P44
vocabulary in `LEARNINGS.md` is applied in real comments at real call sites.

**The defects cluster at the next branch down from each of those guards.** The pattern,
stated once because it explains two-thirds of this report:

> A guard was written for the case the author was thinking about, and the sibling case —
> the second ingest path, the second score field, the second exception site, the
> images-exist-but-unmeasured branch — was left behind. Each one renders identically to
> a clean result.

The most serious consequence is directional: **almost every defect below biases the
dashboard toward "nothing to fix."** That is the worst possible direction for this tool.
A user acting on today's dashboard would under-fix their site, and the three image score
paths plus the AI fallback can combine to show a perfect score for a page that was never
measured at all.

Priority order: §2 (scores that read as perfect when nothing was measured) → §3
(numbers that disagree) → §4 (checks that silently cannot fire) → §5 (dead UI) → §6
(security) → §7 (structure).

---

## 2. The dashboard reports "fine" when nothing was measured

This class is first because it is the most damaging and the most certain.

### 2.1 — A real score of 0 is read back from the database as 100 — **VERIFIED**
`api/services/sqlite_store.py:2363-2367`
```python
performance_score   = row.get("performance_score")   or 100.0,
accessibility_score = row.get("accessibility_score") or 100.0,
semantic_score      = row.get("semantic_score")      or 100.0,
technical_score     = row.get("technical_score")     or 100.0,
overall_score       = row.get("overall_score")       or 100.0,
```
`0.0` is falsy. The columns are `REAL NOT NULL DEFAULT 100.0`
(`job_store_base.py:812-816`), so NULL cannot occur — **the `or` branch fires only on a
genuine, stored zero.** It has no upside and exactly one effect: it inverts the worst
measurement into the best.

Zero is reachable. `image_analyzer.py:511-521`: `IMG_ALT_MISSING`(-50) +
`IMG_ALT_MISUSED`(-30) + `IMG_ALT_GENERIC`(-20) = -100 → `access = max(0, …) = 0`.
Likewise `perf`: OVERSIZED(30)+SLOW_LOAD(25)+POOR_COMPRESSION(20)+OVERSCALED(15)+
FORMAT_LEGACY(10) = 100 → 0.

**Dashboard effect:** the single most inaccessible image on the site displays
"Accessibility 100" as a full green bar. The operator fixes nothing.

**Fix:** `row.get(x) if row.get(x) is not None else 100.0`, and make the fields
`float | None` in `api/models/image.py`. Add a store round-trip test asserting a stored
`0.0` survives — the existing tests build `ImageInfo` in memory and never round-trip.

### 2.2 — `INSERT OR REPLACE` silently converts "not measured" into a perfect 100 — **PROVEN**
`api/services/sqlite_store.py:1405-1419` with `job_store_base.py:815`

`image_analyzer.py:537-544` deliberately returns `technical_score = None` to mean "not
measured", with a spec reference (AF6) and a comment stating that storing `0.0` made the
UI draw "not measured" as "terrible (P31)". The write path defeats it. Reproduced:

```
INSERT OR REPLACE with None -> (100.0,)        # NOT NULL DEFAULT 100.0 column
plain INSERT with None      -> IntegrityError: NOT NULL constraint failed
```

SQLite's `REPLACE` conflict resolution substitutes the column default for a NULL in a
NOT NULL column. So AF6's honest `None` becomes **100.0** — the opposite lie from the one
AF6 was written to fix, and worse, because it tells the user there is nothing to fix.
`ImageAnalysisPanel.jsx`'s `technical_score === null → "not measured"` guard is therefore
dead code it can never reach.

**Fix:** make the column nullable, or map `None` explicitly before binding. Round-trip
test required.

### 2.3 — Image Health Score is 100 when images exist but none were measured — **VERIFIED**
`api/services/sqlite_store.py:1533`
```python
avg_score = row[0] if row and row[0] else 100
```
The AVG above it is restricted to `WHERE … file_size_bytes IS NOT NULL`. On an HTML-only
scan (the normal case — sizes come only from HEAD or a full fetch) that AVG is NULL, and
the score becomes **100**. A true average of exactly 0.0 also becomes 100.

The zero-image branch 40 lines above gets this exactly right, and says why:
```python
# P2: with nothing measured there is no score to report. 100 here
# would read as "your images are perfect" (E7.4b).
"image_health_score": None,
```
Same discipline, one branch missed. It surfaces as a green "100%" in
`ImageAnalysisPanel.jsx:577` and as "Image Health Score 100%" in toad-green in
`report_generator.py:1474`.

**Fix:** `if row and row[0] is not None else None`, returning `None` as the zero-image
branch does.

### 2.4 — A 20%-weighted score component is a hardcoded constant — **VERIFIED**
`api/crawler/image_analyzer.py:546-568`
```python
# Semantic score - defaults to 100 (placeholder for AI analysis)
semantic = 100
...
weights.append(0.20)  # Semantic always included (100 by default)
scores.append(semantic)
```
Every image's `overall_score` includes a 20%-weighted perfect 100 that measures nothing,
so on a site with no AI analysis the overall score can never fall below 20 and is
inflated by ~20 points throughout. This is P7 (a score high for the wrong reason) and P12
(a default rendered as a measurement) in the headline number of the Images tab.

**Fix:** exclude semantic from the weighted set unless AI analysis actually ran, exactly
as `has_perf_data` / `has_tech_data` already gate their components.

### 2.5 — "No data" scored as 0 in one branch and `None` in its sibling — **VERIFIED**
`api/crawler/image_analyzer.py:507` vs `:537-544`
```python
else:
    perf = 0  # No data = no score
```
...and six lines later, for the identical situation:
```python
# AF6: None, not 0. Dimensions are never collected on a HEAD-only scan,
# so every image stored technical_score 0.0 and the UI drew an empty
# bar — "not measured" rendered as "terrible" (P31 …)
tech = None
```
The AF6 fix was applied to one of two adjacent branches. `performance_score` still
reports unmeasured as 0. Combined with 2.1 it is then read back as 100 — two bugs
compounding into a third, different wrong answer.

**Fix:** `perf = None` when `has_perf_data` is False (it is already excluded from the
weighted overall), plus the 2.1 fix so `None` survives the round trip.

### 2.6 — The AI analyzer fabricates scores on a parse failure — **VERIFIED**
`api/services/ai_analyzer.py:473-480`
```python
# Fallback if AI doesn't return valid JSON.
return {
    "description": result_text,
    "suggested_alt": current_alt,
    "accuracy_score": 50,
    "quality_score": 50,
    "issues": ["AI_RESPONSE_PARSE_ERROR"],
    "semantic_score": 50,
}
```
Three invented numbers presented as measurements, with **no failure flag**. They flow to
`image.semantic_score` (`crawl.py:3855`) and render as "Accuracy: 50/100" in
`ImageAnalysisPanel.jsx:964`. This breaks CLAUDE.md rule #1 ("Never fabricate… record an
honest failure status and write nothing") and the stated LLM standard ("a parse failure
degrades to a stated 'could not analyse', never to a fabricated finding").

Two aggravating details:
- `AI_RESPONSE_PARSE_ERROR` occurs **exactly once in the whole repo** — at the line that
  creates it. It is not in `_CATALOGUE`, nothing reads it, no test mentions it. The only
  honest signal is discarded.
- The sibling fallback in the same file (`:602-608`) handles the identical case correctly
  with `"success": False, "error": "Failed to parse AI response"`. Two conventions for
  one situation, 120 lines apart (P13).

Separately, `:463-465` — `data.get("accuracy_score", 0) + data.get("quality_score", 0)) // 2`
— means valid JSON that omits those fields yields `semantic_score = 0` with no flag at all.

**Fix:** return the sibling's shape (`success: False`, no scores) and have every consumer
render "could not analyse". Delete the invented 50s.

### 2.7 — A page that was never read is saved as a complete, clean scan — **VERIFIED**
`api/routers/crawl.py:2490-2497`

`_fetch_and_check_page` sets `page_unreadable=True` for 401/403/405/429/451
(`crawl.py:378`). `_run_single_page_scan` never reads it, and ends with:
```python
await store.update_job(job_id, status="complete", pages_crawled=1, pages_total=1, …)
```
`get_summary` then yields `total_issues: 0` and a ~100 health score for a page the
crawler was locked out of. The two sibling paths both gate on `_rescan_is_conclusive`
(`:1818`, `:2152`) for precisely this reason; this third front end was missed (P16).

**Fix:** gate on `_rescan_is_conclusive(status_code)`, set a non-clean status, and return
the same caveat text `rescan_url` already uses.

---

## 3. Numbers that don't reconcile

### 3.1 — The two performance ingest paths disagree on what month the data is — **VERIFIED, and this is the failing test**
`api/routers/gsc.py:318` vs `api/routers/performance.py:234,308`

```python
# gsc.py — the month the pull HAPPENED, in local time
period = time.strftime("%Y-%m")

# performance.py — the month the data COVERS
period = bundle.period
```
`performance_ledger` is keyed `PRIMARY KEY (url, period)` with a correct upsert, so the
same month ingested by both paths lands as **two rows under two period keys**. That is
the live failure:
```
tests/test_performance_fold.py::TestTheGscPathAdoptsItsSiblingsContract
  ::test_both_ingest_paths_report_folded_urls
AssertionError: assert [(150, 1500), (150, 1500)] == [(150, 1500)]
```
The fold itself works on both paths — both rows carry the correct folded 150/1500. The
test class name states the contract (`…AdoptsItsSiblingsContract`, "the P16 guard"); the
GSC path has not adopted it. **The test is right and the code is wrong.**

It gets worse on inspection. `gsc_client.py:134-147` queries a **rolling 30-day window**
ending today:
```python
end_date   = time.strftime("%Y-%m-%d")
start_date = time.strftime("%Y-%m-%d", time.localtime(time.time() - days * 86400))
```
That window straddles two calendar months in almost every case, and the result is then
stamped with a single calendar-month label. So:
- The row is **never actually one calendar month**, for any value of `days`.
- Pull last month's data on the 2nd (the normal workflow) and it is filed under *this*
  month.
- Two pulls in the same month overwrite each other, so "November" means "whenever you
  last pulled", over a different 30-day window each time. The comparison endpoint then
  reports deltas that are an artifact of pull timing, not of the site.
- `end_date = today` ignores GSC's ~2-3 day reporting latency, so every pull dilutes the
  window with 2-3 incomplete days, biasing clicks and impressions **consistently down**.
- `time.strftime`/`time.localtime` are local time, while the schema comment states every
  other timestamp column is ISO 8601 UTC.

**Fix:** derive `period` (and the window) from the actual query range, align the window to
calendar-month boundaries, end it at `today - 3 days`, and use UTC. One shared
period-derivation helper for both paths.

### 3.2 — Opening any older scan inverts every delta on the comparison card — **VERIFIED**
`api/routers/crawl.py:2857-2864`
```python
previous_jobs = await store.list_jobs_by_domain(domain, limit=2)   # newest first
previous = [j for j in previous_jobs if j.job_id != job_id]
prev_job = previous[0]
```
There is no `started_at < job.started_at` predicate. With scans A(Sep 1), B(Sep 8),
C(Sep 15), opening A gives `previous = C`, and the card prints `C → A` with the sign of
`A − C`. **A site that got worse reads as an improvement.**

Secondary: the domain match is `target_url LIKE '%' || netloc || '%'`, so a job crawled as
`www.site.ca` finds no previous scan of `site.ca` while the reverse matches both.

**Fix:** filter to `started_at < job.started_at` before taking `[0]`, and raise the limit.

### 3.3 — `confidence_label` is computed, carried, and then never stored — **VERIFIED**
`confidence_label` has **zero occurrences** in `job_store_base.py` and `sqlite_store.py`:
no column, no write in `_issue_to_row`, no read in `_row_to_issue`. It *is* produced
(`registry.py:2583`) and deliberately carried across the bridge (`crawl.py:179`, whose
comment says it must not be "silently dropped at the bridge").

Every consumer reads from the store, so it is always `None`:
- `report_generator.py:1638` — `if first.confidence_label:` is never true, so the PDF's
  "Evidence: …" line never prints.
- `excel_generator.py:166` — the AI Readiness sheet's Confidence column is blank for
  every row.
- The frontend evidence pill never renders.

The whole evidence-tier presentation layer is dark. Existing tests build `Issue` objects
in memory and never round-trip through the store, so they stay green over the gap (P26).

**Fix:** add `confidence_label TEXT` to the schema and the migration list, write and read
it, and add a round-trip assertion.

### 3.4 — Category tabs show the first 50 issues and compute their own totals from that slice
`frontend/src/components/CategoryPanel.jsx:54,126-137,426`

`/results/{category}` paginates at `limit=50` and returns the true
`pagination.total_issues`; `CategoryPanel` never sends a page and never reads
`pagination`. On a site with 400 metadata issues the Summary tile says 400 while the tab's
group counts sum to 50 — "Title Too Long — 12 Affected Pages" when 112 pages are
affected — and issues 51+ are unreachable in the UI. Same pattern in
`AIReadinessPanel.jsx:108` (limit 50) and `SeverityPanel.jsx:18` (limit 100).

**Fix:** render `pagination.total_issues` as the authoritative count, add a pager, and
show "showing X of Y" whenever the slice is short.

---

## 4. Checks that silently cannot fire

Each of these renders identically to a passing page. All four marked PROVEN were
reproduced by executing the parser.

### 4.1 — `<meta name="robots" content="none">` reads as indexable — **PROVEN**
`api/crawler/parser.py:711` — `if "noindex" in content.lower()`. `none` is the
spec-legal shorthand for `noindex,nofollow` and contains no "noindex" substring.
```
robots content='none' -> is_indexable: True   (expected False)
```
`is_indexable` gates roughly 30 checks, so a deliberately de-indexed page is filled with
SEO advice the owner opted out of, and `NOINDEX_META` never fires.

### 4.2 — `name="Description"` and `rel="Canonical"` are matched case-sensitively — **PROVEN**
`api/crawler/parser.py:591` (`attrs={"name": name}`) and `:607`
(`rel=lambda r: r and "canonical" in r` — a case-sensitive list-membership test).
```
meta name='Description' -> meta_description: None   (expected the text)
rel='Canonical'         -> canonical_url:   None   (expected the URL)
```
HTML keyword values are case-insensitive. **Every page of such a site reports
`META_DESC_MISSING` and `CANONICAL_MISSING` falsely.** The same file already lowercases
for `robots` (:705), `viewport` (:764) and favicon `rel` (:757) — these three were missed.

### 4.3 — `<base href>` is ignored entirely — **PROVEN**
No `<base>` handling exists anywhere in `api/` (grep: zero hits). All resolution is
`urljoin(page_url, href)`.
```
<base href="https://example.org/shop/"> + href="product/1"
  -> https://example.org/landing/product/1   (expected .../shop/product/1)
```
Every relative link, canonical and image URL on such a page resolves to a URL that does
not exist → **false broken-link findings for links that work in a browser**, the crawl
frontier is seeded with non-existent URLs, and the real pages are never visited.

### 4.4 — Yoast/RankMath `@graph` dates are invisible — **PROVEN**
`api/crawler/parser.py:2271-2290` inspects only top-level JSON-LD dicts, with no `@graph`
flattening — while `_extract_schema_types` and `_extract_schema_blocks` both flatten it
correctly. Same file, same data, two traversals, one incomplete (P13).
```
Yoast @graph article:
  date_published : None        (expected 2024-01-02)
  date_modified  : None        (expected 2025-06-01)
  schema_types   : ['Article'] <- @graph IS flattened here
```
`@graph` is the dominant WordPress SEO output, so `DATE_PUBLISHED_MISSING` /
`DATE_MODIFIED_MISSING` fire on **every article that does declare its dates**, and the
content-staleness check returns None and silently never evaluates.

**Fix for 4.1–4.4:** all four are small and independent. Build the date/author extractors
on the already-flattened `_extract_schema_blocks` output so there is one JSON-LD traversal
in the module.

### 4.5 — A page with >300 CTA elements is dropped from the crawl — **PROVEN**
`api/crawler/parser.py:1021` calls `log.info(...)`; the module binds `logger` (line 19)
and **has no `log` attribute at all** (confirmed at runtime). Reproduced:
```
*** NameError RAISED: name 'log' is not defined
```
It fires only when the 300 cap is hit, so it is invisible until a real mega-menu or
listing page is crawled. `engine.py:848-854` then catches it, increments
`pages_links_unread`, and `continue`s — **the page never reaches `all_pages`**: no row, no
findings, no "could not read" status. Its outbound links are never read either, so pages
it alone links to are subsequently reported as `ORPHAN_PAGE`.

One-character fix (`log` → `logger`), plus a test with 301 CTAs.

*Note:* engine.py's 32 `log.*` calls are **fine** — `run_crawl` binds
`log = logging.LoggerAdapter(logger, …)` at `engine.py:466`. Only parser.py is affected.

### 4.6 — `lstrip("www.")` mangles hostnames — **VERIFIED**
`api/crawler/checkers/ai_readiness.py:358,369`. `str.lstrip` takes a character *set*:
```
"www.wwf.ca".lstrip("www.")  -> 'f.ca'
"walmart.com".lstrip("www.") -> 'almart.com'
correct removeprefix         -> 'wwf.ca'
```
Two sibling files do it correctly (`link_classifier.py:67-68`,
`issue_checker.py:154,160`). Three implementations of one rule, one broken — external
citations whose mangled host collides with the page's mangled host are counted as
internal and dropped.

### 4.7 — `_ATTRIBUTION_RE` has no word boundaries — **VERIFIED**
`api/crawler/checkers/ai_readiness.py:375-378`
```python
r'(?:according\s+to|says?|said|stated|noted|wrote|reports?|"[^"]{10,200}"\s*—)'
```
No `\b` anchors, unlike its siblings `_STAT_RE` and `_CLAIM_RE`. `says` matches inside
**essays**, `stated` inside **understated**, `noted` inside **denoted**, `report` inside
**reporters**. One such ordinary word suppresses `QUOTATIONS_MISSING` on a page with zero
quotations and zero attributions.

### 4.8 — `SITEMAP_MISSING` is counted but never charged
`api/crawler/engine.py:596-606` hand-builds the `Issue` dataclass instead of calling
`make_issue`, so it is stored with `impact=0`, `page_url=NULL` and an empty
`human_description`, despite the registry declaring it `(2, 2)` with a full spec. The
scoring query filters `page_url IS NOT NULL` and By Page is a `LEFT JOIN` from
`crawled_pages`, so the site has a missing sitemap, the tile counts 1, and **the health
score is unchanged**. Its `info_tier` is also derived from the stored `0` rather than the
catalogue's `2`, so it is wrongly hidden at `info_detail=notable`.

**Fix:** use `make_issue`, and add an architecture test asserting every issue reaching
`save_issues` has an impact matching `_ISSUE_SCORING[code]`.

### 4.9 — Seven checks swallow their exceptions and emit nothing
`issue_checker.py:577,799,856,869,890`; `ai_readiness.py:194`; `cross_page.py:675`.
Each is `except Exception: logger.warning(...)` with no state recorded, so one malformed
JSON-LD block or one bad `config/entity_values` load removes up to a dozen codes from the
audit while the page still renders as fully assessed. The registry already has the right
primitive (`CHECKS_NOT_RUN_REASON`), but it covers only `needs_full_crawl`, not runtime
failure.

**Fix:** collect failed check names on the page record and surface them through the same
disclosure path, so a swallowed exception cannot read as a clean result.

---

## 5. Dead and broken UI

### 5.1 — The By Page tab is empty for every job — **VERIFIED**
`api/routers/crawl.py:1583` declares `limit: int = Query(50, ge=1, le=100)`;
`frontend/src/components/ByPagePanel.jsx:10` requests `getPages(jobId, { limit: 200 })`.
FastAPI rejects it 422, `checkResponse` throws, and
`.catch(() => setData({ pages: [] }))` renders **"this site has no crawled pages."**

No backend test exercises `limit > 100` and the frontend test mocks a 200 response, so
both suites stay green over a tab that cannot work.

### 5.2 — "Mark as Fixed" is rejected by the server, silently — **VERIFIED**
`frontend/src/api.js:956-981` sends `broken_url` and `link_href`;
`api/routers/link_router.py:68-76` requires `target_url` and `anchor_href`. Every request
is a 422. In `CategoryPanel.jsx:99-106` the failure is only `console.error`'d and the code
then commits an empty set, so the button returns from "Marking…" to "Mark All as Fixed"
**with no error and nothing marked** — the operator believes the links were cleared.

### 5.3 — The orphaned-media panel crashes whenever orphans are found — **VERIFIED**
`api/routers/orphaned_media_router.py:82` returns `{"orphaned": [...], "count": N,
"coverage": {...}}`. `CategoryPanel.jsx:289` and `ImageAnalysisPanel.jsx:279` both do
`orphanedMedia.orphaned_media.map(...)` → `undefined.map` whenever `count > 0`. The header
"Orphaned Media: 12 images not used on any page" renders, then the subtree throws.
`OrphanedImagesPanel.jsx:107` has the same wrong key but guards with `|| []`, so it shows
a count over an empty list instead. The `coverage` partial-scan disclosure is dropped in
all three.

### 5.4 — Failures rendered as clean results, in five places
- `CategoryPanel.jsx:54` — `.catch(() => setData({ issues: [] }))` → a 401/500/network
  drop prints **"No issues found in this category."**
- `Results.jsx:742-744` — `.catch(() => {})` leaves the Page Audit drawer spinning
  forever.
- `Progress.jsx:16-25` — `usePolling`'s `onError` is never passed, so a bad job id or a
  down backend shows "Starting crawl…" at 0% indefinitely. Its test asserts only that
  `container` is truthy, so it cannot fail on this (P27).
- `Results.jsx:546-551` — failed settings loads print "No suppressed issue codes" /
  "No exempt anchor URLs", so an operator may re-add exemptions that already exist.
- `GEOReportPanel.jsx:914-926,943` — "Generate Prompt" ignores `response.ok` (a 401 sets
  the prompt to `undefined` and the button does nothing); the "Rewrite this page" fetch
  omits `authHeaders()` entirely, so it 401s on every deployment with `AUTH_TOKEN` set,
  while line 887 in the same file makes the identical call with auth.

`ImageAnalysisPanel.jsx:198-207` already does this correctly — an error state with a
retry. That is the pattern the other five should adopt.

---

## 6. Security — unguarded outbound fetches (found independently by two reviewers)

`api/routers/utility.py:131,171`
```python
async with httpx.AsyncClient() as client:      # not make_ssrf_guarded_client()
    data = await fetch_robots(url, client)
```
`is_ssrf_safe(url)` validates only the submitted URL. `robots.py:71` then issues
`client.get(robots_url, follow_redirects=True)` on a plain client, so
`http://attacker.test/robots.txt` → 302 → `http://169.254.169.254/latest/meta-data/` is
followed and the body is returned verbatim as `raw_text`.

`fetch_sitemap_recursive` is worse: child sitemap URLs taken from the fetched document
are re-fetched with no SSRF check at any point (`sitemap.py:341-342` → `:319`), so a
`Sitemap: http://10.0.0.5/` line in a crawled site's own robots.txt is fetched from inside
the container.

CLAUDE.md states private IPs are blocked "at start *and* on every redirect hop", and
`make_ssrf_guarded_client()` **already exists** at `fetcher.py:459`, unused on these
paths. `crawl.py:312-320` records this exact fix ("D6 sweep — was `make_client()`") for
the page path; these endpoints were not swept.

Related, unverified by me: `sitemap.py:332-356` recurses on every child `<loc>` with **no
cycle detection and no depth limit**, so a self-referencing `sitemap_index.xml` (a common
plugin misconfiguration) recurses to the stack limit, one HTTP fetch per frame, and the
job is marked `failed`.

**Fix:** route both through `make_ssrf_guarded_client()`, `is_ssrf_safe` each child
sitemap URL, and add a `seen: set[str]` plus max depth to `_fetch_and_resolve`. Test with
a `Sitemap:` directive pointing at a private IP and with a self-referencing index.

---

## 7. Structure — where the accuracy bugs are hiding

The line count is real but needs splitting: **68,909 lines of production code**
(`api/` 46,077 + `frontend/src/` 22,832) and **55,753 lines of tests** — tests are 45% of
the 124,662 total. The problem is not bulk but concentration:

| lines | file | |
|---|---|---|
| 4,046 | `api/routers/crawl.py` | one HTTP router, 41 handlers |
| 2,614 | `api/crawler/checkers/registry.py` | data — the 170-code catalogue |
| 2,568 | `api/crawler/parser.py` | |
| 2,374 | `api/services/sqlite_store.py` | |
| 2,287 | `api/crawler/engine.py` | |
| 2,222 | `api/services/issue_help_data.py` | data — generated from JSON |
| 1,732 | `api/services/report_generator.py` | |

Ten files hold 20,569 lines — **45% of the backend in 8% of its files.** Two are really
data tables, so the hand-written concentration is ~13k in five files. Inside `engine.py`,
**`run_crawl` is a single function spanning lines 435–1906 — about 1,470 lines.**

This is not a style complaint. It is where the bugs in this report live:
- `crawl.py` holds the live fetch/parse/check pipeline, the image measurement pass, PDF
  generation and export assembly inline. Three export endpoints each hand-repeat the same
  six-step aggregation, and the CSV one omits prevalence entirely — so the screen and the
  documents drift apart one endpoint at a time. `_run_single_page_scan` (269 lines)
  duplicates the engine's image-dimension pass in the HTTP layer, which is exactly why
  §2.7 had to be fixed there separately and was missed.
- Four extraction rules exist twice in `parser.py` and have drifted: JSON-LD traversal
  (§4.4), the alt predicate (page path vs image path), image URL resolution
  (`_resolve_img_src` used for alt but not for mixed content), and heading-text recovery
  (outline repaired, `h1_tags` not).

**Fix:** extract one `build_audit_payload(store, job)` service that `/results` and all
four export endpoints call, so one number cannot differ by surface. Move
`_run_single_page_scan`'s body next to the engine. Register the four drifted parser
predicates in `tests/test_checker_agreement.py`, which already exists for exactly this.

One concurrency risk worth a look (`sqlite_store.py:76,345,370`): `api/main.py` creates a
single store with **one shared `aiosqlite` connection** reused by every request and the
background crawl, and `mutate_fix_focus` issues an explicit `BEGIN IMMEDIATE` /
`rollback()` on it. A failing Fix Focus mutation could roll back an unrelated concurrent
`save_issues` while that call still returns successfully — a crawl that completes and a
dashboard reporting no issues. The milder symptom (`cannot start a transaction within a
transaction`) is more likely. `tests/test_fix_focus_concurrency.py`'s own docstring
records that replacing `rollback()` with `pass` left the suite green, so nothing exercises
this interleave.

---

## 8. Reported by reviewers, not independently verified by me

Credible and specific, but I did not confirm these myself — treat as leads, confirm before
fixing:

- **Transient treated as terminal in three site-root probes** (`engine.py:508-521,545-573,584-593`).
  `fetch_page` returns `status_code=0` on a timeout rather than raising, so one slow
  request emits `HTTPS_REDIRECT_MISSING`, `LLMS_TXT_MISSING` or `AI_TXT_MISSING` as
  permanent site defects (P1).
- **4xx error pages fed into cross-page duplicate checks** (`engine.py:858,1755`;
  `cross_page.py:100-103`) — themed 404s share a title, so seven dead links also produce
  seven `TITLE_DUPLICATE` rows.
- **One slow image host empties the whole HEAD metadata cache** (`engine.py:1433-1445`) —
  a single `wait_for` around one unbounded `gather` discards every completed result, so
  no image has a file size and the size checks silently cannot fire. The dimension pass
  70 lines below documents having removed this exact anti-pattern.
- **Exempt-anchor filtering removes rows but not counts** (`crawl.py:596-605` vs
  `:609-616`) — the fast path returns the unfiltered `COUNT(*)` with a shorter list, so a
  pager can show an empty last page; the other branch of the same function counts
  correctly, so one job counts differently depending only on whether a domain rule exists.
- **Duplicate trailing-slash page rows double-weight the health score**
  (`job_store_base.py:503-508`) — `crawled_pages` has no `UNIQUE(job_id, url)`, and
  `crawl.py:199-226` documents **71 jobs** in this project's own data holding both
  spellings with different issue sets.
- **`CANONICAL_MISSING` + `CANONICAL_SELF_MISSING` double-charged** on one near-duplicate
  page (`issue_checker.py:482-484`, `cross_page.py:181-186`) — two rows telling the reader
  to add the same tag; no `_CLUSTER_SUPPRESSION` entry exists.
- **Entity value checks inspect the homepage only** (`cross_page.py:681-688`) — a site
  whose Organization JSON-LD lives on `/about` gets a clean bill of health on four codes.
- **Footer links defeat two checks** (`ai_readiness.py:355-372`) —
  `_count_external_body_links` counts the whole document, so one footer Facebook link
  means `EXTERNAL_CITATIONS_LOW` can never fire.
- **`decompose()` mutates the live soup mid-construction** (`parser.py:2431-2436`) — three
  GEO helpers delete nav/header/footer before five later fields are computed, so
  `QUERY_COVERAGE_WEAK` is dead on any page whose H1 sits in `<header>`, and FAQ blocks in
  chrome are lost. Correctness depends on undocumented keyword-argument ordering. Two
  reviewers found this independently; `_count_long_paragraphs` already has a non-mutating
  implementation and a contract test for this exact hazard.
- **`headings_outline` includes nav/footer headings** (`parser.py:642`) — a footer
  `<h3>FAQ</h3>` makes `FAQ_SCHEMA_MISSING` fire site-wide, while a nav `<h2>` suppresses
  `CONVERSATIONAL_H2_MISSING`.
- **Word count inflated by cookie banners, hidden menus, `<noscript>` and `<option>`
  text** (`parser.py:1054-1068`) — thin-content checks pass for the wrong reason and the
  `word_count >= 500` gates fire against content that does not exist.
- **`rendered_width` is the HTML attribute, not a rendered size** (`parser.py:1797`) — on
  WordPress the attribute equals the intrinsic size, so `IMG_OVERSCALED` compares a value
  with itself and the commonest real defect (a 2000px file in a 400px column) is
  invisible.
- **Non-404 4xx external links recorded as working** (`links.py:166-182`) — 400, 402,
  406-409, 415 and 451 return None and the link is reported as verified.
- **HEAD-only verification of external links** (`engine.py:2101-2108`) — GET fallback only
  on 405, so a host answering 404/501 to HEAD is reported broken.
- **No `Content-Length` → size checks skipped silently** (`images.py:41-53`) — an 8 MB
  hero image served chunked reports as within the limit.
- **Query parameters not sorted despite the docstring and spec saying they are**
  (`normaliser.py:76-81`) — `?a=1&b=2` and `?b=2&a=1` crawl as two pages and then report
  each other as duplicates.
- **Pagination with no unique tiebreaker** (`sqlite_store.py:497-508,1443-1453`) — ties
  can repeat or skip rows across pages while a crawl is writing.
- **Migrations swallow all of `OperationalError`** (`sqlite_store.py:112-114` et al.) on
  the assumption it means "column exists" — a locked DB or I/O error starts the store with
  a schema the readers assume is present.
- **`save_pages` inserts positionally over 40 columns** (`sqlite_store.py:434-440`) — a
  column added anywhere but the end would silently write every later field into the wrong
  column. The same module explicitly rejects this pattern for the ledger.
- **Eight `crawl_jobs` columns written and never read back** (`sqlite_store.py:2054-2094`)
  — `phase` and `external_links_*` among them, so the "Checking external links… N of M"
  progress bar is permanently dead.
- **External-link caps drop links with no count, and report capped work as complete**
  (`engine.py:1054,1072-1086`) — 2,000 outbound links render as "500 of 500 checked".

---

## 9. What is genuinely good

Worth saying plainly, because it shapes how to fix the rest:

- **The 170-code catalogue is perfectly consistent.** I verified mechanically, and a
  reviewer verified again by hand: `_CATALOGUE` 170 = `_ISSUE_SCORING` 170 = `issueHelp.json`
  170, no orphans in either direction, no severity or category disagreement, no entry with
  an empty required field, and `make_issue` raises on an unknown code. For a 170-code
  catalogue across three languages that is excellent, and the parity tests are real.
- **5,593 tests pass.** The failing one is a genuine product bug the test correctly pins.
- **The disclosure discipline is the right instinct**, and in several places fully
  realised: `images_seen_total`/`images_collected`, `info_scored`/`info_excluded`,
  `orphan_detection.status`, the always-rendered Caveats section.
- **The failure-pattern vocabulary is actually used.** Comments cite P-numbers and spec
  IDs at the call site, with the measurement that motivated the change (the IM1 comment
  explaining why a 100 KB gate was wrong on 30 KB and 9 KB images is a model of this).
- **React correctness is clean** — hooks precede every early return, per-issue state resets
  on `issue_code` change, list keys are backed by a `UNIQUE` constraint.

The gap is not care or knowledge. It is that **the guards were verified by reasoning, not
by exhausting their branches.** Nearly every §2 and §4 finding is one `else` away from a
correct guard the author wrote deliberately.

---

## 10. Recommended order

1. **The failing test (§3.1).** It is pinning a real bug and it is the only red in the suite.
2. **The five score-inflation paths (§2.1-2.5)** — one short change in `_row_to_image` plus
   the nullable columns fixes most of it, and it is the class that most directly tells the
   user "nothing to fix."
3. **The four parser one-liners (§4.1-4.4) and the `log` typo (§4.5)** — each is a few
   characters, each has a provable test, and together they affect every WordPress site.
4. **SSRF (§6)** — the guarded client already exists; this is a two-line change plus the
   sitemap cycle guard.
5. **The three dead-UI contract mismatches (§5.1-5.3)** — small, and they make real
   features work again.
6. **Then the §8 leads**, confirming each before fixing.

Two cross-cutting tests would have caught most of §2 and §3, and are worth more than any
individual fix:

- **A store round-trip test per model field.** Three findings (§2.1, §2.2, §3.3) exist only
  because every test builds objects in memory and asserts against the same objects. One
  test that writes a populated model, reads it back, and asserts field-by-field equality
  would have caught all three.
- **An "exhaust the guard" rule.** Where the code distinguishes "not measured" from
  "measured clean", assert *both* branches and the boundary. §2.3's bug is the one branch
  of three the author did not write a test for.

Per CLAUDE.md's Specification Change Management, any of these fixes needs a micro-spec in
`docs/pending/YYYY-MM-DD_<name>.md` approved before implementation — this report is the
input to those, not a licence to start editing.

---

*Reviewed by: six parallel read-only reviewers over the full data path, with every finding
above re-verified by hand against the code; items marked PROVEN were reproduced by
executing the code. Not covered: `api/services/extractability.py` and `citation_model.py`
(the 0-1 scores written into `issue.extra` and rendered as measurements — these need a
dedicated pass), `schema_typing.py`, `page_classifier.py`, the WordPress fix-application
paths, and anything requiring a live crawl.*
