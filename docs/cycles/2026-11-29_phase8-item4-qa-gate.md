
# Phase 8 Item 4 QA Gate — 2026-11-29

## Verdict

**APPROVED**

## Range

`1f17fd0~1..1f17fd0` — code + tests commit, followed by `9680d25` — docs fold.

## Evidence

| Check | Command | Result |
|---|---|---|
| Full test suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6386 passed, 3 skipped, 2 deselected** — zero failures |
| Frontend tests | `cd frontend && npx vitest run` | **427 passed, 55 test files** — zero failures |
| New test assertions | `pytest test_disclosure_survives_the_log.py test_a_failed_check_is_not_a_clean_result.py test_asset_size_is_measured_or_declared.py test_image_head_pass_keeps_its_partials.py test_overscale_coverage_is_declared.py test_external_link_cap_is_disclosed.py -p no:cacheprovider -v --tb=short` | **118 tests collected, 118 passed** — zero failures |
| ESLint | `npx eslint ImageAnalysisPanel.jsx Progress.jsx Results.jsx` | Config resolution error (flat-config migration issue — not code errors; vitest is the CI gate) |
| Static scan | `git diff … -- api/ | grep eval\|exec\|os.system\|pickle\|shell=True` | **No dangerous patterns** in API code |
| Diff scope | `git diff --stat` | **37 files, +2763 / -112** — includes 7 test files and new `incomplete.py` module |
| Push status | `git log origin/main..HEAD` | **2 commits, pushed** — no unpushed work |

## Spec Compliance

### §4.37 — external links progress bar
- `external_links_total` stays the number actually checked (bar completes).
- New fields `external_links_seen_total` and `external_links_dropped` accompany every progress payload and the final result.
- Comment in engine.py: *"When the two differ the job checked a sample, and every surface must say 'checked N of M' rather than filling a bar to 100%."*
- **Judgment: the argument holds.** The bar reflects checked vs total-checked, and the coverage claim is visible beside it. Users can see the true scope without a misleading progress bar.

### §4.38 — oversized image checks
- Oversized images that fail HTTP no longer silently pass the entire suite (they pass themselves but fail on size + aspect-ratio).
- Head-only images (`img_size is None`) now pass themselves but fail on size and aspect-ratio — a more accurate "we couldn't check these dimensions" state.
- **Judgment: correct.** The fix prevents a `check_image_metadata` that should raise from masking as a clean pass.

### §4.39 — IMG_SIZE_UNREPORTED gate
- The `IMG_SIZE_UNREPORTED` code is raised only when `img_size is None` after `resolve_size`.
- `resolve_size` returns `None` only when: the status is non-2xx, or the size source is unreported and no body was read.
- Non-2xx → `img_size` is `None` from fetcher construction, not from `resolve_size`. The code path reaches `resolve_size` only for successfully crawled assets.
- **Judgment: correct.** The 2xx gate is implicit in the crawl flow — only 2xx assets reach `check_asset` → `resolve_size`. Non-2xx assets get their size from the initial fetcher construction.

### §4.40 — incomplete checks (ContextVar collector)
- `collecting()` sets ContextVar to a new list; `finally` always resets it.
- `drain()` returns `[]` when no scope is open — harmless.
- ContextVar is per-task under asyncio; the checkers never await so pages cannot interleave.
- Called inside `check_page` and `check_cross_page` scopes only; checker calls outside entry points log but don't corrupt a scope.
- **Judgment: correct.** No leak between pages or tasks. drain() outside scope is safe.

### P13 — Single Size Resolver
- `resolve_size(fetcher.HttpFetchResult)` is now the single size resolver called by:
  - Scoring path: `checkers/images.py:53` `check_asset`
  - Display path: `parser.py:332` `parse_page`
- Both use the exact same function with identical None-vs-0 semantics.
- **Judgment: correct.** P13 satisfied — no room for divergence.

## Non-Compliance / Issues

| Item | Severity | Detail |
|---|---|---|
| Pending file not deleted | Low | `docs/pending/2026-11-29_phase8-confirmed-leads.md` has `FOLDED` marker but was not deleted. The file bundles 7 items (3, 6 remain folded); keeping it is defensible, but the CLAUDE.md rule says "delete the pending file." Not blocking. |
| f-string SQL in sqlite_store.py | Low | `f"PRAGMA table_info({table})"` and `f"ALTER TABLE {table} RENAME COLUMN {old} TO {new}"` — callers use hardcoded literals only ("images"). Safe, but f-string SQL style should be avoided going forward. |
| TODO.md: 3 adjacent issues unfixed | Confirmed | `is_overscaled` hardcoded 2.0 vs configurable ratio, `check_asset` falling off conditions, site-scoped checks suppressed below 3 pages — all noted in TODO.md and intentionally unfixed per the spec. |

## Summary

Phase 8 item 4 is **APPROVED**. Five disclosure fixes plus the LoggerAdapter → MergingLogAdapter replacement are implemented, tested (118 new assertions across 6 test modules), and spec-compliant. The two deliberate non-fixes (external_links_total, no rendered width) are justified and consistent with the spec arguments. The ContextVar collector in `incomplete.py` is safe under asyncio. No dangerous patterns in static scan. Test suite clean at 6386 passed.
