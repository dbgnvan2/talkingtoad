/**
 * API client — all calls to the TalkingToad backend.
 * Uses relative /api/* paths; Vite proxies to localhost:8000 in dev,
 * and Vercel routes them to the Python serverless functions in prod.
 */

const TOKEN = import.meta.env.VITE_AUTH_TOKEN || ''

export function authHeaders(extra = {}) {
  const h = { 'Content-Type': 'application/json', ...extra }
  if (TOKEN) h['Authorization'] = `Bearer ${TOKEN}`
  return h
}

async function checkResponse(res) {
  if (!res.ok) {
    let msg = `HTTP ${res.status}`
    try {
      const data = await res.json()
      msg = data.error?.message || msg
    } catch (_e) { /* ignore parse errors on error responses */ }
    throw new Error(msg)
  }
  return res.json()
}

export async function startCrawl(targetUrl, settings = {}, gscPriority = null) {
  const body = { target_url: targetUrl }
  if (Object.keys(settings).length) body.settings = settings
  // Optional GSC priority upload (parsed priority_pages.json) — the browser reads
  // the file and embeds the JSON here so the hosted server never touches the disk.
  if (gscPriority) body.gsc_priority = gscPriority
  const res = await fetch('/api/crawl/start', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify(body),
  })
  return checkResponse(res)
}

// Partial-scan setup: discover the content types a site exposes (Pages, Posts,
// Custom Post Types) and its post categories. Read-only; no credentials needed.
// Returns { is_wordpress, discovery_tier, types[], categories[],
// category_scope_supported, notes }.
export async function discoverScope(targetUrl) {
  const res = await fetch('/api/crawl/discover-scope', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ target_url: targetUrl }),
  })
  return checkResponse(res)
}

export async function getStatus(jobId) {
  const res = await fetch(`/api/crawl/${jobId}/status`, {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// Page Priority Work Queue — pages ranked by the Authority Matrix (M6.3).
export async function getPagePriority(jobId) {
  const res = await fetch(`/api/crawl/${jobId}/page-priority`, {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// ── Fix Focus checklist (2026-08-13) ─────────────────────────────────────
export async function getFixFocus(jobId, focus = 'all') {
  const params = new URLSearchParams({ focus })
  const res = await fetch(`/api/crawl/${jobId}/fix-focus?${params}`, {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function regenerateFixFocus(jobId) {
  const res = await fetch(`/api/crawl/${jobId}/fix-focus/regenerate`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function toggleFixFocusItem(jobId, pageUrl, issueCode, checked) {
  const res = await fetch(`/api/crawl/${jobId}/fix-focus/check`, {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ page_url: pageUrl, issue_code: issueCode, checked }),
  })
  return checkResponse(res)
}

export async function verifyFixFocusPage(jobId, url) {
  const params = new URLSearchParams({ url })
  const res = await fetch(`/api/crawl/${jobId}/fix-focus/verify-page?${params}`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function cancelCrawl(jobId) {
  const res = await fetch(`/api/crawl/${jobId}/cancel`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function getResults(jobId, { page = 1, limit = 50, severity, infoDetail } = {}) {
  const params = new URLSearchParams({ page, limit })
  if (severity) params.set('severity', severity)
  if (infoDetail) params.set('info_detail', infoDetail)
  const res = await fetch(`/api/crawl/${jobId}/results?${params}`, {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// Phase 8 item 5.1 — the page size for a panel that needs the WHOLE list.
//
// CategoryPanel, AIReadinessPanel and SeverityPanel do not paginate: each
// groups every issue in its slice by code and renders a per-code count and the
// affected-page list from what it was given. Asking for 50 of 400 therefore
// did not show the first page of a list — it computed group counts over a
// sample and presented them as the category's totals, beside a Summary tile
// reading the true 400. Issues 51+ were unreachable, there being no pager.
//
// Set to the endpoint bound rather than a smaller guess, and the bound stays:
// an unbounded limit is how a response size becomes a denial of service. The
// panels disclose a truncated response, so if a site ever exceeds this the
// cliff is visible rather than silent (P2/P9).
// Spec: §4.31 of docs/functional-specification.md
export const WHOLE_LIST_LIMIT = 5000

export async function getResultsByCategory(jobId, category, { page = 1, limit = WHOLE_LIST_LIMIT, severity, infoDetail } = {}) {
  const params = new URLSearchParams({ page, limit })
  if (severity) params.set('severity', severity)
  if (infoDetail) params.set('info_detail', infoDetail)
  const res = await fetch(`/api/crawl/${jobId}/results/${category}?${params}`, {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function getPages(jobId, { page = 1, limit = 50, minSeverity } = {}) {
  const params = new URLSearchParams({ page, limit })
  if (minSeverity) params.set('min_severity', minSeverity)
  const res = await fetch(`/api/crawl/${jobId}/pages?${params}`, {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function getPageIssues(jobId, url, { infoDetail } = {}) {
  const params = new URLSearchParams({ url })
  if (infoDetail) params.set('info_detail', infoDetail)
  const res = await fetch(`/api/crawl/${jobId}/pages/issues?${params}`, {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function scanPage(url) {
  const params = new URLSearchParams({ url })
  const res = await fetch(`/api/crawl/scan-page?${params}`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function rescanUrl(jobId, url) {
  const params = new URLSearchParams({ url })
  const res = await fetch(`/api/crawl/${jobId}/rescan-url?${params}`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// D6 — the offending items for a page, read live and stored nowhere.
// Omit `code` for every issue on the page; supply it for one.
export async function getPageDetails(jobId, pageUrl, code) {
  const params = new URLSearchParams({ url: pageUrl })
  if (code) params.set('code', code)
  const res = await fetch(`/api/crawl/${jobId}/page-details?${params}`, {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function markFixed(jobId, pageUrl, codes) {
  const params = new URLSearchParams({ url: pageUrl, codes: codes.join(',') })
  const res = await fetch(`/api/crawl/${jobId}/mark-fixed?${params}`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function getFixHistory(jobId) {
  const res = await fetch(`/api/crawl/${jobId}/fix-history`, {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function getRecentJobs(limit = 10) {
  const res = await fetch(`/api/crawl/recent?limit=${limit}`, {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// Re-run a past scan with the settings it was originally run with. Creates a
// NEW job and leaves the source scan intact — the old scan is what the
// comparison view measures the new one against.
// Returns { job_id, source_job_id, mode: 'crawl'|'single_page', status, poll_url }.
// `mode` decides where the caller navigates: a single-page rescan runs
// synchronously and is already finished when this resolves.
export async function rescanJob(jobId) {
  const res = await fetch(`/api/crawl/${jobId}/rescan`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function getPredefinedCodes() {
  const res = await fetch('/api/fixes/predefined-codes', { headers: authHeaders() })
  return checkResponse(res)
}

export async function bulkTrimTitles(jobId) {
  const params = new URLSearchParams({ job_id: jobId })
  const res = await fetch(`/api/fixes/bulk-trim-titles?${params}`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function trimTitleOne(pageUrl) {
  const params = new URLSearchParams({ page_url: pageUrl })
  const res = await fetch(`/api/fixes/trim-title-one?${params}`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function convertHeadingToBold(pageUrl, headingText = null, level = 4) {
  const params = new URLSearchParams({ page_url: pageUrl, level })
  if (headingText) params.set('heading_text', headingText)
  const res = await fetch(`/api/fixes/heading-to-bold?${params}`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function findHeading(jobId, headingText, level = null) {
  const params = new URLSearchParams({ job_id: jobId, heading_text: headingText })
  if (level != null) params.set('level', level)
  const res = await fetch(`/api/fixes/find-heading?${params}`, { headers: authHeaders() })
  return checkResponse(res)
}

export async function analyzeHeadingSources(pageUrl, jobId = null) {
  const params = new URLSearchParams({ page_url: pageUrl })
  if (jobId) params.set('job_id', jobId)
  const res = await fetch(`/api/fixes/analyze-heading-sources?${params}`, { headers: authHeaders() })
  return checkResponse(res)
}

export async function bulkReplaceHeading(jobId, headingText, fromLevel, toLevel = null) {
  const params = new URLSearchParams({ job_id: jobId, heading_text: headingText, from_level: fromLevel })
  if (toLevel != null) params.set('to_level', toLevel)
  const res = await fetch(`/api/fixes/bulk-replace-heading?${params}`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function changeHeadingLevel(pageUrl, headingText, fromLevel, toLevel) {
  const params = new URLSearchParams({
    page_url: pageUrl,
    heading_text: headingText,
    from_level: fromLevel,
    to_level: toLevel,
  })
  const res = await fetch(`/api/fixes/change-heading-level?${params}`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function changeHeadingText(pageUrl, oldText, newText, level = 1) {
  const params = new URLSearchParams({
    page_url: pageUrl,
    old_text: oldText,
    new_text: newText,
    level: level,
  })
  const res = await fetch(`/api/fixes/change-heading-text?${params}`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function getVerifiedLinks() {
  const res = await fetch('/api/verified-links', { headers: authHeaders() })
  return checkResponse(res)
}

export async function addVerifiedLink(url, jobId = null) {
  const body = { url }
  if (jobId) body.job_id = jobId
  const res = await fetch('/api/verified-links', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify(body),
  })
  return checkResponse(res)
}

export async function removeVerifiedLink(url) {
  const params = new URLSearchParams({ url })
  const res = await fetch(`/api/verified-links?${params}`, {
    method: 'DELETE',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function getSuppressedCodes() {
  const res = await fetch('/api/suppressed-codes', { headers: authHeaders() })
  return checkResponse(res)
}

// ── F1: per-domain issue filter ────────────────────────────────────────────
// Presentational only — hides findings from the results lists and never
// changes the health score. Distinct from the suppressed codes below, which
// change scoring by design.

export async function getDomainFilters(domain) {
  const res = await fetch(`/api/domain-filters?domain=${encodeURIComponent(domain)}`, {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function addDomainFilter(domain, { issueCode, severity } = {}) {
  const res = await fetch('/api/domain-filters', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ domain, issue_code: issueCode ?? null, severity: severity ?? null }),
  })
  return checkResponse(res)
}

export async function removeDomainFilter(domain, { issueCode, severity } = {}) {
  const params = new URLSearchParams({ domain })
  if (issueCode) params.set('issue_code', issueCode)
  if (severity) params.set('severity', severity)
  const res = await fetch(`/api/domain-filters?${params}`, {
    method: 'DELETE',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function addSuppressedCode(code) {
  const res = await fetch('/api/suppressed-codes', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ code }),
  })
  return checkResponse(res)
}

export async function removeSuppressedCode(code) {
  const params = new URLSearchParams({ code })
  const res = await fetch(`/api/suppressed-codes?${params}`, {
    method: 'DELETE',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function getExemptAnchorUrls() {
  const res = await fetch('/api/exempt-anchor-urls', { headers: authHeaders() })
  return checkResponse(res)
}

export async function addExemptAnchorUrl(url, note = '') {
  const res = await fetch('/api/exempt-anchor-urls', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ url, note }),
  })
  return checkResponse(res)
}

export async function getImageInfo(imageUrl) {
  const params = new URLSearchParams({ image_url: imageUrl })
  const res = await fetch(`/api/fixes/image-info?${params}`, { headers: authHeaders() })
  return checkResponse(res)
}

export async function updateImageMeta(imageUrl, { altText, title, caption, jobId, wpCredentials } = {}) {
  const params = new URLSearchParams({ image_url: imageUrl })
  if (jobId    !== undefined && jobId    !== null) params.set('job_id',   jobId)
  if (altText  !== undefined && altText  !== null) params.set('alt_text', altText)
  if (title    !== undefined && title    !== null) params.set('title',    title)
  if (caption  !== undefined && caption  !== null) params.set('caption',  caption)

  const options = {
    method: 'POST',
    headers: authHeaders(),
  }

  // If WordPress credentials are provided, send them in the body
  if (wpCredentials) {
    options.body = JSON.stringify({ wp_credentials: wpCredentials })
  }

  const res = await fetch(`/api/fixes/update-image-meta?${params}`, options)
  return checkResponse(res)
}

export async function refreshImageFromWP(imageUrl, jobId, wpCredentials = null) {
  const params = new URLSearchParams({ image_url: imageUrl, job_id: jobId })

  const options = {
    method: 'POST',
    headers: authHeaders(),
  }

  if (wpCredentials) {
    options.body = JSON.stringify({ wp_credentials: wpCredentials })
  }

  const res = await fetch(`/api/fixes/refresh-image-from-wp?${params}`, options)
  return checkResponse(res)
}

export async function optimizeImage(jobId, imageUrl, targetWidth = null, newFilename = null) {
  const params = new URLSearchParams({ job_id: jobId, image_url: imageUrl })
  if (targetWidth) params.set('target_width', targetWidth)
  if (newFilename) params.set('new_filename', newFilename)
  const res = await fetch(`/api/fixes/optimize-image?${params}`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function removeExemptAnchorUrl(url) {
  const params = new URLSearchParams({ url })
  const res = await fetch(`/api/exempt-anchor-urls?${params}`, {
    method: 'DELETE',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// ---------------------------------------------------------------------------
// Ignored Image Patterns
// ---------------------------------------------------------------------------

export async function getIgnoredImagePatterns() {
  const res = await fetch('/api/ignored-image-patterns', { headers: authHeaders() })
  return checkResponse(res)
}

export async function addIgnoredImagePattern(pattern, note = '') {
  const res = await fetch('/api/ignored-image-patterns', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ pattern, note }),
  })
  return checkResponse(res)
}

export async function removeIgnoredImagePattern(pattern) {
  const params = new URLSearchParams({ pattern })
  const res = await fetch(`/api/ignored-image-patterns?${params}`, {
    method: 'DELETE',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// Orphaned media — images in WP Media Library not used on any crawled page
export async function getOrphanedMedia(jobId) {
  const res = await fetch(`/api/fixes/orphaned-media/${jobId}`, {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// Orphaned pages — pages with no internal links pointing to them
export async function getOrphanedPages(jobId) {
  const params = new URLSearchParams({ category: 'crawlability', limit: '5000' })
  const res = await fetch(`/api/crawl/${jobId}/results/crawlability?${params}`, {
    headers: authHeaders(),
  })
  const data = await checkResponse(res)
  // Filter to just ORPHAN_PAGE issues
  const orphans = (data.issues || []).filter(i => i.issue_code === 'ORPHAN_PAGE')
  // O2: orphan detection is suppressed when the crawl did not cover the whole
  // site (partial scan, page-budget truncation, cancellation) — an absent
  // inbound link is then unknowable, not absent (P31). Carry the reason so the
  // UI can say "not checked" instead of showing zero as an all-clear.
  return {
    count: orphans.length,
    pages: orphans,
    detection: data.summary?.orphan_detection ?? null,
  }
}

/**
 * Save a blob using the File System Access API (shows Save As dialog)
 * with fallback to anchor-click download for unsupported browsers.
 */
async function saveBlob(blob, defaultName, mimeType) {
  // Try modern File System Access API — gives a real Save As dialog
  if (window.showSaveFilePicker) {
    try {
      const ext = defaultName.split('.').pop()
      const types = {
        csv:  { description: 'CSV file',   accept: { 'text/csv': ['.csv'] } },
        pdf:  { description: 'PDF file',   accept: { 'application/pdf': ['.pdf'] } },
        xlsx: { description: 'Excel file', accept: { 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'] } },
      }
      const handle = await window.showSaveFilePicker({
        suggestedName: defaultName,
        types: types[ext] ? [types[ext]] : [],
      })
      const writable = await handle.createWritable()
      await writable.write(blob)
      await writable.close()
      return
    } catch (err) {
      // User cancelled the dialog — don't fall through to anchor download
      if (err.name === 'AbortError') return
      // Other errors — fall through to anchor download
    }
  }

  // Fallback: anchor download (goes to Downloads folder)
  const objectUrl = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = objectUrl
  a.download = defaultName
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(objectUrl)
}

export async function downloadCsv(jobId, category) {
  const url = category
    ? `/api/crawl/${jobId}/export/csv/${category}`
    : `/api/crawl/${jobId}/export/csv`
  const h = {}
  if (TOKEN) h['Authorization'] = `Bearer ${TOKEN}`
  const res = await fetch(url, { headers: h })
  if (!res.ok) throw new Error(`Export failed: HTTP ${res.status}`)
  const blob = await res.blob()
  const disposition = res.headers.get('Content-Disposition') || ''
  const filenameMatch = disposition.match(/filename="(.+)"/)
  const filename = filenameMatch ? filenameMatch[1] : 'TalkingToad-Report.csv'
  await saveBlob(blob, filename)
}

export async function downloadPdfReport(jobId, { includeHelp = true, includePages = true, summaryOnly = false } = {}) {
  const params = new URLSearchParams({
    include_help: includeHelp,
    include_pages: includePages,
    summary_only: summaryOnly
  })
  const url = `/api/crawl/${jobId}/export/pdf?${params}`
  const h = authHeaders()
  const res = await fetch(url, { headers: h })
  if (!res.ok) throw new Error(`PDF Export failed: HTTP ${res.status}`)
  const blob = await res.blob()
  const disposition = res.headers.get('Content-Disposition') || ''
  const filenameMatch = disposition.match(/filename="(.+)"/)
  const filename = filenameMatch ? filenameMatch[1] : 'TalkingToad-Report.pdf'
  await saveBlob(blob, filename)
}

export async function downloadExcelReport(jobId) {
  const url = `/api/crawl/${jobId}/export/excel`
  const h = authHeaders()
  const res = await fetch(url, { headers: h })
  if (!res.ok) throw new Error(`Excel Export failed: HTTP ${res.status}`)
  const blob = await res.blob()
  const disposition = res.headers.get('Content-Disposition') || ''
  const filenameMatch = disposition.match(/filename="(.+)"/)
  const filename = filenameMatch ? filenameMatch[1] : 'TalkingToad-Report.xlsx'
  await saveBlob(blob, filename)
}

export async function analyzeWithAi(jobId, pageUrl, type, extras = {}) {
  const res = await fetch('/api/ai/analyze', {
    method: 'POST',
    headers: { ...authHeaders(), 'Content-Type': 'application/json' },
    body: JSON.stringify({ job_id: jobId, page_url: pageUrl, analysis_type: type, ...extras })
  })
  return checkResponse(res)
}

export async function testAI() {
  const res = await fetch('/api/ai/test', {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// ConnectionsPanel "Test LLM connection" — GET /api/ai/test.
// Returns { success, message } plus { sample } on success. The backend no
// longer sends api_key_read (contract dropped 2026-07-06).
export async function testLlmConnection() {
  const res = await fetch('/api/ai/test', {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// WA5 (2026-09-02) — does WordPress still answer us? Read-only: the server
// logs in and calls users/me. Contract: tests/test_wp_connection_endpoint.py.
export async function wpConnection() {
  const res = await fetch('/api/wp/connection', {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// v1.9image: Image Analysis API
export async function getImages(jobId, { page = 1, limit = 50, sortBy = 'score' } = {}) {
  const params = new URLSearchParams({ page, limit, sort_by: sortBy })
  const res = await fetch(`/api/crawl/${jobId}/images?${params}`, {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function getImagesSummary(jobId) {
  const res = await fetch(`/api/crawl/${jobId}/images/summary`, {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function fetchImageDetails(jobId, imageUrl) {
  const params = new URLSearchParams({ image_url: imageUrl })
  const res = await fetch(`/api/crawl/${jobId}/images/fetch?${params}`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// v1.9image: AI Image Analysis
export async function analyzeImageWithAI(jobId, imageUrl) {
  const params = new URLSearchParams({ image_url: imageUrl })
  const res = await fetch(`/api/crawl/${jobId}/images/analyze-ai?${params}`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// AI Page Advisor
export async function getPageAdvisor(jobId, pageUrl) {
  const res = await fetch('/api/ai/page-advisor', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ job_id: jobId, page_url: pageUrl })
  })
  return checkResponse(res)
}

// FAQPage JSON-LD generator — returns { jsonld, question_count, refused, reason }
// (or { error }). Copy/export only; the backend never writes to WordPress.
export async function getFaqSchema(jobId, pageUrl) {
  const res = await fetch('/api/ai/faq-schema', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ job_id: jobId, page_url: pageUrl })
  })
  return checkResponse(res)
}

// AI Site Advisor
export async function getSiteAdvisor(jobId) {
  const res = await fetch('/api/ai/site-advisor', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ job_id: jobId })
  })
  return checkResponse(res)
}

// Export AI Image Analysis as PDF
export async function downloadAIImagePDF(jobId, aiResults = null) {
  const url = `/api/crawl/${jobId}/export/ai-images-pdf`
  const h = authHeaders()

  // If we have AI results from the modal, send them as POST
  const options = aiResults ? {
    method: 'POST',
    headers: h,
    body: JSON.stringify({ ai_results: aiResults })
  } : {
    method: 'GET',
    headers: h
  }

  const res = await fetch(url, options)
  if (!res.ok) throw new Error(`PDF Export failed: HTTP ${res.status}`)
  const blob = await res.blob()

  // Try to use File System Access API for Save As dialog
  if (window.showSaveFilePicker) {
    try {
      const handle = await window.showSaveFilePicker({
        suggestedName: `AI-Image-Analysis-${jobId.slice(0, 8)}.pdf`,
        types: [{
          description: 'PDF Document',
          accept: { 'application/pdf': ['.pdf'] }
        }]
      })
      const writable = await handle.createWritable()
      await writable.write(blob)
      await writable.close()
      return
    } catch (err) {
      // User cancelled or API not available, fall through to default
      if (err.name !== 'AbortError') {
        console.warn('Save picker failed:', err)
      }
    }
  }

  // Fallback: open in new tab (user can right-click save)
  const objectUrl = URL.createObjectURL(blob)
  window.open(objectUrl, '_blank')
  setTimeout(() => URL.revokeObjectURL(objectUrl), 1000)
}

// ── GEO (Generative Engine Optimization) API ────────────────────────────────

// Get GEO configuration for a domain
export async function getGeoSettings(domain) {
  const params = new URLSearchParams({ domain })
  const res = await fetch(`/api/geo/settings?${params}`, {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// Save GEO configuration for a domain
export async function saveGeoSettings(config) {
  const res = await fetch('/api/geo/settings', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify(config),
  })
  return checkResponse(res)
}

// Analyze image with GEO-optimized prompting
export async function analyzeImageWithGeo(jobId, imageUrl) {
  const res = await fetch('/api/ai/image/analyze-geo', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({
      job_id: jobId,
      image_url: imageUrl,
    }),
  })
  return checkResponse(res)
}

// Apply GEO-generated metadata to an image
export async function applyGeoMetadata(jobId, imageUrl, altText, description = '') {
  const res = await fetch('/api/ai/image/apply-geo-metadata', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({
      job_id: jobId,
      image_url: imageUrl,
      alt_text: altText,
      description: description,
    }),
  })
  return checkResponse(res)
}

// ---------------------------------------------------------------------------
// Image Optimization Module v1.9.1
// ---------------------------------------------------------------------------

// Preview optimization for existing WP image (Workflow A)
export async function previewExistingOptimization(jobId, imageUrl, targetWidth = 1200) {
  const params = new URLSearchParams({
    job_id: jobId,
    image_url: imageUrl,
    target_width: targetWidth,
  })
  const res = await fetch(`/api/fixes/optimize-existing-preview?${params}`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// Optimize existing WP image (Workflow A) - keeps original in WP
export async function optimizeExistingImage(jobId, imageUrl, options = {}) {
  const res = await fetch('/api/fixes/optimize-existing', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({
      job_id: jobId,
      image_url: imageUrl,
      target_width: options.targetWidth || 1200,
      apply_gps: options.applyGps !== false,
      seo_keyword: options.seoKeyword || null,
      generate_geo_metadata: options.generateGeoMetadata || false,
      page_h1: options.pageH1 || '',
      surrounding_text: options.surroundingText || '',
    }),
  })
  return checkResponse(res)
}

// Preview optimization for local file upload (Workflow B)
export async function previewUploadOptimization(file, targetWidth = 1200) {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('target_width', targetWidth)

  const res = await fetch('/api/fixes/optimize-upload-preview', {
    method: 'POST',
    headers: TOKEN ? { Authorization: `Bearer ${TOKEN}` } : {},
    body: formData,
  })
  return checkResponse(res)
}

// Upload and optimize local file (Workflow B)
export async function uploadAndOptimizeImage(file, options = {}) {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('target_width', options.targetWidth || 1200)
  formData.append('apply_gps', options.applyGps !== false)
  formData.append('generate_geo_metadata', options.generateGeoMetadata || false)
  if (options.seoKeyword) formData.append('seo_keyword', options.seoKeyword)
  if (options.jobId) formData.append('job_id', options.jobId)

  const res = await fetch('/api/fixes/optimize-upload', {
    method: 'POST',
    headers: TOKEN ? { Authorization: `Bearer ${TOKEN}` } : {},
    body: formData,
  })
  return checkResponse(res)
}

// ---------------------------------------------------------------------------
// Batch Optimization API
// ---------------------------------------------------------------------------

// Start batch optimization
export async function startBatchOptimize(jobId, imageUrls, options = {}) {
  const res = await fetch('/api/fixes/batch-optimize/start', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({
      job_id: jobId,
      image_urls: imageUrls,
      target_width: options.targetWidth || 1200,
      apply_gps: options.applyGps !== false,
      generate_geo_metadata: options.generateGeoMetadata !== false,
      parallel_limit: options.parallelLimit || 3,
    }),
  })
  return checkResponse(res)
}

// Get batch status
export async function getBatchStatus(batchId) {
  const res = await fetch(`/api/fixes/batch-optimize/${batchId}/status`, {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// Pause batch
export async function pauseBatch(batchId) {
  const res = await fetch(`/api/fixes/batch-optimize/${batchId}/pause`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// Resume batch
export async function resumeBatch(batchId) {
  const res = await fetch(`/api/fixes/batch-optimize/${batchId}/resume`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// Cancel batch
export async function cancelBatch(batchId) {
  const res = await fetch(`/api/fixes/batch-optimize/${batchId}/cancel`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// List batches
export async function listBatches(jobId = null) {
  const params = jobId ? `?job_id=${jobId}` : ''
  const res = await fetch(`/api/fixes/batch-optimize/list${params}`, {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// ---------------------------------------------------------------------------
// Crawl Comparison & Executive Summary
// ---------------------------------------------------------------------------

export async function getCrawlComparison(jobId) {
  const res = await fetch(`/api/crawl/${jobId}/comparison`, { headers: authHeaders() })
  return checkResponse(res)
}

export async function getExecutiveSummary(jobId) {
  const res = await fetch(`/api/crawl/${jobId}/executive-summary`, { headers: authHeaders() })
  return checkResponse(res)
}

// ---------------------------------------------------------------------------
// Broken Link Verification
// ---------------------------------------------------------------------------

// Verify all broken links to see which are fixed
export async function verifyBrokenLinks(jobId) {
  const res = await fetch(`/api/fixes/verify-broken-links/${jobId}`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// Mark a broken link as fixed (actually deletes from database)
export async function markBrokenLinkFixed(jobId, brokenUrl) {
  const res = await fetch('/api/fixes/mark-broken-link-fixed', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({
      job_id: jobId,
      // Phase 7.2: was `broken_url`, which MarkBrokenLinkFixedRequest does not
      // declare — every "Mark as fixed" click was a 422. The dead twin of that
      // model in fixes_shared.py named the fields differently and is now gone.
      target_url: brokenUrl,
      codes: ['BROKEN_LINK_404', 'BROKEN_LINK_410', 'BROKEN_LINK_5XX'],
    }),
  })
  return checkResponse(res)
}

// Mark a single empty-anchor link as fixed (removes from issue in DB)
export async function markAnchorFixed(jobId, pageUrl, linkHref) {
  const res = await fetch('/api/fixes/mark-anchor-fixed', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({
      job_id: jobId,
      page_url: pageUrl,
      // Phase 7.2: was `link_href`, the name used by the dead copy of this
      // model in fixes_shared.py. The live one requires `anchor_href`.
      anchor_href: linkHref,
    }),
  })
  return checkResponse(res)
}

// Mark any issue as fixed (actually deletes from database)
export async function markIssueFixed(jobId, pageUrl, issueCodes) {
  const res = await fetch('/api/fixes/mark-issue-fixed', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({
      job_id: jobId,
      page_url: pageUrl,
      issue_codes: issueCodes,
    }),
  })
  return checkResponse(res)
}

// v2.1 GEO Analyzer API functions

export async function generateGeoReport(jobId, { model, forceRefresh = false } = {}) {
  const res = await fetch('/api/ai/geo-report', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ job_id: jobId, model, force_refresh: forceRefresh }),
  })
  return checkResponse(res)
}

export async function getGeoAiModel() {
  const res = await fetch('/api/geo/ai-model', { headers: authHeaders() })
  return checkResponse(res)
}

export async function setGeoAiModel(modelId) {
  const res = await fetch('/api/geo/ai-model', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ model: modelId }),
  })
  return checkResponse(res)
}

export async function generateGeoRewritePrompt(jobId, { url, pageType, useCachedReport = true } = {}) {
  const res = await fetch('/api/ai/geo-rewrite-prompt', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({
      job_id: jobId,
      url,
      page_type: pageType,
      use_cached_report: useCachedReport,
    }),
  })
  return checkResponse(res)
}

export async function runGeoRewrite(jobId, { url, pageType, pageContent, tries = 5, model } = {}) {
  const res = await fetch('/api/ai/geo-rewrite', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({
      job_id: jobId,
      url,
      page_type: pageType,
      page_content: pageContent,
      tries,
      model,
    }),
  })
  return checkResponse(res)
}

// GA3: GEO FAQ Schema Generator

export async function generateGeoFaq(domain, { mode = 'template', limit = 8 } = {}) {
  const res = await fetch('/api/ai/geo-faq', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ domain, mode, limit }),
  })
  return checkResponse(res)
}

// GA4: Authoritative Entity Schema Factory

export async function generateEntitySchema(domain) {
  const res = await fetch('/api/geo/entity-schema', {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ domain }),
  })
  return checkResponse(res)
}

// ---------------------------------------------------------------------------
// GSC (Google Search Console) API
// ---------------------------------------------------------------------------

export async function gscStatus() {
  const res = await fetch('/api/gsc/status', {
    headers: authHeaders(),
  })
  if (res.status === 503) {
    return { connected: false, properties: [], configured: false, account_email: null }
  }
  // account_email passes through unchanged from the backend /status payload.
  return checkResponse(res)
}

export function gscConnectUrl() {
  return '/api/gsc/connect'
}

export async function gscDisconnect() {
  const res = await fetch('/api/gsc/disconnect', {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function gscIngest(siteUrl, jobId) {
  const params = new URLSearchParams({ site_url: siteUrl, job_id: jobId })
  const res = await fetch(`/api/gsc/ingest?${params}`, {
    method: 'POST',
    headers: authHeaders(),
  })
  return checkResponse(res)
}

export async function gscPerformance(url) {
  const params = new URLSearchParams({ url })
  const res = await fetch(`/api/gsc/performance?${params}`, {
    headers: authHeaders(),
  })
  return checkResponse(res)
}

// ---------------------------------------------------------------------------
// Phase 4 (2026-09-02) — striking distance, re-check all, WordPress audit
// ---------------------------------------------------------------------------

export async function getStrikingDistance(jobId) {
  const res = await fetch(`/api/crawl/${jobId}/striking-distance`, { headers: authHeaders() })
  return checkResponse(res)
}

export async function startRecheckAll(jobId) {
  const res = await fetch(`/api/crawl/${jobId}/recheck-all`, { method: 'POST', headers: authHeaders() })
  return checkResponse(res)
}

export async function getRecheckAllStatus(jobId) {
  const res = await fetch(`/api/crawl/${jobId}/recheck-all/status`, { headers: authHeaders() })
  return checkResponse(res)
}

export async function runWpAudit(jobId) {
  const res = await fetch(`/api/wp-audit/${jobId}`, { method: 'POST', headers: authHeaders() })
  return checkResponse(res)
}
