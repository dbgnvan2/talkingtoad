# QA gate 5 — §4.54 measured figures have one home (`2d1f6ed..483e834`)

- **Range:** `origin/main..HEAD` = `2d1f6ed`, `cbac235`, `8c01042`, `88e632d`, `ec76a43`, `445e3bd`, `483e834`
- **New commit:** `483e834` — "the check now reads the value beside a marker, which is what it claimed to do"
- **HEAD:** `483e83459432c48b49445fa6938e8cd6231aeecf`
- **Reviewed by:** independent gate, fifth pass (gates 1–4 are committed in this
  directory; all four REJECTED)
- **Machine:** Mac Mini1, darwin 27.0.1, `./venv` (CPython 3.14)
- **Working tree:** untouched (`git status --porcelain` empty before and after;
  every mutation ran on a copy under `~/.hermes/cache/scratch/`, made with
  `git ls-files -z | xargs -0 tar` into a fresh directory and `git init -q .`)

## Verdict: REJECTED

The code is right this time. The missing direction exists, it works for every
case it names, the chain to the engine constant is real, and every mutation
gate 4 produced now reddens. I could not break the new test with a changed
value, a rephrased value, a deleted value, a marker moved outside the window, a
duplicate marker sharing one occurrence, or a marker naming the other
declaration's figure.

Three statements in the artefacts are still not supported by them, and one of
the three is new — created by this commit's own repair, in the commit whose
subject is prose accuracy:

1. §4.54 says the `.git`-less control's red count is "deliberately not
   published" because it moves, and publishes it two paragraphs later. The
   count does move: making one figure gain its first `superseded:` spelling
   turns 7 cases into 8 and the sentence still says seven, with nothing red.
2. The sentence gate 4 rejected in B4 — "a rephrasing can only remove one,
   which the presence check catches" — was rewritten in neither of its two
   locations. The commit fixed the *B2* paragraph of the docstring (lines
   16–29) and left the B4 sentence (lines 33–40) and its spec twin (5417–5422)
   untouched. The check it names cannot catch a rephrasing, then or now.
3. The new test's docstring says a changed value "remove[s] that spelling and
   redden[s] here". It does not if the declared spelling occurs anywhere else
   in the window: `12 s` beside the marker with an unmarked `10 s` 45
   characters later is **33 passed**. §4.54's "what makes a marker mean
   something rather than decorate a number" is wider than proximity.

None of these is a code defect. Each is a sentence about reach, which is the
class four gates have now rejected, and the third is the shape the user asked
this gate to attack. The fixes are words, not mechanism — see the answer to
question 5 at the end for what I think should happen next.

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED (fifth pass). Range origin/main..HEAD = 2d1f6ed, cbac235,
8c01042, 88e632d, ec76a43, 445e3bd, 483e834. HEAD 483e834. Working tree untouched.

Suite at HEAD: 7011 passed, 3 skipped, 2 deselected in 262.16 s.
Guard: 33 passed / 33 collected. Control on a .git-bearing copy: 33 passed.
§4.53 duplication figures were not re-measured by this gate (gate 4 re-measured
them at 11/33/55/3 and nothing in 483e834 touches that method).

THE NEW DIRECTION WORKS
  §4.37 10 s -> 12 s, marker intact            : 1 failed (marker test only)
  thresholds row 10 s -> 12 s, marker intact   : 1 failed (marker test only)
  §4.37 10 s -> "ten seconds", marker intact   : 1 failed (marker test only)
  marker moved 12,077 squashed chars away      : 2 failed (marker + copy-key)
  duplicate marker, one correct occurrence     : 1 failed (consumption works)
  marker naming the other declaration's figure : 2 failed
  engine env default 10 -> 13                  : 1 failed ([production-default-s])
  _HEAD_BUDGET_S 2.0 -> 2.5 / _HANG_S 30 -> 31 : 1 each ([budget-s], [hang-s])
  §4.53 canonical start anchor broken          : 13 failed (declared 13 holds)
  retracted draft's wording reprinted in spec   : 3 failed (superseded scan)
  current spelling in the check's own file      : 1 failed (copy-key)
  CONTROL on the same copy                      : 33 passed

BLOCKING

B1  §4.54:5449 and §4.54:5516 contradict each other, and the published figure
    moves. 5449: "How many fail is deliberately not published: the count is one
    case per figure carrying a superseded spelling, so it moves whenever a
    declaration gains or loses one." 5490 repeats the policy for red counts.
    5516 then states it: "where seven do". Seven is right today — 7 of the 17
    declared figures carry `superseded` — and becomes eight the moment a figure
    without one gains an old spelling, which is the normal edit the test's own
    failure message asks for ("register the old spelling as superseded").
    Measured: adding one `superseded:` entry to image-head/runtime-s gives 8
    superseded cases / 34 collected, and nothing in the suite reads the seven.
    This is the defect class §4.54 exists to stop, introduced by the commit that
    removed the previous instance of it.
    Fix: drop the number — "where more do, because two figures had gained
    `superseded` entries in between" — or delete the policy sentence and keep
    the number. Not both.

B2  §4.54:5421-5422 and tests/test_measured_figures_have_one_home.py:38-40 are
    gate 4's B4 sentence, unchanged, in both files:
      "Here a rephrasing cannot hide a copy — it can only remove one, which the
       presence check catches."
      "the test checks the value next to it, so a rephrasing cannot hide a copy
       -- it can only remove one, which the presence check below catches."
    "The presence check" is `test_a_copy_outside_the_canonical_section_carries_
    its_key`, which starts from the declared spelling: a rephrasing removes
    exactly what it looks for, so it sees nothing, and a deleted copy likewise
    leaves nothing to see. The test that catches a rephrasing is
    `test_a_marker_sits_beside_the_value_it_names`. 483e834 rewrote the
    docstring's lines 16-29 (gate 4's B2) and did not touch lines 33-40 (gate
    4's B4); the spec hunk starts at 5424, so 5417-5422 is unchanged from
    ec76a43. Both sentences should name the new test.

B3  The new test's docstring (lines 329-332) says: "A changed value, a rephrased
    value and a deleted value all remove that spelling and redden here." Not
    universally. Probe: in the §4.37 copy, `10 s` -> `12 s` with the marker
    intact AND an unmarked "the timeout is 10 s for a completely unrelated
    reason" 45 characters later. Result: 33 passed. The marker is satisfied by
    any occurrence in ±300, so a drifted value is green whenever the declared
    spelling appears elsewhere in the paragraph. A marker can also be moved to
    the far end of the same 338-character paragraph and still pass (probe D).
    §4.54:5566's "it is what makes a marker mean something rather than decorate
    a number" is therefore wider than the mechanism.
    Fix: say what the check does — "a copy that does not state the declared
    spelling anywhere in the window reddens; the check binds a marker to a
    paragraph, not to a clause" — and keep the mechanism. Or lower `_WINDOW`,
    which narrows the escape without closing it and is not what the docstring
    claims either.

NON-BLOCKING

N1  §4.54:5522 "the fourth figure in this section to be published without a
    measurement behind it" is still there. Gate 4's N2: no declaration
    enumerates the four, so the count is itself an undeclared count. Fix or drop.
N2  tests/...:161 still cites `test_a_declared_spelling_is_specific_enough...`;
    the test is now `..._is_long_enough_to_be_worth_scanning_for`. Gate 4's N3,
    first half, unaddressed (its second half — "the specificity rule" in the
    4.54 yml — was fixed).
N3  LEARNINGS.md:334 publishes "Twenty-two mutations". The table has 22 rows, so
    it is right today, but it is a tally in a governed file that any added
    mutation invalidates, on the commit that removed the tally from the spec for
    exactly that reason. §4.54's "no tally of them is published here" is true of
    the table and false of LEARNINGS.
N4  "Written by" is right as provenance-by-round: rows 7-10 first appear in
    cbac235 (gate 1), 11-13 in 8c01042 (gate 2), 14-17 in ec76a43 (gate 3),
    18-20 in 483e834 (gate 4), the first six and 21-22 by the author. One
    nuance: row 12 ("a figure added to a declaration without registering it")
    entered in gate 2's round, but gate 2's own evidence table measured the
    *declaration-file* variant and a raised `_REGISTERED`, not the figure-add;
    gate 3's M12 measured the figure-add (3 failed). The round is right, the
    measuring gate is gate 3.
N5  §4.54:5514 "each gate independently re-measured the duplication counts and
    the code constants" is not shown for gate 4 in its own evidence table (no
    constants row), and gate 3's row records the constants "via the guard's own
    case" rather than as an import. The substantive claim (they held) is fine;
    "independently" is doing work the reports only partly support.
N6  §4.54:5564-5565 prints `12 s` beside a live `M:image-head/production-
    default-s` in its canonical region. Deliberate, as the illustration of the
    old defect — but it is a wrong value beside an intact marker in a governed
    region that neither direction reads, and it will redden the moment the new
    test is extended to canonical regions.
N7  Gate 4's N5 is still open: docs/thresholds.md was edited in a fix commit
    after the completion step. No bound changed; the protected-file rule is
    still written as though the completion step were the only write.

Do not implement the next pending item until B1-B3 are addressed and this gate
re-reads. The fixes are three sentences; no mechanism change is wanted.
```

---

## What was re-run (every row is output seen in this gate)

| # | Probe | Result |
|---|---|---|
| 1 | `git log --oneline origin/main..HEAD`, `git status --porcelain` | 7 commits as listed; tree empty before and after |
| 2 | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **7011 passed, 3 skipped, 2 deselected in 262.16 s** |
| 3 | `pytest tests/test_measured_figures_have_one_home.py -q` / `--collect-only` | **33 passed** / **33 collected** |
| 4 | `.git`-bearing copy (`git ls-files -z` → tar → `git init -q . && git add -A`), unmodified | **33 passed** (control) |
| 5 | A: §4.37 `10 s M:image-head/production-default-s` → `12 s M:...` | **1 failed** — `test_a_marker_sits_beside_the_value_it_names` |
| 6 | B: `docs/thresholds.md` row `10 s M:...` → `12 s M:...` | **1 failed** — same test |
| 7 | C: §4.37 `10 s` → `ten seconds`, marker kept | **1 failed** — same test |
| 8 | D: marker repositioned at the far end of its own 338-char paragraph | **33 passed** — the move stayed inside the window |
| 9 | D2: marker moved 12,077 squashed chars from its value (whole-file region) | **2 failed** — marker test + copy-key test |
| 10 | E: second identical marker on the one correct occurrence | **1 failed** — consumption is real |
| 11 | F: `M:image-head/production-default-s` → `M:one-home/surfaces` in §4.37 | **2 failed** — marker test + copy-key test |
| 12 | G: `12 s` beside the marker + unmarked `10 s` 45 chars later | **33 passed** — B3's counterexample |
| 13 | H: `api/crawler/engine.py` env default `"10"` → `"13"`, documents untouched | **1 failed** — `test_a_declared_code_figure_matches_the_code[production-default-s]` |
| 14 | I: §4.53 canonical `start` anchor broken in the declaration | **13 failed** — the declared 13 reproduces at 33 tests (1 parses + 11 canonical cases + 1 marker-names) |
| 15 | J: `_HEAD_BUDGET_S = 2.0` → `2.5` | **1 failed** — `[budget-s]` |
| 16 | K: `_HANG_S = 30` → `31` | **1 failed** — `[hang-s]` |
| 17 | L: retracted draft's wording reprinted in the spec (§4.54, governed) | **3 failed** — `duplicated-figures`, `figure-surface-pairs`, `figures-on-all-four` |
| 18 | M: a five-character current spelling written into the check's own docstring | **1 failed** — `test_a_copy_outside_the_canonical_section_carries_its_key` |
| 19 | figures carrying `superseded` | **7 of 17**; add one to a figure with none → **8 cases / 34 collected** |
| 20 | static scan of added `.py`/`.js`/`.jsx` lines | one hit, `"should be deleted, not registered."` matching `DELETE` — benign |
| 21 | changed file set | `CLAUDE.md`, `LEARNINGS.md`, `PLAN-V4.0.md`, docs + two test files; **no** `api/` or `frontend/` change, so vitest/eslint are out of scope |

---

## Blocking findings

### B1 — the count that is "deliberately not published" is published, and it moves

`docs/functional-specification.md:5445-5453`:

> The copy must keep it: the repo-wide scan reads `git ls-files`, so in a
> `git archive` copy this file's repo-wide tests fail at the control with
> "not a git repository" — a loud failure rather than a silent pass, but not a
> usable control. **How many fail is deliberately not published**: the count is
> one case per figure carrying a superseded spelling, so it moves whenever a
> declaration gains or loses one, and the first version of this paragraph had
> already carried a count across the change that invalidated it …

`docs/functional-specification.md:5513-5517`, the paragraph that explains the
previous correction:

> … gate 2 re-measured a published mutation red count and it did not — this
> section had said five tests fail in a `.git`-less copy **where seven do**,
> because two of my own `superseded:` entries had been added in between. That
> is why **no red count is published here now**.

Seven is published here now. It is also the class table's own example of a
figure that is "declared, not re-measured":

| Class | Decision |
|---|---|
| A mutation's red count | Declared, not re-measured. Re-running mutations in CI costs minutes per claim. |

It is declared nowhere — 4.54's declaration holds six duplication figures, none
of them this — so no check reads it. And the paragraph's own argument says it
will move: the day a figure that has no `superseded:` entry gains one, the
control reddens 8 and the sentence still says seven. Measured on a copy: adding
`superseded: ["old runtime figure"]` to `image-head/runtime-s` yields 8
`test_no_governed_file_states_a_superseded_value` cases and 34 collected items;
the sentence is unchanged and nothing reads it.

The sentence at 5490 makes the policy explicit a second time ("The red counts
are deliberately not published for the reason given above — they move with
every declaration edit"). That is also a count of sorts: the table's "Guard that
catches it" column names guards, and its second paragraph correctly explains why
red counts are not tabled. The only surviving number is the seven.

**Fix.** Either drop the number in 5516 ("where more do, because two figures had
gained `superseded` entries in between") or delete the policy at 5449 and keep
the number. Publishing both is the contradiction.

### B2 — gate 4's B4 sentence was not touched, in either file

`docs/functional-specification.md:5417-5422`:

> The marker carries the identity rather than the spelling, and that is the
> point. … Here a rephrasing cannot hide a copy — it can only remove one, **which
> the presence check catches.**

`tests/test_measured_figures_have_one_home.py:37-40`:

> Here a copy declares which figure it is (``M:<key>``) and the test checks the
> value next to it, so a rephrasing cannot hide a copy -- it can only remove
> one, **which the presence check below catches.**

"The presence check" is `test_a_copy_outside_the_canonical_section_carries_its_
key` — the test at line 284, which is the one below the docstring that the
phrase points at. It iterates occurrences of each declared spelling and asks
whether a marker is within 300 characters. A rephrasing removes the occurrence,
so there is nothing for it to iterate, and it passes; a deleted copy is
invisible to it for the same reason. The test that catches a rephrasing is
`test_a_marker_sits_beside_the_value_it_names`, which starts from the marker.

This is not a new finding: gate 4's B4 quoted the docstring sentence word for
word. The commit rewrote the docstring's *other* paragraph (lines 16-29, gate
4's B2, correctly — it now says both declarations name the file a copy region,
and probe M confirms the claim is enforced). The B4 paragraph at 33-40 is
byte-identical to `ec76a43`, and the spec's copy of it sits above the hunk that
483e834 changed (the first spec hunk is at 5424). So the commit's claim to have
taken gate 4's three prose findings does not reach the sentence gate 4 named as
part of a blocking finding.

The sentence's *conclusion* is now true — a rephrasing does redden — which is
exactly why the misnamed guard matters: the paragraph explains the mechanism by
reference to a check that cannot perform it, a hundred and forty lines before §4.54's
accurate account ("`test_a_marker_sits_beside_the_value_it_names` is the second
direction"). One section, two accounts of the same case, one of them wrong.

**Fix.** Name the new test in both places. "…which
`test_a_marker_sits_beside_the_value_it_names` catches" — no other change.

### B3 — "a changed value … redden[s] here" is true only when the spelling has no other occurrence in the window

`tests/test_measured_figures_have_one_home.py:329-332`:

> So this one starts from the marker: every marker in a declared copy region
> must have its own figure's declared spelling within `_WINDOW` characters.
> **A changed value, a rephrased value and a deleted value all remove that
> spelling and redden here.**

Probe G: in the §4.37 copy, `10 s` → `12 s` (marker intact) and, inside the
same 300-character window, "the timeout is 10 s for a completely unrelated
reason". Result: **33 passed**. The changed value did not redden, because a
second occurrence of the declared spelling was in range and the marker consumed
it. Probe D shows the same coarseness from the other side: a marker can be moved
to the far end of the paragraph and still pass.

So the guarantee is: *a marker within a paragraph that contains the declared
spelling somewhere*. It is not: *the value beside this marker is the declared
value*. The docstring's first sentence is accurate ("must have its own figure's
declared spelling within `_WINDOW` characters" — it does). The universal that
follows is not, and §4.54:5566's "it is what makes a marker mean something
rather than decorate a number" reads as the stronger claim.

Is the stronger guarantee reachable? Not without parsing numbers, which §4.54
refuses for good reasons (the `_CLAIM` lesson: a check that recognises a shape
reports a clean class it never looked at). A marker bound to a clause rather
than a paragraph would need the same parsing. So the honest fix is wording, not
code:

> A copy that states the declared spelling nowhere in the window reddens; a copy
> that states it once and a wrong value elsewhere in the paragraph does not. The
> check binds a marker to a paragraph, not to a clause.

That is still a large improvement on gate 4's state — the drifted copy beside
its intact marker is now seen whenever the paragraph holds no second copy of the
spelling — and it is what the code does.

---

## What holds (so the next pass does not re-litigate it)

- **The missing direction exists and works.** A, B, C (changed / changed /
  rephrased) each redden exactly one test, the new one. D2 (marker moved out of
  the window) reddens it plus the copy-key test. E (two markers, one occurrence)
  reddens it, so consumption is real and a second drifted copy beside its own
  marker cannot be satisfied by a neighbour's correct value. F (a marker naming
  the other declaration's figure) reddens. F, G aside, I could not produce a
  false green for a changed value in a single-copy paragraph, and I could not
  produce a false red: the suite and the control are green at 33/33.
- **The chain to the code is real.** Changing `api/crawler/engine.py`'s env
  default reddens exactly one test,
  `test_a_declared_code_figure_matches_the_code[production-default-s]`, through
  `test_image_head_pass_keeps_its_partials._PRODUCTION_DEFAULT_S`, which is
  assigned from `_engine._IMAGE_HEAD_BUDGET_S`. The other two `code:` pointers
  are live as well (probes J, K, one red each). So the CLAUDE.md sentence "the
  declaration … is what gets compared against the code" is true for the one
  figure it is about — the only declared figure that is also a production
  threshold and has a `code:` pointer. The other two pointers name the test
  module's own constants (`_HEAD_BUDGET_S`, `_HANG_S`), so they compare the
  declaration to a test choice, not to shipped code; that is correct for what
  they are, but it is not the same claim.
- **The declared mutation red count reproduces after a test was added.** Breaking
  §4.53's canonical `start` anchor reddens exactly **13** at 33 tests — the
  declared `one-home/anchor-break-red` and the table's "13 of this file's tests"
  both hold, composed of 1 parses + 11 canonical-section cases + 1
  marker-names case. The added test did not move it (it reads copies, not the
  canonical region).
- **The "specific enough"→"length floor" correction is in all three places**
  (§4.54:5432-5436, the docstring at 44-49, the 4.54 declaration's comment at
  63-68), and the third one no longer calls it a specificity rule.
- **The reprint claim is true in its operative half.** Probe L: putting the
  draft's wording back into the spec reddens three superseded-scan cases. The
  historical half ("as it did when this sentence first tried to") is not
  checkable from the committed artefacts; the mechanism is.
- **The docstring's B2 correction is true and enforced.** It says both
  declarations name the file a copy region; they do (4.53 yml:58, 4.54 yml:33);
  probe M reddens when a current spelling is written there.
- **The count 33 is live, not prose.** `test_spec_test_counts_are_real.py`
  re-collects `test_measured_figures_have_one_home.py` and has a case pinned at
  33; it passes.
- Suite green, no `api/` or `frontend/` change, no secret/eval/shell/pickle/SQL
  hits in the added lines.

---

## Answers to the five questions, in order

**1. Does the new test do what it says?** For every case it names, yes, and I
could not defeat it: A/B/C, D2, E, F all red. It also survives the repo as it
stands — no false red, 33/33. The window is a defensible primitive (a paragraph),
and consuming occurrences is sound for the layout the repo has; a false red
would need more markers for one spelling than occurrences in their windows,
which is a real deficiency when it happens. Two limits: a marker is bound to a
paragraph, not to the value it names (G, D), and the `spellings` dict is global,
so a marker in one declaration's copy region is satisfied by the same key's
declared spelling regardless of which declaration owns the region, and duplicate
keys across declarations would silently take the later spelling (nobody checks
key uniqueness). Neither is live.

**2. Is the chain to the code real?** Yes for the image-HEAD production budget,
and for the two test constants, each by its own one-red mutation. The CLAUDE.md
sentence is true for the only figure it covers (production-default-s). It is not
a general property of every `code:` pointer: two of the three point at test
harness constants, so mutating them reddens a declaration check but changes no
shipped behaviour. If the sentence is meant generally, it should say "where a
declared figure is a constant, the declaration is compared against it; where
that constant is production code, the comparison reaches production".

**3. Everything the prose asserts.** The three corrections in the commit's point
4: the re-measurement sentence (B1's underlying fact — gate 2's five-vs-seven —
is now stated correctly, and "no red count is published" is then contradicted by
B1); the docstring's "no declaration names this file" (fixed and true); the
tally removal (true in the table, contradicted in LEARNINGS by "Twenty-two
mutations", N3). The "Written by" column is right as provenance-by-round for all
five groups; row 12's measuring gate is gate 3, not gate 2 (N4). "The suite
caught me reprinting a superseded spelling" is true of the mechanism (probe L,
3 red) and unverifiable as a past event.

**4. Anything still claimed that the code does not do.** Yes — three sentences
of exactly the reach-not-number kind the question names: B1 (a count claimed
unpublished and published, and it moves), B2 (a rephrasing claimed caught by a
check that cannot see it), B3 (a changed value claimed to redden when a second
occurrence in the paragraph keeps it green).

**5. Is the item coherent enough to ship, or should the additions stop?** Stop
adding. The code is finished: none of the probes above found a defect in it, and
the remaining work is three sentences. But it is not shippable as
written, because B1 is a new self-contradiction introduced by the fix for the
previous one, and B2 is a blocking finding from the last gate that the fix
stepped around.

The honest answer to the harder question: §4.54 has not yet become a section
about its review history — 32 of its 242 lines name a gate, about 13 % — but the
trend is exactly that. Four paragraphs now narrate what each gate found, the
mutation table carries a column recording which round wrote each row, and this
commit added a fifth narration on top. The rule
itself is a page. If the next commit responds by *appending* a paragraph
explaining these three findings, the section will cross into being mostly about
itself, and the next gate will have to review the explanation of the review. My
recommendation: correct B1-B3 by **replacing** those sentences, not by adding a
narration of the correction; keep the paper trail in `docs/cycles/`, which is
exempt and is where a record belongs; then gate the changed sentences only. If
that commit leaves the section the same length or shorter, ship it.
