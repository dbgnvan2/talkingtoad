---
status: pending
date: 2026-11-29
found_during: Phase 7 (dead UI contracts) of the dashboard-accuracy remediation
---

# Two stat tiles on the Orphaned Images tab report numbers the response cannot support

## 1. What is wrong

`OrphanedImagesPanel.jsx` renders a three-tile stats bar: **Total WP Media**,
**Orphaned**, **In Use**. Only the middle one is real.

```jsx
Total WP Media: {data.orphaned?.length + (data.count - (data.orphaned?.length || 0)) || data.count}
Orphaned:       {data.count}
In Use:         {(data.orphaned?.length + (data.count - (data.orphaned?.length || 0)) || 0) - data.count}
```

`GET /api/fixes/orphaned-media/{job_id}` returns `{orphaned, count, coverage}`.
There is no library total in it. So the first expression reduces to
`len + (count - len)` = **`count`**, and the third to **`0`**:

| Tile | Shows | Should show |
|---|---|---|
| Total WP Media | the orphan count | size of the WP Media Library |
| Orphaned | the orphan count ✓ | ✓ |
| In Use | `0`, always | total − orphaned |

Until Phase 7 the expressions read `data.orphaned_media`, a key the endpoint has
never returned. Undefined arithmetic made **In Use** render a *negative* number
(`0 - count`). Phase 7 corrected the key, which removed the negative. It did not
and could not make these two tiles true, because the number they need is not in
the response.

This is **P31** — absence presented as measurement. An operator reading this tab
is told their media library contains exactly as many images as are unused, and
that none are in use. On a library of 400 images with 7 orphans it reads
"Total WP Media 7 / Orphaned 7 / In Use 0".

## 2. Why this is a separate item

Phase 7's approved scope (§9 of `2026-11-28_dashboard-accuracy-remediation.md`)
is three request/response key mismatches. This is a fourth defect, found while
fixing 7.3, and the fix changes **how data is displayed**, which `CLAUDE.md`
reserves for the owner:

> **DO NOT change the GUI structure or navigation flow on your own.** Explicit
> user instructions are required before altering how data is displayed.

So Phase 7 corrects the key and stops. The wrong tiles are left visible, with a
comment at the call site recording why, rather than silently changed.

## 3. Proposed fix

The number is already in hand. `find_orphaned_media()` in
`api/services/wp_fixer.py` opens with `wp_media = await wp.list_media()` and
then discards everything but the orphans. `len(wp_media)` is the library total.

1. `find_orphaned_media()` returns `(orphans, total_media)` instead of
   `orphans`, or a small dataclass. One call site.
2. `GET /api/fixes/orphaned-media/{job_id}` returns
   `{orphaned, count, total_media, coverage}`.
3. The two tiles read `total_media` and `total_media - count`.
4. A response that carries no `total_media` — an older client, or a path that
   cannot determine it — renders `—` and "not reported by this scan", following
   the precedent set for unmeasured AI scores in §4.21. **A tile never computes
   a number from a field that is absent.**

### Endpoint contract table (required by CLAUDE.md)

| Endpoint | Frontend expects | Test name | Status |
|---|---|---|---|
| `GET /api/fixes/orphaned-media/{job_id}` | `total_media` (int), `count`, `orphaned`, `coverage` | `test_orphaned_media_serves_the_library_total` | Pending |
| ditto | `total_media` equals the WP media count, not the orphan count | `test_total_media_is_not_the_orphan_count` | Pending |
| ditto | a response without `total_media` renders `—`, never `0` or `count` | `test_tiles_disclose_an_unreported_total` (vitest) | Pending |

The second test is the adversarial one: the defect's signature is
`total == count`, so a fixture with 400 media items and 7 orphans fails loudly
if the wiring is wrong, where a fixture with 7 of 7 would pass either way.

## 4. Decision needed

Approve the three-line service change and the `total_media` field, or say the
two tiles should go. Either is honest; leaving them as they are is not.
