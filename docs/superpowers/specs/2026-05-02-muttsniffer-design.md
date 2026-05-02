# MuttSniffer — Design Spec
**Date:** 2026-05-02
**Status:** Approved
**Stack:** React/TypeScript (Vite) + Flask/Python + PostgreSQL
**Access:** Local network (home); remote access deferred

---

## Overview

MuttSniffer is the scraper orchestrator service for MuttNET. It monitors U-Pick-It (upickit.co.uk) for new VAG (VW/Audi/Seat/Skoda) vehicles arriving in the yard, scrapes eBay UK completed listings to maintain a live parts price guide, and surfaces per-car flip margin calculations via a React dashboard. Alerts and high-margin opportunities are fed to MuttDash via the standard `/api/dashboard-summary` contract.

The eBay scraping approach is used rather than the eBay API (no developer account required). Facebook Marketplace is out of scope for this version.

---

## Architecture

Standalone Flask service on port 5002. PostgreSQL database. React/TypeScript SPA (Vite) served as static files by Flask in production. Dev proxy routes `/api/*` to Flask on port 5002.

Three processing components run as standalone scheduled scripts (cron/Windows Task Scheduler), posting to internal Flask endpoints rather than importing app code:

- **U-Pick-It poller** — checks upickit.co.uk for new VAG arrivals, persists to DB, sends Telegram alerts
- **eBay price scraper** — searches eBay UK completed listings per part, stores price snapshots

The Flask API serves the React SPA and exposes REST endpoints for the frontend plus the MuttDash summary contract.

**Port allocation:**
| Service | Port |
|---|---|
| MuttDash | 5000 |
| MuttMotor | 5001 |
| MuttSniffer | 5002 |
| MuttBooks | 5003 |

**Project root:** `\\ARDOUGNE\Data\H\Coding\MuttCode\Python\MuttSniffer`

---

## Data Models

### Car
| Field | Type | Notes |
|---|---|---|
| id | Integer PK | |
| car_id | String(20) | unique — e.g. "A123456" from URL path |
| title | String(300) | full listing title |
| details | String(500) | engine/transmission text |
| url | String(300) | full URL to car detail page |
| fresh | Boolean | was marked "Fresh!" when first seen |
| first_seen | DateTime | |

### Part
| Field | Type | Notes |
|---|---|---|
| id | Integer PK | |
| name | String(200) | e.g. "Headlamp" |
| category | String(100) | Lighting / Electronics / Interior / Drivetrain / Body |
| pull_price | Numeric(8,2) | U-Pick-It pull price £ |
| ebay_query | String(300) | eBay search string, e.g. "VW Golf headlamp" |
| applicable_makes | JSON | list of makes this part applies to; empty = all VAG makes |
| applicable_models | JSON | list of models this part applies to; empty = all models of matched make |
| created_at | DateTime | |

### EbayPriceSnapshot
| Field | Type | Notes |
|---|---|---|
| id | Integer PK | |
| part_id | FK → Part | |
| avg_sold_price | Numeric(8,2) | average of last N sold listing prices |
| sample_count | Integer | number of sold listings sampled |
| scraped_at | DateTime | |

Per-car margin view: filter parts where `applicable_makes` contains the car's make (or is empty) and `applicable_models` contains the car's model (or is empty). No junction table required.

Parts are pre-seeded on first run from the U-Pick-It price list (`PRICE_REFERENCE` in the existing watcher), with eBay query strings defined per part.

---

## API Endpoints

### MuttDash Contract
```
GET /api/dashboard-summary
```
Response:
- `alerts`: cars with `first_seen` within the last 24h → severity `urgent`; of those, parts with >£20 margin → severity `info`
- `recent`: last 5 car arrivals
- `upcoming`: top 5 parts by current margin (latest eBay avg minus pull price)

### Cars
```
GET /api/cars              — list all seen cars, most recent first
GET /api/cars/<id>         — car detail + applicable parts with current margins
```

### Parts
```
GET  /api/parts             — full catalogue with latest eBay price + margin per part
GET  /api/parts/<id>        — part detail + full price snapshot history
POST /api/parts/<id>/refresh — trigger immediate eBay scrape for this part
```

### Summary
```
GET /api/summary            — total cars seen, avg margin across all parts, last scrape timestamp
```

### Internal (called by scheduled scripts)
```
POST /api/internal/poll-upickit   — run U-Pick-It check, persist new cars, send Telegram alerts
POST /api/internal/scrape-ebay    — refresh eBay prices for all parts
```

Internal endpoints are unauthenticated but only bound to localhost. Scheduled scripts `POST` to `http://localhost:5002/api/internal/...`.

---

## eBay Scraping

Scrapes eBay UK completed/sold listings:

```
https://www.ebay.co.uk/sch/i.html?_nkw=<query>&LH_Sold=1&LH_Complete=1&_sop=13
```

- `LH_Sold=1&LH_Complete=1` — completed sold listings only
- `_sop=13` — sort by recently ended

Extracts sold prices from listing cards, takes the average of up to 10 results. Stores as an `EbayPriceSnapshot`. The scraper uses `requests` + `BeautifulSoup` with realistic browser headers (same approach as the U-Pick-It scraper).

A scrape run refreshes all parts sequentially with a 2-second delay between requests to avoid rate limiting.

---

## Margin Calculation

```
margin_cash = latest_ebay_avg - pull_price
margin_pct  = (margin_cash / pull_price) * 100
```

Both values are displayed: e.g. **£19 / 68%**

Margin colour is a continuous `hsl()` gradient keyed to percentage:
- 0% → red (hsl 0°)
- 100%+ → green (hsl 120°)
- Intermediate values interpolate linearly: `hue = clamp(margin_pct, 0, 100) * 1.2`

Negative margins (pull price exceeds eBay avg) are shown in red with a minus sign.

---

## Frontend Views

Single-page React/TypeScript app (Vite). Four views via state-based routing (no react-router — matches MuttDash pattern).

| View | Content |
|---|---|
| Dashboard | Recent car arrivals feed; top 5 parts by margin; last scrape timestamp; "Refresh prices" button |
| Cars | List of all seen cars, newest first; fresh badge; click to open Car Detail |
| Car Detail | Car info header; table of applicable parts with pull price, eBay avg, cash margin, % margin (gradient colour); "Refresh" button per part |
| Parts Catalogue | Full parts table; sortable by margin %; category filter; last 3 eBay price snapshots as trend indicator |

---

## Visual Design

Matches MuttNET design language:

| Token | Value |
|---|---|
| Background | `#1A0808` |
| Surface | `#1C1C1E` |
| Surface inset | `#2C1010` |
| Divider | `#2C2C2E` |
| Primary text | `#FFFFFF` |
| Secondary text | `#8E8E93` |
| MuttSniffer accent | `#0A84FF` |
| Urgent | `#FF453A` |
| Margin gradient | hsl(0°–120°) continuous by % |

Border radius: 12px cards, 10px tiles/rows.

---

## Error Handling

- eBay scrape failure → log error, skip that part, continue to next
- U-Pick-It fetch failure → log, return without persisting; retry on next scheduled run
- All endpoints return `{"error": "..."}` JSON on failure
- Postgres connection failure → `503 Service Unavailable`
- Missing required fields → `400 Bad Request`

---

## Testing

**Backend (pytest):**
- Model constraints (car_id uniqueness)
- Part seeding logic (idempotent re-run)
- Margin calculation (cash + %, negative margin, zero pull price guard)
- eBay scraper price extraction (mocked HTML response)
- U-Pick-It poller (mocked HTML, new vs seen car logic)
- All route happy paths and error cases
- Internal endpoints persist correctly

**Frontend (Vitest + React Testing Library):**
- Per-component tests matching MuttBooks pattern
- Margin gradient colour calculation
- Car detail part table rendering
- Dashboard summary card rendering

---

## Scheduling

**Windows Task Scheduler (production):**
- U-Pick-It poll: every 30 minutes
- eBay price scrape: once daily (low priority, avoids hammering eBay)

**Linux/cron equivalent:**
```
*/30 * * * * python /path/to/MuttSniffer/scripts/poll_upickit.py
0 3  * * * python /path/to/MuttSniffer/scripts/scrape_ebay.py
```

---

## MuttDash Registration

Register in `config/tools.json` in MuttDash:
```json
{ "id": "muttsniffer", "name": "MuttSniffer", "url": "http://192.168.0.1:5002", "color": "#0A84FF" }
```
URL requires updating once deployment IP is finalised.

---

## Out of Scope (this spec)

- Facebook Marketplace scraper
- eBay API integration (developer account)
- Invoice / transaction tracking
- Multi-user / authentication
- Remote access
- Mobile-responsive layout (handled in implementation)
- Automatic part-to-model mapping inference (manual configuration in seed data)
