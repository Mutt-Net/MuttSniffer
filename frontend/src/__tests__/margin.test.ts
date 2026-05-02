import { describe, it, expect } from 'vitest'
import { marginColour, formatMargin } from '../margin'

describe('marginColour', () => {
  it('returns red at 0%', () => {
    expect(marginColour(0)).toBe('hsl(0, 80%, 45%)')
  })
  it('returns green at 100%', () => {
    expect(marginColour(100)).toBe('hsl(120, 80%, 45%)')
  })
  it('clamps above 100%', () => {
    expect(marginColour(200)).toBe('hsl(120, 80%, 45%)')
  })
  it('clamps below 0%', () => {
    expect(marginColour(-50)).toBe('hsl(0, 80%, 45%)')
  })
  it('returns grey for null', () => {
    expect(marginColour(null)).toBe('#8E8E93')
  })
  it('interpolates at 50%', () => {
    expect(marginColour(50)).toBe('hsl(60, 80%, 45%)')
  })
})

describe('formatMargin', () => {
  it('formats cash and percent', () => {
    expect(formatMargin(19, 67.9)).toBe('£19.00 / 67.9%')
  })
  it('returns dash for null', () => {
    expect(formatMargin(null, null)).toBe('—')
  })
})
