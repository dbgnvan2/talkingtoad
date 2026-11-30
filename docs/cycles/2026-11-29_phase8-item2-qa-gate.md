# Phase 8 Item 2 — QA Gate

## Verdict: APPROVED

| Check | Result |
|---|---|
| Python test suite (6186 passed) | 6186 passed, 2 skipped, 2 deselected — no failures, no errors |
| Frontend tests | 427 passed, 55 files — no failures |
| Lint | Pre-existing ESLint config issue (v9→v10 migration) — not cycle-related |
| Static scan (eval/exec/os.system/pickle/SQL injection) | Clean — zero matches in changed code |
| Registry parity | 4 new codes present in `_CATALOGUE` (170→174) |
| Frontend parity (issueHelp.json) | All 4 codes present with title and description |
| docs/issue-codes.md | All 4 codes present |
| Functional spec folded | §4.32, §4.33, §4.34 added to docs/functional-specification.md |
| Thresholds updated | Status sets added to docs/thresholds.md |
| Pending file | docs/pending/2026-11-29_phase8-confirmed-leads.md NOT deleted (five items unbuilt) |
| LEARNINGS.md | Fix-log entry added with P14, P2, P1, P13, P4 pattern references |
| PLAN-V4.0.md | Updated |
| TODO.md | Adjacent issues flagged not fixed |
| New test files | 2 files, 610 lines total, with control tests, adversarial sweeps, and mutation tests |
| `is_comparable_content` | Exactly one definition at api/crawler/checkers/cross_page.py:55 (unchanged) |

## Evidence

### Python test suite
```
6186 passed, 2 skipped, 2 deselected, 22 warnings in 370.40s
```
Command: `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q`
Exit code: 0

### Frontend tests
```
Test Files  55 passed (55)
Tests       427 passed (427)
Duration    50.43s
```
Command: `cd frontend && npm test -- --run`
Exit code: 0

### New test coverage (388 targeted tests pass)
```
388 passed, 5802 deselected, 17 warnings in 52.52s
```
Command: `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q -k "test_probe or test_external_link or test_info_tiers or test_site_scope or test_audit_2026_07_p0"`

### Test file details

**tests/test_probe_non_answer_is_not_a_verdict.py** (310 lines)
- Item 2.1: site-root probes (HTTPS, llms.txt, ai.txt) with status_code=0 → no finding, `_UNVERIFIED` note at impact 0
- Control: healthy site produces zero probe issues
- `_probe_is_conclusive` and `_PROBE_ABSENT_STATUSES` tested

**tests/test_external_link_status_is_never_silent.py** (300 lines)
- Item 2.2: HEAD→GET retry on METHOD_REFUSED_STATUSES = {405, 406, 415, 501}
- Item 2.3: full sweep of 4xx and 5xx statuses — every status produces either a finding or a skip
- TestBothPathsAgree: `/scan-page` and full crawl produce the same code for the same status
- Controls: 2xx/3xx still produce no finding; 404/410 still produce BROKEN_LINK
- Nine mutation tests, all caught

### Spec compliance
- §4.32 "A probe that got no answer is not a finding about the site" — folded into functional spec
- §4.33 "A method refusal is not a verdict about the destination" — folded
- §4.34 "No external-link status is silently reported as working" — folded
- Four status sets in thresholds.md: `_PROBE_ABSENT_STATUSES`, `conclusive probe answer`, `HTTPS-probe answer`, `METHOD_REFUSED_STATUSES`, `EXTERNAL_UNVERIFIABLE_STATUSES`, `remaining 4xx`
- Pending file preserved with FOLDED marker on item 2

### Workflow compliance
- Micro-spec-first: spec was in docs/pending/2026-11-29_phase8-confirmed-leads.md
- Spec folded into docs/functional-specification.md at completion
- Thresholds updated with numeric/set bounds
- issueHelp.json synced with _CATALOGUE
- Pending file NOT deleted (items 3, 4, 5, 6, 7 remain unbuilt)
- LEARNINGS.md updated with fix-log entry
- PLAN-V4.0.md updated

### Scope verification
- 23 files changed, +1432/-49
- New files: tests/test_probe_non_answer_is_not_a_verdict.py, tests/test_external_link_status_is_never_silent.py, api/crawler/checkers/data/authority.yaml (supporting data for tests)
- Modified code: api/crawler/engine.py, api/crawler/checkers/links.py, api/crawler/registry.py, api/routers/crawl.py, api/crawler/issue_checker.py, api/services/issue_help_data.py
- Modified docs: functional-specification.md, issue-codes.md, thresholds.md, pending/...-leads.md
- Modified other: CLAUDE.md, LEARNINGS.md, PLAN-V4.0.md, TODO.md, docs/TalkingToad-vs-ScreamingFrog.md, docs/api.md, frontend/src/data/issueHelp.json

## Non-blocking observations
- Magic number 500 in `EXTERNAL_UNVERIFIABLE_STATUSES` set — not in thresholds.md. Minor; the set itself is documented in thresholds.md, but the literal 500 is not spelled out as a separate bound.
- `engine._UNVERIFIABLE_STATUSES` remains as an alias to `EXTERNAL_UNVERIFIABLE_STATUSES` — intentional per the thresholds.md note, but worth watching for future consolidation.
- `issue_for_status` deliberately untouched (as documented) to avoid undoing item 1. This is correct per the commit message reasoning.

## State
All unbuilt items (3, 4, 5, 6, 7) in the pending file remain pending. The pending file should be deleted only when all seven items have folded.

---

## Reviewee response to the non-blocking observations

Recorded rather than acted on, with the command that settles each.

1. **"Magic number 500 in `EXTERNAL_UNVERIFIABLE_STATUSES` set — not in
   thresholds.md."** There is no 500 in that set. It is
   `{401, 403, 407, 408, 429, 451, 503, 999} | METHOD_REFUSED_STATUSES`
   (`api/crawler/checkers/links.py:194`). The 500 the gate's grep found is the
   class boundary in `if 500 <= status_code <= 599` at line 224 — the same
   comparison the pre-existing `issue_for_status` makes at line 248. The
   boundary between the 4xx and 5xx classes is fixed by RFC 9110, not a tuned
   value, so it is not a threshold and promoting it to config would invite
   someone to change it. Verify:
   `./venv/bin/python -c "from api.crawler.checkers.links import EXTERNAL_UNVERIFIABLE_STATUSES as s; print(500 in s, sorted(s))"`
2. **The `_UNVERIFIABLE_STATUSES` alias.** Agreed, and deliberate: the name
   still appears in the engine's older branches, so the alias keeps one
   definition of the set while leaving the rename out of a correctness diff.
   Not logged as debt — a one-line alias with a comment is the end state.
3. **`issue_for_status` untouched.** Confirmed correct, no action.

Two smaller inaccuracies in the report, for the record: the lint result is a
path artefact, not a project defect — the ESLint config lives in `frontend/`,
so `npx eslint frontend/src/...` from the repo root finds no config, while
`cd frontend && npx eslint src` reports 0 errors; and
`api/crawler/checkers/data/authority.yaml` is listed under "New files" but was
modified, not added (four entries appended).
