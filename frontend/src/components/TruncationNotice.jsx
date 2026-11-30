/**
 * Phase 8 item 5.1 — a panel that was handed part of a list says so.
 *
 * Spec: §4.31 of docs/functional-specification.md
 *
 * CategoryPanel, AIReadinessPanel and SeverityPanel each group every issue they
 * were given by code, and render a per-code count and an affected-page list
 * from that grouping. None of them paginates. So a response shorter than the
 * total is not "page 1 of several" — it is group counts computed over a sample
 * and presented as the category's totals, next to a Summary tile showing the
 * real figure. Issues past the limit were unreachable, there being no pager.
 *
 * The limit is now the endpoint's own bound (`WHOLE_LIST_LIMIT`), which no real
 * site reaches. This component exists so that if one ever does, the shortfall
 * is on screen instead of silent — the same reason the image and external-link
 * caps report what they dropped (P2/P9). It renders nothing in the normal case.
 */
export default function TruncationNotice({ pagination, shown }) {
  const total = pagination?.total_issues
  if (typeof total !== 'number' || typeof shown !== 'number' || total <= shown) return null
  return (
    <div role="status" className="p-4 bg-amber-50 border border-amber-200 rounded-xl">
      <p className="text-amber-800 font-medium">
        Showing {shown.toLocaleString()} of {total.toLocaleString()} findings.
      </p>
      <p className="text-sm text-amber-700 mt-1">
        The counts and affected-page lists below cover only the findings shown, so they
        are lower than the totals for this view. Narrow the scan or use the export to
        see everything.
      </p>
    </div>
  )
}
