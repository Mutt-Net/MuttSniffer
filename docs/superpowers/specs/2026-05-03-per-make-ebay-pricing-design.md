# Per-Make eBay Pricing Design

**Goal:** Fix inaccurate margin calculations by storing eBay price snapshots per make, scraping only makes currently in stock, and tracking when cars leave the yard.

**Architecture:** Add `removed_at` to `Car` and `make` to `EbayPriceSnapshot`. The U-Pick-It poller marks removed cars automatically on each run. The eBay scraper queries distinct makes from active cars only, storing per-make snapshots. Picks and margin lookups use `(part_id, make)` with fallback to generic `(part_id, NULL)`.

**Tech Stack:** Flask 3.0, SQLAlchemy, pytest, React 18 TypeScript (minimal frontend change).

---

## Data Model

### `Car`
Add column:
- `removed_at: DateTime, nullable` — set when car no longer appears in U-Pick-It listing. `NULL` = still in yard.

`to_dict()` includes `removed_at` (ISO string or `null`).

### `EbayPriceSnapshot`
Add column:
- `make: String(50), nullable` — e.g. `"VOLKSWAGEN"`, `"FORD"`. `NULL` = legacy/generic snapshot, kept as fallback.

---

## U-Pick-It Poller (`backend/routes/internal.py`)

After persisting new arrivals, compare fetched `car_id` set against all active cars in DB (`removed_at IS NULL`). Any active car not present in the current fetch gets `removed_at = datetime.utcnow()`.

No Telegram alert on removal — listings churn frequently and noise would be high.

---

## eBay Scraper (`backend/scrapers/ebay.py` + `backend/routes/internal.py`)

### Make extraction
Extract make as first word of `car.title`:
```python
def _extract_make(title: str) -> str:
    return title.strip().split()[0].upper()
```

### Query building
`scrape_sold_prices(query)` is unchanged. The caller constructs:
```python
f"{make} {part.ebay_query}"
```

### Scrape endpoint changes
`POST /api/internal/scrape-ebay`:
1. Get distinct makes from active cars: `Car.query.filter(Car.removed_at.is_(None)).all()` → `{_extract_make(c.title) for c in cars}`
2. For each make × part: call `scrape_sold_prices(f"{make} {part.ebay_query}")`, store `EbayPriceSnapshot(part_id=p.id, make=make, ...)`
3. Keep 2s delay between requests (now between each make×part call)
4. Return `{"parts_updated": n}` where n = successful snapshots stored

### Part `ebay_query` cleanup (seeder)
Strip make-specific prefixes. Updated queries:

| Part | Old query | New query |
|------|-----------|-----------|
| Headlamp | `VAG VW Audi headlamp headlight` | `headlamp headlight` |
| Rear Lamp (bulb) | `VAG VW Audi rear tail lamp bulb type` | `rear tail lamp bulb` |
| Rear Lamp (LED) | `VAG VW Audi LED rear tail light` | `LED rear tail light` |
| Factory Head Unit | `VW Audi factory radio head unit stereo` | `factory radio head unit stereo` |
| Front Seat (fabric) | `VW Audi front seat fabric drivers passenger` | `front seat fabric` |
| Door Card | `VW Audi door card panel trim interior` | `door card panel trim` |
| Throttle Body | `VW Audi Seat throttle body 1.6 2.0 TDI` | `throttle body` |
| MAF Sensor | `VW Audi mass air flow sensor MAF` | `mass air flow sensor MAF` |
| Tow Bar | `VW Audi Seat tow bar towing hitch` | `tow bar towing hitch` |
| Steering Wheel | `VW Audi Seat Skoda steering wheel` | `steering wheel` |
| Coilpack | `VW Audi coilpack ignition coil` | `coilpack ignition coil` |
| Front Wing | `VW Audi Seat front wing panel fender` | `front wing panel fender` |
| Gearbox (manual) | `VW Audi manual gearbox transmission 5 speed 6 speed` | `manual gearbox transmission` |

Seeder `seed_parts()` remains idempotent (skips if parts exist). A separate `update_part_queries()` function in `backend/seeder.py` patches `ebay_query` on all existing rows unconditionally. It is called from `run.py` alongside `seed_parts()` on startup.

---

## Picks + Summary (`backend/routes/dashboard.py`)

### Snapshot lookup
Build a lookup dict keyed by `(part_id, make)` and `(part_id, None)` for fallback:
```python
snaps = EbayPriceSnapshot.query.order_by(EbayPriceSnapshot.scraped_at.desc()).all()
snap_map: dict[tuple, EbayPriceSnapshot] = {}
for s in reversed(snaps):  # reversed so latest wins
    snap_map[(s.part_id, s.make)] = s
    if s.make is None:
        snap_map[(s.part_id, None)] = s
```

Lookup per car×part:
```python
make = _extract_make(car.title)
snap = snap_map.get((part.id, make)) or snap_map.get((part.id, None))
```

### Active-only filter
Picks iterate only `Car.query.filter(Car.removed_at.is_(None)).all()`.

### Summary `total_cars`
Count active cars only: `Car.query.filter(Car.removed_at.is_(None)).count()`.

---

## Cars Route (`backend/routes/cars.py`)

`GET /api/cars` returns all cars (active and removed) — UI can distinguish via `removed_at`. No filter applied server-side; the frontend already has filtering controls.

---

## Frontend

`frontend/src/types.ts`: add `removed_at: string | null` to `Car` interface.

`frontend/src/views/CarsView.tsx`: cars with `removed_at` set display a "Gone" badge (grey pill, same style as `freshBadge`/`vagBadge`) and are visually dimmed.

No other frontend changes required.

---

## Testing

- `Car.removed_at` set correctly when car leaves listing
- Cars present in both fetch and DB are not marked removed
- eBay scraper stores snapshot with correct `make` field
- Picks use make-specific snapshot when available
- Picks fall back to generic snapshot when no make-specific exists
- Picks exclude removed cars
- `total_cars` in summary counts active cars only
