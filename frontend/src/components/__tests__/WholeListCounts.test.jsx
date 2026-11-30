/**
 * Phase 8 item 5.1 — the group counts a panel renders must cover the whole
 * category, or say they do not.
 *
 * Spec: §4.31 of docs/functional-specification.md
 *
 * SeverityPanel asked for `limit: 100` against an endpoint capped at `le=100`.
 * Sitting exactly on the bound, the request always succeeded, so no error ever
 * surfaced — and on any severity with more than 100 findings the panel grouped
 * the first 100, labelled each group "N Affected Pages", and showed those
 * numbers beside a Summary tile the server had computed over the whole job.
 * Nothing on screen said the two were measuring different things, and the
 * remaining findings were unreachable because the panel has no pager.
 *
 * The first test here is the one that matters: the sum of the group counts
 * equals the total the response reports. The truncation tests cover the case
 * the new limit makes unreachable rather than impossible — if a site ever
 * exceeds it, the shortfall is on screen (P2/P9: announce what was dropped).
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import SeverityPanel from '../SeverityPanel.jsx'
import TruncationNotice from '../TruncationNotice.jsx'
import { WHOLE_LIST_LIMIT } from '../../api.js'
import { renderWithProviders } from '../../test/test-utils.jsx'
import { mockFetchResponse } from '../../test/setup.js'

const issue = (code, i) => ({
  issue_code: code,
  category: 'heading',
  severity: 'warning',
  page_url: `https://example.com/p${i}`,
  human_description: code === 'H1_MISSING' ? 'Page has no H1' : 'Title too long',
  priority_rank: code === 'H1_MISSING' ? 9 : 5,
})

/** `total` findings split across two codes, as the endpoint serves them. */
const body = (total, served = total, limit = WHOLE_LIST_LIMIT) => ({
  issues: [
    ...Array.from({ length: Math.ceil(served / 2) }, (_, i) => issue('H1_MISSING', i)),
    ...Array.from({ length: Math.floor(served / 2) }, (_, i) => issue('TITLE_TOO_LONG', 100 + i)),
  ],
  pagination: { page: 1, limit, total_issues: total, total_pages: 1 },
})

/**
 * A fetch mock that behaves like the route: it serves at most the number of
 * rows the caller asked for, and reports the true total either way. Without
 * this the tests below would pass on a panel that requests a sample, because a
 * fixed fixture hands back the whole list no matter what was requested — which
 * is the shape of test-design failure that let the defect ship.
 */
const servesWhatWasAsked = (total) => (url) => {
  const limit = Number(new URL(url, 'https://t').searchParams.get('limit')) || 50
  return mockFetchResponse(body(total, Math.min(total, limit), limit))
}

const props = { jobId: 'j1', severity: 'warning', domain: 'example.com',
                onPageClick: vi.fn(), onBack: vi.fn() }

describe('SeverityPanel: what it asks for', () => {
  beforeEach(() => global.fetch.mockReset())

  it('requests the whole list, not a page of it', async () => {
    global.fetch.mockImplementation(servesWhatWasAsked(120))

    renderWithProviders(<SeverityPanel {...props} />)

    await waitFor(() => expect(global.fetch).toHaveBeenCalled())
    const url = global.fetch.mock.calls[0][0]
    // The defect was `limit=100` against a cap of 100 — accepted, and short.
    expect(url).toContain(`limit=${WHOLE_LIST_LIMIT}`)
    expect(url).not.toContain('limit=100&')
  })
})

describe('SeverityPanel: the group counts agree with the data', () => {
  beforeEach(() => global.fetch.mockReset())

  // The adversarial case. 120 is past the old cap of 100, so a panel still
  // handed a 100-row sample would show 50 and 50 here, not 60 and 60, and the
  // sum would be 100 against a reported total of 120.
  it('sums its group counts to the total the response reports', async () => {
    global.fetch.mockImplementation(servesWhatWasAsked(120))

    renderWithProviders(<SeverityPanel {...props} />)

    await waitFor(() => expect(screen.getByText('Page has no H1')).toBeInTheDocument())
    const counts = screen.getAllByText(/\d+ Affected Pages/)
      .map(el => parseInt(el.textContent, 10))
    expect(counts).toHaveLength(2)
    expect(counts.reduce((a, b) => a + b, 0)).toBe(120)
  })

  it('says nothing about truncation when it was given everything', async () => {
    global.fetch.mockImplementation(servesWhatWasAsked(120))

    renderWithProviders(<SeverityPanel {...props} />)

    await waitFor(() => expect(screen.getByText('Page has no H1')).toBeInTheDocument())
    // A panel that always warns is no more honest than one that never does.
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
    expect(screen.queryByText(/showing .* of .* findings/i)).not.toBeInTheDocument()
  })

  it('discloses the shortfall when the response is short of the total', async () => {
    global.fetch.mockImplementation(() => mockFetchResponse(body(400, 50, 50)))

    renderWithProviders(<SeverityPanel {...props} />)

    await waitFor(() => expect(screen.getByRole('status')).toBeInTheDocument())
    expect(screen.getByText(/showing 50 of 400 findings/i)).toBeInTheDocument()
    // The counts are still rendered, but the panel no longer presents them as
    // the severity's totals.
    expect(screen.getByText(/cover only the findings shown/i)).toBeInTheDocument()
  })
})

describe('TruncationNotice: absence is not zero', () => {
  it('renders nothing when the response carries no pagination block', () => {
    const { container } = renderWithProviders(<TruncationNotice shown={10} />)
    expect(container.textContent).toBe('')
  })

  it('renders nothing when the total is absent rather than 0', () => {
    // P31: an older build, or any path that cannot report a total, must not be
    // drawn as "Showing 10 of 0".
    const { container } = renderWithProviders(
      <TruncationNotice pagination={{ page: 1, limit: 50 }} shown={10} />)
    expect(container.textContent).toBe('')
  })

  it('renders nothing when nothing was dropped', () => {
    const { container } = renderWithProviders(
      <TruncationNotice pagination={{ total_issues: 10 }} shown={10} />)
    expect(container.textContent).toBe('')
  })

  it('thousands-separates both figures', () => {
    renderWithProviders(
      <TruncationNotice pagination={{ total_issues: 12000 }} shown={5000} />)
    expect(screen.getByText(/showing 5,000 of 12,000 findings/i)).toBeInTheDocument()
  })
})
