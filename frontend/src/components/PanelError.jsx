/**
 * Phase 7 — the mechanism behind all three dead UI contracts.
 *
 * Six panels handled a rejected request with `.catch(() => setData({ pages: [] }))`
 * or its equivalent. That renders a contract violation as "nothing to report",
 * which is pixel-identical to a clean site — so a 422 on every single call read
 * as good news, and three separate broken features shipped at once.
 *
 * This is the replacement: a panel that says the request failed and does not
 * pretend to know what the data would have been. CLAUDE.md's React rule asks
 * for an explicit error state on every API call; "no data" is not one.
 */
export default function PanelError({ what, error, onRetry }) {
  const detail = error?.message || (typeof error === 'string' ? error : null)
  return (
    <div className="bg-red-50 border border-red-200 rounded-xl p-4" role="alert">
      <p className="text-red-700 font-medium">
        {`Could not load ${what}.`}
      </p>
      <p className="text-sm text-red-600 mt-1">
        This is a failed request, not an empty result — the data below is not
        missing, it was never received.
      </p>
      {detail && (
        <p className="text-xs text-red-500 mt-2 font-mono break-all">{detail}</p>
      )}
      {onRetry && (
        <button
          onClick={onRetry}
          className="mt-3 px-3 py-1.5 bg-white border border-red-300 rounded-lg text-xs font-bold text-red-700 shadow-sm"
        >
          Try again
        </button>
      )}
    </div>
  )
}
