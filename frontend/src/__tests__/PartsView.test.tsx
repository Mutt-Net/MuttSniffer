import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import PartsView from '../views/PartsView'

const mockParts = [
  { id: 1, name: 'Headlamp', category: 'Lighting', pull_price: 28, ebay_query: '',
    applicable_makes: [], applicable_models: [], created_at: '', recent_snapshots: [],
    ebay_avg: 47, margin_cash: 19, margin_pct: 67.9, last_scraped: '2026-05-02T09:00:00' },
  { id: 2, name: 'MAF Sensor', category: 'Electronics', pull_price: 11, ebay_query: '',
    applicable_makes: [], applicable_models: [], created_at: '', recent_snapshots: [],
    ebay_avg: null, margin_cash: null, margin_pct: null, last_scraped: null },
]

describe('PartsView', () => {
  it('renders all parts', () => {
    render(<PartsView parts={mockParts} onRefreshPart={vi.fn()} />)
    expect(screen.getByText('Headlamp')).toBeDefined()
    expect(screen.getByText('MAF Sensor')).toBeDefined()
  })
  it('filters by category', () => {
    render(<PartsView parts={mockParts} onRefreshPart={vi.fn()} />)
    fireEvent.change(screen.getByRole('combobox'), { target: { value: 'Electronics' } })
    expect(screen.queryByText('Headlamp')).toBeNull()
    expect(screen.getByText('MAF Sensor')).toBeDefined()
  })
})
