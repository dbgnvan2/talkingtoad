import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor, fireEvent } from '@testing-library/react'
import ImageAnalysisPanel from '../ImageAnalysisPanel.jsx'
import { renderWithProviders } from '../../test/test-utils.jsx'
import { mockFetchResponse } from '../../test/setup.js'

/**
 * Phase 5, front end — an AI analysis that did not happen must not render as
 * a measurement.
 *
 * Spec: docs/pending/2026-11-28_dashboard-accuracy-remediation.md §7
 *
 * `analyze_image_with_ai` answered a parse failure with accuracy 50, quality
 * 50, semantic 50 and no failure flag. The batch results modal keyed its
 * failure branch off `result.error` alone, which that shape does not set, so
 * every one of those failures went down the success branch and printed
 * "Accuracy: 50/100 · Quality: 50/100 · Semantic Score: 50/100" for an image
 * no model had described.
 *
 * The backend now returns `success: false` with a reason and no score keys.
 * These tests pin that the modal reads the flag, and that a well-formed reply
 * which simply omits a score says so instead of rendering a bare "/100".
 */

const IMAGE = {
  url: 'https://example.com/garden.jpg',
  filename: 'garden.jpg',
  alt: 'A photo of the garden',
  overall_score: 72,
  performance_score: null,
  accessibility_score: 80,
  technical_score: null,
  semantic_score: null,
  issues: [],
  data_source: 'html_only',
  page_url: 'https://example.com/about',
}

const SUMMARY = {
  total_images: 1, images_with_issues: 0, image_health_score: 72,
  total_size_kb: 100, avg_load_time_ms: 120, images_analyzed: 0, by_issue: {},
}

function mockApi(analyzeBody) {
  global.fetch.mockImplementation((url) => {
    const u = String(url)
    if (u.includes('/images/analyze-ai')) return mockFetchResponse(analyzeBody)
    if (u.includes('/images/summary')) return mockFetchResponse(SUMMARY)
    if (u.includes('/images')) return mockFetchResponse({ images: [IMAGE], total: 1 })
    return mockFetchResponse({})
  })
}

async function runBatchAnalysis() {
  renderWithProviders(
    <ImageAnalysisPanel jobId="job-1" domain="example.com" />
  )
  // Select the one image, then run the batch analysis.
  await waitFor(() => expect(screen.getByText('Select All')).toBeInTheDocument())
  fireEvent.click(screen.getByText('Select All').previousSibling)
  await waitFor(() =>
    expect(screen.getByRole('button', { name: /AI Analyse/i })).not.toBeDisabled())
  fireEvent.click(screen.getByRole('button', { name: /AI Analyse/i }))
}

describe('AI analysis failure — the batch results modal', () => {
  beforeEach(() => {
    global.fetch.mockReset()
    localStorage.clear()
  })

  it('states the reason and shows no scores when the reply would not parse', async () => {
    mockApi({
      image_url: IMAGE.url,
      analysis: {
        success: false,
        error: "The AI model's reply was not valid JSON, so nothing about this image was analysed.",
        issues: ['AI_RESPONSE_PARSE_ERROR'],
        raw_response: "I'm sorry, I can't help with that.",
      },
      updated_scores: null,
    })
    await runBatchAnalysis()

    expect(await screen.findByText(/Could not analyse/)).toBeInTheDocument()
    expect(screen.getByText(/not valid JSON/)).toBeInTheDocument()
    // The defect, stated as an absence: no score, and above all no 50.
    expect(screen.queryByText(/\/100/)).not.toBeInTheDocument()
    expect(screen.queryByText(/50/)).not.toBeInTheDocument()
  })

  it('still prints real scores for a reply that parsed', async () => {
    // The control. Without it, "render no scores" is satisfied by a modal
    // that never renders a score at all.
    mockApi({
      image_url: IMAGE.url,
      analysis: {
        success: true, description: 'A raised garden bed in bloom',
        suggested_alt: 'Raised garden bed in bloom',
        accuracy_score: 62, quality_score: 58, semantic_score: 60, issues: [],
      },
      updated_scores: { semantic_score: 60, overall_score: 74 },
    })
    await runBatchAnalysis()

    expect(await screen.findByText(/A raised garden bed in bloom/)).toBeInTheDocument()
    expect(screen.getByText('62/100')).toBeInTheDocument()
    expect(screen.getByText('60/100')).toBeInTheDocument()
    expect(screen.queryByText(/Could not analyse/)).not.toBeInTheDocument()
  })

  it('says "not returned" for a score the model omitted', async () => {
    // A well-formed reply can leave a field out. `{undefined}/100` rendered as
    // a bare "/100", which reads as a missing digit rather than missing data.
    mockApi({
      image_url: IMAGE.url,
      analysis: {
        success: true, description: 'd', suggested_alt: 'a',
        // No quality_score at all. semantic_score differs from accuracy so
        // the two rendered values are distinguishable in the assertion.
        accuracy_score: 62, semantic_score: 61, issues: [],
      },
      updated_scores: { semantic_score: 61, overall_score: 74 },
    })
    await runBatchAnalysis()

    expect(await screen.findByText('62/100')).toBeInTheDocument()
    expect(screen.getByText('61/100')).toBeInTheDocument()
    expect(screen.getAllByText('not returned').length).toBe(1)
  })

  it('still reports a transport failure, which sets error and not success', async () => {
    // The pre-existing branch must keep working: `result.error` is set when the
    // request itself fails, and carries no `analysis` at all.
    global.fetch.mockImplementation((url) => {
      const u = String(url)
      if (u.includes('/images/analyze-ai')) {
        return Promise.resolve({
          ok: false, status: 503,
          json: () => Promise.resolve({ error: { message: 'AI provider down' } }),
          text: () => Promise.resolve('AI provider down'),
        })
      }
      if (u.includes('/images/summary')) return mockFetchResponse(SUMMARY)
      if (u.includes('/images')) return mockFetchResponse({ images: [IMAGE], total: 1 })
      return mockFetchResponse({})
    })
    await runBatchAnalysis()

    expect(await screen.findByText(/Could not analyse/)).toBeInTheDocument()
    expect(screen.queryByText(/\/100/)).not.toBeInTheDocument()
  })
})
