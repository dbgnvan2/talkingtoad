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

---

## Gate 4: the fourth consumer (M6-M9)

The fourth QA gate found the fix above incomplete. `api/services/ai_readiness.py`
read `RobotsData.raw_text` without stripping, so the BOM defect was still live
on the AI-readiness path, and both the code comment ("the third and last site")
and functional-specification 4.46 ("all three places this rule is applied")
were false. The invariant moved to `RobotsData.__init__`; the two
consumer-level strips were deleted; both remaining strips changed from `lstrip`
to `removeprefix`. Full account: functional-specification 4.47.

Re-run these with `./venv/bin/python tests/tools/mutate_robots_bom.py`, which
checks its own output against this table and restores the file byte-identical.

| # | Mutation | Tests red | What it proves |
|---|---|---|---|
| M6 | `__init__` invariant removed, `_parse_robots` strip left in place | 8 | This is precisely the state M1-M5 shipped as complete. Eight tests now refuse it, where before none existed to. |
| M7 | `lstrip("\ufeff")` instead of `removeprefix("\ufeff")` | 2 | A character set removes a *run*; a second `U+FEFF` is content. Small count because only two tests turn on that distinction, which is the entire behavioural difference. |
| M8 | `lstrip("\ufeffU")` -- the typo that eats `User-agent`'s `U` | 18 | The failure M5 recorded as caught-by-test is now unexpressible in the shipped primitive; measured here against the old one to show the test net still holds if someone reverts it. |
| M9 | `strip()` instead -- the wrong primitive entirely | 11 | `.strip()` is what every one of these four consumers already called, and it does nothing to a BOM. This is the original defect, re-injected. |

### A harness failure that invalidated the first two attempts

The first run of M6-M8 reported `31 passed` for every mutation. The mutations
had matched nothing: writing the six characters `\ufeff` through a shell
heredoc or a command-line argument yielded the single character `U+FEFF`, so
each pattern searched for text the file does not contain. `assert count >= 1`
caught two of them loudly; one ran as a silent no-op and reported a green
suite, which is indistinguishable from "no test covers this".

This is the third time in one session that this conversion produced a false
reading. The rule now applied: **a mutation that matches nothing must fail
loudly, and the pattern must not be written in a form a shell can
reinterpret.** `tests/tools/mutate_robots_bom.py` builds the escape from
`chr(92)` and asserts each pattern is present before mutating.

