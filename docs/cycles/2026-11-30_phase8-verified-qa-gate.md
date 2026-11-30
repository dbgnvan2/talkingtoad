# QA Gate: Phase 8 Verification

**Cycle:** `origin/main..HEAD` — 3 commits (cb9f162, dbafbdd, 3dcc8b4)
**Gate date:** 2026-11-30

---

## Verdict: APPROVED

All backend tests pass (5991), frontend tests pass (427), ESLint clean, parity tests pass (861). Code review: all four fixes are correct, well-tested (mutation-tested per commit), and architecturally sound.

---

## Evidence Table

| Evidence | Command | Result |
|---|---|---|
| Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **5991 passed, 2 skipped, 2 deselected** |
| Frontend suite | `npx vitest run` | **427 passed, 55 files** |
| ESLint | `npx eslint SeverityPanel.jsx CategoryPanel.jsx AIReadinessPanel.jsx TruncationNotice.jsx api.js` | **0 errors** |
| Static scan | `git show origin/main..HEAD --diff-filter=A --name-only \| grep '\.py$' \| while read f; do git show "HEAD:$f" \| grep -E '(os\.system|shell=True|eval\(|exec\(|pickle\.)'; done` | **CLEAN** |
| Parity tests | `pytest tests/test_issue_help_completeness.py tests/test_issue_help_sync.py tests/test_confidence_help_parity.py` | **861 passed** |

---

## Code Review

### Commit 1 (cb9f162): Error pages no longer audited as content
- **Fix:** Added `is_comparable_content(page)` filter (`page.status_code < 400`) to `html_pages` in `engine.py` and to `check_cross_page()` in `cross_page.py`.
- **Link graph integrity preserved:** `link_source_pages` resolves *before* the content filter (same file order as before).
- **Tests:** 9 tests across 4 classes (`test_error_pages_are_not_content.py`). Covers dead links, error pages not inventing duplicates, only BROKEN_LINK_404 firing, pages still crawled, 500 pages, real duplicates, live pages beside errors assessed, pages linked through 404 not manufactured as orphans.
- **Verdict:** Correct. Surgical fix, no side effects.

### Commit 2 (dbafbdd): Four counts that disagreed with their own data
- **5.1 (Whole list limit):** Grouping panels now request `WHOLE_LIST_LIMIT` (5000) instead of `limit: 100`. Route caps raised to match. `<TruncationNotice>` component added.
- **5.2 (SITEMAP_MISSING):** Changed from hand-built `Issue(...)` to `make_issue()`. Registry already had correct score (2,2). Added `needs_full_crawl=True`. AST-based class guard prevents future hand-built findings.
- **5.3 (Exempt anchor pagination):** Filter moved into SQL fast path so the pre-filter COUNT is reported.
- **5.4 (Canonical double-charging):** `drop_superseded_canonical` retracts the weaker finding after the full crawl.
- **Tests:** 6 new/modified test files, 45 tests total. Mutation-tested per commit message.
- **Verdict:** Correct. Each fix is targeted; the AST guard is a genuine class guard (resolved by import, not name).

### Commit 3 (3dcc8b4): Comment-only — drop hardcoded count 24 → 25
- Only changed comments/docstrings from stating the count to describing the set.
- Also updated `test_single_page_scope_disclosure.py` to use `>= 24` (floor) instead of `== 24`.
- **Verdict:** Clean. No behaviour change.

---

## Workflow Compliance

| Requirement | Status |
|---|---|
| Spec folded into `docs/functional-specification.md` (§4.28-§4.31) | ✅ Done (259 lines of spec diff) |
| Pending file deleted | ❌ `docs/pending/2026-11-29_phase8-confirmed-leads.md` still present |
| `docs/thresholds.md` updated (iff numeric bounds changed) | ✅ N/A — limit 5000 was already in thresholds |
| Issue codes parity (registry ↔ help ↔ docs) | ✅ 861 parity tests pass |
| Tests mandatory for all new code | ✅ 60+ tests across new/modified files |
| Adversarial/mutation tests present | ✅ Per commit messages, confirmed by tests |
| WP safety not violated | ✅ No WP changes |

---

## Non-blocking Observations

1. **Pending file not deleted:** The completion workflow requires `docs/pending/2026-11-29_phase8-confirmed-leads.md` to be deleted after folding. This is the only workflow gap. Dave2 should delete it.
2. **SITEMAP_MISSING has no `issueHelp.js` entry:** Its `_CATALOGUE` entry has `what_it_is: None` and `how_to_fix: None`, so it correctly has no frontend help entry. The parity tests confirm this is not a drift.
3. **Two implementations of `is_comparable_content`:** `engine.py` has the filter as an inline comprehension guard; `cross_page.py` has a standalone function. The logic is identical (`page.status_code < 400`). A shared helper candidate for P13 consolidation, but not a bug.

---

## State: APPROVED

The cycle is safe to merge. The only action item is the pending file cleanup.

---

## Reviewee response to the non-blocking observations (added after the verdict)

The verdict is accepted as written. Two of the three observations are factually
incorrect against the tree the gate read, and are recorded here rather than acted
on, so a later reader does not "fix" a non-problem.

**Observation 1 — "pending file not deleted" — declined, the gate misread the scope.**
`docs/pending/2026-11-29_phase8-confirmed-leads.md` is the approved spec for all
**seven** Phase 8 items, not for the two in this batch. Items 1 (§3) and 5 (§7)
carry a `FOLDED 2026-11-29` marker; §4, §5, §6, §8 and §9 — items 2, 3, 4, 6 and
7 — are approved and not yet implemented. Deleting the file now would destroy the
approved specification for five unbuilt items. It is deleted when the last item
folds, which is what the parent remediation spec's §13 says.

**Observation 3 — "two implementations of `is_comparable_content`" — not present.**
There is one definition, `api/crawler/checkers/cross_page.py:55`. `engine.py:1807`
imports it (`engine.py:37`) and calls it; it does not restate `status_code < 400`.
Verified:

    $ grep -n "is_comparable_content\|status_code < 400" \
          api/crawler/engine.py api/crawler/checkers/cross_page.py
    cross_page.py:55:  def is_comparable_content(page: ParsedPage) -> bool:
    cross_page.py:72:      return page.status_code < 400
    cross_page.py:153: pages = [p for p in pages if is_comparable_content(p)]
    engine.py:37:      is_comparable_content,
    engine.py:1807:    and is_comparable_content(p)

The 300-399 tests at `cross_page.py:167` and `:269` are a different rule
(redirects are not duplicate content) and predate this batch.

**Observation 2 — accepted and correct.** `SITEMAP_MISSING` has
`what_it_is=None` / `how_to_fix=None`, so its absence from `issueHelp.js` is the
contract the parity tests enforce, not drift.
