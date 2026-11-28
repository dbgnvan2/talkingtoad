"""GSC OAuth + data ingest endpoints (M6.1 + M6.4).

Prefix: /api/gsc
Auth: all endpoints require bearer token (require_auth dependency).
Opt-in: when GSC_OAUTH_CLIENT_ID / _SECRET / _REDIRECT_URI are unset,
every endpoint returns 503 and TalkingToad behaves exactly as before.

Credential storage: encrypted with Fernet (AI_CREDS_ENCRYPTION_KEY)
when configured; raw JSON in local dev (single-tenant).
"""

from __future__ import annotations

import json
import logging
import os
from datetime import date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel

from api.models.performance import PerformanceRecord
from api.services.auth import require_auth
from api.services.gsc_client import (build_flow, fetch_page_performance,
                                     google_libraries_available, list_properties,
                                     period_is_settled, resolve_period_window)
from api.services.perf_join import (
    build_crawled_key_map,
    fold_performance_rows,
    match_key,
)
from api.services.refresh_trigger import ReviewFlag, evaluate_refresh

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/gsc", dependencies=[Depends(require_auth)])

# In-memory PKCE state store (single-tenant; keyed by OAuth state param).
_pkce_store: dict[str, dict] = {}


# ── Helpers ───────────────────────────────────────────────────────────────────


def _gsc_env_configured() -> bool:
    """Check if all required GSC env vars are set."""
    return all([
        os.environ.get("GSC_OAUTH_CLIENT_ID"),
        os.environ.get("GSC_OAUTH_CLIENT_SECRET"),
        os.environ.get("GSC_OAUTH_REDIRECT_URI"),
    ])


def _require_gsc_configured() -> None:
    """Raise 503 if GSC cannot run (opt-in guarantee).

    Two ways it cannot run, and both must land here. Absent env vars was always
    covered. Absent google-* libraries was not: they are in neither
    requirements.txt nor the Dockerfile, and importing them at module level
    meant this optional feature stopped the whole app from starting rather than
    disabling itself (fixed 2026-08-31). The module docstring promises that
    without GSC "TalkingToad behaves exactly as before" — that is only true if
    a missing library degrades the same way a missing setting does.
    """
    if not _gsc_env_configured():
        raise HTTPException(status_code=503, detail="GSC not configured")
    if not google_libraries_available():
        raise HTTPException(
            status_code=503,
            detail="GSC unavailable: the optional google-* packages are not installed",
        )


def _get_store():
    """Return the app-level job store."""
    from api.main import _store
    return _store


def _get_encryption_key() -> Optional[str]:
    """Get encryption key for credential storage, or None."""
    return os.environ.get("AI_CREDS_ENCRYPTION_KEY")


def _encrypt_creds(creds_json: str) -> str:
    """Encrypt credentials using Fernet if key available."""
    key = _get_encryption_key()
    if not key:
        return creds_json  # No encryption configured; store raw (local dev)
    from cryptography.fernet import Fernet
    f = Fernet(key.encode())
    return f.encrypt(creds_json.encode()).decode()


def _decrypt_creds(encrypted: str) -> str:
    """Decrypt credentials using Fernet if key available."""
    key = _get_encryption_key()
    if not key:
        return encrypted
    from cryptography.fernet import Fernet
    f = Fernet(key.encode())
    return f.decrypt(encrypted.encode()).decode()


# Credential persistence — uses the job store's key-value surface.
# Single-tenant: one credential set for the whole app.

_creds_cache: dict[str, str] = {}  # in-memory fallback for test/dev


def _store_creds(creds_json: str, account_email: Optional[str] = None) -> None:
    """Store encrypted credentials plus the connected account email (best-effort).

    The account email is stored in a separate cache slot; legacy stored creds
    (written before this field existed) leave it absent -> _load_account_email
    returns None. Existing callers of _load_creds() are unaffected.
    """
    encrypted = _encrypt_creds(creds_json)
    _creds_cache["gsc_credentials"] = encrypted
    if account_email:
        _creds_cache["gsc_account_email"] = account_email
    else:
        _creds_cache.pop("gsc_account_email", None)


def _load_creds() -> Optional[str]:
    """Load and decrypt credentials."""
    encrypted = _creds_cache.get("gsc_credentials")
    if not encrypted:
        return None
    return _decrypt_creds(encrypted)


def _load_account_email() -> Optional[str]:
    """Return the connected Google account email, or None (legacy/unknown)."""
    return _creds_cache.get("gsc_account_email")


def _fetch_account_email(flow) -> Optional[str]:
    """Best-effort: derive the connected account email after fetch_token.

    Wrapped entirely so ANY failure returns None — the connect flow must still
    succeed and store creds even if the email cannot be identified.
    """
    try:
        import google.auth.transport.requests
        from google.oauth2 import id_token

        client_id = os.environ.get("GSC_OAUTH_CLIENT_ID", "")
        id_tok = getattr(flow.credentials, "id_token", None)
        if id_tok and client_id:
            info = id_token.verify_oauth2_token(
                id_tok,
                google.auth.transport.requests.Request(),
                client_id,
            )
            email = info.get("email")
            if email:
                return email
    except Exception as e:  # noqa: BLE001 — best-effort, never break connect
        logger.info("Could not identify GSC account email (continuing): %s", e)
    return None


def _delete_creds() -> None:
    """Remove stored credentials."""
    _creds_cache.pop("gsc_credentials", None)
    _creds_cache.pop("gsc_account_email", None)


# ── Endpoints ─────────────────────────────────────────────────────────────────


@router.get("/connect")
async def gsc_connect():
    """Initiate GSC OAuth flow — redirects to Google consent screen."""
    _require_gsc_configured()

    flow = build_flow()
    authorization_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        # "select_account" forces Google to always show the account picker so
        # the user knows (and can change) which Google account they connect as —
        # no silent reuse of the browser's default account.
        prompt="select_account consent",
    )

    # Persist PKCE code_verifier + state (CRITICAL: Google rejects the
    # exchange with "Missing code verifier" if this isn't restored).
    _pkce_store[state] = {
        "code_verifier": flow.code_verifier,
        "state": state,
    }

    return RedirectResponse(url=authorization_url, status_code=302)


@router.get("/callback")
async def gsc_callback(
    request: Request, code: str, state: str, error: Optional[str] = None
):
    """Handle OAuth callback — exchange code for credentials."""
    if error:
        raise HTTPException(status_code=400, detail=f"OAuth error: {error}")

    # Restore PKCE state
    stored = _pkce_store.pop(state, None)
    if not stored:
        raise HTTPException(status_code=400, detail="Invalid state parameter")

    # Every other GSC route guards first; this one did not, so on a
    # deployment without google-* it raised GoogleLibrariesUnavailable as
    # a 500 instead of the documented 503.
    _require_gsc_configured()
    flow = build_flow(state=state)
    flow.code_verifier = stored["code_verifier"]

    flow.fetch_token(code=code)

    # Best-effort: identify the connected account email. MUST NOT break connect.
    # _fetch_account_email is internally guarded; the call site is guarded too so
    # even an unexpected failure here can never prevent creds from being stored.
    try:
        account_email = _fetch_account_email(flow)
    except Exception as e:  # noqa: BLE001 — connect must survive any email failure
        logger.info("Account-email fetch failed (continuing): %s", e)
        account_email = None

    # Store credentials (never log token values)
    creds_json = flow.credentials.to_json()
    _store_creds(creds_json, account_email=account_email)

    return HTMLResponse(
        content="<h1>GSC Connected!</h1><p>You can close this window.</p>",
        status_code=200,
    )


@router.get("/status")
async def gsc_status():
    """Check GSC connection status and list properties."""
    _require_gsc_configured()

    creds_json = _load_creds()
    if not creds_json:
        return {
            "connected": False,
            "properties": [],
            "configured": True,
            "account_email": None,
        }

    try:
        from google.oauth2.credentials import Credentials
        creds = Credentials.from_authorized_user_info(json.loads(creds_json))
        properties = list_properties(creds)
        return {
            "connected": True,
            "properties": properties,
            "configured": True,
            "account_email": _load_account_email(),
        }
    except Exception as e:
        logger.error("Failed to list GSC properties: %s", e)
        return {
            "connected": False,
            "properties": [],
            "configured": True,
            "account_email": None,
        }


@router.post("/disconnect")
async def gsc_disconnect():
    """Remove stored GSC credentials."""
    _require_gsc_configured()
    _delete_creds()
    return {"status": "disconnected"}


class IngestResponse(BaseModel):
    """P6.3: the same shape `/api/performance/ingest` returns.

    `ingested: N` alone could not be told apart from a perfect join — an ingest
    where the GSC property was a different domain from the crawl returned the
    same response as one where every row matched.
    """
    ingested: int              # ledger rows written (matched URLs, after folding)
    period: str
    # 2.3 — the days the figures actually cover, and whether GSC had finished
    # settling them. `period` alone cannot say either: it used to be the clock's
    # month while the query was a rolling 30-day window, so the label and the
    # data disagreed with nothing on the surface to show it.
    coverage_start: str = ""   # inclusive YYYY-MM-DD
    coverage_end: str = ""     # inclusive YYYY-MM-DD
    period_settled: bool = True  # False = GSC has not finished this month
    received: int = 0          # URLs the GSC API returned
    matched: int = 0           # of those, URLs that resolved to a crawled page
    unmatched_urls: list[str] = []   # held out, NOT stored under an orphan key
    invalid_urls: list[str] = []     # unparseable, skipped rather than fatal
    folded_urls: dict[str, list[str]] = {}   # storage key -> the URLs that collapsed onto it


@router.post("/ingest")
async def gsc_ingest(site_url: str, job_id: str, period: Optional[str] = None):
    """Fetch one whole calendar month of GSC data into the ledger.

    `period` is a `YYYY-MM` label; omitted, it is the most recent month GSC has
    finished settling. It replaced a `days` rolling window (2.1/2.2): the ledger
    is keyed `(url, period)`, so a window that does not line up with the label
    writes one real month into two rows and overwrites itself.
    """
    _require_gsc_configured()

    try:
        period, start_date, end_date = resolve_period_window(period)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    creds_json = _load_creds()
    if not creds_json:
        raise HTTPException(status_code=401, detail="GSC not connected")

    from google.oauth2.credentials import Credentials
    creds = Credentials.from_authorized_user_info(json.loads(creds_json))

    try:
        rows = await fetch_page_performance(
            creds, site_url, start_date=start_date, end_date=end_date)
    except Exception as e:
        logger.error("GSC fetch failed: %s", e)
        raise HTTPException(status_code=502, detail=f"GSC API error: {str(e)}")

    store = _get_store()
    # CLN4: store rows under the crawled-page key (the key the page-priority
    # consumer reads by), joining GSC URLs through the shared www/scheme/slash-
    # tolerant match_key — GSC "domain properties" routinely differ from the
    # crawl seed on exactly those. A GSC URL not in the crawl falls back to its
    # raw form. Stamp source_generated_at so PB8 freshness works for GSC too.
    crawled_by_key = build_crawled_key_map(await store.get_pages(job_id))
    generated_at = datetime.now(timezone.utc).isoformat()

    # P6.3 — the contract `/api/performance/ingest` already implements, whose
    # own comment states the reasoning this path violated: "URLs that match no
    # crawled page are held out rather than persisted under an orphan key the
    # consumer would never read." Page-priority looks rows up by the crawled
    # page's exact url, so a row stored under a raw GSC URL is invisible — and
    # it was counted in `ingested`, which is how a failed join looked like a
    # successful one.
    resolved: list[tuple[str, str, PerformanceRecord]] = []
    unmatched: list[str] = []
    invalid: list[str] = []
    for row in rows:
        try:
            key = match_key(row["url"])
        except ValueError:
            invalid.append(row["url"])
            continue
        storage_key = crawled_by_key.get(key)
        if storage_key is None:
            unmatched.append(row["url"])
            continue
        resolved.append((storage_key, row["url"], PerformanceRecord(
            url=storage_key,
            period=period,
            gsc_clicks_mo=row["clicks"],
            gsc_impressions_mo=row["impressions"],
            gsc_ctr_mo=row["ctr"],
            gsc_avg_position_mo=row["position"],
            source_generated_at=generated_at,
        )))

    # `match_key` folds www/scheme/slash, so a GSC domain property routinely
    # resolves several source URLs onto one crawled page. Their traffic is
    # additive; writing them as separate records let the ledger's ON CONFLICT
    # overwrite the page's clicks with whichever landed last.
    records, folded = fold_performance_rows(resolved)

    await store.save_performance_records(records)

    return IngestResponse(
        ingested=len(records),
        period=period,
        coverage_start=start_date,
        coverage_end=end_date,
        period_settled=period_is_settled(period),
        received=len(rows),
        matched=len(resolved),
        unmatched_urls=sorted(set(unmatched)),
        invalid_urls=sorted(set(invalid)),
        folded_urls=folded,
    )


class PerformanceResponse(BaseModel):
    records: list[dict]
    review_flag: Optional[dict] = None


@router.get("/performance")
async def gsc_performance(
    url: str, job_id: Optional[str] = None, health_score: int = 50
):
    """Get GSC performance data + ReviewFlag for a URL.

    health_score defaults to 50 if not provided (the caller should pass the
    page's computed health score for accurate Vulnerable Star / Hidden Gem
    flagging).
    """
    _require_gsc_configured()

    store = _get_store()
    records = await store.get_performance_records(url=url)

    review_flag = None
    if records:
        flag = evaluate_refresh(
            records=records,
            health_score=health_score,
            today=date.today(),
        )
        review_flag = {"flagged": flag.flagged, "reasons": flag.reasons}

    return PerformanceResponse(
        records=[r.model_dump() for r in records],
        review_flag=review_flag,
    )
