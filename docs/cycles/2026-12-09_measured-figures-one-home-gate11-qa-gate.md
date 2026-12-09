# QA gate 11 — §4.54 measured figures have one home (`53726cf` only)

**Verdict: REJECTED (eleventh pass).** The gate covers the last commit of the
thirteen in `origin/main..HEAD` — `53726cf` — reading earlier commits wherever a
claim in it depends on them. Working tree untouched; every mutant was built in a
copy at `/Users/davemini/.hermes/cache/scratch/gate11-copy` made with
`git ls-files -z | xargs -0 tar` then `git init -q . && git add -A`.

The code half is real. Reverting `_strip_separators` to a three-dash list now
reddens the guard (1 failed, the U+2011 case), and narrowing `_is_dash` to ASCII
reddens two cases. That is B1 delivered.

The prose half is not. Six claims written or edited by this commit are false, and
three of them are the same shape as the finding they were written to fix:

* the commit says the test file and the `_SEPARATORS` comment no longer state the
  separator set separately. Both still do, and the comment still omits dashes —
  the third definition B2 was meant to remove;
* the sentence that replaced "four times over" now reads "four repeatedly" — the
  count was deleted from the middle of its own clause, not from the sentence;
* LEARNINGS now says the §4.53 fix "was approved by its gate on the first pass".
  It was rejected on the first pass, over a code/test defect, by the gate this
  commit's own message cites as the counterexample. The same sentence stands in
  `PLAN-V4.0.md`;
* "A wall-clock timing was re-measured once" is false: §4.53 gate 1 measured
  22.84 s against the published 22.7 s and 3.02 s against 3.1 s, and gate 2
  measured 42.73 s;
* "the only place in this section that names a round" is falsified by the table
  three paragraphs above it, whose first column is gate numbers, and by "Until
  gate 4" at :5567;
* "No round count or ordinal is left in §4.54, LEARNINGS.md, the declarations or
  this test file" is false in all four files, and I list the instances.

## Paste-ready block for Claude Code

```
VERDICT: REJECTED (eleventh pass). Gate covers 53726cf only (last of 13 unpushed).
Range origin/main..HEAD = 13 commits (2d1f6ed..53726cf). Working tree untouched.
Suite 7024 passed / 3 skipped / 2 deselected in 261.68 s -- the message's figure.
Guard file 46 collected / 46 passed. Frontend 437 passed / 56 files. Added-line
static scan: clean. 46 is the published count and §4.54 says 46.

B1 (code half) CLOSED. Copy mutants: _strip_separators reverted to
    _SEPARATORS + "-<en><em>" -> 1 failed (the U+2011 case), exactly as claimed.
    _is_dash = ASCII hyphen only -> 2 failed (em dash, U+2011). Control 46 passed.
    BUT _is_dash's U+2212 arm can be deleted and the file stays 46/46 (M10), so
    the minus sign the docstring names is still unpinned.

B2 (prose half) NOT CLOSED. The commit says "the test file and the _SEPARATORS
    comment no longer state it separately". Both do, unchanged:
      test:151-157  "# What may stand between a value and the marker that keys it:
                    whitespace, and the comment and markup syntax ... Not digits,
                    not letters, not sentence punctuation"   -- no dash mentioned,
                    while _strip_separators strips any Pd dash and U+2212.
      test:488      "`_strip_separators` is exactly that set, dashes included."
                    -- _SEPARATORS also strips ` * _ | ( ) { } < > ! # :, none of
                    which is "the syntax the marker itself is written in".
    §4.54:5414-5418 now names _strip_separators, which is right, but its three
    categories are still narrower than the 18 characters the function strips.

BLOCKING (findings against 53726cf):
K1 (this commit) The B2 claim above is false, and the surviving comment states
    the opposite of the code: "Not ... sentence punctuation" excludes the very
    dash the spec now says may stand there.
K2 (this commit) §4.54:5525-5526 reads: "... inside the section forbidding exactly
    that, four / repeatedly." The "four times over" -> "repeatedly" edit removed
    "times over" and left "four". The sentence does not parse, and a count
    survives in the sentence about an undeclared count.
K3 (this commit, LEARNINGS:331, and PLAN-V4.0.md:167) "the §4.53 fix was approved
    by its gate on the first pass and then rejected on later passes, over prose
    each time." All three §4.53 gates REJECTED it; gate 1's verdict is
    "REJECTED -- ... the fix is scoped to the two tests that were observed failing
    and one published count is wrong", B1 "The file still races its own budget, in
    six tests". A defect in code, not prose. This commit's own message says the
    old claim was "false of the first of them" -- i.e. gate 1 DID find a code
    defect -- while the sentence it edits now calls that pass an approval.
    PLAN-V4.0.md:167 also still carries "rejected twice more, both times for the
    prose around it", a round count and the same false approval.
K4 (this commit) §4.54:5527 and LEARNINGS:334: "A wall-clock timing was re-measured
    once, by the gate that found a runtime figure here belonged to an earlier
    draft's budget". §4.53 gate 1 measured the file at 22.84 s against the
    published 22.7 s and 3.02 s against 3.1 s; gate 2 measured 42.73 s. At least
    two gates re-measured a timing. "Once" is a count that is false.
K5 (this commit) §4.54:5492-5493: "The right-hand column ... is the only place in
    this section that names a round". The findings table at :5385-5389 has a
    "Gate" column naming 2, 2, 3; :5567 says "Until gate 4"; :5344 "the second
    pass"; :5356 "the second time". False of its own section, three paragraphs up.
K6 (this commit's claim) "No round count or ordinal is left in §4.54,
    LEARNINGS.md, the declarations or this test file" -- false in all four:
      §4.54        Gate column in two tables; "Until gate 4" (:5567); "the second
                   pass" (:5344); "for the second time" (:5356)
      LEARNINGS    "gate 2 re-measured a mutation red count" (:334)
      declarations "which is the fourth instance of the same defect"
                   (4.53-image-head-budget.yml:7)
      test file    "the failure three gates on §4.53 found" (:567)
    The table labels are deliberate and may stay; the claim must be narrowed to
    "no tally of the rounds is published", which is what the paragraph says two
    sentences later. As written it is contradicted by the table it introduces.

NON-BLOCKING:
  - The new parametrized test pins the dash question, not "every form". Dropping
    "\t", "`", "*" or "_" from _SEPARATORS leaves the file 46/46 (four mutants);
    _is_dash without U+2212 is 46/46. §4.54:5582's "one per form a document may
    put between a value and its marker" is an overstatement, and the param list
    has " " twice, so "one case per form" is not literal either.
  - test:612 "stripping stops at the first alphanumeric" is not what the function
    does: it stops at the first character outside the set. _strip_separators
    ("4.2 fs.") returns "4.2 fs." -- the period stays. The first assertion in
    that test is tautological for any right-only stripper.
  - LEARNINGS:334 "red counts are no longer published at all": §4.53:5283 and
    :5313 still publish them ("reddened seven tests", "reddens seven of the
    eight"). The two values are declared in 4.53's yml, but neither canonical
    line carries a marker -- canonical regions are not scanned, which is gate 6
    N4's gap -- so "no longer published at all" is wrong twice over. Scope the
    sentence to §4.54.
  - §4.54:5382 and 4.53 yml:4-5 "Gate after gate rejected the §4.53 batch over
    its copies" is not true of gate 1, which rejected over code and a commit-
    message count.
  - Verified, not a finding: "three of its four numbers" (:5494) is TRUE against
    dc0d51b's deleted tally (3/4/2/3) and the column (4/3/3/3). Do not re-raise.
  - Gate 5's N7 is still open (thresholds.md written in a fix commit). Separately:
    gate 5 N4, gate 6 N4 and gate 8's interval false-green are still open; list
    below.

Do not push origin/main..HEAD with K1-K6 open. K2 is one word; K1, K3, K4, K5 are
one sentence each; K6 is a narrowing. Re-gate 53726cf plus the fixes.
```

---

## What was run (every row is output seen in this gate)

| # | Command / probe | Result |
|---|---|---|
| 1 | `git status --porcelain` before and after | empty; `HEAD` = `53726cf066915fbafbb1cef488b1b5f635b9340f` |
| 2 | `git log --oneline origin/main..HEAD` | 13 commits, `2d1f6ed` … `53726cf` |
| 3 | `git show --stat HEAD` | 5 files, +355/−30: LEARNINGS, gate-10 report, §4.54, 4.53 yml, guard |
| 4 | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **7024 passed, 3 skipped, 2 deselected, 22 warnings in 261.68s** |
| 5 | guard `--collect-only` | **46 tests collected** |
| 6 | guard file, control, in the copy | **46 passed in 2.12s** |
| 7 | `cd frontend && npx vitest run` | **56 files, 437 tests passed** |
| 8 | mutants M1–M12 on the copy (table below) | see below |
| 9 | `_strip_separators` probes | `"4.2 fs."` → `"4.2 fs."`; `"4.2 fs_"` → `"4.2 fs"`; `_SEPARATORS` = `" \t\n\`*_\|()[]{}<>!#:"` |
| 10 | `git log --oneline origin/main..HEAD -- docs/thresholds.md` | `ec76a43` only |
| 11 | verdicts of the three §4.53 gates | REJECTED / REJECTED / REJECTED |
| 12 | static scan of added lines (secret, `os.system`, `shell=True`, `eval/exec`, `pickle`, subprocess) | no hits; only the gate-10 report quoting the scan |

### Mutants (guard file only, copy with `.git` kept, control 46 passed)

| Id | Mutation | Result | Red |
|---|---|---|---|
| M1 | `_strip_separators` reverted to `_SEPARATORS + "-\u2013\u2014"` | 1 failed | `…[U+2011]` |
| M2 | `_is_dash` → `ch == "-"` | 2 failed | `…[—]`, `…[U+2011]` |
| M3 | `_SEPARATORS` loses `\t` | **46 passed** | — |
| M4 | `_SEPARATORS` loses `` ` `` | **46 passed** | — |
| M5 | `_SEPARATORS` loses `*` | **46 passed** | — |
| M6 | `_SEPARATORS` loses `_` | **46 passed** | — |
| M7 | `_strip_separators` is a no-op | 13 failed | incl. both new tests |
| M8 | `_strip_separators` removes interior separators | 14 failed | incl. `test_a_dash_inside_a_value_is_not_stripped_off_it` |
| M10 | `_is_dash` drops the U+2212 arm | **46 passed** | — |
| M11 | `_is_dash` = the old three-character list `-–—` | 1 failed | `…[U+2011]` |
| M12 | `_is_dash` = `Pd` plus U+2212, U+207B, U+2043 | 46 passed | — (control) |

---

## 1. The two new tests

**Not vacuous.** M1, M2, M7 and M8 all redden them, and M11 shows the category
claim is now pinned against the exact list the old bug used. The commit's
specific claim — "Reverted, the non-breaking hyphen case now fails" — is true:
M1 reddens `test_nothing_between_a_value_and_its_marker_is_read_as_part_of_the_value[U+2011]`
and 45 others pass.

**But they do not pin what the commit says they pin.** The message says the first
test is "parametrized over every form that may stand between a value and its
marker". It is eleven distinct forms, and four characters the function strips are
not among them: tab, backtick, asterisk, underscore. M3–M6 delete each from
`_SEPARATORS` and the file stays 46/46. Tab is not exotic — it is the first
non-space entry in `_SEPARATORS`, it is whitespace, and §4.54:5415 names
whitespace as permitted. So the set can be broken green in exactly the way the
test was written to prevent, one member at a time.

Also unpinned: `_is_dash`'s U+2212 arm (M10, 46/46). The docstring at :92-94 says
the minus sign "is named beside" `Pd` because a document is likeliest to paste it
in; delete `or ch == "\u2212"` and nothing notices. The parametrization tests the
en/em/non-breaking forms, not the named exception.

§4.54:5582 overstates the same way: "one per form a document may put between a
value and its marker". And the list has `" "` twice (positions 2 and 5 of
twelve), so 46 collected contains twelve gap cases over eleven forms — "one case
per form" is not literal either. Both are minor, but the sentence is the
canonical statement of what the test covers.

**The second test.** Its second assertion carries it: M8 reddens it (an
interior-stripping implementation) and M7 reddens it too (a no-op). Its first
assertion is tautological for any right-only stripper — `"4.2—9.9 fs"` ends in
`s`, so nothing is stripped whatever the dash class is. And the docstring's
"stripping stops at the first alphanumeric" is not what the code does: it stops
at the first character outside the set. Direct probe:

```
_strip_separators("4.2 fs.")  ->  "4.2 fs."
```

The period is not a separator, so stripping stops there, and that is correct
behaviour — but it is not "stops at the first alphanumeric", and a value ending
in a full stop (a sentence before a marker) is the case that shows it.

There is also no interval spelling in either declaration (`spelling:` entries:
`3.5 ms`, `33 ms`, `2.0 s`, `30 s`, `10 s`, `eight`, `seven`, `seven`, `10.7 s`,
`3.1 s`, `42.8 s`, and the five 4.54 phrases). The test guards a form the repo
does not use — defensible as a pin of the function's semantics, worth knowing
when reading "the interval is the declared spelling".

---

## 2. Every sentence this commit wrote or edited

### `docs/functional-specification.md`

**a. :5382-5383 — "That is what happened. Gate after gate rejected the §4.53 batch over its copies:"**
The table under it lists gates 2 and 3 only. Gate 1 rejected the batch over a
code/test defect and a wrong count in its commit message (see §3 below), not over
a copy. The sentence is narrower than the old "three QA gates in a row … none of
them finding a defect in its code", but "over its copies" still describes two of
the three rejections as if it were the reason for all of them. Non-blocking
(rewording only), but it is the same history error one step softer.

**b. :5414-5418 — the separator sentence.**
"`_strip_separators` is the one definition of what may stand between them:
whitespace, the comment or markup syntax the marker itself is written in
(`<!--` in Markdown, `[` or `#: [` in Python), and dash punctuation …"

The ownership statement is right. The enumeration is still narrower than the
code: `_SEPARATORS` is `space tab newline \` * _ | ( ) [ ] { } < > ! # :`, and
`` ` ``, `*`, `_`, `|`, `(`, `)`, `{`, `}` are not "the syntax the marker itself is
written in". Probe: `_strip_separators("4.2 fs_")` → `"4.2 fs"`. So a copy
written `4.2 fs_` or `4.2 fs**` is accepted while the sentence says only the
listed forms may stand. Gate 8 recorded the same gap against the previous
wording ("may stand is doing looser work than 'exactly that set'"); the new
wording points at the owner, which helps, but the three categories are not the
set.

**c. :5492-5494 — "the only place in this section that names a round".**
FALSE, and it is this commit's edit. The findings table at :5385-5389 has a
"Gate" column naming `2`, `2`, `3`; :5567 says "Until gate 4 only the first of
those two directions existed"; :5344 "withdrew that on the second pass"; :5356
"made about the section itself for the second time". B6 changed "the only place
that is counted" to "the only place in this section that names a round", which
made the sentence more specific and false. Blocking.

**d. :5525-5526 — "… inside the section forbidding exactly that, four repeatedly."**
FALSE as prose. The edit replaced "times over" with "repeatedly" and left "four".
The sentence no longer parses, and the count the replacement was supposed to
remove is still in it, attached to nothing. Blocking.

**e. :5527-5529 — "A wall-clock timing was re-measured once, by the gate that found a runtime figure here belonged to an earlier draft's budget; otherwise the timings are declared rather than re-measured …"**
FALSE in its count. §4.53 gate 1's own report: "raising the default to 5.0 …
takes the file 22.84 s against 3.02 s (the published 22.7 / 3.1)". That is a gate
re-measuring a wall-clock figure. Gate 2 reported 42.73 s. Two gates, not one.
The correction from "no gate re-measured" is the right direction; "once" is a new
false count, in both §4.54 and `LEARNINGS.md:334`. Blocking.

**f. :5568-5569 — "once `_strip_separators` has removed the whitespace, markup and dashes around it".**
"around it" is broader than the function: stripping is trailing-only. The prefix's
leading side is never touched. Immaterial to what follows, but it is a
description of the code and the code is narrower.

**g. :5582 — the Tests paragraph.**
"46 tests" is right (46 collected). "Four of its checks are parametrized" is right
(four `@pytest.mark.parametrize` decorators). "one per form a document may put
between a value and its marker" is the overstatement in §1.

### `LEARNINGS.md`

**h. :330 — "… and a run of QA gates spent on the copies".**
Readable as: all of them were spent on the copies. Gate 1's rejection was a
code/test defect. Same family as (a); non-blocking on its own.

**i. :331 — "the §4.53 fix was approved by its gate on the first pass and then rejected on later passes, over prose each time".**
FALSE. The three §4.53 gates are all REJECTED:

```
2026-12-07_image-head-budget-qa-gate.md         REJECTED — ... the fix is scoped to
  the two tests that were observed failing and one published count is wrong
  B1. The file still races its own budget, in six tests.
2026-12-07_image-head-budget-gate2-qa-gate.md   REJECTED — ... two published claims are false
2026-12-07_image-head-budget-gate3-qa-gate.md   REJECTED — one blocking finding, prose only
```

There was no approval on the first pass, and the first rejection was not prose.
This is the same false history B3 was raised against, with the sign flipped: the
old sentence denied that any gate found a code defect; the new one says the first
pass approved, which removes gate 1 from the account. The commit message itself
says the old claim was "false of the first of them", so the file and the message
it ships with contradict each other. Blocking. `PLAN-V4.0.md:167` carries the
same sentence — "approved by its QA gate on the first pass and then rejected
twice more, both times for the prose around it" — and was not edited.

**j. :334 — "the rounds that re-measured … found none wrong, and not every round re-measured them".**
This is the B4 correction and it is an improvement: the universal is gone and the
"not every round" clause is right. No finding here beyond (e) and the scope of
"no longer published at all" (§3, N3).

### `docs/measurements/4.53-image-head-budget.yml`

**k. :3-8 — "gate after gate rejected the batch over a copy that disagreed with its siblings … which is the fourth instance of the same defect".**
Same history generalisation as (a) — gate 1 rejected over code — and "the fourth
instance" is an ordinal in a declaration, which (B6) says none remains. Is the
count right? The instances of "a figure written out in four places and corrected
in one" recorded in this range are: the runtime 22.7 vs 42.7, the six/eight test
count, the "four bounds", and this comment's own wrong duplication figure — so
four is plausibly the intended count, but nothing declares or enumerates it, and
`docs/measurements/` is the one directory the repo exempts from the scan. A
declaration is where a count goes, not where an undeclared one is safe. Blocking
only as part of B6; the number itself I cannot fault.

### `tests/test_measured_figures_have_one_home.py`

**l. :8-14 — "That batch was rejected over those copies again and again …"**
True of gates 2 and 3; the gate-1 omission is the same as (a). No count. Fine as
far as it goes.

**m. :88-90 — `_is_dash` docstring, "This took more than one attempt … the gate after that".**
The count "Two rounds were spent on this" is gone, as claimed. "the next listed
three characters" and "the gate after that" are sequence references, not numbers,
and read fine. No finding.

**n. :151-157 — the `_SEPARATORS` comment.**
Unchanged by this commit, and the commit's B2 claim says it "no longer state[s]
it separately". It does:

```
# What may stand between a value and the marker that keys it: whitespace, and
# the comment and markup syntax the three file types wrap a marker in -- `<!--`
# in Markdown, `#` and this repo's `#:` block in Python, the brackets and
# backticks either uses, and the line wrap that can put a marker on the line
# after its value. Not digits, not letters, not sentence punctuation: a marker
# that follows any of those follows a different value than the one it names.
```

Dashes are absent from that list, and "Not … sentence punctuation" excludes a
spaced dash, which the code strips and §4.54 now says may stand. This is exactly
the third definition B2 was written to remove. Blocking.

**o. :250-252 — `_occurrences` docstring now cites `test_a_declared_spelling_is_long_enough_to_be_worth_scanning_for`.**
Fixed. The name exists at `:307`, and the file collects and passes. This closes
gate 4 N3 / gate 5 N2 / gate 6 N2 after four rounds.

**p. :488 — "`_strip_separators` is exactly that set, dashes included."**
Still there, unchanged, and still not true: `_SEPARATORS` strips 18 characters,
of which the sentence names `<!--`, `[`, `#: [` and dashes. "Exactly that set"
was flagged by gate 8. It also still states the set separately, against the
commit's claim. Part of B1.

**q. :567 — "This is the failure three gates on §4.53 found".**
A count of gates, in the test file, which B6 says holds none. It is in an assert
message rather than prose a reader meets, but it is the same class and it is
falsifiable: the "one document corrected, another left standing" failure is
gates 2 and 3's; gate 1's two findings are neither. Either way it is a round
count in the file the claim clears. Blocking only as part of B6.

**r. :590-619 — the two new tests.**
Covered in §1.

---

## 3. Round counts, ordinals and "N gates" in the governed set

The commit's claim — "No round count or ordinal is left in §4.54, LEARNINGS.md,
the declarations or this test file" — is false in every one of the four:

| File | Instance |
|---|---|
| §4.54 | `5387-5389` Gate column 2, 2, 3; `5475-5490` "gate 1" … "gates 7, 8"; `5567` "Until gate 4"; `5344` "the second pass"; `5356` "for the second time" |
| LEARNINGS.md | `334` "gate 2 re-measured a mutation red count and got seven where the section said five" |
| 4.53-image-head-budget.yml | `7` "which is the fourth instance of the same defect" |
| tests/test_measured_figures_have_one_home.py | `567` "the failure three gates on §4.53 found" |
| (copy region) PLAN-V4.0.md | `167` "approved by its QA gate on the first pass and then rejected twice more" |

The mutation table's right-hand column is deliberate and the section says so; the
claim should say "no tally of the rounds is published", which is the sentence at
:5503-5504. What cannot stand is the universal, and :5492-5493 made it worse by
adding a "only place in this section" that the section falsifies.

On "red counts are no longer published at all" (`LEARNINGS.md:334`): §4.53's
canonical section still publishes them — `:5283` "reddened seven tests",
`:5313` "reddens seven of the eight" — and 4.53's declaration declares those two
figures with markers. The §4.54 sentence is scoped by "here"; the LEARNINGS copy
drops the scope. Non-blocking, but the sentence is false as a repo-wide claim.

---

## 4. Gate 5's N7, and "four times over"

**N7 is still open.** `docs/thresholds.md` is written in `ec76a43`, a fix commit,
and `git log origin/main..HEAD -- docs/thresholds.md` returns that commit alone.
The write is the `<!-- M:image-head/production-default-s -->` marker added to the
line at :307 — no bound changed, which is what gate 4 N5 and gate 5 N7 both said.
`CLAUDE.md` still reads "They are updated only at the per-item completion step",
and a marker addition is an update. The rule and the practice still disagree; the
practice is the better one (the marker belongs with the copy it ties), so the
rule should be widened rather than the write reverted. Not this commit; on its own
I would not block the push for it, but it is the fifth pass it has been open and
it should not be left to a sixth.

**"four times over" is not fixed — it is broken.** The edit replaced "times over"
with "repeatedly" and left the number in front of it. §4.54:5525-5526 now reads:

```
from memory of a measurement, inside the section forbidding exactly that, four
repeatedly. No red count is published here now.
```

Re-raised as blocking (K2 above), because it is both a garbled sentence and a
surviving count in the sentence about an undeclared count.

---

## 5. Earlier findings still open (whether or not I would block on them)

Would block the push on: none of these in isolation, except where a commit in the
range makes them false again.

1. **Gate 4 N5 / gate 5 N7 / gate 6 N5 — `docs/thresholds.md` written in a fix
   commit.** Open. See §4. Process only.
2. **Gate 5 N4 — the mutation row's attribution.** `§4.54:5473` still says
   "a figure added to a declaration without registering it | … | gate 2". Gate 5
   established that gate 2 measured the declaration-file variant and a raised
   `_REGISTERED`; the figure-add was measured in gate 3 (`M12`, 3 failed). The
   round is right, the measuring gate is not. One cell.
3. **Gate 6 N4 — a marker inside a canonical region is checked for naming a
   declared figure, not for the value it follows.** Still true and still not
   stated in §4.54's "What this does not cover". A wrong value beside an intact
   marker in §4.53's own section would pass. Not exercised by any commit in this
   range.
4. **Gate 8 — the interval exemption's false green.** `_bounded_left` leaves a
   dash before a digit-initial spelling alone, so a copy writing `2.5–3.5 ms`
   passes as the declared `3.5 ms`: the range's right end is what the marker keys,
   and the check reads it as correct. Re-verified through the check's own path on
   the copy: `before = "2.5–3.5 ms"` ends with the declared spelling and
   `_bounded_left("2.5–", "3.5 ms")` returns **True** (the spaced ASCII form
   `2.5-3.5 ms` too). The docstring states the interval rule, not that it admits
   a range whose right end is the declared figure. Low materiality; no live copy.
5. **PLAN-V4.0.md:167 — the false approval and "rejected twice more".** Earlier
   than this commit, but the same sentence as LEARNINGS:331 and equally false.
   It is a declared copy region of the 4.54 declaration, so the "governed set"
   includes it. Fix with B3.
6. **Gate 8's "Thirty mutations"** in `dc0d51b`'s message — a pushed message
   cannot be edited. Nothing to do; recorded so a twelfth pass does not count it
   again.

Closed since the previous pass, checked rather than assumed:

- gate 4 N1 ("surface count all wrong"/"said five"), N2 ("the fourth figure"),
  N3 (stale test name), N4 ("three demonstrated vacuities") — all four absent;
- gate 5 N1 (same "fourth figure"), N2 (stale name), N3 ("Twenty-two
  mutations"), N5 ("independently re-measured"), N6 ("12 s" beside a live
  marker) — absent or rewritten;
- gate 6 N1-N3, N6; gate 7 F3 (the code-hole list now includes the duplicate-key
  guard); gate 8's "three times, once per boundary"; gate 9's three non-blocking
  phrasings ("leaves two gaps", "any kind" without the named exceptions, "four
  others") — all absent or corrected;
- gate 10's `_occurrences` citation and "Two rounds were spent" — corrected here.

---

## State

- Gate file: `docs/cycles/2026-12-09_measured-figures-one-home-gate11-qa-gate.md`
  (the only change to the working tree; `git status` was empty before it was
  written).
- Probes ran on `~/.hermes/cache/scratch/gate11-copy`, made from `git ls-files`
  into a fresh directory with `.git` initialised; no `.git`-moving command was
  run in the repo.
- Nothing pushed. `origin/main..HEAD` is still thirteen commits.
- No `docs/pending/` file was added or removed in the range, and none waits on
  this verdict.
