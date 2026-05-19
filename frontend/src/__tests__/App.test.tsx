import { render, screen } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import App from '../App'

vi.mock('../api', () => ({
  api: {
    dashboardSummary: vi.fn().mockResolvedValue({ alerts: [], recent: [], upcoming: [] }),
    picks: vi.fn().mockResolvedValue([]),
    cars: vi.fn().mockResolvedValue([]),
    parts: vi.fn().mockResolvedValue([]),
    summary: vi.fn().mockResolvedValue({ total_cars: 0, avg_margin_pct: null,
      last_upickit_poll: null, last_ebay_scrape: null }),
  },
}))

describe('App', () => {
  it('renders nav sidebar', () => {
    render(<App />)
    expect(screen.getByText('Dashboard')).toBeDefined()
  })
})
