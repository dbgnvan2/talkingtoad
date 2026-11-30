"""SQLite-backed job store implementation."""

from __future__ import annotations

import aiosqlite
import json
from datetime import datetime, timezone
import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from api.models.geo_config import GeoConfig
from api.models.image import ImageInfo
from api.models.issue import Issue, PHASE_1_CATEGORIES
from api.models.job import CrawlJob, CrawlSettings
from api.models.link import Link
from api.models.page import CrawledPage
from api.models.performance import PerformanceRecord

from api.services.job_store_base import (
    SCHEMA,
    _SEVERITY_ORDER,
    _PRIORITY_ORDER,
    _compute_v15_health_score,
    _compute_agent_health_score,
    health_score_basis,
    _DEFAULT_TTL_DAYS,
)

logger = logging.getLogger(__name__)


def _kept_info_sql(info_detail: str, prefix: str = "") -> str:
    """SQL for ``not registry.info_row_excluded(impact, info_detail)``.

    One expression, used by the store's count queries so a tile, a By Page row
    and the health score cannot disagree about what a level keeps.

    **Both clauses matter.** `info_row_excluded` opens with
    ``if impact >= 4: return False`` — a row in the warning/critical band is
    never excluded, whatever the level, and `none` still keeps every warning.
    Written without that clause (as it was until 2026-09-04) the SQL disagrees
    with the Python for any ``severity='info'`` row at impact >= 4, of which
    there are thousands: at `none` a category tile read 0 while the list it
    opens had 1, and By Page reported "0 issues (1 excluded)" for a page the
    score had charged.

    The two predicates are pinned against each other over the whole
    (impact x level) grid by
    ``tests/test_info_tiers.py::TestSqlPredicateMirrorsThePython`` — executed
    through SQLite, not string-compared.

    ``prefix`` is the table alias plus a dot ("i.") where the query joins.
    """
    from api.crawler.checkers.registry import INFO_DETAIL_MIN_IMPACT

    impact = f"COALESCE({prefix}impact, 0)"
    above_info_band = f"{impact} >= 4"          # never excluded, at any level
    floor = INFO_DETAIL_MIN_IMPACT.get(info_detail, 0)
    if floor is None:                            # `none` keeps no INFO-band row
        return above_info_band
    return f"({above_info_band} OR {impact} >= {int(floor)})"


# SQLite's wording for the one migration error that means "already applied".
# Item 7.1 (2026-11-29): `_migrate` wrapped 60-odd ALTER statements in five
# identical `except aiosqlite.OperationalError: pass` handlers, three of them
# commented "Column already exists" as a statement of fact. That exception class
# also carries `database is locked`, `attempt to write a readonly database`,
# `database or disk is full`, `disk I/O error` and `no such table`. Proven
# against a read-only pre-migration database: every ALTER failed, every failure
# was swallowed, `init()` logged success, and the store came up with 11 of 37
# `crawl_jobs` columns — then returned 500 on essentially every request, with
# the logs pointing at the reader rather than at the startup that caused it.
_DUPLICATE_COLUMN_MESSAGE = "duplicate column name"


def _is_duplicate_column_error(exc: BaseException) -> bool:
    """True only when the ALTER failed because the column is already there.

    This is the one `OperationalError` a migration may ignore, and ignoring it
    is what makes `_migrate` idempotent — a store that refused to start on an
    already-migrated database would be a worse bug than the one this fixes.
    Every other message means the migration did not happen, so the schema the
    rest of the process assumes does not exist.

    Spec:  docs/functional-specification.md §4.36
    Tests: tests/test_migration_failure_is_not_success.py
    """
    return _DUPLICATE_COLUMN_MESSAGE in str(exc).lower()


class SQLiteJobStore:
    """SQLite-backed job store. Use as an async context manager or call ``init()`` manually."""

    def __init__(self, db_path: str = ":memory:") -> None:
        self._db_path = db_path
        self._db: aiosqlite.Connection | None = None

    # ── Lifecycle ──────────────────────────────────────────────────────────

    async def init(self) -> None:
        """Open the database and create schema if needed."""
        self._db = await aiosqlite.connect(self._db_path, timeout=30)
        self._db.row_factory = aiosqlite.Row
        await self._db.executescript(SCHEMA)
        await self._db.commit()
        await self._migrate()
        logger.info("job_store_init", extra={"db_path": self._db_path})

    async def _column_names(self, table: str) -> set[str]:
        async with self._db.execute(f"PRAGMA table_info({table})") as cur:
            return {row[1] for row in await cur.fetchall()}

    async def _rename_column_once(self, table: str, old: str, new: str) -> None:
        """Rename a column, if and only if that is still the shape on disk.

        Item 4.5. Keyed on the actual columns rather than on catching an error,
        because a rename can fail for reasons that are NOT "already done" and
        those must surface (item 7).
        """
        cols = await self._column_names(table)
        if old not in cols or new in cols:
            return
        try:
            await self._db.execute(
                f"ALTER TABLE {table} RENAME COLUMN {old} TO {new}")
        except aiosqlite.OperationalError as exc:
            logger.error("migration_rename_failed", extra={
                "table": table, "from": old, "to": new,
                "error": str(exc), "db_path": self._db_path,
            })
            raise

    async def _add_column(self, table: str, col: str, col_type: str) -> None:
        """Add one column, tolerating only "it is already there".

        One call for all five migration loops: five copies of this rule were
        five chances to fix four of them (P13). A failure that is not a
        duplicate column is logged with the column it died on — otherwise the
        next reader's `no such column: phase` is the only clue anyone gets —
        and re-raised, so `init()` fails instead of handing out a store with a
        schema the rest of the process does not have.
        """
        try:
            await self._db.execute(
                f"ALTER TABLE {table} ADD COLUMN {col} {col_type}"
            )
        except aiosqlite.OperationalError as exc:
            if _is_duplicate_column_error(exc):
                return
            logger.error("migration_failed", extra={
                "table": table, "column": col, "column_type": col_type,
                "error": str(exc), "db_path": self._db_path,
            })
            raise

    async def _migrate(self) -> None:
        """Add columns introduced after initial schema creation (idempotent)."""
        page_columns = [
            ("word_count",                "INTEGER"),
            ("crawl_depth",               "INTEGER"),
            ("pagination_next",           "TEXT"),
            ("pagination_prev",           "TEXT"),
            ("amphtml_url",               "TEXT"),
            ("meta_refresh_url",          "TEXT"),
            ("mixed_content_count",       "INTEGER NOT NULL DEFAULT 0"),
            ("unsafe_cross_origin_count", "INTEGER NOT NULL DEFAULT 0"),
            ("has_hsts",                  "INTEGER"),
            ("text_to_html_ratio",        "REAL"),
            ("has_json_ld",               "INTEGER NOT NULL DEFAULT 0"),
            ("pdf_metadata_json",         "TEXT"),
            ("image_urls_json",           "TEXT"),
            # M5: AI citation ingestion fields
            ("ai_citation_count_30d",     "INTEGER"),
            ("ai_citation_engines_json",  "TEXT"),
            ("ai_citation_last_updated",  "TEXT"),
            # M6.2: Performance Ledger lifecycle dates
            ("page_created_at",                "TEXT"),
            ("last_technical_improvement_at",  "TEXT"),
            # Item 4.4: where response_size_bytes came from. Nullable with no
            # default — a row written before this column existed did not record
            # a provenance, and a DEFAULT would make it claim one (P12).
            # MUST stay last in this list: the page INSERT is positional, so the
            # column order and _page_to_row's tuple order are one contract.
            ("response_size_source",           "TEXT"),
        ]
        for col, col_type in page_columns:
            await self._add_column("crawled_pages", col, col_type)

        # Job level migrations
        job_columns = [
            ("llms_txt_custom", "TEXT"),
            ("phase", "TEXT NOT NULL DEFAULT 'queued'"),
            ("external_links_checked", "INTEGER NOT NULL DEFAULT 0"),
            ("external_links_total", "INTEGER NOT NULL DEFAULT 0"),
            ("robots_txt_found", "INTEGER"),
            ("robots_txt_rules", "TEXT"),
            ("sitemap_found", "INTEGER"),
            ("sitemap_url_found", "TEXT"),
            ("sitemap_url_count", "INTEGER"),
            ("executive_summary", "TEXT"),
            ("geo_report", "TEXT"),
            ("fix_focus", "TEXT"),
            ("priority_seed", "TEXT"),
            ("scoring_model_version", "TEXT"),
            ("issue_emission_version", "TEXT"),
            # E1.4 — image-cap disclosure (analysed N of M)
            ("images_seen_total", "INTEGER"),
            ("images_collected", "INTEGER"),
            ("images_measured", "INTEGER"),
            ("images_measurable", "INTEGER"),
            # Item 4.3 — external-link cap disclosure (checked N of M seen)
            ("external_links_seen_total", "INTEGER"),
            ("external_links_dropped", "INTEGER"),
            # O2 — orphan-detection coverage (complete / skipped_*)
            ("orphan_detection", "TEXT"),
            # AF10 — sitemap fetch coverage
            ("sitemap_coverage", "TEXT"),
            # C1 — which analysis groups ran
            ("analysis_coverage", "TEXT"),
            ("web_vitals", "TEXT"),
            ("wp_audit", "TEXT"),
            ("blueprints", "TEXT"),
            ("offsite_links", "TEXT"),
        ]
        for col, col_type in job_columns:
            await self._add_column("crawl_jobs", col, col_type)

        issue_columns = [
            ("impact",             "INTEGER NOT NULL DEFAULT 0"),
            ("priority_rank",      "INTEGER NOT NULL DEFAULT 0"),
            ("effort",             "INTEGER NOT NULL DEFAULT 0"),
            ("human_description",  "TEXT"),
            ("what_it_is",         "TEXT"),
            ("impact_desc",        "TEXT"),
            ("how_to_fix",         "TEXT"),
            ("extra",              "TEXT"),
            ("fixability",         "TEXT NOT NULL DEFAULT 'developer_needed'"),
            # 4.3 — nullable, no default: an existing row has no recorded tier
            # and must not be given one.
            ("confidence_label",   "TEXT"),
        ]
        for col, col_type in issue_columns:
            await self._add_column("issues", col, col_type)

        # Image table migrations (v1.9image)
        # Item 4.5 (2026-11-29) — `rendered_width` claimed a layout measurement
        # it never had; it is the width HTML attribute. Renamed in the model, so
        # the column follows. Guarded on BOTH names: it runs only on a database
        # that still has the old column and not the new one, so a fresh database
        # (whose schema already says `declared_*`) and a second init are both
        # no-ops. Item 7 made a failed migration raise, so this must not raise
        # on the ordinary cases.
        await self._rename_column_once("images", "rendered_width", "declared_width")
        await self._rename_column_once("images", "rendered_height", "declared_height")

        image_columns = [
            ("data_source", "TEXT NOT NULL DEFAULT 'html_only'"),
            # N2 — WP Media Library caption/description. Nullable and without a
            # default: NULL means "never fetched", which is not the same as an
            # image whose WP caption is genuinely empty.
            ("caption", "TEXT"),
            ("description", "TEXT"),
            ("long_description", "TEXT"),
            ("geo_entities_detected", "TEXT"),
            ("geo_location_used", "TEXT"),
            ("ai_analysis_metadata", "TEXT"),
        ]
        for col, col_type in image_columns:
            await self._add_column("images", col, col_type)

        await self._migrate_image_score_nullability()

        # Performance-ledger migrations (2026-08-06 spec, PB1) — GA4 + index.
        perf_columns = [
            ("ga4_sessions_mo",             "INTEGER"),
            ("ga4_engaged_sessions_mo",     "INTEGER"),
            ("ga4_engagement_rate_mo",      "REAL"),
            ("ga4_conversions_mo",          "INTEGER"),
            ("ga4_ai_referral_sessions_mo", "INTEGER"),
            ("index_state",                 "TEXT"),
            ("source_generated_at",         "TEXT"),
            ("gsc_top_queries",             "TEXT"),
        ]
        for col, col_type in perf_columns:
            await self._add_column("performance_ledger", col, col_type)

        await self._db.commit()

    async def close(self) -> None:
        if self._db:
            await self._db.close()
            self._db = None

    async def __aenter__(self) -> "SQLiteJobStore":
        await self.init()
        return self

    async def __aexit__(self, *_: Any) -> None:
        await self.close()

    # ── Job CRUD ───────────────────────────────────────────────────────────

    async def _migrate_image_score_nullability(self) -> None:
        """Drop NOT NULL/DEFAULT 100.0 from the five image score columns.

        Remediation spec 2026-11-28, items 1.2/1.3. The columns shipped as
        ``REAL NOT NULL DEFAULT 100.0``, which made "not measured"
        unrepresentable: `save_images` uses INSERT OR REPLACE, and OR REPLACE
        SUBSTITUTES THE COLUMN DEFAULT for a bound NULL rather than raising the
        way a plain INSERT does. So `technical_score=None` -- returned
        deliberately by the AF6 fix for an image whose dimensions were never
        collected -- was written to the database as 100.0, a perfect score.

        SQLite cannot drop a NOT NULL constraint with ALTER TABLE, so the table
        is rebuilt once. Guarded by PRAGMA: a no-op on a database already
        created from the current DDL, and it runs at most once on an old one.

        The replacement table is built from the CREATE statement in ``SCHEMA``
        rather than from a copy pasted here, so a migrated database and a fresh
        one cannot drift apart (P13).

        Existing rows keep whatever value they hold. A stored 100.0 written
        before this migration cannot be told apart from a real 100.0 -- the
        information was destroyed at write time and this migration does not
        invent it. Only scans run after the migration can report "not
        measured" truthfully.
        """
        async with self._db.execute("PRAGMA table_info(images)") as cur:
            info = [dict(r) for r in await cur.fetchall()]
        if not info:
            return  # no images table yet; the DDL will create it correctly
        if not any(c["name"] == "performance_score" and c["notnull"] for c in info):
            return  # already nullable

        create_stmt = _images_create_statement()
        old_cols = [c["name"] for c in info]
        # Copy only columns the new table also has, by name. A positional copy
        # would silently shift every value one column left if the two
        # definitions ever differ in width.
        new_cols = _column_names_of(create_stmt)
        shared = [c for c in old_cols if c in new_cols]
        cols_sql = ", ".join(shared)

        logger.info("migrating_image_score_nullability",
                    extra={"columns_copied": len(shared)})
        await self._db.execute("PRAGMA foreign_keys=OFF")
        try:
            await self._db.execute("ALTER TABLE images RENAME TO images_pre_nullable")
            await self._db.executescript(create_stmt)
            await self._db.execute(
                f"INSERT INTO images ({cols_sql}) "
                f"SELECT {cols_sql} FROM images_pre_nullable"
            )
            await self._db.execute("DROP TABLE images_pre_nullable")
            await self._db.commit()
        except Exception:
            await self._db.rollback()
            logger.exception("image_score_nullability_migration_failed")
            raise
        finally:
            await self._db.execute("PRAGMA foreign_keys=ON")

    async def create_job(self, job: CrawlJob) -> None:
        await self._db.execute(
            """
            INSERT INTO crawl_jobs
              (job_id, target_url, sitemap_url, status, pages_crawled, pages_total,
               current_url, started_at, completed_at, error_message, settings_json,
               scoring_model_version, issue_emission_version)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                job.job_id,
                job.target_url,
                job.sitemap_url,
                job.status,
                job.pages_crawled,
                job.pages_total,
                job.current_url,
                job.started_at.isoformat(),
                job.completed_at.isoformat() if job.completed_at else None,
                job.error_message,
                job.settings.model_dump_json(),
                job.scoring_model_version,
                job.issue_emission_version,
            ),
        )
        await self._db.commit()

    async def get_job(self, job_id: str) -> CrawlJob | None:
        async with self._db.execute(
            "SELECT * FROM crawl_jobs WHERE job_id = ?", (job_id,)
        ) as cursor:
            row = await cursor.fetchone()
        if row is None:
            return None
        return _row_to_job(dict(row))

    async def list_recent_jobs(self, limit: int = 10) -> list[CrawlJob]:
        """Return the most recent jobs, newest first."""
        async with self._db.execute(
            "SELECT * FROM crawl_jobs ORDER BY started_at DESC LIMIT ?", (limit,)
        ) as cursor:
            rows = await cursor.fetchall()
        return [_row_to_job(dict(r)) for r in rows]

    async def fail_orphaned_jobs(self, reason: str) -> int:
        """Mark every queued/running job failed. Called once at startup.

        A crawl runs in the process that started it; after a restart there is
        nothing to resume, and a row left `running` blocks its domain in the
        politeness guard and reads as live on the home page. Returns the count.
        """
        now = datetime.now(timezone.utc).isoformat()
        cur = await self._db.execute(
            "UPDATE crawl_jobs SET status='failed', error_message=?, completed_at=? "
            "WHERE status IN ('queued', 'running')",
            (reason, now),
        )
        await self._db.commit()
        return cur.rowcount or 0

    async def active_jobs_for_domain(self, domain: str) -> list[CrawlJob]:
        """Queued or running jobs whose target host is ``domain`` (www stripped).

        Phase 3 (2026-09-02): the politeness guard. Two crawls of one domain
        at once halve the effective ``crawl_delay_ms`` against a nonprofit's
        server, and both doorways (/start, /rescan) share the launcher that
        asks this question.
        """
        from urllib.parse import urlparse as _up
        async with self._db.execute(
            "SELECT * FROM crawl_jobs WHERE status IN ('queued', 'running') ORDER BY started_at DESC"
        ) as cursor:
            rows = await cursor.fetchall()
        want = domain.lower().removeprefix("www.")
        out = []
        for r in rows:
            job = _row_to_job(dict(r))
            host = (_up(job.target_url).hostname or "").lower().removeprefix("www.")
            if host == want:
                out.append(job)
        return out

    async def list_jobs_by_domain(self, domain: str, limit: int = 10,
                                  before: datetime | None = None) -> list[CrawlJob]:
        """Return completed jobs for URLs containing the given domain, newest first.

        `before` restricts the result to jobs that started STRICTLY earlier than
        the given instant. The comparison endpoint needs that: it used to ask for
        the newest two jobs and take "the other one" as the baseline, with no
        ordering predicate at all, so opening an older scan made a NEWER scan the
        baseline and inverted every delta — improvements rendered as regressions
        (4.2). "The previous scan" is a question about time, and it has to be
        asked of the database rather than inferred from a window.

        `started_at` is stored as an ISO-8601 string in a TEXT column, always
        UTC-offset, so lexicographic ordering is chronological — the same
        comparison `cleanup_expired_jobs` already relies on.
        """
        sql = ("SELECT * FROM crawl_jobs WHERE target_url LIKE ? "
               "AND status = 'complete'")
        params: list = [f"%{domain}%"]
        if before is not None:
            sql += " AND started_at < ?"
            params.append(before.isoformat())
        sql += " ORDER BY started_at DESC LIMIT ?"
        params.append(limit)
        async with self._db.execute(sql, tuple(params)) as cursor:
            rows = await cursor.fetchall()
        return [_row_to_job(dict(r)) for r in rows]

    async def mutate_fix_focus(self, job_id: str, mutate):
        """Read-modify-write the Fix Focus snapshot inside ONE transaction.

        Every mutation used to be `load -> change in memory -> update_job(
        fix_focus=whole_snapshot)`. Two writers holding the same snapshot each
        wrote their whole copy, so the second silently restored what the first
        had changed — measured with two panels un-ticking different items
        (P8.1). The blob is the unit of the write, so the whole blob is what gets
        lost.

        `mutate(snapshot)` is called with the CURRENT snapshot, read inside the
        lock — wrapping a snapshot the caller loaded earlier would change
        nothing, because the staleness happens before the transaction. Its
        return value is returned to the caller, so a route can still answer with
        the item it changed. Raising rolls the whole thing back.

        `BEGIN IMMEDIATE` takes the write lock up front, so a concurrent writer
        waits and then re-reads rather than racing. Do NOT do slow work inside
        `mutate` — `verify-page` re-crawls a page first and applies the result
        here afterwards, precisely so the network fetch is outside the lock.
        """
        db = self._db
        assert db is not None
        await db.execute("BEGIN IMMEDIATE")
        try:
            async with db.execute(
                "SELECT fix_focus FROM crawl_jobs WHERE job_id = ?", (job_id,),
            ) as cursor:
                row = await cursor.fetchone()
            if row is None:
                await db.rollback()
                return None
            snapshot = json.loads(row[0]) if row[0] else None
            if snapshot is None:
                await db.rollback()
                return None
            result = mutate(snapshot)
            await db.execute(
                "UPDATE crawl_jobs SET fix_focus = ? WHERE job_id = ?",
                (json.dumps(snapshot), job_id),
            )
            await db.commit()
        except BaseException:
            # Defensive. `mutate` raising happens BEFORE the UPDATE, so there is
            # normally nothing to undo — the "half-applied change is not
            # persisted" property holds by ordering, and a mutation test
            # confirmed this branch is not what enforces it. Keeping the commit
            # inside the try at least makes the rollback cover a failing commit.
            await db.rollback()
            raise
        return result

    async def update_job(self, job_id: str, **fields: Any) -> None:
        """Update specific fields on a job record.

        Accepted field names: status, pages_crawled, pages_total, current_url,
        completed_at, error_message.
        """
        if not fields:
            return

        _ALLOWED = {
            "status", "pages_crawled", "pages_total", "current_url",
            "completed_at", "error_message", "llms_txt_custom",
            "phase", "external_links_checked", "external_links_total",
            "robots_txt_found", "robots_txt_rules", "sitemap_found",
            "sitemap_url_found", "sitemap_url_count",
            "executive_summary",
            "geo_report",
            "fix_focus",
            "priority_seed",
            "scoring_model_version",
            "issue_emission_version",
            "images_seen_total",
            "images_collected",
            "images_measured",
            "images_measurable",
            "external_links_seen_total",
            "external_links_dropped",
            "orphan_detection",
            "sitemap_coverage",
            "analysis_coverage",
            "web_vitals",
            "wp_audit",
            "blueprints",
            "offsite_links",
        }
        unknown = set(fields) - _ALLOWED
        if unknown:
            raise ValueError(f"update_job: unknown fields {unknown}")

        # Serialise datetime, list and dict (JSON blob) values. dict handling is
        # required for geo_report/fix_focus — a raw dict is not a valid SQLite
        # bind parameter, so it must be JSON-encoded here (read back via json.loads).
        serialised = {}
        for k, v in fields.items():
            if isinstance(v, datetime):
                serialised[k] = v.isoformat()
            elif isinstance(v, (list, dict)):
                serialised[k] = json.dumps(v)
            else:
                serialised[k] = v

        set_clause = ", ".join(f"{k} = ?" for k in serialised)
        values = list(serialised.values()) + [job_id]
        await self._db.execute(
            f"UPDATE crawl_jobs SET {set_clause} WHERE job_id = ?", values
        )
        await self._db.commit()

    # ── Page storage ───────────────────────────────────────────────────────

    async def save_pages(self, pages: list[CrawledPage]) -> None:
        rows = [_page_to_row(p) for p in pages]
        await self._db.executemany(
            """
            INSERT OR REPLACE INTO crawled_pages VALUES
              (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        await self._db.commit()

    async def get_pages(self, job_id: str) -> list[CrawledPage]:
        async with self._db.execute(
            "SELECT * FROM crawled_pages WHERE job_id = ?", (job_id,)
        ) as cursor:
            rows = await cursor.fetchall()
        return [_row_to_page(dict(r)) for r in rows]

    # ── Issue storage ──────────────────────────────────────────────────────

    async def save_issues(self, issues: list[Issue]) -> None:
        rows = [_issue_to_row(i) for i in issues]
        await self._db.executemany(
            """
            INSERT OR REPLACE INTO issues (
                issue_id, job_id, page_id, page_url, link_id, category, severity,
                issue_code, description, recommendation, impact, priority_rank,
                effort, human_description, what_it_is, impact_desc, how_to_fix, extra,
                fixability, confidence_label
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        await self._db.commit()

    async def get_issues(
        self,
        job_id: str,
        *,
        category: str | None = None,
        severity: str | None = None,
        page: int = 1,
        limit: int = 50,
    ) -> tuple[list[Issue], int]:
        """Return (issues_on_page, total_count) with optional filters."""
        conditions = ["job_id = ?"]
        params: list[Any] = [job_id]

        if category is not None:
            conditions.append("category = ?")
            params.append(category)
        if severity is not None:
            conditions.append("severity = ?")
            params.append(severity)

        where = " AND ".join(conditions)

        # Total count
        async with self._db.execute(
            f"SELECT COUNT(*) FROM issues WHERE {where}", params
        ) as cursor:
            total = (await cursor.fetchone())[0]

        # Paginated results — priority-rank first, then severity, then category
        offset = (page - 1) * limit
        async with self._db.execute(
            f"""
            SELECT * FROM issues
            WHERE {where}
            ORDER BY {_PRIORITY_ORDER}, {_SEVERITY_ORDER}, category
            LIMIT ? OFFSET ?
            """,
            params + [limit, offset],
        ) as cursor:
            rows = await cursor.fetchall()

        return [_row_to_issue(dict(r)) for r in rows], total

    async def get_all_issues(self, job_id: str) -> list[Issue]:
        async with self._db.execute(
            f"""
            SELECT * FROM issues WHERE job_id = ?
            ORDER BY {_PRIORITY_ORDER}, {_SEVERITY_ORDER}, category
            """,
            (job_id,),
        ) as cursor:
            rows = await cursor.fetchall()
        return [_row_to_issue(dict(r)) for r in rows]

    async def get_issues_for_urls(self, job_id: str, urls: list[str]) -> list[Issue]:
        """Issues for a specific set of page URLs (CLN7 / P9: avoid loading and
        reconstructing every Issue in the job just to grade the paginated slice)."""
        if not urls:
            return []
        placeholders = ",".join("?" * len(urls))
        async with self._db.execute(
            f"SELECT * FROM issues WHERE job_id = ? AND page_url IN ({placeholders})",
            (job_id, *urls),
        ) as cursor:
            rows = await cursor.fetchall()
        return [_row_to_issue(dict(r)) for r in rows]

    # ── Link storage ───────────────────────────────────────────────────────

    async def save_links(self, links: list[Link]) -> None:
        rows = [_link_to_row(lk) for lk in links]
        await self._db.executemany(
            """
            INSERT OR REPLACE INTO links VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        await self._db.commit()

    async def delete_issues_for_url(self, job_id: str, page_url: str) -> int:
        """Delete all issues for a specific page URL and return the count deleted."""
        cursor = await self._db.execute(
            "DELETE FROM issues WHERE job_id = ? AND page_url = ?",
            (job_id, page_url),
        )
        await self._db.commit()
        return cursor.rowcount

    async def delete_issues_by_code_and_url(self, job_id: str, issue_code: str, page_url: str) -> int:
        """Delete issues matching a specific code and page_url. Returns count deleted."""
        cursor = await self._db.execute(
            "DELETE FROM issues WHERE job_id = ? AND issue_code = ? AND page_url = ?",
            (job_id, issue_code, page_url),
        )
        await self._db.commit()
        return cursor.rowcount

    async def update_issue_extra(self, job_id: str, issue_code: str, page_url: str, extra: dict) -> bool:
        """Update the extra JSON field for a specific issue. Returns True if a row was updated."""
        result = await self._db.execute(
            "UPDATE issues SET extra = ? WHERE job_id = ? AND issue_code = ? AND page_url = ?",
            (json.dumps(extra), job_id, issue_code, page_url),
        )
        await self._db.commit()
        return result.rowcount > 0

    async def delete_broken_link_issues_for_source(self, job_id: str, source_url: str) -> int:
        """Delete broken-link issues linked to *source_url* as the source page.

        Two strategies, both needed for robustness:
        1. issues with extra.source_url = source_url (new crawls with extra column populated)
        2. issues with page_url IN (target_urls from links table for this source_url)
           — covers issues from crawls before the extra column was added
        """
        # Strategy 1: extra.source_url match
        cursor1 = await self._db.execute(
            """
            DELETE FROM issues
            WHERE job_id = ?
              AND category = 'broken_link'
              AND json_extract(extra, '$.source_url') = ?
            """,
            (job_id, source_url),
        )
        count = cursor1.rowcount

        # Strategy 2: cross-reference links table (covers legacy data without extra column)
        cursor2 = await self._db.execute(
            """
            DELETE FROM issues
            WHERE job_id = ?
              AND category = 'broken_link'
              AND page_url IN (
                  SELECT target_url FROM links
                  WHERE job_id = ? AND source_url = ?
              )
            """,
            (job_id, job_id, source_url),
        )
        count += cursor2.rowcount

        await self._db.commit()
        return count

    async def get_broken_link_codes_for_source(self, job_id: str, source_url: str) -> set[str]:
        """Return the set of broken-link issue codes for issues linked to *source_url*.

        Combines extra.source_url lookup (new data) with links-table cross-reference (legacy data).
        """
        async with self._db.execute(
            """
            SELECT DISTINCT issue_code FROM issues
            WHERE job_id = ?
              AND category = 'broken_link'
              AND (
                json_extract(extra, '$.source_url') = ?
                OR page_url IN (
                    SELECT target_url FROM links
                    WHERE job_id = ? AND source_url = ?
                )
              )
            """,
            (job_id, source_url, job_id, source_url),
        ) as cursor:
            rows = await cursor.fetchall()
        return {r[0] for r in rows}

    async def get_links_by_target(self, job_id: str, target_url: str) -> list[dict]:
        """Return links records where target_url matches, for a given job.

        Matches with and without a trailing slash. The UI passes the issue's
        `page_url` (crawler-normalised, no trailing slash) while `links.target_url`
        holds the href as authored, which on WordPress usually has one — so an
        exact match silently returned [] and "Show Source Pages" opened onto
        nothing. Same class as the Performance Ledger join key (P5: when one
        instance of a bug is found, fix its siblings in the same change).
        """
        bare = (target_url or "").rstrip("/")
        async with self._db.execute(
            """
            SELECT source_url, target_url, link_text, link_type
              FROM links
             WHERE job_id = ? AND (target_url = ? OR target_url = ?)
             ORDER BY source_url
            """,
            (job_id, bare, f"{bare}/"),
        ) as cursor:
            rows = await cursor.fetchall()
        return [dict(r) for r in rows]

    # ── Summary ────────────────────────────────────────────────────────────

    async def get_summary(self, job_id: str) -> dict:
        """Return aggregated issue counts for a job (spec API §6.4)."""
        job = await self.get_job(job_id)
        if job is None:
            return {}

        # Count by severity
        async with self._db.execute(
            "SELECT severity, COUNT(*) FROM issues WHERE job_id = ? GROUP BY severity",
            (job_id,),
        ) as cursor:
            severity_rows = await cursor.fetchall()
        by_severity = {"critical": 0, "warning": 0, "info": 0}
        for row in severity_rows:
            by_severity[row[0]] = row[1]

        # Count by category (Phase 1 only). Three maps, because a category tile is
        # a BUTTON: its number is a promise about the list it opens, and that list
        # is filtered by the job's info_detail. Before P5.2 the tile showed the
        # stored count, so at `key` a `metadata` tile read 2 and opened an empty
        # list. `by_category` stays the FOUND count (same contract as by_severity);
        # `by_category_scored` is what the health score charged and what the list
        # shows; `by_category_excluded` is what the tile must disclose, because a
        # bare 0 is indistinguishable from a clean category (P31).
        kept_info = _kept_info_sql(job.settings.info_detail)
        async with self._db.execute(
            f"""
            SELECT category,
                   COUNT(*)                                                      AS stored,
                   SUM(CASE WHEN severity = 'info' AND NOT ({kept_info})
                            THEN 0 ELSE 1 END)                                   AS scored,
                   SUM(CASE WHEN severity = 'info' AND NOT ({kept_info})
                            THEN 1 ELSE 0 END)                                   AS excluded
            FROM issues WHERE job_id = ? GROUP BY category
            """,
            (job_id,),
        ) as cursor:
            category_rows = await cursor.fetchall()
        by_category: dict[str, int] = {c: 0 for c in PHASE_1_CATEGORIES}
        by_category_scored: dict[str, int] = {c: 0 for c in PHASE_1_CATEGORIES}
        by_category_excluded: dict[str, int] = {c: 0 for c in PHASE_1_CATEGORIES}
        for row in category_rows:
            cat = row[0]
            if cat in PHASE_1_CATEGORIES:
                by_category[cat] = row[1]
                by_category_scored[cat] = row[2] or 0
                by_category_excluded[cat] = row[3] or 0

        total_issues = sum(by_severity.values())

        # Count pages with HTTP errors (4xx / 5xx)
        async with self._db.execute(
            "SELECT COUNT(*) FROM crawled_pages WHERE job_id = ? AND status_code >= 400",
            (job_id,),
        ) as cursor:
            row = await cursor.fetchone()
        pages_with_errors = row[0] if row else 0

        suppressed = await self.get_suppressed_codes()
        _suppressed_set = set(suppressed) if suppressed else None
        # Info detail (2026-09-01): the scan's setting is the audit's scope.
        # Both scores move under the same rule so they cannot disagree about
        # what counts. The stored by_severity counts are NOT touched.
        info_detail = job.settings.info_detail
        health_score, _ = await _compute_v15_health_score(
            self._db, job_id, by_severity, job.pages_crawled,
            suppressed_codes=_suppressed_set, info_detail=info_detail,
        )
        # Agent-readiness Phase 1 (WP6): a separate "Agent Health" score.
        agent_health_score, agent_breakdown = await _compute_agent_health_score(
            self._db, job_id, job.pages_crawled,
            suppressed_codes=_suppressed_set, info_detail=info_detail,
        )
        info_by_tier, info_scored, info_excluded = await self._info_tier_counts(job_id, info_detail)

        # Load discovery info from job record
        robots_info = None
        sitemap_info = None
        try:
            async with self._db.execute(
                "SELECT robots_txt_found, robots_txt_rules, sitemap_found, sitemap_url_found, sitemap_url_count FROM crawl_jobs WHERE job_id = ?",
                (job_id,),
            ) as cursor:
                row = await cursor.fetchone()
            if row:
                robots_info = {
                    "found": bool(row[0]) if row[0] is not None else None,
                    "rules": json.loads(row[1]) if row[1] else [],
                }
                sitemap_info = {
                    "found": bool(row[2]) if row[2] is not None else None,
                    "url": row[3],
                    "url_count": row[4] or 0,
                }
        except (aiosqlite.DatabaseError, json.JSONDecodeError) as e:
            logger.warning(f"Could not load discovery info for job {job_id}: {e}")

        summary = {
            "target_url": job.target_url,
            "pages_crawled": job.pages_crawled,
            "pages_with_errors": pages_with_errors,
            "total_issues": total_issues,
            "by_severity": by_severity,
            "by_category": by_category,
            # P5.2: `scored + excluded == stored` per category, always — the same
            # invariant info_scored/info_excluded carries for severity.
            "by_category_scored": by_category_scored,
            "by_category_excluded": by_category_excluded,
            "health_score": health_score,
            "agent_health_score": agent_health_score,
            # Info detail (2026-09-01): what the score counted and what it left
            # out. `info_scored + info_excluded == by_severity.info`, always —
            # a higher score must carry the reason it is higher (P31).
            "info_detail": info_detail,
            "info_by_tier": info_by_tier,
            "info_scored": info_scored,
            "info_excluded": info_excluded,
            "agent_readiness": {
                "score": agent_health_score,
                "breakdown": agent_breakdown,
            },
            # O2: whether ORPHAN_PAGE ran and over how much of the site.
            # Suppressed (partial scan / truncated / cancelled) yields zero
            # orphans, which must never render as "no orphans found" (P31).
            # None on audits crawled before this field existed.
            "orphan_detection": job.orphan_detection,
            # AF10: the sitemap declares N URLs; if we fetched N-k the reader
            # must be able to see which k and why.
            "sitemap_coverage": job.sitemap_coverage,
            # C1: an unchecked category is "not checked", not a clean zero.
            "analysis_coverage": job.analysis_coverage,
            # S1: what the health score was computed OVER. A partial scan
            # scores 100 for categories it never ran, so the number must
            # carry its basis or it invites a false comparison.
            "health_score_basis": health_score_basis(
                job.analysis_coverage, job.settings, job.pages_crawled),
            "robots_txt": robots_info,
            "sitemap": sitemap_info,
            # Phase 4 U4.4: the panel shows a stored audit on reload (P25 —
            # the job had it, the PDF printed it, the summary never carried it).
            "wp_audit": job.wp_audit,
        }
        # P6.1 — the catalogue codes carrying `needs_full_crawl` cannot fire on
        # the single-page path. Only one of them (ORPHAN_PAGE, via
        # orphan_detection) was disclosed, so a one-page job scored 100 and read
        # as a clean audit. Derived from the registry, never mirrored.
        #
        # Present ONLY on a single-page job: `[]` on a full crawl would be one
        # more field asserting that nothing was skipped, which is the failure
        # this repo has already hit twice (`info_excluded: 0`,
        # `categories_unscored: []`). Absence is the honest encoding.
        if getattr(job.settings, "single_page", False):
            from api.crawler.checkers.registry import (
                CHECKS_NOT_RUN_REASON,
                checks_a_single_page_scan_cannot_run,
            )

            summary["checks_not_run"] = checks_a_single_page_scan_cannot_run()
            summary["checks_not_run_reason"] = CHECKS_NOT_RUN_REASON
        return summary

    async def get_info_excluded_report(self, job_id: str, info_detail: str) -> dict:
        """``{hidden, by_tier}`` for the rows this level leaves out, job-wide.

        The same shape and the same meaning as ``info_tier_filter.apply_info_detail``'s
        report — the REMOVED rows per tier, zero tiers omitted — so `/pages`'
        `info_filtered` block says what its siblings' does. Note this is NOT
        ``_info_tier_counts``'s ``by_tier``, which counts *every* info row by tier;
        putting that under the same key would give one field name two meanings
        (P13).

        Job-wide because `/pages`' disclosure cannot be summed from the rows it
        returns: the level can remove a page from the list entirely, and that
        page's excluded rows are then on no returned row at all.
        """
        from api.crawler.checkers.registry import info_row_excluded, info_tier

        async with self._db.execute(
            "SELECT impact, COUNT(*) FROM issues WHERE job_id = ? AND severity = 'info' "
            "GROUP BY impact",
            (job_id,),
        ) as cursor:
            rows = await cursor.fetchall()
        by_tier: dict[str, int] = {}
        for impact, n in rows:
            impact = impact or 0
            if info_row_excluded(impact, info_detail):
                tier = info_tier(impact) or "low"
                by_tier[tier] = by_tier.get(tier, 0) + n
        return {"hidden": sum(by_tier.values()), "by_tier": by_tier}

    async def _info_tier_counts(self, job_id: str, info_detail: str) -> tuple[dict, int, int]:
        """(by_tier, scored, excluded) over the job's STORED info rows.

        Tiered by the stored impact — the same value the score charges — so
        the breakdown and the score describe the same rows (P8).
        """
        from api.crawler.checkers.registry import info_row_excluded, info_tier
        async with self._db.execute(
            "SELECT impact, COUNT(*) FROM issues WHERE job_id = ? AND severity = 'info' "
            "GROUP BY impact",
            (job_id,),
        ) as cursor:
            rows = await cursor.fetchall()
        by_tier = {"high": 0, "medium": 0, "low": 0}
        scored = excluded = 0
        for impact, n in rows:
            impact = impact or 0
            tier = info_tier(impact) or "low"
            by_tier[tier] += n
            if info_row_excluded(impact, info_detail):
                excluded += n
            else:
                scored += n
        return by_tier, scored, excluded

    async def get_crawled_urls(self, job_id: str) -> set[str]:
        """Every URL crawled in this job.

        Membership asked as membership. The advisor previously answered "is this
        URL in the job?" with `get_pages_with_issue_counts`, which orders by issue
        count and takes a LIMIT — so it really answered "is this one of the N worst
        pages", and a crawl larger than N false-rejected its own URLs. Raising the
        limit moved the boundary; this removes it (P9). No ordering, no window, and
        no threshold constant to keep in `docs/thresholds.md`.
        """
        async with self._db.execute(
            "SELECT url FROM crawled_pages WHERE job_id = ?", (job_id,),
        ) as cursor:
            return {row[0] for row in await cursor.fetchall()}

    # ── By-page views ─────────────────────────────────────────────────────

    async def get_pages_with_issue_counts(
        self,
        job_id: str,
        *,
        min_severity: str | None = None,
        page: int = 1,
        limit: int = 50,
        info_detail: str = "all",
    ) -> tuple[list[dict], int, int]:
        """Return crawled pages with aggregated issue counts, sorted by total issues desc.

        Each entry is a dict:
          {url, status_code, issue_counts: {total, critical, warning, info, info_excluded}}

        Info detail (2026-09-01): ``total`` and ``info`` count the rows the
        scan's level keeps — the same rows the page's grade charges — and
        ``info_excluded`` names what it left out, so By Page can never list a
        page as "3 issues" whose drawer shows none.

        When *min_severity* is set, only pages that have at least one issue of
        that severity (or higher) are returned.
        Severity ordering: critical > warning > info.

        Returns ``(rows, total, pages_hidden)``. ``pages_hidden`` is how many
        pages qualify for this *min_severity* at ``all`` and do **not** qualify at
        *info_detail* — the pages the level removed from the caller's list. It is
        NOT "pages that lost a row": a page that loses an info row and still
        qualifies is still listed, and counting it would over-report. The filter
        has agreed with the score since 2026-09-01; what it never did was say so,
        and a page absent from a filtered list leaves no other trace (P31).
        """
        _SEVERITY_RANK = {"critical": 1, "warning": 2, "info": 3}
        min_rank = _SEVERITY_RANK.get(min_severity, 4) if min_severity else 4

        # An info row is "kept" when its stored impact clears the level's floor
        # (registry.INFO_DETAIL_MIN_IMPACT); `none` keeps no info row. Same
        # predicate as info_row_excluded, expressed in SQL.
        kept_info = _kept_info_sql(info_detail, "i.")

        # Aggregate issue counts per page URL for this job
        async with self._db.execute(
            f"""
            SELECT
                cp.url,
                cp.status_code,
                SUM(CASE WHEN i.issue_id IS NULL THEN 0
                         WHEN i.severity = 'info' AND NOT ({kept_info}) THEN 0
                         ELSE 1 END)                                       AS total,
                SUM(CASE WHEN i.severity = 'critical' THEN 1 ELSE 0 END)  AS critical,
                SUM(CASE WHEN i.severity = 'warning'  THEN 1 ELSE 0 END)  AS warning,
                SUM(CASE WHEN i.severity = 'info' AND ({kept_info}) THEN 1 ELSE 0 END) AS info,
                SUM(CASE WHEN i.severity = 'info' AND NOT ({kept_info}) THEN 1 ELSE 0 END) AS info_excluded
            FROM crawled_pages cp
            LEFT JOIN issues i ON i.page_url = cp.url AND i.job_id = cp.job_id
            WHERE cp.job_id = ?
            GROUP BY cp.url, cp.status_code
            ORDER BY total DESC, cp.url
            """,
            (job_id,),
        ) as cursor:
            all_rows = await cursor.fetchall()

        # Apply min_severity filter in Python (simpler than SQL HAVING with rank)
        def _qualifies(r, *, at_all: bool) -> bool:
            # `at_all` asks the same question ignoring the level, so the two
            # answers differ exactly on the pages the level removed.
            info = (r["info"] + r["info_excluded"]) if at_all else r["info"]
            return bool(
                (1 <= min_rank and r["critical"] > 0)
                or (2 <= min_rank and r["warning"] > 0)
                or (3 <= min_rank and info > 0)
            )

        pages_hidden = 0
        if min_severity:
            filtered = []
            for row in all_rows:
                r = dict(row)
                if _qualifies(r, at_all=False):
                    filtered.append(r)
                elif _qualifies(r, at_all=True):
                    pages_hidden += 1
        else:
            # An unfiltered By Page lists every crawled page whatever the level,
            # so the level hides none of them.
            filtered = [dict(r) for r in all_rows]

        total_count = len(filtered)
        offset = (page - 1) * limit
        sliced = filtered[offset : offset + limit]

        result = [
            {
                "url": r["url"],
                "status_code": r["status_code"],
                "issue_counts": {
                    "total": r["total"] or 0,
                    "critical": r["critical"] or 0,
                    "warning": r["warning"] or 0,
                    "info": r["info"] or 0,
                    "info_excluded": r["info_excluded"] or 0,
                },
            }
            for r in sliced
        ]
        return result, total_count, pages_hidden

    async def get_page_issues_by_url(
        self, job_id: str, url: str
    ) -> tuple[CrawledPage | None, dict[str, list[Issue]]]:
        """Return (page, issues_by_category) for a specific crawled URL.

        Returns (None, {}) if the URL was not crawled in this job.
        Issues within each category are sorted critical-first.
        """
        async with self._db.execute(
            "SELECT * FROM crawled_pages WHERE job_id = ? AND url = ?",
            (job_id, url),
        ) as cursor:
            row = await cursor.fetchone()

        if row is None:
            return None, {}

        crawled_page = _row_to_page(dict(row))

        async with self._db.execute(
            f"""
            SELECT * FROM issues
            WHERE job_id = ? AND page_url = ?
            ORDER BY {_SEVERITY_ORDER}, category
            """,
            (job_id, url),
        ) as cursor:
            issue_rows = await cursor.fetchall()

        by_category: dict[str, list[Issue]] = {}
        for r in issue_rows:
            issue = _row_to_issue(dict(r))
            by_category.setdefault(issue.category, []).append(issue)

        return crawled_page, by_category

    # ── TTL cleanup ────────────────────────────────────────────────────────

    async def cleanup_expired_jobs(self, ttl_days: int = _DEFAULT_TTL_DAYS) -> int:
        """Delete jobs older than *ttl_days* days and their associated data.

        Returns the number of jobs deleted.
        """
        cutoff = datetime.now(timezone.utc) - timedelta(days=ttl_days)
        cutoff_iso = cutoff.isoformat()

        async with self._db.execute(
            "SELECT job_id FROM crawl_jobs WHERE started_at < ?", (cutoff_iso,)
        ) as cursor:
            rows = await cursor.fetchall()

        expired_ids = [r[0] for r in rows]
        if not expired_ids:
            return 0

        placeholders = ",".join("?" * len(expired_ids))
        for table in ("issues", "crawled_pages", "links", "fixes", "fixed_issues", "images"):
            await self._db.execute(
                f"DELETE FROM {table} WHERE job_id IN ({placeholders})", expired_ids
            )
        await self._db.execute(
            f"DELETE FROM crawl_jobs WHERE job_id IN ({placeholders})", expired_ids
        )
        await self._db.commit()

        logger.info(
            "expired_jobs_cleaned",
            extra={"count": len(expired_ids), "ttl_days": ttl_days},
        )
        return len(expired_ids)

    # ── Fix Manager (v2.0) ─────────────────────────────────────────────────

    async def save_fixes(self, fixes: list[dict]) -> None:
        """Insert or replace a list of fix dicts (from wp_fixer.generate_fixes)."""
        if not fixes:
            return
        db = self._db
        assert db is not None
        await db.executemany(
            """
            INSERT OR IGNORE INTO fixes
                (id, job_id, issue_code, page_url, wp_post_id, wp_post_type,
                 field, label, current_value, proposed_value, status, error, applied_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    f["id"], f["job_id"], f["issue_code"], f["page_url"],
                    f.get("wp_post_id"), f.get("wp_post_type"),
                    f["field"], f["label"],
                    f.get("current_value"), f.get("proposed_value", ""),
                    f.get("status", "pending"), f.get("error"), f.get("applied_at"),
                )
                for f in fixes
            ],
        )
        await db.commit()

    async def get_fixes(self, job_id: str) -> list[dict]:
        """Return all fix dicts for *job_id* ordered by page_url then field."""
        db = self._db
        assert db is not None
        async with db.execute(
            """
            SELECT id, job_id, issue_code, page_url, wp_post_id, wp_post_type,
                   field, label, current_value, proposed_value, status, error, applied_at
            FROM fixes
            WHERE job_id = ?
            ORDER BY page_url, field
            """,
            (job_id,),
        ) as cursor:
            rows = await cursor.fetchall()
        return [dict(r) for r in rows]

    async def update_fix(self, fix_id: str, **fields: object) -> None:
        """Update one or more columns on a fix record."""
        if not fields:
            return
        db = self._db
        assert db is not None
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        values = list(fields.values()) + [fix_id]
        await db.execute(
            f"UPDATE fixes SET {set_clause} WHERE id = ?",
            values,
        )
        await db.commit()

    async def get_fixes_by_id(self, fix_id: str) -> list[dict]:
        """Return fix row(s) matching *fix_id* (0 or 1 result)."""
        db = self._db
        assert db is not None
        async with db.execute(
            "SELECT * FROM fixes WHERE id = ?", (fix_id,)
        ) as cursor:
            rows = await cursor.fetchall()
        return [dict(r) for r in rows]

    async def delete_fixes(self, job_id: str) -> None:
        """Remove all fix records for *job_id* (allows regeneration)."""
        db = self._db
        assert db is not None
        await db.execute("DELETE FROM fixes WHERE job_id = ?", (job_id,))
        await db.commit()

    # ── Verified links ─────────────────────────────────────────────────────

    async def get_verified_links(self) -> list[dict]:
        """Return all verified link records as {url, verified_at} dicts."""
        db = self._db
        assert db is not None
        async with db.execute(
            "SELECT url, verified_at FROM verified_links ORDER BY verified_at DESC"
        ) as cursor:
            rows = await cursor.fetchall()
        return [{"url": r["url"], "verified_at": r["verified_at"]} for r in rows]

    async def add_verified_link(self, url: str) -> str:
        """Mark a URL as verified. Returns the verified_at timestamp."""
        db = self._db
        assert db is not None
        await db.execute(
            "INSERT OR REPLACE INTO verified_links (url) VALUES (?)", (url,)
        )
        await db.commit()
        async with db.execute(
            "SELECT verified_at FROM verified_links WHERE url = ?", (url,)
        ) as cursor:
            row = await cursor.fetchone()
        return row["verified_at"] if row else ""

    async def remove_verified_link(self, url: str) -> bool:
        """Remove a URL from the verified list. Returns True if it existed."""
        db = self._db
        assert db is not None
        async with db.execute(
            "SELECT 1 FROM verified_links WHERE url = ?", (url,)
        ) as cursor:
            existed = await cursor.fetchone() is not None
        await db.execute("DELETE FROM verified_links WHERE url = ?", (url,))
        await db.commit()
        return existed

    async def get_verified_link_urls(self) -> set[str]:
        """Return the set of all verified URLs (for engine to check efficiently)."""
        db = self._db
        assert db is not None
        async with db.execute("SELECT url FROM verified_links") as cursor:
            rows = await cursor.fetchall()
        return {r["url"] for r in rows}

    # ── Fix history ────────────────────────────────────────────────────────

    async def record_fixed_issues(self, job_id: str, page_url: str, codes: list[str]) -> None:
        """Record that the given issue codes were resolved on page_url during a rescan."""
        db = self._db
        assert db is not None
        rows = [(job_id, page_url, code) for code in codes]
        await db.executemany(
            "INSERT INTO fixed_issues (job_id, page_url, issue_code) VALUES (?, ?, ?)",
            rows,
        )
        await db.commit()

    async def get_fix_history(self, job_id: str) -> list[dict]:
        """Return all fixed-issue records for a job, newest first."""
        db = self._db
        assert db is not None
        async with db.execute(
            "SELECT page_url, issue_code, fixed_at FROM fixed_issues "
            "WHERE job_id = ? ORDER BY fixed_at DESC",
            (job_id,),
        ) as cursor:
            rows = await cursor.fetchall()
        return [
            {"page_url": r["page_url"], "issue_code": r["issue_code"], "fixed_at": r["fixed_at"]}
            for r in rows
        ]

    # ── Suppressed issue codes ─────────────────────────────────────────────

    # ── F1: per-domain issue filter (presentational; never affects scoring) ──

    async def get_domain_filters(self, domain: str) -> list[dict]:
        """Return this domain's filter rules. Domain is normalised first, so
        every spelling of a site addresses one rule set."""
        from api.services.domain_filter import normalise_filter_domain
        db = self._db
        assert db is not None
        async with db.execute(
            "SELECT issue_code, severity FROM domain_issue_filters "
            "WHERE domain = ? ORDER BY created_at",
            (normalise_filter_domain(domain),),
        ) as cursor:
            rows = await cursor.fetchall()
        return [{"issue_code": r[0], "severity": r[1]} for r in rows]

    async def add_domain_filter(
        self, domain: str, *, issue_code: str | None = None,
        severity: str | None = None,
    ) -> None:
        """Add one rule (no-op if identical). Exactly one of issue_code /
        severity is expected; the router validates that before calling."""
        from api.services.domain_filter import normalise_filter_domain
        db = self._db
        assert db is not None
        await db.execute(
            "INSERT OR IGNORE INTO domain_issue_filters (domain, issue_code, severity) "
            "VALUES (?, ?, ?)",
            (normalise_filter_domain(domain), issue_code, severity),
        )
        await db.commit()

    async def remove_domain_filter(
        self, domain: str, *, issue_code: str | None = None,
        severity: str | None = None,
    ) -> None:
        """Remove one rule (no-op if absent)."""
        from api.services.domain_filter import normalise_filter_domain
        db = self._db
        assert db is not None
        await db.execute(
            "DELETE FROM domain_issue_filters WHERE domain = ? "
            "AND issue_code IS ? AND severity IS ?",
            (normalise_filter_domain(domain), issue_code, severity),
        )
        await db.commit()

    async def get_suppressed_codes(self) -> list[str]:
        """Return all issue codes suppressed from the health score (global, not per-job)."""
        db = self._db
        assert db is not None
        async with db.execute(
            "SELECT issue_code FROM suppressed_issue_codes ORDER BY suppressed_at"
        ) as cursor:
            rows = await cursor.fetchall()
        return [r[0] for r in rows]

    async def add_suppressed_code(self, code: str) -> None:
        """Add an issue code to the suppressed list (no-op if already suppressed)."""
        db = self._db
        assert db is not None
        await db.execute(
            "INSERT OR IGNORE INTO suppressed_issue_codes (issue_code) VALUES (?)",
            (code,),
        )
        await db.commit()

    async def remove_suppressed_code(self, code: str) -> None:
        """Remove an issue code from the suppressed list (no-op if not present)."""
        db = self._db
        assert db is not None
        await db.execute(
            "DELETE FROM suppressed_issue_codes WHERE issue_code = ?",
            (code,),
        )
        await db.commit()

    # ── Exempt anchor URLs ─────────────────────────────────────────────────

    async def get_exempt_anchor_urls(self) -> list[dict]:
        """Return all URLs exempt from LINK_EMPTY_ANCHOR (global, not per-job)."""
        db = self._db
        assert db is not None
        async with db.execute(
            "SELECT url, note, added_at FROM exempt_anchor_urls ORDER BY added_at DESC"
        ) as cursor:
            rows = await cursor.fetchall()
        return [{"url": r[0], "note": r[1], "added_at": r[2]} for r in rows]

    async def add_exempt_anchor_url(self, url: str, note: str = "") -> None:
        """Add a URL to the exempt list (no-op if already present)."""
        db = self._db
        assert db is not None
        await db.execute(
            "INSERT OR REPLACE INTO exempt_anchor_urls (url, note) VALUES (?, ?)",
            (url, note),
        )
        await db.commit()

    async def remove_exempt_anchor_url(self, url: str) -> None:
        """Remove a URL from the exempt list (no-op if not present)."""
        db = self._db
        assert db is not None
        await db.execute("DELETE FROM exempt_anchor_urls WHERE url = ?", (url,))
        await db.commit()

    async def get_exempt_anchor_url_set(self) -> set[str]:
        """Return the exempt URLs as a set for fast lookup during crawl."""
        rows = await self.get_exempt_anchor_urls()
        return {r["url"] for r in rows}

    # ── Ignored image patterns ──────────────────────────────────────────────

    async def get_ignored_image_patterns(self) -> list[dict]:
        """Return all ignored image URL patterns (global, not per-job)."""
        db = self._db
        assert db is not None
        async with db.execute(
            "SELECT pattern, note, added_at FROM ignored_image_patterns ORDER BY added_at DESC"
        ) as cursor:
            rows = await cursor.fetchall()
        return [{"pattern": r[0], "note": r[1], "added_at": r[2]} for r in rows]

    async def add_ignored_image_pattern(self, pattern: str, note: str = "") -> None:
        """Add a URL pattern to the ignored list (substring match)."""
        db = self._db
        assert db is not None
        await db.execute(
            "INSERT OR REPLACE INTO ignored_image_patterns (pattern, note) VALUES (?, ?)",
            (pattern.strip(), note),
        )
        await db.commit()

    async def remove_ignored_image_pattern(self, pattern: str) -> None:
        """Remove a pattern from the ignored list."""
        db = self._db
        assert db is not None
        await db.execute("DELETE FROM ignored_image_patterns WHERE pattern = ?", (pattern.strip(),))
        await db.commit()

    async def get_ignored_image_pattern_list(self) -> list[str]:
        """Return patterns as a list for filtering during issue checks."""
        rows = await self.get_ignored_image_patterns()
        return [r["pattern"] for r in rows]

    # ── Image analysis (v1.9image) ──────────────────────────────────────────

    async def save_images(self, images: list[ImageInfo]) -> None:
        """Save a batch of ImageInfo records for a job."""
        if not images:
            return
        db = self._db
        assert db is not None
        rows = [_image_to_row(img) for img in images]
        await db.executemany(
            """
            INSERT OR REPLACE INTO images (
                job_id, url, page_url, alt, title, caption, description,
                filename, format,
                width, height, declared_width, declared_height,
                file_size_bytes, load_time_ms, http_status,
                is_lazy_loaded, has_srcset, srcset_candidates, is_decorative,
                surrounding_text, content_hash,
                performance_score, accessibility_score, semantic_score,
                technical_score, overall_score, issues, data_source,
                long_description, geo_entities_detected, geo_location_used, ai_analysis_metadata
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        await db.commit()

    async def get_images(
        self,
        job_id: str,
        *,
        page: int = 1,
        limit: int = 50,
        sort_by: str = "score",
    ) -> list[ImageInfo]:
        """Return images for a job with pagination and sorting."""
        db = self._db
        assert db is not None

        # Sorting options
        if sort_by == "size":
            order_clause = "file_size_bytes DESC NULLS LAST"
        elif sort_by == "load_time":
            order_clause = "load_time_ms DESC NULLS LAST"
        else:  # default: score (lowest first = worst images first)
            order_clause = "overall_score ASC"

        offset = (page - 1) * limit
        async with db.execute(
            f"""
            SELECT * FROM images
            WHERE job_id = ?
            ORDER BY {order_clause}
            LIMIT ? OFFSET ?
            """,
            (job_id, limit, offset),
        ) as cursor:
            rows = await cursor.fetchall()
        return [_row_to_image(dict(r)) for r in rows]

    async def get_image_summary(self, job_id: str) -> dict:
        """Return image health summary for a job."""
        db = self._db
        assert db is not None

        # Total and analyzed counts
        async with db.execute(
            "SELECT COUNT(*) FROM images WHERE job_id = ?",
            (job_id,),
        ) as cursor:
            row = await cursor.fetchone()
        total_images = row[0] if row else 0

        # E1.4 (P25) — the coverage disclosure belongs on the summary, so every
        # surface (GUI card, PDF, Excel) reads it from one place instead of each
        # plumbing the job through separately.
        async with db.execute(
            "SELECT images_seen_total, images_collected, images_measured, "
            "images_measurable FROM crawl_jobs WHERE job_id = ?",
            (job_id,),
        ) as cursor:
            cap_row = await cursor.fetchone()
        seen_total = cap_row[0] if cap_row else None
        collected = cap_row[1] if cap_row else None
        # IM1 — the same disclosure for the dimension pass. Five image checks
        # are sound only over measured images; an unmeasured one is "not
        # checked" and must not be rendered as clean.
        measured = cap_row[2] if cap_row else None
        measurable = cap_row[3] if cap_row else None

        if total_images == 0:
            return {
                "total_images": 0,
                "images_analyzed": 0,
                "images_with_metadata": 0,
                # P2: with nothing measured there is no score to report. 100 here
                # would read as "your images are perfect" (E7.4b).
                "image_health_score": None,
                "by_issue": {},
                "by_format": {},
                "total_size_kb": 0,
                "avg_load_time_ms": 0,
                "avg_score": None,
                "images_seen_total": seen_total,
                "images_collected": collected,
                "images_measured": measured,
                "images_measurable": measurable,
            }

        # Analyzed = those with http_status > 0 (full fetch)
        async with db.execute(
            "SELECT COUNT(*) FROM images WHERE job_id = ? AND data_source = 'full_fetch'",
            (job_id,),
        ) as cursor:
            row = await cursor.fetchone()
        images_analyzed = row[0] if row else 0

        # Images with metadata (crawl_meta or full_fetch)
        async with db.execute(
            "SELECT COUNT(*) FROM images WHERE job_id = ? AND data_source IN ('crawl_meta', 'full_fetch')",
            (job_id,),
        ) as cursor:
            row = await cursor.fetchone()
        images_with_metadata = row[0] if row else 0

        # Average scores — include all images that have been scored
        # (file_size_bytes is populated from HEAD requests during crawl)
        async with db.execute(
            """
            SELECT
                AVG(overall_score) as avg_score,
                AVG(load_time_ms) as avg_load_time
            FROM images
            WHERE job_id = ? AND file_size_bytes IS NOT NULL
            """,
            (job_id,),
        ) as cursor:
            row = await cursor.fetchone()
        # None, not 100. The AVG above is restricted to
        # `file_size_bytes IS NOT NULL`, so a scan that collected images but
        # weighed none -- an HTML-only scan, which is the common case -- got
        # NULL here and reported a perfect 100. The zero-image branch above
        # already returns None for this and cites P2/E7.4b; this is its
        # sibling, one branch down. Remediation spec 2026-11-28, item 1.4.
        avg_score = row[0] if row and row[0] is not None else None
        avg_load_time = row[1] if row and row[1] else 0

        # Total size (all images, including those analyzed during crawl)
        async with db.execute(
            """
            SELECT SUM(file_size_bytes)
            FROM images
            WHERE job_id = ?
            """,
            (job_id,),
        ) as cursor:
            row = await cursor.fetchone()
        total_size_bytes = row[0] if row and row[0] else 0

        # Count by format
        async with db.execute(
            """
            SELECT format, COUNT(*) FROM images
            WHERE job_id = ? AND format IS NOT NULL
            GROUP BY format
            """,
            (job_id,),
        ) as cursor:
            format_rows = await cursor.fetchall()
        by_format = {r[0]: r[1] for r in format_rows}

        # Count by issue code (need to parse JSON issues array)
        by_issue: dict[str, int] = {}
        async with db.execute(
            "SELECT issues FROM images WHERE job_id = ? AND issues IS NOT NULL",
            (job_id,),
        ) as cursor:
            issue_rows = await cursor.fetchall()
        for row in issue_rows:
            try:
                codes = json.loads(row[0]) if row[0] else []
                for code in codes:
                    by_issue[code] = by_issue.get(code, 0) + 1
            except (json.JSONDecodeError, TypeError):
                pass

        return {
            "total_images": total_images,
            "images_analyzed": images_analyzed,
            "images_with_metadata": images_with_metadata,
            "image_health_score": None if avg_score is None else round(avg_score),
            "by_issue": by_issue,
            "by_format": by_format,
            "total_size_kb": round(total_size_bytes / 1024) if total_size_bytes else 0,
            "avg_load_time_ms": round(avg_load_time) if avg_load_time else 0,
            "avg_score": None if avg_score is None else round(avg_score, 1),
            # E1.4 — coverage disclosure (see the zero-image branch above).
            "images_seen_total": seen_total,
            "images_collected": collected,
            # IM1 — dimension-measurement disclosure (same reason).
            "images_measured": measured,
            "images_measurable": measurable,
        }

    async def get_image_by_url(self, job_id: str, url: str) -> ImageInfo | None:
        """Get a single image by URL."""
        db = self._db
        assert db is not None
        async with db.execute(
            "SELECT * FROM images WHERE job_id = ? AND url = ?",
            (job_id, url),
        ) as cursor:
            row = await cursor.fetchone()
        if row is None:
            return None
        return _row_to_image(dict(row))

    # ── GEO Configuration (v1.9geo) - Simple config table ─────────────────

    async def save_geo_config(self, config: GeoConfig) -> None:
        """Save GEO configuration for a domain in config table."""
        db = self._db
        assert db is not None
        now = datetime.now(timezone.utc).isoformat()

        # Update timestamps
        if not config.created_at:
            config.created_at = now
        config.updated_at = now

        # Store as JSON blob with key = geo_config:{domain}
        key = f"geo_config:{config.domain}"
        value = json.dumps(config.to_dict())

        await db.execute(
            """
            INSERT INTO config (key, value, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET
                value = excluded.value,
                updated_at = excluded.updated_at
            """,
            (key, value, now),
        )
        await db.commit()
        logger.info("geo_config_saved", extra={"domain": config.domain})

    async def get_geo_config(self, domain: str) -> GeoConfig | None:
        """Get GEO configuration for a domain from config table."""
        db = self._db
        assert db is not None
        key = f"geo_config:{domain}"

        async with db.execute(
            "SELECT value FROM config WHERE key = ?",
            (key,),
        ) as cursor:
            row = await cursor.fetchone()

        if row is None:
            return None

        try:
            data = json.loads(row[0])
            return GeoConfig.from_dict(data)
        except (json.JSONDecodeError, TypeError) as e:
            logger.error("geo_config_parse_error", extra={"error": str(e), "domain": domain})
            return None

    async def delete_geo_config(self, domain: str) -> bool:
        """Delete GEO configuration for a domain from config table."""
        db = self._db
        assert db is not None
        key = f"geo_config:{domain}"

        cursor = await db.execute(
            "DELETE FROM config WHERE key = ?",
            (key,),
        )
        await db.commit()
        deleted = cursor.rowcount > 0
        if deleted:
            logger.info("geo_config_deleted", extra={"domain": domain})
        return deleted

    # ── v2.6 M2.5 / Cycle DD — AI usage persistence ─────────────────────
    # Write path: `usage_logger.UsageLogger._persist` schedules these
    # writes via asyncio.create_task; this method is therefore called
    # outside any request lifecycle. Any exception here propagates back
    # to UsageLogger._persist, which catches + logs (does NOT re-raise)
    # so a transient DB failure can't crash a fire-and-forget task.
    #
    # Read path: `get_ai_usage` is the seam M2.6 (usage aggregation API)
    # will plug into. Indexed on (customer_id, timestamp) so a typical
    # billing-period query is index-only.

    async def record_ai_usage(self, record: dict) -> None:
        """Insert one ai_usage row.

        Args:
            record: metadata dict from AIRouter / usage_logger. Caller is
                responsible for safe-key filtering (UsageLogger.record
                applies the _SAFE_METADATA_KEYS whitelist before calling
                this method). All recognised keys are optional except
                customer_id, provider, model — those are NOT NULL.

        Behaviour:
            - Missing optional keys are stored as NULL or schema defaults.
            - timestamp defaults to ``datetime.now(timezone.utc).isoformat()``
              if not supplied (UsageLogger always supplies it).
            - success defaults to 1 (truthy) if not supplied.
        """
        db = self._db
        assert db is not None

        # Required fields — fail loudly if missing so a malformed call
        # site is caught in dev. (UsageLogger validates upstream.)
        customer_id = record.get("customer_id")
        provider = record.get("provider")
        model = record.get("model")
        if not customer_id or not provider or not model:
            raise ValueError(
                f"ai_usage requires customer_id, provider, model — got "
                f"{customer_id=}, {provider=}, {model=}"
            )

        # Coerce success → 0/1 for SQLite. Accept Python bools or ints.
        success_raw = record.get("success", True)
        success = 1 if success_raw else 0

        # Coerce timestamp: default to now() if not supplied. ISO 8601 UTC
        # to match every other timestamp column in this schema.
        timestamp = record.get("timestamp") or datetime.now(timezone.utc).isoformat()

        await db.execute(
            """
            INSERT INTO ai_usage (
                customer_id, job_id, session_id, task_type,
                provider, model,
                input_tokens, output_tokens, cost_estimate_usd,
                timestamp, success, error_message
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                customer_id,
                record.get("job_id"),
                record.get("session_id"),
                record.get("task_type"),
                provider,
                model,
                int(record.get("input_token_count", 0) or 0),
                int(record.get("output_token_count", 0) or 0),
                float(record.get("cost_estimate_usd", 0.0) or 0.0),
                timestamp,
                success,
                record.get("error_message"),
            ),
        )
        await db.commit()

    async def aggregate_ai_usage(
        self,
        start_ts: str,
        end_ts: str,
        customer_id: str,
        provider: str | None = None,
    ) -> dict:
        """Aggregate ai_usage rows for one customer over a date range.

        Cycle EE (M2.6). All summation happens in SQL — no rows ever
        leave the DB layer into Python memory. Cost is summed in
        integer cents (``ROUND(cost_estimate_usd * 100)`` cast to
        INTEGER) before the final divide-by-100, so the returned float
        is cent-precise regardless of input float jitter (per the
        Cycle DD storage-as-REAL → Cycle EE reconciliation chain).

        Required:
            start_ts: ISO 8601 inclusive lower bound.
            end_ts:   ISO 8601 inclusive upper bound.
            customer_id: REQUIRED — there is no "see all customers" path
                through this method. Privacy boundary enforced here too,
                not just at the service / router layer.

        Optional:
            provider: filter to one provider only.

        Returns:
            dict shaped like :class:`api.schemas.usage.UsageReport`'s
            fields, ready to be unpacked into the Pydantic model:
                {
                    "total_calls": int,
                    "successful_calls": int,
                    "failed_calls": int,
                    "total_input_tokens": int,
                    "total_output_tokens": int,
                    "total_cost_usd": float,
                    "by_provider": list[dict],
                    "by_model": list[dict],
                }
        """
        db = self._db
        assert db is not None
        if not customer_id:
            raise ValueError(
                "aggregate_ai_usage requires a non-empty customer_id — "
                "there is no global-aggregate path through this method."
            )

        # Build the WHERE clause + parameter list once; reused by the
        # top-line and the two GROUP BY queries.
        clauses = ["customer_id = ?", "timestamp >= ?", "timestamp <= ?"]
        params: list[Any] = [customer_id, start_ts, end_ts]
        if provider is not None:
            clauses.append("provider = ?")
            params.append(provider)
        where = " AND ".join(clauses)

        # ── Top-line ────────────────────────────────────────────────────
        # Integer-cents aggregation:
        #   ROUND(cost * 100) → snap each row to nearest cent
        #   CAST(... AS INTEGER) → exact integer sum (no float jitter)
        #   SUM(...) / 100.0 → convert back to dollars
        #   ROUND(..., 2) → final guard against any sub-cent residue
        # The result is exact to 2 decimal places.
        top_sql = f"""
            SELECT
                COUNT(*)                                            AS total_calls,
                SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END)        AS successful_calls,
                SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END)        AS failed_calls,
                COALESCE(SUM(input_tokens), 0)                      AS total_input_tokens,
                COALESCE(SUM(output_tokens), 0)                     AS total_output_tokens,
                ROUND(
                    COALESCE(SUM(CAST(ROUND(cost_estimate_usd * 100) AS INTEGER)), 0) / 100.0,
                    2
                )                                                   AS total_cost_usd
            FROM ai_usage
            WHERE {where}
        """
        cursor = await db.execute(top_sql, tuple(params))
        row = await cursor.fetchone()
        top = dict(row) if row else {}

        # ── Per-provider breakdown ─────────────────────────────────────
        provider_sql = f"""
            SELECT
                provider,
                COUNT(*)                                            AS call_count,
                COALESCE(SUM(input_tokens), 0)                      AS total_input_tokens,
                COALESCE(SUM(output_tokens), 0)                     AS total_output_tokens,
                ROUND(
                    COALESCE(SUM(CAST(ROUND(cost_estimate_usd * 100) AS INTEGER)), 0) / 100.0,
                    2
                )                                                   AS total_cost_usd,
                SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END)        AS failed_count
            FROM ai_usage
            WHERE {where}
            GROUP BY provider
            ORDER BY total_cost_usd DESC
        """
        cursor = await db.execute(provider_sql, tuple(params))
        provider_rows = [dict(r) for r in await cursor.fetchall()]

        # ── Per-(provider, model) breakdown ────────────────────────────
        model_sql = f"""
            SELECT
                provider,
                model,
                COUNT(*)                                            AS call_count,
                ROUND(
                    COALESCE(SUM(CAST(ROUND(cost_estimate_usd * 100) AS INTEGER)), 0) / 100.0,
                    2
                )                                                   AS total_cost_usd
            FROM ai_usage
            WHERE {where}
            GROUP BY provider, model
            ORDER BY total_cost_usd DESC
        """
        cursor = await db.execute(model_sql, tuple(params))
        model_rows = [dict(r) for r in await cursor.fetchall()]

        return {
            "total_calls": int(top.get("total_calls") or 0),
            "successful_calls": int(top.get("successful_calls") or 0),
            "failed_calls": int(top.get("failed_calls") or 0),
            "total_input_tokens": int(top.get("total_input_tokens") or 0),
            "total_output_tokens": int(top.get("total_output_tokens") or 0),
            "total_cost_usd": float(top.get("total_cost_usd") or 0.0),
            "by_provider": provider_rows,
            "by_model": model_rows,
        }

    async def get_ai_usage(
        self,
        customer_id: str | None = None,
        from_ts: str | None = None,
        to_ts: str | None = None,
        provider: str | None = None,
        job_id: str | None = None,
        limit: int = 1000,
    ) -> list[dict]:
        """Query ai_usage rows with optional filters.

        Public read API the M2.6 aggregation endpoints will use. All
        filters are optional — passing none returns the most recent
        ``limit`` rows across all tenants. Always sorted by timestamp
        descending so the newest events are first.

        Returns:
            List of dicts shaped like the row (id, customer_id, ...).
            Empty list if no rows match. Never raises on empty result.
        """
        db = self._db
        assert db is not None

        clauses = []
        params: list[Any] = []
        if customer_id is not None:
            clauses.append("customer_id = ?")
            params.append(customer_id)
        if from_ts is not None:
            clauses.append("timestamp >= ?")
            params.append(from_ts)
        if to_ts is not None:
            clauses.append("timestamp <= ?")
            params.append(to_ts)
        if provider is not None:
            clauses.append("provider = ?")
            params.append(provider)
        if job_id is not None:
            clauses.append("job_id = ?")
            params.append(job_id)

        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        params.append(int(limit))

        cursor = await db.execute(
            f"""
            SELECT id, customer_id, job_id, session_id, task_type,
                   provider, model,
                   input_tokens, output_tokens, cost_estimate_usd,
                   timestamp, success, error_message
            FROM ai_usage
            {where}
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            tuple(params),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]

    # ── Performance Ledger (M6.2) ─────────────────────────────────────────

    async def save_performance_records(self, records: list[PerformanceRecord]) -> None:
        """Batch upsert performance records keyed on (url, period)."""
        if not records:
            return
        db = self._db
        assert db is not None
        now = datetime.now(timezone.utc).isoformat()
        await db.executemany(
            """INSERT INTO performance_ledger
               (url, period, created_at, last_technical_improvement_at,
                gsc_clicks_mo, gsc_impressions_mo, gsc_ctr_mo,
                gsc_avg_position_mo, recorded_at,
                ga4_sessions_mo, ga4_engaged_sessions_mo, ga4_engagement_rate_mo,
                ga4_conversions_mo, ga4_ai_referral_sessions_mo, index_state,
                source_generated_at, gsc_top_queries)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(url, period) DO UPDATE SET
                   created_at = COALESCE(excluded.created_at, created_at),
                   last_technical_improvement_at = COALESCE(excluded.last_technical_improvement_at, last_technical_improvement_at),
                   -- GSC fields overwrite (excluded.*): a GSC value of 0 is real
                   -- data, not "absent", so it can't be COALESCE-merged. The
                   -- bundle ingest router therefore read-merges GSC (carries a
                   -- prior row forward when a bundle omits GSC) BEFORE this write;
                   -- GA4 below is the mirror case — nullable, so COALESCE-merged
                   -- here so a GSC-only writer can't wipe it.
                   gsc_clicks_mo = excluded.gsc_clicks_mo,
                   gsc_impressions_mo = excluded.gsc_impressions_mo,
                   gsc_ctr_mo = excluded.gsc_ctr_mo,
                   gsc_avg_position_mo = excluded.gsc_avg_position_mo,
                   recorded_at = excluded.recorded_at,
                   -- GA4/index fields merge (COALESCE): a later GSC-only bundle
                   -- must not wipe GA4 data from an earlier bundle (P2).
                   ga4_sessions_mo = COALESCE(excluded.ga4_sessions_mo, ga4_sessions_mo),
                   ga4_engaged_sessions_mo = COALESCE(excluded.ga4_engaged_sessions_mo, ga4_engaged_sessions_mo),
                   ga4_engagement_rate_mo = COALESCE(excluded.ga4_engagement_rate_mo, ga4_engagement_rate_mo),
                   ga4_conversions_mo = COALESCE(excluded.ga4_conversions_mo, ga4_conversions_mo),
                   ga4_ai_referral_sessions_mo = COALESCE(excluded.ga4_ai_referral_sessions_mo, ga4_ai_referral_sessions_mo),
                   index_state = COALESCE(excluded.index_state, index_state),
                   source_generated_at = COALESCE(excluded.source_generated_at, source_generated_at),
                   -- P8.4: nullable, so COALESCE like GA4 — a later bundle
                   -- carrying no queries must not erase the ones we have.
                   gsc_top_queries = COALESCE(excluded.gsc_top_queries, gsc_top_queries)""",
            [
                (
                    r.url, r.period, r.created_at, r.last_technical_improvement_at,
                    r.gsc_clicks_mo, r.gsc_impressions_mo, r.gsc_ctr_mo,
                    r.gsc_avg_position_mo, now,
                    r.ga4_sessions_mo, r.ga4_engaged_sessions_mo, r.ga4_engagement_rate_mo,
                    r.ga4_conversions_mo, r.ga4_ai_referral_sessions_mo, r.index_state,
                    r.source_generated_at,
                    json.dumps(r.gsc_top_queries) if r.gsc_top_queries else None,
                )
                for r in records
            ],
        )
        await db.commit()

    # Explicit column order — never SELECT * — so physical layout (fresh CREATE
    # vs. ALTER-migrated) can't shift positional decoding.
    _PERF_COLS = (
        "url, period, created_at, last_technical_improvement_at, "
        "gsc_clicks_mo, gsc_impressions_mo, gsc_ctr_mo, gsc_avg_position_mo, recorded_at, "
        "ga4_sessions_mo, ga4_engaged_sessions_mo, ga4_engagement_rate_mo, "
        "ga4_conversions_mo, ga4_ai_referral_sessions_mo, index_state, source_generated_at, "
        "gsc_top_queries"
    )

    async def get_performance_records(
        self, url: str | None = None, domain: str | None = None
    ) -> list[PerformanceRecord]:
        """Retrieve performance records, optionally filtered by url or domain."""
        db = self._db
        assert db is not None
        cols = self._PERF_COLS
        if url:
            async with db.execute(
                f"SELECT {cols} FROM performance_ledger WHERE url = ? ORDER BY period",
                (url,),
            ) as cursor:
                rows = await cursor.fetchall()
        elif domain:
            async with db.execute(
                f"SELECT {cols} FROM performance_ledger WHERE url LIKE ? ORDER BY url, period",
                (f"{domain}%",),
            ) as cursor:
                rows = await cursor.fetchall()
        else:
            async with db.execute(
                f"SELECT {cols} FROM performance_ledger ORDER BY url, period"
            ) as cursor:
                rows = await cursor.fetchall()
        return [
            PerformanceRecord(
                url=row[0], period=row[1], created_at=row[2],
                last_technical_improvement_at=row[3],
                gsc_clicks_mo=row[4], gsc_impressions_mo=row[5],
                gsc_ctr_mo=row[6], gsc_avg_position_mo=row[7],
                recorded_at=row[8],
                ga4_sessions_mo=row[9], ga4_engaged_sessions_mo=row[10],
                ga4_engagement_rate_mo=row[11], ga4_conversions_mo=row[12],
                ga4_ai_referral_sessions_mo=row[13], index_state=row[14],
                source_generated_at=row[15],
                gsc_top_queries=json.loads(row[16]) if row[16] else None,
            )
            for row in rows
        ]


# ---------------------------------------------------------------------------
# Row ↔ Model conversion helpers
# ---------------------------------------------------------------------------


def _images_create_statement() -> str:
    """The `CREATE TABLE ... images (...)` statement out of SCHEMA.

    Taken from SCHEMA rather than duplicated so the rebuilt table and a fresh
    one are the same table.
    """
    marker = "CREATE TABLE IF NOT EXISTS images ("
    start = SCHEMA.index(marker)
    # The statement ends at the first ");" at the start of a line after it.
    end = SCHEMA.index("\n);", start) + len("\n);")
    return SCHEMA[start:end]


def _column_names_of(create_stmt: str) -> set[str]:
    """Column names declared in a CREATE TABLE statement."""
    body = create_stmt[create_stmt.index("(") + 1:create_stmt.rindex(")")]
    names = set()
    for raw in body.split("\n"):
        line = raw.strip()
        if not line or line.startswith("--"):
            continue
        # Prefix match, not token equality: `UNIQUE(job_id, url)` has no space
        # after the keyword, so its first token is "UNIQUE(job_id," and an
        # equality check lets a table constraint through as a column name.
        upper = line.upper()
        if any(upper.startswith(kw) for kw in
               ("FOREIGN", "UNIQUE", "PRIMARY KEY (", "CHECK", "CONSTRAINT")):
            continue
        names.add(line.split()[0].strip(","))
    return names


def _row_to_job(row: dict) -> CrawlJob:
    settings_data = json.loads(row.get("settings_json") or "{}")
    return CrawlJob(
        job_id=row["job_id"],
        target_url=row["target_url"],
        sitemap_url=row["sitemap_url"],
        status=row["status"],
        pages_crawled=row["pages_crawled"],
        pages_total=row["pages_total"],
        current_url=row["current_url"],
        started_at=datetime.fromisoformat(row["started_at"]),
        completed_at=datetime.fromisoformat(row["completed_at"]) if row["completed_at"] else None,
        error_message=row["error_message"],
        settings=CrawlSettings(**settings_data),
        llms_txt_custom=row.get("llms_txt_custom"),
        # N1 — these eight are written by `update_job` and were absent from
        # this keyword list, so every read returned the MODEL DEFAULT instead
        # of the stored value: the external-link disclosure read "0 of 0" on
        # every job however many links were checked, robots.txt and the
        # sitemap never read as found, and `phase` was permanently "queued"
        # (P12 — a default rendered as a measurement). The same defect was
        # diagnosed for `issue_emission_version` below and fixed for that one
        # field alone; these are its eight siblings in the same function.
        # A keyword list that must mirror a 32-name allowlist drifts, so
        # tests/test_store_roundtrip_contract.py now asserts the two agree.
        phase=row.get("phase") or "queued",
        external_links_checked=row.get("external_links_checked") or 0,
        external_links_total=row.get("external_links_total") or 0,
        # Stored as INTEGER: 0/1/NULL. None means "not recorded", which is a
        # different statement from "not found" and must stay distinguishable.
        robots_txt_found=(None if row.get("robots_txt_found") is None
                          else bool(row["robots_txt_found"])),
        robots_txt_rules=(json.loads(row["robots_txt_rules"])
                          if row.get("robots_txt_rules") else None),
        sitemap_found=(None if row.get("sitemap_found") is None
                       else bool(row["sitemap_found"])),
        sitemap_url_found=row.get("sitemap_url_found"),
        sitemap_url_count=row.get("sitemap_url_count"),
        executive_summary=row.get("executive_summary"),
        geo_report=json.loads(row["geo_report"]) if row.get("geo_report") else None,
        fix_focus=json.loads(row["fix_focus"]) if row.get("fix_focus") else None,
        priority_seed=json.loads(row["priority_seed"]) if row.get("priority_seed") else None,
        # R5.6 — legacy rows predate this column; .get() yields None (no crash).
        scoring_model_version=row.get("scoring_model_version"),
        # D5: read it back explicitly. Without this the model DEFAULT wins
        # and every job claims the CURRENT stamp, so the comparability
        # guard can never fire — the column, the field and the write all
        # shipped and the feature did nothing (P12).
        issue_emission_version=row.get("issue_emission_version"),
        # E1.4 — legacy rows predate these columns; None means "not recorded",
        # which surfaces must render as such rather than as full coverage.
        images_seen_total=row.get("images_seen_total"),
        images_collected=row.get("images_collected"),
        # IM1 — same: legacy rows predate these, and None means "not recorded".
        images_measured=row.get("images_measured"),
        images_measurable=row.get("images_measurable"),
        # Item 4.3 — same contract: legacy rows predate these columns, and None
        # means "not recorded", never "nothing was dropped".
        external_links_seen_total=row.get("external_links_seen_total"),
        external_links_dropped=row.get("external_links_dropped"),
        orphan_detection=json.loads(row["orphan_detection"]) if row.get("orphan_detection") else None,
        sitemap_coverage=json.loads(row["sitemap_coverage"]) if row.get("sitemap_coverage") else None,
        analysis_coverage=json.loads(row["analysis_coverage"]) if row.get("analysis_coverage") else None,
        web_vitals=json.loads(row["web_vitals"]) if row.get("web_vitals") else None,
        wp_audit=json.loads(row["wp_audit"]) if row.get("wp_audit") else None,
        blueprints=json.loads(row["blueprints"]) if row.get("blueprints") else None,
        offsite_links=json.loads(row["offsite_links"]) if row.get("offsite_links") else None,
    )


def _page_to_row(p: CrawledPage) -> tuple:
    return (
        p.page_id,
        p.job_id,
        p.url,
        p.status_code,
        p.redirect_url,
        json.dumps(p.redirect_chain),
        p.title,
        p.meta_description,
        p.canonical_url,
        p.og_title,
        p.og_description,
        None if p.has_favicon is None else int(p.has_favicon),
        json.dumps(p.h1_tags),
        json.dumps(p.headings_outline),
        int(p.is_indexable),
        p.robots_directive,
        p.response_size_bytes,
        p.crawled_at.isoformat(),
        int(p.has_viewport_meta),
        json.dumps(p.schema_types),
        p.external_script_count,
        p.external_stylesheet_count,
        p.word_count,
        p.crawl_depth,
        p.pagination_next,
        p.pagination_prev,
        p.amphtml_url,
        p.meta_refresh_url,
        p.mixed_content_count,
        p.unsafe_cross_origin_count,
        None if p.has_hsts is None else int(p.has_hsts),
        p.text_to_html_ratio,
        int(p.has_json_ld),
        json.dumps(p.pdf_metadata) if p.pdf_metadata else None,
        json.dumps(p.image_urls),
        p.ai_citation_count_30d,
        json.dumps(p.ai_citation_engines) if p.ai_citation_engines is not None else None,
        p.ai_citation_last_updated,
        p.page_created_at,
        p.last_technical_improvement_at,
        # Item 4.4 — last, matching the last migrated column above.
        p.response_size_source,
    )


def _row_to_page(row: dict) -> CrawledPage:
    has_favicon_raw = row["has_favicon"]
    has_favicon: bool | None = None if has_favicon_raw is None else bool(has_favicon_raw)
    return CrawledPage(
        page_id=row["page_id"],
        job_id=row["job_id"],
        url=row["url"],
        status_code=row["status_code"],
        redirect_url=row["redirect_url"],
        redirect_chain=json.loads(row["redirect_chain_json"] or "[]"),
        title=row["title"],
        meta_description=row["meta_description"],
        canonical_url=row["canonical_url"],
        og_title=row["og_title"],
        og_description=row["og_description"],
        has_favicon=has_favicon,
        h1_tags=json.loads(row["h1_tags_json"] or "[]"),
        headings_outline=json.loads(row["headings_outline_json"] or "[]"),
        is_indexable=bool(row["is_indexable"]),
        robots_directive=row["robots_directive"],
        response_size_bytes=row["response_size_bytes"],
        # Item 4.4 — None on a legacy row: "not recorded", not "measured".
        response_size_source=row.get("response_size_source"),
        crawled_at=datetime.fromisoformat(row["crawled_at"]),
        has_viewport_meta=bool(row["has_viewport_meta"]),
        schema_types=json.loads(row["schema_types_json"] or "[]"),
        external_script_count=row["external_script_count"],
        external_stylesheet_count=row["external_stylesheet_count"],
        word_count=row.get("word_count"),
        crawl_depth=row.get("crawl_depth"),
        pagination_next=row.get("pagination_next"),
        pagination_prev=row.get("pagination_prev"),
        amphtml_url=row.get("amphtml_url"),
        meta_refresh_url=row.get("meta_refresh_url"),
        mixed_content_count=row.get("mixed_content_count") or 0,
        unsafe_cross_origin_count=row.get("unsafe_cross_origin_count") or 0,
        has_hsts=None if row.get("has_hsts") is None else bool(row["has_hsts"]),
        text_to_html_ratio=row.get("text_to_html_ratio"),
        has_json_ld=bool(row.get("has_json_ld", 0)),
        pdf_metadata=json.loads(row.get("pdf_metadata_json")) if row.get("pdf_metadata_json") else None,
        image_urls=json.loads(row.get("image_urls_json") or "[]"),
        ai_citation_count_30d=row.get("ai_citation_count_30d"),
        ai_citation_engines=json.loads(row["ai_citation_engines_json"]) if row.get("ai_citation_engines_json") else None,
        ai_citation_last_updated=row.get("ai_citation_last_updated"),
        page_created_at=row.get("page_created_at"),
        last_technical_improvement_at=row.get("last_technical_improvement_at"),
    )


def _issue_to_row(i: Issue) -> tuple:
    return (
        i.issue_id,
        i.job_id,
        i.page_id,
        i.page_url,
        i.link_id,
        i.category,
        i.severity,
        i.issue_code,
        i.description,
        i.recommendation,
        i.impact,
        i.priority_rank,
        i.effort,
        i.human_description,
        i.what_it_is,
        i.impact_desc,
        i.how_to_fix,
        json.dumps(i.extra) if i.extra else None,
        i.fixability,
        # 4.3 — this was produced by the registry, carried through the router
        # and never written: no column, no write, no read. Every consumer
        # therefore received None, so report_generator.py never printed its
        # "Evidence:" line and excel_generator.py emitted a blank column. A
        # field computed and never rendered is evidence nobody can check (P25).
        i.confidence_label,
    )


def _row_to_issue(row: dict) -> Issue:
    raw_extra = row.get("extra")
    extra = None
    if raw_extra:
        try:
            extra = json.loads(raw_extra)
        except json.JSONDecodeError as e:
            logger.warning(f"Could not parse issue extra data: {e}")
            extra = None
    return Issue(
        issue_id=row["issue_id"],
        job_id=row["job_id"],
        page_id=row["page_id"],
        page_url=row["page_url"],
        link_id=row["link_id"],
        category=row["category"],
        severity=row["severity"],
        issue_code=row["issue_code"],
        description=row["description"],
        recommendation=row["recommendation"],
        impact=row.get("impact") or 0,
        priority_rank=row.get("priority_rank") or 0,
        effort=row.get("effort") or 0,
        human_description=row.get("human_description") or "",
        what_it_is=row.get("what_it_is") or "",
        impact_desc=row.get("impact_desc") or "",
        how_to_fix=row.get("how_to_fix") or "",
        extra=extra,
        # Explicit None check, not `or`: the column is NOT NULL DEFAULT
        # 'developer_needed', so `or` could only fire on a stored "" and would
        # silently relabel it. Same class as the image score reads above.
        fixability=(row["fixability"]
                    if row.get("fixability") is not None else "developer_needed"),
        # No `or`: None means "no tier recorded" (a row written before 4.3),
        # and "" would be a stored tier of empty string. Collapsing them would
        # hide which rows predate the column.
        confidence_label=row.get("confidence_label"),
    )


def _link_to_row(lk: Link) -> tuple:
    return (
        lk.link_id,
        lk.job_id,
        lk.source_url,
        lk.target_url,
        lk.link_text,
        lk.link_type,
        lk.status_code,
        int(lk.is_broken),
        int(lk.check_skipped),
    )


def _image_to_row(img: ImageInfo) -> tuple:
    return (
        img.job_id,
        img.url,
        img.page_url,
        img.alt,
        img.title,
        img.caption,
        img.description,
        img.filename,
        img.format,
        img.width,
        img.height,
        img.declared_width,
        img.declared_height,
        img.file_size_bytes,
        img.load_time_ms,
        img.http_status,
        int(img.is_lazy_loaded),
        int(img.has_srcset),
        json.dumps(img.srcset_candidates) if img.srcset_candidates else None,
        int(img.is_decorative),
        img.surrounding_text,
        img.content_hash,
        img.performance_score,
        img.accessibility_score,
        img.semantic_score,
        img.technical_score,
        img.overall_score,
        json.dumps(img.issues) if img.issues else None,
        img.data_source,
        img.long_description,
        json.dumps(img.geo_entities_detected) if img.geo_entities_detected else None,
        img.geo_location_used,
        json.dumps(img.ai_analysis_metadata) if img.ai_analysis_metadata else None,
    )


def _row_to_image(row: dict) -> ImageInfo:
    srcset_raw = row.get("srcset_candidates")
    srcset = []
    if srcset_raw:
        try:
            srcset = json.loads(srcset_raw)
        except (json.JSONDecodeError, TypeError):
            srcset = []

    issues_raw = row.get("issues")
    issues = []
    if issues_raw:
        try:
            issues = json.loads(issues_raw)
        except (json.JSONDecodeError, TypeError):
            issues = []

    geo_entities_raw = row.get("geo_entities_detected")
    geo_entities = []
    if geo_entities_raw:
        try:
            geo_entities = json.loads(geo_entities_raw)
        except (json.JSONDecodeError, TypeError):
            geo_entities = []

    ai_metadata_raw = row.get("ai_analysis_metadata")
    ai_metadata = None
    if ai_metadata_raw:
        try:
            ai_metadata = json.loads(ai_metadata_raw)
        except (json.JSONDecodeError, TypeError):
            ai_metadata = None

    return ImageInfo(
        job_id=row["job_id"],
        url=row["url"],
        page_url=row["page_url"],
        alt=row.get("alt"),
        title=row.get("title"),
        # N2 — plain .get(), no `or`: a stored "" is a WP caption the user
        # really did leave empty, and must not read back as the default.
        caption=row.get("caption"),
        description=row.get("description"),
        # `or <default>` here read a stored "" as the default, which is the
        # same defect as the scores below in a field where it matters less.
        # An explicit None check keeps the legacy-row behaviour (a column that
        # predates the field is NULL and still gets the default) while letting
        # a deliberately stored empty value survive.
        filename=row["filename"] if row.get("filename") is not None else "",
        format=row["format"] if row.get("format") is not None else "unknown",
        width=row.get("width"),
        height=row.get("height"),
        declared_width=row.get("declared_width"),
        declared_height=row.get("declared_height"),
        file_size_bytes=row.get("file_size_bytes"),
        load_time_ms=row.get("load_time_ms"),
        http_status=row["http_status"] if row.get("http_status") is not None else 0,
        is_lazy_loaded=bool(row.get("is_lazy_loaded")),
        has_srcset=bool(row.get("has_srcset")),
        srcset_candidates=srcset,
        is_decorative=bool(row.get("is_decorative")),
        surrounding_text=(row["surrounding_text"]
                          if row.get("surrounding_text") is not None else ""),
        content_hash=row.get("content_hash"),
        # Read what is stored. `or 100.0` could only ever fire on a genuine
        # stored 0.0 -- the columns were NOT NULL DEFAULT 100.0, so NULL was
        # impossible -- which inverted the worst possible score into the best
        # one. Zero is reachable: the alt-text penalties alone reach it.
        # Remediation spec 2026-11-28, item 1.1.
        performance_score=row.get("performance_score"),
        accessibility_score=row.get("accessibility_score"),
        semantic_score=row.get("semantic_score"),
        technical_score=row.get("technical_score"),
        overall_score=row.get("overall_score"),
        issues=issues,
        data_source=(row["data_source"]
                     if row.get("data_source") is not None else "html_only"),
        long_description=row.get("long_description"),
        geo_entities_detected=geo_entities,
        geo_location_used=row.get("geo_location_used"),
        ai_analysis_metadata=ai_metadata,
    )
