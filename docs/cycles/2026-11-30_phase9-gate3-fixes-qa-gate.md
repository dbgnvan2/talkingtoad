# QA Gate — Phase 9 gate-3 fix batch — e236ec4 (origin/main..HEAD, 6 commits)

**Verdict: REJECTED**

The engine change is correct and the four previous findings are materially improved.
The rejection is of six statements the diff makes about its own verification, none of
them about the product: the construction-site test still admits three aliasing shapes,
the TODO counter still cannot see a numbered item, the robots fixture still cannot see
a truncation above 253 characters, and three figures are attributed to a commit or a
file that does not support them. Every item is a one-line correction. No engine logic
change is required, and the two deferred parser defects should stay deferred.

```
QA GATE VERDICT: REJECTED

Range: origin/main..HEAD (6 commits)
  f74795a, fead42c, 49b3d84, bf086e6   [gated twice already]
  4b9089c  fix(engine): BOM'd comment shown as a directive (D1, D3, D4, obs 1/3)
  e236ec4  docs: fabricated derivation, withdrawn stability claim, two specs
HEAD:  e236ec4
Suite: 6523 passed, 3 skipped, 2 deselected (348.15s) — 0 failures
Frontend: 427 passed / 55 files
Static scan on added lines: 0 findings
Tree clean before this gate file was written; every mutation ran in a scratch
copy, never in the repo.

VERIFIED AS CLAIMED
  * D2's sequence is real, by AST at each commit: 1,535 (a2a5065) -> 1,548
    (f74795a, +13) -> 1,538 (49b3d84, -10). The 1,535+3 arithmetic is gone.
  * D4 is fixed: a BOM'd comment is no longer reported as a directive, and
    removing the BOM strip turns exactly 2 tests red.
  * The six filter mutations the batch records as caught are all caught.
  * Observation 1: Crawl-delay: 10 is reported AND crawl_delay_s == 10.0.
  * Observation 3: deleting the labelled shim leaves 22/22 green — no behaviour.
  * Observation 2: the stated rule DOES reproduce 26 crossing and 10 read by
    _finish at 959-1127, and the ten names are exactly the ten listed.
  * The two deferred parser defects reproduce as specced (blocked -> not
    blocked, delay -> None on a BOM; delay -> None after a comment).

REMAINING — six false statements in the diff (all mechanical)
  R1 §4.43 "the one evasion a call-site walk cannot see" — three more pass
     22/22: `from ... import CrawlResult as _CR`; `_X: type = CrawlResult`;
     walrus `(_W := CrawlResult)`.
  R2 §4.43 "at commit 49b3d84 ... 14 of the file's 22 tests" — the file had
     21 tests at 49b3d84. At HEAD it is 14 of 22 (measured 14 failed / 8 passed).
  R3 TODO test docstring "a new item in any shape is either counted or
     reported" — `1. [ ] ...` leaves 6/6 green, 22 items present, header 21.
  R4 robots docstring "all of which this closes" for dedupe / colon filter /
     [:300] — all three still pass 9/9 ([:300] because the fixture max is 253).
  R5 §4.45 says tests/test_robots_rules_are_rules.py has "8 tests"; it has 9.
  R6 §4.44 table: the seam-B row is labelled "pre-extraction 835-949" but
     carries 26/10; that range gives 28/12 under the section's own rule.
     26/10 is the current-file cut 959-1127. Relabel the row or give both.

DO NOT PUSH until R1-R6 are fixed; they are docstrings and two table cells.
No change to api/crawler/engine.py is needed.

PROCESS DEVIATION (recorded as asked): this is fix loop 3. The chdp skill
caps fix loops at two and says to stop and report. The loop continued under
the user's standing autonomous-overnight instruction, with the hard rule that
nothing is pushed without this gate's approval.

SCOPE: the two robots.py parser defects stay out of this diff.
Deferring them was the right call (details in the body).
```

Independent verification of the six commits. Read-only git only (`log`, `show`,
`diff`, `status`). Every mutation was applied to a copy of the tree at
`$HERMES_SCRATCH/gate3/copy` whose `api/crawler/engine.py` was confirmed
byte-identical to `HEAD` (sha256 `84572064…3be5b8`); the repo tree was never
written to and `git status --porcelain` was empty before and after. No `git
stash`, `checkout`, `restore`, `reset`, `clean` or `worktree` was run.

## Range and state

```
$ git log --oneline origin/main..HEAD    -> 6 commits, HEAD e236ec4
$ git rev-list --count origin/main..HEAD -> 6
$ git status --porcelain                 -> (empty)
$ git rev-parse HEAD                     -> e236ec4da5e3f75f38bb0ec34bc0b0ac9ff7132c
```

f74795a, fead42c, 49b3d84 and bf086e6 were gated twice previously. This gate
weights 4b9089c and e236ec4, the claimed fixes for D1-D4, and replays every
evasion the previous gate demonstrated before trying new ones.

## Evidence

Every row is a command run in this gate.

| # | Claim / check | Command | Result |
|---|---|---|---|
| 1 | Full backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6523 passed, 3 skipped, 2 deselected**, 22 warnings, 348.15s |
| 2 | Frontend | `cd frontend && npx vitest run` | **427 passed / 55 files**, 7.67s |
| 3 | Static scan, added lines | `git diff origin/main..HEAD -- '*.py'` filtered for secrets, `os.system`, `shell=True`, `eval(`/`exec(`, `pickle`, SQL f-strings | 0 findings |
| 4 | `run_crawl` span per commit (D2) | `ast` over `git show <ref>:api/crawler/engine.py` | 2eb6d10 **1715**, a2a5065 **1535**, f74795a **1548**, fead42c 1548, 49b3d84 **1538**, bf086e6 1538, 4b9089c **1544**, e236ec4 1544 |
| 5 | Test-file sizes at the cited commits | `git show <ref>:tests/…` + `grep -c` | `test_crawl_result_…`: **21 at 49b3d84**, 22 at 4b9089c and HEAD | 
| 6 | D1 replay: comment mentions `_complete()` | copy, append at module end, AST-verified | **1 failed, 21 passed** ✔ caught |
| 7 | D1 replay: `_FACTORY = CrawlResult` | copy | **1 failed, 21 passed** ✔ caught |
| 8 | D1 replay: correctly guarded two-line call | copy | **22 passed** ✔ false positive gone |
| 9 | **D1 fourth evasion: import alias** `from … import CrawlResult as _CR` | copy | **22 passed** ✘ |
| 10 | D1 fifth evasion: `_X: type = CrawlResult` (AnnAssign) | copy | **22 passed** ✘ |
| 11 | D1 sixth evasion: walrus `(_W := CrawlResult)` | copy | **22 passed** ✘ |
| 12 | TODO count, current file | 3 independent parses of the section | header **21**; dash items **21**; numbered items 0; any list start 21 ✔ |
| 13 | TODO + a numbered item `1. [ ] …`, inserted inside the section | copy, `test_todo_adjacent_count_is_real.py` | **6 passed** with 22 items and header 21 ✘ |
| 14 | TODO + `* [ ] …`, inserted inside the section (control) | copy | **2 failed, 4 passed** — the gate-2 evasion is genuinely closed ✔ |
| 15 | Robots: the six recorded mutations (S1-S6) | copy, `test_robots_rules_are_rules.py` | delete filter 7F/2P; drop comment half 5F/4P; drop blank half 5F/4P; `strip`→`lstrip` 3F/6P; `[:200]` 3F/6P; **remove BOM strip 2F/7P** — all caught ✔ |
| 16 | Robots: `[:300]` truncation (seventh attempt) | copy | **9 passed** ✘ |
| 17 | Robots: dedupe repeated rules | copy | **9 passed** ✘ (contradicts the docstring) |
| 18 | Robots: drop colon-less lines | copy | **9 passed** ✘ (contradicts the docstring) |
| 19 | Robots: `[:253]` (fixture max) | copy | 3 failed, 6 passed — caught, so only limits above 253 escape |
| 20 | 24th-field probe at HEAD | copy, add field + classify in `_DISCLOSURE` | **14 failed, 8 passed of 22** ✔ at HEAD |
| 21 | Message shim deleted | copy, delete the two `unknown` lines | **22 passed** ✔ no behaviour change |
| 22 | Seam B under the stated rule, stated cut | AST walk, bindings scoped to `run_crawl`'s own body | **[959,1127] crossing 26, read by `_finish` 10** ✔ names match the listed ten exactly |
| 23 | Same rule, the table's stated range | AST walk at 2eb6d10 | **[835,949] crossing 28, read by `_finish` 12** ✘ table says 26/10 |
| 24 | Seam B, literal reading (bindings inside nested defs too) | AST walk | 29 crossing / 11 finish — the doc does not say which reading |
| 25 | BOM'd robots.txt through `_parse_robots` | `_parse_robots(url, "\ufeff"+text)` | blocked **False**, delay **None**, sitemaps **1** ✔ spec §1 |
| 26 | Comment before `Crawl-delay` | `_parse_robots` | delay **None** ✔; blank line **None** ✔; repeated UA **10.0** ✔ spec §1b |
| 27 | Author identity | `git log --format='%an <%ae>' \| sort \| uniq -c` | **270** commits `Your Name <you@example.com>` at HEAD (268 before this batch) ✔ long-standing |
| 28 | Protected artefacts | `git diff --stat origin/main..HEAD -- docs/thresholds.md api/crawler/checkers/registry.py frontend/src/data/issueHelp.js docs/issue-codes.md` | all untouched ✔ correct — no codes, bounds, endpoints or GUI |
| 29 | Working tree / copy integrity | `git status --porcelain`, `sha256sum` | empty before this gate file was written; copy hash equals `HEAD` ✔ |

Two harness attempts were discarded before the rows above were trusted, and the
reason is the batch's own lesson: an insertion anchored on the first blank line
after `def _complete` landed inside that function's docstring, and a TODO item
appended at end-of-file landed in the *next* section. Both "applied" and both
changed no behaviour, so both reported a clean pass. Each was caught by a
control that must fail (the `_FACTORY` alias for D1, the `* [ ]` item for D3,
row 14) and by asserting the AST/parse sees the injected node rather than that
the string changed. Rows 9-11 and 13 are from the corrected harnesses.

## R1 — the alias evasion is not closed, and the text says it is

§4.43 now reads: "A separate test refuses any assignment binding `CrawlResult`
to another name, which is the one evasion a call-site walk cannot see."

`test_the_class_is_not_aliased_to_another_name` checks `ast.Assign` only. Three
shapes are not `ast.Assign` and leave both tests green (rows 9-11):

```python
from api.crawler.engine import CrawlResult as _CR      # ast.ImportFrom
def build(**f): return _CR(**f)                        # 22/22 pass

_X: type = CrawlResult                                 # ast.AnnAssign
def build(**f): return _X(**f)                         # 22/22 pass

def build(**f):
    keep = (_W := CrawlResult)                         # ast.NamedExpr
    return _W(**f)                                     # 22/22 pass
```

The claim that the alias is "the one evasion a call-site walk cannot see" is
false three ways. The import alias is the realistic one — an import is how a
new module in `api/` would obtain the class, and `as` is a one-token change.

Fix, either: add `ast.ImportFrom` (asname), `ast.AnnAssign` and `ast.NamedExpr`
to the alias test, and `_is_crawl_result` for the imported name; or reword
§4.43 to "refuses a module-level rebinding (`X = CrawlResult`)" and drop "the
one evasion". The docstring's "the alias case cannot be seen in the call itself,
so it is closed separately" has the same defect.

Credit where due: the two evasions that mattered (comment-on-line, `_FACTORY`)
are caught, and the multi-line false positive is gone (rows 6-8). The fix is a
large improvement; it is the universality claim that outruns it.

## R2 — a right number pinned to the wrong commit

§4.43: "Measured at commit `49b3d84`: adding a 24th field and classifying it
fails 14 of the file's **22** tests."

At 49b3d84 the file held **21** tests (row 5); the 22nd arrived in 4b9089c.
Measured at HEAD the probe gives 14 failed / 8 passed of 22, so "14 of 22" is
true of HEAD and false of the commit it is attributed to. This is the same
class as the D2 defect this batch exists to close — a figure and its
provenance disagreeing — one section higher in the same document, introduced
in the same edit. Fix: "21" at 49b3d84, or move the measurement to HEAD.

## R3 — the TODO counter still misses a top-level item form

The test is now correct for `-`, `*` and `+` and flags a non-checkbox bullet.
It counts neither numbered items nor flags them (row 13):

```
1. [ ] **A twenty-second adjacent** with a description long enough …
-> 6 passed; 22 items in the section; header 21
```

`_ITEM` is `^\s{0,3}[-*+] \[[ x]\]` and `_BULLET` is `^\s{0,3}[-*+]`, so an
ordered-list entry is invisible to both. The docstring's claim — "so a new item
in any shape is either counted or reported" — is therefore false, and the same
test can pass with the header wrong by one. One-line fix: `(?:[-*+]|\d+\.)`
in both patterns, or assert that the count of all top-level list starts
(`[-*+]|\d+\.`) equals the header.

## R4 — three mutations the docstring says are closed still pass

The new delay test is real and useful (observation 1 verified below), but its
docstring claims it closes "dedupe, a colon filter, a `[:300]` truncation and
dropping every `Crawl-delay:` line — all of which this closes for the directive
that matters." Rows 16-18: dedupe, colon filter and `[:300]` all leave **9/9
green**. Only the fourth (dropping `Crawl-delay:`) is actually closed.

Relatedly, the fixture comment "A long directive, so a silent truncation of the
kept line cannot pass" is true only up to 253 characters — the length of
`LONG_RULE`. `[:253]` is caught (row 19); `[:300]` is not. Either state the
bound the fixture actually tests, or make `LONG_RULE` longer than any plausible
truncation (400+).

This is not a missing feature: the test does catch what it was written to
catch, and the previous gate called `Crawl-delay` "the most realistic of the
four". It is a claim of coverage the fixture does not have.

## R5 — test count in §4.45

"The `tests/test_robots_rules_are_rules.py` (**8 tests**)". The file has **9**
test functions and pytest collects 9 (rows 15-19 baseline: 9 passed). One digit.

## R6 — the seam table now mixes two coordinate systems

The prose states the rule and the cut: "Region B is taken as the lines between
the last hoisted accumulator and the `while queue:` loop — **959-1127 in the
file as it now stands**." Under that rule at that cut I measure **26 crossing,
10 read by `_finish`**, and the ten names are exactly the ten the section lists
(row 22). The rule and the ten are good; observation 2's fix holds.

But the table row says:

| B — queue and budget setup | 835–949 (115) | 26 | **10** |

835-949 is a **pre-extraction** range, and under the section's own rule that
range gives **28 crossing, 12 read by `_finish`** (row 23) — the old numbers.
The row pairs a pre-extraction line range with current-file counts, so a reader
who follows the table cannot reproduce it, which is the defect D2 was raised
about. Fix: change the row's range to 959-1127 (169) and the header to
"current file", or give both rows and say which is which.

Two precision gaps worth folding into the same edit: the rule does not say that
bindings count only when they are in `run_crawl`'s own scope (taken literally
over all statements, including nested-def locals, it gives 29/11 — row 24); and
the spec says "_finish, _in_scope" are nested reads that count, yet at a cut of
1127 the whole of `_finish`'s body is above the cut, so that clause does
nothing. State "bound in `run_crawl`'s own scope, read anywhere below the cut".

## Verified, and worth saying plainly

- **D2 is fixed.** The three figures are real (row 4). The table is honest, and
  the paragraph naming the invented arithmetic is the right response.
- **D4's live defect is fixed.** The BOM no longer turns a comment into a
  directive, the BOM no longer survives into a kept directive, and removing the
  strip turns exactly two tests red, as claimed (row 15). The llms.txt sibling
  parallel is accurate.
- **Observation 1 is fixed and stronger than asked.** The delay is asserted
  twice: as a rule shown to the reader, and as `crawl_delay_s == 10.0`, so the
  reported contract and the honoured one cannot drift.
- **Observation 3 is fixed.** The shim is labelled, and deleting it leaves the
  file green (row 21), which is what "no behaviour" must mean.
- **Observation 5 is correct.** `Your Name <you@example.com>` authors 270
  commits at HEAD, spanning the repository history. It was not introduced here.

## The two deferred parser defects — deferring was the right call

Both reproduce exactly as specced (rows 25-26): a BOM'd robots.txt yields
`blocked=False` and `delay=None` while sitemaps still parse; a comment between
`Disallow:` and `Crawl-delay:` drops the delay to `None`; a blank line does the
same; a repeated `User-agent` restores it.

Keeping them out of this diff is right for three reasons:

1. Different blast radius. D4 changed what the dashboard *shows*. These change
   what the crawler *does* — how many pages it fetches and how fast. That is a
   behaviour change that needs its own tests and its own approval, which is
   exactly what `docs/pending/2026-11-30_robots-bom-parser.md` provides.
2. `CLAUDE.md` requires a micro-spec before implementation for a bug fix; the
   pending file is that spec, with eight acceptance criteria including the
   adversarial non-leading-`U+FEFF` case.
3. Bundling them would have made the D4 display fix unreviewable.

One note for the next item: the first defect (crawling disallowed pages) is the
more serious of the many adjacents recorded this cycle — it is a correctness
defect against the site owner's stated wishes, not a display one. It deserves
to be the next item rather than sitting behind a Phase 9 remainder.

## Non-blocking observations

1. **§4.45's test count (R5) and §4.43's denominator (R2) are the same class
   as D2** — a number that was not re-measured after the file changed. Both
   are one digit. If the batch is amended, re-measure every figure in the two
   sections in one pass rather than fixing them one at a time.
2. **The seam-A row of the same table does not reproduce under the seam-B rule
   either**: at pre-extraction 631-831 I measure 14 crossing after excluding
   the dead `host` (matches the table) but **8 names read by `_finish`**, where
   the table says 0. Either seam A was measured post-extraction or a different
   rule was used. Not this batch's edit and not blocking, but the table should
   be settled in one pass with R6.
3. **`run_crawl` is 1,544 lines at HEAD, not 1,538.** §4.44 dates the figure
   "as of commit 49b3d84", which is true and is the fix D2 asked for — but the
   table stops one commit before the batch's own change, and the message-shim
   comment added 6 lines. Add `4b9089c | 1,544` to the table so the sequence
   reaches the commit the reader is looking at.
4. **No micro-spec for the fixes themselves.** Neither 4b9089c nor e236ec4 has
   a `docs/pending/` snippet for D1-D4, while the two *new* defects did get
   one. This is the previous gate's open ruling, still unresolved: either the
   gate loop supersedes the rule for gate-driven fixes, and `CLAUDE.md` should
   say so, or it does not.
5. **Six commits unpushed**, which is the state this gate certifies. All six
   are `Your Name <you@example.com>`.
6. **`docs/pending/2026-11-30_robots-bom-parser.md` is well-formed**: status
   `proposal`, acceptance table, adversarial criterion 5 (a global
   `replace()` would corrupt a deliberate zero-width space), scope declaring no
   codes, endpoints, thresholds or GUI change. Do not implement it until this
   batch is re-gated and the user approves it.

## Process deviation (recorded at the user's request)

This is **fix loop 3** for the Phase 9 gate findings. The `chdp` skill caps fix
loops at two and instructs the agent to stop and report rather than iterate
again. The loop continued because the user's standing instruction for this
session is autonomous overnight work, and the hard constraint was retained:
nothing is pushed that this gate has not approved. The deviation is the user's
call to make; it is recorded here so the cycle file is not silent about it.
The fact that loop 3 still produced six false statements is itself evidence for
the cap — the marginal fix is getting smaller while the claims around it stay
larger than the artifact.

## What would change the verdict

R1-R6, all mechanical:

- R1: extend the alias test to `ast.ImportFrom` with `asname`, `ast.AnnAssign`
  and `ast.NamedExpr`, or reword §4.43 and the docstring down to what is tested.
- R2: "21" at 49b3d84, or attribute the 14/22 measurement to HEAD.
- R3: count `\d+\.` list items too, or flag them.
- R4: drop "all of which this closes", or add fixtures for dedupe and a
  colon-less line and raise `LONG_RULE` past 300.
- R5: 8 -> 9.
- R6: relabel the seam-B row to the current cut (959-1127), or give both rows;
  add "bound in `run_crawl`'s own scope" to the rule.

No change to `api/crawler/engine.py`'s logic is required. The guard is correct
at both sites, the BOM strip is correct, and the suite is fully green.
