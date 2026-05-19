export type View = 'dashboard' | 'cars' | 'car-detail' | 'parts'

export interface Car {
  id: number
  car_id: string
  title: string
  details: string
  url: string
  fresh: boolean
  is_vag: boolean
  first_seen: string
  removed_at: string | null
}

export interface Part {
  id: number
  name: string
  category: string
  pull_price: number
  ebay_query: string
  applicable_makes: string[]
  applicable_models: string[]
  created_at: string
}

export interface EbayPriceSnapshot {
  id: number
  part_id: number
  avg_sold_price: number
  sample_count: number
  scraped_at: string
}

export interface PartWithMargin extends Part {
  ebay_avg: number | null
  margin_cash: number | null
  margin_pct: number | null
  last_scraped: string | null
  recent_snapshots: EbayPriceSnapshot[]
}

export interface CarDetail extends Car {
  parts: PartWithMargin[]
}

export interface Summary {
  total_cars: number
  avg_margin_pct: number | null
  last_upickit_poll: string | null
  last_ebay_scrape: string | null
}

// Canonical MuttDash dashboard contract (see MuttDash/frontend/src/types.ts)
export interface Alert {
  title: string
  detail: string
  severity: 'urgent' | 'critical' | 'info'
}

export interface RecentItem {
  tool: string
  text: string
  timestamp: string
}

export interface UpcomingItem {
  title: string
  date: string
}

export interface DashboardSummary {
  alerts: Alert[]
  recent: RecentItem[]
  upcoming: UpcomingItem[]
}

// Rich pick data for the standalone MuttSniffer UI (GET /api/picks)
export interface DashboardPick {
  car_id: number
  car_title: string
  part_id: number
  part_name: string
  pull_price: number
  ebay_avg: number
  margin_cash: number
  margin_pct: number
}
