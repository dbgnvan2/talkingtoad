/**
 * The Sitemap and robots.txt cards: "not recorded" is not "not found".
 *
 * `api/services/sqlite_store.py` preserves three states per discovery fact —
 * `True`, `False`, and `None` for a fact that was never recorded — and sends
 * `None` to the frontend as JSON `null`. Four paths produce it: a row predating the
 * discovery columns, which the migration adds as `INTEGER` with no default;
 * `create_job`, which omits them; `/scan-page`, which writes only the robots
 * pair, so `sitemap_found` stays NULL on a single-page rescan; and
 * `crawl.py:2581`, which nulls `robots_found` when `/scan-page`'s own robots
 * fetch raises. A raised discovery SELECT is NOT one of them: it leaves the
 * whole wrapper `None`, which suppresses the card. Both cards used a two-way
 * ternary on that field, so `null` took the else branch and an unmeasured fact
 * rendered as a measured negative: the reader was told their site has no
 * sitemap on the basis of nothing.
 *
 * This is the defect functional-specification section 4.50 removed from the
 * PDF, one level in. There the truth test was on the wrapper dict, which is
 * always truthy; here the field is read correctly but only two of its three
 * states are handled. Until this fix the two surfaces disagreed for `null`:
 * the PDF printed no line and the panel printed the negative.
 *
 * The assertion that matters in each case is the NEGATIVE one. A test that
 * only checked the new text appears would pass a component that printed both
 * the neutral state and the false claim.
 *
 * Spec: docs/pending/2026-12-03_panel-discovery-not-recorded.md
 */
import { describe, it, expect, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { renderWithProviders } from '../../test/test-utils.jsx'
import CategoryPanel from '../CategoryPanel.jsx'

const SITEMAP = { key: 'sitemap', label: 'Sitemap' }
const CRAWL = { key: 'crawlability', label: 'Crawlability' }

// The three texts each card can print. "Not recorded" is the new third state;
// the other two are unchanged by this fix and are asserted absent where they
// would be false.
const SITEMAP_YES = /Sitemap found/i
const SITEMAP_NO = /No sitemap found/i
const ROBOTS_YES = /robots\.txt found/i
const ROBOTS_NO = /No robots\.txt found/i
const NOT_RECORDED = /Not recorded for this audit/i

function mockOk(body) {
  global.fetch.mockImplementation(() =>
    Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(body) })
  )
}

// A response carrying one discovery wrapper. `issues` is empty because these
// cards render from `summary` alone and a finding list would only add noise.
const withSitemap = (sitemap) => ({ issues: [], summary: { health_score: 70, sitemap } })
const withRobots = (robots_txt) => ({ issues: [], summary: { health_score: 70, robots_txt } })

async function renderPanel(body, category) {
  mockOk(body)
  renderWithProviders(<CategoryPanel jobId="job-1" category={category} domain="x.org" />)
  await waitFor(() => expect(global.fetch).toHaveBeenCalled())
}

describe('CategoryPanel — the sitemap card states what was recorded', () => {
  beforeEach(() => { global.fetch.mockReset() })

  it('found: true says the sitemap was found, and never the negative', async () => {
    await renderPanel(withSitemap({ found: true, url: 'https://x.org/sitemap.xml', url_count: 12 }), SITEMAP)
    expect(await screen.findByText(SITEMAP_YES)).toBeInTheDocument()
    expect(screen.queryByText(SITEMAP_NO)).not.toBeInTheDocument()
    expect(screen.queryByText(NOT_RECORDED)).not.toBeInTheDocument()
  })

  it('found: true still shows the URL and the count', async () => {
    await renderPanel(withSitemap({ found: true, url: 'https://x.org/sitemap.xml', url_count: 12 }), SITEMAP)
    expect(await screen.findByText('https://x.org/sitemap.xml')).toBeInTheDocument()
    expect(screen.getByText(/12 URLs in sitemap/i)).toBeInTheDocument()
  })

  it('found: false says no sitemap was found, which is a real finding', async () => {
    await renderPanel(withSitemap({ found: false, url: null, url_count: 0 }), SITEMAP)
    expect(await screen.findByText(SITEMAP_NO)).toBeInTheDocument()
    expect(screen.queryByText(NOT_RECORDED)).not.toBeInTheDocument()
  })

  // The adversarial case: this fails on the pre-fix component, which printed
  // "No sitemap found" for a fact it never measured.
  it('found: null says nothing was recorded, and NOT that no sitemap exists', async () => {
    await renderPanel(withSitemap({ found: null, url: null, url_count: 0 }), SITEMAP)
    expect(await screen.findByText(NOT_RECORDED)).toBeInTheDocument()
    expect(screen.queryByText(SITEMAP_NO)).not.toBeInTheDocument()
    expect(screen.queryByText(SITEMAP_YES)).not.toBeInTheDocument()
  })

  it('the key absent is the same as null, not a negative', async () => {
    await renderPanel(withSitemap({ url: null, url_count: 0 }), SITEMAP)
    expect(await screen.findByText(NOT_RECORDED)).toBeInTheDocument()
    expect(screen.queryByText(SITEMAP_NO)).not.toBeInTheDocument()
  })
})

describe('CategoryPanel — the robots.txt card states what was recorded', () => {
  beforeEach(() => { global.fetch.mockReset() })

  it('found: true says robots.txt was found, and never the negative', async () => {
    await renderPanel(withRobots({ found: true, rules: ['User-agent: *', 'Disallow: /wp-admin/'] }), CRAWL)
    expect(await screen.findByText(ROBOTS_YES)).toBeInTheDocument()
    expect(screen.queryByText(ROBOTS_NO)).not.toBeInTheDocument()
    expect(screen.queryByText(NOT_RECORDED)).not.toBeInTheDocument()
  })

  // Section 4.49 deleted a cap that made this count lie. The count is the one
  // thing a reader cannot check without opening robots.txt themselves, so it
  // is pinned here as well as on the backend.
  it('found: true still shows the rules disclosure with the true count', async () => {
    const rules = Array.from({ length: 40 }, (_, i) => `Disallow: /p${i}/`)
    await renderPanel(withRobots({ found: true, rules }), CRAWL)
    expect(await screen.findByText('40 rules')).toBeInTheDocument()
  })

  it('found: false says no robots.txt was found, which is a real finding', async () => {
    await renderPanel(withRobots({ found: false, rules: [] }), CRAWL)
    expect(await screen.findByText(ROBOTS_NO)).toBeInTheDocument()
    expect(screen.queryByText(NOT_RECORDED)).not.toBeInTheDocument()
  })

  // The adversarial case, as above.
  it('found: null says nothing was recorded, and NOT that no robots.txt exists', async () => {
    await renderPanel(withRobots({ found: null, rules: [] }), CRAWL)
    expect(await screen.findByText(NOT_RECORDED)).toBeInTheDocument()
    expect(screen.queryByText(ROBOTS_NO)).not.toBeInTheDocument()
    expect(screen.queryByText(ROBOTS_YES)).not.toBeInTheDocument()
  })

  it('the key absent is the same as null, not a negative', async () => {
    await renderPanel(withRobots({ rules: [] }), CRAWL)
    expect(await screen.findByText(NOT_RECORDED)).toBeInTheDocument()
    expect(screen.queryByText(ROBOTS_NO)).not.toBeInTheDocument()
  })
})
