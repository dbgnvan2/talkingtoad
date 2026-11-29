"""Contract tests for orphaned_media_router (v2.3 M0.12.4)."""

from __future__ import annotations

import json
from unittest.mock import patch
from uuid import uuid4

import pytest

from api.models.job import CrawlJob


@pytest.fixture
async def seeded_job(api_client, test_store):
    job_id = str(uuid4())
    await test_store.create_job(CrawlJob(
        job_id=job_id, target_url="https://example.com",
        status="complete", pages_crawled=1,
    ))
    return api_client, job_id


class TestOrphanedMediaEndpoint:
    @pytest.mark.asyncio
    async def test_requires_auth(self, api_client):
        r = await api_client.get(f"/api/fixes/orphaned-media/{uuid4()}")
        assert r.status_code == 401

    @pytest.mark.asyncio
    async def test_invalid_uuid_returns_422(self, api_client, auth_headers):
        r = await api_client.get(
            "/api/fixes/orphaned-media/not-a-uuid",
            headers=auth_headers,
        )
        assert r.status_code == 422

    @pytest.mark.asyncio
    async def test_unknown_job_returns_404(self, api_client, auth_headers):
        r = await api_client.get(
            f"/api/fixes/orphaned-media/{uuid4()}",
            headers=auth_headers,
        )
        assert r.status_code == 404
        assert r.json()["error"]["code"] == "JOB_NOT_FOUND"

    @pytest.mark.asyncio
    async def test_no_credentials_returns_400(
        self, api_client, auth_headers, seeded_job, tmp_path
    ):
        api_client, job_id = seeded_job
        nonexistent = tmp_path / "missing.json"
        with patch("api.routers.orphaned_media_router._CREDS_PATH", nonexistent):
            r = await api_client.get(
                f"/api/fixes/orphaned-media/{job_id}",
                headers=auth_headers,
            )
        assert r.status_code == 400
        assert r.json()["error"]["code"] == "NO_CREDENTIALS"

    @pytest.mark.asyncio
    async def test_domain_mismatch_returns_403(
        self, api_client, auth_headers, seeded_job, tmp_path
    ):
        api_client, job_id = seeded_job
        creds_path = tmp_path / "wp-credentials.json"
        creds_path.write_text(json.dumps({
            "site_url": "https://other-site.com",
            "login_url": "https://other-site.com/wp-login.php",
            "username": "admin",
            "password": "secret",
        }))
        with patch("api.routers.orphaned_media_router._CREDS_PATH", creds_path), \
             patch("api.routers.fixes_shared._CREDS_PATH", creds_path):
            r = await api_client.get(
                f"/api/fixes/orphaned-media/{job_id}",
                headers=auth_headers,
            )
        assert r.status_code == 403
        assert r.json()["error"]["code"] == "DOMAIN_MISMATCH"


class TestOrphanedMediaRegistration:
    def test_endpoint_registered(self):
        from api.main import app
        registered = {r.path for r in app.routes if hasattr(r, "path")}
        assert "/api/fixes/orphaned-media/{job_id}" in registered


# ── The library total (2026-11-29) ────────────────────────────────────────
#
# Spec: §4.26 of docs/functional-specification.md
#
# The tab shows "Total WP Media" and "In Use" beside the orphan count. Both
# were computed from the orphan list alone, which can only ever yield `count`
# and `0` — so a 400-image library with 7 orphans read "Total 7 / Orphaned 7 /
# In Use 0". `find_orphaned_media` had `len(wp_media)` in hand and threw it
# away. The fixture below is deliberately 400-and-7 rather than 7-of-7: the
# defect's signature is `total == count`, and a fixture where every image is
# orphaned passes either way.

_UPLOADS = "https://example.com/wp-content/uploads"
_LIBRARY_SIZE = 400
_ORPHAN_COUNT = 7


def _media_item(i: int) -> dict:
    return {
        "id": i,
        "source_url": f"{_UPLOADS}/img-{i}.jpg",
        "title": {"rendered": f"img-{i}"},
        "alt_text": "",
        "mime_type": "image/jpeg",
        "date": "2026-01-01T00:00:00",
        "media_details": {"filesize": 2048, "width": 800, "height": 600},
    }


class _FakeWP:
    """Just enough WPClient for the real comparison to run against."""

    site_url = "https://example.com"

    async def list_media(self) -> list[dict]:
        return [_media_item(i) for i in range(_LIBRARY_SIZE)]


class _FakeWPContext:
    async def __aenter__(self):
        return _FakeWP()

    async def __aexit__(self, *exc):
        return False


@pytest.fixture
async def job_with_most_images_in_use(api_client, test_store, tmp_path):
    """A crawl that found every library image but the last `_ORPHAN_COUNT`."""
    from datetime import datetime, timezone

    from api.models.page import CrawledPage

    job_id = str(uuid4())
    await test_store.create_job(CrawlJob(
        job_id=job_id, target_url="https://example.com",
        status="complete", pages_crawled=1,
    ))
    await test_store.save_pages([CrawledPage(
        job_id=job_id, url="https://example.com/gallery", status_code=200,
        title="Gallery", crawled_at=datetime.now(timezone.utc),
        image_urls=[f"{_UPLOADS}/img-{i}.jpg"
                    for i in range(_LIBRARY_SIZE - _ORPHAN_COUNT)],
    )])

    creds_path = tmp_path / "wp-credentials.json"
    creds_path.write_text(json.dumps({
        "site_url": "https://example.com",
        "login_url": "https://example.com/wp-login.php",
        "username": "admin",
        "password": "secret",
    }))
    return api_client, job_id, creds_path


async def _get(api_client, job_id, creds_path, auth_headers):
    with patch("api.routers.orphaned_media_router._CREDS_PATH", creds_path), \
         patch("api.routers.fixes_shared._CREDS_PATH", creds_path), \
         patch("api.routers.orphaned_media_router.WPClient.from_credentials_file",
               return_value=_FakeWPContext()):
        return await api_client.get(
            f"/api/fixes/orphaned-media/{job_id}", headers=auth_headers)


class TestTheLibraryTotal:
    @pytest.mark.asyncio
    async def test_orphaned_media_serves_the_library_total(
            self, job_with_most_images_in_use, auth_headers):
        api_client, job_id, creds_path = job_with_most_images_in_use
        r = await _get(api_client, job_id, creds_path, auth_headers)

        assert r.status_code == 200, r.text[:300]
        body = r.json()
        assert body["total_media"] == _LIBRARY_SIZE, (
            "the tab cannot report how large the media library is without this"
        )
        assert body["count"] == _ORPHAN_COUNT
        assert len(body["orphaned"]) == _ORPHAN_COUNT

    @pytest.mark.asyncio
    async def test_total_media_is_not_the_orphan_count(
            self, job_with_most_images_in_use, auth_headers):
        """The adversarial one. `total == count` IS the defect's signature, and
        the old code produced it for every library of every size."""
        api_client, job_id, creds_path = job_with_most_images_in_use
        body = (await _get(api_client, job_id, creds_path, auth_headers)).json()

        assert body["total_media"] != body["count"], (
            f"total_media ({body['total_media']}) equals the orphan count — "
            "this is what the tab displayed before the fix"
        )
        # And the number the "In Use" tile derives from it.
        assert body["total_media"] - body["count"] == (
            _LIBRARY_SIZE - _ORPHAN_COUNT), "the In Use figure would be wrong"

    @pytest.mark.asyncio
    async def test_an_empty_library_reports_zero_not_absence(
            self, job_with_most_images_in_use, auth_headers):
        """0 is a measurement here: the library really is empty. It must not be
        served as a missing value, which would render as "—"."""
        api_client, job_id, creds_path = job_with_most_images_in_use

        class _Empty(_FakeWP):
            async def list_media(self):
                return []

        class _EmptyCtx(_FakeWPContext):
            async def __aenter__(self):
                return _Empty()

        with patch("api.routers.orphaned_media_router._CREDS_PATH", creds_path), \
             patch("api.routers.fixes_shared._CREDS_PATH", creds_path), \
             patch("api.routers.orphaned_media_router.WPClient.from_credentials_file",
                   return_value=_EmptyCtx()):
            body = (await api_client.get(
                f"/api/fixes/orphaned-media/{job_id}",
                headers=auth_headers)).json()

        assert body["total_media"] == 0
        assert body["count"] == 0

    @pytest.mark.asyncio
    async def test_a_partial_scan_reports_no_total_rather_than_a_wrong_one(
            self, api_client, test_store, auth_headers):
        """That path never contacts WordPress, so the library size is unknown.
        The key is absent and the UI shows absence — it does not fall back to
        the orphan count, which is the whole defect."""
        job_id = str(uuid4())
        await test_store.create_job(CrawlJob(
            job_id=job_id, target_url="https://example.com",
            status="complete", pages_crawled=1,
        ))
        # Set through `update_job`, which is how the crawl itself records
        # coverage. `create_job` does not persist `orphan_detection` (nor
        # `phase`, the link counters, the robots/sitemap flags,
        # `executive_summary` or `llms_txt_custom`) — passing it to the
        # constructor leaves it None after the round-trip, which sends this
        # request past the coverage check and into the credentials check.
        # Recorded as an adjacent finding; see the commit message.
        await test_store.update_job(job_id, orphan_detection={
            "status": "skipped_partial", "pages_analysed": 3,
            "pages_out_of_scope": 40})
        r = await api_client.get(
            f"/api/fixes/orphaned-media/{job_id}", headers=auth_headers)

        assert r.status_code == 200, r.text[:300]
        body = r.json()
        assert "total_media" not in body, (
            "a path that never asked WordPress must not report a library size"
        )
        assert body["coverage"]["status"] == "skipped_partial"
