# QA gate 7 — §4.54 measured figures have one home (`9635d4e` only)

**Verdict: REJECTED (seventh pass).** Gate covers `9635d4e` and its claims only,
with earlier commits re-read where a claim in it depends on them.
`origin/main..HEAD` is **nine** commits (`2d1f6ed`, `cbac235`, `8c01042`,
`88e632d`, `ec76a43`, `445e3bd`, `483e834`, `0516bf8`, `9635d4e`).

Suite at HEAD: **7011 passed, 3 skipped, 2 deselected in 257.43 s** — the figure
the commit message states. Guard file **33 passed / 33 collected**, green on a
`.git`-keeping copy. `_bounded_left` closes gate 6's three probes and the
`_RejectDuplicateKeys` loader closes gate 6's B4. Four findings remain, all in
what `9635d4e` wrote: three sentences and one character in the boundary rule.

## Paste-ready block for Claude Code

```
VERDICT: REJECTED (seventh pass). Gate covers 9635d4e only.
Range origin/main..HEAD = 9 commits (2d1f6ed..9635d4e).
Suite: 7011 passed, 3 skipped, 2 deselected (257.43 s). Guard 33/33; control green.
B1 verified: 10 s -> 110 s (thresholds and §4.37), 3.5 ms -> 13.5 ms, eight ->
twenty-eight all redden. B4 verified: a duplicate key inside one figure body reddens
test_no_key_is_declared_twice; both declarations parse identically to safe_load.
Do not push origin/main..HEAD until F1, F2 and F4 are fixed; F3 is one list entry.

F1 (prose, 9635d4e) spec 5414-5415 and 5559-5560: "whitespace and the comment syntax the
   marker is written in may stand between them, nothing else". _SEPARATORS (test:108) also
   admits markup, and five live markers (test_image_head_pass_keeps_its_partials.py:135,
   352, 354, 356, 365) are reached from their value through nothing but whitespace and
   `[`, inside a docstring -- no comment syntax at all. The same commit's docstring:424
   says "comment or markup syntax". Gate 6's B3 asked for "markup"; the docstring got it,
   the spec got "comment syntax" and a "nothing else" that is false of the repo's own copies.

F2 (prose, 9635d4e) §4.54:5489-5491: "so no tally of them is published here", immediately
   followed by a per-round tally -- "Three rows ... before gate 3, four more before gate 4,
   two more before gate 5 and three more before gate 6". The table's own Prompted-by column
   (28 rows: me 8, gate 1 4, gate 2 3, gate 3 4, gate 4 3, gate 5 3, gate 6 3) gives
   gate 3 = 4, gate 4 = 3, gate 5 = 3, gate 6 = 3. Three of the four numbers do not match,
   and this commit's rewrite deleted the explanations that said what each number counted.

F3 (prose, 9635d4e) §4.54:5500-5504 enumerates the holes in the mechanism and omits gate 6's
   B4 -- the duplicate-key guard that could not see a same-file duplicate. The commit message
   calls B4 one of "two defects in the code it added", so its own classification belongs in
   that list. Six entries there, seven code findings in the six reports.

F4 (code, 9635d4e) _bounded_left treats only ASCII "-" as word-internal. _SEPARATORS carries
   en/em dash, and whitespace does the same job: "twenty–eight" (en dash) beside a marker for
   `eight` is GREEN -- 33 passed on the copy; so are "twenty—eight" and "twenty - eight".
   That falsifies spec 5421-5424 ("a rephrasing cannot hide a copy") and docstring:415-416
   ("a rephrased value ... redden here"), and it is the defect gate 6's B1 named, closed for
   one character of the class. Fix: a dash is word-internal when the character before it is
   a letter (keeps "10–30 s", which has a digit before the dash, green).
```

---

## Evidence

| # | Command / probe | Result |
|---|---|---|
| 1 | `git log --oneline origin/main..HEAD \| wc -l` | 9; `9635d4e` last |
| 2 | `git show --stat 9635d4e` | 5 files, +508/−57: `LEARNINGS.md`, the gate-6 report, `docs/functional-specification.md`, `4.54-...yml`, the guard |
| 3 | `./venv/bin/python -m pytest tests/ -p no:cacheprovider -q` | **7011 passed, 3 skipped, 2 deselected, 22 warnings in 257.43 s** |
| 4 | `pytest tests/test_measured_figures_have_one_home.py --collect-only -q` | **33 tests collected** — matches spec:5571 |
| 5 | guard file on a `git ls-files \| tar` copy with `git init && git add -A` | **33 passed in 2.03 s** (control green) |
| 6 | §4.54 line count, heading → line before `## 5. Fix capabilities` | **239** at HEAD; **241** at `0516bf8` (`git show 0516bf8:…`) — commit message correct |
| 7 | mutation table data rows | **28** at HEAD, **25** at `0516bf8` — "three more mutation rows" correct |
| 8 | Prompted-by column, counted by script | me 8, gate 1 4, gate 2 3, gate 3 4, gate 4 3, gate 5 3, gate 6 3 |
| 9 | `yaml.safe_load` vs `_RejectDuplicateKeys` on both declarations | identical structures (`==` and same type) |
| 10 | loader probes (top, nested, sibling-in-nested, seq item, deep) | all rejected as duplicate |
| 11 | loader probe, YAML merge key `<<: *b` | `ConstructorError: could not determine a constructor for the tag 'tag:yaml.org,2002:merge'` — differs from `safe_load` |
| 12 | copy mutations M1–M4 (see below) | each **1 failed**: `test_a_marker_sits_beside_the_value_it_names` |
| 13 | copy mutation M6: second `value:` inside one figure body | **1 failed**: `test_no_key_is_declared_twice` |
| 14 | control C1: `10 s` → `12 s` | **1 failed** |
| 15 | `git diff --stat origin/main..HEAD -- api/ frontend/` | empty |
| 16 | added-line static scan (secret, `os.system`, `shell=True`, `eval/exec`, `pickle`, SQL f-string) | one hit, the gate-5 report's own sentence describing the scan — benign |
| 17 | `grep -rn "13 of this file"` outside `docs/cycles/` | no hits — the retired count is gone |
| 18 | declared figures / copy regions live | 4.53: 11 / 6; 4.54: **5** / 2 — matches `_REGISTERED` |
| 19 | markers per declared region | 29 total (12 test file, 5 LEARNINGS, 10 PLAN-V4, 1 thresholds, 1 spec) |
| 20 | `git status --porcelain` | clean at HEAD |

Copy mutations, run in `/Users/davemini/.hermes/cache/scratch/g7copy`
(`git ls-files | tar` → `git init && git add -A`; original tree untouched):

| ID | Mutation | Result |
|---|---|---|
| M1 | `docs/thresholds.md` row `10 s` → `110 s` | 1 failed |
| M2 | §4.37 copy `10 s` → `110 s` | 1 failed |
| M3 | test file `3.5 ms` → `13.5 ms` | 1 failed |
| M4 | LEARNINGS `eight` → `twenty-eight` | 1 failed |
| M5 | LEARNINGS `eight` → `twenty–eight` (en dash) | **33 passed — evades** |
| M6 | duplicate `value:` inside `one-home/raw-occurrences` | 1 failed |
| C1 | `10 s` → `12 s` | 1 failed |

---

## 1. `_bounded_left` — what it closes, what it does not

Closes, verified by mutation: digit prefix (`110 s`, `13.5 ms`) and ASCII-hyphen
compound (`twenty-eight`). Alnum check is Unicode-aware (`'٥'.isalnum()` is True),
so a non-ASCII digit prefix would be rejected too — though a copy writing
`١٠ s` does not contain the declared ASCII `10 s` and reddens on `endswith`
anyway. Spelling at the start of a region (`prefix == ""`) passes, correctly.

Still green, all from the copy:

| Copy text | Declared | Result |
|---|---|---|
| `twenty–eight` (U+2013) | `eight` | **passes** |
| `twenty—eight` (U+2014) | `eight` | **passes** |
| `twenty - eight` | `eight` | **passes** |
| `1.10 s` | `10 s` | passes |
| `1,10 s` | `10 s` | passes |
| `−10 s` (U+2212) | `10 s` | passes |

The last four are the weaker cases: `.` and `,` are not in `_SEPARATORS`, so a
number written with a decimal comma or a dotted prefix can end in the declared
spelling with a bounded-looking left edge; and `−10 s` is a signed figure.
Realistic in this repo? Weakly — the prose here uses ASCII hyphens and no copy
writes `1.10 s`. The dash rows are stronger, because `_bounded_left`'s own
docstring says a hyphen "counts as part of the word for a spelling that starts
with a letter, which is how the compound number words are written": an en dash
between two number words is the same construction, and the code does not see it.
`_SEPARATORS` already holds both dashes, so the fix is one condition — reject
when the last character is a dash and the character before it is a letter. That
leaves `10–30 s` (digit before the dash) green, which is the case the current
hyphen rule is protecting.

## 2. `_RejectDuplicateKeys` — coverage and fidelity

- Rejects at every level tested: top-level, inside `figures:`, a duplicate
  `figures:` key itself, a mapping inside a sequence item, and a mapping three
  levels down.
- Parses both current declarations **identically** to `yaml.safe_load` (`==`
  and the same container types), so it cannot silently disagree with the loader
  the rest of the file uses.
- `add_constructor` copies `yaml_constructors` into the subclass, so
  `SafeLoader` itself is untouched — checked by the equality probe above running
  through `_declarations()`, which still uses `safe_load`.
- One difference from `safe_load`: a declaration using a YAML merge key
  (`<<: *anchor`) now raises `ConstructorError` from the check's own key loop,
  because the duplicate scan runs before `flatten_mapping` handles `<<`. No
  declaration uses a merge today. Effect if one ever does: a test *error* naming
  a merge tag, not a silent pass — acceptable, but the error will look like a
  YAML problem rather than a duplicate problem.
- The loop only catches `_DuplicateKey`; any other YAML error surfaces as a test
  error. Fine.

## 3. B5 — retirement

- `13 of this file's tests` is gone from every governed file (evidence 17); the
  phrase and the number appear only in the exempt `docs/cycles/` reports.
- The table row survives without a number: "every check that resolves that
  region, the anchor assertion first" (spec:5464).
- The declaration's note is accurate about what happened: the value was a
  mutation red count, gate 5's B1 found §4.54 publishing it under a sentence
  disclaiming it, and the mutation keeps its row. One imprecision: it calls it
  "the class this item says not to publish", while §4.53 still declares and
  publishes three mutation red counts (`dependent-tests` 8, `reddened-at-120ms`
  7, `reddened-at-2500ms` 7) and §4.54:5551 itself says "mutation red counts are
  declared, not re-measured". What is not published is §4.54's *undisclosed*
  count, not the class. Non-blocking, but the note could say that.
- Counts hold live: 5 figures (evidence 18), 33 tests (evidence 4), and
  `_REGISTERED` matches both.

## 4. B6 against the six reports

The account is now right in its main claims:

- **Two kinds.** Code holes closed by changing the code; false sentences. That
  covers gates 1–6 once withdrawn findings are set aside (gate 1's B5 "no
  micro-spec", dropped by gate 2). Gate 2's B1/B4, gate 3's B1/B2, gate 4's
  B1/B2/B3, gate 5's B1/B2, gate 6's B2/B3/B5/B6 are all sentences or figures.
- **"Nothing the crawler ships was involved in any of them"** — true. No finding
  in any of the six reports is about `api/` or `frontend/`; gate 5's mutation H
  edited `api/crawler/engine.py`'s env default as a *probe* of the declaration
  chain, and the finding it served (B4) was about the check, not the crawler.
- **"Most rows carry a gate"** — true: 20 of 28 rows name a gate.
- **The code-hole list is short by one.** Six entries: literal scan, registry of
  floors, case-sensitive scan, never read a value, window, no left boundary.
  Gate 6's B4 — the duplicate-key test that could only see two files, not two
  blocks in one — is a seventh, closed by changing code (the loader), and
  `9635d4e`'s own message files it under "two defects in the code it added". A
  colon-introduced list reads as the enumeration, so this is F3.
- The sentence that "each was closed with the mutation that found it" is gone
  and the replacement ("a finding and the mutation answering it sometimes landed
  a round apart, which is why the column says prompted") matches the column.

## 5. Prose `9635d4e` writes that the code does not do

**F1 — the separator sentence.** spec:5414-5415: "whitespace and the comment
syntax the marker is written in may stand between them, nothing else."
`_SEPARATORS` is `space tab newline ` * _ | ( ) [ ] { } < > ! # : - – —`, which
is comment *and markup* syntax; and five live markers —
`tests/test_image_head_pass_keeps_its_partials.py:135, 352, 354, 356, 365` — sit
in docstrings, reached from their value through whitespace and `[` only. There is
no comment syntax between number and marker in any of them. The same commit
wrote the docstring correctly ("comment or markup syntax", test:423-425), so the
two documents disagree inside the commit that was supposed to settle B3, and
gate 6's B3 wording asked for "markup". spec:5559-5560 repeats the narrower
claim ("once whitespace and the comment syntax around it are stripped").

**F2 — the tally.** spec:5489-5491 says "no tally of them is published here",
then publishes one: three before gate 3, four before gate 4, two before gate 5,
three before gate 6. The table's Prompted-by column gives 4, 3, 3, 3 for those
rounds. The old version at `0516bf8` at least said what each number counted
("the two live copies … and the check's own file", "the check read only whether
a marker was present", "'beside' was a window"); this commit deleted the
explanations and kept the numbers, so a reader now has three bare counts that
disagree with the table beneath them and no way to tell which quantity they
measure. 3+4+2+3 = 12 rows; the table marks 13 rows to gates 3–6.

**F3 — the code-hole list**, above.

**F4 — the universal rephrasing claim.** spec:5421-5424 "a rephrasing cannot
hide a copy … a rewritten value reddens rather than disappearing" and
docstring:415-416 "A changed value, a rephrased value and a deleted value all
remove that spelling from that position and redden here". M5 shows a drifted
value beside an intact marker passing. `9635d4e` decided B2 "needed no edit"
because the gate said the claim becomes true once B1 has its boundary; it is true
for the ASCII hyphen and for digits, not for the class.

---

## Non-blocking observations

- **"ten times" for an eleven-times probe.** spec:5503 and docstring:88-90 say a
  copy "ten times its declared size" reads as correct; the probe was
  `10 s → 110 s`. The same docstring's own examples (`5 s` in `15 s`,
  `three` in `twenty-three`) are 3× and ~7.7×, and it labels them invented.
- **The commit message says "29 mutations"; the table has 28 rows** (25 at
  `0516bf8` + 3, correct). 29 is the marker count. Commit messages are exempt as
  snapshots by §4.54's own rule, but this one is still unpushed and amendable.
- **`LEARNINGS.md`'s "so red counts are no longer published at all"** is
  falsified by §4.53's three declared red counts, in the same bullet's own file.
  The clause predates this commit; the bullet was rewritten by it.
- **`_RejectDuplicateKeys` and merge keys**, above — a capability difference
  from `safe_load` with no live use.
- **`test_no_key_is_declared_twice`'s docstring** still describes only the
  cross-file case ("Keys are namespaced by item … so a collision is unlikely");
  the same-file half is explained in a comment inside the body, not the
  docstring. Cosmetic.

## What this gate did verify

- B1's three probes redden (M1–M4), control red (C1), and the fix does not
  weaken the previous check: `12 s` still reddens.
- B4's mutation reddens, the loader refuses duplicates at every nesting level,
  and it parses both declarations identically.
- The retirement holds; the counts (5 figures, 33 tests, 239 lines) are live.
- B6's two-kinds account and its "nothing the crawler ships" claim are true;
  its enumeration of code holes is incomplete.
- No `api/` or `frontend/` change, static scan clean, tree clean.

## State

Working tree clean at `9635d4e`; nine commits unpushed. No `docs/pending/` file
was added or deleted in the range, and no new pending spec is waiting on this
verdict.

**Would I block the push?** Yes — all four findings are in `9635d4e`, they are
three sentences and one condition, and none needs a measurement. The code in
`_bounded_left` and `_RejectDuplicateKeys` is sound for everything the reports
probed; what remains is the item's own subject, a document stating something its
artefact does not do. The cheapest correct batch is: extend the dash rule (F4),
replace "comment syntax … nothing else" with "comment or markup syntax" in both
spec sentences (F1), cut the four counts from 5489-5491 or make them match the
table (F2), and add the duplicate-key row to the code-hole list (F3). Then
re-gate this commit.
