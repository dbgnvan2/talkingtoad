---
status: proposal
phase: 9 (adjacent, found by the third QA gate)
date: 2026-11-30
---

# A robots.txt with a UTF-8 BOM is parsed as if it had no rules

## 1. The defect

`api/crawler/robots.py:_parse_robots()` splits robots.txt into lines and reads
each directive with `field, _, value = stripped.partition(":")`. A leading
UTF-8 BOM survives `.strip()` — `U+FEFF` is a format character, not whitespace
— so on the **first line** the field name becomes `\ufeffuser-agent`, which
matches nothing.

Measured, 2026-11-30, with `CRAWLER_AGENT = NonprofitCrawler`:

| robots.txt | `/wp-admin/` blocked | crawl-delay | sitemaps found |
|---|---|---|---|
| `User-agent: *\nDisallow: /wp-admin/\nCrawl-delay: 2\nSitemap: …` | **yes** | 2.0 | 1 |
| the same, with a leading BOM | **no** | **None** | 1 |

Two consequences, both outward-facing:

1. **We crawl pages the site disallowed.** `RobotFileParser` never sees a
   `User-agent` line, so no group is created and `can_fetch()` returns True for
   everything. The project's own rule is that robots.txt is always checked
   before a crawl; against a BOM'd file it is checked and found empty.
2. **We ignore the site's requested crawl delay.** `in_relevant_section` is
   never set, so `Crawl-delay` is skipped and the crawl falls back to the
   default spacing — we hit the site faster than it asked.

`Sitemap:` still works, because it is read regardless of section and is
usually not the first line.

This is the same root cause as gate finding D4, which was fixed in the display
filter (`docs/functional-specification.md` §4.45). That fix changed what the
dashboard *shows*. This one changes what the crawler *does*, which is why it is
specified separately rather than swept into the same diff.

## 1b. A second defect in the same function: a comment ends the group

Found while writing the filter test for the BOM fix. `_parse_robots` resets its
group state on **any** blank or comment line:

```python
if not stripped or stripped.startswith("#"):
    current_agents = []
    in_relevant_section = False
    continue
```

`Crawl-delay` is only read when `in_relevant_section` is true, so a comment
between the `User-agent` line and the `Crawl-delay` line drops the delay.
Measured 2026-11-30:

| robots.txt | `crawl_delay` parsed |
|---|---|
| `User-agent: *` / `Disallow: /x/` / `Crawl-delay: 10` | **10.0** |
| the same with `# housekeeping` before the delay | **None** |
| the same with a blank line before the delay | **None** |
| comment, then `User-agent: *` repeated, then the delay | 10.0 |

A comment must not delimit a group. Comments are ignored entirely in both the
original robots.txt convention and Google's current specification; only
`User-agent` lines start a new group. The real-world shape this breaks is
ordinary:

```
User-agent: *
Disallow: /wp-admin/

# Please crawl gently
Crawl-delay: 10
```

We ignore that delay and crawl at our own default spacing.

The blank-line case is arguable: the 1994 convention separated records with
blank lines, and treating a blank line as a separator is the conservative
reading of that. Google's current specification ignores blank lines. This spec
proposes fixing the **comment** case, which is unambiguous, and leaving blank
lines as they are unless the user wants the modern reading — a behaviour choice
rather than a defect.

Same consequence as section 1: we crawl a site faster than it asked.

## 2. Why it is not already covered

`tests/test_robots.py` covers Disallow rules, wildcards and crawl-delay, all
with clean fixtures. No fixture carries a BOM. The class was known in this
repo — `engine.py:719` strips one for llms.txt with a comment naming the
generators that emit one — and was applied to neither robots path.

## 3. Proposed fix

One line at the top of `_parse_robots`, before either pass over the text:

```python
text = text.lstrip("\ufeff")
```

And for section 1b, stop treating a comment as a group separator -- skip it
without clearing the group state, while leaving the blank-line behaviour alone:

```python
if stripped.startswith("#"):
    continue            # a comment is not a record separator
if not stripped:
    current_agents = []
    in_relevant_section = False
    continue
```

Strip once at the start of the document, not per line: a BOM is only a BOM as
the first bytes of a file, and a `U+FEFF` elsewhere is a zero-width no-break
space that the site author put there on purpose.

Also fix the second implementation at `api/routers/crawl.py:2560-2564`, which
filters the same text with `line.startswith("#")` and no `.strip()` at all, so
an indented comment is shown as a directive there regardless of any BOM. That
divergence is already carried as `TODO.md` Adjacent 15 (P13 plus a silent
truncation to ten rules); this spec fixes only the BOM and the missing
`.strip()`, and leaves the truncation decision where it is.

## 4. Acceptance criteria

| # | Criterion | Test |
|---|---|---|
| 1 | A BOM'd robots.txt blocks the same paths as the identical file without one | `test_bom_robots_blocks_the_same_paths` |
| 2 | A BOM'd robots.txt yields the same crawl-delay | `test_bom_robots_keeps_crawl_delay` |
| 3 | A BOM'd robots.txt yields the same sitemap list | `test_bom_robots_keeps_sitemaps` |
| 4 | Removing the strip turns 1-3 red | mutation, recorded in the cycle file |
| 5 | A `U+FEFF` that is not leading is left alone | `test_a_non_leading_feff_is_not_stripped` |
| 6 | The rescan path trims whitespace before testing for a comment | `test_rescan_does_not_show_an_indented_comment_as_a_rule` |
| 7 | A comment between `User-agent` and `Crawl-delay` does not drop the delay | `test_a_comment_does_not_end_the_group` |
| 8 | A `User-agent` line still starts a new group | `test_a_user_agent_line_starts_a_new_group` |

Criterion 5 is the adversarial case: a fix written as a global
`text.replace("\ufeff", "")` would pass 1-3 and corrupt a directive containing
a deliberate zero-width space.

## 5. Scope

- No new issue codes, so no `_CATALOGUE` / `issueHelp.js` / `issue-codes.md`
  change.
- No new endpoint, so the API-contract table is empty.
- No numeric bounds, so no `docs/thresholds.md` change.
- No GUI change.
- Does **not** resolve `TODO.md` Adjacent 15's truncation question, which is a
  product decision.
