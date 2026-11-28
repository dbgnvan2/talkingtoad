"""Google Search Console client with OAuth, backoff, and data fetching (M6.1).

Provides:
  - build_flow(): OAuth flow from env-based client config (no JSON file).
  - resolve_period_window(): the whole calendar month a pull covers.
  - fetch_page_performance(): GSC searchanalytics query with exponential backoff.
  - list_properties(): Enumerate verified GSC properties.

Tokens/creds are NEVER logged or returned in API responses.
"""

from __future__ import annotations

import calendar
import os
import time
import logging
from datetime import date, timedelta
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:  # names used only in annotations, which are lazy here
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import Flow

logger = logging.getLogger(__name__)


class GoogleLibrariesUnavailable(RuntimeError):
    """The google-* packages are not installed.

    GSC is opt-in: this module's docstring in api/routers/gsc.py promises that
    without GSC configured "TalkingToad behaves exactly as before". That
    promise was built for absent env vars and, until 2026-08-31, not for absent
    libraries — google-* is in neither requirements.txt nor the Dockerfile, so
    importing them at module level meant an optional feature stopped the whole
    application from starting. Importing lazily makes the stated contract true:
    a missing library disables GSC and nothing else.
    """


# Populated by _google() on first use. Kept as MODULE-LEVEL names, not
# function locals, for two reasons: the functions below resolve them at call
# time (so `mock.patch("api.services.gsc_client.build")` works, which the GSC
# tests have always relied on), and the import stays lazy so an absent optional
# package cannot stop the app from starting.
Flow = None
build = None
HttpError = None


def google_libraries_available() -> bool:
    """True if the optional google-* packages can be imported."""
    try:
        _google()
    except GoogleLibrariesUnavailable:
        return False
    return True


def _google() -> None:
    """Import the google-* packages on demand, binding the module-level names.

    Raises GoogleLibrariesUnavailable rather than ModuleNotFoundError so the
    router can turn it into the same 503 an unconfigured GSC returns.
    """
    global Flow, build, HttpError
    # Each name is bound independently, and an already-bound name is never
    # overwritten. Two failure modes this shape avoids, both hit while writing
    # it: a single "already loaded" flag let the first call inside a
    # `mock.patch(..., "build")` block import the real library and CLOBBER the
    # mock (a test then ran live Google client code); and returning early
    # whenever `build` was set left `HttpError` as None, so `except HttpError`
    # raised TypeError in the two tests that exercise the error paths.
    if Flow is not None and build is not None and HttpError is not None:
        return
    try:
        from google_auth_oauthlib.flow import Flow as _Flow
        from googleapiclient.discovery import build as _build
        from googleapiclient.errors import HttpError as _HttpError
    except ImportError as exc:  # pragma: no cover - needs the lib absent
        # ImportError, not just ModuleNotFoundError: a partially broken
        # install (a symbol renamed or moved in a future googleapiclient)
        # raises the parent class and would otherwise escape as a 500,
        # breaking the stated 'same 503 for an absent library as for an
        # absent setting' contract.
        raise GoogleLibrariesUnavailable(
            "Google Search Console support needs google-api-python-client, "
            "google-auth-oauthlib and google-auth, which are not installed. "
            "GSC is opt-in and local-only by design; install them to enable it."
        ) from exc
    if Flow is None:
        Flow = _Flow
    if build is None:
        build = _build
    if HttpError is None:
        HttpError = _HttpError

CLIENT_CONFIG = {
    "web": {
        "client_id": os.environ.get("GSC_OAUTH_CLIENT_ID", ""),
        "client_secret": os.environ.get("GSC_OAUTH_CLIENT_SECRET", ""),
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "redirect_uris": [os.environ.get("GSC_OAUTH_REDIRECT_URI", "")],
    }
}

# webmasters.readonly is the functional scope. openid + userinfo.email are
# standard non-sensitive scopes used only to identify which Google account
# connected (surfaced as "Connected as ..." in the panel). Adding them means
# existing users reconnect once to populate the account email; connections
# made before this change keep working (email shows null until reconnect).
SCOPES = [
    "https://www.googleapis.com/auth/webmasters.readonly",
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
]


def build_flow(state: Optional[str] = None) -> Flow:
    """Build a Google OAuth flow from CLIENT_CONFIG (env-based, no JSON file)."""
    _google()
    flow = Flow.from_client_config(CLIENT_CONFIG, scopes=SCOPES)
    redirect_uri = os.environ.get("GSC_OAUTH_REDIRECT_URI", "")
    flow.redirect_uri = redirect_uri

    # OAUTHLIB_INSECURE_TRANSPORT: only for localhost redirects (oauthlib
    # refuses non-https by default; safe for loopback on dev machine).
    if "localhost" in redirect_uri or "127.0.0.1" in redirect_uri:
        os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

    if state:
        flow.state = state
    return flow


# Google Search Console finalises Search-performance data on a lag: the most
# recent days of any query come back incomplete, and a month is only whole once
# that lag has passed its last day. Treating a partial month as a whole one is
# the same defect as reporting an unmeasured score as 100 — a figure that looks
# complete and is not. Canonical value: docs/thresholds.md.
GSC_SETTLE_LAG_DAYS = 3


def resolve_period_window(
    period: Optional[str] = None,
    *,
    today: Optional[date] = None,
    lag_days: int = GSC_SETTLE_LAG_DAYS,
) -> tuple[str, str, str]:
    """Return ``(period, start_date, end_date)`` for ONE WHOLE calendar month.

    `period` is a ``YYYY-MM`` label; omitted, it is the most recent month that
    GSC has finished settling (see GSC_SETTLE_LAG_DAYS).

    Why whole months rather than the rolling 30-day window this replaced:
    `performance_ledger` is ``PRIMARY KEY (url, period)``, so the label is not a
    caption — it decides which row a pull overwrites. A rolling window ending
    today cannot be labelled with a single month honestly. Before this, a pull
    on the 10th sent twenty days of the previous month to the ledger under this
    month's key, and a second pull later in the same month overwrote it with a
    different twenty days. Both the label and the arithmetic were wrong, and the
    ledger could not show that anything had been lost.

    `today` is injectable so the behaviour is testable without the wall clock —
    the clock dependency is what let a test pass in September and fail in
    November.

    Raises ValueError on a malformed or future `period`, rather than silently
    pulling some other month.
    """
    today = today or date.today()
    settled_through = today - timedelta(days=lag_days)

    if period is None:
        # The latest month every one of whose days is settled. Phrased as the
        # month containing `settled_through` when that month has also ENDED by
        # then, else the one before it. The simpler "always the month before"
        # rule is a day too conservative on the boundary: with a 3-day lag, a
        # 30-day November is whole on 3 December and that rule still withheld
        # it. It also keeps this function and `period_is_settled` in agreement
        # by construction — the default is settled, never merely probably so.
        cand_first = settled_through.replace(day=1)
        cand_last = date(
            cand_first.year, cand_first.month,
            calendar.monthrange(cand_first.year, cand_first.month)[1])
        last_whole = cand_last if cand_last <= settled_through else (
            cand_first - timedelta(days=1))
        period = f"{last_whole.year:04d}-{last_whole.month:02d}"

    try:
        year_s, month_s = period.split("-")
        year, month = int(year_s), int(month_s)
        first = date(year, month, 1)
    except (ValueError, AttributeError) as e:
        raise ValueError(
            f"period must be YYYY-MM, got {period!r}"
        ) from e
    if len(month_s) != 2 or len(year_s) != 4:
        raise ValueError(f"period must be YYYY-MM, got {period!r}")

    last = date(year, month, calendar.monthrange(year, month)[1])
    if first > today:
        raise ValueError(
            f"period {period} has not started yet (today is {today.isoformat()})"
        )
    return period, first.isoformat(), last.isoformat()


def period_is_settled(
    period: str,
    *,
    today: Optional[date] = None,
    lag_days: int = GSC_SETTLE_LAG_DAYS,
) -> bool:
    """True when GSC has finished settling every day in `period`.

    The caller discloses this rather than hiding it: an incomplete month shown
    as a complete one is the P12 pattern.
    """
    today = today or date.today()
    _, _, end_date = resolve_period_window(period, today=today, lag_days=lag_days)
    return date.fromisoformat(end_date) <= today - timedelta(days=lag_days)


async def fetch_page_performance(
    creds: Credentials,
    site_url: str,
    *,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> list[dict]:
    """Fetch GSC performance data for pages, with exponential backoff.

    `start_date`/`end_date` are inclusive ``YYYY-MM-DD`` bounds; omitted, they
    default to the whole calendar month `resolve_period_window` resolves. The
    caller that writes to the ledger resolves the window itself, so the label it
    stores and the days it asked for are the same decision.

    Returns list of dicts with keys: url, clicks, impressions, ctr, position.
    Retries up to 5 times on 429/5xx with exponential delay.
    """
    _google()
    service = build("searchconsole", "v1", credentials=creds, cache_discovery=False)
    if start_date is None or end_date is None:
        _, default_start, default_end = resolve_period_window()
        start_date = start_date or default_start
        end_date = end_date or default_end

    request_body = {
        "startDate": start_date,
        "endDate": end_date,
        "dimensions": ["page"],
        "rowLimit": 25000,
    }

    max_retries = 5
    base_delay = 1.0
    response = None

    for attempt in range(max_retries):
        try:
            response = (
                service.searchanalytics()
                .query(siteUrl=site_url, body=request_body)
                .execute()
            )
            break
        except HttpError as e:
            if e.resp.status in (429, 500, 502, 503) and attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt)
                logger.warning(
                    "GSC API retry %d/%d after %.1fs: %s",
                    attempt + 1, max_retries, delay, e,
                )
                time.sleep(delay)
            else:
                raise

    rows = response.get("rows", []) if response else []
    results = []
    for row in rows:
        results.append({
            "url": row["keys"][0],
            "clicks": row.get("clicks", 0),
            "impressions": row.get("impressions", 0),
            "ctr": row.get("ctr", 0.0),
            "position": row.get("position", 0.0),
        })
    return results


def list_properties(creds: Credentials) -> list[dict]:
    """List GSC properties with permission levels.

    Returns list of dicts: [{site_url, permission_level}, ...].
    Prefer siteOwner properties (frontend/caller decides).
    """
    _google()
    service = build("searchconsole", "v1", credentials=creds, cache_discovery=False)
    response = service.sites().list().execute()
    return [
        {"site_url": site["siteUrl"], "permission_level": site["permissionLevel"]}
        for site in response.get("siteEntry", [])
    ]
