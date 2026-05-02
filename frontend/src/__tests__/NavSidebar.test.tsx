import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import NavSidebar from '../components/NavSidebar'

describe('NavSidebar', () => {
  it('renders all nav items', () => {
    render(<NavSidebar activeView="dashboard" onNavigate={vi.fn()} />)
    expect(screen.getByText('Dashboard')).toBeDefined()
    expect(screen.getByText('Cars')).toBeDefined()
    expect(screen.getByText('Parts')).toBeDefined()
  })

  it('calls onNavigate when item clicked', () => {
    const nav = vi.fn()
    render(<NavSidebar activeView="dashboard" onNavigate={nav} />)
    fireEvent.click(screen.getByText('Cars'))
    expect(nav).toHaveBeenCalledWith('cars')
  })
})
