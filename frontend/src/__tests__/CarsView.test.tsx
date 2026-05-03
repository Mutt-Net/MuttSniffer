import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import CarsView from '../views/CarsView'

const mockCars = [
  { id: 1, car_id: 'A123', title: '2018 VW GOLF', details: 'Manual',
    url: 'http://x', fresh: true, is_vag: true, first_seen: '2026-05-02T10:00:00', removed_at: null },
]

describe('CarsView', () => {
  it('renders car list', () => {
    render(<CarsView cars={mockCars} onSelectCar={vi.fn()} />)
    expect(screen.getByText('2018 VW GOLF')).toBeDefined()
  })
  it('calls onSelectCar on click', () => {
    const onSelect = vi.fn()
    render(<CarsView cars={mockCars} onSelectCar={onSelect} />)
    fireEvent.click(screen.getByText('2018 VW GOLF'))
    expect(onSelect).toHaveBeenCalledWith(1)
  })
})
