# QA gate 3 — §4.54 measured figures have one home (`2d1f6ed..8c01042`)

- **Range:** `origin/main..HEAD` = `2d1f6ed`, `cbac235`, `8c01042`
- **HEAD:** `8c01042ff561de81647febddbcad5986b8f87d19`
- **Reviewed by:** independent gate, third pass (gates 1 and 2 are committed in this directory and both REJECTED)
- **Machine:** Mac Mini1, darwin 27.0.0, `./venv` (CPython 3.14)
- **Working tree:** untouched (`git status --porcelain` empty before and after; every probe ran on a copy under `~/.hermes/cache/scratch/`)

## Verdict: REJECTED

Two blocking findings are false statements in governed prose, both of the class
this item exists to stop. A third ships a rule in `CLAUDE.md` that the repo
already violates in a governed file. None is a defect in the guard's logic: the
guard, its 32 tests, its 13 mutations, its `.git` control and the §4.53
duplication measurement all reproduce. The prose about them does not.

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED (third pass). Range origin/main..HEAD = 2d1f6ed, cbac235, 8c01042.

Suite at HEAD: 7010 passed, 3 skipped, 2 deselected in 255.23 s.
Guard: 32 passed / 32 collected; control green; 13/13 mutations redden.
§4.53 duplication reproduces at 7b5568c: 11 figures, 33 pairs, 55 occurrences, 3 on all four.

BLOCKING (all prose; no code or test logic defect found):

B1  §4.54:5475-5476 "each gate re-measured every declared value independently and every
    one held" is false. Gate 1's own report says it did not re-measure 3.5/33 ms,
    10.7/3.1 s or 42.8 s; gate 2 re-measured the duplication counts and the constants,
    not the timings. §4.54:5500-5503 says the same 25 lines later ("wall-clock figures ...
    are declared, not re-measured"). LEARNINGS.md:334 repeats the universal.
    Fix: name what was re-measured and drop "every declared value" / "each gate".

B2  LEARNINGS.md:334 "both declaration headers still restated figures the item retracts"
    and 4.54 yml:52 "both declaration headers said five" contradict §4.54:5465 ("one
    declaration header still carried the figure this section retracts"). At 2d1f6ed only
    4.53's header said five; 4.54's header quotes the rejected draft's 9 and 7 explicitly
    as the record (.git show 2d1f6ed:docs/measurements/4.54-measured-figures-one-home.yml
    lines 8-13). Fix: "one declaration header (4.53's)" in both places, and describe the
    4.54 header's quotation as the record.

B3  CLAUDE.md:287-292 ships "anywhere else carries its key ... the test enforces this",
    which the repo violates and the test does not read. Live counterexample:
    image-head/production-default-s (10 s) is stated unkeyed at docs/thresholds.md:307
    and docs/functional-specification.md:3201, both outside every declared region, suite
    green. (Gate 1 called this non-blocking; it is raised here because the batch now
    writes it as the durable rule and the counterexample is concrete.)
    Fix: scope the bullet to the documents that describe the item / declared copy
    regions, or declare those two regions and add the marker beside both values.

NON-BLOCKING: N1 empty declaration at zero is vacuous; N2 the "specificity" test is a
6-character length floor and admits "seven "; N3 "five surfaces" now escapes the
superseded scan; N4 the 33/55/3 `how` is not verbatim re-runnable at 7b5568c; N5 two
mutation-table rows understate their red sets; N6 "three of those four" has the wrong
referent; N7 docstring says .py/.md, code also reads .yml/.yaml; N8 declaring the
check's own file a copy region is the fix for the documented B2 gap, not documenting it.

Do not implement the next pending item until B1-B3 are addressed and this gate re-reads.
```

---

## What was re-run (every row is output seen in this gate)

| # | Probe | Result |
|---|---|---|
| 1 | `git log --oneline origin/main..HEAD` | exactly `2d1f6ed`, `cbac235`, `8c01042` |
| 2 | `git status --porcelain` | empty before and after all probes |
| 3 | `./venv/bin/python -m pytest tests/ -q -p no:cacheprovider` | `7010 passed, 3 skipped, 2 deselected, 22 warnings in 255.23s` |
| 4 | `./venv/bin/python -m pytest tests/test_measured_figures_have_one_home.py -q` | `32 passed in 1.92s`; `--collect-only` = 32 |
| 5 | copy of HEAD with `.git` (`git ls-files -z` piped to `xargs -0 tar`, then `git init -q .`), unmodified control | `32 passed` |
| 6 | `git archive HEAD` copy (no `.git`) | `7 failed, 25 passed` — the unpublished "control red" count, one per figure carrying a superseded spelling; loud, not silent |
| 7 | 13 mutations, each on a fresh `.git`-bearing copy (harness `gate3_mut.py`) | control green; **13/13 red**. M5 anchor break → 13 failed / 19 passed (the table's "13 of this file's tests" reproduces). M6 4.54 declaration emptied → 3 failed. M8 declaration deleted → 2. M9 copy region removed → 1. M12 unregistered figure → 3. M13 figure deleted → 3. M1/M2/M3/M4/M7/M10/M11 → 1 each |
| 8 | §4.53 duplication re-measured at `7b5568c` (current spellings + every `superseded`, four surfaces, §4.53 spec region bounded at `## 5.` because §4.54 did not exist) | **11 figures, 33 pairs, 55 occurrences, 3 on all four** (`slowest-pass-ms`, `dependent-tests`, `runtime-before-s`) — exactly the declared values |
| 9 | the declared `how` run verbatim at `7b5568c` | **fails**: `AssertionError: … the end anchor is not in docs/functional-specification.md after the start: '### 4.54 A measured figure has one home'` — see N4 |
| 10 | code constants via the guard's own case | green: `2.0 s`, `30 s`, `10 s` |
| 11 | `42.73 / 22.7`, `22.7 / 42.73` | `1.8824` (≈1.9×), `0.5312` ("roughly half") — both statements hold |
| 12 | pending-file history, all 75 deleted paths (not the 8 gate 2 sampled) | 102 distinct proposals ever added; 75 deleted; 15 remain; 12 renamed into `docs/pending/OLD/`; **0** added-and-deleted in the same commit; **0** where the add commit is not an ancestor of the delete commit. `102 / 75 / "removed in a later one"` holds |
| 13 | independent scan: 17 declared figures, canonical + declared regions stripped, current spellings searched in every governed file | 0 superseded spellings anywhere; the only distinctive unkeyed current spelling is `10 s` at `docs/thresholds.md:307` and `docs/functional-specification.md:3201` (B3). The rest are the generic word spellings `eight`/`seven` matching unrelated prose |
| 14 | case folding, both directions (see N2/N3) | M11 capitalised stale phrase → 1 failed; re-declared `five surfaces` → **passes the specificity test**, then 1 failed on `TODO.md` P5.2; `seven ` (6 chars) → passes the specificity test, reddens on dozens of unrelated files |
| 15 | `_REGISTERED` exactness, vacuity probes | emptied declaration registered at `figures: 0` → **22 passed** (N1); unparseable declaration → collection error; a new empty declaration registered at 0 with no canonical → red |
| 16 | static scan of added lines (secret, `os.system`, `shell=True`, `eval/exec`, `pickle`, SQL f-string) | no hits (the only match is the gate-2 report's own description of its scan) |
| 17 | changed file set | docs + two test files; **no** `api/` or `frontend/` change, so vitest/eslint are out of scope |

---

## Blocking findings

### B1 — "each gate re-measured every declared value" is false, and the section says so itself

`docs/functional-specification.md:5475-5476`:

> Both gates' findings were in the mechanism and its prose, not in the figures:
> each gate re-measured every declared value independently and every one held.

`LEARNINGS.md:334`:

> The figures themselves held: both gates re-measured every declared value and found none wrong.

What the gates actually did:

- Gate 1 (`docs/cycles/2026-12-08_measured-figures-one-home-qa-gate.md:236`):
  "**Timings are declared, not re-measured, by design** … I did not re-measure
  3.5/33 ms, 10.7/3.1 s or 42.8 s."
- Gate 2 re-measured the duplication figures (11/33/55/3), the three code
  constants and the 1.9× arithmetic. It did not re-measure a single wall-clock
  value.
- §4.54 itself, 25 lines below the claim (`:5500-5503`): "Whether a figure is
  *true*: **wall-clock figures and mutation red counts are declared, not
  re-measured.**"

So the sentence is false for at least the five timing figures no gate touched,
and it contradicts its own section. It is also the one claim a reader would use
to decide how much a green run is worth — the question this gate was asked to
answer last.

**Fix:** say what was re-measured ("both gates re-ran the duplication count and
checked the constants against the code; the timings were not re-measured, by the
class table above"), or drop the universal.

### B2 — "both declaration headers" vs "one declaration header": one fact, two answers

- `docs/functional-specification.md:5465`: "the check's own test file and **one
  declaration header** still carried the figure this section retracts".
- `LEARNINGS.md:334`: "the check's own docstring and **both declaration
  headers** still restated figures the item retracts".
- `docs/measurements/4.54-measured-figures-one-home.yml:52`: "the first draft of
  §4.54 and **both declaration headers said five**".

At `2d1f6ed`, the commit the item first shipped in:

- `4.53-image-head-budget.yml:4` — "written out in prose in **five** documents,
  33 copies of **nine** figures": a live restatement of the retracted count.
- `4.54-measured-figures-one-home.yml:8-13` — quotes the rejected draft's
  "9 figures in 33 copies, 7 of the 9 appearing in four or five places" and says
  in the same sentence that the 33 was right and the 9 and the 7 were not. That
  is the declaration doing its job — recording a superseded value — not a copy
  of a current claim, and it never said "five surfaces" or "five documents".

So the committed tree supports **one** header carrying the retracted figure.
Two governed files say "both", one says "one", and the difference is exactly the
kind of prose count this item was written to make measurable.

**Fix:** "one declaration header (4.53's)" in `LEARNINGS.md` and the yml; if the
4.54 header's quotation is meant, say that it quotes the rejected draft as the
record, which is why the exemption exists.

### B3 — the new `CLAUDE.md` rule is wider than the mechanism, and the repo already violates it

`CLAUDE.md:287-294` (added by `2d1f6ed`):

> a figure … is declared once in `docs/measurements/<item>-<slug>.yml`, stated
> once in its canonical section of `docs/functional-specification.md`, and
> **anywhere else carries its key as `M:<key>` next to the value.
> `tests/test_measured_figures_have_one_home.py` enforces this** …

The marker check runs only inside regions a declaration names. This is
documented in §4.54 "What this does not cover", but the rulebook bullet states
the stronger rule and says the test enforces it.

A live counterexample, with the suite green:

- `image-head/production-default-s` is declared (value 10, spelling `10 s`).
- `docs/thresholds.md:307` — `| Image HEAD metadata pass — overall time budget |
  10 s | \`TT_IMAGE_HEAD_BUDGET_S\` env …`
- `docs/functional-specification.md:3201` — "a wall-clock budget
  (\`TT_IMAGE_HEAD_BUDGET_S\`, 10 s …)"

Neither occurrence has a marker, neither region is declared, and `thresholds.md`
is in no exempt list. The independent scan finds both; the guard cannot.

Gate 1 recorded this as a non-blocking wording note. It is raised to blocking
here because the batch now writes the sentence as the standing rule for every
future item, and because a concrete violation exists inside the very item that
retrofits the figure.

**Fix, either:** (a) narrow the bullet to "in any other document that describes
the item, inside the copy regions declared alongside it" and keep §4.54 as the
elaboration; or (b) declare `docs/thresholds.md` and the P4 paragraph as copy
regions for `4.53-image-head-budget.yml` and add
`M:image-head/production-default-s` beside both values.

---

## Non-blocking observations

**N1 — exact registration is still vacuous at zero.** `_REGISTERED` now holds
exact sizes, and adding or deleting a figure without editing it reddens (M12,
M13). But an empty declaration registered at `{figures: 0}` passes: I emptied
`4.54-measured-figures-one-home.yml`, registered it at zero, and got **22
passed** — ten parameterized cases simply vanish. The assertion message says a
drop "means a declaration stopped parsing rather than a figure having been
retired", but a parsed declaration with no figures is exactly such a drop. A
one-line `assert sizes["figures"] >= 1` closes it. Low risk as shipped: it takes
a deliberate two-file edit.

**N2 — the "specificity" test is a length floor.** `len(sup) >= 6` is the only
guard on a superseded spelling (`tests/…:218-221`). Two demonstrations:

- `seven ` (six characters) passes the test, then reddens on `docs/user-guide.md`,
  `LEARNINGS.md`, `TODO.md` and a dozen test files — the guard's own failure
  message ("short enough to match something unrelated in a repo-wide scan")
  describes exactly what it admitted.
- `five surfaces` — the spelling the author had to narrow by hand — passes the
  same test; it reddens only because `TODO.md:93` happens to contain it
  (measured: 1 failed). So the rule did not "keep it out"; the author did.

The comment at `4.54-measured-figures-one-home.yml:57-59` says "the specificity
rule is meant to keep out" these spellings. It cannot: both are well over six
characters. A test that would: assert the spelling has **zero** occurrences in
governed files outside declared regions at registration time — the property the
author checked by hand.

**N3 — the cost of B3's fix is a demonstrated escape.** `superseded` now lists
`across five surfaces` and `all five side by side`, not `five surfaces`. Writing
"the item was described on five surfaces, one of them canonical" into
`LEARNINGS.md` gives **32 passed**. The declaration says why (case folding made
the bare form collide with `TODO.md` P5.2), so this is a recorded trade, not
hidden — but §4.54:5490-5493 describes the catch as "unless the **value** it
states is one a declaration has registered as superseded". The value 5 *is*
registered; the scan matches strings, not values, and this spelling is not
caught. Either register `five surfaces` with a narrow allowance for the P5.2
line, or state the caveat in string terms.

**N4 — the 33/55/3 `how` cannot be re-run verbatim.** The declaration says the
§4.53 spec surface is bounded "as that file's `canonical` region". At
`7b5568c` that region's end anchor (`### 4.54 …`) did not exist; the run fails
with the end-anchor assertion. Bounded at the next `## ` heading the figures
reproduce exactly (33/55/3). The declaration's own header says "a figure whose
`how` cannot be re-run is an unreproducible figure" — one clause naming the
bound at that commit would make it true.

**N5 — two mutation-table rows understate their red sets.** "the declaration
emptied" names `test_the_declaration_parses`; measured: 3 failed (registered,
every-marker-names, parses). "a figure deleted" names registration + parses;
measured: 3 (the marker test is also red). Gate 1 noted the first, neither was
corrected. The Fails column is a measurement like any other.

**N6 — "three of those four numbers" points at the wrong four.** §4.54:5371
follows 11 / 33 / 55 / 3 with "published three of those four numbers wrongly".
The draft published 9, 33, 7 and "four or five places": three of *its* four were
wrong, one of *those* four was published. The count is right, the referent is
not; `LEARNINGS.md:336` gets it right ("three of its own four duplication
figures").

**N7 — docstring/code disagreement, carried.** The check's docstring says the
repo-wide scan "reads every tracked `.py` and `.md`"; `_governed_files` also
reads `.yml`/`.yaml`. Gate 2 noted it; unchanged.

**N8 — item 4's question: documenting the B2 gap or declaring the file?**
Documenting is accurate and the paragraph says the right thing. But the fix is
to declare `tests/test_measured_figures_have_one_home.py` as a copy region in
both declarations: it costs one entry each (and a `_REGISTERED` copies bump),
adds no markers today because the file quotes no figures, and turns "no figures
in this file" from a rule held by hand into the marker check. The file is the
one a future editor is most likely to touch when adding a case, which is exactly
where a hand-held rule fails. Documenting is the fallback, not the fix.

---

## What holds (so the next pass does not re-litigate it)

- The suite is green at HEAD and the guard's own 32 tests pass.
- Every one of the 13 claimed mutations reddens, with a green control, on copies
  that keep `.git`; the 13-of-32 anchor figure reproduces.
- The `.git`-less control fails loudly (7 failed), and §4.54 no longer publishes
  that number — the right call, since it moves with the declarations.
- §4.53's four headline figures (11/33/55/3) reproduce at `7b5568c`, including
  the "3 on all four" set named in the declaration.
- The 102/75 pending-file claim is exact for all 75 deleted paths, not just a
  sample: each added once, each deleted in a descendant commit.
- Case folding closed gate 2's capital-letter walk-past (M11), and the
  line-wrap walk-past (M7) stays closed.
- `_REGISTERED`'s move from floors to exact sizes closed gate 1's
  remove-a-declaration / remove-a-copy-region vacuities (M8, M9).
- No secrets, shell execution, eval/exec, pickle or SQL f-string injection in
  the added lines; no `api/` or `frontend/` file in the range.

## State

Gate 3 writes this file only. It made no change to the repo and ran no command
that moves files; all probes were on copies under
`~/.hermes/cache/scratch/`. `git status --porcelain` is empty apart from this
untracked report.
