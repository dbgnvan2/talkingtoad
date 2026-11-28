"""
Store round-trip contract: every persisted model field must survive SQLite.

Spec:  docs/pending/2026-11-28_dashboard-accuracy-remediation.md §2.1
Why:   three verified defects (the five `or 100.0` reads in `_row_to_image`,
       the `INSERT OR REPLACE` default substitution, and `confidence_label`
       never having a column at all) survived a 5,595-test suite because the
       existing tests assert an in-memory object against itself and never
       cross the store boundary.

The discipline that makes this test work is the choice of sentinel. For each
field we write a value that

  1. differs from the model's own default, and
  2. is FALSY wherever the type admits a falsy value that is not the default.

(2) is the entire point. `row.get(x) or 100.0` and `NOT NULL DEFAULT 100.0`
are both invisible to a truthy sentinel: write 42.0, read 42.0, test green,
bug shipped. Write 0.0 and the same code reads back 100.0. A test that cannot
fail against the defect it covers is worse than no test, because it reads as
coverage (P26).

Fields are enumerated by REFLECTION over the model, not from a hand-written
list, so a field added tomorrow is covered the day it is added.

What this file was red on when it landed (2026-11-28), all verified as real:

  * ImageInfo.{performance,accessibility,semantic,technical,overall}_score
    — stored 0.0 reads back 100.0 (`or 100.0` in `_row_to_image`). Remediation
      spec §3, items 1.1-1.3.
  * ImageInfo.{format,data_source} and Issue.fixability — stored "" reads back
    the default, same `or <default>` pattern, lower impact. Spec §3.
  * Issue.confidence_label — no column, no write, no read. Spec §6, item 4.3.
  * CrawlJob.{phase,robots_txt_found,robots_txt_rules,sitemap_found,
    sitemap_url_found,sitemap_url_count,external_links_total,
    external_links_checked} — written by `update_job`, OMITTED from
    `_row_to_job`'s explicit field list, so the model default wins. Found by
    this test; filed separately as N1.
  * ImageInfo.{caption,description} — set from WordPress at crawl.py:3655 and
    passed to `save_images`, but the `images` table has no such columns and
    `_row_to_image` does not read them. Shown once in the response, gone on
    reload. Found by this test; filed separately as N2.

Keep this list current: a test that is red for a reason nobody wrote down
becomes a test somebody deletes.
"""

from __future__ import annotations

import dataclasses
import typing
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pydantic import BaseModel

from api.models.image import ImageInfo
from api.models.issue import Issue
from api.models.job import CrawlJob
from api.models.page import CrawledPage
from api.models.performance import PerformanceRecord
from api.services.job_store import SQLiteJobStore


JOB_ID = "roundtrip-job"
PAGE_URL = "https://example.org/a-page"
IMAGE_URL = "https://example.org/img/photo.jpg"


# ---------------------------------------------------------------------------
# Fields that genuinely cannot round-trip, each with the reason.
# An empty set is the goal. A name added here is a decision, not a shrug.
# ---------------------------------------------------------------------------

_KNOWN_UNPERSISTED: dict[str, dict[str, str]] = {
    "ImageInfo": {},
    "CrawledPage": {},
    "Issue": {},
    "CrawlJob": {},
    "PerformanceRecord": {
        "recorded_at": "stamped by the store at write time, by design — the "
                       "caller's value is not meant to survive",
    },
}

# Identity fields: the lookup keys. They are not sentinelled because the
# read-back finds the row BY them — if they did not persist, every test in
# this file would fail to find its row at all.
_IDENTITY: dict[str, set[str]] = {
    "ImageInfo": {"url", "page_url", "job_id"},
    "CrawledPage": {"url", "job_id", "page_id"},
    "Issue": {"issue_id", "job_id", "page_url", "issue_code"},
    "CrawlJob": {"job_id"},
    "PerformanceRecord": {"url", "period"},
}


# ---------------------------------------------------------------------------
# Sentinel construction
# ---------------------------------------------------------------------------

def _unwrap_optional(ann: object) -> tuple[object, bool]:
    """Return (inner type, is_optional) for `X | None`."""
    args = typing.get_args(ann)
    if args and type(None) in args:
        rest = [a for a in args if a is not type(None)]
        return (rest[0] if len(rest) == 1 else rest[0]), True
    return ann, False


def _sentinel(name: str, ann: object, default: object) -> object:
    """A value that differs from `default`, falsy where the type allows.

    Raises if it cannot build one, rather than silently returning something
    equal to the default — a sentinel equal to the default is a vacuous test.
    """
    inner, optional = _unwrap_optional(ann)

    # Literal[...] — pick any member that is not the default.
    lit_args = typing.get_args(inner)
    if typing.get_origin(inner) is typing.Literal:
        for v in lit_args:
            if v != default:
                return v
        raise ValueError(f"{name}: single-member Literal, no distinct value")

    origin = typing.get_origin(inner) or inner

    if origin is bool:
        return not bool(default)

    if origin is int:
        # 0 is falsy AND differs from a non-zero default: the strongest probe.
        return 0 if default != 0 else 7
    if origin is float:
        return 0.0 if default != 0.0 else 7.5

    if origin is str:
        # "" is falsy and differs from any non-empty default.
        return "" if default not in ("", None) else f"s-{name}"

    if origin is list:
        # Respect the element type: list[dict] needs dicts, and a list[str]
        # sentinel in a list[dict] field fails validation in the TEST, which
        # looks like a store bug and is not one.
        elem = (typing.get_args(inner) or (str,))[0]
        elem_origin = typing.get_origin(elem) or elem
        if elem_origin is dict:
            return [{"s": name}]
        if elem_origin is int:
            return [7]
        return [f"s-{name}"]
    if origin is dict:
        return {"s": name}

    if origin is datetime:
        return datetime(2021, 2, 3, 4, 5, 6, tzinfo=timezone.utc)

    # Nested pydantic model (e.g. CrawlJob.settings): build one whose first
    # probeable field differs, so the whole sub-object has to survive.
    if isinstance(inner, type) and issubclass(inner, BaseModel):
        nested = inner()
        for sub, sub_f in inner.model_fields.items():
            try:
                sub_default = sub_f.get_default(call_default_factory=True)
                return inner(**{sub: _sentinel(sub, sub_f.annotation, sub_default)})
            except (ValueError, TypeError):
                continue
        return nested

    if optional:
        # Optional of something we don't model: None is the default, so any
        # non-None stand-in still proves the column is read.
        return f"s-{name}"

    raise ValueError(f"{name}: no sentinel rule for {ann!r}")


def _fields_of(model: type) -> list[tuple[str, object, object]]:
    """(name, annotation, default) for every settable field, by reflection."""
    out: list[tuple[str, object, object]] = []
    if dataclasses.is_dataclass(model):
        # `from __future__ import annotations` makes f.type a STRING, which no
        # sentinel rule matches — resolve to real types or every probe silently
        # degrades to the optional fallback.
        hints = typing.get_type_hints(model)
        for f in dataclasses.fields(model):
            if f.default is not dataclasses.MISSING:
                default = f.default
            elif f.default_factory is not dataclasses.MISSING:  # type: ignore[misc]
                default = f.default_factory()  # type: ignore[misc]
            else:
                default = None
            out.append((f.name, hints.get(f.name, f.type), default))
    else:  # pydantic
        for n, f in model.model_fields.items():
            d = f.get_default(call_default_factory=True)
            out.append((n, f.annotation, d))
    return out


def _sentinel_cases(model: type) -> list[tuple[str, object]]:
    """Every field worth probing, with its sentinel."""
    ident = _IDENTITY[model.__name__]
    cases = []
    for name, ann, default in _fields_of(model):
        if name in ident:
            continue
        try:
            cases.append((name, _sentinel(name, ann, default)))
        except ValueError:
            # A field we cannot probe is reported by test_every_field_is_probed
            # below, not silently skipped here.
            pass
    return cases


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
async def store():
    async with SQLiteJobStore(db_path=":memory:") as s:
        await s.create_job(CrawlJob(job_id=JOB_ID, target_url="https://example.org"))
        yield s


def _merge(base: dict, over: dict) -> dict:
    """`over` wins. A parametrised field that is also a base field must not
    collide — the probe is the point of the test, the base value is scaffolding."""
    out = dict(base)
    out.update(over)
    return out


def _base_image(**over) -> ImageInfo:
    return ImageInfo(**_merge(
        dict(url=IMAGE_URL, page_url=PAGE_URL, job_id=JOB_ID), over))


def _base_page(**over) -> CrawledPage:
    return CrawledPage(**_merge(
        dict(job_id=JOB_ID, url=PAGE_URL, status_code=200), over))


def _base_issue(**over) -> Issue:
    return Issue(**_merge(dict(
        job_id=JOB_ID,
        page_url=PAGE_URL,
        category="metadata",
        severity="critical",
        issue_code="TITLE_MISSING",
        description="d",
        recommendation="r",
    ), over))


def _base_perf(**over) -> PerformanceRecord:
    return PerformanceRecord(**_merge(
        dict(url=PAGE_URL, period="2026-01"), over))


# ---------------------------------------------------------------------------
# The round-trip tests, one parametrised case per field per model
# ---------------------------------------------------------------------------

def _ids(cases):
    return [c[0] for c in cases]


_IMAGE_CASES = _sentinel_cases(ImageInfo)
_PAGE_CASES = _sentinel_cases(CrawledPage)
_ISSUE_CASES = _sentinel_cases(Issue)
_JOB_CASES = _sentinel_cases(CrawlJob)
_PERF_CASES = _sentinel_cases(PerformanceRecord)


@pytest.mark.parametrize("field,value", _IMAGE_CASES, ids=_ids(_IMAGE_CASES))
async def test_image_field_survives_the_store(store, field, value):
    if field in _KNOWN_UNPERSISTED["ImageInfo"]:
        pytest.skip(_KNOWN_UNPERSISTED["ImageInfo"][field])
    await store.save_images([_base_image(**{field: value})])
    got = await store.get_image_by_url(JOB_ID, IMAGE_URL)
    assert got is not None, "the image row itself did not persist"
    assert getattr(got, field) == value, (
        f"ImageInfo.{field}: wrote {value!r}, read back {getattr(got, field)!r}"
    )


@pytest.mark.parametrize("field,value", _PAGE_CASES, ids=_ids(_PAGE_CASES))
async def test_page_field_survives_the_store(store, field, value):
    if field in _KNOWN_UNPERSISTED["CrawledPage"]:
        pytest.skip(_KNOWN_UNPERSISTED["CrawledPage"][field])
    await store.save_pages([_base_page(**{field: value})])
    pages = await store.get_pages(JOB_ID)
    got = next((p for p in pages if p.url == PAGE_URL), None)
    assert got is not None, "the page row itself did not persist"
    assert getattr(got, field) == value, (
        f"CrawledPage.{field}: wrote {value!r}, read back {getattr(got, field)!r}"
    )


@pytest.mark.parametrize("field,value", _ISSUE_CASES, ids=_ids(_ISSUE_CASES))
async def test_issue_field_survives_the_store(store, field, value):
    if field in _KNOWN_UNPERSISTED["Issue"]:
        pytest.skip(_KNOWN_UNPERSISTED["Issue"][field])
    await store.save_issues([_base_issue(**{field: value})])
    issues = await store.get_all_issues(JOB_ID)
    assert issues, "the issue row itself did not persist"
    assert getattr(issues[0], field) == value, (
        f"Issue.{field}: wrote {value!r}, read back {getattr(issues[0], field)!r}"
    )


# A job is written by TWO paths, and a field belongs to one of them:
# `create_job` writes the 13 initial columns, `update_job` writes the 32 it
# allowlists (and raises on anything else). Probing an update-only field
# through create_job tests nothing — it is simply not written there.
_JOB_CREATE_FIELDS = {
    "job_id", "target_url", "sitemap_url", "status", "pages_crawled",
    "pages_total", "current_url", "started_at", "completed_at",
    "error_message", "settings", "scoring_model_version",
    "issue_emission_version",
}


def _job_update_allowlist() -> set[str]:
    """The allowlist, read from the store rather than copied.

    A copy would drift: a field added to the store's set and not to ours would
    look like "no write path" and a field removed would look covered (P13).
    """
    import inspect
    src = inspect.getsource(SQLiteJobStore.update_job)
    body = src.split("_ALLOWED = {", 1)[1].split("}", 1)[0]
    return {tok.strip().strip('",\'') for tok in body.split(",") if tok.strip()}


@pytest.mark.parametrize("field,value", _JOB_CASES, ids=_ids(_JOB_CASES))
async def test_job_field_survives_the_store(field, value):
    if field in _KNOWN_UNPERSISTED["CrawlJob"]:
        pytest.skip(_KNOWN_UNPERSISTED["CrawlJob"][field])
    updatable = _job_update_allowlist()
    assert field in _JOB_CREATE_FIELDS or field in updatable, (
        f"CrawlJob.{field} has no write path: it is neither a create_job column "
        f"nor in update_job's allowlist, so nothing can ever persist it"
    )
    async with SQLiteJobStore(db_path=":memory:") as s:
        jid = str(uuid4())
        if field in _JOB_CREATE_FIELDS:
            await s.create_job(CrawlJob(**_merge(
                dict(job_id=jid, target_url="https://example.org"), {field: value})))
        else:
            await s.create_job(CrawlJob(job_id=jid, target_url="https://example.org"))
            await s.update_job(jid, **{field: value})
        got = await s.get_job(jid)
        assert got is not None, "the job row itself did not persist"
        assert getattr(got, field) == value, (
            f"CrawlJob.{field}: wrote {value!r}, read back {getattr(got, field)!r}"
        )


@pytest.mark.parametrize("field,value", _PERF_CASES, ids=_ids(_PERF_CASES))
async def test_performance_field_survives_the_store(store, field, value):
    if field in _KNOWN_UNPERSISTED["PerformanceRecord"]:
        pytest.skip(_KNOWN_UNPERSISTED["PerformanceRecord"][field])
    await store.save_performance_records([_base_perf(**{field: value})])
    records = await store.get_performance_records(url=PAGE_URL)
    assert records, "the performance row itself did not persist"
    assert getattr(records[0], field) == value, (
        f"PerformanceRecord.{field}: wrote {value!r}, "
        f"read back {getattr(records[0], field)!r}"
    )


# ---------------------------------------------------------------------------
# Meta-tests: the reflection itself must not quietly cover nothing
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("model", [ImageInfo, CrawledPage, Issue, CrawlJob,
                                   PerformanceRecord])
def test_every_field_is_either_probed_identity_or_declared(model):
    """No field may fall through the cracks of the three categories.

    Without this, a field whose type has no sentinel rule is silently dropped
    from the parametrisation and the suite still goes green — the exact
    failure mode this file exists to prevent, reintroduced one level up.
    """
    name = model.__name__
    probed = {f for f, _ in _sentinel_cases(model)}
    ident = _IDENTITY[name]
    declared = set(_KNOWN_UNPERSISTED[name])
    all_fields = {f for f, _, _ in _fields_of(model)}
    missing = all_fields - probed - ident - declared
    assert not missing, (
        f"{name}: no sentinel rule for {sorted(missing)} — add a rule to "
        f"_sentinel() or declare them in _KNOWN_UNPERSISTED with a reason"
    )


@pytest.mark.parametrize("model", [ImageInfo, CrawledPage, Issue, CrawlJob,
                                   PerformanceRecord])
def test_sentinels_differ_from_the_models_own_defaults(model):
    """A sentinel equal to the default proves nothing (P26)."""
    defaults = {f: d for f, _, d in _fields_of(model)}
    for field, value in _sentinel_cases(model):
        assert value != defaults[field] or type(value) is not type(defaults[field]), (
            f"{model.__name__}.{field}: sentinel {value!r} equals the default — "
            f"this case would pass even if the column were never written"
        )


def test_falsy_probes_exist_for_the_score_fields():
    """The five image score fields must be probed with 0.0, not an arbitrary float.

    This is the specific guard for sqlite_store._row_to_image's `or 100.0`:
    those five reads are invisible to any truthy sentinel.
    """
    cases = dict(_sentinel_cases(ImageInfo))
    for f in ("performance_score", "accessibility_score", "semantic_score",
              "technical_score", "overall_score"):
        assert f in cases, f"{f} is not probed at all"
        assert cases[f] == 0.0, (
            f"ImageInfo.{f} is probed with {cases[f]!r}; it must be 0.0 — "
            f"`or 100.0` reads a stored 0.0 as 100.0 and nothing else catches it"
        )
