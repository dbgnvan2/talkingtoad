---
status: proposal
phase: 9
parent: docs/pending/2026-11-28_dashboard-accuracy-remediation.md §12.5 (B4, B5)
date: 2026-11-30
---

# Phase 9 — B4 and B5, re-scoped against the code as it stands

Phase 8 closed on 2026-11-30. The parent spec names Phase 9 as "B4, B5
decomposition". Before specifying it I measured the four targets, and two of
the parent's four figures are now wrong. This spec restates the phase against
what is actually there, and proposes an order that puts a confirmed accuracy
defect ahead of the refactor.

## 1. What the targets actually measure today

| Target | Parent spec | Measured 2026-11-30 | Note |
|---|---|---|---|
| `run_crawl` (`api/crawler/engine.py`) | 1,465 | **1,693** | Grew. Phases 1–8 added disclosure state to it. |
| `check_page` (`api/crawler/issue_checker.py`) | 633 | **27** | **Already done.** The Cycle K `checkers/` split delivered it. |
| `generate_pdf_report` (`report_generator.py`) | 623 | **623** | Unchanged. |
| `generate_excel_report` (`excel_generator.py`) | 517 | **517** | Unchanged. |

So half of B4 is complete and should be closed as such rather than re-planned.
B5 is untouched. `run_crawl` is worse than when the parent spec was written,
which is expected: eight phases of "announce what was dropped" all landed in
this function.

Phase 0's gate on B4 is satisfied: `tests/test_store_roundtrip_contract.py`
and `tests/test_not_measured_vs_measured_clean.py` are green (161 passed,
1 skipped).

## 2. The structure of `run_crawl`, and where the seams are

`run_crawl` is lines 515–2207. Its body is one statement: a 1,660-line
`async with make_client() as client:`. Inside it, the phases run strictly in
sequence and each has a clear boundary:

| Seam | Lines | Size | Shared mutable state on exit |
|---|---|---|---|
| A. Preflight and discovery | 556–759 | ~200 | `robots_data`, `sitemap_result`, `sitemap_url_set`, 5 `_sitemap_*`/`_robots_*` locals, early issues |
| B. Queue and budget setup | 760–855 | ~95 | 20 locals, all initialisation |
| C. The BFS page loop | 856–1222 | **365** | `all_pages`, `all_issues`, every counter |
| D. External-link checking | 1223–1563 | ~340 | `external_*` counters, `broken_link_sources` |
| E. Image measurement | 1564–1926 | ~360 | `all_images`, `images_measured`, `images_measurable` |
| F. Aggregation and cross-page | 1928–2183 | ~255 | rewrites `all_issues`, builds `orphan_detection`, `sitemap_coverage` |
| G. Result assembly | 2184–2207 | 24 | — |

B and G are the only seams with no entangled output state. A is close. C, D and
E are where the mutable disclosure state lives, and that is the whole risk of
B4 — see §4.

## 3. Item 9.1 — the three result-construction sites disagree (accuracy, do first)

> **FOLDED 2026-11-30** into `docs/functional-specification.md` §4.43. Shipped.

**This is a confirmed defect, not a refactor.** `run_crawl` constructs
`CrawlResult` in three places, and each passes a different subset of the 23
fields. The rest default.

| Site | Path | Fields passed | Defaulted |
|---|---|---|---|
| `engine.py:2184` | normal completion | 22 of 23 | `cancelled` (correctly False) |
| `engine.py:859` | cancelled mid-crawl | 14 of 23 | `analysis_coverage`, `scope_skipped`, `sitemap_coverage`, `broken_link_sources`, `images`, and all four `images_*` |
| `engine.py:544` | early abort | 5 of 23 | 18 fields, including every `_robots_*` and `_sitemap_*` |

Sixteen of the 23 fields are disclosure — "what we did and did not measure" —
rather than findings. Defaulting one does not produce a blank; it produces a
confident zero.

**Measured.** A crawl cancelled after two pages, each carrying the same two
images, reports:

```
pages:              ['https://example.com/', 'https://example.com/two']
distinct image URLs on the parsed pages: 2
images_seen_total = 0      <- should be 2
images_collected  = 0
analysis_coverage = {}     <- should be _build_analysis_coverage(settings)
```

`images_seen_total` defaults to 0, so the pair reads "collected 0 of 0 seen" —
a site with no images. The class docstring on that very field forbids it,
citing P9 and rule 6: "When these differ, every surface must say 'analysed N of
M' rather than implying full coverage." And the same call three lines above
makes the point explicitly for external links:

> Item 4.3: a cancelled crawl checked NO external links, so the honest pair is
> "checked 0 of N seen" — not 0 of 0, which would read as a site with no
> outbound links.

The images pair gets exactly the treatment that comment rejects. Item 4.3 fixed
this for external links at this construction site and did not fix it for
images, and nothing failed, because no test asserts the cancelled path's
disclosure fields. `scope_skipped` is wrong in the same way — the cancelled
site computes `len(scope_skipped_urls) + len(queue)` for `orphan_detection`
two lines earlier and then does not pass `scope_skipped` at all.

**Fix.** One assembly point. `run_crawl` ends by building the result from an
explicit disclosure record that each phase writes into, so a field cannot be
omitted by an exit path — the early-abort and cancelled paths fill in what they
know and mark the rest with its stated not-measured value, never the
dataclass default.

**Acceptance.**
- A crawl cancelled after N pages with images reports `images_seen_total` equal
  to the distinct image URLs seen by then, and `images_collected` 0 with a
  reason — never 0 of 0.
- A cancelled crawl reports `analysis_coverage` for the settings it ran under.
- A cancelled crawl with scope filtering reports a non-zero `scope_skipped`.
- The early-abort path at `:544` states a reason for every field it cannot
  measure rather than defaulting it.
- Adversarial: a test that constructs `CrawlResult` with every field left to
  its default and asserts that no surface renders it as a measurement.

## 4. Item 9.2 — the disclosure-completeness test (the net B4 needs)

> **FOLDED 2026-11-30** into `docs/functional-specification.md` §4.43. Shipped as
> `tests/test_crawl_result_discloses_what_it_measured.py` (14 tests). Landed red
> in commit `b42b610` before the fix, as specified.

The suite has 6,471 tests and not one of them would have caught §9.1. The
reason is the same one Phase 0 was written for: volume is not coverage. A
refactor of `run_crawl` without this test is a refactor whose single most
likely failure mode is invisible.

**File:** `tests/test_crawl_result_discloses_what_it_measured.py` (new)

By reflection over the `CrawlResult` dataclass, for **each exit path** of
`run_crawl` (normal, cancelled, early abort): assert every disclosure field is
either populated from a real measurement or carries its stated not-measured
value. A field that genuinely cannot be known on a path is named in an explicit
`_UNKNOWABLE_ON_PATH` map with a comment saying why — the same discipline as
Phase 0.1's `_KNOWN_UNPERSISTED`, and for the same reason: an escape hatch you
have to write down is one you have to justify.

Reflection, not a hand-written list, so a field added later is covered the day
it is added. This test must **fail before 9.1** on the four `images_*` fields,
`analysis_coverage` and `scope_skipped` of the cancelled path.

## 5. Item 9.3 — B5 before B4

`generate_pdf_report` (623) and `generate_excel_report` (517) are leaf code:
nothing reads their internals, they hold no crawl state, and their output is a
file that a test can assert against. 1,140 lines in two functions, decomposable
at low risk.

Do B5 first. It removes real weight, and it does it on the two functions where
a mistake shows up as a malformed report rather than as a silently missing
disclosure field.

**Acceptance.** Byte-identical output on a fixture job before and after, for
both generators; the existing export tests green; no new public function
without a test.

## 6. Item 9.4 — B4, and my recommendation on how far to take it

> **FOLDED 2026-11-30** into `docs/functional-specification.md` §4.44.
> Seam A shipped. **Seam B was measured and dropped**: 12 of the 26 values
> crossing its boundary are fields `_finish` discloses, so extracting it
> would undo item 9.1. Seam G shipped earlier as item 9.1. Seams C, D and E
> remain out of scope, as this section says.

**Recommendation: do not decompose `run_crawl` as a programme. Take the two
pieces that pay for themselves and stop.**

The parent spec calls B4 "the one that matters" because that is where the
defect density is. That was true when it was written. Eight phases have since
gone through this function specifically to fix those defects, and what remains
in it is not undiagnosed complexity — it is 1,693 lines of sequential phases
plus the disclosure state those phases earned. The locals *are* the disclosure
state. A decomposition that threads them through a context object has exactly
one likely failure mode, and it is dropping one — which is P2/P9, the defect
class this entire programme exists to remove. The refactor's risk profile is
the programme's objective, inverted.

What is worth doing, in this order, one commit each, with §9.2 green throughout:

1. **Seam G, the result assembly** — this is §9.1 and it is worth doing on its
   own merits. It removes the three-way disagreement structurally.
2. **Seam B, queue and budget setup** (~95 lines) — pure initialisation,
   returns a frozen settings-and-budget record. No output state, no risk.
3. **Seam A, preflight and discovery** (~200 lines) — returns a discovery
   record holding the `_robots_*` and `_sitemap_*` values that today are seven
   loose locals read 1,500 lines later. This one has real value beyond line
   count: it makes the early-abort path at `:544` able to report what discovery
   found, which today it cannot.

Then **stop and reassess**. Seams C, D and E (1,065 lines between them) are the
ones that carry mutable disclosure state across their boundaries. Extracting
them buys readability at the cost of the one risk worth avoiding. If they are
extracted later it should be one seam per cycle, each with its own gate, and
only once §9.2 has been green across a full phase.

**Acceptance for each extraction.** Behaviour identical: the full suite green,
§9.2 green, and a crawl of the `tests/fixtures` golden site producing a
`CrawlResult` equal field-for-field to the one produced before the change.

## 7. What this phase does not do

- No new issue codes, so no `_CATALOGUE`, `issueHelp.js` or `issue-codes.md`
  change.
- No new endpoints, so the API-contract test table is empty.
- No numeric bounds, so no `docs/thresholds.md` change, unless 9.4 seam B
  promotes a budget constant — in which case it goes there.
- No GUI change.
- `check_page` is closed as already delivered, not re-planned.

## 8. Order and cost

| Item | What | Risk | Why this order |
|---|---|---|---|
| 9.1 | One result assembly point; fix the three-way disagreement | Low | A confirmed accuracy defect. The product's goal, not maintenance. |
| 9.2 | Disclosure-completeness test | None | The net for everything after it. Must land red against 9.1. |
| 9.3 | B5 — decompose both report generators | Low | Real weight, assertable output, no shared state. |
| 9.4 | B4 — seams G, B, A only, then reassess | Medium | Stops short of the three seams whose extraction risks the defect class the programme removed. |

9.2 lands before 9.1 is fixed, red, so it is seen to catch the defect.
