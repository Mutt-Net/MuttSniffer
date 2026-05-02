export function marginColour(pct: number | null): string {
  if (pct === null) return '#8E8E93'
  const clamped = Math.max(0, Math.min(100, pct))
  const hue = clamped * 1.2
  return `hsl(${hue}, 80%, 45%)`
}

export function formatMargin(cash: number | null, pct: number | null): string {
  if (cash === null || pct === null) return '—'
  return `£${cash.toFixed(2)} / ${pct.toFixed(1)}%`
}
