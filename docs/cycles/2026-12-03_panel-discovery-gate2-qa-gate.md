# QA Gate 34 — panel discovery states, second gate (2026-12-03)

**Verdict: REJECTED — documentation only. The component, the test file and the
rendered behaviour are APPROVED and are byte-identical to the tree gate 33
approved; no code change and no new test is needed. Two published statements
are false and one of them is contradicted by another paragraph of the same
section.**

Range: `13845b6..HEAD`, two commits — `7c4ac7c` (the amended fix) and `aa26e11`
(gate 33's report). Working tree clean at start (`git status --porcelain`
empty). No stash, checkout, restore, reset, clean or worktree was run; no
tracked file was touched. The only writes were this file and a throwaway SQLite
database plus probe under `/Users/davemini/.hermes/cache/scratch/`.

The three sentences gate 33 rejected are corrected and are now true. The
corrections introduced no false statement beyond one widened universal ("no
figure is published", below, N1 — wording). What blocks is older and was missed
by gate 33: the section, the LEARNINGS entry, the test docstring and the commit
message all name "a row whose discovery `SELECT` raised" as a producer of
`found: null`, and it is not one — a raised `SELECT` yields a `null` **wrapper**,
no `found` key, and no card at all, which §4.51's own Limits paragraph says.
Separately, `TODO.md`'s adjacent item 11 is the same defect, still open, and now
false about the code.

---

## Paste-ready verdict for Claude Code

```
VERDICT: REJECTED — documentation only; no code change and no new test needed.

Range: origin/main..HEAD, 2 commits, 13845b6..7c4ac7c + aa26e11 (HEAD aa26e11).
Code: APPROVED and unchanged from gate 33's approved tree — git diff
9db370f..HEAD -- frontend/ is empty.
Suite: backend 6942 passed / 3 skipped / 2 deselected (247.53s, exit 0);
frontend 437 passed in 56 files; ESLint exit 0 on both changed JS files;
test_spec_test_counts_are_real.py + test_todo_adjacent_count_is_real.py
33 passed. Gate 33's figures reproduce.

Gate 33's three findings are correctly fixed: the comparative count claim is
gone (recount: the spec cites 21 frontend test files, 20 exist, three publish
case counts); the LEARNINGS sentence now matches origin/main (no frontend test
contained either card's strings or rendered CategoryPanel with the sitemap or
crawlability key); the commit message no longer claims docs/pending/ is empty
(15 files remain, not this feature's).

Two false statements remain, both documentation:

F1 (documents, four places). "a row whose discovery SELECT raised" is named as
   a producer of `found: null`. It is not. Measured: a row whose discovery
   columns are NULL returns {'found': None, ...}; after the discovery SELECT is
   made to raise, get_summary returns robots_txt=None and sitemap=None (the
   wrapper), with no 'found' key, so CategoryPanel's `data.summary?.x &&` guard
   suppresses the card. §4.51's own Limits paragraph says exactly this, so the
   section contradicts itself. Fix: drop the raised-SELECT member from the
   producer list in docs/functional-specification.md:4998-5000,
   LEARNINGS.md:331, the CategoryPanelDiscovery.test.jsx header (lines 4-6) and
   the 7c4ac7c message; keep the three real producers (pre-column NULL,
   /scan-page never writing sitemap_found, scan_page's robots fetch raising).

F2 (TODO.md:477). Adjacent item 11 is the same defect, still open, and now
   false: it says the panel "still prints 'No robots.txt found' and 'No sitemap
   found'" for found: null and that "No frontend test covers either branch".
   The "Swept in since" note and the commit message name only item 44. Fix:
   close item 11 (or fold it into the note), keep the adjacent header honest
   (44 -> 43), re-run test_todo_adjacent_count_is_real.py.

N1 (wording, non-blocking). §4.51:5050 says "No figure is published for this
   file" in a paragraph that publishes four arrival shapes. True of test counts
   (the checker's sense); false of numbers. Suggest "No test count is published
   for this file".

N2/N3 (pre-existing, carried as gate 33 left them): the dangling
   docs/pending/2026-12-03_panel-discovery-not-recorded.md pointers in both
   docstrings; the true-with-no-count sitemap card printing "0 URLs in
   sitemap"; P5 used in a sense its index row (LEARNINGS.md:166) does not give.

Do not take up the next item until F1 and F2 are corrected and this batch is
re-gated. Do not implement any pending spec until it is approved.
```

---

## 1. Evidence (every row from a command run in this gate)

| # | Check | Command | Result |
|---|---|---|---|
| 1 | Range | `git log --oneline origin/main..HEAD` | 2 commits: `aa26e11 docs(cycles): …`, `7c4ac7c fix(panel): …` |
| 2 | origin/main | `git rev-parse origin/main` | `13845b60f87a…` — matches the stated base |
| 3 | Tree clean at start | `git status --porcelain` | empty |
| 4 | Code unchanged since gate 33 | `git diff 9db370f..HEAD -- frontend/` | empty |
| 5 | What the amend touched | `git diff 9db370f 7c4ac7c --stat` | `LEARNINGS.md` 2 +-, `docs/functional-specification.md` 19 +- only |
| 6 | Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | `6942 passed, 3 skipped, 2 deselected, 22 warnings in 247.53s`, exit 0 |
| 7 | Frontend suite | `cd frontend && npx vitest run` | `Test Files 56 passed (56)` / `Tests 437 passed (437)` |
| 8 | Lint | `npx eslint src/components/CategoryPanel.jsx src/components/__tests__/CategoryPanelDiscovery.test.jsx` | no output, exit 0 |
| 9 | Count/TODO checkers | `pytest tests/test_spec_test_counts_are_real.py tests/test_todo_adjacent_count_is_real.py -q` | `33 passed in 8.51s` (19 + 14, gate 33's figures) |
| 10 | Frontend test citations recounted | script over `docs/functional-specification.md`, basenames deduped, existence at HEAD | 21 distinct files (incl. the new one), 20 exist (`PagePriority.test.jsx` is stale for `PagePriorityPanel.test.jsx`), 20 are *other* files; three publish case counts: `ScanFailureIsVisible` (6 cases), `DeadUiContracts` (5 cases; 3 red) + (2 further cases), `WholeListCounts` (8 cases) |
| 11 | origin/main had no card test | `git grep -n -i "No sitemap found\|Sitemap found\|No robots.txt found\|robots.txt found" origin/main -- frontend/src`; `git grep -n "'sitemap'\|'crawlability'" origin/main -- 'frontend/src/**/*.test.jsx'` | strings appear only in `CategoryPanel.jsx` itself (and an unrelated `issueHelp.json` title); no test file passes either key to `CategoryPanel` (existing tests use `metadata` / `security`) |
| 12 | Null producer — pre-column / never written | scratch probe against the real `SQLiteJobStore`: `create_job` then `get_summary` | `robots_txt = {'found': None, 'rules': []}`, `sitemap = {'found': None, 'url': None, 'url_count': 0}` |
| 13 | Null producer — discovery SELECT raises | same probe, after `ALTER TABLE crawl_jobs RENAME COLUMN sitemap_found/robots_txt_found` | `robots_txt = None`, `sitemap = None`, `'found' in robots_txt? False`; log line `Could not load discovery info for job …: no such column` |
| 14 | /scan-page writes no sitemap_found | `sed -n '2700,2732p' api/routers/crawl.py` | both `update_job` calls pass `robots_txt_found`/`robots_txt_rules` only; `create_job` (`sqlite_store.py:368-388`) omits every discovery column, so `sitemap_found` stays NULL |
| 15 | scan_page robots=None on fetch raise | `sed -n '2545,2582p' api/routers/crawl.py` | `except Exception …: robots_found = None` |
| 16 | Migration leaves legacy rows NULL | `sed -n '190,201p' api/services/sqlite_store.py` | `("robots_txt_found", "INTEGER")`, `("sitemap_found", "INTEGER")` — no default |
| 17 | Section 4.51's two ternaries were the only ones | `git show 13845b6:frontend/src/components/CategoryPanel.jsx \| grep -n "\.found"`; summary reads | `.found` at 339 and 366 only; the only `summary.*` fields the panel reads are `sitemap` (5) and `robots_txt` (4) |
| 18 | Single summary builder | `grep -rn "def get_summary" --include=*.py api/` | one, `api/services/sqlite_store.py:814` |
| 19 | TODO adjacent recount | script over `TODO.md` at `13845b6` and HEAD | 45 items at 13845b6, the removed bullet was item 44; 44 items at HEAD, header says 44; **item 11 is still open** |
| 20 | pdf/dip contract at 9db370f | `git diff 9db370f..HEAD --stat` | code, tests, PLAN-V4.0 and TODO all unchanged since gate 33's review |
| 21 | Static scan of added lines | `git diff origin/main..HEAD \| grep '^+' \| grep -nE "eval\(\|new Function\|shell=True\|os\.system\|pickle\.\|password\|secret\|api_key\|Bearer\|subprocess"` | one match, gate 33's own evidence-table text; no code |
| 22 | Whitespace | `git diff origin/main..HEAD --check` | clean (exit 0) |
| 23 | Pending dir | `ls docs/pending/` | 15 files plus `OLD/`; `2026-12-03_panel-discovery-not-recorded.md` absent |

### Carried over, not re-run in this gate

Gate 33's pre-fix red-set (4 red / 6 green) and its seven-mutant table were not
re-run here. The component and test file are byte-identical to the tree those
ran against (row 4), the test file holds exactly 10 tests of which 4 are the
null / key-absent cases, and the assertion in each of those four requires
`Not recorded` to be present — so 4 red / 6 green is arithmetically what the
recorded run must produce. The mutant figures remain gate 33's, not this
gate's.

---

## 2. Gate 33's three findings, recounted

**F1 — the comparative count claim.** Deleted, not recounted. The remaining
sentence is "No figure is published for this file, because
`tests/test_spec_test_counts_are_real.py` checks published counts only for
backend `tests/*.py` claims, so a number here would be guarded by nothing." The
checker's `_CLAIM` regex requires a backticked `tests/<name>.py` (`[a-z0-9_]+`
— no slashes, no periods in the gap), so a frontend `.test.jsx` claim cannot
match it. True. Recount of the numbers gate 33 published: the spec cites **21**
distinct frontend test files including the new one, **20** exist
(`PagePriority.test.jsx` is a stale name for
`frontend/src/components/__tests__/PagePriorityPanel.test.jsx`), **three** of
them publish case counts (`ScanFailureIsVisible` 6 cases, `DeadUiContracts` 5
cases/3 red plus 2 further cases, `WholeListCounts` 8 cases). Gate 33's evidence
row says "22 distinct names (incl. the new file), 21 others, 20 exist" — that
counts distinct *citation strings* (the abbreviated `frontend/.../X.test.jsx`
and the full path count twice), not files. By file: 21 cited, 20 other, 19 of
those exist. The commit message's phrasing for this cycle, "the document cites
21 (20 exist)", is the file-accurate one.

**F2 — the LEARNINGS coverage sentence.** Now: "at `origin/main` no frontend
test contained either card's strings or rendered `CategoryPanel` with the
`sitemap` or `crawlability` key". Verified at origin/main (row 11): true. The
five test files that import `CategoryPanel` use category keys `metadata` and
`security`; `Home.scope.test.jsx`'s `'sitemap'` is a `discovery_tier` fixture,
not a panel key.

**F3 — "empty again".** Now: "its pending file deleted". `docs/pending/` holds
15 files (plus `OLD/`), including nothing for this feature. True.

---

## 3. What is false now

### F1 — "a row whose discovery SELECT raised" is not a producer of `found: null`

Appears in four places, all unchanged by the amend:

- `docs/functional-specification.md:4998-5000`: "`None` means the fact was
  never recorded — an audit saved before the column existed, or a row whose
  discovery `SELECT` raised — and the API sends it to the frontend as JSON
  `null`."
- `LEARNINGS.md:331`: "sending `found: null` for an audit saved before the
  column existed or a row whose discovery `SELECT` raised".
- `frontend/src/components/__tests__/CategoryPanelDiscovery.test.jsx:4-6`:
  "`None` for a fact that was never recorded (an audit saved before the column
  existed, or a row whose discovery SELECT raised)".
- commit `7c4ac7c` message: "None for a fact never recorded -- an audit saved
  before the column existed, a row whose discovery SELECT raised, a /scan-page
  audit that never writes sitemap_found, or scan_page's own robots fetch
  raising".

Measured (evidence rows 12–13): both wrappers are initialised `None` and are
assigned only after `fetchone()` succeeds, inside the `try`
(`sqlite_store.py:888-908`). A raised discovery `SELECT` therefore returns
`robots_txt: null` / `sitemap: null` — a **wrapper** null with no `found` key —
and `CategoryPanel`'s `data.summary?.sitemap &&` / `?.robots_txt &&` guards
suppress the card before the ternary is reached.

The section already knows this. `docs/functional-specification.md:5054-5057`:
"When the discovery `SELECT` raises, the store leaves the whole wrapper `None`
and the card is already suppressed by its `data.summary?.sitemap &&` guard, so
that path renders no claim and is unchanged." The defect paragraph and the
Limits paragraph cannot both be true as written.

What is true, and what the fix actually covers: a **field** null, produced by
(a) a row whose discovery columns are NULL — every row written before the
column existed, and every `/scan-page` row, since `create_job` omits the
columns and `/scan-page` never writes `sitemap_found`; and (b) `scan_page`
writing `robots_found = None` when its own robots fetch raises. Those are the
three producers the amended commit message added, and they are all correct.
The raised-`SELECT` member is the odd one out and should be deleted from all
four lists. It is not a behaviour problem — that path renders nothing, before
and after — but it is a false statement about what the store does, in the
section the cycle is certified against.

Classification: **wording/mechanism, not a product defect.** Nothing renders
wrongly and no reader is told something false about their site. It blocks
because it is a published claim that is false and because §4.51 contradicts
itself about it; gate 33 set the precedent by rejecting on sentences of exactly
this class.

### F2 — TODO adjacent item 11 is the same defect, open, and now false

`TODO.md:477` still carries:

> **The panel has the same None-blindness as the PDF had, pointing the other
> way.** … the panel still prints "No robots.txt found" and "No sitemap found"
> for that same job. … No frontend test covers either branch.

Both clauses are false at HEAD. The cycle edited this section — header 45 → 44,
a "Swept in since" note, the removal of item 44 — and left the duplicate that
gate 22 raised (N2) untouched. The note says "which was item 44"; the defect was
also item 11, and item 11 is inside the count the header now certifies. This is
the P6 class the repo defines for itself: a status claim about an artifact that
was true when written and is not true now.

Classification: **documentation defect, not a product defect.** Fix by closing
item 11 (or folding it into the swept-in note) and decrementing the header to
43; `test_todo_adjacent_count_is_real.py` will enforce the arithmetic.

### N1 — "No figure is published for this file"

`docs/functional-specification.md:5050` asserts no figure is published for
`CategoryPanelDiscovery.test.jsx`, in a paragraph that publishes "four arrival
shapes" and "both facts". Under the document's established sense of "figure" —
a published test count, which is what the count checker reads and what the
checker's own docstring scopes itself to — the sentence is true. Under a
literal reading it is false. The previous wording ("No test count is published
here") did not have this ambiguity; the correction widened it while deleting
the "Two further cases" figure that actually falsified it. Suggest "No test
count is published for this file". Classification: **wording, non-blocking.**

---

## 4. Answers to the four questions

**1. Are the three sentences true, and did the corrections introduce a new
false statement?** Yes to the first — F1's comparative claim is deleted and the
surviving sentence is true as scoped; F2's replacement is true at origin/main;
F3's replacement is true. No new false statement of the same kind was
introduced. One universal widened ("No figure" vs "No test count", N1), which
is wording.

**2. Is every other claim in §4.51, the test docstring, the LEARNINGS entry,
the PLAN-V4.0 row and the two commit messages true?** Not quite. Verified true:
the three-state store contract and its line citation (`898-906`); the two
pre-fix ternaries and the claim that they were the only ones on a tri-state
summary field; the four arrival shapes; that the null and key-absent cases fail
on the pre-fix component and that each asserts the negative is absent; that the
URL, count and 40-rule disclosure survive; that the PDF emits no line for
`null`; that §4.50's write-up quoted "No robots.txt found" as the contradicting
surface; the `/scan-page` and `scan_page` null producers; "adjacent 44" (the
removed bullet was the 44th of 45); the suite and lint figures in the fix
message (437/56, ESLint 0, 6942/3/2); the gate report's four-red/six-green
arithmetic. False: the raised-`SELECT` producer (F1 above, four places) and
TODO item 11 (F2). Pre-existing and carried as gate 33 left them: the dangling
`docs/pending/` pointers, "0 URLs in sitemap" on a true-with-no-count card, and
P5 used against `LEARNINGS.md:166`'s index row.

**3. Is the code still what gate 33 approved?** Yes. `git diff
9db370f..HEAD -- frontend/` is empty, and the amend `9db370f → 7c4ac7c` touched
only `LEARNINGS.md` and `docs/functional-specification.md`. `CategoryPanel.jsx`
and `CategoryPanelDiscovery.test.jsx` are the reviewed bytes.

**4. Anything that would make the dashboard disagree with the real state of a
crawled site?** No. Every reachable arrival renders the state the store
recorded: `true` → found with its detail, `false` → the measured negative,
`null` → "Not recorded for this audit", wrapper absent or null → no card. The
change removes a disagreement (it was the panel, not the PDF, that asserted a
negative for an unmeasured fact) and introduces none. The remaining display
quirk — a true sitemap with `url_count: 0` printing "0 URLs in sitemap" — is
pre-existing and unchanged.

---

## 5. Non-blocking observations

- **N2 — dangling pending pointers.** `CategoryPanel.jsx` and
  `CategoryPanelDiscovery.test.jsx` both cite
  `docs/pending/2026-12-03_panel-discovery-not-recorded.md`, which was folded
  and deleted. Gate 30 N4 settled this class as not worth a code change.
- **N3 — P5 sense.** The entry and the V4 row use P5 for "apply the rule across
  surfaces"; `LEARNINGS.md:166` defines P5 as an outbound call missing the SSRF
  guard/timeout/retry. The 4.50 entry already used it this way, so this cycle
  follows the existing usage rather than inventing it. Pre-existing.
- **N4 — gate 33's own file-count sentence.** Its evidence row 17 and its F1
  text say "21 other frontend test files (20 of them exist)"; counted by file
  the spec cites 21 including the new one (20 other, 19 of those exist). The
  corrected 4.51 sentence makes no comparative claim, and the amend message's
  "cites 21 (20 exist)" is right, so nothing downstream inherits the off-by-one.
  Worth correcting only if that report is ever quoted.

## 6. State

- Working tree clean before this gate; at the end it contains only this
  untracked file. Nothing staged, nothing committed.
- No `git stash`, `checkout`, `restore`, `reset`, `clean` or `worktree` was run
  at any point. Git was used read-only (`log`, `show`, `diff`, `grep`,
  `rev-parse`, `ls-tree`, `ls-files`).
- The probe wrote only `/Users/davemini/.hermes/cache/scratch/gate34_probe.py`
  and `gate34-select-raises.db`, both outside the repository.
