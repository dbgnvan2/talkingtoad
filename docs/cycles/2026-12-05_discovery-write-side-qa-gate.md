# QA gate — discovery write side (§4.52)

**Range:** `origin/main..HEAD` — one commit, `dd533a6` ("fix(crawl): store what discovery established, not a flattened bool")
**Gate run:** 2026-12-05, read-only over committed state (working tree clean at `dd533a6`; the only file written by this gate is this report).

---

## Paste-ready verdict for Claude Code

```
VERDICT: REJECTED — code APPROVED, three published claims are false.

Range: origin/main..HEAD, commit dd533a6 only.
Suites: backend 6967 passed / 3 skipped / 2 deselected (250.80s);
        frontend 437 passed / 56 files (7.04s). Both exactly as expected.
Seams: re-anchor VERIFIED — old 959–1127 and new 991–1159 are byte-identical
       source; measure_seams.py returns B = 26/10/23/3 and every sensitivity
       row (24/25/28/27/26) reproduces. No action.

Fix these three, then re-gate. Do not take up any pending spec.

1. §4.52 "Tests" and the new file's class docstring both say "one case per row
   of the table above". Row 4 (SSRF refusal -> None) has NO case:
   tests/test_ssrf_guard_class.py:172 exercises the branch but asserts only
   `raw_text is None` and `sitemap_urls == []`. Nothing in the suite asserts
   `fetch_robots(...).found is None` for a refusal; changing that return
   site's `found=None` to `found=False` leaves the suite green. Add the case
   (patch api.crawler.robots.is_ssrf_safe -> False, assert found is None,
   ideally through CrawlResult as TestTheTwoLayersAgree does) or correct the
   sentence. This is one of the four outcomes the cycle exists to fix.

2. TODO.md, adjacent 1: "would break the retryability consumer at
   `api/routers/crawl.py:1187`". crawl.py:1187 is a docstring line; nothing
   there reads `reachable`. The only consumer is
   api/crawler/content_discovery.py:377
   (`definitive_none = rest_outcome == "absent" and sitemap.reachable`).
   Correct the path:line.

3. §4.52, Limits bullet 4: "It reads the same store fields and so inherits the
   corrected value." The Excel export reads neither `robots_txt_found` nor
   `sitemap_found` (zero occurrences in api/services/excel_generator.py; its
   only sitemap text is sitemap_coverage_note(job) over job.sitemap_coverage).
   It inherits nothing. Delete or rewrite the clause; it also contradicts the
   preceding "carries no discovery lines".

Non-blocking notes N1-N5 below; no need to act before re-gating.
```

---

## Evidence (every row from a command run in this gate)

| Check | Command | Result |
|---|---|---|
| Range / tree | `git status --porcelain`, `git log --oneline origin/main..HEAD` | clean; one commit `dd533a6` |
| Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6967 passed, 3 skipped, 2 deselected** in 250.80s — matches the published figure |
| Frontend suite | `cd frontend && npx vitest run` | **437 passed / 56 files** in 7.04s — matches; no frontend file touched by the commit |
| Focused run | `pytest tests/test_discovery_writes_what_it_measured.py tests/test_seam_figures_match_the_spec.py tests/test_crawl_result_discloses_what_it_measured.py tests/test_issue_construction_contract.py tests/test_sitemap.py -q` | 79 passed |
| Seam B figures | `./venv/bin/python tests/tools/measure_seams.py` | `B - queue and budget setup  26 10 23 3` — identical to the published row |
| Seam sensitivity | `measure(src, 991, hi)` for hi in {1105,1106,1147,1148,1159} | 24 / 25 / 28 / 27 / 26 with `images_measur*` = `{measured}`, `{both}`, `{both}`, `{measurable}`, `{}` — matches the table exactly |
| Re-anchor identity | `diff <(git show dd533a6^:api/crawler/engine.py \| sed -n '959,1127p') <(sed -n '991,1159p' api/crawler/engine.py)` | **empty** — same 169 lines; the region describes the same code |
| Offset arithmetic | old 959 == new 991 | +32, matching "§4.52 added 32 lines above it" |
| AST construction sites | `ast.walk` over `api/**/*.py` and `tests/**/*.py` | 4 sites under `api/`, all name `found`; 11 under `tests/` — the docstring's "eleven test construction sites … four that feed the dashboard" is accurate |
| Static scan (added lines) | `git diff dd533a6^ dd533a6 -- api/ \| grep '^+' \| grep -Ei 'api[_-]?key\|secret\|token\|password\|os.system\|shell=True\|eval(\|exec(\|pickle\|f"SELECT'` | no matches |
| Workflow | pending dir, spec, thresholds, LEARNINGS, PLAN-V4 | `docs/pending/` has no 2026-12-05 file (folded + deleted); §4.52 present; `thresholds.md` gained `_ABSENT_STATUSES`; LEARNINGS and PLAN-V4 rows added |

---

## What the gate actually attacked

### 1. The enumeration is closed (PASS)

`fetch_robots` has exactly four return sites, plus the not-called path, and each sets `found`:

- SSRF unsafe → `found=None` (robots.py:139-140)
- `httpx.RequestError` → `found=None` (robots.py:151-152)
- `status != 200` → `found=False if status in {404,410} else None` (robots.py:154-168)
- `status == 200` → `found=True` (robots.py:182-188)
- `respect_robots=False` → `robots_data` stays `None` → `_robots_found=None` (engine.py:600-602, 629)

Nothing else reaches `_robots_found`: it is assigned once (engine.py:629), `fetch_robots` is the only `RobotsData` producer under `api/` (AST count = 4, all in `robots.py`), `_preflight` takes no pre-built `RobotsData`, and `is_ssrf_safe` catches `gaierror`/`OSError`/`ValueError`, so the SSRF check cannot raise a fifth path. A soft-404 200 (an HTML "not found" served as 200) is an instance of row 1, not a missing row; it is unchanged by this fix and not claimed otherwise.

Six rows, four wrong before, all four fixed. The 4-of-6 statement is correct.

### 2. SITEMAP_MISSING suppression (PASS, with a noted consequence)

- A genuinely sitemap-less site still gets the finding. Reached + 404 ⇒ `_fetch_and_resolve` returns `(None, True)` (sitemap.py:390-391) ⇒ `reachable=True`, `missing_issue` set ⇒ engine.py:826 emits. `test_reached_and_absent_is_a_finding` is non-vacuous: the robots fixture has no `Sitemap:` directive, so `/sitemap.xml` is the only candidate, and its engineered 404 is the thing that produces the issue. `tests/test_issue_construction_contract.py` independently asserts the same path (plus a with-sitemap control).
- No other emitter. `SITEMAP_MISSING` is emitted only at `engine.py:828`; `sitemap.py:158`/`:338` are `missing_issue` dicts consumed only there. The other sitemap-absence claim, `content_discovery.py:377`, already gates on `reachable`.
- Score effect is real and is stated qualitatively. `SITEMAP_MISSING` is page-scoped (`_IssueSpec` has no `scope=`, default `"page"`), impact 2, and the default `info_detail="all"` includes it, so an unreachable-sitemap crawl with at least one crawled page lost 2 points on one page before and does not now. No score code path reads `sitemap_found` itself, so removing the issue is the only score change. The spec says this ("lost health-score points for it"); it does not quantify it, which is fine. See N5 for the one place the wording overreaches.

### 3. The "deliberately unchanged" claim (PASS)

- Rules filter `if _robots_found and robots_data and robots_data.raw_text:` (engine.py:631). `found=None` ⇒ falsy ⇒ skip ⇒ `_robots_rules == []`. Pinned by two tests (`robots never fetched`, `any other non-200`) that assert the empty list.
- `_sitemap_url_found = sitemap_result.source_url if _sitemap_found else None` (engine.py:659). `None` and `False` both ⇒ `None`; only `True` yields a URL, and `found=True` implies a source URL. Pinned by `test_unreachable_…` asserting `sitemap_url_found is None`.
- Widening the input to `None` cannot reach a wrong branch in either. The spec's safety claim is true.

### 4. Limits (one false sentence — F3)

- SSRF-refusal-on-sitemap limit is **true**: `_fetch_and_resolve` returns `(None, True)` for a refused candidate (sitemap.py:376-380) with the retryability rationale in the comment, so `reachable` stays True and the finding is still emitted. Stated accurately.
- 503 log-name limit is true (`robots_txt_not_found` logged for every non-200, robots.py:158-165).
- `check_ai_bot_access` limit is true: `robots_data` is `None` when `respect_robots=False`, `check_ai_bot_access` dereferences `.raw_text` (ai_readiness.py:36), and the `except Exception` at engine.py:775-777 swallows the `AttributeError`. Pre-existing, not introduced here.
- Excel limit is **false** — see F3.

### 5. Citations

Verified correct: `api/models/job.py:97`/`:99`; `sqlite_store.py:197`/`:199` (INTEGER, no default) and `:2250-2255` (three-state read); `crawl.py:2581` (`robots_found = None`); `_ISSUE_SCORING["SITEMAP_MISSING"] = (2, 2)`; `_ABSENT_STATUSES`; SD2.3 for `reachable`; "eleven test construction sites … four feed the dashboard". Verified wrong: TODO adjacent 1's `crawl.py:1187` (F2). Stale sibling: §4.51's "`crawl.py:937` writes a bool" (N4).

### 6. Seam re-anchor (PASS, fully)

`git diff` of the old and new regions is empty; both are 169 lines. `measure_seams.py` and the sensitivity rows reproduce every published integer. The prose's "bound at 1105–1106 and read at 1148–1149" matches the source, and "the pair crosses only for a region ending between 1106 and 1147" is exactly what the script measures.

### 7. Test strength

The 24-case count and the "19 fail / 5 pass pre-fix" figure are arithmetically consistent (the 5 survivors are the parsed-robots, 404, 410, parsed-sitemap and reached-and-absent cases; the other 19 depend on `found`/`None`). The AST test does find its nodes (4 under `api/`, all naming `found`) — it is not passing on an empty walk today. Remaining weaknesses are N1–N3.

---

## Findings

### Blocking

**F1 — a table row has no test, and two documents say it does.**
§4.52: "one case per row of the table above". `tests/test_discovery_writes_what_it_measured.py:107`: "One case per row of the §4.52 robots table." The SSRF-refusal row (stored now = `None`) is not covered. The branch runs only in `tests/test_ssrf_guard_class.py:172-189`, which asserts `data.raw_text is None` and `data.sitemap_urls == []`. No test anywhere asserts `found is None` for a refusal; `grep "found is None"` over `tests/` returns only the 200/404/410/503/403/ConnectError cases and the read-path round-trip. Changing `robots.py:139-140` to `found=False` would keep every suite green — which is precisely the defect class this cycle closes (a refusal reported as absence) left unpinned. Add the case, or correct both sentences.

**F2 — wrong file:line for the retryability consumer.**
`TODO.md` (adjacent 1): "changing `reachable` itself would break the retryability consumer at `api/routers/crawl.py:1187`." Line 1187 of that file is prose inside `discover_scope_endpoint`'s docstring; no code there reads `reachable`. The consumer is `api/crawler/content_discovery.py:377`. Replace the citation.

**F3 — false claim about the Excel export.**
§4.52, Limits, bullet 4: "It reads the same store fields and so inherits the corrected value, but it has no `None` arm of its own…" `api/services/excel_generator.py` contains no reference to `robots_txt_found` or `sitemap_found`; its only sitemap text is `sitemap_coverage_note(job)` over `job.sitemap_coverage`. It inherits nothing, and "carries no discovery lines" already says so. Delete the inheritance clause.

### Non-blocking observations (next touch)

- **N1.** `test_the_server_saying_it_does_not_exist_is_a_finding`'s docstring says parametrising off `_ABSENT_STATUSES` means "adding a status to that set without deciding what it means here fails rather than passing unnoticed." It does not: the expectation is derived from the same set, so adding `451` would add a passing case. The stated guard is a tautology.
- **N2.** `test_unreachable_established_nothing_and_emits_no_finding` cannot tell "sitemap unreachable" from "the crawl never ran": after this change `_nothing_measured` also returns `sitemap_found=None` with no issues, and the test asserts neither `pages_crawled > 0` nor that a page was stored. One assertion (`result.pages_crawled >= 1`) closes it.
- **N3.** The AST test passes vacuously when `Path("api")` yields nothing (CWD-relative, no non-emptiness assertion). It finds 4 sites from the repo root today; asserting the count keeps it honest.
- **N4.** §4.51 says a `/start` single-page audit has "`crawl.py:937` writes a bool". After §4.52, `result.sitemap_found` can be `None`, so that line can write `None`. A stale sentence in the section this one extends.
- **N5.** §4.52: "an unreachable site … lost health-score points for it." A crawl that reached no pages scores 100/0 before and after (`compute_impact_health` returns early on an empty page list), so no points were lost there; the loss is real only when pages were crawled. "An unreachable sitemap on a site that crawled" is the accurate subject.
- **N6.** Removing the issue also removes it from the job's prevalence table / Site Hygiene figure. Inherent to deleting a fabricated finding and not stated; noted only so the next reader is not surprised.

---

## State

- Code is correct on every point this gate was asked to attack: the enumeration is closed, the sitemap gate is right, both "unchanged" call sites are safe for `None`, the seam re-anchor is exact, and both suites match their published counts.
- Three published sentences are false (F1–F3). Under the standing precedent for this class (gate 31: code approved, three sentences rejected), the verdict is **REJECTED**.
- Working tree untouched apart from this file. No cycle work beyond `dd533a6` is in the range.
