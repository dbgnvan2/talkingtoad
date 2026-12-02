# QA Gate 32 — robots-rule cap / report discovery lines (2026-12-02)

**Verdict: APPROVED.** The three sentences gate 31 rejected are corrected and
true. The shipped code is unchanged and still does what §4.49 and §4.50 say.
No remaining finding is a hole an oracle leaves open; the only residuals are
wording — one line citation that stops two lines short of the `return {}` it
names, and three notes that are partial or ambiguous rather than false.

Range: `origin/main..HEAD`, 24 commits, `7571b206..a8818ccc`. Tree clean at the
start; the only change this gate makes is its own untracked file. Every mutant
and probe ran in a `git archive HEAD` copy under
`/Users/davemini/.hermes/cache/scratch/gate32`. No stash, checkout, restore,
reset, clean or worktree was run.

---

## Paste-ready verdict for Claude Code

```
VERDICT: APPROVED — gate 31's three sentences are corrected and true; no code
change and no new test needed.

Range: origin/main..HEAD, 24 commits, 7571b206..a8818ccc (HEAD a8818ccc).
Code: APPROVED. api/routers/crawl.py unchanged since ee758ef and
api/services/report_generator.py unchanged since 93c62f2; the same blob hashes
hold at ab0c07f and HEAD, so HEAD changes no file under api/.
Suite: 6942 passed / 3 skipped / 2 deselected, exit 0 (370.93s); frontend
55 files / 427 tests passed; tests/test_report_discovery_lines_are_true.py
223 passed in 21.27s; tests/test_rescan_shows_every_robots_directive.py 8
passed. Collection 223 = 3 + 3 + 72 + 73 (72 + guard) + 72.

The three corrections were read against the code and probed:
 1. get_summary("unknown id") returns {} (probed: sqlite_store.py:814-818),
    and the store never puts an empty dict in one key's place; the grid's
    nokey shape is therefore a real store shape and emptydict is the only
    defensive one. TRUE.
 2. Six rounds found a hole in what the oracle was pointed at (3, 4, 5, 7, 8,
    9), rounds 1, 2 and 6 in how it compared, round 10 neither — the split the
    round table four lines above it shows, and the one in LEARNINGS P33. TRUE.
 3. The test docstring now accounts for all ten rounds instead of nine. TRUE.

Behaviour re-measured here, all in git archive copies:
  §4.49: 5/8 rescan-cap, 4/8 both-capped, 2/8 _preflight-only, 6/8 rescan
         filter keeping every line, 5/8 both filters, 5/8 cap moved into
         get_summary — all six published figures exact.
  §4.50: the three unrendered arms are still 0 of 223 (223 passed each), and
         the control third line reddens 72. False/True/None/{}/missing/literal
         None render exactly as §4.50 says; the three reachable arms render
         through the real generate_pdf_report from product states.

Non-blocking, wording only:
 N1 — docs/functional-specification.md:4814 cites
      api/services/sqlite_store.py:812-816 for the bare `{}`. The return is at
      818 (the function starts at 814). The claim is true; the range is two
      lines short. Fix the range at the next touch.
 N2 — round 10's sentence in both files names the reachability claim; the
      round table row also names the phantom arm and the combination count.
      Partial, not false: "what was wrong was X" does not say "only X".
 N3 — the class docstring's "all three were holes in the WINDOW rather than in
      the comparison" is true of this class's equality test, which was never
      the hole; round 6's hole was in the previous oracle's pattern. Ambiguous
      subject, not a coverage claim.
 N4 — §4.50:4861 quotes "XML sitemap: not found" as what a /scan-page reader
      is told; no current surface emits that string (the panel says "No
      sitemap found"). Gate 31's O1, carried unchanged; the round was scoped
      to the three sentences, and the shape it explains is real.

No remaining finding is a hole an oracle leaves open. Nothing here changes what
the dashboard or the PDF renders. The next item may be taken up; no pending
spec is part of this batch.
```

---

## 1. What this gate verified

| Check | Command / artefact | Result |
|---|---|---|
| Tree state | `git status --porcelain=v1` | clean before; only `docs/cycles/2026-12-02_robots-cap-gate32-qa-gate.md` after |
| Range | `git rev-list --count 7571b20..HEAD` | **24**, `7571b206..a8818ccc`, `origin/main` = `7571b20` |
| HEAD's own diff | `git show --stat HEAD` | 2 files: `docs/functional-specification.md`, `tests/test_report_discovery_lines_are_true.py`; 19 +, 10 − |
| Code frozen | `git rev-parse <c>:api/...` at `ab0c07f`, HEAD | identical blobs: crawl.py `0a39b78`, report_generator.py `a5ce18e` |
| Code history | `git log 7571b20..HEAD -- api/` | crawl.py last touched `ee758ef`, report_generator.py `93c62f2` |
| Full suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6942 passed, 3 skipped, 2 deselected in 370.93s**, exit 0 |
| Frontend | `cd frontend && npx vitest run` | **55 files / 427 tests passed**, 8.40s |
| Discovery file | `--collect-only -q` by class | **223** = 3 + 3 + 72 + 73 (72 + guard) + 72 |
| Rescan file | same file, `-q` | **8 passed** |
| §4.50 code | `report_generator.py:967-971` | `_found = (_info or {}).get("found")`; `if _found is not None`; `None` emits no line |
| §4.49 code | `crawl.py:2567-2585`, `engine.py:625-630` | no slice on either path; both filters keep every non-blank non-comment line |
| Store shape | in-process `SQLiteJobStore(":memory:").get_summary("no-such-job")` | **`{}`** |
| Other report tests | grep `robots_txt\|\"sitemap\"` over files calling `generate_pdf_report` | only the discovery file sets either key; `test_pdf_section_builders.py` = **55 collected**, neither key |
| Panel wording | `CategoryPanel.jsx:375,377` | `{data.summary.robots_txt.rules.length} rules`; `<pre ... max-h-48 overflow-y-auto>` |
| Hidden drift | `git diff --stat 7571b20..HEAD -- docs/thresholds.md docs/issue-codes.md frontend/src/data/issueHelp.js api/crawler/checkers/registry.py` | empty (unchanged) |
| Static scan | added lines of `api/`, `tests/`, `frontend/src/` in the range | no `os.system`, `shell=True`, `eval(`, `exec(`, `pickle`, secret prefixes/headers |
| Removed claims | grep the old "never in how it compared" / "not produced by get_summary" / "Six of the ten holes" | none left outside `docs/cycles/` |

### PDF / store probes (archive copy, real code paths)

```
get_summary(unknown id) -> {}
both False     : robots.txt: not found, XML sitemap: not found
both None      : (no lines)
empty dicts    : (no lines)
keys missing   : (no lines)
wrappers None  : (no lines)
perf_failed arm renders tooling wording: True   (and the no-data wording absent: True)
fresh data: Data sources present: True; staleness line present: False
default job scoring model bullet: True; covered block present: True
legacy job scoring model bullet: False; covered block present: True
```

### Mutation probes (all in `git archive HEAD` copies; anchors asserted unique)

| Mutant | Published / claimed | Measured here |
|---|---|---|
| §4.49 cap restored on the rescan path | 5 of 8 | **5 failed, 3 passed** |
| §4.49 both implementations capped | 4 of 8 (parity green) | **4 failed, 4 passed** |
| §4.49 `_preflight` capped alone | 2 of 8 | **2 failed, 6 passed** |
| §4.49 rescan filter keeping every line | 6 of 8 | **6 failed, 2 passed** |
| §4.49 both filters keeping every line | 5 of 8 (parity green) | **5 failed, 3 passed** |
| §4.49 cap moved into `get_summary` | 5 of 8 | **5 failed, 3 passed** |
| a claim under `if performance_failed:` | 0 of 223 | **223 passed, 0 red** |
| a claim on the not-stale arm of Data sources | 0 of 223 | **223 passed, 0 red** |
| a claim on the absent-`scoring_model_version` arm | 0 of 223 | **223 passed, 0 red** |
| control: unconditional `llms.txt: found` | 72 of 223 | **72 failed, 151 passed** |

The remaining §4.50 figures (the other 24 rows) were not re-run here: the code
and the 223 tests are byte-identical to `ab0c07f`, and gates 29-31 reproduced
all of them at that scope. This gate re-ran the three arms, the control, and
all six §4.49 rows, and reproduced the two collection counts.

## 2. The three corrections, sentence by sentence

### 2.1 §4.50 — which wrapper shapes the store emits

`docs/functional-specification.md:4807-4819` now says `get_summary` returns a
bare `{}` for a job id it cannot find, that both keys are absent in it, and
that an empty dict in one key's place is the only shape no store path emits.
All three hold:

- the probe above returns `{}` for an unknown id (`sqlite_store.py:814-818`);
- the normal path always writes both keys (`sqlite_store.py:950-951`), each as
  either `None` or `{"found": ..., "rules"/"url"/"url_count": ...}`; the fault
  path leaves both wrappers at `None` and still writes both keys;
- there is one store in the tree (`SQLiteJobStore`; the Redis implementation
  was deleted, `job_store.py` says so), so "no store path" has one subject.

### 2.2 The history split

`docs/functional-specification.md:4952-4956` and
`tests/test_report_discovery_lines_are_true.py:161-166` now say six rounds
found a hole in what the oracle was pointed at, rounds 1, 2 and 6 in how it
compared, and round 10 neither. The round table four lines above lists exactly
that: 3, 4, 5, 7, 8, 9 are arrival-shape/window holes; 1, 2, 6 are the set,
the label pattern and the two-label/two-claim-word pattern; 10 is the
reachability claim. LEARNINGS P33's numbered list gives the same split, and the
old universal sentence ("never in how it compared") is gone from both files.

### 2.3 The arithmetic

The test docstring no longer says "six of the ten ... the other three". It says
six found a hole in what an oracle ran over, three in how it compared, and
round 10 found no oracle hole at all — six plus three plus one is ten, and
round 10's defect is named as a claim about reachability, which is what gate 30
found. The same wording is in the spec.

## 3. Answers to the four questions

1. **Are those three sentences now true, and did the corrections introduce no
   new false statement?** Yes, with one pointer inaccuracy: the new citation
   `api/services/sqlite_store.py:812-816` stops at the `get_job` call; the
   `if job is None: return {}` is at 817-818. The claim is true and was probed;
   the range is imprecise. Nothing else new is false.

2. **Is every other claim still true?** Every claim this gate re-checked is:
   the 223 count and its split, the six wrapper shapes and the fault path, the
   three arms at 0 of 223 and their reachability, §4.49's six figures and its
   8 tests, the 28-mutant roster, the `_VOLATILE`/`_FOOTER`/`" - "` limits,
   the 55-case `test_pdf_section_builders` silence, and the P33 entry's
   description of the grid and the mutation figures. The residuals are the
   four wording notes in the paste block, none a claim about behaviour or
   coverage.

3. **Does the shipped code still do what §4.49 and §4.50 say?** Yes. The
   rescan path and `_preflight` both return all 40 directives (8/8 and the six
   mutation figures above); the PDF prints "found"/"not found" from `found` and
   nothing for `None`, `{}`, a missing key or the literal `None` (probe +
   223/223); the three unrendered arms render from product states and carry no
   cell.

4. **Anything that would make the dashboard or the PDF disagree with the real
   state of a crawled site?** Nothing introduced by this batch. HEAD is
   documentation-only on top of code approved at gates 23, 30 and 31. Two
   pre-existing, documented asymmetries remain, both outside this batch:
   the panel still prints "No robots.txt found"/"No sitemap found" for
   `found: None` where the PDF is silent (TODO.md:899; a GUI change behind
   the explicit-instruction rule), and a rescan row written before §4.49 still
   stores a capped list and prints its length as a count (§4.49's
   "forward-only" paragraph).

## 4. Non-blocking observations

1. **N1 — the new line range is two lines short.** The spec cites
   `api/services/sqlite_store.py:812-816`; `return {}` is at 818 and the
   function starts at 814. One-line doc fix; the claim is independently
   true and was probed. This is the only inaccuracy introduced this round.
2. **N2 — round 10 is summarized by one of its three defects.** Both new
   sentences name the reachability claim; the table row also names the phantom
   `if performance and not offsite:` arm and the combination counted as an arm.
   "What was wrong was the claim…" is partial, not false; the full list is ten
   lines above.
3. **N3 — "all three were holes in the WINDOW rather than in the comparison"**
   (test class docstring, 682) is true of that class's equality test, which was
   never the failing part; round 6's hole was in the previous oracle's pattern.
   The sentence's subject is the class, so it has a true reading; it reads
   awkwardly next to "round 6 found one in how it compared". Wording.
4. **N4 — the quoted discovery-line wording (gate 31's O1) is unchanged.**
   §4.50:4861 says a `/scan-page` reader "can therefore be told 'XML sitemap:
   not found'"; the panel says "No sitemap found" and the PDF says nothing.
   The substance (a reader is told an unmeasured sitemap was not found) is true
   of the panel; the exact string is not emitted by any surface. Gate 31
   carried this as non-blocking and this round was scoped to its three
   findings, so it stays a wording note.

## 5. Workflow compliance

| Rule | State |
|---|---|
| Micro-spec then fold | §4.49 (4635) and §4.50 (4738) present; gate 31's three findings applied in `a8818cc`; nothing else changed in that commit |
| Pending files | no pending file belongs to this batch; the fold's snippets were never committed and are absent |
| `thresholds.md` | unchanged; no numeric bound added |
| Issue codes / `issueHelp.js` / registry | unchanged; parity tests green in the full suite |
| LEARNINGS / TODO / PLAN-V4.0 / CLAUDE.md | P33 present with the same ten-round split; the panel/PDF TODO item at 899 and the V4 rows present; CLAUDE.md P1-P33 |
| Tests for new behaviour | 223-test discovery file and 8-test rescan file, both in the suite |
| Unpushed | 24 commits, all this batch |
| Working tree | clean before; this gate adds only its own untracked file |

## 6. State after this gate

- **Code: APPROVED. Oracle: APPROVED. Documentation: APPROVED**, with N1 as a
  one-line citation fix at the next touch.
- Gate 31's acceptance condition is met: the three sentences it named are
  corrected and are true; no new false claim about behaviour, coverage or the
  product was introduced.
- Nothing remaining is a hole an oracle leaves open. The residuals are wording:
  a line range two lines short, a partial round-10 summary, and an ambiguous
  class-docstring sentence.
- The next item may be taken up. No pending spec is part of this batch.
- The gate file is `docs/cycles/2026-12-02_robots-cap-gate32-qa-gate.md`,
  untracked and unpushed.
