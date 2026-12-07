# QA gate 11 — §4.52 discovery write-side tri-state

**Range:** `origin/main..HEAD` — `9c212d9` (fix) + `585dcf4` (ten gate reports).
**Gate run:** 2026-12-07 13:58–14:22 MST, read-only over committed state. Working tree held one
untracked file at gate start and still does — `docs/pending/2026-12-07_image-head-healthy-run-budget.md`,
a separate, unapproved micro-spec this gate did not read as a §4.52 artefact and did not implement.
No `stash`/`checkout`/`restore`/`reset`/`clean`/`worktree` was run. Every pre-fix and mutation copy
was built with `git archive` under `~/.hermes/cache/scratch/gate11/`, outside the repo. The only file
this gate writes is this report.
**Verdict:** **REJECTED** — code APPROVED for the eleventh reading and unchanged. Three prose
findings, all in the two commit messages: one set-claim that mixes two different gate windows, one
locator mechanism that is false for three of its four instances (with its sibling copy in the spec
left standing), and one universal that is gate 10's B3 re-appearing in the other commit.

---

## Paste-ready verdict for Claude Code

```
QA GATE 11 on §4.52 (origin/main..HEAD = 9c212d9 + 585dcf4): REJECTED — code APPROVED, prose only.

Code unchanged since the first reading: `git diff dd533a6 HEAD -- api/` and
`git diff backup-gate38 HEAD -- api/` are both empty; over `tests/` the latter
differs in one class-docstring line ("One case per row" -> "At least one case
per row"), gate 4's O1.
Suites: backend 6971 passed / 3 skipped / 2 deselected, 246.75s, exit 0 — the
image-HEAD flake did not fire. Frontend 437 passed / 56 files, 6.56s.
Re-measured here, not carried: 27 collected (14/4/6/2/1); pre-fix probe 21
failed / 6 passed, survivors exactly the five guards + membership pin; SSRF
mutation 2 failed / 25 passed, exactly the two SSRF cases; dd533a6 + same
mutation full suite 0 failed; seam B 26/10/23/3 with old 959-1127 byte-identical
to new 991-1159; pre-anchor seam state 3 failed; count guard 20 at HEAD / 19 at
origin/main.

Three blocking findings:

B1. The tally bullet's window does not name the set it counts. "Across the
    thirteen most recent gate files up to and including gate 1 on this section,
    eleven verdicts are REJECTED and two APPROVED: robots-cap gate 32 and
    panel-discovery gate 4." The thirteen most recent gate files at this commit
    are gate10..gate1 (10) + panel-discovery gates 4, 3, 2 — twelve REJECTED and
    ONE APPROVED, and robots-cap gate 32 is not among them (it is the 15th).
    11/2 is true of gate 2's explicitly named window instead: "up to and
    including the gate-37 report (robots-cap 25-32, four panel-discovery,
    discovery-write-side)" — thirteen files, two approvals. The parenthetical
    that made that window reproducible was dropped, and "most recent" cannot
    carry it: nine newer gate files now sit above gate 1. Gate 11 makes it
    worse: the newest-13 window becomes gate11, gate10..gate1, panel 4, panel 3
    — twelve REJECTED, one APPROVED, panel-discovery gate 2 pushed out.

B2. "each unscoped line number published for it was invalidated by an edit in
    the commit that published it -- four values in four rounds" is false, and
    the docs message's version of the same mechanism is false on the same
    evidence. Four wrong values were published in messages: ":580" in 6afa470,
    ":599" in c89e57c, ":599" in 4d96339, ":602" in 468a46a. In ONE of the four
    (c89e57c) does the publishing commit contain the edit that moved the entry
    (`TODO.md` in the commit: yes/yes/no/no). 6afa470 printed 580 with the
    entry at 599 (moved by its sibling c177cfb); 4d96339 printed 599 with the
    entry at 602 and did not touch TODO.md at all; 468a46a printed 602 with the
    entry at 605 (moved by its sibling bb642ed). The docs commits cannot
    invalidate their own numbers — they only add report files — so "in the same
    commit that printed the number" is structurally impossible for three of
    four. "Four values in four rounds" is wrong twice over: three distinct
    values (:580, :599, :602) in three rounds, four publications. Read strictly,
    "unscoped" leaves two publications (:580, :602), neither invalidated by its
    own commit, and contradicts "four values". The spec copy at
    docs/functional-specification.md:5199-5201 still says "each published line
    number was invalidated by an edit in the commit that published it — four
    values, each measured correctly and false by the time it was committed":
    no "unscoped", same false cause. The fix split the sentence in one artefact
    and left the sibling standing — the pattern the docs message enumerates as
    exactly two historical cases.

B3. The work message's "every gate that rejected this batch rejected a published
    sentence and nothing else" is gate 10's B3, in the other commit. Gate 1's F1
    was a table row with no test case, and the accepted remedy added the two
    SSRF cases: `git diff dd533a6 44b906e -- tests/` is 84/5 in one file, all of
    it in the round that answered gate 1. Gate 10 rejected the counter-reading
    explicitly. The docs message was corrected; the work message was not. It is
    also a third copy-left-standing after gate 4's B2 and gate 8's B2.

Non-blocking, named not fixed (most were gate 10's N-notes, still open):
the "most ... two ... three" clauses double-count gate 8 and read as a partition
of nine into 10; "which is why ... 84 insertions / 5 deletions" attributes the
whole round's test diff to two cases; "Gates 6, 8 and 9 each confirmed the
rejection" (8 and 9 confirmed the entry's line, not the rejection); "budget set
inside the test" (it is the module's autouse fixture at :93); the pending
micro-spec is untracked and not in either commit; "Backend 6971 passed" and
"three times in ten full-suite runs" are re-runnable figures. The glob claim over
docs/cycles/2026-12-05_discovery-write-side* is true at this commit and stays
true only while every later gate approves the code.

Fix B1-B3, then re-gate. Do not take up any pending spec. The untracked
docs/pending/2026-12-07_image-head-healthy-run-budget.md is not this batch's and
was not implemented.
```

---

## Evidence (every row from a command run in this gate)

| Check | Command | Result |
|---|---|---|
| Range / tree | `git log --oneline origin/main..HEAD`; `git status --porcelain` | 2 commits (`585dcf4`, `9c212d9`); one untracked file, the image-head pending spec; tree unchanged after the gate |
| Code drift, first fix | `git diff dd533a6 HEAD -- api/ \| wc -l` | **0** |
| Code drift, gate-2 tip | `git diff backup-gate38 HEAD -- api/ \| wc -l` | **0** (`backup-gate38` = `1eef608`) |
| Test drift, gate-2 tip | `git diff --numstat backup-gate38 HEAD -- tests/` | **1 / 1**, the class docstring `One case per row` → `At least one case per row` |
| Test drift, first fix | `git diff --numstat dd533a6 HEAD -- tests/`; `dd533a6 44b906e` | **84 / 5**, one file; the same 84/5 at `dd533a6..44b906e` — the whole diff is the round that answered gate 1 |
| Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6971 passed, 3 skipped, 2 deselected**, 246.75s, exit **0** — flake did not fire |
| Frontend suite | `cd frontend && npx vitest run` | **437 passed / 56 files**, 6.56s |
| Lint | `cd frontend && npx eslint src --ext .js,.jsx --quiet` | exit **0** (`npm run build`'s lint half; the build half was not run because it writes `dist/` into the tree) |
| Case count | `pytest tests/test_discovery_writes_what_it_measured.py --collect-only -q` | **27**: 14 robots / 4 sitemap / 6 cross-layer / 2 never-started / 1 AST |
| Count guard | same for `tests/test_spec_test_counts_are_real.py`, at HEAD and at `origin/main` | **20** at HEAD, **19** at origin/main |
| Pre-fix probe | `git archive origin/main` into `gate11/pre27`, HEAD test file, `_ABSENT_STATUSES` declared | **21 failed, 6 passed**; survivors: parsed 200, 404, 410, membership pin, parsed sitemap, reached-and-absent |
| SSRF mutation | HEAD archive; SSRF return site `found=None` → `found=False`; run the new file | **2 failed, 25 passed** — exactly `test_an_ssrf_refusal_established_nothing` and `test_fetch_robots_itself_reports_a_refusal_as_nothing` |
| "6967 green" | `git archive dd533a6` + same mutation + full suite | **6966 passed, 4 skipped, 2 deselected, 0 failed** — the 4th skip is seam A, which the archive cannot reach; at `dd533a6` in-repo 6970 collected − 3 skipped is the published 6967, and no test fails on the mutation |
| 24-case state | `dd533a6` archive + mutation + `dd533a6` test file | **24 passed** — the row was indeed unpinned at that revision |
| Seam B | `./venv/bin/python tests/tools/measure_seams.py` | `B 26 10 23 3` |
| Seam regions | old `959-1127` (`origin/main`) vs new `991-1159` (HEAD) | **identical, 169 lines** |
| Seam guard at HEAD | `pytest tests/test_seam_figures_match_the_spec.py -q` | **9 passed** |
| Pre-anchor seam state | `origin/main` apparatus + HEAD `engine.py` in `gate11/preanchor` | **3 failed** (seam-B row, region-sensitivity table, published-cut test), 5 passed, 1 skipped |
| engine.py shift | `git diff --numstat origin/main HEAD -- api/crawler/engine.py` | **44 / 12** — net **+32**, every hunk above 959 |
| Previous batch | `git log --oneline 3edbbcf..HEAD -- api/crawler/engine.py` | only `9c212d9` — "the batch between it and the first changed no `engine.py`" holds |
| `:N` publications | per commit: `git log -1 --format=%B` vs `git show <c>:TODO.md \| grep -n "other published integers"` vs `git show --name-only` | 6afa470 `:580`→599, **TODO.md not in commit**; c89e57c `:599`→602, **in commit**; 4d96339 `:599`→602, **not in commit**; 468a46a `:602`→605, **not in commit** |
| TODO locator now | `grep -n "other published integers" TODO.md` | **604** (580 at `origin/main`, `5a8e29d`, `dd533a6`) |
| Line numbers in messages | `git log -1 --format=%B` on both, grepped for `TODO.md:`, `:[0-9]{2,4}` | none for the entry; the only `:N` is `tests/test_image_head_pass_keeps_its_partials.py:93` |
| Tally, newest 13 | `ls -1t docs/cycles/*qa-gate*.md \| head -13` + verdict lines | gate10..gate1 (10) + panel 4, 3, 2 → **12 REJECTED / 1 APPROVED**; robots-cap 32 is 15th |
| Tally, gate-2 window | files 10–22 of the same listing (gate 1 + four panel + robots-cap 32–25) | **11 REJECTED / 2 APPROVED** — matches the figure only in this set |
| Verdict lines of the eleven | `grep -m2 VERDICT` on each of the 13 | every rejection line says code APPROVED / "the shipped code" (robots-cap 26–30 put "Code: APPROVED" on the line under a VERDICT line reading "do not take up the next item") |
| Ancestry | `git merge-base --is-ancestor <sha> HEAD` for all 13 prior tips | **all non-ancestors** — "every gate read a revision whose SHA was rewritten" holds |
| Flake reachability | file vs `origin/main`; budget line; new-file grep; `api/` diff | byte-identical; budget set by the autouse fixture at **:93**; **0** refs in the new file; no `api/` change names it |
| Flake history | backend rows of all ten reports | 6967 (gate 1), 6970 (gate 2), 6971 ×8 — **no gate's own run failed** |
| Gate 1's notes | N1–N6 in `...-qa-gate.md`; spec **Limits** §4.52 | N1/N2/N3 fixes visible in the test file, N4 in §4.51, N5 in §4.52, N6 = the prevalence/Site Hygiene Limits bullet |
| Gate 5's rejected finding | `git show origin/main:TODO.md` 580–586 | entry present before the batch, names "N cases", "N red", line ranges; gate 6 has a section "the rejection is correct"; gates 8 and 9 cite the entry's line only |
| Static scan, added lines | `git diff origin/main..HEAD -- api/ tests/ \| grep '^+' \| grep -Ei 'api_key\|secret\|token\|password\|os.system\|shell=True\|eval(\|exec(\|pickle\|subprocess\|f"SELECT'` | **NONE** |
| Workflow | pending dir, §4.52 in the spec, thresholds, PLAN-V4, registry/issueHelp/issue-codes | no 2026-12-05 pending; §4.52 present; `_ABSENT_STATUSES` row added; PLAN-V4 row added; no registry/issueHelp/issue-codes change |
| Message claims spot-checked in code | `compute_impact_health` early return; `models/job.py:97,99`; `sqlite_store.py:197,199,2250-2255`; `crawl.py:2581`; `check_ai_bot_access(None)` at `engine.py:773` with the `except Exception` at `:777-779`; `SITEMAP_MISSING` (2, 2) at `registry.py:242`; `SD2.3` in `sitemap.py:109,341,353`; one `Preflight(` construction site | all as the messages describe |

---

## Blocking findings

### B1 — the tally window is described as "most recent" and counted as something else

`585dcf4`:

> Across the thirteen most recent gate files up to and including gate 1 on this section, eleven
> verdicts are REJECTED and two APPROVED: robots-cap gate 32 and panel-discovery gate 4. Gates 3, 4,
> 5 and 9 each recounted it from `docs/cycles` itself, and in all eleven the verdict line approves
> the shipped code.

Two measurements of "thirteen gate files", both run here:

| Window | Members | Verdicts |
|---|---|---|
| the thirteen **most recent** (mtime or commit order — the ten reports share one commit) | gate10, 9, 8, 7, 6, 5, 4, 3, 2, gate1, panel 4, panel 3, panel 2 | **12 REJECTED, 1 APPROVED** |
| the thirteen **ending at gate 1** | gate1, panel 4, panel 3, panel 2, panel-orig, robots-cap 32…25 | **11 REJECTED, 2 APPROVED** |

The figures and both named approvals fit the second window, which is not the most recent and has not
been since gate 2 was written. The window has a precise name, and gate 2 gave it: its O3 says "the
thirteen most recent gate files up to and including the gate-37 report (robots-cap 25–32, four
panel-discovery, discovery-write-side)". The parenthetical is what made it checkable; compress the
phrase to "up to and including gate 1" and "most recent" is left carrying a set it no longer
describes, because nine gate files now sit above gate 1.

This gate's own report is the eleventh file above gate 1, so the most-recent window shifts again:
gate11, gate10…gate1, panel 4, panel 3 — twelve REJECTED and one APPROVED, with panel-discovery gate 2
pushed out. The count in this sentence is one that this report falsifies further, not one it
confirms.

### B2 — the locator was published four times; the mechanism is true once

Work message, `9c212d9`:

> Cited by title, not by line: this batch keeps adding adjacents above that entry, so each unscoped
> line number published for it was invalidated by an edit in the commit that published it -- four
> values in four rounds.

Docs message, `585dcf4`:

> ... and three landed on one line number, published wrong four times running because each round
> added an adjacent above that entry in the same commit that printed the number.

Measured, commit by commit, from the dangling pre-amendment tips (all thirteen are still in the
object database and all are non-ancestors of HEAD):

| Commit | Role | Prints | Entry is at | `TODO.md` in that commit? |
|---|---|---|---|---|
| `6afa470` | docs | `:580` | 599 | **no** — the 19 lines were added by its sibling `c177cfb` |
| `c89e57c` | work | `:599 in this commit` | 602 | **yes** — the +3-line net edit is its own |
| `4d96339` | docs | `:599 in this batch` | 602 | **no** — already stale on arrival |
| `468a46a` | docs | `:602` | 605 | **no** — the 3 net lines were added by its sibling `bb642ed` |

One of four satisfies "invalidated by an edit in the commit that published it". Three do not, and for
two of them the mechanism is not merely false but impossible: a docs commit only adds report files,
so it can never move `TODO.md`. The number was moved by the *round*; the sentence says the *commit*,
and the message is careful to distinguish those two words everywhere else.

"Four values in four rounds" fails twice:

- **values**: three distinct values were published — `:580`, `:599`, `:602`. Four is the number of
  *publications*, because `:599` was published in both commits of its round.
- **rounds**: three rounds printed a wrong number (the rounds that produced `6afa470`, `c89e57c`
  + `4d96339`, and `468a46a`). The round that produced `805fc9a` + `2506a14` printed none.

Read the qualifier strictly and the sentence contradicts itself: "unscoped" excludes both `:599`
citations (they say "in this commit" / "in this batch"), leaving two unscoped publications, `:580`
and `:602`, and then "four values" has nothing to count — and neither of those two was invalidated
by its own commit either.

The spec copy was not fixed with the message. `docs/functional-specification.md:5199-5201`:

> It is cited by title because this batch keeps adding adjacents above it, so each published line
> number was invalidated by an edit in the commit that published it — four values, each measured
> correctly and false by the time it was committed.

No "unscoped" here at all, so it still carries exactly the universal gate 10's B2 rejected for the
ref-scoped `:580` at `origin/main` / `5a8e29d` / `784dcaa`, which was published and stayed true. The
round split the sentence in one artefact and left its sibling standing — the failure the docs message
describes twice and attributes to gates 4 and 8 only.

What does hold, and is not in dispute: the conclusion (cite by title) is right; `:N` for an entry
this batch keeps writing above is exactly the shape that goes stale; and the four values were each
measured correctly at some earlier revision and false by the time they were committed.

### B3 — gate 10's B3 is fixed in one commit and still standing in the other

Work message, `9c212d9`:

> The code here was approved at its first reading and never changed; every gate that rejected this
> batch rejected a published sentence and nothing else.

Gate 10's B3 said, of the same sentence in the docs message: "the first rejection was not
documentation only. Gate 1's F1 was 'a table row has no test'". Its evidence: the two SSRF cases
were added between `dd533a6` and `44b906e`, 84 insertions / 5 deletions. Re-measured here: the whole
84/5 is in `dd533a6..44b906e`, one file, and it is the round that answered gate 1. Gate 10 also
rejected the counter-reading that the rejected thing was the claim rather than the coverage.

The docs message now carries the correction ("One of those rejections was not closed in documents
alone: gate 1's F1 ..."). The work message, which is the one a reader of the fix commit sees, still
publishes the universal. Gate 1 is one of the gates that rejected this batch, so the sentence is
false as written.

It is also the third copy-left-standing in this batch after gate 4's B2 and gate 8's B2 — the two the
docs message now counts. A round whose subject is "a copy left standing when its sibling was fixed"
left two (this one, and the spec sentence in B2).

---

## Accuracy of the four B1–B4 fixes gate 10 asked for

| Fix | Accurate? | Evidence |
|---|---|---|
| **B1** "every" → "most", and the two copies named | **Mostly** | "Most" holds: at least five of the nine post-first rejections (gates 6–10) are sentences written while answering the previous gate. Gate 4's B2 and gate 8's B2 are correctly identified as survivors ("the entry repeats the exact sentence the spec fixed"; "was not touched"). But the same sentence's third clause, the locator mechanism, is false — B2 above. |
| **B2** scope the work message's universal, "four values in four rounds" | **No — introduced a new wrong figure** | "Unscoped" does fix the contradiction with the gate-6 ref-scoped `:580`, which is what gate 10 asked. It also leaves the causal clause false for three of four publications, adds "four rounds" for three rounds (and "four values" for three values), and leaves the spec's copy of the universal unqualified. This is the "correcting one half of the sentence and carrying the other" shape the LEARNINGS entry names. |
| **B3** the docs-message bullet | **Yes, for the docs message** | It now says gate 1's F1 was a table row with no test and that the two SSRF cases followed; the tally bullet claims only that the eleven verdict lines approve the code, which is true. The work message's copy is untouched — B3 above. |
| **B4** seam range at the zero end | **Yes** | The work message publishes no range and points at the adjacent; the adjacent says "reddens up to three of those tests depending on where it lands and whether it adds lines", then lists 3 / 2 / 1 / 0. Measured here: 26/10/23/3 at HEAD, byte-identical regions, 3 failed in the true pre-anchor state. |

The added-count removal the message explains (no count of the reports, because this commit carries
the one that reviewed it) is correct and honest: the glob carries no number and the reason is stated.

---

## Non-blocking observations

- **N1 — the three clauses double-count gate 8.** "Most ...; two landed on a copy ... (gate 4's B2
  and gate 8's B2); and three landed on one line number ..." reads as a partition of the nine, and
  5 + 2 + 3 = 10. It survives only if the two and the three are subsets of "most", which the sentence
  does not say; gate 8's B1 and B2 put it in both groups.
- **N2 — "which is why `git diff dd533a6 HEAD -- tests/` is 84 insertions and 5 deletions"** — the
  figure is right, but the two SSRF cases are about half of it. The same commit also added the
  membership pin, rewrote the class docstring (gate 4's O1), and added gate 1's N2/N3 assertions.
- **N3 — "Gates 6, 8 and 9 each confirmed the rejection"** — gate 10's N3, unfixed. Gate 6 has a
  section saying so; gates 8 and 9 cite the entry's line at named revisions, which presupposes it.
  "Gate 6 confirmed the rejection; gates 8 and 9 confirmed the entry" is the exact form.
- **N4 — "its 0.1-second budget is set inside the test"** — gate 10's N2, unfixed. It is the module's
  autouse fixture at `:93`; the healthy-run case at the line below asserts under it.
- **N5 — the pending micro-spec is untracked** — gate 10's N6, unfixed. "Proposed in `docs/pending/`"
  is true of the working tree, not of either commit; the file states it is unimplemented, and nothing
  in `api/` or `tests/` implements it.
- **N6 — run-by-run figures remain in the work message** — gate 10's N4, unfixed: "6971 passed",
  "three times in ten full-suite runs here", "43 targeted runs", "machine load was 1.74". This gate's
  run reproduced 6971 / 3 / 2 with the flake silent, so they hold today; a run in which the flake
  fires reports 6970 + 1 failed and falsifies the first of them. The docs message's "as of this
  commit" frees its own flake sentence.
- **N7 — the glob claim is a set-claim that grows.** "Every verdict line in
  `docs/cycles/2026-12-05_discovery-write-side*` approves the code" is true today (ten for ten) and
  remains true only while every later gate on this batch approves the code. It is the same shape as
  the count that was correctly removed, one level weaker — it now depends on this gate, which does
  approve the code.

---

## State

- **Code:** APPROVED, eleventh reading. `api/` byte-identical to `dd533a6` and to `backup-gate38`.
  Nothing in this batch reaches the image HEAD pass.
- **Tests:** green on this run — 6971 passed / 3 skipped / 2 deselected, 246.75s, exit 0; the flake
  did not fire. Frontend 437 / 56 files; eslint exit 0. Every published figure that describes the
  code reproduced: 27 cases and their 14/4/6/2/1 split, 21/6 pre-fix, the two SSRF cases red on the
  mutation and all 6966/6967 pre-fix tests green on it, seam B 26/10/23/3, the three-test seam
  sensitivity at the true pre-anchor state, and the count guard at 20 vs 19.
- **Prose:** three false claims, each a set-claim of the class the batch's own lesson names — a
  window that is not the set it counts, a mechanism true in one instance of four, and a universal
  fixed in one artefact and left in its sibling. Two of the four gate-10 fixes are accurate (B3 for
  the docs message, B4); B1 is accurate on its own clause; B2 replaced one miscount with another and
  left the spec copy standing.
- **Workflow:** pending §4.52 micro-spec folded and deleted; §4.52 present; thresholds row added;
  issue-code parity untouched; PLAN-V4 row present; both commits unpushed. The one untracked file is
  the separate image-head proposal, unapproved and unimplemented, and was not read as a §4.52
  artefact.
