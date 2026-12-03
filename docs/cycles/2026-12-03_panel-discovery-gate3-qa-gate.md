# QA Gate 35 — panel discovery states, third gate (2026-12-03)

**Verdict: REJECTED — documentation only. The component, the test file and the
rendered behaviour are APPROVED and are unchanged since gate 33; no code change
and no new test is needed. Two published statements are still false or
incomplete, and one of them is the exact sentence gate 34 named and the fix did
not reach.**

Range: `13845b6..HEAD`, four commits — `7c4ac7c` (the fix), `aa26e11` (gate 33's
report), `36f892a` (gate 34's report), `cc1ba47` (the F1/F2/N1 corrections).
Working tree clean at start (`git status --porcelain` empty) and unchanged at
the end. No stash, checkout, restore, reset, clean or worktree was run; no
tracked file was touched. The only writes were this file and a throwaway SQLite
probe under `/Users/davemini/.hermes/cache/scratch/`.

---

## Paste-ready verdict for Claude Code

```
VERDICT: REJECTED — documentation only. Component, tests and rendering APPROVED
and unchanged since gate 33. No code change and no new test needed.

Range 13845b6..HEAD (7c4ac7c, aa26e11, 36f892a, cc1ba47). Backend 6942 passed /
3 skipped / 2 deselected; frontend 437 passed across 56 files; ESLint clean;
TODO header 43 = 43 items and both count checkers green. Rendering is
byte-identical to what gate 33 approved: gate 33 read 9db370f, the component
there hashes the same as at 7c4ac7c/aa26e11/36f892a, and 7c4ac7c..HEAD is
comment-only (0 non-comment lines).

Two false/incomplete statements remain, both documentation:

F1 (blocking). The raised-SELECT claim was in FIVE places. Gate 34 named four —
   the spec, LEARNINGS, the test header and "the 7c4ac7c message" — and missed
   the component docstring. The fix corrected the three documents it named plus
   the component docstring, and left the 7c4ac7c message untouched. That
   message still says the store's None covers "an audit saved before the column
   existed, a row whose discovery SELECT raised, a /scan-page audit ..., or
   scan_page's own robots fetch raising". A raised SELECT is not a producer of
   found: null (measured: it yields a null WRAPPER with no found key; the card
   is suppressed). cc1ba47's own message says "F1, in four places" and lists
   the component docstring in place of the commit message gate 34 did name.
   Fix: amend the unpushed message, or state in the branch record that the
   message is superseded — it is the sentence the gate exists to remove.

F2 (blocking). The corrected producer list dropped the member gate 34 told you
   to keep: "Three paths produce it: create_job omits the discovery columns..."
   A row written before the columns existed gets NULL from the migration
   (sqlite_store.py:197-199 adds robots_txt_found / sitemap_found as INTEGER
   with no default; measured (None, None)), and no create_job of today's shape
   produced it. Section 4.50 in the same document names exactly that case
   ("an audit crawled before the column existed, where found is None"). The
   sentence is a closed enumeration and is not closed over how a null arises.
   Suggest: "the columns were never written — today's create_job omits them,
   and rows written before they existed have no value."

N1 (wording). "sitemap_found stays NULL on every single-page audit" is false as
   a universal. Home's singlePageMode sends settings.single_page=true to
   /start, which runs the engine; _preflight fetches the sitemap regardless of
   single_page and crawl.py:937 writes sitemap_found as a bool. Every
   /scan-page audit has it NULL — not every single-page audit. Appears in the
   spec, LEARNINGS, the test header, the component docstring and 36f892a /
   cc1ba47.

N2 (wording). "crawl.py:2580" is line 2581 in every tree from 7c4ac7c to HEAD
   (the 2580 line is the logger.warning above it). Four documents and two
   commit messages.

N3 (wording). §4.51:5013 "It is the P33 defect ... one level in" contradicts the
   LEARNINGS entry ("this was not P33's truth-test-on-the-container") and the
   P33 index row (a truth test on a container). One of the two is wrong.

N4 (carried, not new): the dangling docs/pending/ pointers in both docstrings,
   the true-with-url_count-0 sitemap card printing "0 URLs in sitemap", and P5
   used in a sense its index row does not give — all as gates 33/34 left them.

TODO.md is now consistent: header 43, 43 items in the section, no third copy,
and the "Swept in since" note names item 11 / gate 22 N2 and item 44 / gate 30
N3. F2 as gate 34 stated it is discharged.

Nothing introduced makes the dashboard disagree with a crawled site; the change
removes one such disagreement. Do not take up the next item until F1 and F2 are
corrected and this batch is re-gated. Do not implement any pending spec until
it is approved.
```

---

## 1. Evidence

Every row was produced by a command run in this gate.

| # | Check | Command | Result |
|---|---|---|---|
| 1 | Working tree clean | `git status --porcelain` | empty |
| 2 | Cycle range | `git log --oneline origin/main..HEAD` | 4 commits: `cc1ba47`, `36f892a`, `aa26e11`, `7c4ac7c` |
| 3 | Cycle files | `git diff --name-status 13845b6..HEAD` | 8 files: LEARNINGS, PLAN-V4.0, TODO, 2 gate reports, functional-specification, CategoryPanel.jsx, CategoryPanelDiscovery.test.jsx |
| 4 | Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | `6942 passed, 3 skipped, 2 deselected, 22 warnings in 240.97s` |
| 5 | Frontend suite | `cd frontend && npx vitest run` | `Test Files 56 passed (56)` · `Tests 437 passed (437)` |
| 6 | Lint changed files | `npx eslint src/components/CategoryPanel.jsx src/components/__tests__/CategoryPanelDiscovery.test.jsx` | exit 0, no output |
| 7 | Rendering vs gate 33 | `git show <c>:frontend/src/components/CategoryPanel.jsx \| shasum -a 256` | `67ca6101…` at `7c4ac7c`, `aa26e11`, `36f892a`, `9db370f`; `b63c05e9…` at HEAD |
| 8 | Source edit since gate 34 | `git diff 7c4ac7c..HEAD -- frontend/src/components/CategoryPanel.jsx \| grep -E '^[+-]' \| grep -vE '^(\+\+\+\|---)' \| grep -vE '^[+-]\s*(\*\|/\*\*\|\*/\|//)' \| wc -l` | `0`; the brief's `9db370f..HEAD` is also comment-only |
| 9 | Producer — create_job | probe 1: `create_job` then `get_summary` | `robots_txt={'found': None, 'rules': []}` · `sitemap={'found': None, 'url': None, 'url_count': 0}` |
| 10 | Producer — /scan-page shape | probe 2: `update_job(robots_txt_found=False, robots_txt_rules=[])` then summary | `robots_txt={'found': False, …}` · `sitemap={'found': None, …}` |
| 11 | Producer — robots raise | probe 3: `update_job(robots_txt_found=None, …)` | `robots_txt={'found': None, …}` · `sitemap={'found': None, …}` |
| 12 | Measured values survive | probe 4/5: `robots_txt_found`/`sitemap_found` = 0 and 1 | `False` / `True` in the summary, detail intact (`url`, `url_count` 12) |
| 13 | Raised discovery SELECT | probe 6: rename both columns, then summary | `robots_txt=None`, `sitemap=None`, `'found' in wrapper? False` — wrapper null, card suppressed |
| 14 | Pre-column row | probe 7: `CREATE TABLE` → `INSERT` → `ALTER TABLE ADD COLUMN … INTEGER` | `(None, None)` |
| 15 | Line citation | `grep -n "robots_found = None" api/routers/crawl.py` and `git show 7c4ac7c:…` | `2581` in both; `2580` is `logger.warning(...)` |
| 16 | Second single-page path | `Home.jsx:172`, `Home.jsx:189`, `crawl.py:1365`, `crawl.py:865`, `engine.py:601`, `crawl.py:937` | `settings.single_page=true` → `/start` → `CrawlSettings(**…)` → `run_crawl` → `_preflight` fetches sitemap unconditionally → `update_job(sitemap_found=result.sitemap_found)` |
| 17 | TODO arithmetic | parsed `## Adjacent` section | header `(43)`, 43 checkbox items, 0 checked |
| 18 | TODO checkers | `pytest tests/test_todo_adjacent_count_is_real.py tests/test_spec_test_counts_are_real.py` | `33 passed` |
| 19 | TODO duplicate scan | grep for `robots.txt found`, `None-blind`, `not recorded for this audit`, `panel and the pdf disagree` | one hit — the "Swept in since" note (starts line 363), no item copy |
| 20 | Pre-fix test gap | `git grep "No sitemap found\|No robots.txt found\|Sitemap found" 13845b6 -- frontend/src` | only `CategoryPanel.jsx`; the 5 test files that render `CategoryPanel` mention neither `sitemap` nor `crawlability` |
| 21 | Count-checker scope | `grep -n "_CLAIM" -A2 tests/test_spec_test_counts_are_real.py` | pattern requires `` `tests/<name>.py` `` — no frontend path is read |
| 22 | Excel discovery lines | `grep -n "robots\|sitemap" api/services/excel_generator.py` | only `sitemap_coverage_note` (D4); no discovery found/not-found line |
| 23 | Pre-fix ternaries | `git show 13845b6:…/CategoryPanel.jsx \| grep -nE "\?"` | exactly two on `…found`, lines 339 and 366; no other tri-state summary ternary |
| 24 | Static scan added lines | `git diff 13845b6..HEAD -- '*.jsx' '*.js' '*.md' \| grep '^+' \| grep -iE "api[_-]?key\|secret\|password\|token\|eval\(\|exec\(\|child_process\|os\.system\|shell=True\|pickle\|dangerouslySetInnerHTML"` | two hits, both gate-report markdown quoting the scan pattern; no code |
| 25 | Gate 34's F1 demand | `sed -n '49,60p;158,205p' docs/cycles/2026-12-03_panel-discovery-gate2-qa-gate.md` | names the `7c4ac7c` message as one of the places; "keep the three real producers (pre-column NULL, …)" |
| 26 | `7c4ac7c` message today | `git log -1 --format=%B 7c4ac7c` | still contains "a row whose discovery SELECT raised" as a producer |
| 27 | §4.50 names the pre-column case | `sed -n '4758,4762p' docs/functional-specification.md` | "an audit crawled before the column existed, where `found` is `None`" |
| 28 | Migration has no default | `grep -n '("robots_txt_found", "INTEGER")\|("sitemap_found", "INTEGER")' api/services/sqlite_store.py` | lines 197, 199 |
| 29 | P33 definition | `sed -n '185p;332p' LEARNINGS.md`; `sed -n '5013p' docs/functional-specification.md` | index: "truth test on a container"; entry: "this was not P33"; spec: "It is the P33 defect" |

Row 7 nuance, checked separately: the brief's comparison base `9db370f` is a
dangling pre-amend commit, not an ancestor (`git merge-base --is-ancestor
9db370f HEAD` → exit 1; `git log --graph origin/main..HEAD` contains
`7c4ac7c`, not `9db370f`). Gate 33's report names `13845b6..9db370f` as its
range, so `9db370f` is the tree gate 33 actually read; the component there is
byte-identical to `7c4ac7c` (row 7), so "unchanged since gate 33" holds through
the amended commit in history. The ancestor comparison `7c4ac7c..HEAD` is also
comment-only (row 8).

## 2. What is false now

### F1 (blocking) — the raised-SELECT producer survives in the commit message

The claim was in five places. Gate 34's F1 named four of them, and one was the
commit message; it did not notice the component docstring. Its own text:

> Fix: drop the raised-SELECT member from the producer list in
> `docs/functional-specification.md:4998-5000`, `LEARNINGS.md:331`, the
> `CategoryPanelDiscovery.test.jsx` header (lines 4-6) **and the `7c4ac7c`
> message**; keep the three real producers (pre-column NULL, /scan-page never
> writing `sitemap_found`, scan_page's robots fetch raising).

The three documents in that list are corrected. The message is not. `git log -1
--format=%B 7c4ac7c` still reads:

> `None` for a fact never recorded -- an audit saved before the column existed,
> **a row whose discovery SELECT raised**, a /scan-page audit that never writes
> sitemap_found, or scan_page's own robots fetch raising

Measured in this gate (row 13): when the discovery `SELECT` raises,
`get_summary` returns `robots_txt=None` / `sitemap=None` — a null **wrapper**
with no `found` key, so the card never renders. The sentence is false about
what the store does, in the commit the gate is certifying. It is also where the
one true member the four corrected places dropped ("an audit saved before the
column existed") still survives — the batch now says the true thing in the
wrong place and the false thing in the place gate 34 named.

`cc1ba47` says "F1, in four places — section 4.51, the LEARNINGS entry, the
test file header and the component's own docstring". The component docstring did
contain the claim (it is in the `9db370f..HEAD` diff), but gate 34 did not name
it; the commit message it did name was left. The fix therefore reports a
discharge it did not perform.

Classification: **documentation defect, not a product defect.** It blocks
because it is a published claim that is false, in the sentence the previous gate
was written to remove, and the commit is unpushed so amending it is available.

### F2 (blocking) — the three-producer list is not closed

All four corrected places now say "Three paths produce it: `create_job` omits
the discovery columns, so they are `NULL` until a crawl writes them; …". That is
true of the three paths it names. It is not a complete account of how `found`
becomes `null`:

- `sqlite_store.py:197-199` adds `robots_txt_found` and `sitemap_found` as
  `INTEGER` **with no default**. A row written before those columns existed
  keeps `NULL` — measured (row 14): `(None, None)`.
- That row was not inserted by a `create_job` that omitted the columns; the
  columns did not exist when it was written. The mechanism is the migration.
- Section 4.50, earlier in this document, cites exactly this case: "an audit
  crawled before the column existed, where `found` is `None`".

So §4.51 says in §4.50 that pre-column audits have a null fact, and in §4.51
that three paths produce a null fact, none of which is that one. Gate 34's
remedy named "pre-column NULL" as the first member; the fix substituted a
narrower mechanism. Suggest the wording above ("the columns were never written —
today's `create_job` omits them, and rows written before they existed have no
value"), which covers both without adding a fourth item.

Classification: **documentation defect.** It blocks because it is a closed
enumeration ("three paths") in the section the cycle is certified against, and
because the omitted member is one the gate asked to keep and the neighbouring
section names.

## 3. Wording (non-blocking)

**N1 — "every single-page audit".** There are two single-page entry points.
`Home.jsx:172` sets `settings.single_page = true` and line 189 posts to
`/start`; `_launch_crawl` parses it into `CrawlSettings` (`crawl.py:1365`), the
job runs the engine (`crawl.py:865`), `_preflight` fetches the sitemap
regardless of `single_page` (`engine.py:601`), and `crawl.py:937` writes
`sitemap_found` as a bool. Only `/scan-page` (and a rescan routed to it) leaves
`sitemap_found` NULL. The sentence appears in §4.51:5001, `LEARNINGS.md:331`,
`CategoryPanel.jsx:23`, the test header line 8, and `36f892a` / `cc1ba47`.
"Every `/scan-page` audit" is what is true.

**N2 — line citation.** `robots_found = None` is line **2581** at `7c4ac7c`
and at HEAD; line 2580 is the `logger.warning` above it. Four documents and
the `36f892a` / `cc1ba47` messages say 2580. A reader lands inside the same
`except` block, so it misleads no one about the mechanism, but it is a published
pointer that does not point at the statement.

**N3 — P33.** §4.51:5013 says "It is the P33 defect of section 4.50 one level
in". The P33 index row is "a truth test on a container instead of the field it
holds", and the LEARNINGS entry for this same fix says "this was not P33's
truth-test-on-the-container"; `7c4ac7c` says "This is not P33 again". The
section's next clause concedes the field was read correctly. One of the two
classifications is wrong; the entry and the index agree with each other.

**N4 — carried, not new.** The dangling `docs/pending/2026-12-03_panel-discovery-
not-recorded.md` pointers in both docstrings (the file was folded in and
deleted; `ls docs/pending/ | grep panel-discovery` → no match), the
true-with-`url_count: 0` sitemap card printing "0 URLs in sitemap", and P5 used
in a sense its index row does not give. Gates 33 and 34 left these; nothing in
this batch changes them.

## 4. Answers to the five questions

**1. Are F1's four corrections true, and is the producer list complete?**

Three of the four statements are true as written: `create_job` does omit the
columns (row 9: both wrappers carry `found: None`); `/scan-page` does write only
the robots pair (row 10: robots `False`, sitemap `None`); and `crawl.py` does
null `robots_found` when the robots fetch raises (row 11). The fourth claim all
four places now make — "a raised SELECT is not a producer, it leaves the wrapper
`None`" — is also true (row 13).

The list is not complete. There is a fourth way `found` is null: a pre-column
row, whose columns the migration added with no default (rows 14, 28), named by
§4.50 (row 27) and by gate 34 as a member to keep. And the
"every single-page audit" clause is overbroad (N1). §4.51 no longer contradicts
itself about the `SELECT` — the lead paragraph and the Limits paragraph now
agree — but it contradicts §4.50 about the pre-column case and LEARNINGS about
P33.

**2. Is TODO.md internally consistent?**

Yes. Header 43 and 43 items (row 17), the count checker green (row 18), one
occurrence of the defect — the "Swept in since" note naming item 11 / gate 22 N2
and item 44 / gate 30 N3 (row 19) — and no stale claim that the panel has no
null branch or no frontend test. Gate 34's F2 is discharged.

**3. Are the remaining claims true?**

- §4.51: the three-state table matches the component arm for arm (truthy →
  green ✓ + detail; exactly `false` → ✗/! + negative; everything else → grey –
  + "Not recorded for this audit"). "covers both facts across four arrival
  shapes" matches the ten tests. "The `null` and key-absent cases fail on the
  pre-fix component" is true: the pre-fix source prints the negative for `null`
  (row 23) and each of those tests asserts the negative absent. "No test count
  is published … the checker reads only backend `tests/*.py` claims" is true
  (row 21). The Excel claim is true (row 22). The two-ternary scan claim is
  true at `13845b6` (row 23). The Limits paragraph about the raised `SELECT` is
  true.
- Test docstring and component docstring: true except F2 (the three-producer
  sentence) and N1/N2.
- LEARNINGS: true except F2/N1/N2; "at `origin/main` no frontend test contained
  either card's strings or rendered `CategoryPanel` with the `sitemap` or
  `crawlability` key" is true (row 20).
- PLAN-V4.0 row: true — it makes no producer enumeration; §4.50 does quote the
  panel's wording as the contradicting surface, as the row says.
- Commit messages: `aa26e11` true; `36f892a` carries N1 and N2; `cc1ba47`
  carries F1's miscount, F2's substitution, N1 and N2; `7c4ac7c` carries F1's
  false producer, N1 and N2, plus one true member ("an audit saved before the
  column existed") the four corrected places dropped. The counts the three messages do
  publish are exact: 6942 / 3 skipped / 2 deselected, 437 across 56 files,
  ESLint 0 (`aa26e11` publishes none).

**4. Is the rendering unchanged from what gate 33 approved?**

Yes. The component bytes are identical at `7c4ac7c`, `aa26e11` and `36f892a`
(row 7), and the only source edit after that is the docstring (row 8, 0
non-comment changed lines). The new tests and the whole suite pass (rows 4, 5).

**5. Anything that would make the dashboard disagree with a crawled site?**

Nothing introduced. The change removes one disagreement (`null` no longer reads
as "No sitemap found"). Two pre-existing disagreements remain, outside this
batch and unmentioned in its claims:

- On a full crawl, `fetch_robots` returns `raw_text=None` for a transport
  error, a non-200 and an SSRF block alike, and `_preflight` maps that to
  `robots_found=False`; the panel then prints "No robots.txt found" for a file
  that may exist but was not reachable. The `/scan-page` path now separates
  those cases (it writes `None`); the engine path does not.
- The `true`-with-`url_count: 0` sitemap card still prints "0 URLs in sitemap"
  (carried as N4).

Neither is caused or worsened by this cycle, and neither is claimed otherwise.

## 5. State

- Component / tests / rendered behaviour: **approved**, unchanged since gate 33.
- Gate 34's F2 and N1: **discharged** (TODO consistent; "no test count is
  published" is the wording now used).
- Gate 34's F1: **partially discharged** — four places corrected, the fifth
  (the `7c4ac7c` message) not, and the corrected first member is narrower than
  the one the gate asked to keep.
- Workflow: spec folded into §4.51, pending file deleted, TODO / LEARNINGS /
  PLAN-V4.0 updated, no threshold or issue-code change needed (none introduced),
  four commits unpushed on `main` awaiting this gate.
- Next: correct F1 and F2, then re-gate. Do not take up the next item and do not
  implement a pending spec before it is approved.
