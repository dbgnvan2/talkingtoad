# QA gate 9 — §4.52 discovery write-side tri-state

**Range:** `origin/main..HEAD` — `bb642ed` (fix) + `468a46a` (eight gate reports), both unpushed. Two commits.
**Gate run:** 2026-12-07, read-only over committed state. Working tree held one untracked file at gate start and still does — `docs/pending/2026-12-07_image-head-healthy-run-budget.md`, a separate, unapproved micro-spec that this gate did not read as a §4.52 artefact and did not implement. No `stash`/`checkout`/`restore`/`reset`/`clean`/`worktree` was run. Every pre-fix and mutation copy was built with `git archive` under `~/.hermes/cache/scratch/gate9/`, outside the repo. The only file this gate writes is this report.
**Verdict:** **REJECTED** — code APPROVED for the ninth reading and unchanged. Three prose findings, each new or newly-claimed-fixed in the round that answered gate 8: two false claims and one enumeration that contradicts its own next clause. Documentation only.

---

## Paste-ready verdict for Claude Code

```
QA GATE 9 on §4.52 (origin/main..HEAD = bb642ed + 468a46a): REJECTED — code APPROVED,
three false claims in the prose. Documentation only.

Code approved, ninth reading, unchanged: `git diff backup-gate38 HEAD -- api/` empty and
`git diff dd533a6 HEAD -- api/` empty; over tests/ the only change since backup-gate38 is
one word in a class docstring. Backend 6971 passed / 3 skipped / 2 deselected (251.39s);
frontend 437 passed / 56 files (7.23s); eslint exit 0. The image-HEAD flake did NOT fire
on this gate's run.

Reproduced here: 27 collected (14 robots / 4 sitemap / 6 cross-layer / 2 never-started /
1 AST); pre-fix 21 failed / 6 passed, survivors exactly the five guards + membership pin;
SSRF mutation at robots.py:140 -> 2 failed / 25 passed, exactly the two SSRF cases; seam B
26/10/23/3 with old 959-1127 byte-identical to new 991-1159 (169 lines); the real pre-fix
shift reddens exactly 3 seam tests; 6967 passed at dd533a6 (6970 collected - 3 skipped);
count guard 20 at HEAD / 19 at origin/main; tally 11 REJECTED / 2 APPROVED over the
thirteen files ending at gate 1.

Blocking:

B1. The locator is NOT gone and the value left behind is wrong. 468a46a says "It is cited
    by title and nowhere by line number ... there is no longer one to be wrong", and
    later "the locator is gone rather than re-measured" — while that same message prints
    :580, :599 and :602 for that entry (lines 120-122, 130, 141), and :602 is false at
    the revision carrying it: the entry is at TODO.md:605 in bb642ed and at HEAD. The
    round that wrote ":602" added 3 net lines to adjacent 49 above the entry in the same
    commit, which is precisely the mechanism the paragraph describes. Fourth wrong value
    for one locator, in the sentence that declares the class closed.

B2. "Gate 8 rejected three claims, each new in the round that fixed gate 7" is false for
    the second of the three. Gate 8's own B2 says the LEARNINGS.md sentence "was not
    touched" by that round — a copy left standing, not a claim written there. Gate 8's
    paragraph immediately describes it that way ("fixed in one of its two copies while
    the message claimed both"), so the enumeration contradicts its own next clause. One
    counter-reading exists (the rejected claim was the message's "its four notes are
    fixed too", which was new); say which of the three was new and which was a survivor.

B3. TODO.md (new adjacent, §4.44 seam entry) says "any change above the cut fails three
    tests". Measured here: this batch's change reddens 3; a one-line comment inserted six
    lines above the cut reddens 2; the same insertion at the boundary reddens 1; an
    in-place comment edit above the cut reddens 0. The work message now says "a smaller
    insertion fails two", so the two artefacts publish different counts for one fact, and
    the sentence gate 8 quoted is the unchanged one.

Fix B1 by deleting the three numbers from the gate-5 paragraph and the one from the gate-7
paragraph, keeping the gate-6 sentence's ":580 at origin/main and gate 5's revision", which
is correct — that is the title-only rule the §4.52 text already states. Fix B2 by
saying which of the three was new and which was a copy left standing. Fix B3 to the
measured range, or to "an insertion above the cut that moves a boundary". Both commits are
unpushed, so both messages are amendable. Do not implement any pending spec.
```

---

## What the round asked this gate to check

| Claim under test | Check | Result |
|---|---|---|
| No line number for the TODO entry survives in §4.52 or either message | grep `:(580|599|602)` and `line N` over both messages + the spec | **FAIL** — the spec is clean; 468a46a prints :580 ×3, :599 ×1, :602 ×1 |
| `:602` is right at the revision carrying it | `git show <ref>:TODO.md \| grep -n "other published integers"` | **FAIL** — 605 at `bb642ed` and at HEAD; 602 only at `c89e57c`/`4d96339` |
| "It is cited by title and nowhere by line number" | count locators in that paragraph | **FAIL** — five in the message, three of them in the paragraph itself |
| One `:580` survives, scoped to origin/main and gate 5's revision | `git show 5a8e29d:TODO.md`, `git show origin/main:TODO.md` | **PASS** — 580 at both; the gate-6 paragraph's scoping is accurate |
| LEARNINGS.md `Preflight` copy fixed | `LEARNINGS.md:334` | **PASS** — "CrawlResult defaults to `None` ... `Preflight` declares both without a default" |
| Work message `Preflight` copy fixed | `bb642ed` message | **PASS** — same split; "every construction site" is loose over a set of one but true |
| `Preflight` has one construction site | `grep -rn "Preflight(" api/ tests/` | **PASS** — one, `engine.py:831` |
| Both `Preflight` fields declare no default | `engine.py:569`, `:571` | **PASS** — `robots_found: bool \| None`, `sitemap_found: bool \| None` |
| Flake figure is 3 of 10 everywhere | work message, 468a46a, TODO adjacent 49 | **PASS** — "three times in ten", "3 of 10", "seventh, ninth and tenth" |
| "once-in-eight" no longer asserted | grep both messages | **PASS** — survives only as a quoted past error |
| "re-anchor five places" replaced by the TODO's wording | both | **PASS** — message "every one of them by hand"; TODO "by hand in each of them" |
| "fails three tests" is qualified | message and TODO | **FAIL** — qualified in the message, unqualified in TODO; see B3 |
| "that diff" in the closing paragraph is named | closing paragraph | **PASS** — "Over `tests/`, `git diff backup-gate38 HEAD` is not empty" |
| "each new in the round that fixed gate 7" | gate 8's B1/B2/B3 text | **FAIL** — B2 was a copy left standing; see B2 |
| "All three are corrected above" | the three gate-8 fixes | **FAIL** — B1 is not; see B1 |
| Tally: 11 REJECTED / 2 APPROVED over thirteen files | enumerate the window, read each verdict | **PASS** — robots-cap 25-31 (7), panel 1-3 (3), discovery gate 1 (1); APPROVED: robots-cap 32, panel 4 |
| All eleven rejection blocks say code approved | grep each | **PASS** — gate 30 says "the shipped code is approved"; the rest say "code approved" |
| `backup-gate38` is the tip gate 2 read | tag vs gate 2's report | **PASS** — both `1eef608` |
| Test file byte-identical to origin/main; batch cannot reach the flake | `git diff --stat`; grep the new file for the budget | **PASS** — unchanged; no `_IMAGE_HEAD_BUDGET_S` reference |

---

## Evidence

Every row was run in this gate; no figure is carried from a prior report except where the row says whose figure it is.

| Check | Command | Result |
|---|---|---|
| Tree at gate start | `git status --porcelain` | one untracked file (the image-head pending spec), nothing modified |
| Range | `git log --oneline origin/main..HEAD` | `468a46a`, `bb642ed` — 2 commits, both unpushed |
| Code drift vs gate-2 tip | `git diff --stat backup-gate38 HEAD -- api/` | empty (`backup-gate38` = `1eef608`) |
| Code drift vs first fix | `git diff --stat dd533a6 HEAD -- api/` | empty |
| Test drift vs gate-2 tip | `git diff backup-gate38 HEAD -- tests/` | one word: `One case per row` → `At least one case per row` |
| Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6971 passed, 3 skipped, 2 deselected**, 251.39s — flake did not fire |
| Frontend suite | `cd frontend && npx vitest run` | **437 passed / 56 files**, 7.23s |
| Build lint gate | `cd frontend && npx eslint src --ext .js,.jsx --quiet` | exit **0** |
| New test file collected | `pytest tests/test_discovery_writes_what_it_measured.py --collect-only -q` | **27**: 14 robots, 4 sitemap, 6 cross-layer, 2 never-started, 1 AST |
| Pre-fix, 27 cases | `git archive origin/main` → `gate9/pre27`, `_ABSENT_STATUSES` declared, HEAD test file | **21 failed, 6 passed** |
| Pre-fix survivors | same, `-rp` | parsed 200, 404, 410, **membership pin**, parsed sitemap, reached-and-absent — the five guards + the pin |
| SSRF mutation | `git archive HEAD` → `gate9/mut`; robots.py:140 only `found=None` → `found=False`, the other three sites asserted unchanged | **2 failed, 25 passed** — `test_an_ssrf_refusal_established_nothing`, `test_fetch_robots_itself_reports_a_refusal_as_nothing` |
| Seam B | `./venv/bin/python tests/tools/measure_seams.py` | **26 / 10 / 23 / 3** |
| Seam region | `git show origin/main:api/crawler/engine.py` 959-1127 vs HEAD 991-1159 | **IDENTICAL**, 169 lines each |
| Seam shift cause | `git diff --numstat origin/main..HEAD -- api/crawler/engine.py` | 44/12 = **+32** |
| Real pre-fix shift | `git archive origin/main` + HEAD seam test + HEAD `measure_seams.py` | **3 failed**: seam-B row, published line ranges, region sensitivity table |
| "a smaller insertion fails two" | HEAD archive + one comment inserted 6 lines above the cut (line 985) | **2 failed**: seam-B row, region sensitivity table |
| The same insertion at the boundary | HEAD archive + comment inserted at line 991 | **1 failed** — the comment is AST-invisible and the region's last line was a comment |
| In-place edit above the cut | HEAD archive + one comment line rewritten, line count unchanged (line 986) | **0 failed** |
| "second batch to re-anchor … changed no engine.py" | `git log 3edbbcf..origin/main -- api/crawler/engine.py` | empty |
| TODO locator | `git show <ref>:TODO.md \| grep -n "other published integers"` | `origin/main` **580**; `5a8e29d` **580**; `784dcaa` **580**; `dd533a6` **580**; `c89e57c` **602**; `4d96339` **602**; `bb642ed` **605**; HEAD **605** |
| What moved 602 → 605 | `git diff c89e57c..bb642ed -- TODO.md` | hunk at `@@ -583,14 +583,17 @@`, +3 net lines, all in adjacent 49, above the integers entry |
| The message's own numbers | `grep -nE ':(580|599|602)' <commit message>` | 468a46a lines 120, 121, 122, 130, 141 — five, in the paragraph that says there are none |
| `6967` at `dd533a6` | `git archive dd533a6` → collect | **6970 selected / 6972 collected** − 3 skipped = **6967 passed** — gate 6's arithmetic holds |
| Count guard moved | `pytest tests/test_spec_test_counts_are_real.py` at HEAD / `origin/main` | **20 passed** / **19 passed** |
| The 27 claim is parsed | `--collect-only -q \| grep discovery_writes` | `test_a_published_test_count_matches_the_file[test_discovery_writes_what_it_measured.py-27]` |
| Tally | verdict lines over the 13 files ending at discovery gate 1 | **11 REJECTED, 2 APPROVED** |
| Five adjacents recorded | TODO diff; section header | **44 → 49**, five new entries (flake, SSRF-on-sitemap, `check_ai_bot_access`, 503 log name, seam apparatus) |
| Thresholds | `git diff origin/main..HEAD -- docs/thresholds.md` | `_ABSENT_STATUSES` 404/410 row added |
| Issue-code parity | `git diff --name-only origin/main..HEAD -- docs/issue-codes.md frontend/src/data/issueHelp.js api/crawler/checkers/registry.py` | empty |
| Pending spec | `ls docs/pending/` | no `2026-12-05_discovery-*` — folded and deleted |
| Static scan, added lines | `git diff origin/main..HEAD -- api/ tests/ \| grep '^+' \| grep -E 'eval\(\|exec\(\|os.system\|subprocess\|shell=True\|pickle\|secret\|password\|f"SELECT'` | **NONE** |
| Flake test | part of the backend suite | passed on this run |

The code was read, not only diffed: `found` is set at every return of `fetch_robots` (SSRF `None`, transport `None`, non-200 `False` only for 404/410 else `None`, 200 `True`); `_preflight` reads `.found`; the sitemap is `True`/`False`/`None` by `found` and `reachable`; `SITEMAP_MISSING` is gated on `reachable`; `CrawlResult` defaults to `None`; `Preflight` requires both; `_nothing_measured` passes `None`. It matches §4.52's six-row table and both directions of the adversarial pair.

---

## Blocking findings

### B1 — the locator is not gone, and the number left behind is wrong by three lines

`468a46a` publishes, in the gate-5 paragraph:

> It is cited by title and nowhere by line number. Gate 7 found the unscoped `":580"` false at the commit carrying it; the round that fixed that published `":599"` and, in the same commit, added three lines above the entry, which gate 8 measured at :602. A line number for an entry this batch keeps writing above is a claim that invalidates itself, so there is no longer one to be wrong.

and in the gate-8 paragraph:

> All three are corrected above, and the locator is gone rather than re-measured.

Measured: the entry is at **TODO.md:605** in `bb642ed` and at HEAD, not 602. `sed -n '602p' TODO.md` is a blank line. 602 was correct at `c89e57c`, which is where gate 8 measured it — so the attribution "gate 8 measured at :602" is true as history, and that is the whole defence. It does not survive the two sentences around it:

- "It is cited by title and nowhere by line number" is present tense about this batch's citations, and the message cites that entry by line five times: `:580` at line 120, `:599` at 121, `:602` at 122, `TODO.md:580` at 130, `:580` at 141.
- "there is no longer one to be wrong" is falsified by the number in the same sentence. The fixing round added 3 net lines to adjacent 49 above the entry (`git diff c89e57c..bb642ed -- TODO.md`, `@@ -583,14 +583,17 @@`) and carried 602 forward — the identical mechanism the paragraph spends four lines explaining. This is the fourth wrong value for one locator, and the first written by a round that had itself declared the class closed.
- "the locator is gone rather than re-measured" is false on the same evidence.

The scoping that does hold: `:580` at `origin/main`, `5a8e29d` and `784dcaa` is 580, so the gate-6 sentence "citing TODO.md:580 at both `origin/main` and gate 5's own revision" is accurate, and the two `:580` quotations in the gate-5 and gate-7 paragraphs are narrated as errors. The defect is that narrating three wrong numbers is not the same as not publishing one, and the last of them is offered as the resolution.

### B2 — "each new in the round that fixed gate 7" is false for one of the three

`468a46a`, opening the gate-8 paragraph:

> Gate 8 rejected three claims, each new in the round that fixed gate 7. The locator, above. The `Preflight` note fixed in one of its two copies while the message claimed both. And "a once-in-eight failure" put into gate 7's mouth where it had said once in seven.

Gate 8's own B2 reads: "Gate 7's N2 named both copies — the work commit and `LEARNINGS.md:334`. The commit message now splits the sentence correctly; the LEARNINGS copy **was not touched**". A copy that was not touched by that round is not a claim new in it. Gate 8's B1 says "all new this round" and its B3 says "written this round"; only B2 is a survivor.

The paragraph refutes itself one clause later — "fixed in one of its two copies while the message claimed both" describes a missed copy, which is the opposite of new. This is the shape the batch's own third lesson names: a sentence containing "each" is a claim about a set, so the set gets counted. Two of three are new; the sentence says three.

The counter-reading, stated so the fixing round can answer it rather than guess: the "claim" rejected could be the message's own "its four notes are fixed too" (in `4d96339`), which *was* written that round, rather than the surviving `LEARNINGS.md` sentence. Under that reading the sentence is true and only the item's description is loose. It is a narrow reading — gate 8 states the finding under the heading "LEARNINGS.md:334 still says…", and the description here paraphrases it as a copy fixed in one of two places — but it is available, which is why this is written as a claim to settle rather than a count to recount.

### B3 — "any change above the cut fails three tests" is false, and the two documents now disagree

The §4.44 seam adjacent added by this batch (`TODO.md:982-990`) says:

> The published cut (991–1159), the region-sensitivity table, the `SEAMS` tuple … and the hardcoded low bound … all name line offsets, so **any change above the cut fails three tests** and has to be re-anchored by hand in each of them.

Measured in `gate9/`:

| Change above the cut | Seam tests reddened |
|---|---|
| This batch's own (+32 lines) | **3** — seam-B row, published line ranges, region sensitivity table |
| One comment inserted 6 lines above the cut | **2** — seam-B row, region sensitivity table |
| The same comment inserted exactly at the cut | **1** — region sensitivity table |
| One comment line rewritten above the cut, line count unchanged | **0** |

So "any" is wrong in every direction but the one case the entry was written about, and the third row shows why: the published-line-ranges test compares spec text to the `SEAMS` tuple and never reads the source.

This is the sentence gate 8 quoted in its N2. The round that answered gate 8 qualified a different sentence — the work message now says "failing three of its parity tests (a smaller insertion fails two)" — and left the quoted one standing. The result is that `bb642ed` says a smaller insertion fails two while `TODO.md` says any change fails three. That is two artefacts disagreeing about one fact, the P13/P5 shape this repo blocks on.

---

## Non-blocking observations

- **N1 — the fix for gate 8's N1 is right in both copies.** Message: "re-anchor every one of them by hand"; TODO: "has to be re-anchored by hand in each of them". No count is published in either, which was the point.
- **N2 — "every construction site assigns them" is true but loose.** There is exactly one `Preflight(` site (`engine.py:831`), so "every" is a set of one; `LEARNINGS.md` says "its one construction site". Not false, and the batch's own lesson would prefer the definite count. Leave or tighten at next touch.
- **N3 — TODO adjacent 49 gives the flake as three run numbers, not as a rate.** "on the seventh, ninth and tenth full-suite runs" is the measurement; "3 of 10" appears only in the two messages. A reader of TODO alone has to do the division. Not counted against this batch.
- **N4 — two TODO entries now describe the same flaky test.** The new adjacent at `:580` and the 2026-11-30 entry at `:764` (which still says "failed once in four full-suite runs" and "6,506 passed across three consecutive runs"). The older entry is pre-existing and stale; the two should be merged at next touch, or the older one deleted so a reader does not take "once in four" as the current rate.
- **N5 — the suite is green on this run, which is one sample.** 6971 passed; the published rate is 3 of 10. This run does not contradict that and does not establish that the suite is green in general.
- **N6 — nothing published overclaims about `origin/main` as a suite verdict.** Every `origin/main` citation in both messages is about file content. The cannot-have-caused-it argument checks out mechanically: the test file is byte-identical, the 0.1 s budget is set inside it, and the new test file never references `_IMAGE_HEAD_BUDGET_S`.
- **N7 — gate 8's N2 called the sentence "pre-existing, not new this round".** That is true relative to the gate-7 fix round and false relative to this batch: `git grep "any change above the cut" origin/main` returns nothing, and `git diff origin/main..HEAD -- TODO.md` adds the entry. Worth correcting if the sentence is ever re-scoped; it does not change B3.

---

## State

- **Code:** APPROVED, ninth reading, unchanged (`api/` byte-identical to `backup-gate38` and to `dd533a6`).
- **Tests:** green on this run (6971 / 3 / 2, 251.39s); 27 collected with the published split; the pre-fix figures, the SSRF mutation and both seam counts reproduced.
- **Prose:** three false claims (B1–B3), all new or newly-claimed-fixed in the round that answered gate 8. B1 is the locator class gate 7 and gate 8 rejected, reintroduced by the round that declared it closed.
- **Workflow:** pending micro-spec folded and deleted; §4.52 present; thresholds row added; TODO count 49; LEARNINGS and PLAN-V4 rows present; registry/issueHelp untouched; both commits unpushed; the one untracked file is the separate image-head proposal, unapproved and unimplemented.
