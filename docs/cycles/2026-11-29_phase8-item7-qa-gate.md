# QA Gate — Phase 8 Item 7 (2026-11-29)

**Verdict: APPROVED**

## Evidence

| Check | Command | Result |
|-------|---------|--------|
| Backend tests | `./venv/bin/python -m pytest tests/ -q --tb=short -p no:cacheprovider` (600s timeout) | 6227 passed, 2 skipped, 2 deselected |
| Frontend tests | `cd frontend && npm test -- --run` (120s timeout) | 427 passed, 55 files, 0 errors, 7 warnings |
| ESLint | `cd frontend && npx eslint src` (60s timeout) | 0 errors, 7 warnings (pre-existing) |
| Static scan | grep for `os.system`, `shell=True`, `eval/eval`, `pickle`, SQL f-strings across changed files | None found |

## Diff Summary — 11 changed files

| File | Role |
|------|------|
| `api/services/sqlite_store.py` | **Main fix** — five `except aiosqlite.OperationalError: pass` → one `_is_duplicate_column_error` rule + `_add_column` call |
| `api/crawler/normaliser.py` | **Main fix** — `sorted(surviving, key=lambda kv: kv[0])` replaces manual rebuild preserving order |
| `tests/test_migration_failure_is_not_success.py` | 8 tests: controls (idempotency, read-only start, read-only works), defect (pre-migration read-only raises, names column, never partial), architecture guard (AST test rejects bare OperationalError:pass), classification sweep |
| `tests/test_query_order_is_one_page.py` | 11 tests: contract purity (docstring says sorted, no comment says preserved), two/three-param sort, strip+sort ordering, repeated-key stability, adversarial distinctness (value diff, subset, key/value swap, no-query URLs), engine-level crawl sees one page |
| `docs/functional-specification.md` | 130 lines added (§4.35 identity function, §4.36 migration rule + idempotence control + non-daemon-thread trap) |
| `docs/pending/2026-11-29_phase8-confirmed-leads.md` | FOLDED notes on sections 3, 4, 7, 9 — file retained (4 of 7 items unbuilt) |
| `docs/architecture.md` | Sorted param note added |
| `docs/specs/core-crawler/v1.4-nonprofit-crawler.md` | Sorted param note added |
| `LEARNINGS.md` | Entry added with P13, P14, P2, P12, P30 references |
| `PLAN-V4.0.md` | Explainer added for Phase 8 item 7 |
| `TODO.md` | Adjacent finding logged (`get_image_stats` skips malformed issues rows) |

## Workflow Compliance

| Rule | Status |
|------|--------|
| Micro-spec first (docs/pending/) | ✅ Approved spec existed before commit |
| Spec folded into functional-specification.md at completion | ✅ 130 lines added to §4.35–§4.36 |
| Pending file deleted | ⚠️ Retained — correct; 4 of 7 items are unbuilt per decision 2 |
| Thresholds updated iff numeric bounds changed | ✅ No new bounds — file unchanged |
| Issue codes parity (registry ↔ help ↔ issue-codes.md) | ✅ No new codes — 3 files unchanged |
| WP safety | ✅ No WP touches |
| Tests mandatory for all new code | ✅ 19 new tests across 2 files |
| Adversarial tests included | ✅ 8/19 are adversarial (read-only DB, malformed JSON, sixth-loop regressions, (key,value) sort, distinctness boundary) |
| PLAN-V4.0.md updated | ✅ Explainer added |
| LEARNINGS.md updated | ✅ Entry with pattern references |
| Unpushed commits only pending-spec docs | ✅ Working tree clean (verified) |

## Non-Blocking Observations

- Magic number: `limit=1000` in `api/routers/ai.py:147` — still not in `docs/thresholds.md`. Pre-existing, not introduced by this cycle.
- Two remaining `except` handlers in `sqlite_store.py` (line 1655 `get_image_stats` JSON decode pass, and the `_migrate_image_score_nullability` block). The TODO.md item 11 flags the first one; the second already logs + re-raises.

## Conclusion

Phase 8 item 7 is **APPROVED**. Both sub-items (7.1 migration handlers, 7.2 normalise_url sorting) are implemented, tested, documented, and verified against the approved spec. The 19 new tests cover the defect, the control cases, the architecture guard, and the classification rule. No static scan findings. No workflow violations.

---

## Reviewee response to the non-blocking observations

Both are accurate and neither needs action in this cycle.

1. **`limit=1000` in `api/routers/ai.py:147`.** Pre-existing and untouched by
   this commit, as the gate says. Not added to `docs/thresholds.md` here: a
   sweep of undocumented literals is its own change, and folding one of them in
   from inside a migration fix would leave the table looking complete when it
   is not.
2. **The two remaining `except` handlers in `sqlite_store.py`.** This matches
   the sweep done while fixing 7.1 — `_migrate_image_score_nullability` already
   logs and re-raises, and `get_image_stats`' JSON-decode `pass` is TODO.md
   adjacent item 11. It cannot simply re-raise (one malformed row must not take
   down the image panel), so the fix is a count of skipped rows surfaced beside
   the tally, which is a disclosure change rather than a migration fix.
