import { render, screen } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import CarDetailView from '../views/CarDetailView'

const mockCar = {
  id: 1, car_id: 'A123456', title: '2018 VOLKSWAGEN GOLF 1.6 TDI',
  details: 'Manual Diesel', url: 'http://x', fresh: true, is_vag: true,
  first_seen: '2026-05-02T10:00:00', removed_at: null,
  parts: [{
    id: 1, name: 'Headlamp', category: 'Lighting', pull_price: 28,
    ebay_query: '', applicable_makes: [], applicable_models: [],
    created_at: '', recent_snapshots: [],
    ebay_avg: 47, margin_cash: 19, margin_pct: 67.9,
    last_scraped: '2026-05-02T09:00:00',
  }],
}

describe('CarDetailView', () => {
  it('renders car title', () => {
    render(<CarDetailView car={mockCar} onRefreshPart={vi.fn()} onBack={vi.fn()} />)
    expect(screen.getByText('2018 VOLKSWAGEN GOLF 1.6 TDI')).toBeDefined()
  })
  it('renders part with formatted margin', () => {
    render(<CarDetailView car={mockCar} onRefreshPart={vi.fn()} onBack={vi.fn()} />)
    expect(screen.getByText('Headlamp')).toBeDefined()
    expect(screen.getByText('£19.00 / 67.9%')).toBeDefined()
  })
})
