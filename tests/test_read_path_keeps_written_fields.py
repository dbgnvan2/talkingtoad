"""N1/N2 — a field the write path persists must survive the read path.

Spec: docs/functional-specification.md §4.23 (folded in at completion from
       docs/pending/2026-11-28_read-path-drops-written-fields.md)

Two defects of one class: the value was in the database, correctly, and the
code that rebuilds the model from the row never asked for it. Both were found
by tests/test_store_roundtrip_contract.py on its first run; that file asserts
the round trip field by field, by reflection. This file covers what a
round-trip assertion cannot see — the drift that produces the next instance,
and the two user-visible surfaces the dropped values fed.

N1  `_row_to_job` rebuilds `CrawlJob` from an explicit keyword list and omitted
    eight of the 32 names `update_job` writes, so every read returned the
    MODEL DEFAULT: the external-link disclosure read "0 of 0" however many
    links were checked, robots.txt and the sitemap never read as found, and
    `phase` was permanently "queued" (P12).

    The same defect had already been diagnosed here for ONE field —
    `issue_emission_version` carries a comment naming the pattern — and its
    eight siblings in the same function were left. That is why the guard below
    is structural rather than another per-field round trip: the round trip
    catches today's eight, and the structural check is what fails the day a
    ninth name joins the allowlist.

    Fixing the store alone would have changed nothing on screen. The status
    endpoint did not serialise `phase` or the two counters either, and
    Progress.jsx gates both of its live panels on `phase` — so the value was
    dropped twice, in sequence, and a test for either half alone would have
    reported a fix the user could not see (P25).

N2  `caption` and `description` are assigned by the WordPress Media Library
    fetch on the same four adjacent lines as `alt` and `title`, and then saved.
    Two of the four had no column, no placeholder and no read. Per the spec's
    decision, they are now persisted.
"""

import inspect
from uuid import uuid4

import pytest

from api.models.job import CrawlJob
from api.models.image import ImageInfo
from api.services import sqlite_store as store_mod
from api.services.sqlite_store import SQLiteJobStore

JOB_URL = "https://example.org"


# ---------------------------------------------------------------------------
# N1 — the drift guard. Not "are these eight read" (the round-trip contract
# asserts that) but "can a ninth be added without being read".
# ---------------------------------------------------------------------------

def _update_allowlist() -> set[str]:
    """`update_job`'s allowlist, read out of the store rather than copied.

    A copied list drifts in the same way the bug did: a name added to the
    store and not to our copy would read as covered (P13).
    """
    src = inspect.getsource(SQLiteJobStore.update_job)
    body = src.split("_ALLOWED = {", 1)[1].split("}", 1)[0]
    return {tok.strip().strip('",\'') for tok in body.split(",") if tok.strip()}


class TestWritableJobFieldsAreAlsoReadable:
    def test_the_allowlist_is_not_empty(self):
        """If the parse above silently returned nothing, every assertion below
        would pass over an empty set and this file would be theatre (P26)."""
        allowed = _update_allowlist()
        assert len(allowed) >= 30, (
            f"only {len(allowed)} allowlisted names parsed out of update_job; "
            "the source shape changed and the guard below covers nothing"
        )

    def test_every_writable_field_is_named_in_the_read_path(self):
        """The structural half: a name `update_job` accepts must appear as a
        keyword in `_row_to_job`, or the write goes to a column nothing reads.
        """
        src = inspect.getsource(store_mod._row_to_job)
        missing = sorted(f for f in _update_allowlist() if f"{f}=" not in src)
        assert not missing, (
            "update_job writes these, _row_to_job never reads them back, so "
            f"every consumer gets the model default instead: {missing}"
        )

    @pytest.mark.parametrize("field,written,expected", [
        # Falsy on purpose. `row.get(x) or <default>` and a column DEFAULT are
        # both invisible to a truthy probe: write 7, read 7, bug shipped.
        ("external_links_total", 0, 0),
        ("external_links_checked", 0, 0),
        ("sitemap_url_count", 0, 0),
        # bool|None over an INTEGER column: False must not read back as None,
        # because "checked, and absent" is a different claim from "not checked".
        ("robots_txt_found", False, False),
        ("sitemap_found", False, False),
        ("robots_txt_rules", [], []),
    ])
    async def test_a_falsy_stored_value_is_not_read_as_not_recorded(
            self, field, written, expected):
        async with SQLiteJobStore(db_path=":memory:") as s:
            jid = str(uuid4())
            await s.create_job(CrawlJob(job_id=jid, target_url=JOB_URL))
            await s.update_job(jid, **{field: written})
            got = await s.get_job(jid)
            assert getattr(got, field) == expected, (
                f"CrawlJob.{field}: wrote {written!r}, read back "
                f"{getattr(got, field)!r}"
            )
            assert getattr(got, field) is not None, (
                f"CrawlJob.{field} read back as None, which says 'not "
                f"recorded' about a value that was recorded"
            )

    async def test_robots_not_recorded_still_reads_as_not_recorded(self):
        """The adversarial direction: the fix must not turn NULL into False.
        A job whose robots.txt was never looked at has to stay distinguishable
        from one where it was looked at and was absent (P31)."""
        async with SQLiteJobStore(db_path=":memory:") as s:
            jid = str(uuid4())
            await s.create_job(CrawlJob(job_id=jid, target_url=JOB_URL))
            got = await s.get_job(jid)
            assert got.robots_txt_found is None
            assert got.sitemap_found is None
            assert got.robots_txt_rules is None

    async def test_phase_survives_and_defaults_sanely(self):
        async with SQLiteJobStore(db_path=":memory:") as s:
            jid = str(uuid4())
            await s.create_job(CrawlJob(job_id=jid, target_url=JOB_URL))
            assert (await s.get_job(jid)).phase == "queued"
            await s.update_job(jid, phase="checking_external_links")
            assert (await s.get_job(jid)).phase == "checking_external_links"


# ---------------------------------------------------------------------------
# N1, the half the user can see: the status endpoint must send what
# Progress.jsx reads. Three fields, named here because the JSX names them.
# ---------------------------------------------------------------------------

class TestTheStatusEndpointSendsWhatTheProgressPanelReads:
    async def test_status_carries_phase_and_external_link_counts(
            self, api_client, test_store, auth_headers):
        jid = str(uuid4())
        await test_store.create_job(CrawlJob(job_id=jid, target_url=JOB_URL))
        await test_store.update_job(
            jid, status="running", phase="checking_external_links",
            external_links_checked=12, external_links_total=40,
        )
        r = await api_client.get(f"/api/crawl/{jid}/status", headers=auth_headers)
        assert r.status_code == 200
        body = r.json()
        # Progress.jsx:74 reads status.phase and status.external_links_total,
        # and :80 reads status.external_links_checked.
        assert body["phase"] == "checking_external_links"
        assert body["external_links_checked"] == 12
        assert body["external_links_total"] == 40

    async def test_the_panel_condition_would_actually_fire(
            self, api_client, test_store, auth_headers):
        """Asserting the keys exist is not enough: the panel renders only when
        phase matches AND external_links_total > 0. Evaluate that condition on
        the real payload, so a response that carries the keys with default
        values still fails."""
        jid = str(uuid4())
        await test_store.create_job(CrawlJob(job_id=jid, target_url=JOB_URL))
        await test_store.update_job(
            jid, status="running", phase="checking_external_links",
            external_links_checked=3, external_links_total=9,
        )
        body = (await api_client.get(
            f"/api/crawl/{jid}/status", headers=auth_headers)).json()
        assert (body.get("phase") == "checking_external_links"
                and (body.get("external_links_total") or 0) > 0), (
            "the external-link panel's own condition is false against this "
            f"payload, so it still cannot render: {body}"
        )

    async def test_a_queued_job_does_not_claim_a_phase_it_is_not_in(
            self, api_client, test_store, auth_headers):
        jid = str(uuid4())
        await test_store.create_job(CrawlJob(job_id=jid, target_url=JOB_URL))
        body = (await api_client.get(
            f"/api/crawl/{jid}/status", headers=auth_headers)).json()
        assert body["phase"] == "queued"
        assert body["external_links_total"] == 0


# ---------------------------------------------------------------------------
# N2 — caption and description are persisted (spec decision: option 1)
# ---------------------------------------------------------------------------

class TestImageCaptionAndDescriptionPersist:
    async def test_both_survive_the_store(self, test_store):
        img = ImageInfo(
            job_id="n2-job", url="https://example.org/i.jpg",
            page_url="https://example.org/p",
            alt="alt text", title="title text",
            caption="WP caption", description="WP description",
        )
        await test_store.save_images([img])
        got = await test_store.get_images("n2-job")
        assert got, "the image row itself did not persist"
        assert got[0].caption == "WP caption"
        assert got[0].description == "WP description"
        # The two that always worked, asserted alongside: the defect was the
        # asymmetry between four fields assigned on four adjacent lines.
        assert got[0].alt == "alt text"
        assert got[0].title == "title text"

    async def test_an_empty_caption_is_not_read_as_absent(self, test_store):
        """`or None` here would be the same defect as `or 100.0` was on the
        scores: a WP caption the user deliberately left empty must not read
        back as never-fetched."""
        await test_store.save_images([ImageInfo(
            job_id="n2-empty", url="https://example.org/e.jpg",
            page_url="https://example.org/p", caption="", description="",
        )])
        got = await test_store.get_images("n2-empty")
        assert got[0].caption == "", f"read back {got[0].caption!r}"
        assert got[0].description == "", f"read back {got[0].description!r}"
        assert got[0].caption is not None
        assert got[0].description is not None

    async def test_never_fetched_stays_none(self, test_store):
        await test_store.save_images([ImageInfo(
            job_id="n2-none", url="https://example.org/n.jpg",
            page_url="https://example.org/p",
        )])
        got = await test_store.get_images("n2-none")
        assert got[0].caption is None
        assert got[0].description is None


class TestTheImageWriteStaysWidthConsistent:
    """The class guard for N2's shape of mistake.

    Adding a column means touching three places that must agree: the named
    column list in `save_images`, its placeholder count, and the tuple
    `_image_to_row` returns. Disagreement is an sqlite error at write time on
    a path a unit test may never run, so check the arithmetic directly.
    """

    def test_named_columns_placeholders_and_row_width_all_agree(self):
        src = inspect.getsource(SQLiteJobStore.save_images)
        cols_block = src.split("INSERT OR REPLACE INTO images (", 1)[1]
        cols_text, rest = cols_block.split(")", 1)
        named = [c.strip() for c in cols_text.replace("\n", " ").split(",")
                 if c.strip()]
        values_text = rest.split("VALUES (", 1)[1].split(")", 1)[0]
        placeholders = [p for p in values_text.split(",") if p.strip() == "?"]
        assert len(named) == len(placeholders), (
            f"save_images names {len(named)} columns and binds "
            f"{len(placeholders)} placeholders"
        )

        img = ImageInfo(job_id="w", url="https://example.org/w.jpg",
                        page_url="https://example.org/p")
        assert len(store_mod._image_to_row(img)) == len(named), (
            f"_image_to_row returns {len(store_mod._image_to_row(img))} values "
            f"for {len(named)} named columns"
        )

    async def test_an_existing_database_gains_the_two_columns(self, tmp_path):
        """The migration half. A fresh database gets the columns from SCHEMA;
        a developer's or a deployment's long-lived `talkingtoad.db` gets them
        only from the ALTER list, and a column added to one and not the other
        fails on exactly the databases that hold real data."""
        db = str(tmp_path / "existing.db")
        async with SQLiteJobStore(db_path=db) as first:
            await first.save_images([ImageInfo(
                job_id="mig", url="https://example.org/m.jpg",
                page_url="https://example.org/p", caption="before reopen")])
        # Second open runs the whole migration path against a populated file.
        async with SQLiteJobStore(db_path=db) as second:
            got = await second.get_images("mig")
            assert got[0].caption == "before reopen"
            await second.save_images([ImageInfo(
                job_id="mig", url="https://example.org/m.jpg",
                page_url="https://example.org/p", caption="after reopen",
                description="also after")])
            again = await second.get_images("mig")
            assert again[0].caption == "after reopen"
            assert again[0].description == "also after"

    def test_every_named_column_is_declared_in_the_schema(self):
        """A column in the INSERT that the CREATE TABLE lacks fails only
        against a freshly created database, which CI has and a developer's
        long-lived talkingtoad.db does not."""
        src = inspect.getsource(SQLiteJobStore.save_images)
        cols_text = src.split("INSERT OR REPLACE INTO images (", 1)[1].split(")", 1)[0]
        named = {c.strip() for c in cols_text.replace("\n", " ").split(",")
                 if c.strip()}
        declared = store_mod._column_names_of(store_mod._images_create_statement())
        assert named <= declared, f"not declared in SCHEMA: {sorted(named - declared)}"
