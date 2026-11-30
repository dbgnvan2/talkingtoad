import React, { useState, useEffect, useCallback, useMemo, Suspense } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import CATEGORIES from '../data/categories.generated.json'
import SeverityBadge from '../components/SeverityBadge.jsx'
import RecheckAllButton from '../components/RecheckAllButton.jsx'
import IssueHelpPanel from '../components/IssueHelpPanel.jsx'
import FixManager from '../components/FixManager.jsx'
import FixInlinePanel, { FIXABLE_CODES } from '../components/FixInlinePanel.jsx'
import FixBrokenLinkPanel, { FIXABLE_LINK_CODES } from '../components/FixBrokenLinkPanel.jsx'
import SettingsPanel from '../components/SettingsPanel.jsx'
import ConnectionsPanel from '../components/ConnectionsPanel.jsx'
import GeoSettings from '../components/GeoSettings.jsx'
import ImageAnalysisPanel from '../components/ImageAnalysisPanel.jsx'
import AIReadinessPanel from '../components/AIReadinessPanel.jsx'
import FaqSchemaModal from '../components/FaqSchemaModal.jsx'
import CategoryPanel from '../components/CategoryPanel.jsx'
import SeverityPanel from '../components/SeverityPanel.jsx'
import ByPagePanel from '../components/ByPagePanel.jsx'
import SummaryPanel from '../components/SummaryPanel.jsx'
import OrphanedImagesPanel from '../components/OrphanedImagesPanel.jsx'
import OrphanedPagesPanel from '../components/OrphanedPagesPanel.jsx'
import CategoryHelpModal from '../components/CategoryHelpModal.jsx'
import { IssueDetails } from '../components/IssueEvidence.jsx'
import { useTheme } from '../contexts/ThemeContext.jsx'
import { useToast } from '../contexts/ToastContext.jsx'

const GSCInsightsPanel = React.lazy(() => import('../components/GSCInsightsPanel'))
const PagePriorityPanel = React.lazy(() => import('../components/PagePriorityPanel'))
const FixFocusPanel = React.lazy(() => import('../components/FixFocusPanel'))
import { getIssueHelp } from '../data/issueHelp.js'
import sectionHelp from '../data/sectionHelp.js'
import {
  getResults, getResultsByCategory, getPages, getPageIssues,
  downloadCsv, downloadPdfReport, downloadExcelReport,
  authHeaders, getVerifiedLinks, getPredefinedCodes,
  getSuppressedCodes, getExemptAnchorUrls,
  getImageInfo, updateImageMeta, optimizeImage, analyzeWithAi, testAI,
  rescanUrl, analyzeHeadingSources, changeHeadingLevel, convertHeadingToBold,
  addVerifiedLink, removeVerifiedLink, addSuppressedCode, removeSuppressedCode,
  addExemptAnchorUrl, removeExemptAnchorUrl, markFixed,
  getPageAdvisor, getSiteAdvisor, verifyBrokenLinks, markBrokenLinkFixed, markIssueFixed, markAnchorFixed,
  getIgnoredImagePatterns, addIgnoredImagePattern, removeIgnoredImagePattern,
  getOrphanedMedia, getOrphanedPages
} from '../api.js'

const IMAGE_FIXABLE_CODES = new Set(['IMG_OVERSIZED', 'IMG_ALT_MISSING'])

// D6 — `extra` keys that IssueCard already renders itself, in richer,
// code-specific form (the empty-anchor fix table, the broken-link source list,
// the schema-mismatch list). Where one of these HAS CONTENT the hand-rolled
// block wins and the generic evidence block is suppressed, so a finding never
// lists its items twice.
//
// Two corrections from the 2026-09-01 cold sweep, both of which had silently
// reintroduced the very bug D6 exists to fix:
//
//   * The test was presence (`iss.extra?.[k]`) while every hand-rolled block
//     guards on `length > 0`. `[]` is TRUTHY in JS, so an empty array
//     suppressed the generic block and nothing replaced it. IMG_ALT_MISSING
//     emits `img_missing_alt_srcs: []` in exactly the branch where the crawler
//     could not resolve the URLs — the one case where reading the page live is
//     the answer, and the button was switched off. Same for a sitemap-only
//     broken link, whose `occurrence_urls` is `[]`.
//   * `img_missing_alt_srcs` had NO in-card block at all — its only uses feed
//     ImageFixPanel, which renders only after the operator clicks Fix. So the
//     highest-volume code showed no details in the normal reading flow.
//     Removed. `breakdown` renders a KB table but drops the `diagnosis`
//     sentence that the evidence module exists to surface, so it is no longer
//     suppressed either.
//
// Keyed on what is actually rendered, which is the right principle; `hasRows`
// below is what makes the implementation match it.
const HAND_ROLLED_EVIDENCE_KEYS = [
  'empty_anchors', 'empty_anchor_hrefs', 'duplicate_urls',
  'mismatched_fields', 'occurrence_urls',
]

// A hand-rolled block renders only when its key has CONTENT — every one of them
// guards on `length > 0`, so presence alone is the wrong predicate.
function hasHandRolledBlock(extra) {
  if (!extra) return false
  return HAND_ROLLED_EVIDENCE_KEYS.some(
    k => Array.isArray(extra[k]) && extra[k].length > 0)
}

const AI_TEXT_SUGGESTION_CODES = new Set([
  // Title / meta
  'TITLE_MISSING', 'TITLE_TOO_SHORT', 'TITLE_TOO_LONG', 'TITLE_DUPLICATE',
  'META_DESC_MISSING', 'META_DESC_TOO_SHORT', 'META_DESC_TOO_LONG', 'META_DESC_DUPLICATE',
  // Social / OG (merged)
  'SOCIAL_PREVIEW_METADATA_MISSING',
  // Headings
  'H1_MISSING', 'H1_MULTIPLE', 'HEADING_EMPTY',
  // Images
  'IMG_ALT_MISSING', 'IMG_ALT_TOO_SHORT', 'IMG_ALT_TOO_LONG',
  'IMG_ALT_GENERIC', 'IMG_ALT_DUP_FILENAME', 'IMG_ALT_MISUSED',
  // Links
  'LINK_EMPTY_ANCHOR',
  // Content
  'THIN_CONTENT',
  // Schema
  'SCHEMA_ORG_MISSING',
  // AI readiness — text AI can rewrite
  'CONVERSATIONAL_H2_MISSING', 'QUERY_COVERAGE_WEAK',
])

// CATEGORIES (the tab bar) is imported from categories.generated.json — the
// single source of truth is registry.CATEGORY_DISPLAY (CLN2). Regenerate with
// `python scripts/generate_categories_json.py`; do not hand-edit the list here.

const TAB_SUMMARY        = 0
const TAB_BY_PAGE        = CATEGORIES.length + 1
const TAB_ORPHAN_IMAGES  = CATEGORIES.length + 2
const TAB_ORPHAN_PAGES   = CATEGORIES.length + 3
const TAB_FIX_MGR        = CATEGORIES.length + 4
const TAB_FIX_FOCUS      = CATEGORIES.length + 5

export default function Results() {
  const { jobId } = useParams()
  const navigate = useNavigate()
  const [activeTab, setActiveTab] = useState(TAB_SUMMARY)
  const [activeSeverity, setActiveSeverity] = useState(null) // 'critical', 'warning', or 'info'
  // E4: the issue code a systemic-defect row asked to open, so the category
  // panel can expand straight to it instead of leaving the reader to hunt.
  const [focusIssueCode, setFocusIssueCode] = useState(null)
  const [summary, setSummary] = useState(null)
  const [summaryError, setSummaryError] = useState(null)
  const [csvError, setCsvError] = useState(null)
  const [focusedPageUrl, setFocusedPageUrl] = useState(null)
  const [showPdfModal, setShowPdfModal] = useState(false)
  const [showSettings, setShowSettings] = useState(false)
  const [showConnections, setShowConnections] = useState(false)
  const [showGeoSettings, setShowGeoSettings] = useState(false)
  const [showCategoryHelp, setShowCategoryHelp] = useState(null) // category key when help modal is open

  const loadSummary = useCallback(() => {
    getResults(jobId)
      .then(res => {
        if (res?.summary) setSummary(res.summary)
        else throw new Error("Invalid response from server")
      })
      .catch(err => setSummaryError(err.message))
  }, [jobId])

  useEffect(() => { loadSummary() }, [loadSummary])

  async function handlePdfDownload(options) {
    try { await downloadPdfReport(jobId, options) } 
    catch (err) { setCsvError('PDF generation failed.') }
  }

  if (summaryError) {
    return (
      <div className="max-w-2xl mx-auto mt-20 p-8 bg-white border border-red-100 rounded-2xl text-center">
        <p className="text-4xl mb-4">⚠️</p>
        <h1 className="text-xl font-bold text-gray-800">Error Loading Results</h1>
        <p className="text-gray-500 mt-2">{summaryError}</p>
        <button onClick={() => navigate('/')} className="mt-6 px-6 py-2 bg-green-600 text-white rounded-xl font-bold">Return Home</button>
      </div>
    )
  }

  if (!summary) {
    return (
      <div className="max-w-6xl mx-auto px-4 py-20 text-center">
        <Spinner />
        <p className="mt-4 text-gray-400 font-bold uppercase tracking-widest animate-pulse">Loading Results...</p>
      </div>
    )
  }

  // Domain extracted from backend job data — used in all section headers
  const domain = summary.target_url?.replace(/^https?:\/\//, '').replace(/\/+$/, '') || ''

  const imageTabIdx = CATEGORIES.findIndex(c => c.key === 'image') + 1

  return (
    <main className="max-w-6xl mx-auto px-4 py-8">
      {/* Header */}
      <div className="flex justify-between items-end mb-8">
        <div>
          <button onClick={() => navigate('/')} className="text-xs font-bold text-green-600 uppercase tracking-widest hover:underline mb-1">← Start New Scan</button>
          <h1 className="text-2xl font-bold text-gray-800">
            {domain ? `Audit Results - ${domain}` : 'Audit Results'}
          </h1>
        </div>
        <div className="flex gap-2">
          {csvError && <span className="text-red-600 text-xs self-center mr-2">{csvError}</span>}
          <RecheckAllButton jobId={jobId} onFinished={() => loadSummary()} />
          <button onClick={() => setShowSettings(true)} className="px-3 py-1.5 bg-white border border-gray-300 rounded-lg text-xs font-bold shadow-sm" title="Display Settings" aria-label="Display settings">⚙</button>
          <button onClick={() => setShowConnections(true)} className="px-3 py-1.5 bg-white border border-gray-300 rounded-lg text-xs font-bold shadow-sm" title="Test Connections" aria-label="Connections">Connections</button>
          <button onClick={() => setShowGeoSettings(true)} className="px-3 py-1.5 bg-blue-600 text-white rounded-lg text-xs font-bold shadow-sm" title="GEO Settings">GEO</button>
          <button onClick={() => downloadCsv(jobId).catch(() => setCsvError('CSV failed'))} className="px-3 py-1.5 bg-white border border-gray-300 rounded-lg text-xs font-bold shadow-sm">CSV</button>
          <button onClick={() => downloadExcelReport(jobId).catch(() => setCsvError('Excel failed'))} className="px-3 py-1.5 bg-white border border-gray-300 rounded-lg text-xs font-bold shadow-sm">Excel</button>
          <button onClick={() => setShowPdfModal(true)} className="px-3 py-1.5 bg-green-600 text-white rounded-lg text-xs font-bold shadow-sm">PDF Report</button>
        </div>
      </div>

      {/* Tab Navigation - Grouped */}
      <div className="border-b border-gray-200 mb-6">
        <div className="flex gap-1 overflow-x-auto whitespace-nowrap">
          {/* Overview */}
          <TabButton label="Summary" active={!activeSeverity && activeTab === TAB_SUMMARY} onClick={() => { setActiveSeverity(null); setActiveTab(TAB_SUMMARY) }} />

          {/* Issues group */}
          <div className="flex items-center">
            <span className="text-[9px] font-black text-gray-300 uppercase tracking-widest px-2 self-end pb-3">Issues</span>
            {CATEGORIES.filter(c => c.key !== 'image').map((c) => {
              const tabIdx = CATEGORIES.indexOf(c) + 1
              return <TabButton key={c.key} label={c.label} active={!activeSeverity && activeTab === tabIdx} onClick={() => { setActiveSeverity(null); setActiveTab(tabIdx) }} />
            })}
          </div>

          {/* Media group */}
          <div className="flex items-center">
            <span className="text-[9px] font-black text-gray-300 uppercase tracking-widest px-2 self-end pb-3">Media</span>
            <TabButton label="Images" active={!activeSeverity && activeTab === imageTabIdx} onClick={() => { setActiveSeverity(null); setActiveTab(imageTabIdx) }} />
            <TabButton label="Orphaned Images" active={!activeSeverity && activeTab === TAB_ORPHAN_IMAGES} onClick={() => { setActiveSeverity(null); setActiveTab(TAB_ORPHAN_IMAGES) }} />
          </div>

          {/* Pages group */}
          <div className="flex items-center">
            <span className="text-[9px] font-black text-gray-300 uppercase tracking-widest px-2 self-end pb-3">Pages</span>
            <TabButton label="By Page" active={!activeSeverity && activeTab === TAB_BY_PAGE} onClick={() => { setActiveSeverity(null); setActiveTab(TAB_BY_PAGE) }} />
            <TabButton label="Orphaned" active={!activeSeverity && activeTab === TAB_ORPHAN_PAGES} onClick={() => { setActiveSeverity(null); setActiveTab(TAB_ORPHAN_PAGES) }} />
          </div>

          {/* Actions */}
          <TabButton label="Fix Manager" active={!activeSeverity && activeTab === TAB_FIX_MGR} onClick={() => { setActiveSeverity(null); setActiveTab(TAB_FIX_MGR) }} />
          <TabButton label="Fix Focus" active={!activeSeverity && activeTab === TAB_FIX_FOCUS} onClick={() => { setActiveSeverity(null); setActiveTab(TAB_FIX_FOCUS) }} />
        </div>
      </div>

      {/* Tab Content */}
      <div className="min-h-[400px]">
        {activeSeverity && (
          <SeverityPanel jobId={jobId} severity={activeSeverity} domain={domain} onPageClick={setFocusedPageUrl} onBack={() => setActiveSeverity(null)} />
        )}
        {!activeSeverity && activeTab === TAB_SUMMARY && (
          <SummaryPanel summary={summary} domain={domain} onCategoryClick={(i, issueCode) => { setActiveSeverity(null); setFocusIssueCode(issueCode || null); setActiveTab(i + 1) }} onSeverityClick={sev => { setActiveTab(TAB_SUMMARY); setActiveSeverity(sev) }} onPageClick={setFocusedPageUrl} jobId={jobId} onShowPdfModal={() => setShowPdfModal(true)} onShowCategoryHelp={setShowCategoryHelp} onShowGeoSettings={() => setShowGeoSettings(true)} />
        )}
        {!activeSeverity && activeTab >= 1 && activeTab <= CATEGORIES.length && (
          CATEGORIES[activeTab - 1].key === 'image'
            ? <ImageAnalysisPanel jobId={jobId} domain={domain} onPageClick={setFocusedPageUrl} onShowHelp={() => setShowCategoryHelp('image')} />
            : CATEGORIES[activeTab - 1].key === 'ai_readiness'
            ? <AIReadinessPanel jobId={jobId} domain={domain} onPageClick={setFocusedPageUrl} onShowHelp={() => setShowCategoryHelp('ai_readiness')} />
            : <CategoryPanel jobId={jobId} category={CATEGORIES[activeTab - 1]} domain={domain} onPageClick={setFocusedPageUrl} onShowHelp={() => setShowCategoryHelp(CATEGORIES[activeTab - 1].key)} onSummaryRefresh={loadSummary} focusIssueCode={focusIssueCode} />
        )}
        {!activeSeverity && activeTab === TAB_BY_PAGE && (
          <ByPagePanel jobId={jobId} domain={domain} onPageClick={setFocusedPageUrl} />
        )}
        {!activeSeverity && activeTab === TAB_ORPHAN_IMAGES && (
          <OrphanedImagesPanel jobId={jobId} domain={domain} />
        )}
        {!activeSeverity && activeTab === TAB_ORPHAN_PAGES && (
          <OrphanedPagesPanel jobId={jobId} domain={domain} onPageClick={setFocusedPageUrl} />
        )}
        {!activeSeverity && activeTab === TAB_FIX_MGR && <FixManager jobId={jobId} domain={domain} />}
        {!activeSeverity && activeTab === TAB_FIX_FOCUS && (
          <Suspense fallback={<div className="bg-white rounded-lg shadow p-6 animate-pulse"><div className="h-4 bg-gray-200 rounded w-1/3"></div></div>}>
            <FixFocusPanel jobId={jobId} />
          </Suspense>
        )}
      </div>

      {/* Page Priority Work Queue — opt-in, lazy-loaded */}
      <div className="mt-6">
        <Suspense fallback={<div className="bg-white rounded-lg shadow p-6 animate-pulse"><div className="h-4 bg-gray-200 rounded w-1/3"></div></div>}>
          <PagePriorityPanel jobId={jobId} />
        </Suspense>
      </div>

      {/* GSC Insights — opt-in, lazy-loaded */}
      <div className="mt-6">
        <Suspense fallback={<div className="bg-white rounded-lg shadow p-6 animate-pulse"><div className="h-4 bg-gray-200 rounded w-1/3"></div></div>}>
          <GSCInsightsPanel jobId={jobId} />
        </Suspense>
      </div>

      {/* Slide-over Page Audit Panel (The "Right Side Panel") */}
      {focusedPageUrl && (
        <PageFocusPanel jobId={jobId} pageUrl={focusedPageUrl} onClose={() => { setFocusedPageUrl(null); loadSummary() }} onRescan={() => loadSummary()} />
      )}

      {showPdfModal && (
        <ExportReportModal onClose={() => setShowPdfModal(false)} onDownload={handlePdfDownload} />
      )}

      {showSettings && (
        <SettingsPanel onClose={() => setShowSettings(false)} />
      )}

      {showConnections && (
        <ConnectionsPanel onClose={() => setShowConnections(false)} />
      )}

      {showGeoSettings && (
        <GeoSettings
          domain={summary.target_url?.replace(/^https?:\/\/(www\.)?/, '').split('/')[0] || ''}
          isOpen={showGeoSettings}
          onClose={() => setShowGeoSettings(false)}
        />
      )}

      {showCategoryHelp && (
        <CategoryHelpModal categoryKey={showCategoryHelp} onClose={() => setShowCategoryHelp(null)} />
      )}
    </main>
  )
}

function SeverityStatCard({ label, value, severity, onClick }) {
  const { getFontClass } = useTheme()
  const colors = {
    critical: { text: 'text-red-600', hoverBorder: 'hover:border-red-400' },
    warning: { text: 'text-amber-600', hoverBorder: 'hover:border-amber-400' },
    info: { text: 'text-blue-600', hoverBorder: 'hover:border-blue-400' }
  }
  const c = colors[severity]

  return (
    <button
      onClick={onClick}
      disabled={value === 0}
      className={`bg-white border border-gray-200 rounded-3xl p-6 text-center shadow-sm transition-all ${value > 0 ? `${c.hoverBorder} hover:shadow-md cursor-pointer` : 'opacity-60 cursor-default'}`}
    >
      <p className={`font-black uppercase tracking-widest mb-1 ${c.text}`} style={getFontClass('headingSize')}>{label}</p>
      <p className={`font-black ${c.text}`} style={{ ...getFontClass('badgeSize'), fontSize: `${getFontClass('badgeSize').fontSize.replace('px', '') * 2.5}px` }}>{value}</p>
    </button>
  )
}

// D5 — a code's friendly name, falling back to the raw code. The banner names
// findings the operator recognises from the issue list, not bare identifiers.
function codeLabel(code) {
  return getIssueHelp(code)?.title || code
}

/**
 * D5 — what the re-check found.
 *
 * The endpoint has always returned this; nothing rendered it, so a re-check
 * that cleared a finding looked exactly like one that changed nothing, and a
 * blocked page (403/429 — returned as HTTP 200 with a caveat) looked like a
 * plain reload. That is what "it just reloads" was.
 *
 * Rule this must not break: a re-check that resolved nothing must never read
 * as success. No green, no tick, no "done" — only what is still there.
 *
 * Spec: docs/functional-specification.md (D5)
 */
export function RecheckResultBanner({ result, onDismiss }) {
  if (!result) return null

  const shell = (tone, children) => (
    <div className={`mb-4 rounded-xl border p-4 text-sm ${tone}`} role="status" aria-live="polite">
      <div className="flex justify-between items-start gap-3">
        <div className="min-w-0 space-y-1">{children}</div>
        <button
          onClick={onDismiss}
          className="flex-shrink-0 text-lg leading-none opacity-50 hover:opacity-100"
          aria-label="Dismiss re-check result"
        >&times;</button>
      </div>
    </div>
  )

  if (result.kind === 'failed') {
    return shell('bg-red-50 border-red-200 text-red-800', (
      <>
        <p className="font-bold">Re-check failed</p>
        <p>{result.message}</p>
        <p className="text-xs opacity-80">Nothing was changed. The findings below are from the last successful check.</p>
      </>
    ))
  }

  if (result.kind === 'unreadable') {
    return shell('bg-amber-50 border-amber-200 text-amber-900', (
      <>
        <p className="font-bold">The page could not be read — nothing was re-checked</p>
        <p>{result.caveat}</p>
      </>
    ))
  }

  const resolved = result.resolved_codes || []
  const stillPresent = result.still_present_codes || []
  const newlyFound = result.newly_found_codes || []
  const carriedOver = result.carried_over_codes || []

  return shell('bg-white border-gray-200 text-gray-700', (
    <>
      <p className="font-bold text-gray-800">Re-checked this page</p>
      {resolved.length > 0 && (
        <p className="text-green-700">
          <span className="font-semibold">No longer found:</span>{' '}
          {resolved.map(codeLabel).join(', ')}
        </p>
      )}
      {stillPresent.length > 0 && (
        <p>
          <span className="font-semibold">Still present:</span>{' '}
          {stillPresent.length} finding{stillPresent.length === 1 ? '' : 's'} — {stillPresent.map(codeLabel).join(', ')}
        </p>
      )}
      {newlyFound.length > 0 && (
        <p>
          <span className="font-semibold">Newly found:</span>{' '}
          {newlyFound.map(codeLabel).join(', ')}
        </p>
      )}
      {resolved.length === 0 && stillPresent.length === 0 && newlyFound.length === 0 && (
        <p>No findings on this page were affected.</p>
      )}
      {carriedOver.length > 0 && (
        <div className="mt-2 pt-2 border-t border-gray-200 text-amber-900">
          <p>
            <span className="font-semibold">Not re-checked:</span>{' '}
            {carriedOver.map(codeLabel).join(', ')}
          </p>
          <p className="text-xs opacity-90">
            {result.checks_not_run_reason ||
              'These checks compare this page against the rest of the site, so a single-page re-check cannot evaluate them. They have been kept as they were — run a full crawl to have them checked.'}
          </p>
        </div>
      )}
    </>
  ))
}

// D5 — one place that turns a rescan response into banner state, so the ↻
// button and the post-WP-fix auto-rescan report the same event the same way.
export function toRecheckResult(res) {
  if (res?.page_unreadable) return { kind: 'unreadable', ...res }
  return { kind: 'checked', ...res }
}

export function PageFocusPanel({ jobId, pageUrl, onClose, onRescan }) {
  const toast = useToast()
  const [refreshing, setRefreshing] = useState(false)
  const [refreshKey, setRefreshKey] = useState(0)
  const [showSettings, setShowSettings] = useState(false)
  const [recheck, setRecheck] = useState(null)

  // A result describes one URL. Carrying it to the next page would attribute
  // findings to a page that was never re-checked.
  useEffect(() => { setRecheck(null) }, [pageUrl])

  async function handleRefresh() {
    setRefreshing(true)
    try {
      const res = await rescanUrl(jobId, pageUrl)
      setRecheck(toRecheckResult(res))
      setRefreshKey(k => k + 1)
      onRescan?.()
    } catch (err) {
      // Was console.error only: a 404, an expired token or a network error
      // spun the glyph and re-rendered the same data — indistinguishable from
      // the reload the owner reported.
      setRecheck({ kind: 'failed', message: err.message || 'Could not re-check this page.' })
      toast.error('Re-check failed: ' + (err.message || 'unknown error'))
    } finally {
      setRefreshing(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      <div className="absolute inset-0 bg-black/40 backdrop-blur-sm transition-opacity" onClick={onClose}></div>
      <div role="dialog" aria-modal="true" aria-label="Page audit" className="relative w-full max-w-2xl bg-gray-50 h-full shadow-2xl flex flex-col animate-slide-in">
        <div className="p-6 bg-white border-b shadow-sm">
          <div className="flex justify-between items-center">
            <div className="min-w-0 pr-4 flex-1">
              <h2 className="text-xl font-bold text-gray-800">Page Audit</h2>
              <p className="text-xs font-mono text-gray-400 truncate mt-1">{pageUrl}</p>
            </div>
            <div className="flex items-center gap-2 flex-shrink-0">
              <button
                onClick={() => setShowSettings(!showSettings)}
                className={`w-10 h-10 flex items-center justify-center rounded-full transition-all ${showSettings ? 'bg-indigo-100 text-indigo-600' : 'bg-gray-50 text-gray-400 hover:bg-gray-100'}`}
                title="Settings & Tools"
                aria-label="Settings and tools"
              >
                ⚙
              </button>
              {/* D5 — was "Refresh page data". The control re-fetches the live
                  page and re-runs the checks; a label promising a reload is why
                  it was read as one. */}
              <button
                onClick={handleRefresh}
                disabled={refreshing}
                className="w-10 h-10 flex items-center justify-center rounded-full bg-green-50 text-green-600 hover:bg-green-100 transition-all disabled:opacity-50"
                title="Re-check this page"
                aria-label="Re-check this page"
              >
                <span className={refreshing ? 'animate-spin' : ''}>↻</span>
              </button>
              <a
                href={pageUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="w-10 h-10 flex items-center justify-center rounded-full bg-blue-50 text-blue-600 hover:bg-blue-100 transition-all"
                title="Open page in new tab"
                aria-label="Open page in new tab"
              >
                ↗
              </a>
              <button onClick={onClose} className="w-10 h-10 flex items-center justify-center rounded-full bg-gray-100 text-gray-400 hover:text-gray-600 hover:bg-gray-200 transition-all text-2xl font-black" aria-label="Close page audit">&times;</button>
            </div>
          </div>
          {showSettings && (
            <SettingsToolbar jobId={jobId} pageUrl={pageUrl} onUpdate={() => { setRefreshKey(k => k + 1); onRescan?.() }} />
          )}
        </div>
        <div className="flex-1 overflow-y-auto p-6 scrollbar-thin">
          <RecheckResultBanner result={recheck} onDismiss={() => setRecheck(null)} />
          <PageDetail
            key={refreshKey}
            jobId={jobId}
            pageUrl={pageUrl}
            onRescan={onRescan}
            onRecheckResult={setRecheck}
          />
        </div>
      </div>
    </div>
  )
}

function SettingsToolbar({ jobId, pageUrl, onUpdate }) {
  const toast = useToast()
  const [aiStatus, setAiStatus] = useState(null)
  const [testing, setTesting] = useState(false)
  const [verifiedLinks, setVerifiedLinks] = useState([])
  const [suppressedCodes, setSuppressedCodes] = useState([])
  const [exemptAnchors, setExemptAnchors] = useState([])
  const [ignoredImages, setIgnoredImages] = useState([])
  const [newPattern, setNewPattern] = useState('')
  const [loading, setLoading] = useState(true)
  const [activeTab, setActiveTab] = useState('ai')

  useEffect(() => {
    async function loadSettings() {
      try {
        const [vl, sc, ea, ii] = await Promise.all([
          getVerifiedLinks().catch(() => ({ links: [] })),
          getSuppressedCodes().catch(() => ({ codes: [] })),
          getExemptAnchorUrls().catch(() => ({ urls: [] })),
          getIgnoredImagePatterns().catch(() => [])
        ])
        setVerifiedLinks(vl.links || [])
        setSuppressedCodes(sc.codes || [])
        setExemptAnchors(ea.urls || [])
        setIgnoredImages(Array.isArray(ii) ? ii : [])
      } finally {
        setLoading(false)
      }
    }
    loadSettings()
  }, [])

  async function handleTestAI() {
    setTesting(true)
    try {
      const result = await testAI()
      setAiStatus(result.message || 'AI connection successful')
    } catch (err) {
      setAiStatus('AI test failed: ' + err.message)
    } finally {
      setTesting(false)
    }
  }

  async function handleRemoveVerified(url) {
    try {
      await removeVerifiedLink(url)
      setVerifiedLinks(prev => prev.filter(l => l.url !== url))
      onUpdate?.()
    } catch (err) {
      toast.error('Failed to remove: ' + err.message)
    }
  }

  async function handleRemoveSuppressed(code) {
    try {
      await removeSuppressedCode(code)
      setSuppressedCodes(prev => prev.filter(c => c !== code))
      onUpdate?.()
    } catch (err) {
      toast.error('Failed to remove: ' + err.message)
    }
  }

  async function handleRemoveExempt(url) {
    try {
      await removeExemptAnchorUrl(url)
      setExemptAnchors(prev => prev.filter(e => e.url !== url))
      onUpdate?.()
    } catch (err) {
      toast.error('Failed to remove: ' + err.message)
    }
  }

  async function handleAddIgnoredImage() {
    const pattern = newPattern.trim()
    if (!pattern) return
    try {
      await addIgnoredImagePattern(pattern)
      setIgnoredImages(prev => [{ pattern, note: '', added_at: new Date().toISOString() }, ...prev])
      setNewPattern('')
      onUpdate?.()
    } catch (err) {
      toast.error('Failed to add: ' + err.message)
    }
  }

  async function handleRemoveIgnoredImage(pattern) {
    try {
      await removeIgnoredImagePattern(pattern)
      setIgnoredImages(prev => prev.filter(i => i.pattern !== pattern))
      onUpdate?.()
    } catch (err) {
      toast.error('Failed to remove: ' + err.message)
    }
  }

  return (
    <div className="mt-4 pt-4 border-t border-gray-100 animate-slide-in">
      <div className="flex gap-2 mb-3 flex-wrap">
        {['ai', 'verified', 'suppressed', 'exempt', 'images'].map(tab => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`text-[10px] font-bold px-3 py-1 rounded-full uppercase ${
              activeTab === tab ? 'bg-indigo-600 text-white' : 'bg-gray-100 text-gray-500 hover:bg-gray-200'
            }`}
          >
            {tab === 'ai' ? 'AI Test' : tab === 'verified' ? `Verified (${verifiedLinks.length})` : tab === 'suppressed' ? `Suppressed (${suppressedCodes.length})` : tab === 'exempt' ? `Exempt (${exemptAnchors.length})` : `Ignored Imgs (${ignoredImages.length})`}
          </button>
        ))}
      </div>

      {activeTab === 'ai' && (
        <div className="space-y-2">
          <button
            onClick={handleTestAI}
            disabled={testing}
            className="text-xs font-bold px-4 py-2 bg-indigo-100 text-indigo-700 rounded-lg hover:bg-indigo-200 disabled:opacity-50"
          >
            {testing ? 'Testing...' : 'Test AI Connection'}
          </button>
          {aiStatus && <p className="text-xs text-gray-600">{aiStatus}</p>}
        </div>
      )}

      {activeTab === 'verified' && (
        <div className="max-h-32 overflow-y-auto space-y-1">
          {loading ? <Spinner /> : verifiedLinks.length === 0 ? (
            <p className="text-xs text-gray-400">No verified links</p>
          ) : verifiedLinks.map(link => (
            <div key={link.url} className="flex items-center justify-between p-2 bg-white rounded-lg text-xs">
              <span className="truncate flex-1 text-gray-600 font-mono">{link.url}</span>
              <button onClick={() => handleRemoveVerified(link.url)} className="text-red-500 hover:text-red-700 ml-2" aria-label="Remove verified link">×</button>
            </div>
          ))}
        </div>
      )}

      {activeTab === 'suppressed' && (
        <div className="max-h-32 overflow-y-auto space-y-1">
          {loading ? <Spinner /> : suppressedCodes.length === 0 ? (
            <p className="text-xs text-gray-400">No suppressed issue codes</p>
          ) : suppressedCodes.map(code => (
            <div key={code} className="flex items-center justify-between p-2 bg-white rounded-lg text-xs">
              <span className="text-gray-700 font-mono">{code}</span>
              <button onClick={() => handleRemoveSuppressed(code)} className="text-red-500 hover:text-red-700 ml-2" aria-label="Remove suppressed code">×</button>
            </div>
          ))}
        </div>
      )}

      {activeTab === 'exempt' && (
        <div className="max-h-32 overflow-y-auto space-y-1">
          {loading ? <Spinner /> : exemptAnchors.length === 0 ? (
            <p className="text-xs text-gray-400">No exempt anchor URLs</p>
          ) : exemptAnchors.map(item => (
            <div key={item.url} className="flex items-center justify-between p-2 bg-white rounded-lg text-xs">
              <span className="truncate flex-1 text-gray-600 font-mono">{item.url}</span>
              <button onClick={() => handleRemoveExempt(item.url)} className="text-red-500 hover:text-red-700 ml-2" aria-label="Remove exempt anchor">×</button>
            </div>
          ))}
        </div>
      )}

      {activeTab === 'images' && (
        <div className="space-y-2">
          <p className="text-xs text-gray-500">Images matching these patterns are excluded from issue checks (substring match).</p>
          <div className="flex gap-2">
            <input
              type="text"
              value={newPattern}
              onChange={e => setNewPattern(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleAddIgnoredImage()}
              placeholder="e.g. /location.svg or /uploads/2024/04/"
              className="flex-1 border border-gray-300 rounded-lg px-3 py-1.5 text-xs focus:ring-2 focus:ring-indigo-200 focus:border-indigo-400 outline-none"
            />
            <button
              onClick={handleAddIgnoredImage}
              disabled={!newPattern.trim()}
              className="px-3 py-1.5 text-xs font-bold bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 disabled:opacity-50"
            >
              Add
            </button>
          </div>
          <div className="max-h-32 overflow-y-auto space-y-1">
            {loading ? <Spinner /> : ignoredImages.length === 0 ? (
              <p className="text-xs text-gray-400">No ignored image patterns</p>
            ) : ignoredImages.map(item => (
              <div key={item.pattern} className="flex items-center justify-between p-2 bg-white rounded-lg text-xs">
                <span className="truncate flex-1 text-gray-600 font-mono">{item.pattern}</span>
                <button onClick={() => handleRemoveIgnoredImage(item.pattern)} className="text-red-500 hover:text-red-700 ml-2 flex-shrink-0" aria-label="Remove ignored image pattern">×</button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function PageDetail({ jobId, pageUrl, onRescan, onRecheckResult }) {
  const toast = useToast()
  const [data, setData] = useState(null)
  const [openFixCode, setOpenFixCode] = useState(null)
  const [expandedSections, setExpandedSections] = useState({ metadata: false, headings: true, issues: true })
  const [aiRecommendations, setAiRecommendations] = useState(null)
  const [loadingAI, setLoadingAI] = useState(false)
  const [rescanning, setRescanning] = useState(false)
  const [showFaqSchema, setShowFaqSchema] = useState(false)

  const load = useCallback(() => {
    getPageIssues(jobId, pageUrl).then(setData).catch(() => {})
  }, [jobId, pageUrl])

  // After a WP fix, rescan the page to update issues in the database.
  // D5 — reports through the same banner as the ↻ button: one action, one
  // vocabulary, whichever control triggered it.
  const rescanAfterFix = useCallback(async () => {
    setRescanning(true)
    try {
      const res = await rescanUrl(jobId, pageUrl)
      onRecheckResult?.(toRecheckResult(res))
      load()
      onRescan?.()
    } catch (err) {
      onRecheckResult?.({
        kind: 'failed',
        message: err.message || 'Could not re-check this page after the fix.',
      })
    } finally {
      setRescanning(false)
    }
  }, [jobId, pageUrl, load, onRescan, onRecheckResult])

  useEffect(() => { load() }, [load])

  const handleGetAIRecommendations = async () => {
    setLoadingAI(true)
    try {
      const result = await getPageAdvisor(jobId, pageUrl)
      setAiRecommendations(result.recommendations)
    } catch (err) {
      toast.error('Failed to get AI recommendations: ' + err.message)
    } finally {
      setLoadingAI(false)
    }
  }

  if (!data) return <div className="py-20"><Spinner /></div>

  const toggleSection = (section) => {
    setExpandedSections(prev => ({ ...prev, [section]: !prev[section] }))
  }

  // Flatten issues from by_category into a single list
  const allIssues = Object.entries(data.by_category || {}).flatMap(([cat, issues]) =>
    issues.map(iss => ({ ...iss, category: cat }))
  )

  // Group issues by category for display
  const grouped = allIssues.reduce((acc, iss) => {
    if (!acc[iss.category]) acc[iss.category] = []
    acc[iss.category].push(iss)
    return acc
  }, {})

  const pageData = data.page_data || {}

  return (
    <div className="space-y-6">
      {/* Rescan indicator */}
      {rescanning && (
        <div className="flex items-center gap-2 p-3 bg-blue-50 border border-blue-200 rounded-lg">
          <span className="animate-spin text-blue-600">&#8635;</span>
          <span className="text-sm text-blue-700 font-medium">Rescanning page to update issues...</span>
        </div>
      )}

      {/* AI Recommendations Button */}
      <div className="flex justify-end gap-2">
        {allIssues.some(i => i.issue_code === 'FAQ_SCHEMA_MISSING') && (
          <button
            onClick={() => setShowFaqSchema(true)}
            className="px-4 py-2 bg-green-600 text-white rounded-lg text-sm font-bold hover:bg-green-700 transition-all"
          >
            Generate FAQ Schema
          </button>
        )}
        <button
          onClick={handleGetAIRecommendations}
          disabled={loadingAI}
          className="px-4 py-2 bg-purple-600 text-white rounded-lg text-sm font-bold hover:bg-purple-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
        >
          {loadingAI ? 'Analyzing...' : 'Get AI Recommendations'}
        </button>
      </div>

      {showFaqSchema && (
        <FaqSchemaModal jobId={jobId} pageUrl={pageUrl} onClose={() => setShowFaqSchema(false)} />
      )}

      {/* AI Recommendations Display */}
      {aiRecommendations && (
        <AIRecommendationsPanel recommendations={aiRecommendations} onClose={() => setAiRecommendations(null)} />
      )}

      {/* Page Metadata Section */}
      <CollapsibleSection
        title="Page Metadata"
        expanded={expandedSections.metadata}
        onToggle={() => toggleSection('metadata')}
        badge={<span className="text-[9px] px-2 py-0.5 bg-gray-100 text-gray-500 rounded-full font-bold">SEO</span>}
        helpContent={sectionHelp.page_metadata}
      >
        <div className="space-y-4">
          <MetadataField label="Title" value={pageData.title} limit={60} />
          <MetadataField label="Meta Description" value={pageData.meta_description} limit={160} />
          <MetadataField label="H1 Tags" value={pageData.h1_tags?.join(' | ') || '(none)'} />
          <MetadataField label="Canonical URL" value={pageData.canonical_url} />
          {pageData.og_title && <MetadataField label="OG Title" value={pageData.og_title} />}
          {pageData.og_description && <MetadataField label="OG Description" value={pageData.og_description} />}
          {pageData.robots_directive && <MetadataField label="Robots Directive" value={pageData.robots_directive} />}
          <div className="flex gap-6 text-sm text-gray-500">
            {pageData.word_count != null && <span><strong>Words:</strong> {pageData.word_count}</span>}
            {/* Item 4.4 (2026-11-29): a non-HTML asset's body is never read, so
                its size comes from Content-Length or from nowhere — and both
                used to arrive here as 0, printing "Size: 0 KB" for a 3 MB
                photo. `response_size_source` says which happened: only "body"
                and "header" are numbers worth showing (P31).
                Spec: docs/functional-specification.md §4.38 */}
            {pageData.response_size_source === 'unreported' ? (
              <span><strong>Size:</strong> not reported by the server</span>
            ) : pageData.response_size_bytes != null && (
              <span>
                <strong>Size:</strong> {Math.round(pageData.response_size_bytes / 1024)} KB
                {pageData.response_size_source === 'header' && ' (as reported)'}
              </span>
            )}
          </div>
        </div>
      </CollapsibleSection>

      {/* Headings Section */}
      <CollapsibleSection
        title="Headings Structure"
        expanded={expandedSections.headings}
        onToggle={() => toggleSection('headings')}
        badge={pageData.headings_outline?.length > 0 && (
          <span className="text-[9px] px-2 py-0.5 bg-indigo-100 text-indigo-600 rounded-full font-bold">{pageData.headings_outline.length} headings</span>
        )}
        helpContent={sectionHelp.headings_structure}
      >
        <HeadingsPanel jobId={jobId} pageUrl={pageUrl} headings={pageData.headings_outline || []} onUpdate={rescanAfterFix} />
      </CollapsibleSection>

      {/* Issues Section */}
      <CollapsibleSection
        title="Issues Found"
        expanded={expandedSections.issues}
        onToggle={() => toggleSection('issues')}
        badge={data.total_issues > 0 && (
          <span className="text-[9px] px-2 py-0.5 bg-red-100 text-red-600 rounded-full font-bold">{data.total_issues} issues</span>
        )}
        helpContent={sectionHelp.issues_found}
      >
        {/* Info detail (2026-09-01): the drawer shows the scan's audit scope;
            what the level left out is named here, never silently absent. */}
        {data.info_filtered?.hidden > 0 && (
          <p data-testid="page-info-excluded" className="mb-3 text-xs text-blue-800 bg-blue-50 border border-blue-200 rounded-lg px-3 py-2">
            {data.info_filtered.hidden} info notice{data.info_filtered.hidden === 1 ? '' : 's'} on this page excluded by the scan&apos;s info detail setting — not shown and not counted in the health score.
          </p>
        )}
        {Object.keys(grouped).length === 0 ? (
          <div className="py-8 text-center text-gray-400 font-medium">
            <span className="text-2xl block mb-2">✓</span>
            No issues found on this page
          </div>
        ) : (
          <div className="space-y-8">
            {Object.entries(grouped).map(([cat, issues]) => (
              <div key={cat} className="space-y-3">
                <h4 className="text-sm font-black text-gray-400 uppercase tracking-widest ml-1 border-l-2 border-gray-200 pl-2">{cat.replace('_', ' ')}</h4>
                <div className="space-y-3">
                  {issues.map((iss, idx) => (
                    <IssueCard
                      key={`${iss.issue_code}-${idx}`}
                      issue={iss}
                      jobId={jobId}
                      pageUrl={pageUrl}
                      isOpen={openFixCode === `${iss.issue_code}-${idx}`}
                      onToggleFix={() => setOpenFixCode(openFixCode === `${iss.issue_code}-${idx}` ? null : `${iss.issue_code}-${idx}`)}
                      onFixComplete={() => { setOpenFixCode(null); rescanAfterFix() }}
                    />
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </CollapsibleSection>
    </div>
  )
}

function CollapsibleSection({ title, expanded, onToggle, badge, helpContent, children }) {
  const { getFontClass } = useTheme()
  const [showHelp, setShowHelp] = useState(false)
  return (
    <div className="bg-white border border-gray-200 rounded-2xl overflow-hidden shadow-sm">
      <div className="w-full flex items-center justify-between px-5 py-4">
        <button
          onClick={onToggle}
          className="flex items-center gap-3 flex-1 text-left hover:opacity-80 transition-opacity"
        >
          <span className="font-bold text-gray-800" style={{ ...getFontClass('headingSize'), fontSize: `${getFontClass('headingSize').fontSize.replace('px', '') * 1.3}px` }}>{title}</span>
          {badge}
        </button>
        <div className="flex items-center gap-2 ml-2">
          {helpContent && (
            <button
              onClick={() => setShowHelp(h => !h)}
              className={`w-6 h-6 flex items-center justify-center rounded-full text-xs font-black transition-colors ${showHelp ? 'bg-blue-100 text-blue-600' : 'bg-gray-100 text-gray-400 hover:text-gray-600'}`}
              title="What is this?"
              aria-label="Show section help"
            >?</button>
          )}
          <button onClick={onToggle} className="text-gray-600 text-xl font-black px-1">{expanded ? '▲' : '▼'}</button>
        </div>
      </div>
      {showHelp && helpContent && (
        <div className="px-5 pb-4 pt-0 bg-blue-50 border-t border-blue-100 space-y-2">
          <p className="text-sm text-gray-700"><span className="font-black text-blue-700">What this is: </span>{helpContent.what}</p>
          <p className="text-sm text-gray-700"><span className="font-black text-blue-700">Why it matters: </span>{helpContent.why}</p>
          <p className="text-sm text-gray-700"><span className="font-black text-blue-700">How to act on it: </span>{helpContent.how}</p>
        </div>
      )}
      {expanded && (
        <div className="px-5 pb-5 border-t border-gray-100 pt-4">
          {children}
        </div>
      )}
    </div>
  )
}

function MetadataField({ label, value, limit }) {
  const { getFontClass } = useTheme()
  const isEmpty = !value || value === '(none)'
  const isOverLimit = limit && value && value.length > limit
  return (
    <div className="mb-1">
      <p className="font-black text-gray-400 uppercase tracking-widest mb-0.5" style={getFontClass('headingSize')}>{label}</p>
      <p className={`${isEmpty ? 'text-gray-300 italic' : isOverLimit ? 'text-amber-600' : 'text-gray-700'}`} style={{ ...getFontClass('bodySize'), fontSize: `${getFontClass('bodySize').fontSize.replace('px', '') * 1.4}px` }}>
        {value || '(empty)'}
        {isOverLimit && <span className="ml-2 font-bold" style={getFontClass('bodySize')}>({value.length}/{limit})</span>}
      </p>
    </div>
  )
}

function HeadingsPanel({ jobId, pageUrl, headings, onUpdate }) {
  const toast = useToast()
  const [sources, setSources] = useState(null)
  const [loading, setLoading] = useState(false)
  const [editingIdx, setEditingIdx] = useState(null)
  const [actionLoading, setActionLoading] = useState(false)

  async function loadSources() {
    setLoading(true)
    try {
      const result = await analyzeHeadingSources(pageUrl, jobId)
      setSources(result.headings || [])
    } catch (err) {
      console.error('Failed to analyze headings:', err)
    } finally {
      setLoading(false)
    }
  }

  if (headings.length === 0) {
    return <div className="py-6 text-center text-gray-400 text-sm">No headings found on this page</div>
  }

  async function handleChangeLevel(heading, newLevel) {
    setActionLoading(true)
    try {
      const result = await changeHeadingLevel(pageUrl, heading.text, heading.level, newLevel)
      if (!result.success) {
        toast.error('Failed to change heading level: ' + (result.error || 'Unknown error'))
        return
      }
      setEditingIdx(null)
      onUpdate?.()
    } catch (err) {
      toast.error('Failed to change heading level: ' + err.message)
    } finally {
      setActionLoading(false)
    }
  }

  async function handleConvertToBold(heading) {
    setActionLoading(true)
    try {
      const result = await convertHeadingToBold(pageUrl, heading.text, heading.level)
      if (!result.success) {
        toast.error('Failed to convert to bold: ' + (result.error || 'Unknown error'))
        return
      }
      setEditingIdx(null)
      onUpdate?.()
    } catch (err) {
      toast.error('Failed to convert to bold: ' + err.message)
    } finally {
      setActionLoading(false)
    }
  }

  return (
    <div className="space-y-3">
      <div className="flex justify-between items-center mb-2">
        <p className="text-sm text-gray-500">{headings.length} heading{headings.length !== 1 ? 's' : ''} detected</p>
        {!sources && (
          <button
            onClick={loadSources}
            disabled={loading}
            className="text-sm font-bold text-indigo-600 hover:text-indigo-800 disabled:opacity-50"
          >
            {loading ? 'Analyzing...' : 'Analyze Sources →'}
          </button>
        )}
      </div>
      <div className="space-y-2">
        {headings.map((h, idx) => {
          const sourceInfo = sources?.find(s => s.text === h.text && s.level === h.level)
          const isFixable = sourceInfo?.fixable !== false
          const isEditing = editingIdx === idx

          return (
            <div key={`h${h.level}-${h.text}`} className="flex items-start gap-3 p-3 bg-gray-50 rounded-xl group hover:bg-gray-100 transition-colors">
              <span className={`flex-shrink-0 w-10 h-10 flex items-center justify-center rounded-lg text-sm font-black ${
                h.level === 1 ? 'bg-red-100 text-red-700' :
                h.level === 2 ? 'bg-amber-100 text-amber-700' :
                'bg-blue-100 text-blue-700'
              }`}>
                H{h.level}
              </span>
              <div className="flex-1 min-w-0">
                <p className="text-base text-gray-800 break-words">{h.text}</p>
                {sourceInfo && (
                  <div className="flex items-center gap-2 mt-1">
                    <span className={`text-xs px-2 py-0.5 rounded-full font-bold ${
                      sourceInfo.source === 'post_content' ? 'bg-green-100 text-green-700' :
                      sourceInfo.source === 'reusable_block' ? 'bg-purple-100 text-purple-700' :
                      sourceInfo.source === 'widget' ? 'bg-amber-100 text-amber-700' :
                      'bg-gray-200 text-gray-600'
                    }`}>
                      {sourceInfo.source === 'post_content' ? 'Post Content' :
                       sourceInfo.source === 'reusable_block' ? 'Reusable Block' :
                       sourceInfo.source === 'widget' ? 'Widget' :
                       sourceInfo.source === 'acf_field' ? 'ACF Field' :
                       'Theme/Plugin'}
                    </span>
                    {!isFixable && <span className="text-xs text-gray-400">(not fixable via API)</span>}
                  </div>
                )}
                {isEditing && isFixable && (
                  <div className="mt-3 p-4 bg-white rounded-lg border border-gray-200 space-y-3">
                    <div>
                      <p className="text-sm font-bold text-gray-500 uppercase mb-2">Change Level To:</p>
                      <div className="flex gap-2 flex-wrap">
                        {[1, 2, 3, 4, 5, 6].filter(l => l !== h.level).map(level => (
                          <button
                            key={level}
                            onClick={() => handleChangeLevel(h, level)}
                            disabled={actionLoading}
                            className="px-4 py-2 text-sm font-bold bg-indigo-50 text-indigo-700 rounded-lg hover:bg-indigo-100 disabled:opacity-50"
                          >
                            H{level}
                          </button>
                        ))}
                      </div>
                    </div>
                    <div className="flex gap-2">
                      <button
                        onClick={() => handleConvertToBold(h)}
                        disabled={actionLoading}
                        className="px-4 py-2 text-sm font-bold bg-amber-50 text-amber-700 rounded-lg hover:bg-amber-100 disabled:opacity-50"
                      >
                        Convert to Bold
                      </button>
                      <button
                        onClick={() => setEditingIdx(null)}
                        className="px-4 py-2 text-sm text-gray-500 hover:text-gray-700"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                )}
              </div>
              {sources && isFixable && !isEditing && (
                <button
                  onClick={() => setEditingIdx(idx)}
                  className="opacity-0 group-hover:opacity-100 flex-shrink-0 text-[10px] font-bold text-indigo-600 hover:text-indigo-800 transition-all"
                >
                  Edit
                </button>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}

export function IssueCard({ issue: iss, jobId, pageUrl, isOpen, onToggleFix, onFixComplete }) {
  const { getFontClass } = useTheme()
  const toast = useToast()
  const [showActions, setShowActions] = useState(false)
  const [actionLoading, setActionLoading] = useState(null)
  const [showHelp, setShowHelp] = useState(false)
  const [aiResult, setAiResult] = useState(null)
  const [aiLoading, setAiLoading] = useState(false)
  // Per-link fix state for empty anchors: { [idx]: { text, loading, fixed, error } }
  const [anchorFixes, setAnchorFixes] = useState({})

  const canFix = FIXABLE_CODES.has(iss.issue_code) || IMAGE_FIXABLE_CODES.has(iss.issue_code) || FIXABLE_LINK_CODES.has(iss.issue_code)
  const canSuggestAI = AI_TEXT_SUGGESTION_CODES.has(iss.issue_code)
  const isBrokenLink = ['BROKEN_LINK_404', 'BROKEN_LINK_410', 'BROKEN_LINK_5XX', 'BROKEN_LINK_503', 'EXTERNAL_LINK_TIMEOUT', 'EXTERNAL_LINK_SKIPPED'].includes(iss.issue_code)
  const isEmptyAnchor = iss.issue_code === 'LINK_EMPTY_ANCHOR'
  const isImageIssue = IMAGE_FIXABLE_CODES.has(iss.issue_code)

  const helpContent = useMemo(() => getIssueHelp(iss.issue_code), [iss.issue_code])

  // W4: Reset per-issue UI state when the card is reused with a different issue_code.
  useEffect(() => {
    setShowHelp(false)
    setAiResult(null)
    setShowActions(false)
  }, [iss.issue_code])

  async function handleVerifyLink() {
    const linkUrl = iss.extra?.link_url || iss.extra?.href
    if (!linkUrl) { toast.error('No link URL found in issue data'); return }
    setActionLoading('verify')
    try {
      await addVerifiedLink(linkUrl, jobId)
      toast.success('Link marked as verified. It will be excluded from future scans.')
      onFixComplete?.()
    } catch (err) {
      toast.error('Failed to verify link: ' + err.message)
    } finally {
      setActionLoading(null)
    }
  }

  async function handleSuppressCode() {
    if (!(await toast.confirm(`Suppress all "${iss.issue_code}" issues across all scans? This is a global setting.`))) return
    setActionLoading('suppress')
    try {
      await addSuppressedCode(iss.issue_code)
      toast.success(`Issue code "${iss.issue_code}" suppressed globally.`)
      onFixComplete?.()
    } catch (err) {
      toast.error('Failed to suppress code: ' + err.message)
    } finally {
      setActionLoading(null)
    }
  }

  async function handleExemptAnchor() {
    const anchorUrl = iss.extra?.href || iss.extra?.link_url
    if (!anchorUrl) { toast.error('No anchor URL found in issue data'); return }
    setActionLoading('exempt')
    try {
      await addExemptAnchorUrl(anchorUrl, `Exempted from ${pageUrl}`)
      toast.success('Anchor URL exempted from empty anchor checks.')
      onFixComplete?.()
    } catch (err) {
      toast.error('Failed to exempt anchor: ' + err.message)
    } finally {
      setActionLoading(null)
    }
  }

  async function handleMarkFixed() {
    setActionLoading('markfixed')
    try {
      // Use markIssueFixed to actually delete from database
      await markIssueFixed(jobId, pageUrl, [iss.issue_code])
      toast.success('Issue marked as fixed and removed from report.')
      onFixComplete?.()
    } catch (err) {
      toast.error('Failed to mark as fixed: ' + err.message)
    } finally {
      setActionLoading(null)
    }
  }

  // Generate suggested anchor text from URL
  function suggestAnchorText(url) {
    try {
      const u = new URL(url)
      // Extract path, remove extension, convert to readable text
      let path = u.pathname.replace(/\/$/, '').split('/').pop() || u.hostname
      path = path.replace(/[-_]/g, ' ').replace(/\.[^.]+$/, '')
      // Capitalize first letter
      return path.charAt(0).toUpperCase() + path.slice(1)
    } catch {
      return 'Link'
    }
  }

  // Generate the full <a> tag with suggested text
  function suggestFullLink(url) {
    const text = suggestAnchorText(url)
    return `<a href="${url}">${text}</a>`
  }

  function copyToClipboard(text) {
    navigator.clipboard.writeText(text)
    toast.success('Copied to clipboard!')
  }

  async function handleAiAnalyze() {
    setAiLoading(true)
    try {
      const extras = []
      if (iss.extra?.image_url) extras.push(`image: ${iss.extra.image_url}`)
      if (iss.extra?.current_alt) extras.push(`current alt: ${iss.extra.current_alt}`)
      if (iss.extra?.link_url) extras.push(`link: ${iss.extra.link_url}`)
      if (iss.extra?.href) extras.push(`href: ${iss.extra.href}`)
      if (iss.extra?.duplicate_urls?.length)
        extras.push(`also on: ${iss.extra.duplicate_urls.slice(0, 3).join(', ')}`)
      if (iss.extra?.h2_headings?.length)
        extras.push(`current H2s: ${iss.extra.h2_headings.join(' | ')}`)
      if (iss.extra?.h1)
        extras.push(`H1 topic: ${iss.extra.h1}`)

      const result = await analyzeWithAi(jobId, pageUrl, 'issue_advisor', {
        issue_code: iss.issue_code,
        issue_description: iss.description,
        extra_context: extras.join('; ') || 'none',
      })

      try {
        const parsed = JSON.parse(result.suggestion)
        // Ensure every field we render is a plain string, never an object
        const safe = (v) => (v && typeof v === 'object' ? JSON.stringify(v) : v)
        setAiResult({
          suggested_text: safe(parsed.suggested_text) || '',
          why: safe(parsed.why) || '',
          where_to_apply: safe(parsed.where_to_apply) || '',
        })
      } catch {
        setAiResult({ suggested_text: result.suggestion || JSON.stringify(result), why: '', where_to_apply: '' })
      }
    } catch (err) {
      setAiResult({ suggested_text: 'AI analysis failed: ' + err.message })
    } finally {
      setAiLoading(false)
    }
  }

  return (
    <div className="bg-gray-50 border border-gray-100 rounded-xl p-4 hover:border-gray-200 transition-colors">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-3">
          <SeverityBadge severity={iss.severity} infoTier={iss.info_tier} scored={iss.scored !== false} />
          <span className="font-bold text-gray-800" style={getFontClass('headingSize')}>{iss.human_description || iss.issue_code}</span>
        </div>
        <div className="flex items-center gap-2">
          {canFix && (
            <button
              onClick={onToggleFix}
              className={`font-black px-4 py-1.5 rounded-full uppercase transition-all ${
                isOpen ? 'bg-gray-800 text-white' : 'bg-green-50 text-green-700 hover:bg-green-100'
              }`}
              style={getFontClass('badgeSize')}
            >
              {isOpen ? 'Close' : 'Fix'}
            </button>
          )}
          {helpContent && (
            <button
              onClick={() => setShowHelp(h => !h)}
              className={`w-6 h-6 flex items-center justify-center rounded-full text-xs font-black transition-colors ${showHelp ? 'bg-blue-100 text-blue-600' : 'bg-gray-100 text-gray-400 hover:text-gray-600'}`}
              title="What is this issue?"
              aria-label="Show help"
            >?</button>
          )}
          <button
            onClick={() => setShowActions(!showActions)}
            className="text-xl font-black px-3 py-1 rounded-full text-gray-500 hover:text-gray-800 hover:bg-gray-200"
            title="More actions"
            aria-label="More actions"
          >
            •••
          </button>
        </div>
      </div>

      <p className="text-gray-500 leading-relaxed mb-1" style={getFontClass('bodySize')}>{iss.description}</p>
      <p className="font-bold text-green-600 italic" style={getFontClass('bodySize')}>Recommendation: {iss.recommendation}</p>

      {/* D6 — which items are the problem. The payload has carried this on every
          issue since 2026-08-29; this panel rendered none of it, which is what
          "doesn't report what links are the problem" was. */}
      {!hasHandRolledBlock(iss.extra) && (
        <IssueDetails jobId={jobId} pageUrl={pageUrl} issue={iss} />
      )}

      {/* Special display for Empty Anchor issues */}
      {isEmptyAnchor && (iss.extra?.empty_anchors || iss.extra?.empty_anchor_hrefs) && (
        <div className="mt-3 p-4 bg-orange-50 border border-orange-200 rounded-lg">
          <p className="text-sm font-bold text-orange-800 mb-3">
            {iss.extra.empty_anchor_count} link{iss.extra.empty_anchor_count !== 1 ? 's' : ''} with empty text:
          </p>
          <div className="space-y-3">
            {(iss.extra.empty_anchors || iss.extra.empty_anchor_hrefs.map(h => ({ href: h }))).map((anchor, idx) => {
              const href = typeof anchor === 'string' ? anchor : anchor.href
              const ariaLabel = typeof anchor === 'object' ? anchor.aria_label : null
              const fix = anchorFixes[idx] || {}

              if (fix.fixed) {
                return (
                  <div key={href} className="p-3 bg-green-50 rounded-lg border border-green-200 flex items-center gap-2">
                    <span className="text-green-500 text-lg">✓</span>
                    <span className="font-mono text-sm text-green-700 truncate flex-1 line-through">{href}</span>
                    <span className="text-sm font-bold text-green-600">Marked Fixed</span>
                  </div>
                )
              }

              return (
                <div key={href} className="p-3 bg-white rounded-lg border border-orange-100">
                  <div className="flex items-start gap-2">
                    <span className="text-orange-500 font-bold">{idx + 1}.</span>
                    <div className="flex-1 min-w-0">
                      <a
                        href={href}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-sm font-mono text-blue-600 hover:underline break-all"
                      >
                        {href}
                      </a>
                      {ariaLabel && (
                        <div className="flex items-center gap-2 mt-1">
                          <span className="text-xs text-purple-600 font-bold">aria-label:</span>
                          <code className="px-2 py-0.5 bg-purple-50 text-purple-800 rounded text-sm">{ariaLabel}</code>
                        </div>
                      )}
                      <div className="flex items-center gap-2 mt-1">
                        <span className="text-xs text-gray-500">Suggested:</span>
                        <code className="px-2 py-0.5 bg-green-100 text-green-800 rounded text-xs break-all">
                          {suggestFullLink(href)}
                        </code>
                        <button
                          onClick={() => copyToClipboard(suggestFullLink(href))}
                          className="px-2 py-0.5 text-xs bg-gray-200 text-gray-700 rounded hover:bg-gray-300 flex-shrink-0"
                          title="Copy link HTML"
                        >
                          Copy
                        </button>
                      </div>
                    </div>
                    {fix.error && (
                      <p className="text-xs text-red-600 font-medium flex-shrink-0">{fix.error}</p>
                    )}
                    <button
                      onClick={async () => {
                        setAnchorFixes(prev => ({ ...prev, [idx]: { loading: true, error: null } }))
                        try {
                          const result = await markAnchorFixed(jobId, pageUrl, href)
                          if (result.success) {
                            setAnchorFixes(prev => ({ ...prev, [idx]: { loading: false, fixed: true } }))
                            if (result.remaining === 0) {
                              // Issue fully resolved — refresh
                              onFixComplete?.()
                            }
                          } else {
                            setAnchorFixes(prev => ({ ...prev, [idx]: { loading: false, error: result.error || 'Failed' } }))
                          }
                        } catch (err) {
                          setAnchorFixes(prev => ({ ...prev, [idx]: { loading: false, error: err.message } }))
                        }
                      }}
                      disabled={fix.loading}
                      className="px-3 py-1.5 bg-green-600 text-white text-xs font-bold rounded-lg hover:bg-green-700 disabled:opacity-50 flex-shrink-0"
                    >
                      {fix.loading ? '...' : '✓ Fixed'}
                    </button>
                  </div>
                </div>
              )
            })}
          </div>
          <div className="mt-4 pt-3 border-t border-orange-200">
            <button
              onClick={handleMarkFixed}
              disabled={actionLoading === 'markfixed'}
              className="w-full py-2 bg-green-600 text-white rounded-lg text-sm font-bold hover:bg-green-700 disabled:opacity-50"
            >
              {actionLoading === 'markfixed' ? 'Marking...' : '✓ Mark All as Fixed'}
            </button>
          </div>
        </div>
      )}

      {/* Duplicate issue display — show which pages share the same title/description */}
      {iss.extra?.duplicate_urls?.length > 0 && (
        <div className="mt-3 p-4 bg-amber-50 border border-amber-200 rounded-lg">
          <p className="text-sm font-bold text-amber-800 mb-2">
            Also used on {iss.extra.duplicate_urls.length} other page{iss.extra.duplicate_urls.length !== 1 ? 's' : ''}:
          </p>
          {iss.extra.title && (
            <p className="text-xs text-gray-600 mb-1"><span className="font-bold">Title:</span> {iss.extra.title}</p>
          )}
          {iss.extra.description && (
            <p className="text-xs text-gray-600 mb-2"><span className="font-bold">Description:</span> {iss.extra.description}</p>
          )}
          <ul className="space-y-1">
            {iss.extra.duplicate_urls.map((url, idx) => (
              <li key={url} className="flex items-center gap-2 p-2 bg-white rounded-lg border border-amber-100">
                <span className="text-amber-500 font-bold text-xs">{idx + 1}.</span>
                <a
                  href={url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-sm font-mono text-blue-600 hover:underline break-all flex-1"
                >
                  {url}
                </a>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Code breakdown display for SEMANTIC_DENSITY_LOW */}
      {iss.extra?.breakdown && (
        <div className="mt-3 p-4 bg-orange-50 border border-orange-200 rounded-lg">
          <div className="flex items-center gap-2 mb-3">
            <span className="text-sm font-bold text-orange-800">
              Text-to-HTML Ratio: {iss.extra.ratio_pct || `${(iss.extra.ratio * 100).toFixed(1)}%`}
            </span>
            <span className="text-xs text-gray-500">(target: above 10%)</span>
          </div>
          {iss.extra.diagnosis && (
            <p className="text-sm text-orange-700 mb-3 italic">{iss.extra.diagnosis}</p>
          )}
          <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
            {[
              { label: 'Total Page', value: iss.extra.breakdown.html_total_kb, color: 'gray' },
              { label: 'Visible Text', value: iss.extra.breakdown.text_kb, color: 'green' },
              { label: 'HTML Markup', value: iss.extra.breakdown.markup_kb, color: 'blue' },
              { label: 'Scripts', value: iss.extra.breakdown.script_kb, color: 'red' },
              { label: 'Styles', value: iss.extra.breakdown.style_kb, color: 'purple' },
              { label: 'SVG Graphics', value: iss.extra.breakdown.svg_kb, color: 'amber' },
            ].filter(p => p.value > 0).map(p => (
              <div key={p.label} className={`p-2 bg-white rounded-lg border border-${p.color}-200 text-center`}>
                <p className={`text-lg font-bold text-${p.color}-600`}>{p.value} KB</p>
                <p className={`text-[10px] text-${p.color}-500 uppercase font-bold`}>{p.label}</p>
              </div>
            ))}
          </div>
          {/* Visual bar */}
          {iss.extra.breakdown.html_total_kb > 0 && (
            <div className="mt-3 w-full h-4 rounded-full overflow-hidden flex" title="Page composition">
              <div className="bg-green-400 h-full" style={{ width: `${(iss.extra.breakdown.text_kb / iss.extra.breakdown.html_total_kb) * 100}%` }} title={`Text: ${iss.extra.breakdown.text_kb} KB`} />
              <div className="bg-blue-400 h-full" style={{ width: `${(iss.extra.breakdown.markup_kb / iss.extra.breakdown.html_total_kb) * 100}%` }} title={`Markup: ${iss.extra.breakdown.markup_kb} KB`} />
              <div className="bg-red-400 h-full" style={{ width: `${(iss.extra.breakdown.script_kb / iss.extra.breakdown.html_total_kb) * 100}%` }} title={`Scripts: ${iss.extra.breakdown.script_kb} KB`} />
              <div className="bg-purple-400 h-full" style={{ width: `${(iss.extra.breakdown.style_kb / iss.extra.breakdown.html_total_kb) * 100}%` }} title={`Styles: ${iss.extra.breakdown.style_kb} KB`} />
              <div className="bg-amber-400 h-full" style={{ width: `${(iss.extra.breakdown.svg_kb / iss.extra.breakdown.html_total_kb) * 100}%` }} title={`SVG: ${iss.extra.breakdown.svg_kb} KB`} />
            </div>
          )}
        </div>
      )}

      {/* Schema-vs-visible-text mismatch (SCHEMA_VISIBLE_MISMATCH) —
          show each mismatched field and the exact schema value not on the page. */}
      {Array.isArray(iss.extra?.mismatched_fields) && iss.extra.mismatched_fields.length > 0 && (
        <div className="mt-3 p-4 bg-amber-50 border border-amber-200 rounded-lg">
          <p className="text-sm font-bold text-amber-800 mb-2">
            {iss.extra.mismatched_fields.length} schema value{iss.extra.mismatched_fields.length !== 1 ? 's' : ''} not found in the page's visible text:
          </p>
          <ul className="space-y-1">
            {iss.extra.mismatched_fields.map((item, idx) => {
              // Defensive: legacy runs may have stored plain strings.
              if (typeof item === 'string') {
                return (
                  <li key={`${item}-${idx}`} className="p-2 bg-white rounded-lg border border-amber-100 text-sm text-gray-700">
                    <span className="font-mono font-bold text-amber-900">{item}</span> — not on the page
                  </li>
                )
              }
              return (
                <li key={`${item.field}-${idx}`} className="p-2 bg-white rounded-lg border border-amber-100 text-sm text-gray-700">
                  <span className="font-mono font-bold text-amber-900">{item.field}</span>
                  {' — schema says '}
                  <span className="italic text-gray-800">"{item.value}"</span>
                  {' — not on the page'}
                </li>
              )
            })}
          </ul>
        </div>
      )}

      {/* E2 — every page that links to a broken target, not just the first.
          Without the full list the operator cannot see that one reusable block
          is responsible, so nine findings read as nine unrelated chores.
          Spec: docs/pending/2026-08-29_E2-broken-link-source-attribution.md */}
      {Array.isArray(iss.extra?.occurrence_urls) && iss.extra.occurrence_urls.length > 0 && (
        <div className="mt-3 p-4 bg-blue-50 border border-blue-200 rounded-lg">
          <p className="text-sm font-bold text-blue-900 mb-2">
            Linked from {iss.extra.occurrence_urls_total ?? iss.extra.occurrence_urls.length} page
            {(iss.extra.occurrence_urls_total ?? iss.extra.occurrence_urls.length) !== 1 ? 's' : ''}
            {iss.extra.occurrence_urls_total > iss.extra.occurrence_urls.length && (
              <span className="font-normal text-blue-700">
                {' '}(showing {iss.extra.occurrence_urls.length} of {iss.extra.occurrence_urls_total} — the full list is in the spreadsheet export)
              </span>
            )}
          </p>
          <ul className="space-y-1 max-h-64 overflow-y-auto">
            {iss.extra.occurrence_urls.map((url, idx) => (
              <li key={`${url}-${idx}`} className="p-2 bg-white rounded-lg border border-blue-100 text-sm text-gray-700 font-mono break-all">
                {url}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Extra data display (for non-empty-anchor, non-duplicate, non-breakdown issues) */}
      {!isEmptyAnchor && !iss.extra?.duplicate_urls && !iss.extra?.breakdown && iss.extra && (iss.extra.link_url || iss.extra.href || iss.extra.image_url || iss.extra.size_kb || iss.extra.status_code) && (
        <div className="mt-2 p-3 bg-gray-100 rounded-lg">
          {iss.extra.link_url && <p className="text-sm text-gray-600 font-mono truncate">Link: {iss.extra.link_url}</p>}
          {iss.extra.href && <p className="text-sm text-gray-600 font-mono truncate">Href: {iss.extra.href}</p>}
          {iss.extra.image_url && <p className="text-sm text-gray-600 font-mono truncate">Image: {iss.extra.image_url}</p>}
          {iss.extra.size_kb && <p className="text-sm text-gray-600">Size: {iss.extra.size_kb} KB</p>}
          {iss.extra.status_code && <p className="text-sm text-gray-600">Status: {iss.extra.status_code}</p>}
        </div>
      )}

      {/* Actions dropdown */}
      {showActions && (
        <div className="mt-3 p-4 bg-white border border-gray-200 rounded-lg space-y-2 animate-slide-in">
          <p className="text-xs font-black text-gray-400 uppercase mb-2">Actions</p>
          <div className="flex flex-wrap gap-2">
            {isBrokenLink && (
              <button
                onClick={handleVerifyLink}
                disabled={actionLoading === 'verify'}
                className="text-sm font-bold px-4 py-2 bg-blue-50 text-blue-700 rounded-lg hover:bg-blue-100 disabled:opacity-50"
              >
                {actionLoading === 'verify' ? 'Verifying...' : '✓ Mark Link Verified'}
              </button>
            )}
            {isEmptyAnchor && (
              <button
                onClick={handleExemptAnchor}
                disabled={actionLoading === 'exempt'}
                className="text-sm font-bold px-4 py-2 bg-purple-50 text-purple-700 rounded-lg hover:bg-purple-100 disabled:opacity-50"
              >
                {actionLoading === 'exempt' ? 'Exempting...' : 'Exempt This Anchor'}
              </button>
            )}
            <button
              onClick={handleSuppressCode}
              disabled={actionLoading === 'suppress'}
              className="text-sm font-bold px-4 py-2 bg-amber-50 text-amber-700 rounded-lg hover:bg-amber-100 disabled:opacity-50"
            >
              {actionLoading === 'suppress' ? 'Suppressing...' : 'Suppress Issue Type'}
            </button>
            <button
              onClick={handleMarkFixed}
              disabled={actionLoading === 'markfixed'}
              className="text-sm font-bold px-4 py-2 bg-green-50 text-green-700 rounded-lg hover:bg-green-100 disabled:opacity-50"
            >
              {actionLoading === 'markfixed' ? 'Marking...' : 'Mark as Fixed'}
            </button>
            <button
              onClick={() => setShowHelp(!showHelp)}
              className="text-sm font-bold px-4 py-2 bg-gray-50 text-gray-600 rounded-lg hover:bg-gray-100"
            >
              {showHelp ? 'Hide Help' : 'Show Help'}
            </button>
            {canSuggestAI && (
              <button
                onClick={handleAiAnalyze}
                disabled={aiLoading}
                className="text-sm font-bold px-4 py-2 bg-indigo-50 text-indigo-700 rounded-lg hover:bg-indigo-100 disabled:opacity-50"
              >
                {aiLoading ? 'Analyzing...' : '✨ AI Suggestion'}
              </button>
            )}
          </div>
        </div>
      )}

      {/* Help content */}
      {showHelp && helpContent && (
        <div className="mt-3 p-3 bg-blue-50 border border-blue-100 rounded-lg animate-slide-in">
          <IssueHelpPanel issueCode={iss.issue_code} />
        </div>
      )}

      {/* AI result */}
      {aiResult && (
        <div className="mt-3 p-4 bg-indigo-50 border border-indigo-100 rounded-lg animate-slide-in space-y-3">
          <div className="flex items-center justify-between">
            <p className="text-xs font-black text-indigo-600 uppercase">AI Suggestion</p>
            <button onClick={() => setAiResult(null)} className="text-sm text-indigo-400 hover:text-indigo-600">Dismiss</button>
          </div>
          {aiResult.suggested_text && (
            <div className="bg-white rounded-lg p-3 border border-indigo-100">
              <p className="text-xs font-bold text-gray-500 mb-1">Suggested text</p>
              <p className="text-sm text-gray-900 font-medium">{aiResult.suggested_text}</p>
              <button
                onClick={() => { navigator.clipboard.writeText(aiResult.suggested_text); toast.success('Copied!') }}
                className="mt-2 px-3 py-1 text-xs font-bold bg-indigo-100 text-indigo-700 rounded hover:bg-indigo-200"
              >
                Copy
              </button>
            </div>
          )}
          {aiResult.why && (
            <div>
              <p className="text-xs font-bold text-gray-500 mb-0.5">Why it helps</p>
              <p className="text-sm text-indigo-800">{aiResult.why}</p>
            </div>
          )}
          {aiResult.where_to_apply && (
            <div>
              <p className="text-xs font-bold text-gray-500 mb-0.5">Where to apply</p>
              <p className="text-sm text-indigo-800">{aiResult.where_to_apply}</p>
            </div>
          )}
        </div>
      )}

      {/* Fix panel */}
      {isOpen && (
        <div className="mt-4 pt-4 border-t border-gray-200 animate-slide-in">
          {isImageIssue ? (
            <ImageFixPanel
              jobId={jobId}
              pageUrl={pageUrl}
              imageUrl={iss.extra?.image_url || (iss.extra?.img_missing_alt_srcs?.[0]) || pageUrl}
              issueCode={iss.issue_code}
              allImageUrls={iss.extra?.img_missing_alt_srcs}
              onClose={onFixComplete}
            />
          ) : FIXABLE_LINK_CODES.has(iss.issue_code) ? (
            <FixBrokenLinkPanel
              jobId={jobId}
              brokenUrl={iss.extra?.link_url || iss.extra?.href || pageUrl}
              onClose={onFixComplete}
            />
          ) : (
            <FixInlinePanel jobId={jobId} pageUrl={pageUrl} issueCode={iss.issue_code} issueExtra={iss.extra} onClose={onFixComplete} />
          )}
        </div>
      )}
    </div>
  )
}

function ImageFixPanel({ jobId, pageUrl, imageUrl: initialImageUrl, issueCode, allImageUrls, onClose }) {
  const toast = useToast()
  const [selectedUrl, setSelectedUrl] = useState(initialImageUrl)
  const [imageInfo, setImageInfo] = useState(null)
  const [loading, setLoading] = useState(true)
  const [altText, setAltText] = useState('')
  const [title, setTitle] = useState('')
  const [caption, setCaption] = useState('')
  const [targetWidth, setTargetWidth] = useState(1200)
  const [saving, setSaving] = useState(false)
  const [optimizing, setOptimizing] = useState(false)
  const [error, setError] = useState(null)
  const [markingFixed, setMarkingFixed] = useState(false)
  const [markedFixed, setMarkedFixed] = useState(false)

  const imageUrl = selectedUrl
  const isOversized = issueCode === 'IMG_OVERSIZED'
  const isAltMissing = issueCode === 'IMG_ALT_MISSING'
  const hasMultipleImages = allImageUrls && allImageUrls.length > 1

  async function handleMarkFixed() {
    setMarkingFixed(true)
    try {
      await markIssueFixed(jobId, imageUrl, [issueCode])
      setMarkedFixed(true)
      // Auto-close after a short delay
      setTimeout(() => onClose?.(), 1500)
    } catch (err) {
      toast.error('Failed to mark as fixed: ' + err.message)
    } finally {
      setMarkingFixed(false)
    }
  }

  useEffect(() => {
    setLoading(true)
    setError(null)
    setImageInfo(null)
    async function loadInfo() {
      try {
        const info = await getImageInfo(selectedUrl)
        if (info.success === false) {
          setError(info.error || 'Image not found in WordPress Media Library')
          setImageInfo(null)
        } else {
          setImageInfo(info)
          setAltText(info.alt_text || '')
          setTitle(info.title || '')
          setCaption(info.caption || '')
        }
      } catch (err) {
        setError('Failed to load image info: ' + err.message)
      } finally {
        setLoading(false)
      }
    }
    loadInfo()
  }, [selectedUrl])

  async function handleSaveMeta() {
    setSaving(true)
    setError(null)
    try {
      await updateImageMeta(imageUrl, { altText, title, caption, jobId })
      // Mark the image issue as fixed in the database so it drops from the list
      if (pageUrl && issueCode) {
        try {
          await markIssueFixed(jobId, pageUrl, [issueCode])
        } catch (_) {
          // Non-critical — the WP update succeeded
        }
      }
      toast.success('Image metadata updated successfully!')
      onClose?.()
    } catch (err) {
      setError('Failed to update: ' + err.message)
    } finally {
      setSaving(false)
    }
  }

  async function handleOptimize() {
    setOptimizing(true)
    setError(null)
    try {
      const result = await optimizeImage(jobId, imageUrl, targetWidth)
      if (result.success) {
        toast.success('Image optimized and replaced successfully!')
        onClose?.()
      } else {
        setError(result.error || 'Optimization failed')
      }
    } catch (err) {
      setError('Failed to optimize: ' + err.message)
    } finally {
      setOptimizing(false)
    }
  }

  if (loading) {
    return (
      <div className="bg-blue-50 border border-blue-100 rounded-2xl p-5 text-center">
        <Spinner />
        <p className="text-xs text-blue-600 mt-2">Loading image info...</p>
      </div>
    )
  }

  return (
    <div className="bg-blue-50 border border-blue-100 rounded-2xl p-5 space-y-4">
      <p className="text-base font-black text-blue-800 uppercase tracking-widest">Image Intelligence Engine</p>

      {/* Image selector for multi-image issues (e.g. IMG_ALT_MISSING with multiple images) */}
      {hasMultipleImages && (
        <div className="p-3 bg-white rounded-lg border border-blue-200">
          <p className="text-xs font-bold text-blue-700 uppercase mb-2">{allImageUrls.length} images — select one to fix:</p>
          <div className="space-y-1 max-h-40 overflow-y-auto">
            {allImageUrls.map((url, idx) => (
              <button
                key={url}
                onClick={() => setSelectedUrl(url)}
                className={`w-full text-left flex items-center gap-2 px-2 py-1.5 rounded text-xs transition-colors ${
                  url === selectedUrl
                    ? 'bg-blue-100 border border-blue-300 text-blue-800 font-bold'
                    : 'bg-gray-50 border border-gray-200 text-gray-600 hover:bg-gray-100'
                }`}
              >
                <img src={url} alt="" className="w-6 h-6 object-cover rounded flex-shrink-0" />
                <span className="font-mono truncate">{url.split('/').pop()}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {error && (
        <div className="p-3 bg-yellow-100 border border-yellow-300 rounded-lg text-sm text-yellow-800">
          <p className="font-bold mb-1">⚠️ {error}</p>
          <p className="text-xs">This may be an external image or the URL doesn't match WordPress Media Library. You can still view the image below.</p>
        </div>
      )}

      {/* Image preview - always show */}
      <div className="flex gap-4">
        <img src={imageUrl} alt="" className="w-24 h-24 object-cover rounded-lg border border-blue-200" />
        {imageInfo ? (
          <div className="text-sm text-gray-600 space-y-1">
            <p><strong>Filename:</strong> {imageInfo.filename || 'Unknown'}</p>
            {imageInfo.width && imageInfo.height && (
              <p><strong>Dimensions:</strong> {imageInfo.width} × {imageInfo.height}</p>
            )}
            {imageInfo.file_size_kb && (
              <p><strong>Size:</strong> {imageInfo.file_size_kb} KB</p>
            )}
            {imageInfo.mime_type && (
              <p><strong>Type:</strong> {imageInfo.mime_type}</p>
            )}
            {imageInfo.edit_url && (
              <a href={imageInfo.edit_url} target="_blank" rel="noopener noreferrer" className="text-blue-600 hover:underline">
                Edit in WordPress →
              </a>
            )}
          </div>
        ) : (
          <div className="text-sm text-gray-500">
            <p className="font-mono text-xs break-all">{imageUrl}</p>
            <p className="mt-2 italic">WordPress metadata unavailable</p>
          </div>
        )}
      </div>

      {/* Alt text / metadata editing - only when image found in WP */}
      {imageInfo ? (
        <div className="space-y-3">
          <p className="text-sm font-bold text-blue-700">Image Metadata</p>
          <div>
            <label className="block text-sm font-bold text-blue-600 uppercase mb-1">Alt Text</label>
            <input
              type="text"
              value={altText}
              onChange={e => setAltText(e.target.value)}
              placeholder="Describe this image for screen readers..."
              className="w-full border border-blue-200 rounded-lg text-base p-3 bg-white focus:ring-2 focus:ring-blue-100 outline-none"
            />
          </div>
          <div>
            <label className="block text-sm font-bold text-blue-600 uppercase mb-1">Title</label>
            <input
              type="text"
              value={title}
              onChange={e => setTitle(e.target.value)}
              placeholder="Image title..."
              className="w-full border border-blue-200 rounded-lg text-base p-3 bg-white focus:ring-2 focus:ring-blue-100 outline-none"
            />
          </div>
          <div>
            <label className="block text-sm font-bold text-blue-600 uppercase mb-1">Caption</label>
            <input
              type="text"
              value={caption}
              onChange={e => setCaption(e.target.value)}
              placeholder="Caption (optional)..."
              className="w-full border border-blue-200 rounded-lg text-base p-3 bg-white focus:ring-2 focus:ring-blue-100 outline-none"
            />
          </div>
          <button
            onClick={handleSaveMeta}
            disabled={saving}
            className="w-full py-3 bg-blue-600 text-white rounded-lg text-base font-bold hover:bg-blue-700 disabled:opacity-50"
          >
            {saving ? 'Saving...' : 'Save Metadata'}
          </button>
        </div>
      ) : (
        <div className="p-4 bg-gray-100 rounded-lg text-sm text-gray-600">
          <p className="font-bold mb-1">Cannot edit metadata</p>
          <p>This image is not in the WordPress Media Library. To fix alt text:</p>
          <ul className="list-disc list-inside mt-2 text-xs">
            <li>If it's an external image, download and re-upload to WordPress</li>
            <li>If it's a plugin-generated image, edit in the plugin settings</li>
            <li>Check if the URL is correct in the page editor</li>
          </ul>
        </div>
      )}

      {/* Mark as Fixed button - for decorative images, icons, etc. */}
      {markedFixed ? (
        <div className="p-4 bg-green-100 border border-green-300 rounded-lg text-center">
          <p className="text-green-700 font-bold">✓ Marked as Fixed</p>
          <p className="text-sm text-green-600">This issue has been removed from the report.</p>
        </div>
      ) : (
        <div className="pt-4 border-t border-blue-200">
          <p className="text-sm text-gray-600 mb-2">
            If this image doesn't need alt text (decorative, icon, etc.), you can dismiss this issue:
          </p>
          <button
            onClick={handleMarkFixed}
            disabled={markingFixed}
            className="w-full py-3 bg-gray-500 text-white rounded-lg text-base font-bold hover:bg-gray-600 disabled:opacity-50"
          >
            {markingFixed ? 'Marking...' : '✓ Mark as Fixed / Dismiss'}
          </button>
        </div>
      )}

      {/* Optimization (for OVERSIZED) */}
      {isOversized && (
        <div className="pt-4 border-t border-blue-200 space-y-3">
          <p className="text-sm font-bold text-blue-700">Optimize & Compress</p>
          <div className="flex items-end gap-3">
            <div className="flex-1">
              <label className="block text-sm font-bold text-blue-500 uppercase mb-1">Max Width</label>
              <select
                value={targetWidth}
                onChange={e => setTargetWidth(Number(e.target.value))}
                className="w-full border border-blue-200 rounded-lg text-base p-3 bg-white focus:ring-2 focus:ring-blue-100 outline-none"
              >
                <option value={800}>800px</option>
                <option value={1200}>1200px (Recommended)</option>
                <option value={1600}>1600px</option>
                <option value={2000}>2000px</option>
              </select>
            </div>
            <button
              onClick={handleOptimize}
              disabled={optimizing}
              className="px-6 py-3 bg-green-600 text-white rounded-lg text-base font-bold hover:bg-green-700 disabled:opacity-50"
            >
              {optimizing ? 'Optimizing...' : 'Optimize Image'}
            </button>
          </div>
          <p className="text-sm text-blue-500">
            This will resize, convert to WebP, upload to WordPress, and update all references.
          </p>
        </div>
      )}
    </div>
  )
}

// Phase 3 (2026-09-02): the export options persist per browser so the
// operator's preferred report shape survives a reload. A corrupt or absent
// value falls back to the defaults.
export const PDF_OPTS_KEY = 'talkingtoad_pdf_opts'
const PDF_OPTS_DEFAULT = { includeHelp: true, includePages: true, summaryOnly: false }

export function loadPdfOpts() {
  try {
    const raw = localStorage.getItem(PDF_OPTS_KEY)
    const parsed = raw ? JSON.parse(raw) : null
    if (!parsed || typeof parsed !== 'object') return { ...PDF_OPTS_DEFAULT }
    return { ...PDF_OPTS_DEFAULT, ...Object.fromEntries(Object.entries(parsed).filter(([k, v]) => k in PDF_OPTS_DEFAULT && typeof v === 'boolean')) }
  } catch { return { ...PDF_OPTS_DEFAULT } }
}

export function ExportReportModal({ onClose, onDownload }) {
  const [opts, setOptsState] = useState(loadPdfOpts)
  const setOpts = (next) => {
    setOptsState(next)
    try { localStorage.setItem(PDF_OPTS_KEY, JSON.stringify(next)) } catch { /* storage unavailable */ }
  }
  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4" onClick={onClose}>
      <div role="dialog" aria-modal="true" aria-label="PDF report options" className="bg-white rounded-3xl shadow-2xl max-w-sm w-full p-8" onClick={e => e.stopPropagation()}>
        <h3 className="text-xl font-black text-gray-800 mb-6">PDF Report Options</h3>
        <div className="space-y-5 mb-8">
          <OptionToggle label="Summary Only" desc="Skip per-page URL listings" checked={opts.summaryOnly} onChange={v => setOpts({...opts, summaryOnly: v})} />
          <OptionToggle label="Help Text" desc="Include explanation for each issue type" checked={opts.includeHelp} onChange={v => setOpts({...opts, includeHelp: v})} />
          {!opts.summaryOnly && (
            <OptionToggle label="Affected Pages" desc="List URLs for each issue" checked={opts.includePages} onChange={v => setOpts({...opts, includePages: v})} />
          )}
        </div>
        <div className="flex gap-3">
          <button onClick={onClose} className="flex-1 py-3 text-sm font-bold text-gray-400 hover:text-gray-600 transition-colors">Cancel</button>
          <button onClick={() => { onDownload(opts); onClose() }} className="flex-1 py-3 bg-green-600 text-white rounded-2xl text-sm font-bold shadow-lg shadow-green-100 active:scale-95 transition-all hover:bg-green-700">Generate PDF</button>
        </div>
      </div>
    </div>
  )
}

function OptionToggle({ label, desc, checked, onChange }) {
  return (
    <label className="flex items-start gap-3 cursor-pointer group">
      <input type="checkbox" className="mt-1 accent-green-600 w-4 h-4" checked={checked} onChange={e => onChange(e.target.checked)} />
      <div>
        <span className="block text-sm font-bold text-gray-700 group-hover:text-green-600 transition-colors">{label}</span>
        <span className="block text-[10px] text-gray-400 font-medium">{desc}</span>
      </div>
    </label>
  )
}

function AIRecommendationsPanel({ recommendations, onClose }) {
  const [showHelp, setShowHelp] = useState(false)
  const help = sectionHelp.ai_recommendations

  // Check if recommendations has the raw_response field (fallback case)
  if (recommendations.raw_response) {
    return (
      <div className="bg-purple-50 border border-purple-200 rounded-2xl p-6">
        <div className="flex items-start justify-between mb-4">
          <h3 className="text-lg font-black text-purple-800">AI Recommendations</h3>
          <button
            onClick={onClose}
            className="w-6 h-6 flex items-center justify-center rounded-full bg-purple-100 text-purple-600 hover:bg-purple-200 transition-all text-xl font-black"
            aria-label="Close recommendations"
          >
            ×
          </button>
        </div>
        <div className="prose prose-sm max-w-none">
          <pre className="whitespace-pre-wrap text-sm text-gray-700 bg-white p-4 rounded-lg">
            {recommendations.raw_response}
          </pre>
        </div>
      </div>
    )
  }

  return (
    <div className="bg-purple-50 border border-purple-200 rounded-2xl p-6">
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-2">
          <h3 className="text-lg font-black text-purple-800">AI Recommendations</h3>
          <button
            onClick={() => setShowHelp(h => !h)}
            className={`w-6 h-6 flex items-center justify-center rounded-full text-xs font-black transition-colors ${showHelp ? 'bg-blue-100 text-blue-600' : 'bg-purple-100 text-purple-400 hover:text-purple-600'}`}
            title="What is this?"
            aria-label="Show help"
          >?</button>
        </div>
        <button
          onClick={onClose}
          className="w-6 h-6 flex items-center justify-center rounded-full bg-purple-100 text-purple-600 hover:bg-purple-200 transition-all text-xl font-black"
        >
          ×
        </button>
      </div>

      {showHelp && help && (
        <div className="px-1 pb-4 pt-2 bg-blue-50 border border-blue-100 rounded-xl mb-4 space-y-2">
          <p className="text-sm text-gray-700"><span className="font-black text-blue-700">What this is: </span>{help.what}</p>
          <p className="text-sm text-gray-700"><span className="font-black text-blue-700">Why it matters: </span>{help.why}</p>
          <p className="text-sm text-gray-700"><span className="font-black text-blue-700">How to act on it: </span>{help.how}</p>
        </div>
      )}

      <div className="space-y-6">
        {/* Title Recommendation */}
        {recommendations.title && (
          <RecommendationItem
            label="Title Tag"
            current={recommendations.title.current}
            suggested={recommendations.title.suggested}
            why={recommendations.title.why}
          />
        )}

        {/* Meta Description Recommendation */}
        {recommendations.meta_description && (
          <RecommendationItem
            label="Meta Description"
            current={recommendations.meta_description.current}
            suggested={recommendations.meta_description.suggested}
            why={recommendations.meta_description.why}
          />
        )}

        {/* H1 Recommendation */}
        {recommendations.h1 && (
          <RecommendationItem
            label="H1 Heading"
            current={recommendations.h1.current}
            suggested={recommendations.h1.suggested}
            why={recommendations.h1.why}
          />
        )}

        {/* H2 Recommendation */}
        {recommendations.h2 && (
          <div className="bg-white rounded-lg p-4">
            <p className="text-sm font-black text-gray-700 mb-2">H2 Headings</p>
            <div className="space-y-2">
              <div>
                <p className="text-xs font-bold text-gray-500 mb-1">Current:</p>
                <ul className="list-disc list-inside text-sm text-gray-700">
                  {(Array.isArray(recommendations.h2.current) ? recommendations.h2.current : [recommendations.h2.current]).map((h2) => (
                    <li key={h2}>{h2}</li>
                  ))}
                </ul>
              </div>
              <div>
                <p className="text-xs font-bold text-gray-500 mb-1">Suggested:</p>
                <ul className="list-disc list-inside text-sm text-gray-800 font-medium">
                  {(Array.isArray(recommendations.h2.suggested) ? recommendations.h2.suggested : [recommendations.h2.suggested]).map((h2) => (
                    <li key={h2}>{h2}</li>
                  ))}
                </ul>
              </div>
              {recommendations.h2.why && (
                <div>
                  <p className="text-xs font-bold text-gray-500 mb-1">Why:</p>
                  <p className="text-sm text-purple-700">{recommendations.h2.why}</p>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

function RecommendationItem({ label, current, suggested, why }) {
  return (
    <div className="bg-white rounded-lg p-4">
      <p className="text-sm font-black text-gray-700 mb-2">{label}</p>
      <div className="space-y-2">
        <div>
          <p className="text-xs font-bold text-gray-500 mb-1">Current:</p>
          <p className="text-sm text-gray-700">{current}</p>
        </div>
        <div>
          <p className="text-xs font-bold text-gray-500 mb-1">Suggested:</p>
          <p className="text-sm text-gray-800 font-medium">{suggested}</p>
        </div>
        {why && (
          <div>
            <p className="text-xs font-bold text-gray-500 mb-1">Why:</p>
            <p className="text-sm text-purple-700">{why}</p>
          </div>
        )}
      </div>
    </div>
  )
}

function SiteRecommendationsPanel({ recommendations, onClose }) {
  // Check if it's an array of recommendations
  const isArray = Array.isArray(recommendations)
  const recs = isArray ? recommendations : []

  return (
    <div className="bg-purple-50 border border-purple-200 rounded-2xl p-6">
      <div className="flex items-start justify-between mb-4">
        <h3 className="text-lg font-black text-purple-800">Site-Wide AI Recommendations</h3>
        <button
          onClick={onClose}
          className="w-6 h-6 flex items-center justify-center rounded-full bg-purple-100 text-purple-600 hover:bg-purple-200 transition-all text-xl font-black"
        >
          ×
        </button>
      </div>

      {!isArray ? (
        <div className="prose prose-sm max-w-none">
          <pre className="whitespace-pre-wrap text-sm text-gray-700 bg-white p-4 rounded-lg">
            {JSON.stringify(recommendations, null, 2)}
          </pre>
        </div>
      ) : (
        <div className="space-y-4">
          {recs.map((rec, idx) => {
            const priorityColor = rec.priority === 'high' ? 'red' : rec.priority === 'medium' ? 'amber' : 'blue'
            return (
              <div key={`${rec.category}-${rec.priority}-${idx}`} className="bg-white rounded-lg p-4">
                <div className="flex items-start gap-3">
                  <span className={`flex-shrink-0 text-[10px] px-2 py-1 bg-${priorityColor}-100 text-${priorityColor}-700 rounded-full font-bold uppercase`}>
                    {rec.priority || 'Medium'}
                  </span>
                  <div className="flex-1">
                    <p className="text-sm font-black text-gray-700 mb-1">{rec.category || 'General'}</p>
                    <p className="text-sm text-gray-800">{rec.recommendation}</p>
                    {rec.impact && (
                      <p className="text-xs text-purple-700 mt-2">
                        <strong>Impact:</strong> {rec.impact}
                      </p>
                    )}
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}

function TabButton({ label, active, onClick }) {
  return (
    <button
      onClick={onClick}
      className={`px-3 pb-3 text-sm font-bold border-b-2 transition-colors whitespace-nowrap ${
        active ? 'border-green-600 text-green-600' : 'border-transparent text-gray-400 hover:text-gray-700'
      }`}
    >
      {label}
    </button>
  )
}

function Spinner() { return <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-green-600 mx-auto" /> }


// ---------------------------------------------------------------------------
// Orphaned Content Components
// ---------------------------------------------------------------------------

// Exported for test: the tile must not print a bare 0 for a check that was
// suppressed — the second surface needs its own assertion (P25).
export function OrphanedSummaryCards({ jobId, onOrphanImagesClick, onOrphanPagesClick }) {
  const { getFontClass } = useTheme()
  const [orphanPages, setOrphanPages] = useState(null)

  useEffect(() => {
    getOrphanedPages(jobId)
      .then(setOrphanPages)
      // A swallowed error left the tile showing '...' forever, indistinguishable
      // from a slow request. Record the failure so it renders as unknown.
      .catch(() => setOrphanPages({ count: 0, pages: [], detection: { status: 'skipped_error' } }))
  }, [jobId])

  return (
    <section>
      <h2 className="font-black text-gray-400 uppercase tracking-widest mb-4" style={getFontClass('headingSize')}>Orphaned Content</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <button
          onClick={onOrphanImagesClick}
          className="bg-white border border-gray-200 rounded-2xl p-5 hover:border-purple-400 hover:shadow-md transition-all text-left group"
        >
          <p className="text-3xl font-black text-purple-600 group-hover:text-purple-700">?</p>
          <p className="font-black text-gray-800 uppercase tracking-wider mt-1 group-hover:text-purple-600" style={getFontClass('headingSize')}>
            Orphaned Images
          </p>
          <p className="text-xs text-gray-400 mt-1">Images in WP Media Library not used on any page. Click to scan.</p>
        </button>
        <button
          onClick={onOrphanPagesClick}
          className="bg-white border border-gray-200 rounded-2xl p-5 hover:border-amber-400 hover:shadow-md transition-all text-left group"
        >
          {/* O2: a suppressed check returns zero — showing "0" would report
              "no orphans" for a scan that never looked (P31). */}
          <p className="text-3xl font-black text-amber-600 group-hover:text-amber-700">
            {orphanPages?.detection && orphanPages.detection.status !== 'complete'
              ? '—'
              : (orphanPages?.count ?? '...')}
          </p>
          <p className="font-black text-gray-800 uppercase tracking-wider mt-1 group-hover:text-amber-600" style={getFontClass('headingSize')}>
            Orphaned Pages
          </p>
          <p className="text-xs text-gray-400 mt-1">
            {orphanPages?.detection && orphanPages.detection.status !== 'complete'
              ? 'Not checked — this scan did not cover the whole site. Click for details.'
              : 'Pages with no internal links pointing to them.'}
          </p>
        </button>
      </div>
    </section>
  )
}
