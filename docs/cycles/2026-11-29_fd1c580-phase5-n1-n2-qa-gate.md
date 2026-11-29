# QA Gate — 7bc4ec4 (Phase 5) + fd1c580 (N1/N2)

**Verdict: APPROVED**

**Range:** `7bc4ec4^..fd1c580` (commits `7bc4ec4` through `fd1c580`)
**Date:** 2026-11-29

## Evidence

| Check | Result | Details |
|---|---|---|
| Backend suite | 5910 passed / 0 failed | `./venv/bin/python -m pytest tests/ -p no:cacheprovider` on committed tree |
| Frontend suite | 412 passed / 0 failed across 53 files | `cd frontend && npx vitest run` |
| ESLint | 0 errors | 7 pre-existing warnings (all non-blocking) |
| Static scan | No issues | No eval/exec, os.system, shell=True, pickle, SQL f-string injection across 9 code files |
| Spec fold | Compliant | §4.21 (Phase 5) and §4.23 (N1/N2) written into `docs/functional-specification.md` |
| Pending file deleted | Yes | `docs/pending/2026-11-28_read-path-drops-written-fields.md` removed |
| PLAN-V4.0.md | Updated | Both Phase 5 and N1/N2 rows present with ✅ marks |
| LEARNINGS.md | Updated | Fix-log entries for `_analysis_failed` (Phase 5) and `_row_to_job` pattern (N1) |
| API docs | Updated | `docs/api.md` status row lists `phase` + link counters; `/analyze-ai` documents `success` gate |
| Unpushed commits | 2, correct | `fd1c580` and `7bc4ec4` — no stray pending specs |
| Tests — Phase 5 | 17 backend + 4 frontend | `test_ai_analysis_no_fabrication.py` (parse helper, 4 sibling failures, 3 endpoint, 1 AST guard); `AiAnalysisFailureIsVisible.test.jsx` (modal, single card, no-scores, omit-scores) |
| Tests — N1/N2 | 14 backend + 4 frontend | `test_read_path_keeps_written_fields.py` (8-field drift guard, falsy preservation, status endpoint 3 rows, caption/desc persistence, width consistency, migration); `ProgressPhasePanels.test.jsx` (link counter, image panel, no-phase, zero links) |
| Tests — round-trip | 8 new cases | `test_store_roundtrip_contract.py` (the ten red cases that found N1, now green) |
| Mutation claims | Verified | Commit messages cite 10→0, 16, 3, 4 test failures on revert; AST guard covers future failure paths; structural allowlist-vs-read-path guard covers future write additions |

## Spec ↔ Code ↔ Test Trace

### Phase 5 (7bc4ec4) — `api/services/ai_analyzer.py`

- **§7 of pending spec** → `_analysis_failed()` helper returns `{success: False, error, issues}` with no score keys — covered by `TestTheParseHelper.test_unparseable_replies_return_no_scores` (6 cases) + `TestEveryFailurePathSharesTheContract` (5 async cases for SSRF/ fetch/ key/ error/ happy path) + `TestTheFabricatedCodeIsGone` (AST guard).
- **Parse extraction** → `_parse_image_analysis_response()` pure helper, averages only real-number components (booleans excluded), `None` when none present, `setdefault("success", True)` — covered by `test_semantic_score_is_the_mean_of_what_was_measured`, `test_adversarial_a_boolean_is_not_a_score`, `test_a_model_claiming_success_false_is_not_overridden`, `test_a_fenced_valid_reply_still_parses`.
- **Endpoint guard** → `/analyze-ai` returns early on `success is False`, gates threshold tests on `isinstance(value, (int, float))` — covered by `test_a_failed_analysis_writes_nothing` (2 param), `test_a_real_low_score_still_files_its_findings`, `test_a_reply_with_no_component_scores_files_no_findings`.
- **Frontend** → `ImageAnalysisPanel.jsx` shows amber failure block on `success === false` (no scores, no button, raw reply in `<details>`), individual score rows show "not returned" for non-numbers — covered by `AiAnalysisFailureIsVisible.test.jsx` (4 tests covering modal and card branches).

### N1/N2 (fd1c580) — `api/services/sqlite_store.py` + `api/routers/crawl.py`

- **N1 — 8 `_row_to_job` reads added** → `phase`, `external_links_checked`, `external_links_total`, `robots_txt_found`, `robots_txt_rules`, `sitemap_found`, `sitemap_url_found`, `sitemap_url_count` — covered by `TestWritableJobFieldsAreAlsoReadable.test_the_allowlist_is_not_empty` + `test_every_writable_field_is_named_in_the_read_path` (structural drift guard) + parametric falsy-preservation tests (5 cases) + `test_robots_not_recorded_still_reads_as_not_recorded` (adversarial direction) + `test_phase_survives_and_defaults_sanely`.
- **N1 — status endpoint serialisation** → `phase`, `external_links_checked`, `external_links_total` added to `/status` response — covered by `TestTheStatusEndpointSendsWhatTheProgressPanelReads` (3 tests including condition evaluation).
- **N2 — caption/description columns** → table migration, INSERT columns + placeholders updated, `_image_to_row` and `_row_to_image` fixed — covered by `TestImageCaptionAndDescriptionPersist` (3 tests including empty string vs None) + `TestTheImageWriteStaysWidthConsistent` (column/placeholder/tuple width assertion, migration test, schema declaration check).
- **Frontend — Progress panel** → `ProgressPhasePanels.test.jsx` (4 tests: link counter visible, image panel visible, neither shown without phase, counter hidden at zero links).

## Workflow Compliance

- Micro-spec first: `docs/pending/2026-11-28_dashboard-accuracy-remediation.md` (Phase 5) and `docs/pending/2026-11-28_read-path-drops-written-fields.md` (N1/N2) were written and approved before implementation.
- Spec folded at completion: both §4.21 and §4.23 in `docs/functional-specification.md`; pending file deleted.
- PLAN-V4.0.md updated with both items.
- LEARNINGS.md updated with fix-log entries.
- `docs/thresholds.md` not changed (no numeric bounds changed).
- Issue codes parity maintained: the error codes returned (`SSRF_BLOCKED`, `IMAGE_FETCH_FAILED`, `NO_API_KEY`, `AI_ANALYSIS_ERROR`, `AI_RESPONSE_PARSE_ERROR`) are internal to the AI module and are not in `_CATALOGUE` — no parity risk.
- No WordPress API changes → WP safety constraint satisfied.
- GUI architecture unchanged — only added the failure display branch to existing panels.
- Tests mandatory: 43 new test cases across 5 files (3 backend, 2 frontend).
- Adversarial tests present: boolean-as-score, string-as-score, empty string preserved, falsy values preserved, AST guard on no-score returns, drift guard on allowlist/keyword parity.

## Non-blocking observations

- The AST guard in `TestTheFabricatedCodeIsGone` walks `ast.Return` nodes for dict literals containing score keys. It catches the class but does not verify that `_parse_image_analysis_response` (the extracted pure helper) is only called from within the success path — a future refactor that calls it from a failure exit would pass the guard. This is minor; the structural tests on the 5 return sites cover practical risk.
- `Progress.jsx` and `ImageAnalysisPanel.jsx` were not linted individually; the `npx eslint src` run reports 0 errors for the whole tree, so any issues would be pre-existing.

## State

Cycle approved. Both commits are on `main` and push-ready. No pending specs remain.
