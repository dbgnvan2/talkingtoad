/**
 * Phase 7 — a rejected request must not render as an empty result.
 *
 * Spec: docs/pending/2026-11-28_dashboard-accuracy-remediation.md §9
 *
 * `ByPagePanel` requested `limit: 200` against an endpoint capped at 100, so
 * every single By Page call was a 422 — and `.catch(() => setData({ pages: [] }))`
 * drew that as "No crawled pages", which is what a clean, empty site looks
 * like. The feature had never worked and nothing said so.
 *
 * The first test here is the one that matters: it asserts the panel does NOT
 * claim an empty crawl when the request failed. The last is the control — a
 * successful response must still render normally, because a panel that always
 * shows an error is no more honest than one that never does.
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { screen, waitFor, fireEvent } from '@testing-library/react'
import ByPagePanel from '../ByPagePanel.jsx'
import OrphanedImagesPanel from '../OrphanedImagesPanel.jsx'
import { renderWithProviders } from '../../test/test-utils.jsx'
import { mockFetchResponse } from '../../test/setup.js'

const counts = (o = {}) => ({
  total: 0, critical: 0, warning: 0, info: 0, info_excluded: 0, ...o,
})

describe('ByPagePanel: a failed request is not an empty crawl', () => {
  beforeEach(() => global.fetch.mockReset())

  it('says the request failed instead of reporting no crawled pages', async () => {
    global.fetch.mockImplementation(() => mockFetchResponse(
      { error: { code: 'VALIDATION_ERROR', message: 'limit must be <= 100' } }, 422))

    renderWithProviders(<ByPagePanel jobId="job1" domain="x" onPageClick={vi.fn()} />)

    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument())
    expect(screen.getByText(/could not load the crawled page list/i)).toBeInTheDocument()
    // The exact wording of the old lie. Whatever this panel says on failure, it
    // must not be a claim about the site.
    expect(screen.queryByText(/no crawled pages/i)).not.toBeInTheDocument()
  })

  it('surfaces the reason the request was rejected', async () => {
    global.fetch.mockImplementation(() => mockFetchResponse(
      { error: { code: 'VALIDATION_ERROR', message: 'limit must be <= 100' } }, 422))

    renderWithProviders(<ByPagePanel jobId="job1" domain="x" onPageClick={vi.fn()} />)

    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument())
    // Without this, the next 422 is as invisible as the last one was.
    expect(screen.getByText(/limit must be <= 100/i)).toBeInTheDocument()
  })

  it('still renders the page list when the request succeeds', async () => {
    global.fetch.mockImplementation(() => mockFetchResponse({
      pages: [{ url: 'https://x/a', status_code: 200, citability_grade: 72,
                issue_counts: counts({ total: 1, warning: 1 }) }],
    }))

    renderWithProviders(<ByPagePanel jobId="job1" domain="x" onPageClick={vi.fn()} />)

    await waitFor(() => expect(screen.getByText('https://x/a')).toBeInTheDocument())
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })
})

describe('OrphanedImagesPanel: the list key the endpoint actually returns', () => {
  beforeEach(() => global.fetch.mockReset())

  it('lists the orphans from `orphaned`, not `orphaned_media`', async () => {
    global.fetch.mockImplementation(() => mockFetchResponse({
      orphaned: [
        { id: 1, url: 'https://x/unused-1.jpg', filename: 'unused-1.jpg' },
        { id: 2, url: 'https://x/unused-2.jpg', filename: 'unused-2.jpg' },
      ],
      count: 2,
      coverage: { status: 'complete', pages_analysed: 10, pages_out_of_scope: 0 },
    }))

    renderWithProviders(<OrphanedImagesPanel jobId="job1" />)
    // The panel fetches on demand, not on mount.
    fireEvent.click(screen.getByRole('button', { name: /scan media library/i }))

    await waitFor(() => expect(screen.getByText('unused-1.jpg')).toBeInTheDocument())
    expect(screen.getByText('unused-2.jpg')).toBeInTheDocument()
  })

  it('does not render a row when a scan reports no orphans', async () => {
    global.fetch.mockImplementation(() => mockFetchResponse({
      orphaned: [], count: 0,
      coverage: { status: 'complete', pages_analysed: 10, pages_out_of_scope: 0 },
    }))

    renderWithProviders(<OrphanedImagesPanel jobId="job1" />)
    fireEvent.click(screen.getByRole('button', { name: /scan media library/i }))

    await waitFor(() => expect(
      screen.getByText(/all wordpress media images are referenced/i)).toBeInTheDocument())
  })
})
