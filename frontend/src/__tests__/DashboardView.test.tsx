import { render, screen } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import DashboardView from '../views/DashboardView'

const mockDashboard = {
  alerts: [{ title: 'New VAG at U-Pick-It', detail: '2018 VW GOLF', severity: 'urgent' as const }],
  recent: [{ tool: 'Sniffer', text: '2018 VW GOLF', timestamp: '2026-05-02T10:00:00' }],
  upcoming: [],
}
const mockCars = [{ id: 1, car_id: 'A123', title: '2018 VW GOLF', details: '',
  url: 'http://x', fresh: true, is_vag: true, first_seen: '2026-05-02T10:00:00', removed_at: null }]
const mockPicks = [{ car_id: 1, car_title: '2018 VW GOLF', part_id: 2, part_name: 'Gearbox',
  pull_price: 66, ebay_avg: 396, margin_cash: 330, margin_pct: 500 }]
const mockSummary = { total_cars: 5, avg_margin_pct: 72.3,
  last_upickit_poll: null, last_ebay_scrape: null }

describe('DashboardView', () => {
  it('renders alert title', () => {
    render(<DashboardView dashboard={mockDashboard} picks={[]} cars={mockCars}
                          summary={mockSummary} onRefresh={vi.fn()} />)
    expect(screen.getByText('New VAG at U-Pick-It')).toBeDefined()
  })
  it('renders recent car from cars list', () => {
    render(<DashboardView dashboard={mockDashboard} picks={[]} cars={mockCars}
                          summary={mockSummary} onRefresh={vi.fn()} />)
    // appears in both the alert detail and the recent row
    expect(screen.getAllByText(/2018 VW GOLF/).length).toBeGreaterThanOrEqual(1)
  })
  it('renders profitable picks', () => {
    render(<DashboardView dashboard={mockDashboard} picks={mockPicks} cars={mockCars}
                          summary={mockSummary} onRefresh={vi.fn()} />)
    expect(screen.getByText('Gearbox')).toBeDefined()
    expect(screen.getByText(/Profitable Picks \(1\)/)).toBeDefined()
  })
})
