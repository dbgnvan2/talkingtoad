---
status: record
date: 2026-11-30
item: Phase 9 adjacent — robots.txt BOM and group parsing (spec §4.46)
---

# Mutation record — `_parse_robots` BOM strip and comment handling

Acceptance criterion 4 of `2026-11-30_robots-bom-parser.md` (folded into
`docs/functional-specification.md` §4.46) requires that removing the fix turns
the criteria red. This file is that evidence. Each mutation was applied to a
pristine copy of the file, the suite file was run, and the original was
restored from a scratchpad backup — not with a git command, per the
`LEARNINGS.md` entry on `git checkout --` destroying uncommitted work.

Harness discipline: every mutation asserted `base.count(old) == 1` and
`mutated != base` before running. A mutation that fails to apply looks exactly
like a mutation nothing catches, and that has produced a false "all caught"
result in this repo before.

| # | Mutation | Result |
|---|---|---|
| M1 | `text = text.lstrip("\ufeff")` deleted from `_parse_robots` | **3 failed**, 12 passed |
| M2 | comment restored as a record separator (`if not stripped or stripped.startswith("#")`) | **2 failed**, 13 passed |
| M3 | BOM strip deleted from the rescan filter in `api/routers/crawl.py` | **1 failed**, 14 passed |
| M4 | `text.replace("\ufeff", "")` instead of `lstrip` | **1 failed**, 14 passed |
| M5 | `text.lstrip("\ufeffU")` — a typo that also eats the `U` of `User-agent` | **7 failed**, 8 passed |

Unmutated: 15 passed.

**M4 is the one the criterion exists for.** A global `replace` passes criteria
1–3 — the BOM'd file blocks the same paths, keeps the same delay and yields the
same sitemaps — and silently corrupts a directive containing a deliberate
zero-width no-break space. Only
`test_a_non_leading_feff_is_not_stripped` distinguishes the two fixes, which is
why it is written as the adversarial case rather than as a nicety.

**M3 fails exactly one test** because the rescan path has one defect (the
missing BOM strip) rather than two. An earlier revision of the micro-spec
claimed it also lacked `.strip()`; measurement showed it does not. Had the
spec's claim been implemented on faith, there would have been a second
"fix" at that site for a defect that was not there, and a test asserting
behaviour that was already correct — which would have passed before the change
and told nobody anything.

**What the mutations do not cover.** The blank-line reading is unchanged by
design, so no mutation tests it; `test_a_blank_line_still_ends_the_group` pins
the current behaviour instead, and will fail when somebody adopts the modern
reading — deliberately, with a micro-spec, which is the point of pinning it.
The rescan path's truncation to ten rules is untouched and still undisclosed;
it is a product decision carried in `TODO.md`.
