# Dashboard Profitable Picks Implementation Plan

**Goal:** Surface all profitable car×part combinations on the dashboard, ranked by cash margin, so yard visits are targeted and efficient.

**Architecture:** Extend `/api/dashboard-summary` with a `picks` array computed server-side. The frontend replaces the current generic "Top Parts by Margin" section with a "Profitable Picks" section that lists every positive-margin car×part pair, colour-coded by margin percentage.

**Tech Stack:** Flask/SQLAlchemy (backend), React 18 + TypeScript + CSS Modules (frontend), existing `marginColour()` utility.

---

## Backend

`backend/routes/dashboard.py` — extend `dashboard_summary()`:

- Iterate all cars in DB.
- For each car, get applicable parts via `_parts_for_car()` logic (already exists in `cars.py` — extract to a shared helper or duplicate inline).
- For each part, fetch latest `EbayPriceSnapshot`.
- Compute `calculate_margin(pull_price, ebay_avg)`.
- Keep only entries where `margin_cash > 0`.
- Sort descending by `margin_cash`.
- Return as `picks` list in the existing response envelope.

Each pick object:
```json
{
  "car_id": 1,
  "car_title": "VOLKSWAGEN GOLF 2006",
  "part_id": 3,
  "part_name": "Gearbox (manual)",
  "pull_price": 66.00,
  "ebay_avg": 395.97,
  "margin_cash": 329.97,
  "margin_pct": 499.9
}
```

No new endpoint. No new model. One additional query loop in an existing route.

## Frontend

`frontend/src/views/DashboardView.tsx`:

- Remove the existing "Top Parts by Margin" section.
- Add "Profitable Picks" section rendering `dashboard.picks`.
- Each row: `[part_name] on [car_title] — £[margin_cash] / [margin_pct]%`
- Left-border or text colour driven by `marginColour(margin_pct)` from `margin.ts`.

`frontend/src/types.ts`:

- Add `Pick` interface.
- Add `picks: Pick[]` to `DashboardSummary`.

`frontend/src/views/DashboardView.module.css`:

- Add `.pickRow` style with dynamic colour applied via inline style.

## Testing

- Unit test: `dashboard_summary` returns only positive-margin picks, sorted correctly.
- Unit test: zero eBay data → `picks` is empty list (no crash).
