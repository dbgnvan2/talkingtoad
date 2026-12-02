# QA Gate 31 — robots-rule cap / report discovery lines (2026-12-02)

**Verdict: REJECTED — documentation only. The code, the suite and the 223-cell
oracle are approved; no remaining finding is a hole an oracle leaves open.**

Gate 30's acceptance condition is met. The reachability sentence is gone, the
phantom arm is gone, the count is three, the combination case is disclosed as
unenumerated, and the three named arms are both unrendered (0 of 223, measured
here) and reachable (rendered here through the real `generate_pdf_report`).
What is not yet true is three published statements about the file: one in the
functional specification about which wrapper shapes the store emits, one in the
functional specification about whether any hole was ever in how an oracle
compared, and one new count in the test module's own history that adds to nine
while calling itself ten. None of them changes behaviour, hides a branch or
makes the dashboard or the PDF disagree with a site. The decision whether to
spend another round on them is the user's; the gate records that they are
wording, not coverage.

Range: `origin/main..HEAD`, 22 commits, `7571b206..7befa7f4`. Tree clean at
the start; every mutant and probe ran in `git archive HEAD` copies under
`/Users/davemini/.hermes/cache/scratch/gate31`. No stash, checkout, restore,
reset, clean or worktree was run.

---

## Paste-ready verdict for Claude Code

```
VERDICT: REJECTED — documentation only; no code change and no new test needed.

Range: origin/main..HEAD, 22 commits, 7571b206..7befa7f4 (HEAD 7befa7f4).
Code: APPROVED. api/routers/crawl.py unchanged since ee758ef, and
api/services/report_generator.py unchanged since 93c62f2; HEAD changes no file
under api/ (git diff ab0c07f..HEAD -- api/ is empty).
Suite: 6942 passed / 3 skipped / 2 deselected, exit 0; frontend 427/427 in 55
files; tests/test_report_discovery_lines_are_true.py 223 passed;
tests/test_rescan_shows_every_robots_directive.py 8 passed. Collection 223 =
72 + 72 + 73 (72 + guard) + 3 + 3.

Gate 30's acceptance condition is met: the "none is reachable" sentence and the
phantom `if performance and not offsite:` arm are gone, the count is three, and
the three arms are honestly stated as limits. Independently reproduced here:
each arm is 0 of 223 (a planted claim under it leaves 223 passing) and each
renders in its product state through the real generate_pdf_report. §4.49's
figures reproduce: 5/8 rescan-cap, 4/8 both-capped, 2/8 _preflight-only.

Three false statements remain, all documentation:
 1. docs/functional-specification.md:4813-4814 — "The other two — an empty dict
    and the key missing — are not produced by `get_summary`". The key-missing
    shape IS produced: sqlite_store.get_summary returns the bare `{}` for a job
    id it cannot find (api/services/sqlite_store.py:812-816), and the test
    file's own comment already says so
    (tests/test_report_discovery_lines_are_true.py:596-604). The grid does test
    it; the sentence is the stale half of round 9's correction.
 2. docs/functional-specification.md:4948-4949 — "Every hole in this sequence
    has been in what the oracle was pointed at, never in how it compared."
    Rounds 1, 2 and 6 are comparison holes in the table four lines above it
    (a set deduplicates; a pattern over two labels and two claim words), and the
    test docstring now says so. This is the W3 sentence surviving in the spec;
    the module docstring was corrected, this copy was not.
 3. tests/test_report_discovery_lines_are_true.py:161-164 — "Six of the ten
    holes were in what an oracle ran over; the other three -- rounds 1, 2 and
    6 -- were in how it compared". Six plus three is nine, and round 10 is
    neither a window nor a comparison defect: it was a false claim about
    reachability. Say "six of the nine oracle holes; the tenth round was a
    claim about reachability" (or equivalent).

If these three sentences are corrected, re-gate; nothing else is open. The user
may also accept them as-is, since none is a coverage claim and no behaviour
depends on them. Do not take up the next item until that choice is made.
```

---

## 1. What this gate verified

| Check | Command / artefact | Result |
|---|---|---|
| Tree state | `git status --porcelain=v1` | empty; read-only git only; mutants in a `git archive` copy |
| Range | `git rev-list --count 7571b20..HEAD` | 22, `7571b206..7befa7f4` |
| Code frozen since gate 30 | `git diff ab0c07f..HEAD -- api/` | empty |
| Full suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6942 passed, 3 skipped, 2 deselected in 321.12s** |
| Frontend | `cd frontend && npx vitest run` | **55 files / 427 tests passed** |
| Discovery + rescan | `pytest tests/test_report_discovery_lines_are_true.py tests/test_rescan_shows_every_robots_directive.py -q` | **231 passed in 21.74s** (223 + 8) |
| Collection split | `--collect-only -q` by class | 3 + 72 + 73 + 3 + 72; the 73 is 72 + the extractor guard |
| §4.50 code | `api/services/report_generator.py:967-971` | `_found = (_info or {}).get("found")`; `None` emits no line |
| §4.49 code | `api/routers/crawl.py:2558-2585`, `api/crawler/engine.py:616-630` | no slice on either path |
| Reachability citation 1 | `api/routers/crawl.py:3468`, `report_generator.py:1014` | `performance_failed = True` in the except; `if performance_failed:` branches on it |
| Reachability citation 2 | `api/services/page_priority.py:366`, `report_generator.py:1105` | `"is_stale": bool(age_days is not None and age_days > PERF_STALE_DAYS)`; `if performance.get("is_stale"):` |
| Reachability citation 3 | `api/models/job.py:118-120` | "Legacy audits saved before this field existed read back as None"; the field defaults to the current stamp |
| Static scan | added lines of `api/`, `tests/`, `frontend/src/` in the range | no matches for `os.system`, `shell=True`, `eval(`, `exec(`, `pickle`, secret prefixes/headers |
| thresholds / issue codes / help | `git diff --stat ... -- docs/thresholds.md docs/issue-codes.md frontend/src/data/issueHelp.js api/crawler/checkers/registry.py` | empty (unchanged) |
| Unpushed | `git rev-list --count origin/main..HEAD` | 22, all this batch |

### Independent mutation probes (scratch copy, file's present 223 tests)

Each was built by `git archive HEAD` into its own directory; the replacement
asserted its anchor occurred exactly once before writing.

| Mutant | Published / claimed | Measured here |
|---|---|---|
| a discovery claim planted under `if performance_failed:` | 0 of 223 | **223 passed, 0 red**; renders in the perf-failed state |
| the same under the not-stale arm (`if performance.get("is_stale") is False:`) | 0 of 223 | **223 passed, 0 red**; renders in the fresh-data state |
| the same in the absent-`scoring_model_version` arm (`else:`) | 0 of 223 | **223 passed, 0 red**; renders in the legacy-job state |
| control: every discovery line reads "found" | must redden | **46 failed, 177 passed** |
| §4.49 cap restored on the rescan path | 5 of 8 | **5 failed, 3 passed** |
| §4.49 both implementations capped | 4 of 8, parity green | **4 failed, 4 passed** |
| §4.49 `_preflight` capped alone | 2 of 8 | **2 failed, 6 passed** |

The render probes used the real `generate_pdf_report` and a job/summary of the
shape the product writes: `performance=None, performance_failed=True`; fresh
`performance` with `is_stale=False`; and `scoring_model_version=None`. Each
planted claim appeared only in its own state, never in the other two.

## 2. Findings

All three are false statements about the file or about the product's shape, not
about behaviour. None is a hole the oracle leaves open: the key-missing wrapper
shape is in the grid (`nokey`), the three arms are in the limits list, and the
oracles themselves are unchanged and green.

### F1 — the spec still says the store does not emit the key-missing shape

`docs/functional-specification.md:4812-4815`:

> "The other two — an empty dict and the key missing — are not produced by
> `get_summary`; they are included because this function takes a plain dict
> from any caller…"

`get_summary` returns `{}` when `get_job` is `None`
(`api/services/sqlite_store.py:812-816`), and that summary has neither discovery
key. The test file was corrected for exactly this in round 9
(`tests/test_report_discovery_lines_are_true.py:596-604`: "The key missing it
also produces…"). The grid's `nokey` shape is therefore a real store shape, not
only a defensive one. The spec understates the grid's closure and contradicts
the test it is describing.

### F2 — the spec still says no hole was in how an oracle compared

`docs/functional-specification.md:4948-4949`:

> "Every hole in this sequence has been in what the oracle was pointed at,
> never in how it compared."

The table immediately above it lists round 1 ("a set deduplicates"), round 2
("punctuation outside the label class; a claim word outside the two allowed")
and round 6 ("a pattern over two labels and two claim words"), all comparison
failures. The test module now states the same: rounds 1, 2 and 6 were in how it
compared (`tests/test_report_discovery_lines_are_true.py:161-164`). This is
gate 30's W3 sentence: the module-docstring copy was rewritten in 7befa7f, the
spec copy was not.

### F3 — the new history sentence accounts for nine of ten rounds

`tests/test_report_discovery_lines_are_true.py:160-164`:

> "All of them were green until the window and then the grid reached the state
> that renders them. Six of the ten holes were in what an oracle ran over; the
> other three -- rounds 1, 2 and 6 -- were in how it compared…"

Six plus three is nine. The ten rounds are: six window/arrival-shape holes
(3, 4, 5, 7, 8, 9), three comparison holes (1, 2, 6), and round 10, which was a
false claim about reachability — not an oracle hole in either sense. The
sentence was extended from "nine" to "ten" without extending the split; it
should either say nine, or name round 10's category.

## 3. Answers to the four questions

1. **Does the shipped code still do what §4.49 and §4.50 say?** Yes. The rescan
   path and `_preflight` both return all 40 directives of the fixture (8/8);
   the PDF prints "found" for `True`, "not found" for `False`, and nothing for
   `None`, `{}`, a missing key or the literal `None` (223/223). Neither code
   file has changed since gate 23/gate 30.

2. **Is every claim in the docstrings, §4.49/§4.50 and the P33 entry true?**
   No — three are not (F1-F3). Everything else this gate re-checked is true:
   the 223 count and its split, the 72-cell grid, the six wrapper shapes and
   the fault path, the three arms at 0 of 223 and their reachability, the
   limit list's three arms, the bullet-separator limit, the twenty-eight
   mutation count, §4.49's 8 tests and its 5/4/2 figures, and the P33 rule. The
   P33 entry itself no longer makes the "never in how it compared" claim.

3. **Is the limits list complete and honest?** Yes on both counts, for the
   function as it stands. Enumerating every condition in
   `_render_caveats_section` (lines 924-1122) against the two job shapes leaves
   three output-bearing arms no cell takes: `if performance_failed:`, the
   `is_stale`-false arm of Data sources, and the absent-`scoring_model_version`
   arm of the covered block. All three are named. The `_found is None` arm is
   rendered by the grid (every `null`/`nokey`/`emptydict`/literal-`None` cell);
   the other conditions each have both arms rendered by plain/rich. The
   combination case is recorded as having no known instance and no enumeration,
   which is honest; the `" - "` separator is recorded as a false-red risk. F1 is
   about the grid's provenance sentence, not about this list.

4. **Anything that would make the dashboard or the PDF disagree with the real
   state of a site?** Nothing introduced by this batch. The batch is
   documentation-only on top of code approved at gates 23 and 30. The two known
   asymmetries are pre-existing and documented: the panel still renders "No
   robots.txt found"/"No sitemap found" for `found: None` while the PDF is
   silent (TODO adjacent 44; `CategoryPanel.jsx:336,339,357` and 363,366,386),
   and a rescan row written before §4.49 still stores a capped list and prints
   its length as a count (§4.49's "forward-only" paragraph).

## 4. Non-blocking observations

1. **O1 — a historical sentence reads as present tense.** §4.50:4853-4858 says
   a `/scan-page` reader "can therefore be told 'XML sitemap: not found' about
   a fact nothing ever measured". The current PDF emits no line for `found:
   None`; the dashboard says "No sitemap found" (not the quoted PDF wording).
   The shape is real and the sentence is explaining round 3's premise, but the
   quoted claim is not producible by any current surface. Worth a tense or
   subject correction if the doc pass happens.
2. **O2 — F1's history.** Round 9's commit message says "Both false statements
   corrected: the key-missing wrapper shape IS produced by `get_summary`". The
   test file carries that correction; the spec does not. This is the same
   two-implementation drift the batch is otherwise about (P13), in prose.
3. **O3 — N3 is correctly parked.** The panel/PDF asymmetry for `found: None`
   is a change to an existing screen and is behind CLAUDE.md's explicit-
   instruction rule; TODO adjacent 44 records it with the right scope. Not a
   gate finding.
4. **O4 — N4 settled, not re-raised.** The dangling
   `docs/pending/2026-12-01_rescan-robots-rule-cap.md` pointer in the rescan
   test is provenance for a file that was never committed; gates 21 and 25
   adjudicated this class.

## 5. Workflow compliance

| Rule | State |
|---|---|
| Micro-spec then fold | §4.49 (4635) and §4.50 (4738) present in the functional specification |
| Pending files deleted | `2026-12-01_rescan-robots-rule-cap.md` and `2026-12-01_report-discovery-truthiness.md` are not in the tree (neither was committed) |
| `thresholds.md` | unchanged; no numeric bound added |
| Issue codes / `issueHelp.js` / registry | unchanged; parity tests green in the full suite |
| LEARNINGS / TODO / PLAN-V4.0 / CLAUDE.md | P33 present; TODO adjacent 44 added; both V4 rows present; CLAUDE.md P1-P33 |
| Tests for new behaviour | 223-test discovery file and 8-test rescan file, both in the suite |
| Unpushed | 22 commits, all this batch |
| Working tree | clean before; this gate adds only its own untracked file |

## 6. State after this gate

- **Code: APPROVED. Oracle: APPROVED. Documentation: REJECTED on F1-F3.**
- The acceptance condition gate 30 set is satisfied. The limits paragraph now
  tells the truth about the three arms' reachability, and the phantom arm is
  gone. The remaining defects are three false sentences, two of them stale
  corrections that never landed in the canonical spec.
- None is a hole an oracle leaves open: the grid covers the key-missing shape,
  the three arms are named and measured at 0 of 223, and the oracles are green.
  The user decides whether to spend a doc-only round on them or accept them;
  no behaviour and no test changes either way.
- The gate file is `docs/cycles/2026-12-02_robots-cap-gate31-qa-gate.md`,
  untracked and unpushed.
