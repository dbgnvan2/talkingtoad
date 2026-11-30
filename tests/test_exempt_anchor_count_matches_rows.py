"""Phase 8 item 5.3 — the pager's total counts the rows the pager shows.

Spec: §4.30 of docs/functional-specification.md

`_paginate_filtered` has two branches, and its own docstring says which is
right:

    The filter must run before pagination, not after. Filtering the already-
    sliced page produced: empty pages behind a live pager (60 findings, one
    rule, `limit=50` -> page 1 shows nothing while the pager advertises two
    pages); a per-page `hidden` count ...; and a screen that disagreed with the
    export, which counts over the whole job.

That lesson was applied to domain rules and not to exempt anchor URLs, which
remove rows by exactly the same mechanism: `_apply_exempt_anchors` discards a
LINK_EMPTY_ANCHOR issue whose every href is exempt. The fast path sliced in SQL,
applied the exemption to the slice, and returned the PRE-filter `COUNT(*)`.

Measured in the project database: 8 exempt anchor URLs are configured and
`domain_issue_filters` holds zero rows, so **every** job at the default
`info_detail="all"` took the fast path. Three jobs are miscounted today —
ccbee229 advertises 230 findings over 5 pages against a true 198 over 4 — and 64
jobs have both a live pager and LINK_EMPTY_ANCHOR rows.

Every test here goes through the HTTP endpoint. The existing coverage of this
code tests `_apply_exempt_anchors` on a hand-built list, which is the helper and
not the path: the helper was always correct, and the defect was in which branch
called it and what it reported afterwards.
"""

from __future__ import annotations

import pytest

from api.models.issue import Issue
from api.models.job import CrawlJob

DOMAIN = "https://example.com"
EXEMPT = "https://example.com/skip-me"
PAGES = [f"{DOMAIN}/p{n}" for n in range(1, 13)]


def _empty_anchor_issue(job_id: str, page_url: str, hrefs: list[str]) -> Issue:
    """A LINK_EMPTY_ANCHOR issue in the exact description format the filter parses."""
    return Issue(
        job_id=job_id, page_url=page_url, category="metadata", severity="info",
        issue_code="LINK_EMPTY_ANCHOR",
        description=f"{len(hrefs)} links with no anchor text: " + ", ".join(hrefs),
        recommendation="Give each link descriptive anchor text.",
        impact=2, effort=1,
    )


def _other_issue(job_id: str, page_url: str) -> Issue:
    return Issue(
        job_id=job_id, page_url=page_url, category="metadata", severity="warning",
        issue_code="TITLE_TOO_SHORT", description="Title is too short",
        recommendation="Lengthen the title.", impact=4, effort=1,
    )


async def _seed(store, job_id: str, *, exempt_only: int, mixed: int, other: int):
    """A job whose issues are: N fully exempt, N partly exempt, N unrelated."""
    job = CrawlJob(job_id=job_id, target_url=DOMAIN, status="complete")
    await store.create_job(job)
    await store.update_job(job_id, status="complete", pages_crawled=len(PAGES))

    issues: list[Issue] = []
    for n in range(exempt_only):
        # Every href exempt -> the whole row is dropped by the filter.
        issues.append(_empty_anchor_issue(job_id, PAGES[n % len(PAGES)], [EXEMPT]))
    for n in range(mixed):
        # One exempt href and one real one -> the row survives, trimmed.
        issues.append(_empty_anchor_issue(
            job_id, PAGES[(n + 4) % len(PAGES)], [EXEMPT, f"{DOMAIN}/real-{n}"]))
    for n in range(other):
        issues.append(_other_issue(job_id, PAGES[(n + 8) % len(PAGES)]))
    await store.save_issues(issues)
    return len(issues)


async def _fetch_all_pages(api_client, job_id: str, limit: int, auth_headers):
    """Walk the pager the way the UI does; return (advertised_total, rows seen)."""
    r = await api_client.get(f"/api/crawl/{job_id}/results",
                             params={"page": 1, "limit": limit}, headers=auth_headers)
    assert r.status_code == 200, r.text
    first = r.json()
    total = first["pagination"]["total_issues"]
    total_pages = first["pagination"]["total_pages"]
    rows = list(first["issues"])
    for page in range(2, total_pages + 1):
        rp = await api_client.get(f"/api/crawl/{job_id}/results",
                                  params={"page": page, "limit": limit},
                                  headers=auth_headers)
        assert rp.status_code == 200, rp.text
        rows.extend(rp.json()["issues"])
    return total, rows, total_pages


class TestTheTotalAgreesWithTheRows:
    """The headline: walk every page and count what is actually there."""

    async def test_the_advertised_total_equals_the_rows_the_pager_yields(
            self, api_client, test_store, auth_headers):
        await test_store.add_exempt_anchor_url(EXEMPT, "a tracking pixel anchor")
        stored = await _seed(test_store, "job-exempt", exempt_only=10, mixed=5, other=15)
        assert stored == 30

        total, rows, _ = await _fetch_all_pages(api_client, "job-exempt", 10, auth_headers)
        # 10 rows are fully exempt and must not be counted or shown.
        assert total == 20, f"pager advertises {total} findings; 20 survive the exemption"
        assert len(rows) == 20, f"pager yielded {len(rows)} rows against a total of {total}"
        assert total == len(rows)

    async def test_no_page_behind_a_live_pager_is_empty(
            self, api_client, test_store, auth_headers):
        # The symptom the docstring names. With 10 exempt of 30 and limit=10,
        # the pre-filter count advertised 3 pages while only 20 rows exist, so
        # the last page was short or empty depending on the ordering.
        await test_store.add_exempt_anchor_url(EXEMPT, "a tracking pixel anchor")
        await _seed(test_store, "job-exempt-pages", exempt_only=10, mixed=5, other=15)

        total, rows, total_pages = await _fetch_all_pages(
            api_client, "job-exempt-pages", 10, auth_headers)
        assert total_pages == 2, f"{total_pages} pages advertised for {total} findings"

    async def test_the_exempt_href_is_still_trimmed_from_a_surviving_row(
            self, api_client, test_store, auth_headers):
        # The filter's other half must keep working: a row with one exempt href
        # and one real one survives with the exempt href removed.
        await test_store.add_exempt_anchor_url(EXEMPT, "a tracking pixel anchor")
        await _seed(test_store, "job-exempt-trim", exempt_only=0, mixed=3, other=0)

        total, rows, _ = await _fetch_all_pages(api_client, "job-exempt-trim", 50, auth_headers)
        assert total == 3
        for row in rows:
            assert EXEMPT not in row["description"]
            assert "real-" in row["description"]


class TestNothingChangesWithoutExemptions:
    """Adversarial: the fast path must still be taken, and still be right."""

    async def test_a_job_with_no_exemptions_counts_every_row(
            self, api_client, test_store, auth_headers):
        # No exempt URLs configured at all — the SQL LIMIT/OFFSET path. This is
        # the case the fast path exists for and it must be untouched.
        stored = await _seed(test_store, "job-no-exempt", exempt_only=0, mixed=0, other=25)
        total, rows, total_pages = await _fetch_all_pages(
            api_client, "job-no-exempt", 10, auth_headers)
        assert (total, len(rows), total_pages) == (stored, stored, 3)

    async def test_an_exemption_matching_nothing_changes_no_count(
            self, api_client, test_store, auth_headers):
        # An exempt URL is configured but matches no href. The slow path runs;
        # the answer must be identical to the fast path's.
        await test_store.add_exempt_anchor_url(f"{DOMAIN}/never-linked", "unused")
        stored = await _seed(test_store, "job-exempt-noop", exempt_only=0, mixed=0, other=25)
        total, rows, total_pages = await _fetch_all_pages(
            api_client, "job-exempt-noop", 10, auth_headers)
        assert (total, len(rows), total_pages) == (stored, stored, 3)
