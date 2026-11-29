import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import Progress from '../Progress.jsx'
import { renderWithProviders } from '../../test/test-utils.jsx'
import { mockFetchResponse } from '../../test/setup.js'

/**
 * N1, front end — the two live panels gated on `status.phase`.
 *
 * Spec: docs/functional-specification.md §4.23
 *
 * Progress.jsx:74 renders "N of M links checked" only when
 * `status.phase === 'checking_external_links' && status.external_links_total > 0`,
 * and :91 renders the image panel on `phase === 'analyzing_images'`. The crawl
 * engine reported both values on every progress tick, `update_job` wrote them,
 * and then they were dropped twice over: `_row_to_job` never read them back,
 * and /status never serialised them. So neither panel had ever rendered.
 *
 * These tests drive the component, not the endpoint — the endpoint half is
 * tests/test_read_path_keeps_written_fields.py. Either half alone reports a
 * fix the user cannot see, which is why both exist.
 */

vi.mock('react-router-dom', async () => ({
  ...(await vi.importActual('react-router-dom')),
  useParams: () => ({ jobId: 'job-1' }),
  useNavigate: () => vi.fn(),
}))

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

describe('Progress — phase panels', () => {
  beforeEach(() => {
    global.fetch.mockReset()
    global.fetch.mockImplementation(() => mockFetchResponse({}))
  })

  it('shows the external-link counter when the status payload carries it', async () => {
    polled = {
      status: 'running',
      pages_crawled: 10,
      pages_total: 10,
      phase: 'checking_external_links',
      external_links_checked: 12,
      external_links_total: 40,
    }
    renderWithProviders(<Progress />)
    await waitFor(() => {
      expect(screen.getByText(/Checking external links/i)).toBeInTheDocument()
    })
    expect(screen.getByText('12 of 40 links checked')).toBeInTheDocument()
  })

  it('shows the image panel in the image phase', async () => {
    polled = { status: 'running', phase: 'analyzing_images' }
    renderWithProviders(<Progress />)
    await waitFor(() => {
      expect(screen.getByText(/Analyzing images/i)).toBeInTheDocument()
    })
  })

  it('shows neither panel when the payload omits phase', async () => {
    // The pre-fix payload, asserted explicitly: a test that only checked the
    // panel renders with good data would also pass if the component ignored
    // phase entirely and showed the counter always.
    polled = { status: 'running', pages_crawled: 3, pages_total: 10 }
    renderWithProviders(<Progress />)
    await waitFor(() => {
      expect(screen.getByText(/3 pages crawled/i)).toBeInTheDocument()
    })
    expect(screen.queryByText(/Checking external links/i)).not.toBeInTheDocument()
    expect(screen.queryByText(/Analyzing images/i)).not.toBeInTheDocument()
  })

  it('does not show the counter in the link phase with nothing to check', async () => {
    polled = {
      status: 'running',
      phase: 'checking_external_links',
      external_links_checked: 0,
      external_links_total: 0,
    }
    renderWithProviders(<Progress />)
    await waitFor(() => {
      expect(screen.getByText(/0 pages crawled/i)).toBeInTheDocument()
    })
    expect(screen.queryByText(/Checking external links/i)).not.toBeInTheDocument()
  })
})
