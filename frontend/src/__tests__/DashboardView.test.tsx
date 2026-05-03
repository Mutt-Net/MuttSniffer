import { render, screen } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import DashboardView from '../views/DashboardView'

const mockDashboard = {
  alerts: [{ message: 'New car: VW Golf', severity: 'urgent' as const }],
  recent: [{ id: 1, car_id: 'A123', title: '2018 VW GOLF', details: '',
             url: 'http://x', fresh: true, is_vag: true, first_seen: '2026-05-02T10:00:00', removed_at: null }],
  picks: [],
}
const mockSummary = { total_cars: 5, avg_margin_pct: 72.3,
  last_upickit_poll: null, last_ebay_scrape: null }

describe('DashboardView', () => {
  it('renders alert message', () => {
    render(<DashboardView dashboard={mockDashboard} summary={mockSummary} onRefresh={vi.fn()} />)
    expect(screen.getByText('New car: VW Golf')).toBeDefined()
  })
  it('renders recent car', () => {
    render(<DashboardView dashboard={mockDashboard} summary={mockSummary} onRefresh={vi.fn()} />)
    expect(screen.getByText('2018 VW GOLF')).toBeDefined()
  })
})
