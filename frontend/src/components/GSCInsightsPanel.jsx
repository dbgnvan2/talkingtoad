import PanelExplainer from './PanelExplainer.jsx'
import { useState, useEffect, useCallback } from 'react'
import { gscStatus, gscConnectUrl, gscDisconnect, gscIngest } from '../api'


// Map Google's permissionLevel to a short human label.
const PERMISSION_LABELS = {
  siteOwner: 'Owner',
  siteFullUser: 'Full',
  siteRestrictedUser: 'Restricted',
  siteUnverifiedUser: 'Unverified',
}

// Ranking for the smart default: higher wins. Anything unknown ranks lowest.
const PERMISSION_RANK = {
  siteOwner: 4,
  siteFullUser: 3,
  siteRestrictedUser: 2,
  siteUnverifiedUser: 1,
}

function permissionLabel(level) {
  return PERMISSION_LABELS[level] || level
}

// Pick the property with the BEST permission level (Owner > Full > Restricted >
// Unverified). Ties keep original order — so we never auto-select a property the
// connected account can't actually query.
function bestProperty(properties) {
  if (!properties || properties.length === 0) return null
  return properties.reduce((best, p) => {
    const rank = PERMISSION_RANK[p.permission_level] || 0
    const bestRank = PERMISSION_RANK[best.permission_level] || 0
    return rank > bestRank ? p : best
  }, properties[0])
}

function GSCInsightsPanel({ jobId }) {
  const [status, setStatus] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [ingesting, setIngesting] = useState(false)
  const [ingestDone, setIngestDone] = useState(false)
  // What the last pull covered: {period, coverage_start, coverage_end,
  // period_settled} from /api/gsc/ingest. Null until a pull returns.
  const [ingestCoverage, setIngestCoverage] = useState(null)
  const [selectedProperty, setSelectedProperty] = useState(null)
  const [performanceData, setPerformanceData] = useState({})
  const [showExplainer, setShowExplainer] = useState(false)

  const fetchStatus = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await gscStatus()
      setStatus(data)
      if (data.connected && data.properties?.length > 0) {
        setSelectedProperty(bestProperty(data.properties))
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchStatus()
  }, [fetchStatus])

  const handleDisconnect = async () => {
    try {
      await gscDisconnect()
      setStatus({ connected: false, properties: [], configured: true })
      setSelectedProperty(null)
      setPerformanceData({})
      setIngestDone(false)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleIngest = async () => {
    if (!selectedProperty || !jobId) return
    setIngesting(true)
    setError(null)
    try {
      // Phase 2: keep what the pull covered. "Ingested successfully" named no
      // month, so a pull of September's data looked the same as a pull of an
      // unfinished November — and the figures beneath it are per-month.
      const result = await gscIngest(selectedProperty.site_url, jobId)
      setIngestCoverage(result || null)
      setIngestDone(true)
    } catch (err) {
      setError(err.message)
    } finally {
      setIngesting(false)
    }
  }

  // Loading skeleton
  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-4 bg-gray-200 rounded w-1/3"></div>
          <div className="h-4 bg-gray-200 rounded w-1/2"></div>
        </div>
      </div>
    )
  }

  // 503 / not configured — quiet empty state
  if (status && !status.configured) {
    return (
      <div className="bg-white rounded-lg shadow p-6">
        <h3 className="text-lg font-semibold text-gray-500">Google Search Console</h3>
        <p className="text-sm text-gray-400 mt-2">GSC not configured</p>
      </div>
    )
  }

  // Error state
  if (error) {
    return (
      <div className="bg-white rounded-lg shadow p-6">
        <h3 className="text-lg font-semibold text-red-600">Google Search Console</h3>
        <p className="text-sm text-red-500 mt-2">Error: {error}</p>
        <button
          onClick={fetchStatus}
          className="mt-2 text-sm text-blue-600 hover:text-blue-800"
        >
          Retry
        </button>
      </div>
    )
  }

  // Not connected — show Connect button
  if (!status || !status.connected) {
    return (
      <div className="bg-white rounded-lg shadow p-6">
        <h3 className="text-lg font-semibold text-gray-900">Google Search Console</h3>
        <p className="text-sm text-gray-600 mt-2">
          Connect to see how your pages perform in Google Search.
        </p>
        <a
          href={gscConnectUrl()}
          className="inline-block mt-3 px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded hover:bg-blue-700"
        >
          Connect Google Search Console
        </a>
      </div>
    )
  }

  // Connected — full panel
  return (
    <div className="bg-white rounded-lg shadow p-6">
      <div className="flex items-center justify-between mb-1">
        <h3 className="text-lg font-semibold text-gray-900">Google Search Console</h3>
        <button
          onClick={() => setShowExplainer(!showExplainer)}
          className="text-sm text-blue-600 hover:text-blue-800"
          aria-label="Learn more about GSC Insights"
        >
          {showExplainer ? 'Hide' : 'Learn more'} ?
        </button>
      </div>

      {status.account_email ? (
        <p className="text-sm text-gray-600 mb-4">Connected as {status.account_email}</p>
      ) : (
        <p className="text-sm text-gray-400 mb-4">
          Account not identified — reconnect to show which Google account is connected.
        </p>
      )}

      {showExplainer && <PanelExplainer id="gsc-insights" className="mb-4" />}

      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700">Property</label>
          <select
            value={selectedProperty?.site_url || ''}
            onChange={(e) => {
              const prop = status.properties.find(p => p.site_url === e.target.value)
              setSelectedProperty(prop)
            }}
            className="mt-1 block w-full pl-3 pr-10 py-2 text-base border-gray-300 focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm rounded-md"
          >
            {status.properties.map(prop => (
              <option key={prop.site_url} value={prop.site_url}>
                {prop.site_url} — {permissionLabel(prop.permission_level)}
              </option>
            ))}
          </select>
          {selectedProperty &&
            (selectedProperty.permission_level === 'siteUnverifiedUser' ||
              selectedProperty.permission_level === 'siteRestrictedUser') && (
              <p className="mt-1 text-sm text-amber-600">
                Your connected account has limited access to this property — ingest may be
                denied. Pick a property marked Owner/Full, or grant this account access in
                Search Console.
              </p>
            )}
        </div>

        <div className="flex space-x-3">
          <button
            onClick={handleIngest}
            disabled={ingesting || !selectedProperty || !jobId}
            className="px-4 py-2 bg-green-600 text-white text-sm font-medium rounded hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {ingesting ? 'Ingesting...' : 'Ingest Performance Data'}
          </button>
          <button
            onClick={handleDisconnect}
            className="px-4 py-2 bg-red-600 text-white text-sm font-medium rounded hover:bg-red-700"
          >
            Disconnect
          </button>
        </div>

        {ingestDone && Object.keys(performanceData).length === 0 && (
          <div className="p-3 bg-green-50 border border-green-200 rounded text-sm text-green-700">
            <div>
              Performance data ingested successfully. Use the page audit panel to view per-page GSC metrics.
            </div>
            {ingestCoverage?.period && (
              <div className="mt-1 text-xs">
                Covers <span className="font-medium">{ingestCoverage.period}</span>
                {ingestCoverage.coverage_start && ingestCoverage.coverage_end
                  ? ` (${ingestCoverage.coverage_start} to ${ingestCoverage.coverage_end})`
                  : ''}
                {ingestCoverage.period_settled === false && (
                  <span className="text-amber-700">
                    {' '}&mdash; Search Console has not finished this month, so these
                    figures are incomplete.
                  </span>
                )}
              </div>
            )}
          </div>
        )}

        {Object.keys(performanceData).length > 0 && (
          <div className="mt-4">
            <h4 className="text-sm font-medium text-gray-700 mb-2">Page Performance</h4>
            <div className="space-y-2">
              {Object.entries(performanceData).map(([url, data]) => (
                <div key={url} className="p-3 bg-gray-50 rounded">
                  <p className="text-sm font-medium text-gray-900 truncate">{url}</p>
                  {data.error ? (
                    <p className="text-sm text-red-500 mt-1">Error: {data.error}</p>
                  ) : (
                    <>
                      <div className="mt-1 grid grid-cols-3 gap-2 text-sm">
                        <div>
                          <span className="text-gray-500">Clicks:</span>{' '}
                          <span className="font-medium">{data.clicks || 0}</span>
                        </div>
                        <div>
                          <span className="text-gray-500">Impressions:</span>{' '}
                          <span className="font-medium">{data.impressions || 0}</span>
                        </div>
                        <div>
                          <span className="text-gray-500">Position:</span>{' '}
                          <span className="font-medium">{data.position?.toFixed(1) || 'N/A'}</span>
                        </div>
                      </div>
                      {data.reviewFlag && (
                        <div className="mt-2 p-2 bg-yellow-50 border border-yellow-200 rounded">
                          <p className="text-xs text-yellow-800">
                            <strong>Review for Improvements:</strong> {data.reviewFlag}
                          </p>
                        </div>
                      )}
                    </>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

export default GSCInsightsPanel
