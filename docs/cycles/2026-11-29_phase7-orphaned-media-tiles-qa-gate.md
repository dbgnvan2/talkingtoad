# QA Gate — Phase 7 + Orphaned Media Tiles (2026-11-29)

## Verdict: APPROVED

Two commits fixing three dead UI contracts and a stat-tile arithmetic defect. Backend 5946/0 failed, frontend 419/0 failed, ESLint 0 errors. Workflow compliance verified.

## Evidence

| Check | Command | Result |
|---|---|---|
| Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | 5946 passed, 2 skipped, 2 deselected, 0 failed (289s) |
| Frontend suite | `cd frontend && npx vitest run` | 419 passed, 54 files |
| ESLint (changed JSX/JS) | `npx eslint <9 changed files>` | 0 errors, 12 warnings (all pre-existing unused vars) |
| Static scan (Python) | `git diff … – '*.py' \| grep eval/exec/os.system/shell=True/pickle` | 0 patterns |
| Static scan (SQL f-string) | same, grep `f["\'].*(SELECT|INSERT|UPDATE|DELETE)` | 0 patterns |
| New test files exist | `tests/test_dead_ui_contracts.py`, `tests/test_orphaned_media_router.py` | Present, comprehensive |
| Frontend test file | `frontend/src/components/__tests__/DeadUiContracts.test.jsx` | Present, covers all 3 defects + stat tiles |

## Workflow compliance

| Rule | Status |
|---|---|
| Micro-spec first (docs/pending/) | Created in e102aa1 ✓ |
| Pending file deleted at completion | Deleted in 35ee17d ✓ |
| Spec folded into functional-specification.md | §4.25 (Phase 7) in e102aa1; §4.26 (stat tiles) in 35ee17d ✓ |
| thresholds.md only-if-changed (no new numeric bounds) | Unchanged ✓ |
| issue-codes parity (no new codes) | No changes to registry.py ✓ |
| WP safety (no URL changes, domain validation intact) | `wp_fixer.py` changes preserve domain checks ✓ |
| GUI architecture not altered without instruction | No navigation flow changes ✓ |
| Tests for all new code + adversarial cases | `test_dead_ui_contracts.py` 15 cases; `test_orphaned_media_router.py` 4+; `DeadUiContracts.test.jsx` 7 cases ✓ |
| LEARNINGS.md updated | Two fix-log entries added ✓ |
| PLAN-V4.0.md updated | Two worked-example rows added ✓ |
| TODO.md updated | Adjacent `create_job` INSERT issue logged ✓ |
| Pushed to origin/main | Not yet (2 commits ahead of origin/main) — pending user push |

## Test coverage detail

### `tests/test_dead_ui_contracts.py` (15 cases)
- **7.1 Page-size contract (4 cases):** structural half reads limit from JSX and cap from API; live half fires the request; cap must stay below 100 000; nonsense limits (0, -1) refused.
- **7.2 Mark-fixed payloads (4 cases):** reads api.js body keys from source, asserts every required model field is present; live POST with those keys accepted (200 or 404, never 422).
- **Duplicate-model guard (2 cases):** AST-walk of all router modules fails if any BaseModel name defined twice; control asserts the live field names.
- **7.3 Orphaned-media key (3 cases):** reads every key each panel accesses from source, asserts they are all served by the endpoint; asserts every panel that lists still reads `.orphaned`.

### `tests/test_orphaned_media_router.py` (4+ cases)
- Auth required (401), invalid UUID (422), unknown job (404), no credentials (400), domain mismatch (403).
- **TestTheLibraryTotal (4 cases):** adversarial fixture is 400 library / 7 orphans (not 7/7, which cannot distinguish the defect from correctness); asserts `total_media == 400` in the response.

### `frontend/src/components/__tests__/DeadUiContracts.test.jsx` (7 cases)
- ByPagePanel: failure renders `PanelError` with rejection reason (not "No crawled pages"); success still renders pages normally.
- OrphanedImagesPanel: lists orphans from `orphaned` key (not `orphaned_media`); no rows for empty list.
- Stat tiles: reads `total_media` and derives `In Use` = `total_media - count`; shows em dash + "not reported by this scan" when `total_media` is absent.

### `frontend/src/__tests__/api.test.js` (2 corrections)
- Removed assertion on `body.broken_url` (was the wrong field name, pinned as the contract).
- Updated to assert `target_url` and `anchor_href` (the correct field names).

## Non-blocking observations

1. **LEARNINGS.md location:** Commit messages reference `docs/LEARNINGS.md` but the file lives at the repo root (`LEARNINGS.md`). This is cosmetic — the content is there and updated.
2. **ESLint warnings:** 12 unused-variable warnings across changed files — pre-existing, zero errors.
3. **Adjacent issue logged:** `create_job`'s INSERT silently drops nine model fields (TODO.md). Correctly deferred to a separate micro-spec as the commit message states.

## Pending spec state

The only pending spec referenced by these commits (`2026-11-29_orphaned-media-tiles.md`) was created in e102aa1 and deleted in 35ee17d after approval and implementation. No unapproved pending specs remain in this range.

## Unpushed commits

`git log origin/main..HEAD` shows 2 commits ahead of origin/main. Push before the next cycle begins:
```bash
git push origin main
```
