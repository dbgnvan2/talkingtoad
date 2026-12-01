# Why the robots.txt BOM enumeration came up short twice (2026-11-30)

Not canonical. The behaviour this cycle shipped is specified in
`docs/functional-specification.md` §4.45–§4.47; this file holds the process
findings, which the fifth Phase 9 gate asked to be kept out of the
specification. Nothing here is a claim the suite checks.

## The sequence

1. **§4.45** fixed a BOM defect in one display filter and stripped the BOM at
   that reader.
2. **§4.46** found the same root cause in `_parse_robots` and in a second
   display filter, fixed both the same way, and published "all three places
   this rule is applied". `robots.py` carried a comment saying "this is the
   third and last site".
3. **The fourth gate** found `api/services/ai_readiness.py`, which read
   `RobotsData.raw_text` through two line walkers of its own and stripped
   nothing — so the defect was still live on the AI-readiness path, where it
   turned `AI_BOT_BLANKET_DISALLOW` into `AI_BOT_NO_AI_DIRECTIVES`: the most
   severe AI-access state shown as the most benign.

## Why reading the code was the wrong instrument

Each round fixed the consumers it could see and then asserted completeness from
that reading. Two things made the reading short in the same direction both
times:

- `api/services/` is not where anyone looks for a robots.txt parser. The file
  is named for what it reports, not for what it parses.
- `ai_readiness.py` is the *third* independent implementation of a robots.txt
  parser in this repo, after `RobotFileParser` and `_parse_robots`'s manual
  second pass. That is **P13** — one rule with several implementations — and it
  is also what made a single invisible character reachable four different ways.

The published counts were **P6**: status claims about an artifact, written at
the moment of least knowledge and never checked against it. `grep -rln
"\.raw_text" api/` returns five files and takes a second to run. The previous
fix-log entry had recommended exactly that grep, on a different pattern, and it
was not run. A recommendation in a fix log is not a control.

## The rule that came out of it

**If the correctness of a fix depends on having enumerated every site it
applies to, the enumeration is the defect.** Hold the invariant where the data
is built, and enumerate mechanically or not at all. §4.47 moves the strip into
`RobotsData.__init__` and deletes the two consumer strips, because a strip that
can no longer fire asserts that stripping is the reader's job — the belief that
let the fourth consumer survive.

A secondary rule, from the same fix: **a failure a primitive makes impossible
beats a failure a test catches.** `lstrip` takes a character set, so it removes
a *run* of BOMs and admits the typo `lstrip("\ufeffU")`, which eats the `U` of
`User-agent`; §4.46 recorded that typo as a mutation a test had to catch.
`removeprefix` takes a string, so neither failure is expressible.

## What the published-count check found when it was first run

The gate also found a stale test count in §4.45 — the third gate in a row to
correct a count in that family. Pinning the seam figures with a script had been
treated as a narrow lesson about those particular integers. Measuring every
`(N tests)` claim in the functional specification found **three more already
wrong** in sections the batch never touched:

| Claim | Published | Collected |
|---|---|---|
| `test_issue_evidence.py` | 51 | 61 |
| `test_web_vitals.py` | 46 | 43 |
| `test_wp_audit.py` | 27 | 43 |

None was reachable by reading. `tests/test_spec_test_counts_are_real.py` now
measures them. The fifth gate then found that the first version of that test
matched only the parenthesised spelling and had skipped an em-dash claim which
was also wrong (16 published, 26 collected) — a parity check that covers one of
two spellings reports a clean class it never read.

## The harness failure, three times in one session

Writing the escape `\ufeff` and passing it through a shell heredoc or argument
converts it to the single character `U+FEFF`. A mutation script built that way
searches for text the file does not contain, changes nothing, and the suite
comes back green — **indistinguishable from "no test covers this mutation"**.
Two of three attempts failed loudly on an assertion; one ran as a silent no-op.
`tests/tools/mutate_robots_bom.py` therefore asserts each pattern is present
before mutating and builds the escape from `chr(92)`. Recorded in
`LEARNINGS.md` as occurrences three-of-five.
