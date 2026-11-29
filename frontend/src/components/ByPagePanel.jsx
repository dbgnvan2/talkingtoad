import { useState, useEffect, useCallback } from 'react'
import { getPages } from '../api.js'
import Spinner from './Spinner.jsx'
import PanelError from './PanelError.jsx'
import CitabilityBadge from './CitabilityBadge.jsx'

export default function ByPagePanel({ jobId, domain, onPageClick }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)

  // Phase 7.1: the old handler was `.catch(() => setData({ pages: [] }))`, and
  // the request it wrapped was a 422 on every call — so this tab reported "no
  // crawled pages" for every job ever scanned, and looked exactly like a site
  // with nothing on it. A rejected request now says so.
  const load = useCallback(() => {
    setError(null)
    setData(null)
    getPages(jobId, { limit: 200 }).then(setData).catch(setError)
  }, [jobId])

  useEffect(() => { load() }, [load])

  if (error) return <PanelError what="the crawled page list" error={error} onRetry={load} />
  if (!data) return <Spinner />

  // P5.3: the level can empty a page's findings, and a row with every badge
  // suppressed is pixel-identical to a genuinely clean page — while that page's
  // own drawer reports what was hidden. `info_excluded` has been on every row
  // since 2026-09-01 and nothing read it (P25).
  const filtered = data.info_filtered || null
  const hidden = filtered?.hidden || 0

  return (
    <div className="space-y-4">
      <h2 className="text-xl font-bold text-gray-800">{domain ? `By Page - ${domain}` : 'By Page'}</h2>
      {hidden > 0 && (
        <p className="text-xs text-gray-500">
          {`${hidden} info notice${hidden === 1 ? '' : 's'} not scored at info detail `}
          <span className="font-semibold">{filtered.info_detail}</span>
          {filtered.pages_hidden > 0
            ? `, and ${filtered.pages_hidden} page${filtered.pages_hidden === 1 ? '' : 's'} left out of this filtered list.`
            : '.'}
        </p>
      )}
      <div className="bg-white border border-gray-200 rounded-3xl overflow-hidden shadow-sm">
      <table className="min-w-full divide-y divide-gray-200 text-sm">
        <thead className="bg-gray-50">
          <tr><th className="px-6 py-5 text-left font-bold text-gray-400 uppercase tracking-widest text-[9px]">Page URL</th><th className="px-6 py-5 text-center font-bold text-gray-400 uppercase tracking-widest text-[9px]">Citability</th><th className="px-6 py-5 text-center font-bold text-gray-400 uppercase tracking-widest text-[9px]">Issues Found</th></tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {data.pages.map(p => (
            <tr key={p.url} onClick={() => onPageClick(p.url)} className="hover:bg-green-50/30 cursor-pointer transition-colors group">
              <td className="px-6 py-4 font-mono text-xs text-gray-600 truncate max-w-lg group-hover:text-blue-600">{p.url}</td>
              <td className="px-6 py-4 text-center"><CitabilityBadge grade={p.citability_grade} /></td>
              <td className="px-6 py-4">
                <div className="flex justify-center gap-2">
                  {p.issue_counts.critical > 0 && <span className="bg-red-100 text-red-700 px-2.5 py-0.5 rounded-full text-[10px] font-black">{p.issue_counts.critical}</span>}
                  {p.issue_counts.warning > 0 && <span className="bg-amber-100 text-amber-700 px-2.5 py-0.5 rounded-full text-[10px] font-black">{p.issue_counts.warning}</span>}
                  {p.issue_counts.info > 0 && <span className="bg-blue-100 text-blue-700 px-2.5 py-0.5 rounded-full text-[10px] font-black">{p.issue_counts.info}</span>}
                  {p.issue_counts.info_excluded > 0 && (
                    <span
                      data-testid="not-scored"
                      title={`${p.issue_counts.info_excluded} info notice(s) found but not scored at this info detail`}
                      className="bg-gray-100 text-gray-500 px-2.5 py-0.5 rounded-full text-[10px] font-black"
                    >
                      +{p.issue_counts.info_excluded} not scored
                    </span>
                  )}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
    </div>
  )
}
