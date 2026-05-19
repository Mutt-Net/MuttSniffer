import type {
  Car, CarDetail, DashboardPick, DashboardSummary, EbayPriceSnapshot,
  PartWithMargin, Summary
} from './types'

const BASE = '/api'

async function get<T>(path: string): Promise<T> {
  const r = await fetch(`${BASE}${path}`)
  if (!r.ok) throw new Error(`API error ${r.status}`)
  return r.json()
}

async function post<T>(path: string): Promise<T> {
  const r = await fetch(`${BASE}${path}`, { method: 'POST' })
  if (!r.ok) throw new Error(`API error ${r.status}`)
  return r.json()
}

export const api = {
  dashboardSummary: () => get<DashboardSummary>('/dashboard-summary'),
  picks: () => get<DashboardPick[]>('/picks'),
  summary: () => get<Summary>('/summary'),
  cars: () => get<Car[]>('/cars'),
  carDetail: (id: number) => get<CarDetail>(`/cars/${id}`),
  parts: () => get<PartWithMargin[]>('/parts'),
  partDetail: (id: number) =>
    get<{ part: PartWithMargin; history: EbayPriceSnapshot[] }>(`/parts/${id}`),
  refreshPart: (id: number) => post<PartWithMargin>(`/parts/${id}/refresh`),
}
