# QA gate 10 — §4.52 discovery write-side tri-state

**Range:** `origin/main..HEAD` — `805fc9a` (fix) + `2506a14` (nine gate reports).
**Gate run:** 2026-12-07 13:47–14:05 MST, read-only over committed state. No
`stash`/`checkout`/`restore`/`reset`/`clean`/`worktree` was run. Every probe copy was built with
`git archive` under `~/.hermes/cache/scratch/gate10/`, outside the repo. The only file this gate
writes is this report.
**Verdict:** **REJECTED** — code APPROVED for the tenth reading and unchanged. Four prose findings,
all in the two commit messages: two set-claims in the gate-report message, one in the work message,
and one range that its own adjacent contradicts. Documentation only; no code change and no new test.

---

## Paste-ready verdict for Claude Code

```
QA GATE 10 on §4.52 (origin/main..HEAD = 805fc9a + 2506a14): REJECTED — code APPROVED, prose only.

Code unchanged since the first reading: `git diff dd533a6 HEAD -- api/` and
`git diff backup-gate38 HEAD -- api/` are both empty; over `tests/` the latter
differs in one class-docstring line ("One case per row" -> "At least one case
per row"), gate 4's O1.
Suites: backend 6971 passed / 3 skipped / 2 deselected, 251.64s, exit 0 — the
image-HEAD flake did not fire. Frontend 437 passed / 56 files, 6.89s. No
frontend file in the range, so eslint does not apply.
Re-measured here, not carried: 27 tests collected; pre-fix probe 21 failed / 6
passed; seam B 26/10/23/3; seam sensitivity 3 / 2 / 1 / 0.

THE :580 PREMISE DOES NOT HOLD. Neither message contains a line number of any
kind: `git log -1 --format=%B` on both commits has zero matches for `580` (or
`:599`, `:602`, or any other `:N` for that entry). The docs message says "It is
cited by title and by no line number", and that is true. The scoping fact is
true — the entry is at TODO.md:580 at origin/main, 5a8e29d and dd533a6 — but
nothing publishes it. At HEAD the entry is at 604. The locator class is closed
in both messages; gate 9's five citations are gone.

Four blocking findings, all prose:

B1. "every rejection after the first landed on a sentence written while
    describing the previous one" is false. Gate 8's B2 was a copy left standing
    — gate 8's own words, quoted in gate 9's B2: "the LEARNINGS copy was not
    touched". Gate 4's B2 was likewise a survivor: "the entry repeats the exact
    sentence the spec fixed". At least those two rejections after the first did
    not land on a sentence written while describing the previous gate.

B2. "four of them on a locator invalidated by an edit in the commit that
    published it" is false. Three rejections after the first carried a locator
    finding: gate 7 (B1, ":580"), gate 8 (B1, ":599"), gate 9 (B1, ":602").
    Four is the number of published *values* for that one line number (gate 9's
    B1: "Fourth wrong value for one locator"), not the number of rejections. The
    first gate's locator (F2, crawl.py:1187) is excluded by "after the first" and
    was not invalidated by an edit in the commit that published it. Related, same
    miscount: the work message's "every line number published for it was
    invalidated by an edit in the commit that published it" is false for the
    scoped :580 at origin/main / 5a8e29d / 784dcaa, which gate 9 marked PASS.

B3. "Every rejection was documentation only. Each report's own verdict line says
    so." is false for gate 1. F1 was a table row with no test case, and the fix
    added two SSRF cases: the test file moved 84 insertions / 5 deletions
    between dd533a6 and HEAD, and gate 4's own table records "the two SSRF cases
    are added". Gate 1's verdict line reads "code APPROVED, three published
    claims are false" — not "documentation only". The same clause recurs in the
    tally bullet ("in all eleven the rejection is over a claim or a document"),
    and discovery gate 1 is one of the eleven.

B4. The seam range is short at the zero end, in both artefacts. The work message
    says "how many redden depends on where the change lands, between one and
    three"; the adjacent it points at says "a change above the cut reddens
    between one and three ... depending on where it lands" and then lists as its
    own fourth case "an in-place edit that adds none reddens none". Measured
    here: 3 (pre-anchor +32), 2 (one comment six lines above the cut), 1 (at the
    boundary), 0 (in-place edit, line count unchanged). The four cases are right;
    the range summarising them is not, and the work message still publishes a
    range rather than only pointing at the adjacent.

Fix B1-B4, then re-gate. Do not take up any pending spec. The untracked
docs/pending/2026-12-07_image-head-healthy-run-budget.md is not this batch's and
was not implemented.
```

---

## Evidence (every row from a command run in this gate)

| Check | Command | Result |
|---|---|---|
| Range / tree | `git log --oneline origin/main..HEAD`; `git status --porcelain` | 2 commits (`805fc9a`, `2506a14`); one untracked file, the image-head pending spec |
| Code drift, first fix | `git diff dd533a6 HEAD -- api/ \| wc -l` | **0** |
| Code drift, gate-2 tip | `git diff backup-gate38 HEAD -- api/ \| wc -l` | **0** (`backup-gate38` = `1eef608`) |
| Test drift, gate-2 tip | `git diff backup-gate38 HEAD -- tests/` | one line: `One case per row` → `At least one case per row` |
| Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6971 passed, 3 skipped, 2 deselected**, 251.64s, exit **0** — flake did not fire |
| Frontend suite | `cd frontend && npx vitest run` | **437 passed / 56 files**, 6.89s |
| Case count | `pytest tests/test_discovery_writes_what_it_measured.py --collect-only -q` | **27 tests collected** |
| Pre-fix probe | `git archive origin/main` → `gate10/pre27`; HEAD test file; `_ABSENT_STATUSES` declared | **21 failed, 6 passed** |
| Seam B | `./venv/bin/python tests/tools/measure_seams.py` | `B - queue and budget setup  26  10  23  3` |
| Seam sensitivity, baseline | HEAD archive; `pytest tests/test_seam_figures_match_the_spec.py` | **8 passed, 1 skipped** |
| +32 insertion, pre-anchor | origin/main apparatus + HEAD `engine.py` | **3 failed**: seam-B row, region sensitivity table, published-cut test |
| One comment 6 lines above cut | HEAD archive, comment before line 985 | **2 failed**: seam-B row, region sensitivity table |
| Same comment at the boundary | HEAD archive, comment before line 991 | **1 failed**: region sensitivity table |
| In-place edit above the cut | HEAD archive, line 986 rewritten, count unchanged | **0 failed** (8 passed, 1 skipped) |
| TODO locator | `git show <ref>:TODO.md \| grep -n "other published integers"` | `origin/main` **580**; `5a8e29d` **580**; `dd533a6` **580**; `bb642ed` **605**; HEAD **604** |
| Line numbers in the messages | `git log -1 --format=%B <c> \| grep -nE ':[0-9]{2,4}\b\|580'` | **none**, both commits |
| Tally | verdict lines over the 13 files ending at discovery gate 1 | **11 REJECTED, 2 APPROVED** (robots-cap 32, panel-discovery 4) |
| Tally recitations | `grep -cEi "thirteen\|11 REJECTED"` per report | gates **2, 3, 4, 5, 6, 7, 8, 9** all carry it; the message names 3, 4, 5, 9 |
| Blocking-finding map | read the blocking sections of all nine reports | gates 1 (F1-F3), 2 (B1), 3 (B1-B2), 4 (B1-B2), 5 (B1-B4), 6 (B1), 7 (B1), 8 (B1-B3), 9 (B1-B3); **locator findings: gate 1, 7, 8, 9** |
| Gate 1's six notes | N1-N6 in `...-qa-gate.md`; fixes at test lines 163, 263, 319-352, spec 5014, 5134-5138, Limits 147-152 | N1-N5 fixed, N6 a Limits bullet — the message's "six, five fixed, the sixth a consequence" holds |
| Gate 1's F1 remedy | `git show dd533a6/44b906e:tests/...` | SSRF cases **0 → 2**; test file **84 insertions / 5 deletions** to HEAD |
| Flake reachability | file vs origin/main; budget line; new-file grep; api diff | byte-identical; budget at `:93` (autouse fixture); 0 refs in the new file; no `api/` change names it |
| Flake history | backend rows of all nine reports | every gate run 6967/6970/6971 passed, no failure — "no gate's own run" holds |
| LEARNINGS entry | `git diff 805fc9a^ 805fc9a -- LEARNINGS.md` | 8 added lines, the 2026-12-05 entry — "in the commit below this one" holds |
| Static scan, added lines | `git diff origin/main..HEAD -- api/ tests/ \| grep '^+' \| grep -Ei 'api_key\|secret\|token\|password\|os\.system\|shell=True\|eval\(\|exec\(\|pickle\|subprocess\|f"SELECT'` | **none** |
| Workflow | pending dir, §4.52, thresholds, issue-code parity, PLAN-V4 | no 2026-12-05 pending; §4.52 present; `_ABSENT_STATUSES` row added; registry/issueHelp/issue-codes diff empty; PLAN-V4 row added |

---

## The message, claim by claim

| Claim (2506a14 unless marked) | Result |
|---|---|
| "The gate reports this batch produced, committed verbatim" | **PASS** — nine files added by this commit |
| "`git diff dd533a6 HEAD -- api/` is empty, as is `git diff backup-gate38 HEAD -- api/`" | **PASS** — 0 lines each |
| "Over `tests/` the latter differs in one line of a class docstring" | **PASS** — one line, both halves named correctly |
| "The code was approved at the first reading and never changed afterwards" | **PASS** — `api/` byte-identical to `dd533a6` |
| "Every rejection was documentation only. Each report's own verdict line says so." | **FAIL** — gate 1's F1 added two tests; its verdict line says "three published claims are false" — B3 |
| "every rejection after the first landed on a sentence written while describing the previous one" | **FAIL** — gate 8 B2 and gate 4 B2 were survivors — B1 |
| "four of them on a locator invalidated by an edit in the commit that published it" | **FAIL** — three (gates 7, 8, 9); four is the count of published values — B2 |
| "Gate 1 raised six non-blocking notes. Five were fixed" | **PASS** — N1-N5 fixed at the cited sites |
| "the sixth ... is a bullet in §4.52's Limits" | **PASS** — prevalence/Site Hygiene bullet |
| Gate 5's rejection: four §4.52 adjacents + G14-O1 looked at; entry title, contents, pre-existing | **PASS** — entry present at origin/main:580, names "N cases", "N red", line ranges |
| "Gates 6, 8 and 9 each confirmed the rejection" | **PARTIAL** — gate 6 explicitly; 8 and 9 confirm the entry's line, which presupposes it; no explicit confirmation — N3 |
| "It is cited by title and by no line number" | **PASS** — zero locators in either message |
| 13-file tally: 11 REJECTED / 2 APPROVED, the two named | **PASS** — recount matches |
| "Gates 3, 4, 5 and 9 each recounted it from docs/cycles itself" | **PASS but short** — gates 6, 7 and 8 publish the same figure; gate 2 examined it — N1 |
| "in all eleven the rejection is over a claim or a document, not over the code" | **FAIL** — discovery gate 1 is one of the eleven; its rejection included a missing test — B3 |
| Flake: file byte-identical, budget inside it, no ref in the new file, no `api/` change reaches it | **PASS** — all four checked |
| "Gates 7, 8 and 9 agreed independently" | **PASS** — each report carries the analysis |
| "had fired on no gate's own run as of this commit" | **PASS** — all nine gate runs green; the "as of this commit" freezes it |
| "run-by-run figures are in the adjacent rather than here" | **PASS of this message** — it publishes no rate; the work message still does — N4 |
| "The standing lesson is in LEARNINGS.md's 2026-12-05 entry, in the commit below this one" | **PASS** — added by 805fc9a |
| "Successive gates rejected successive versions of that lesson for the fault it describes" | **unquantified narration** — true in substance (gates 4, 5 rejected that text), no set to count — N5 |
| "Every gate read the batch at a revision whose SHA was rewritten" | **PASS** — all sixteen prior tips are non-ancestors of HEAD |
| "`backup-gate38` holds the tip as gate 2 read it" | **PASS** — both `1eef608` |
| Work: "failing three of its parity tests" | **PASS** — 3 reproduced |
| Work: "between one and three, which the TODO adjacent now records" | **FAIL** — the adjacent records 0 too; both artefacts publish a range that omits it — B4 |
| Work: "every line number published for it was invalidated by an edit in the commit that published it" | **FAIL** — the scoped :580 at origin/main / 5a8e29d / 784dcaa was not invalidated — B2 |
| Work: 27 tests, 21 failed / 6 passed pre-fix, 6967 on one outcome | **PASS** — 27 collected, 21/6 reproduced |

---

## Blocking findings

### B1 — "every rejection after the first" is false for at least two

2506a14:

> this message does not recount them, because every rejection after the first landed on a sentence
> written while describing the previous one, and four of them on a locator invalidated by an edit in
> the commit that published it.

Gate 8's B2 is the counterexample gate 9 already found, and it is one of its own:

> Gate 7's N2 named both copies — the work commit and `LEARNINGS.md:334`. The commit message now
> splits the sentence correctly; the LEARNINGS copy **was not touched**.

A copy left standing was not "written while describing the previous one". Gate 9's B2 rejected the
narrower version of this sentence ("each new in the round that fixed gate 7") on exactly this
finding. The new sentence is broader, so it now admits the counterexample it was written to remove.

Gate 4's B2 is a second: `LEARNINGS.md:330-331` "are unconditioned ... the entry repeats the exact
sentence the spec fixed" — a survivor from the original entry, not prose from the gate-3 round.

The narration did not go away; it moved up into one aggregate sentence. That sentence is where all
three set-claims live, and two of them are false.

### B2 — "four of them on a locator" counts values, not rejections

After the first gate, three rejections carried a locator finding:

| Gate | Finding | What moved it |
|---|---|---|
| 7 | B1 — ":580" false at the commit carrying it | this round inserted 19 lines above the entry |
| 8 | B1 — ":599" false at the commit carrying it | this round added three lines to adjacent 49 |
| 9 | B1 — ":602" false at the commit carrying it | this round added 3 net lines above the entry |

Four is the number of published *values* for that one line number — gate 9's B1 says "Fourth wrong
value for one locator". The only locator among the first gate's blocking findings (F2,
`crawl.py:1187`) is both outside "after the first" and not an edit-invalidated number: it was wrong
in the original TODO text.

The same miscount appears in the work message as a universal: "every line number published for it
was invalidated by an edit in the commit that published it". Gate 9 marked the scoped `:580` at
`origin/main` / `5a8e29d` / `784dcaa` **PASS** — it was published, and it stayed true. The
conclusion (cite by title) is right; the reason given is not.

### B3 — the first rejection was not documentation only

2506a14:

> Every rejection was documentation only. Each report's own verdict line says so.

Gate 1's F1 was "a table row has no test, and two documents say it does". The accepted remedy was
the test: `tests/test_discovery_writes_what_it_measured.py` gains the two SSRF cases between
`dd533a6` and `44b906e` (0 → 2), 84 insertions / 5 deletions in total by HEAD, and gate 4's own
evidence table records "the two SSRF cases are added". Gate 1's verdict line reads:

> VERDICT: REJECTED — code APPROVED, three published claims are false.

which is not "documentation only". The counter-reading — that the rejected thing was the claim "one
case per row", which is a document — does not survive the artefact: the round that answered it
changed tests, not just documents, and the message's standard is that a figure is a status claim
about an artifact.

The same clause recurs in the tally bullet: "in all eleven the rejection is over a claim or a
document, not over the code". Discovery gate 1 is one of the eleven, and its rejection was over
missing test coverage.

### B4 — the seam range omits the case the adjacent lists

Work message:

> failing three of its parity tests -- how many redden depends on where the change lands, between one
> and three, which the TODO adjacent now records.

TODO adjacent 49:

> a change above the cut reddens between one and three of those tests depending on where it lands —
> this batch's insertion reddened three, a single line six lines above the cut reddens two, the same
> line at the boundary one, and an in-place edit that adds none reddens none

The lead clause says 1–3; the fourth case in the same sentence says 0. This gate measured all four in
`gate10/`:

- pre-anchor state (`origin/main` apparatus + HEAD `engine.py`): **3 failed**
- one comment before line 985, six lines above the cut: **2 failed**
- the same comment before line 991, at the boundary: **1 failed**
- line 986 rewritten in place, line count unchanged: **0 failed**

The four cases are correct and the mechanism is correct (the published-line-ranges test compares spec
text to the `SEAMS` tuple and never reads the source; the other two read the tree). The summarising
range is wrong at the zero end, and the work message still publishes it rather than only naming the
adjacent. Fix both to "none to three" (or drop the range and keep the four cases).

Provenance note, because the count alone is not the measurement: gate 9's "3" was the seam-B row, the
published-line-ranges test and the sensitivity table, measured with HEAD's `measure_seams.py` over
the `origin/main` spec — a hybrid state that never existed in a commit. My 3 for the true pre-anchor
state is the seam-B row, the sensitivity table and the published-cut test. The count is the same; the
red set is not. No artefact names the red set today, so nothing is false on that point — but if the
adjacent ever lists them, it must list the real pre-anchor three.

---

## Non-blocking observations

- **N1 — the recitation enumeration is short.** "Gates 3, 4, 5 and 9 each recounted it" is true of
  those four, but gates 6, 7 and 8 also publish the same 11/2 figure (gate 2 examined it and found it
  not reproducible). Seven reports carry the tally; the sentence names four. Add the three or say
  "gates 3-9".
- **N2 — "its 0.1-second budget is set inside the test".** It is set by the module's autouse fixture
  at line 93 and asserted by the healthy-run case at line 186. "Inside the test file" is accurate;
  "inside the test" is loose. Gate 7 described it correctly.
- **N3 — "Gates 6, 8 and 9 each confirmed the rejection".** Gate 6 has a section headed "Gate 5's
  fourth finding: the rejection is correct". Gates 8 and 9 confirm the entry's line number at named
  revisions, which presupposes the entry exists, but neither has a row that says the rejection was
  correct. "Gate 6 confirmed the rejection; gates 8 and 9 confirmed the entry at :580" would be
  exact.
- **N4 — the structural change was applied to one message, not both.** The gate-report message no
  longer carries a rate, as intended. The work message still carries "three times in ten full-suite
  runs here", "43 targeted runs ... including 8", "machine load was 1.74" and "Backend 6971 passed".
  The last is falsifiable by a re-run in which the flake fires; the rest are past-run measurements a
  future gate can only repeat, not refute. If the intent was that no message in the batch carries a
  run-by-run figure, the work message needs the same edit.
- **N5 — "Successive gates rejected successive versions of that lesson"** is true in substance
  (gates 4 and 5 both rejected that LEARNINGS text) but it is unquantified narration of exactly the
  kind the message says it removed. There is no set to count, so it cannot be falsified — and that is
  the company it keeps.
- **N6 — the micro-spec is untracked.** "proposed in `docs/pending/`" is true of the working tree,
  not of the commit: a reader of `2506a14` will not find the file. Stated so the next gate does not
  read the untracked file as an un-folded §4.52 spec, which it is not.

---

## The `:580` premise (stated separately because it is a premise, not a finding)

The instruction was that the only line number left anywhere for the unguarded-integers entry is one
`":580"` in the gate-report message, scoped to `origin/main`, `5a8e29d` and `dd533a6`.

**Rejected as an existence claim; confirmed as a fact about the refs.** There is no `:580` — and no
line number of any kind — in either message. `git log -1 --format=%B` on `2506a14` and `805fc9a`
returns zero matches for `580` and for any `:N` naming that entry. Both say, in different words,
that the entry is cited by title and not by line. The scoped fact is correct and re-verified:
`git show origin/main:TODO.md`, `5a8e29d:TODO.md` and `dd533a6:TODO.md` each put "The functional
specification's other published integers are unchecked" at line **580**. It is **604** at HEAD
(**605** at `bb642ed`, the tip gate 8 and 9 read — the final amendment removed one line above it).

The only `:580` strings left in the repository are inside the committed gate reports, quoting past
messages and narrating them as errors. Those are the record, not current claims. The locator class
is closed in the artefacts that could still be executed against.

---

## State

- **Code:** APPROVED, tenth reading. `api/` byte-identical to `dd533a6` and to `backup-gate38`.
  Nothing in this batch reaches the image HEAD pass.
- **Tests:** green on this run — 6971 passed / 3 skipped / 2 deselected, 251.64s, exit 0; the
  image-HEAD flake did not fire. Frontend 437 / 56 files. The 27-test count, the 21/6 pre-fix probe,
  seam B 26/10/23/3 and all four seam-sensitivity cases reproduce.
- **Prose:** four false claims, three of them set-claims of the class the message's own lesson names.
  The structural change removed the per-gate paragraphs and left an aggregate sentence in their
  place; the aggregate is where the counting errors are. That is the finding, not the streak.
- **Workflow:** pending §4.52 micro-spec folded and deleted; §4.52 present; thresholds row added;
  issue-code parity untouched; PLAN-V4 row present; both commits unpushed. The one untracked file is
  the separate image-head proposal, unapproved and unimplemented.
