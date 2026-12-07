# QA gate 12 — §4.52 discovery write side (`origin/main..HEAD`)

**Gate run:** 2026-12-07, read-only over committed state. The tree held one
untracked file at gate start and still does —
`docs/pending/2026-12-07_image-head-healthy-run-budget.md`, a separate,
unapproved micro-spec that this gate did not read as a §4.52 artefact and did
not implement. No `stash`/`checkout`/`restore`/`reset`/`clean`/`worktree` was
run. Every pre-fix, mutation and reproduction copy was built with
`git archive` under `~/.hermes/cache/scratch/gate12/`, outside the repo. The
only file this gate writes is this report.

---

## Paste-ready verdict for Claude Code

```
QA GATE 12 on §4.52 (origin/main..HEAD = b5b22d3 + a01c471): REJECTED — code
APPROVED and unchanged for the twelfth reading, prose only.

Code: `git diff dd533a6 HEAD -- api/` empty; `git diff backup-gate38 HEAD --
api/` empty; `git diff backup-gate38 HEAD -- tests/` is the one docstring line
"One case per row" -> "At least one case per row" (gate 4's O1). Nothing to
change in `api/` or `tests/`.

Suites as found: backend 6971 passed / 3 skipped / 2 deselected in 252.76s
(the image-HEAD flake did NOT fire); frontend 437 passed / 56 files in 7.20s.
Both match the work message.

Two published claims are false:

B1 — work message: "On a site that also crawled at least one page it lost
health-score points for a sitemap nobody looked at." False for a start URL
that redirects: `parser.py:328` stores the page under `result.final_url or
result.url`, the SITEMAP_MISSING row is written against `normalised_start`
(`engine.py:828`), and `compute_impact_health` charges only URLs in
`page_norm_urls` (`job_store_base.py:384-396`). Pages crawled, start URL not
among them, no deduction. The spec (5134-5137) and LEARNINGS (330) both carry
the clause the message omits. Gate 4's B2 rejected this unconditioned shape as
blocking when it stood in LEARNINGS. Fix: "On a site whose start URL is among
the crawled pages it lost health-score points ...".

B2 — gate-report message: "No count of those files is given here, because this
commit carries the report that reviewed it, so any count is wrong by one as
soon as it is written." No committed report reviewed `a01c471`: gate 11's
report (in this commit) records its range as `585dcf4` + `9c212d9`. A count
moves because the next gate writes one more file, not because this commit
carries its own reviewer. Fix: "... because the next gate writes one more
report, so any count is wrong by one as soon as it is written."

Non-blocking, all named in the report: the "TODO adjacent 49" locator (item 49
is the seam entry; the count becomes 50 on the next adjacent); the new flake
adjacent duplicates the pre-existing one at `TODO.md:763`; "found during this
batch" overstates a defect recorded 2026-11-30; the backend run count is a
re-runnable figure and the paragraph's "re-running the suite does not falsify
anything here" is a universal the message's own last line contradicts.

Do not take up any pending spec until this batch is approved and re-gated.
```

---

## Findings

### Blocking

**B1 — the work message's health-score sentence is unconditioned, and it is the
third copy of a sentence the spec and LEARNINGS were both corrected to fix.**

`b5b22d3`:

> On a site that also crawled at least one page it lost health-score points for
> a sitemap nobody looked at; a crawl that reached no pages scores the same
> either way, since compute_impact_health returns early on an empty page list.

"Crawled at least one page" is not the condition. The condition is that the
**start URL** is among the crawled pages:

- `api/crawler/parser.py:328`: `page_url = result.final_url or result.url` — a
  page is stored under the URL it landed on, not the one requested.
- `api/crawler/engine.py:827-829`: the `SITEMAP_MISSING` issue is constructed
  with `normalised_start` as its page at `:828`.
- `api/services/job_store_base.py:384-396`: the score loops
  `for url in page_norm_urls`, so an issue keyed to a URL that is not a crawled
  page charges nothing.

So a crawl whose start URL redirects (http→https, apex→www, `/index`→`/`)
crawls pages, stores them under the final URL, and loses no health points at
all. The sentence is false in a common, realisable state.

Both sibling copies already say the true thing:

- `docs/functional-specification.md:5134-5137`: "Where the start URL is itself
  among the crawled pages, it lost health-score points ... so the deduction
  lands only when those two meet."
- `LEARNINGS.md:330`: "... wherever the start URL was among the crawled pages".

This is the third appearance of one sentence. Gate 1's N5 loosened the spec to
"the loss is real only when pages were crawled". Gate 4's B2 then rejected the
unconditioned form **as blocking** in LEARNINGS. Gate 5's N2 called the looser
form in LEARNINGS' title non-blocking and noted it was not the spec's clause;
the title was subsequently corrected to the spec's clause. The spec and
LEARNINGS were fixed; the commit message was not. That is precisely the failure
mode you asked about — two copies corrected, the third left standing — and it
is the same sentence in all three rounds.

Fix: "On a site whose start URL is among the crawled pages it lost health-score
points for a sitemap nobody looked at".

**B2 — the gate message explains a correct decision with a false reason.**

`a01c471`:

> No count of those files is given here, because this commit carries the report
> that reviewed it, so any count is wrong by one as soon as it is written.

The decision (no count) is right. The reason is wrong under either reading of
"it":

- **it = this commit.** Nothing in `a01c471` reviewed `a01c471`. Gate 11's
  report, which this commit carries, states its own range: "`origin/main..HEAD`
  — `9c212d9` (fix) + `585dcf4` (ten gate reports)" (`gate11-qa-gate.md:3`).
  The reports in this commit review the revision before the B1-B3 fixes were
  applied; `585dcf4`'s message still carries the thirteen-file tally that B1
  deleted.
- **it = the batch.** True that this commit carries reports that reviewed the
  batch — but then the "so" does not follow. Carrying a retrospective report is
  not what makes a count off by one; the next gate's file is.

Either way the sentence asserts a causal fact that the artifact contradicts.
This is the same self-referential class the paragraph has already lost twice
(the tally, the line number), and it survived the rewrite that deleted the
tally. Fix: "... because the next gate writes one more report, so any count is
wrong by one as soon as it is written."

### Non-blocking

- **O1 — `TODO adjacent 49` is a locator, not an identifier.** The adjacent
  section is headed "(49)" and holds 49 checkbox items; the flake is item 20,
  and **item 49 is the seam-apparatus entry**. Reading "adjacent 49" as the
  49th adjacent names a different defect; reading it as the section names a
  group. It also moves: recording one more adjacent makes the heading (50) and
  the phrase stops resolving. This is the class B2 replaced with a title for
  the integers entry, still standing for this one. Cite it by title ("the
  image-HEAD flake adjacent"), which is stable and disambiguates from O2.
- **O2 — the new flake adjacent duplicates an existing one.**
  `TODO.md:763` already records `test_three_oversized_images_are_measured_and_flagged`
  as flaky: same test, same 0.1 s autouse fixture at `:93`, same line `:186`,
  same mechanism, same conclusion ("it is the control case for the budget tests
  around it"), dated 2026-11-30. The batch added a second entry for it at item
  20 rather than annotating the first. "Five adjacents recorded" is a true
  count of additions, but one re-records a known defect, and the two entries
  publish different figures ("failed once in four full-suite runs on
  2026-11-30" / "6,506 passed across three consecutive runs" at `:765-776`;
  "seventh, ninth and tenth full-suite runs of this session" at item 20). Two
  records of one defect drift. Merge into the 2026-11-30 entry.
- **O3 — "a pre-existing flake found during this batch"** overstates. It is
  pre-existing, and it is recorded from 2026-11-30; the batch re-triggered it.
  With O2 fixed, "re-triggered during this batch" is the true verb.
- **O4 — the backend run count is the figure a suite run can falsify, and the
  paragraph claims otherwise.** "Backend 6971 passed / 3 skipped / 2
  deselected" is true of the run at commit time and this gate reproduced it
  exactly (6971 / 3 / 2, 252.76 s). But it is a claim about one run, and the
  same paragraph says "re-running the suite does not falsify anything here".
  It can: the flake exists, and a re-run that fires it reports 6969 / 2 failed,
  contradicting the message's last line. The honest form scopes the claim to
  the flake figures — "no figure in this paragraph is a re-measured claim" —
  rather than to the message.
- **O5 — "in every round of this batch, a sentence written about the previous
  round's findings was rejected by the next gate"** is a universal whose truth
  is supplied by the gate reading it. It holds through round 11 only because
  this gate rejected; an approving gate 12 would have made it false. It is
  checkable for rounds 1-10 (each gate's findings attack a sentence from the
  round that closed the previous gate) and this gate adds round 11, so it is
  true at `HEAD` — but a reader cannot verify the round it is standing in.
  Worth anchoring to the gate names, as gate 4's O2 asked of "consecutive".
- **O6 — the micro-spec approval is not observable in git.**
  `docs/pending/2026-12-05_discovery-tri-state-on-the-write-side.md` is in no
  revision (`git show origin/main:` and `git show HEAD:` both fail), so
  "approved 2026-12-05, folded and deleted at the completion step" rests on the
  record outside the repo. Not a defect; stated so the next reader does not go
  looking for the deleted file in history.

---

## Answers to the three questions asked

**1. Is every claim true at this commit?** No. B1 and B2 above. Everything else
I could check is true, including the figures that have been wrong in earlier
rounds: 27 collected / 14+4+6+2+1 breakdown; 21 failed / 6 passed against the
pre-fix tree with exactly the six passers described; two SSRF cases and only
those two reddening under the mutation; seam B 26/10/23/3 with a byte-identical
169-line region; 32 lines added; three seam parity tests reddening pre-re-anchor;
`test_spec_test_counts_are_real.py` at 20 now and 19 at `origin/main`; five
adjacents and 44→49; all four published line numbers false at their revisions;
both suites.

**2. Any remaining figure or enumeration that a report, a suite run, or another
adjacent would falsify?** Yes, four:
`TODO adjacent 49` (O1 — falsified by recording one more adjacent, and already
ambiguous), the backend run count (O4 — falsified by a suite run that hits the
flake), "Five adjacents recorded" (falsified by a sixth), and "that file now
collects 20" (falsified by publishing one more parsed test count). The last two
are true now and legitimate as statements about this commit; they are named
because they have short half-lives. "The file fails 21 of its 27 tests" is
stable while the test file is fixed and the message says it is unguarded.

**3. Did the three fixes introduce a new wrong claim?** B3's new sentence is
true ("The first gate found a table row with no test case; after it, what the
gates rejected was published sentences" — gate 1's F1 is the missing case;
gates 2-11 wrote only prose findings). B2's correction is true in both
artefacts: all four line numbers were false at the revisions that carried them
(580 = the flake adjacent at `6afa470`; 599 and 602 blank at `c89e57c`,
`4d96339`, `468a46a`; the entry at 599/602/605). B1's deletion is complete —
the message contains no count of any gate set — but the paragraph it rewrote
kept a false rationale (B2) and a moving locator (O1). The flake paragraph's
rewrite removed the rate and the run count (falsifiable, correctly removed)
and replaced them with an invariance claim the message's own last line
contradicts (O4).

---

## Evidence (every row from a command run in this gate)

| Claim | Command | Result |
|---|---|---|
| Range / tree | `git log --oneline origin/main..HEAD`; `git status --porcelain` | `a01c471`, `b5b22d3`; one untracked file, the image-head pending spec; no modifications |
| Code unchanged since the first reading | `git diff dd533a6 HEAD -- api/`; `git diff backup-gate38 HEAD -- api/` | both empty (0 lines) |
| Tests diff since gate 2's tip | `git diff backup-gate38 HEAD -- tests/` | one line: "One case per row" → "At least one case per row" (gate 4's O1) |
| Gate 2's tip is what `backup-gate38` holds | `git log -1 --format='%h %s' backup-gate38`; `gate2-qa-gate.md:58` | `1eef608`, "docs(cycles): gate 37 approved the code..."; gate 2 records `HEAD 1eef608` |
| Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6971 passed, 3 skipped, 2 deselected**, 22 warnings, 252.76 s — flake did not fire |
| Frontend suite | `cd frontend && npx vitest run` | **437 passed, 56 files**, 7.20 s |
| New test file collected count | `./venv/bin/python -m pytest tests/test_discovery_writes_what_it_measured.py --collect-only -q` | 27 collected; classes give 14 / 4 / 6 / 2 / 1 |
| Pre-fix probe | `git archive origin/main` + declare `_ABSENT_STATUSES` + HEAD's test file | **21 failed, 6 passed**; the six passers are 200, 404, 410, the membership pin, parsed sitemap, reached-and-absent |
| SSRF mutation | HEAD archive, SSRF return site `found=None` → `found=False` | **2 failed, 25 passed** — exactly the two SSRF cases |
| Seam B live measurement | `./venv/bin/python tests/tools/measure_seams.py` | A 14/8/4/10, B **26/10/23/3** |
| Seam region identity | `git show origin/main:api/crawler/engine.py \| sed -n '959,1127p'` vs `sed -n '991,1159p'` at HEAD | **identical**, 169 lines each (+32) |
| Seam parity tests before re-anchor | HEAD archive with `origin/main`'s spec + seam test + measure script | **3 failed**, 5 passed, 1 skipped |
| Spec test-count guard | collect-only at HEAD vs `origin/main` tree | **20** collected vs **19** |
| Verdict lines | `grep -n "Verdict\|VERDICT" docs/cycles/2026-12-05_discovery-write-side*.md` | 11 files, every one "code APPROVED"; all 11 reject prose |
| Four line numbers at their revisions | `git show <sha>:TODO.md \| sed -n '<n>p'` for 6afa470:580, c89e57c:599, 4d96339:599, 468a46a:602 | 580 = flake adjacent; 599 and 602 blank; entry at 599/602/605 — all four false where published |
| TODO pointer | `grep -n "other published integers" TODO.md`; messages grepped for `:N` | cited by title, no line number for the entry |
| Five adjacents | TODO diff; section heading | **44 → 49**, five new items; 49 checkbox items counted |
| Duplicate flake record | `grep -n "is flaky on a" TODO.md` | `:763`, dated 2026-11-30 — same test, same :93 budget, same :186 assertion |
| Flake reachability | `git diff origin/main..HEAD --stat -- tests/test_image_head_pass_keeps_its_partials.py`; autouse fixture at `:93`; new-file grep | byte-identical; `_short_budget` autouse fixture; **0** references in the new test file |
| Health-score counterexample | `parser.py:328`; `engine.py:826`; `job_store_base.py:384-396` | page keyed to `final_url or url`; issue keyed to `normalised_start`; score loops `page_norm_urls` |
| Gate 11's range | `gate11-qa-gate.md:3` | `9c212d9` + `585dcf4` — not `a01c471` |
| Batch between the two seam re-anchors changed no engine.py | `git diff --stat ce68c57 784dcaa -- api/crawler/engine.py` | empty |
| Static scan (added lines) | added lines of the range grepped for `os.system`, `shell=True`, `eval(`, `exec(`, `pickle`, `subprocess`, secret words, SQL f-strings | **no hits** |
| Batches between | `git log origin/main..HEAD` | 2 commits, both unpushed — expected while unapproved |

---

## Workflow compliance

- **Spec folded, pending deleted:** §4.52 is in
  `docs/functional-specification.md:5084-5250`; the 2026-12-05 pending file is
  in no revision (see O6). Folded-and-deleted is consistent with the artefact;
  the approval is not observable in git.
- **thresholds.md:** one row added for `_ABSENT_STATUSES` (404/410) — a
  protocol bound, no env override, stated as such. Appropriate.
- **issue-codes.md / registry:** untouched; §4.52 adds no code and only
  suppresses `SITEMAP_MISSING` on an unreachable site. Correct.
- **PLAN-V4.0.md:** one worked-example row added (per-item step 2). Correct.
- **LEARNINGS.md:** the 2026-12-05 entry added with three standing-lesson shapes.
- **Tests**: 27 cases, adversarial pair present and separately pinned; the
  mutation kills exactly the two cases that claim to kill it.
- **GUI architecture:** no frontend file touched.
- **WP safety:** no WP-touching code in the range.

## State

- Code, tests, thresholds, registry, PLAN-V4 row, seam apparatus and the run
  counts: approved. Nothing under `api/` has changed since `dd533a6`.
- Two published claims are false (B1, B2). Under the standing precedent for
  this class — code approved, prose rejected — the verdict is **REJECTED**.
- The tree was untouched apart from this file.
