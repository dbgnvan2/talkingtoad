# QA Gate — Phase 6: SSRF + sitemap cycle guard

**Date:** 2026-11-29
**Range:** `254a389^..e2bd1b1` (2 commits on `main`)
**Spec:** `docs/pending/2026-11-28_dashboard-accuracy-remediation.md` §8

---

## Verdict: APPROVED

---

## Evidence

| Check | Command | Result |
|---|---|---|
| Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **5926 passed, 0 failed** |
| Frontend suite | `npx vitest run` | **412 passed, 53 files** |
| Lint changed files | `git diff --name-only … \| grep jsx` | No JSX/JS changed in this cycle — N/A |
| Static scan: dangerous patterns | `grep -En 'os\.system\|shell=True\|eval\(|exec\(|pickle'` on diff | **None found** |
| Static scan: secrets/tokens | `grep -E 'password\|secret\|api_key\|token'` on diff (excluding env names) | **None found** |
| Static scan: SQL injection | `grep -E 'f["\x27]SELECT\|f["\x27]INSERT'` on diff | **None found** |

## Spec §8 acceptance criteria

| Criterion | Status |
|---|---|
| Class-level test fails on unguarded `AsyncClient` | `test_the_scan_finds_the_known_constructions` + `test_the_utility_endpoints_use_the_guarded_factory` |
| Class-level test also catches `httpx.Client` (sync) | `test_the_scan_sees_synchronous_clients_too` + `test_fetch_page_uses_the_guarded_factory` |
| Redirect to private IP refused on the hop | `test_a_redirect_to_an_internal_address_is_not_followed` |
| Self-referencing sitemap index terminates | `test_a_self_referencing_index_does_not_recurse_forever` |
| Mutual cycle between two indexes terminates | `test_a_mutual_cycle_between_two_indexes_terminates` |
| Deep chain bounded by depth cap | `test_a_deep_chain_is_bounded` |
| Child sitemap URLs checked against SSRF | `test_a_child_naming_an_internal_address_is_refused` |
| Normal sitemap resolution still works | `test_a_normal_index_still_resolves_every_child` |
| Robots endpoint is SSRF-safe | `test_an_internal_robots_url_is_not_fetched` |
| Public page fetch still succeeds | `test_a_plain_public_page_still_comes_back` |
| Utility endpoints use guarded factory | `test_the_utility_endpoints_use_the_guarded_factory` |

## Spec compliance

| Check | Status |
|---|---|
| `docs/functional-specification.md` updated with §4.24 (Phase 6 narrative) | ✅ |
| `docs/thresholds.md` carries `_MAX_SITEMAP_DEPTH = 6` | ✅ |
| Pending spec file still present (Phases 7+ not shipped) | ✅ — expected |
| Issue codes parity (registry ↔ issueHelp.js ↔ issue-codes.md) | Not touched in this cycle — unchanged |
| WP safety (no URL-change API, domain validation) | No WP code touched — unchanged |
| GUI architecture unchanged | No frontend files touched — unchanged |
| Tests mandatory, adversarial included | 15 tests, each covering one attack surface + happy path |
| Unpushed commits: only pending spec docs | `e2bd1b1`, `254a389` — implementation commits, not docs-only |

## Notes

- **Scope was narrow and clean:** only `sitemap.py`, `advisor.py`, and `fetcher.py` (new sync factory) plus the single test file. No drive-by refactors.
- **The class test found its own bug:** it originally matched `AsyncClient` only, shipped, then `e2bd1b1` widened it to also catch `httpx.Client` and fixed `advisor.py:_fetch_page` — the one synchronous client in the entire repo. That is the pattern the spec demanded.
- **The sync factory is minimal:** `make_ssrf_guarded_sync_client` mirrors the async version but calls `is_ssrf_safe()` directly (no `asyncio.to_thread` — no event loop to protect, one page per request). The test `test_the_scan_sees_synchronous_clients_too` pins it.
- **Threshold alignment:** `_MAX_SITEMAP_DEPTH = 6` is already in `docs/thresholds.md` (the "Sitemap index nesting followed" row). No thresholds.md edit needed.
- **Functional-spec fold:** §4.24 in functional-specification.md matches the spec's acceptance language. The pending file remains because Phases 7–9 are not shipped — correct.

## State

- **Branch:** `main` (unpushed: 2 commits)
- **Pending spec:** still exists at `docs/pending/2026-11-28_dashboard-accuracy-remediation.md` — Phases 7+ not yet implemented
- **Unpushed:** `e2bd1b1`, `254a389` — implementation, not pending-spec docs
