import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor, fireEvent } from '@testing-library/react'
import Home from '../Home.jsx'
import Progress from '../Progress.jsx'
import { renderWithProviders } from '../../test/test-utils.jsx'
import { mockFetchResponse } from '../../test/setup.js'

/**
 * Phase 4.1, front end — a failed scan has to say why, where the operator is.
 *
 * Spec: docs/pending/2026-11-28_dashboard-accuracy-remediation.md §6
 *
 * Two halves of one defect:
 *
 *  - Progress.jsx printed "The crawl failed. Please try again." and threw away
 *    `error_message`, which /status has always returned. "Try again" is wrong
 *    advice for a 401 (needs credentials) and for a 403 (needs the firewall
 *    opened), and useless for a timeout without the duration.
 *
 *  - Home.jsx navigated to /results unconditionally after /scan-page. Now that
 *    an unreadable page comes back `failed` with 0 pages, that would land the
 *    operator on a dashboard reporting zero issues for a page nobody read —
 *    the exact false clean bill of health Phase 4 exists to remove.
 */

const mockNavigate = vi.fn()
vi.mock('react-router-dom', async () => ({
  ...(await vi.importActual('react-router-dom')),
  useParams: () => ({ jobId: 'job-1' }),
  useNavigate: () => mockNavigate,
}))

vi.mock('../hooks/useCrawl.js', () => ({
  useCrawl: () => ({ start: vi.fn(), loading: false, error: null }),
}))

// Injectable payload: the shipped Progress test hardcodes `running`, so the
// failure branch had no way to be exercised.
let polled = { status: 'running' }
vi.mock('../../hooks/usePolling.js', () => {
  const react = require('react')
  return {
    usePolling: (_fetchFn, onData) => {
      react.useEffect(() => { onData(polled) }, [])
    },
    isTerminal: (s) => ['complete', 'failed', 'cancelled'].includes(s),
  }
})

const BLOCKED = (
  'The server refused the request (HTTP 403). This is usually a firewall or '
  + 'bot protection such as Cloudflare blocking automated requests.'
)

describe('Progress — a failed crawl states its reason', () => {
  beforeEach(() => {
    global.fetch.mockReset()
    global.fetch.mockImplementation(() => mockFetchResponse({}))
    mockNavigate.mockReset()
  })

  it('shows the stored error_message, not the generic retry line', async () => {
    polled = { status: 'failed', error_message: BLOCKED, target_url: 'https://e.test' }
    renderWithProviders(<Progress />)
    expect(await screen.findByText(/HTTP 403/)).toBeInTheDocument()
    expect(screen.queryByText(/Please try again/)).not.toBeInTheDocument()
  })

  it('falls back to the generic line when no reason was recorded', async () => {
    polled = { status: 'failed', target_url: 'https://e.test' }
    renderWithProviders(<Progress />)
    expect(await screen.findByText(/Please try again/)).toBeInTheDocument()
  })

  it('says nothing about failure while the crawl is still running', async () => {
    polled = { status: 'running', pages_crawled: 3, pages_total: 10 }
    renderWithProviders(<Progress />)
    await waitFor(() => expect(screen.getByText(/3 pages crawled/)).toBeInTheDocument())
    expect(screen.queryByText(/failed/i)).not.toBeInTheDocument()
  })
})

describe('Home — an unreadable single page does not open a dashboard', () => {
  beforeEach(() => {
    global.fetch.mockReset()
    mockNavigate.mockReset()
    localStorage.clear()
    polled = { status: 'running' }
  })

  function mockScan(body) {
    global.fetch.mockImplementation((url) => {
      if (String(url).includes('/scan-page')) return mockFetchResponse(body)
      if (String(url).includes('/api/crawl/recent')) return mockFetchResponse([])
      return mockFetchResponse({})
    })
  }

  async function submitScan() {
    renderWithProviders(<Home />)
    const input = screen.getByPlaceholderText(/specific-page/i)
    fireEvent.change(input, { target: { value: 'https://e.test/blocked' } })
    fireEvent.click(screen.getByRole('button', { name: /scan page/i }))
  }

  it('shows the reason and stays on the page', async () => {
    mockScan({
      job_id: 'j1', status: 'failed', page_unreadable: true,
      status_code: 403, issues: 0, reason: BLOCKED,
    })
    await submitScan()
    expect(await screen.findByText(/HTTP 403/)).toBeInTheDocument()
    expect(mockNavigate).not.toHaveBeenCalled()
  })

  it('still goes to the results for a scan that completed', async () => {
    // The control. Without it, "never navigate" satisfies the test above.
    mockScan({ job_id: 'j2', status: 'complete', issues: 4 })
    await submitScan()
    await waitFor(() => expect(mockNavigate).toHaveBeenCalledWith('/results/j2'))
  })

  it('re-enables the button so the operator can try another URL', async () => {
    mockScan({
      job_id: 'j3', status: 'failed', page_unreadable: true,
      status_code: 429, issues: 0, reason: 'rate-limited (HTTP 429)',
    })
    await submitScan()
    await screen.findByText(/429/)
    expect(screen.getByRole('button', { name: /scan page/i })).not.toBeDisabled()
  })
})
