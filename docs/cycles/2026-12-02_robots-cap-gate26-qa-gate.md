# QA Gate 26 — robots-rule cap / report discovery lines (2026-12-02)

**Verdict: REJECTED.** Code approved. Two published claims falsified.

Range: `origin/main..HEAD`, 12 commits, `ee758ef..2fa9b20`. Tree clean, 12 unpushed.

---

## Paste-ready verdict for Claude Code

```
VERDICT: REJECTED — do not take up the next item.

Range: origin/main..HEAD, 12 commits, ee758ef..2fa9b20.
Code: APPROVED. report_generator.py is unchanged since 93c62f2 and correct;
the one-expression fix is right and no code change is asked for.
Blocking: two published claims, both falsified in a `git archive HEAD` copy.

B1 — two of the twelve published figures belong to different mutations.
  "a claim printed outside the block in a mixed state 18 of 57": the mutant
  gate 25 defines as that (probe2.py M12, reproduced exactly) reddens 6, not 18.
  18 is the inside-block variant (12 block + 6 whole-document).
  "a present-None wrapper read as not found 33 of 57": gate 25's M11 (literal
  None wrapper) reddens 18. 33 is a different mutant that also repaints the
  dict {"found": None} shape (34 if {} is included too, 33 with {} excluded).
  Ten of the twelve figures reproduce exactly: 36, 20, 29, 25, 16, 25, 25, 15,
  24, 18.
  Fix: re-measure and republish at 57, or change the mutation descriptions to
  the ones actually measured. Do not move a denominator without re-running the
  numerator.

B2 — a false discovery claim outside the block still passes all 57.
  Mutant: after the omissions block, emit "- XML sitemap: present" whenever the
  sitemap wrapper is present and found is None. 57 passed. On the /scan-page
  summary the PDF says "XML sitemap: present" when nothing measured it — the
  P31 false positive §4.50 exists to prevent. A second mutant emits
  "- robots.txt (checked): found" when found is False: 57 passed, and the PDF
  says "robots.txt: not found" in the block and "found" after it.
  Cause: the whole-document oracle is a regex over
  (robots\.txt|XML sitemap): (not found|found). A claim in any other wording,
  outside the block, is invisible. The class docstring says "caught wherever it
  is false" and §4.50 says "sees a false claim wherever in the document it is
  printed". Both are wider than measured, and the limits list names only a
  third label and a duplicate.
  Fix: either widen the caveats-chapter oracle to compare bullets outside the
  block too (the block oracle's own mechanism, window extended), or delete
  "wherever" and add "a claim outside the block in wording the pattern does not
  match" to the limits. The first is what six rounds have been asking for.

Non-blocking:
  N1  tests/test_report_discovery_lines_are_true.py:22-24 still says "the whole
      3x3 of the values" — the grid is 5x5 = 25 cells. A stale sixth
      description.
  N2  :137 says "which is why the label-closure test below exists"; no such
      test exists at HEAD.
  N3  "two of the four mixed cells" (:343, §4.50:4841) is true only at value
      level; the grid has 12 mixed cells and M12 duplicates in 6. Say which.
  N4  "the five shapes each fact's wrapper can arrive in" — no sixth store
      shape found, but "key missing" is not produced by get_summary either and
      {} is tested but not in the grid. Say "can arrive in from get_summary".
  Gate 25's N2 and N3 are verified fixed: crawl.py cites §4.49; the TODO header
  says 43 and the section holds 43 items.

Evidence: 6776 passed / 3 skipped / 2 deselected (370.55s); vitest 427 passed
/ 55 files; 57/57 on the file; static scan clean; tree clean, 12 unpushed.
Gate file: docs/cycles/2026-12-02_robots-cap-gate26-qa-gate.md
Do not implement any pending spec until this batch is re-gated.
```

---

## Evidence

All commands run in this gate, from the repo root unless stated.

| # | Command | Output |
|---|---|---|
| 1 | `git log --oneline origin/main..HEAD \| wc -l` | `12` |
| 2 | `git status --short` | empty (clean tree) |
| 3 | `./venv/bin/python -m pytest tests/ -p no:cacheprovider -q` | `6776 passed, 3 skipped, 2 deselected, 22 warnings in 370.55s` |
| 4 | `./venv/bin/python -m pytest tests/test_report_discovery_lines_are_true.py -q` | `57 passed in 4.01s` |
| 5 | `cd frontend && npx vitest run` | `Test Files 55 passed (55)` / `Tests 427 passed (427)` / `48.97s` |
| 6 | `git diff --stat ee758ef..HEAD` | 13 files; **no** `.jsx`/`.js` changed (step 5 is a regression check, not a diff check) |
| 7 | added-line static scan over the range | no `os.system` / `shell=True` / `eval` / `exec` / `pickle` / secret patterns |
| 8 | `git diff --stat ee758ef..HEAD -- docs/thresholds.md api/crawler/checkers/registry.py frontend/src/data/issueHelp.js` | empty — no numeric bound and no issue code changed |
| 9 | `awk` count of `- [ ]` in TODO's Adjacent section | `43` — header says 43 |
| 10 | `ls docs/pending/` | robots-cap snippet absent (folded and deleted) |
| 11 | `grep -rn export_pdf_report` | router `crawl.py:3387` exists; §4.50 names the right function |

Full suite was run alone; `vitest` and the mutant runs started after it finished,
so the two wall-clock tests were not under load. Both passed.

## Mutation re-derivation (all in `git archive HEAD` copies)

Base: `git archive HEAD | tar -x -C ~/.hermes/cache/scratch/gate26/base`
(`HEAD = 2fa9b20`, 57-test file). Harness: `~/.hermes/cache/scratch/gate26/run26.py`.
No live file was edited; the live repo's `git status` was clean before and after.

| # | Mutation | Published | Measured | Match |
|---|---|---|---|---|
| 1 | original truthiness restored | 36 | 36 | yes |
| 2 | field read, wrapper guarded | 20 | 20 | yes |
| 3 | loop collapsed (sitemap reports robots) | 29 | 29 | yes |
| 4 | `llms.txt: found` unconditional | 25 | 25 | yes |
| 5 | every line twice | 16 | 16 | yes |
| 6 | punctuated third label | 25 | 25 | yes |
| 7 | `llms.txt: present` | 25 | 25 | yes |
| 8 | third line only when unmeasured | 15 | 15 | yes |
| 9 | either measured emits both | 24 | 24 | yes |
| 10 | `summary.get(key, {})` → AttributeError | 18 | 18 | yes |
| 11 | present-None wrapper read as "not found" | 33 | **18** | **no** |
| 12 | claim outside the block, mixed state | 18 | **6** | **no** |

Row 11 is gate 25's `probe2.py` M11 reproduced byte-for-byte (literal `None`
wrapper → `found = False`). Its red set is the 9 cells whose wrapper is the
literal `None`, in both oracles: `r-found+s-nowrapper`, `r-notfound+s-nowrapper`,
`r-null+s-nowrapper`, `r-nowrapper+s-*`, `r-nokey+s-nowrapper` — 18, not 33.

Row 12 is gate 25's `probe2.py` M12 reproduced byte-for-byte (the line placed
after the omissions block, when exactly one fact is `None`). Its red set is the
6 cells with robots measured and sitemap unmeasured — `r-found+s-{null,nowrapper,nokey}`
and `r-notfound+s-{null,nowrapper,nokey}`. The reverse 6 mixed cells print a
claim identical to the true one and are green. 6, not 18.

What the published numbers actually measure, tested to be sure:

| Probe | Construction | Red |
|---|---|---|
| M15 | same mixed-state claim appended to `covered` (i.e. **inside** the block) | **18** — 12 block + 6 whole-document |
| M16 | dict-`found: None` **and** literal `None` read as not found (`{}` too) | 34 |
| M17 | dict-`found: None` only read as not found | 20 |
| M18 | dict-`found: None` and literal `None` read as not found, `{}` left unmeasured | **33** |
| M19 | "XML sitemap: not found" outside the block whenever the sitemap is unmeasured (not only mixed) | **18** |

So 18 is the inside-block mutant (M15) or the any-unmeasured mutant (M19), and
33 is M18 — a mutant that also repaints the dict-`found: None` shape and was not
the one any round produced. This is the repo's own gate-8 lesson: an equal count
is not an equal mutation. The table's prose names mutations whose measured
counts are 18 and 6.

## What the new hole is (B2)

Two mutants, each 57/57 green in a HEAD copy, each a false discovery line the
reader can see:

```
# M13 — after the omissions block
_s_found = (summary.get("sitemap") or {}).get("found")
if "sitemap" in summary and _s_found is None:
    _para("- XML sitemap: present", gap=1)
```

Rendered on the `/scan-page` summary (`robots_txt` measured, `sitemap` is the
literal `None`), HEAD and M13's caveats text:

```
HEAD: ... Systemic Defects and Site Hygiene were omitted: ... What this audit did not check
M13:  ... Systemic Defects and Site Hygiene were omitted: ... - XML sitemap: present
      What this audit did not check
```

The reader of a single-page scan is told the sitemap is *present* when nothing
looked — the P31 false positive §4.50 exists to prevent, one wording over.

```
# M14 — after the omissions block
if (summary.get("robots_txt") or {}).get("found") is False:
    _para("- robots.txt (checked): found", gap=1)
```

On a summary with `robots_txt: {"found": False}` the same PDF says

```
... robots.txt: not found ... (block) ...
... - robots.txt (checked): found ... (after the omissions list)
```

a self-contradiction inside one document, 57/57 green.

Why both pass: the whole-document oracle is

```python
_LINE = re.compile(r"(robots\.txt|XML sitemap): (not found|found)")
```

It catches a false claim printed anywhere **if the claim is spelled one of those
two ways**. The block oracle catches any wording, but only between "What this
audit covered" and "Sections omitted from this report". Placement crossed with
wording is the one corner neither holds, and it is exactly the round-2 escape
("a claim word outside the two allowed") transposed out of the window. The
stated limits name a third *label* and a duplicate; they do not name this.

The sentences this falsifies:

- `tests/test_report_discovery_lines_are_true.py:335` — "These cases run the
  whole-document oracle over all 25 cells, so a claim outside the block is
  caught wherever it is false."
- `docs/functional-specification.md:4795-4797` — "a **whole-document**
  comparison ... which sees a false claim wherever in the document it is
  printed."
- `docs/functional-specification.md:4835-4843` — "Those limits are:" followed by
  a list that omits this case (a closed enumeration short by one, the same shape
  gate 25's N1 flagged).

## (i) Sentences still wider than measured

Besides B2 above:

- **N1** — test file lines 22-24: "`TestTheCoveredBlockHoldsExactlyTheseBullets`
  renders the whole 3x3 of the values the two facts can hold rather than a chosen
  sample of it." The grid has been 5x5 = 25 cells since this commit; the 3x3 is
  the round-4 grid. This is a present-tense description in the file that claims
  to have stopped describing its own boundary, and it describes a grid that no
  longer exists. It understates rather than overstates, so it is not the basis
  of the rejection, but it is a sixth wrong description and should not survive
  the next touch.
- **N2** — test file line 137: "It is closed over the two labels and
  deduplicates, which is why the label-closure test below exists." There is no
  label-closure test at HEAD; `grep` finds no test whose name mentions a label.
  The block oracle is what covers other labels, and it is not "below" in that
  sense.
- **N3** — "Two of the four mixed cells" (test :343, §4.50:4841). True at the
  value level (T/None, F/None, None/T, None/F) but the grid is over wrappers:
  there are 12 mixed cells, and M12 duplicates in 6 of them. The sentence
  understates the blind spot and conflicts with "25 cells" two lines away.

## (ii) Is there a sixth wrapper shape?

No sixth shape within `get_summary`'s contract. It emits either the literal
`None` (initialised, left on the caught-error path) or a dict whose `found` is
`bool(...)`/`None`; `bool()` rules out `0/1/""`, so True/False/None are the only
field values. Crossed with "key absent" that is the five the grid uses.

Two caveats on the sentence, neither a sixth store shape:

- "Key missing" is not produced by `get_summary` either (it always writes both
  keys; `{}` is returned only when the job is gone, in which case no PDF is
  generated). The grid is therefore a defensive superset, which is fine, but
  "the shapes each wrapper can arrive in" should say "from `get_summary`".
- `{}` is a wrapper shape the file itself exercises
  (`test_an_empty_wrapper_is_not_measured_either`) and it is **not** in the
  grid. It is covered there by that named test — a mutant that reads it as a
  finding reddens it (measured: M17, `test_an_empty_wrapper...` red) — but the
  claim that both oracles run over every wrapper shape is true only if `{}`
  cannot arrive. It cannot, from this store.

## (iii) A change wrong for the reader that passes all 57

Yes — B2. Both M13 and M14 above are false discovery lines, rendered, and 57/57
green. The concrete /scan-page case: "XML sitemap: present" for a fact the scan
never measured.

## Gate 25 N-items

- N2 fixed: `api/routers/crawl.py` now cites §4.49, not the deleted pending
  snippet (`git show 2fa9b20 -- api/routers/crawl.py`).
- N3 fixed: TODO's Adjacent header says 43 and the section holds 43 items; the
  wall-clock test item is present with the two test ids and "neither file is in
  this batch's range".

## Compliance

- Micro-spec: gate-driven fix, waiver applies; no new behaviour beyond the gate
  findings. No pending spec open. `docs/pending/` robots-cap snippet deleted at
  the fold.
- Protected files: §4.50 was updated at completion; `docs/thresholds.md`
  unchanged (no numeric bound changed). Correct.
- Issue codes: no registry change, so no `issue-codes.md` / `issueHelp.js` work.
- WordPress safety: no WP-touching code in the range.
- GUI: no frontend file in the range.
- Static scan: clean on added lines.

## State

REJECTED on B1 and B2. Code (the one-expression fix, and the §4.49 cap deletion
before it) is approved and needs no edit. Two figures must be re-measured and
republished at 57, and the placement × wording gap must either be closed or
stated as a limit. 12 commits remain unpushed. Do not start the next item until
this batch is re-gated.
