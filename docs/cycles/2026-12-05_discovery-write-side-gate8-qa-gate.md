# QA gate 8 — §4.52 discovery write-side tri-state

**Range:** `origin/main..HEAD` — `c89e57c` (fix) + `4d96339` (seven gate reports), both unpushed. Two commits.
**Gate run:** 2026-12-07, read-only over committed state. Working tree held one untracked file at gate start and still does — `docs/pending/2026-12-07_image-head-healthy-run-budget.md`, a separate, unapproved micro-spec that this gate did not read as a §4.52 artefact and did not implement. No `stash`/`checkout`/`restore`/`reset`/`clean`/`worktree` was run. Every pre-fix and mutation copy was built with `git archive` under `~/.hermes/cache/scratch/gate8/`, outside the repo. The only file this gate writes is this report.
**Verdict:** **REJECTED** — code APPROVED for the eighth reading and unchanged. Three published claims are false, one of them the locator gate 7 asked for, wrong at the revision it names and wrong because the fixing round moved it. Documentation only.

---

## Paste-ready verdict for Claude Code

```
QA GATE 8 on §4.52 (origin/main..HEAD = c89e57c + 4d96339): REJECTED — code APPROVED,
three false claims in the prose. Documentation only.

Code approved, eighth reading, unchanged: `git diff backup-gate38 HEAD -- api/` empty and
`git diff dd533a6 HEAD -- api/` empty; over tests/ the only change since backup-gate38 is one
word in a class docstring. Backend 6971 passed / 3 skipped / 2 deselected (251.20s);
frontend 437 passed / 56 files (7.32s); eslint exit 0. The image-HEAD flake did NOT fire on
this gate's run.

Reproduced here: 27 tests collected (14 robots / 4 sitemap / 6 cross-layer / 2 never-started /
1 AST); pre-fix 21 failed / 6 passed, survivors exactly the five guards + membership pin;
SSRF mutation at robots.py:140 -> 2 failed / 25 passed, exactly the two SSRF cases; seam B
26/10/23/3 with old 959-1127 byte-identical to new 991-1159 (169 lines); the real pre-fix
shift reddens exactly 3 seam tests; tally 11 REJECTED / 2 APPROVED over the thirteen files
ending at gate 1, all eleven rejection blocks saying code approved.

Blocking:

B1. ":599" is false at the commit carrying it. "The functional specification's other
    published integers are unchecked" is at TODO.md:602 in c89e57c (and at HEAD), not :599.
    :599 was right at c177cfb/6afa470, the tips gate 7 read; THIS round then added three
    lines to adjacent 49, above the entry, and carried the old number forward. Three copies:
    c89e57c message "TODO.md:580 before this batch and :599 in this commit"; 4d96339 message
    "it is :599 in this batch"; §4.52 line 5200 "it moved to :599".

B2. LEARNINGS.md:334 still says "`CrawlResult` and `Preflight` widen to `bool | None` with
    `None` as the default". False of `Preflight`, which declares both without a default
    (engine.py:569, :571; one construction site, :831). Gate 7's N2 named this copy; the
    message was fixed and the message then says all four notes are fixed.

B3. 4d96339's flake paragraph says "a once-in-eight failure". No measurement in this batch
    publishes one in eight: the work message and TODO adjacent 49 both say twice in nine,
    "roughly one run in five"; gate 7's report says "once in seven ... ~14%".

Fix B1 by re-measuring after the edit (the entry is at :602), or drop the second number and
keep the title. Fix B2 to match the message's split. Fix B3 to one of the two published
figures, or state the current one (the batch owner's later measurement is 3 of 10 full-suite
runs). Both commits are unpushed, so both messages are amendable. Do not implement any
pending spec.
```

---

## What the round asked this gate to check

| Claim under test | Check | Result |
|---|---|---|
| `:580` at `origin/main` | `git show origin/main:TODO.md \| grep -n` | **PASS** — 580 |
| `:599` "in this commit" | same at `c89e57c`, `4d96339`, `c177cfb`, `6afa470` | **FAIL** — 602 at `c89e57c`/HEAD; 599 only at the two pre-rewrite tips |
| "no running total", tally is a fixed window | read both messages; count numerals beside "gates" | **PASS** — two numerals, both quotations ("the three gates this fix needed", "its subject line still read ... five gates"); tally is 13 files ending at gate 1 |
| The 13-file tally: 11 REJECTED / 2 APPROVED | enumerate the window and read each verdict line | **PASS** — robots-cap 25-32 + panel 1-4 + discovery gate 1; 11 / 2; the two APPROVED are robots-cap 32 and panel 4 |
| All eleven rejection blocks say code approved | grep each of the 11 | **PASS** — every one says code approved / documentation only |
| `Preflight` declares both with no default | `engine.py:569`, `:571`; construction sites | **PASS** — no defaults; one site at `:831` |
| Same claim in LEARNINGS.md | `LEARNINGS.md:334` | **FAIL** — old sentence ("with `None` as the default") survives |
| Seam TODO publishes no count | `TODO.md` seam item | **PASS** — "has to be re-anchored by hand in each of them" |
| Same claim in the work message | `c89e57c` message:73 | **NOTE** — "re-anchor five places by hand" survives; see N1 |
| §4.52's "at the same line" is moored | §4.52 lines 5199-5201 | **PASS** — names the revision ("where it stood then") |
| Gate-7 paragraph's four notes fixed | read both | **FAIL** — N2 half fixed (B2), N3 half fixed (N1), N1/N4 fixed |
| "once-in-eight" | compare with the batch's own rate and gate 7's | **FAIL** — neither says eight |
| Test file byte-identical to `origin/main`; batch cannot reach the flake | `git diff --name-only`; grep the new test file for the budget | **PASS** — unchanged; no `_IMAGE_HEAD_BUDGET_S` reference in the new file |
| Nothing published claims `origin/main` is (or is not) flake-free | grep "origin/main", "green", "flake" in both messages and TODO | **PASS** — every `origin/main` citation is about file content, not a suite verdict; "pre-existing" describes the test, not a main run |

---

## Evidence

Every row was run in this gate; no figure is carried from a prior report except where the row says whose figure it is.

| Check | Command | Result |
|---|---|---|
| Tree at gate start | `git status --porcelain` | one untracked file (the image-head pending spec), nothing modified |
| Range | `git log --oneline origin/main..HEAD` | `4d96339`, `c89e57c` — 2 commits, both unpushed |
| Code drift vs gate-2 tip | `git diff --stat backup-gate38 HEAD -- api/` | empty (`backup-gate38` = `1eef608`) |
| Code drift vs first fix | `git diff --stat dd533a6 HEAD -- api/` | empty |
| Test drift vs gate-2 tip | `git diff backup-gate38 HEAD -- tests/` | one word: `One case per row` → `At least one case per row` |
| Test drift vs first fix | `git diff --stat dd533a6 HEAD -- tests/` | 84 insertions / 5 deletions (gate 1's two SSRF cases) |
| Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6971 passed, 3 skipped, 2 deselected**, 251.20s — flake did not fire |
| Frontend suite | `cd frontend && npx vitest run` | **437 passed / 56 files**, 7.32s |
| Build lint gate | `cd frontend && npx eslint src --ext .js,.jsx --quiet` | exit **0** |
| New test file collected | `pytest tests/test_discovery_writes_what_it_measured.py --collect-only -q` | **27**: 14 robots, 4 sitemap, 6 cross-layer, 2 never-started, 1 AST |
| Pre-fix, 27 cases | `git archive origin/main` → `gate8/pre27`, `_ABSENT_STATUSES` declared, HEAD test file | **21 failed, 6 passed** |
| Pre-fix survivors | same, `-rp` | parsed 200, 404, 410, **membership pin**, parsed sitemap, reached-and-absent — the five guards + the pin, as published |
| SSRF mutation | `git archive HEAD` → `gate8/mut2`; robots.py:140 only `found=None` → `found=False`, both other sites asserted unchanged | **2 failed, 25 passed** — `test_an_ssrf_refusal_established_nothing`, `test_fetch_robots_itself_reports_a_refusal_as_nothing` |
| Wider mutation, for contrast | same archive, non-200 return site (`found=False if definitely_absent else None` → `found=False`) | 8 failed — shows the two mutations are distinguishable, so the 2-failure figure is about the SSRF site, not any `found` edit |
| Seam B | `./venv/bin/python tests/tools/measure_seams.py` | **26 / 10 / 23 / 3** |
| Seam region | `git show origin/main:api/crawler/engine.py` 959-1127 vs HEAD 991-1159 | **IDENTICAL**, 169 lines each |
| Seam shift cause | `git diff --numstat origin/main..HEAD -- api/crawler/engine.py` | 44/12 = **+32** |
| "fails three tests" | `git archive origin/main` + HEAD seam test + HEAD `measure_seams.py` | **3 failed**: seam-B row, published line ranges, region sensitivity table |
| "any change above the cut fails three tests" | HEAD archive + one inserted comment above the cut | **2 failed** — see N2 |
| Second re-anchor batch | `git log 3edbbcf..origin/main -- api/crawler/engine.py` | empty — no batch between changed `engine.py`; `3edbbcf` introduced the current cut |
| TODO locator | `git show <ref>:TODO.md \| grep -n "other published integers"` | `origin/main` 580; `c177cfb` 599; `6afa470` 599; **`c89e57c` 602**; HEAD 602 |
| What moved it | `git diff c177cfb..c89e57c -- TODO.md` | +3 net lines, all in adjacent 49, above the integers entry |
| Tally | verdict lines over the 13 files ending at discovery-write-side gate 1 | **11 REJECTED, 2 APPROVED** |
| Count guard moved | `pytest tests/test_spec_test_counts_are_real.py` at HEAD / at `origin/main` | **20 passed** / **19 passed** — "one more claim than before" |
| Code citations | `sed -n` at each | `models/job.py:97,99` `bool \| None`; `sqlite_store.py:197,199` `INTEGER`; `:2250-2255` three-state read; `crawl.py:2581` `robots_found = None`; `crawl.py:1187` is a docstring; `content_discovery.py:377` the only outside read of `reachable`; `registry.py:242` `SITEMAP_MISSING (2, 2)`; `job_store_base.py:369` early return on an empty page list |
| Excel claim | `grep robots_txt_found\|sitemap_found api/services/excel_generator.py` | no match — "mentions neither" holds |
| Thresholds | `git diff origin/main..HEAD -- docs/thresholds.md` | `_ABSENT_STATUSES` 404/410 row added |
| Issue-code parity | `git diff --name-only origin/main..HEAD -- docs/issue-codes.md frontend/src/data/issueHelp.js api/crawler/checkers/registry.py` | empty |
| Pending spec | `ls docs/pending/` | no `2026-12-05_discovery-*` — folded and deleted |
| Static scan, added lines | `git diff origin/main..HEAD -- api/ tests/ \| grep '^+' \| grep -E 'eval\(\|exec\(\|os.system\|subprocess\|shell=True\|pickle\|secret\|password\|f"SELECT'` | **NONE** |
| Flake test | part of the backend suite | passed on this run |

The code was read, not only diffed: `found` is set at every return of `fetch_robots` (SSRF `None`, transport `None`, non-200 `False` only for 404/410 else `None`, 200 `True`); `_preflight` reads `.found`; the sitemap is `True`/`False`/`None` by `found` and `reachable`; `SITEMAP_MISSING` is gated on `reachable`; `CrawlResult` defaults to `None`; `Preflight` requires both; `_nothing_measured` passes `None`. It matches §4.52's table and both directions of the adversarial pair.

---

## Blocking findings

### B1 — `:599` is false at the commit carrying it, and the fixing round is what moved it

Three copies, all new this round:

- `c89e57c` message, line 81: "at TODO.md:580 before this batch and **:599 in this commit**, which records one more adjacent above it."
- `4d96339` message, lines 119-121: "It was TODO.md:580 at origin/main ... it is **:599 in this batch**, which records one more adjacent above it".
- `docs/functional-specification.md:5200`: "it moved to **:599** when this batch recorded one more adjacent above it".

Measured: `git show c89e57c:TODO.md | grep -n "other published integers"` → **602**. At HEAD, 602. Line 599 in `c89e57c:TODO.md` is the blank line between adjacent 49 and the integers entry's comment.

Provenance: 599 was gate 7's measurement of `6afa470`, and it was right there — `git show 6afa470:TODO.md` gives 599. The fix round then applied gate 7's suggested wording and, in the same commit, rewrote adjacent 49 from "failed once ... on the seventh full-suite run" to "failed twice ... on the seventh and ninth ... roughly one run in five", a **+3-line** net edit (`git diff c177cfb..c89e57c -- TODO.md`) sitting above the entry. The locator crossed that edit without being re-measured.

This is the fault gate 7 rejected, committed by the round that fixed it, in the same commit that changed the number. It is also the third consecutive round in which a locator was carried rather than measured.

### B2 — LEARNINGS.md:334 still says `Preflight` has a `None` default

> `CrawlResult` and `Preflight` widen to `bool | None` with `None` as the default, so an unassigned field states nothing instead of a finding.

`Preflight` declares `robots_found` and `sitemap_found` with **no default** (`api/crawler/engine.py:569`, `:571`), and its one construction site (`:831`) assigns both. Gate 7's N2 named both copies — the work commit and `LEARNINGS.md:334`. The commit message now splits the sentence correctly; the LEARNINGS copy was not touched, and `4d96339` says "Its four notes are fixed too".

### B3 — "a once-in-eight failure" is a figure with no measurement behind it

`4d96339`, line 151, in the new gate-7 paragraph: "a **once-in-eight** failure is not reliably green and will eventually redden a gate."

Nothing in this batch publishes one in eight. The work message says "twice in nine full-suite runs here ... At roughly one run in five"; TODO adjacent 49 says the same; gate 7's report, which the paragraph is describing, says "A failure once in seven full-suite runs is a ~14% flake". The sentence is introduced as "gate 7's own view" and then contradicts gate 7's own figure by 5 points. Written this round, measured against nothing.

---

## Non-blocking observations

- **N1 — "five places" survives in the work message.** `c89e57c`:73 says "the second batch to re-anchor five places by hand". TODO now says "each of them" and publishes no count, so gate 7's N3 is answered there; the message copy is unanchored — the TODO names four artefacts, and if five means edited literals (spec table row, spec region sentence, sensitivity table, `SEAMS` tuple, test literal) the message does not say so. A sentence containing a number is a claim about a set, by this batch's own lesson.
- **N2 — "any change above the cut fails three tests" is loose.** Measured for this batch's actual change: three (origin/main source + HEAD seam test). Measured for a one-comment insertion above the cut: two, because the published-line-ranges test compares spec text to the `SEAMS` tuple and does not read the source. The sentence is pre-existing, not new this round, and the count is right for the change it was written about; "any" is wider than the measurement.
- **N3 — ambiguous antecedent in the closing paragraph.** "`git diff backup-gate38 HEAD -- api/` is empty, and so is `git diff dd533a6 HEAD -- api/`. Over `tests/` that diff is not empty ... one word changed in a class docstring". "That diff" most plausibly reads as the nearer `dd533a6` one, where `tests/` is 84 insertions (gate 1's SSRF cases). The description is true of the `backup-gate38` diff. Name the ref.
- **N4 — the flake rate has moved again since the messages were written.** The batch owner's measurement after this report's range was fixed: a third failure on the tenth full-suite run (runs 7, 9, 10 of ten), ~one run in three, with machine load 1.74 and no stray processes. "Twice in nine" was true when written and is now stale; TODO adjacent 49 and the work message should carry 3 of 10 at next touch. It is not counted against this batch: the text was accurate at publication and no gate can measure a run that had not happened.
- **N5 — the suite is not reliably green, and this gate's run was.** Backend 6971 passed on this run. That is one sample; it does not contradict the 3-of-10 figure above, and it does not establish that the suite is green in general. This gate reports it as "green on this run".
- **N6 — nothing published overclaims about `origin/main`.** Checked both messages, TODO and §4.52 for a suite verdict about main: every `origin/main` citation is about file content ("byte-identical to `origin/main`", "`origin/main` with `_ABSENT_STATUSES` declared"), and "pre-existing flake" describes the unchanged test, not a main run. The cannot-have-caused-it argument is presented mechanically, and the mechanics check out: the test file is byte-identical, the 0.1 s budget is set inside it, the new test file never references `_IMAGE_HEAD_BUDGET_S`, and no `api/` change lands in the image HEAD pass. Nothing implies main does or does not flake.

---

## State

- **Code:** APPROVED, eighth reading, unchanged (`api/` byte-identical to `backup-gate38` and to `dd533a6`).
- **Tests:** green on this run (6971 / 3 / 2, 251.20s); 27 collected with the published split; both pre-fix figures and the SSRF mutation reproduced.
- **Prose:** three false claims (B1-B3). B1 is the class gate 7 rejected, reintroduced by the fix for it.
- **Workflow:** pending micro-spec folded and deleted; §4.52 present; thresholds row added; TODO count 49; LEARNINGS and PLAN-V4 rows present; registry/issueHelp untouched; both commits unpushed; the one untracked file is the separate image-head proposal, unapproved and unimplemented.
