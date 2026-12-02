---
status: pending approval
found: 2026-12-01, while measuring the rescan robots-rule cap
---

# The PDF reports robots.txt and the sitemap as found on every audit

## 1. The defect

`api/services/report_generator.py:952-957`, in the Scope, Method and Caveats
chapter:

```python
robots = summary.get("robots_txt")
if robots is not None:
    covered.append(f"robots.txt: {'found' if robots else 'not found'}")
sitemap = summary.get("sitemap")
if sitemap is not None:
    covered.append(f"XML sitemap: {'found' if sitemap else 'not found'}")
```

`robots` is not a boolean. `SQLiteJobStore.get_summary`
(`api/services/sqlite_store.py:899-907`) builds it as

```python
robots_info = {"found": bool(row[0]) if row[0] is not None else None,
               "rules": json.loads(row[1]) if row[1] else []}
```

A dict with keys is always truthy, so the conditional never reaches its
`'not found'` branch. The same applies to `sitemap`, built two lines below.

Measured, with a summary whose `found` is `False` on both:

```
robots.txt: found
XML sitemap: found
```

## 2. What the reader is told

Two wrong claims, in the chapter whose stated job is to say what the audit
covered:

- **A site with no robots.txt and no sitemap.** The PDF asserts both exist.
  `CategoryPanel.jsx:384-387` renders "No robots.txt found" for the same job
  from the same summary, so the report contradicts the dashboard about a fact
  about the reader's site. Worse than a silent drop: the operator may be
  reading the PDF to a board.
- **An audit crawled before the column existed**, where `found` is `None`.
  "Not measured" is reported as "found" — P31, absence presented as a
  measurement. The `if ... is not None` guard was written to catch exactly
  this case and is defeated by the same truthiness error, because the thing
  tested for `None` is the wrapper, not the value.

A sitemap claim is the more consequential of the two: a nonprofit told its
sitemap was found has no reason to go and create one.

## 3. The fix

Read the field, not the wrapper, and keep "not measured" distinct from
"not found":

```python
for label, info in (("robots.txt", summary.get("robots_txt")),
                    ("XML sitemap", summary.get("sitemap"))):
    found = (info or {}).get("found")
    if found is not None:
        covered.append(f"{label}: {'found' if found else 'not found'}")
```

`found is None` emits no line at all, which is what the original guard was
reaching for: an audit that never recorded the fact says nothing about it
rather than guessing. Both labels go through one expression, so the next
discovery fact added cannot acquire the same bug independently (P5 — fix the
class, not the instance).

## 4. Tests

In `tests/test_report_discovery_lines_are_true.py`.

1. `found: False` on both produces "robots.txt: not found" and "XML sitemap:
   not found" in the rendered PDF text. Reddens on today's code.
2. `found: True` on both still produces "found" — so the fix cannot be a
   constant that flipped the bug over.
3. `found: None` produces **neither** line, and in particular not "not found":
   a fact nobody measured is not a negative finding.
4. One `True` and one `False` in the same summary produce one of each, which
   is the case a shared loop could collapse.
5. Adversarial: a summary whose `robots_txt` is `{}` — the empty dict that
   truthiness would read as "not found" and `.get("found")` reads as "not
   measured". Asserts the latter, so the test states which reading is
   intended rather than inheriting whichever the code happens to do.

Assertions are against text extracted from the generated PDF, not against the
`covered` list, because the list is a local — the claim being guarded is what
the reader sees.

## 5. Adjacent, not in this change

The Excel export carries no discovery lines at all. Whether robots.txt and
sitemap status belongs on an export surface that currently omits it is a P25
question about what the workbook should contain, not a correction of a false
statement, and needs its own decision. Recorded in `TODO.md`.
