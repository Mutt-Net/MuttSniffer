# Dashboard Profitable Picks Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the generic "Top Parts by Margin" section on the dashboard with a ranked list of every profitable car×part combination so yard visits are targeted and efficient.

**Architecture:** Extend `dashboard_summary()` in `backend/routes/dashboard.py` to compute a `picks` list (all car×part pairs with `margin_cash > 0`, sorted descending). Remove `upcoming` from the response. Update TypeScript types and replace the frontend section accordingly.

**Tech Stack:** Flask 3.0, SQLAlchemy, React 18, TypeScript, CSS Modules, existing `marginColour()` utility in `margin.ts`.

---

## File Map

| File | Change |
|------|--------|
| `backend/routes/dashboard.py` | Replace `part_margins`/`upcoming` with `picks` loop |
| `tests/test_routes_dashboard.py` | Update existing tests; add picks tests |
| `frontend/src/types.ts` | Add `DashboardPick`; replace `upcoming` with `picks` in `DashboardSummary` |
| `frontend/src/views/DashboardView.tsx` | Replace "Top Parts by Margin" section with "Profitable Picks"; import `marginColour` |
| `frontend/src/views/DashboardView.module.css` | Add `.pickRow`, `.pickLabel`, `.pickCar`, `.pickMargin` |

---

### Task 1: Backend — replace `upcoming` with `picks`

**Files:**
- Modify: `backend/routes/dashboard.py`
- Modify: `tests/test_routes_dashboard.py`

- [ ] **Step 1: Update existing tests to expect `picks` instead of `upcoming`**

Replace the entire contents of `tests/test_routes_dashboard.py` with:

```python
from datetime import datetime, timedelta
from backend.models import Car, Part, EbayPriceSnapshot
from backend.extensions import db


def test_dashboard_empty(client):
    data = client.get('/api/dashboard-summary').get_json()
    assert data['alerts'] == []
    assert data['recent'] == []
    assert data['picks'] == []


def test_dashboard_recent_vag_car_creates_urgent_alert(client, app):
    with app.app_context():
        db.session.add(Car(car_id='A1', title='VOLKSWAGEN GOLF 2018',
                           details='', url='http://x', fresh=True, is_vag=True,
                           first_seen=datetime.utcnow()))
        db.session.commit()
    data = client.get('/api/dashboard-summary').get_json()
    urgent = [a for a in data['alerts'] if a['severity'] == 'urgent']
    assert len(urgent) == 1


def test_dashboard_old_car_no_alert(client, app):
    with app.app_context():
        db.session.add(Car(car_id='A1', title='VOLKSWAGEN GOLF', details='',
                           url='http://x', fresh=False, is_vag=True,
                           first_seen=datetime.utcnow() - timedelta(hours=25)))
        db.session.commit()
    data = client.get('/api/dashboard-summary').get_json()
    assert data['alerts'] == []


def test_dashboard_picks_positive_margin_only(client, app):
    with app.app_context():
        car = Car(car_id='A1', title='VOLKSWAGEN GOLF 2018', details='',
                  url='http://x', fresh=False, is_vag=True,
                  first_seen=datetime.utcnow())
        db.session.add(car)
        profitable = Part(name='Gearbox', category='Drivetrain', pull_price=66.00,
                          ebay_query='vw gearbox', applicable_makes=[], applicable_models=[])
        loss = Part(name='Rear Lamp', category='Lighting', pull_price=33.00,
                    ebay_query='vw rear lamp', applicable_makes=[], applicable_models=[])
        db.session.add_all([profitable, loss])
        db.session.commit()
        db.session.add(EbayPriceSnapshot(part_id=profitable.id, avg_sold_price=396.00,
                                          sample_count=5, scraped_at=datetime.utcnow()))
        db.session.add(EbayPriceSnapshot(part_id=loss.id, avg_sold_price=10.00,
                                          sample_count=3, scraped_at=datetime.utcnow()))
        db.session.commit()
    data = client.get('/api/dashboard-summary').get_json()
    assert len(data['picks']) == 1
    assert data['picks'][0]['part_name'] == 'Gearbox'
    assert data['picks'][0]['margin_cash'] == 330.0


def test_dashboard_picks_sorted_by_margin_cash(client, app):
    with app.app_context():
        car = Car(car_id='A1', title='FORD FOCUS 2010', details='',
                  url='http://x', fresh=False, is_vag=False,
                  first_seen=datetime.utcnow())
        db.session.add(car)
        p1 = Part(name='Headlamp', category='Lighting', pull_price=28.00,
                  ebay_query='headlamp', applicable_makes=[], applicable_models=[])
        p2 = Part(name='Gearbox', category='Drivetrain', pull_price=66.00,
                  ebay_query='gearbox', applicable_makes=[], applicable_models=[])
        db.session.add_all([p1, p2])
        db.session.commit()
        db.session.add(EbayPriceSnapshot(part_id=p1.id, avg_sold_price=55.00,
                                          sample_count=5, scraped_at=datetime.utcnow()))
        db.session.add(EbayPriceSnapshot(part_id=p2.id, avg_sold_price=396.00,
                                          sample_count=5, scraped_at=datetime.utcnow()))
        db.session.commit()
    data = client.get('/api/dashboard-summary').get_json()
    margins = [p['margin_cash'] for p in data['picks']]
    assert margins == sorted(margins, reverse=True)


def test_dashboard_picks_empty_when_no_ebay_data(client, app):
    with app.app_context():
        car = Car(car_id='A1', title='FORD FOCUS 2010', details='',
                  url='http://x', fresh=False, is_vag=False,
                  first_seen=datetime.utcnow())
        db.session.add(car)
        p = Part(name='Headlamp', category='Lighting', pull_price=28.00,
                 ebay_query='headlamp', applicable_makes=[], applicable_models=[])
        db.session.add(p)
        db.session.commit()
    data = client.get('/api/dashboard-summary').get_json()
    assert data['picks'] == []
```

- [ ] **Step 2: Run tests to verify they fail**

```
cd Z:/H/Coding/MuttCode/Python/MuttSniffer
python -m pytest tests/test_routes_dashboard.py -v
```

Expected: multiple FAILs — `KeyError: 'picks'`, `AssertionError` on `upcoming`.

- [ ] **Step 3: Replace the backend implementation**

Replace the entire contents of `backend/routes/dashboard.py` with:

```python
from flask import Blueprint, jsonify
from datetime import datetime, timedelta
from backend.models import Car, Part, EbayPriceSnapshot
from backend.margin import calculate_margin

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.get('/dashboard-summary')
def dashboard_summary():
    cutoff = datetime.utcnow() - timedelta(hours=24)
    recent_new = Car.query.filter(Car.first_seen >= cutoff).order_by(Car.first_seen.desc()).all()

    alerts = [{'message': f"New VAG at U-Pick-It: {c.title}", 'severity': 'urgent'}
              for c in recent_new if c.is_vag]

    for car in [c for c in recent_new if c.is_vag]:
        title = car.title.upper()
        for part in Part.query.all():
            makes = part.applicable_makes or []
            models = part.applicable_models or []
            if makes and not any(m in title for m in makes):
                continue
            if models and not any(m in title for m in models):
                continue
            snap = (EbayPriceSnapshot.query.filter_by(part_id=part.id)
                    .order_by(EbayPriceSnapshot.scraped_at.desc()).first())
            if snap:
                m = calculate_margin(float(part.pull_price), float(snap.avg_sold_price))
                if m['cash'] > 20:
                    alerts.append({
                        'message': f"{part.name} on {car.title}: £{m['cash']:.2f} margin",
                        'severity': 'info',
                    })

    recent_all = Car.query.order_by(Car.first_seen.desc()).limit(5).all()

    picks = []
    all_parts = Part.query.all()
    part_snaps = {
        p.id: (EbayPriceSnapshot.query.filter_by(part_id=p.id)
               .order_by(EbayPriceSnapshot.scraped_at.desc()).first())
        for p in all_parts
    }
    for car in Car.query.all():
        title = car.title.upper()
        for part in all_parts:
            makes = part.applicable_makes or []
            models = part.applicable_models or []
            if makes and not any(m in title for m in makes):
                continue
            if models and not any(m in title for m in models):
                continue
            snap = part_snaps.get(part.id)
            if not snap:
                continue
            m = calculate_margin(float(part.pull_price), float(snap.avg_sold_price))
            if m['cash'] > 0:
                picks.append({
                    'car_id': car.id,
                    'car_title': car.title,
                    'part_id': part.id,
                    'part_name': part.name,
                    'pull_price': float(part.pull_price),
                    'ebay_avg': float(snap.avg_sold_price),
                    'margin_cash': m['cash'],
                    'margin_pct': m['pct'],
                })
    picks.sort(key=lambda x: x['margin_cash'], reverse=True)

    return jsonify({
        'alerts': alerts,
        'recent': [c.to_dict() for c in recent_all],
        'picks': picks,
    })
```

- [ ] **Step 4: Run tests to verify they pass**

```
python -m pytest tests/test_routes_dashboard.py -v
```

Expected: all 6 PASS.

- [ ] **Step 5: Run full test suite to check for regressions**

```
python -m pytest -v
```

Expected: all tests PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/routes/dashboard.py tests/test_routes_dashboard.py
git commit -m "feat: replace upcoming with profitable picks on dashboard

-MuttNET-"
```

---

### Task 2: Frontend — Profitable Picks section

**Files:**
- Modify: `frontend/src/types.ts`
- Modify: `frontend/src/views/DashboardView.tsx`
- Modify: `frontend/src/views/DashboardView.module.css`

- [ ] **Step 1: Update TypeScript types**

In `frontend/src/types.ts`, add the `DashboardPick` interface and update `DashboardSummary`. Replace the file contents with:

```typescript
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

export interface Alert {
  message: string
  severity: 'urgent' | 'critical' | 'info'
}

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

export interface DashboardSummary {
  alerts: Alert[]
  recent: Car[]
  picks: DashboardPick[]
}
```

- [ ] **Step 2: Update DashboardView component**

Replace the entire contents of `frontend/src/views/DashboardView.tsx` with:

```tsx
import type { DashboardSummary, Summary } from '../types'
import { marginColour } from '../margin'
import styles from './DashboardView.module.css'

interface Props {
  dashboard: DashboardSummary
  summary: Summary
  onRefresh: () => void
}

export default function DashboardView({ dashboard, summary, onRefresh }: Props) {
  return (
    <div className={styles.view}>
      <div className={styles.header}>
        <h1>Dashboard</h1>
        <button className={styles.refreshBtn} onClick={onRefresh}>Refresh Prices</button>
      </div>

      <div className={styles.stats}>
        <div className={styles.statCard}>
          <div className={styles.statValue}>{summary.total_cars}</div>
          <div className={styles.statLabel}>Cars Seen</div>
        </div>
        {summary.avg_margin_pct !== null && (
          <div className={styles.statCard}>
            <div className={styles.statValue}>{summary.avg_margin_pct.toFixed(1)}%</div>
            <div className={styles.statLabel}>Avg Margin</div>
          </div>
        )}
        <div className={styles.statCard}>
          <div className={styles.statValue}>{dashboard.picks.length}</div>
          <div className={styles.statLabel}>Profitable Picks</div>
        </div>
      </div>

      {dashboard.alerts.length > 0 && (
        <section className={styles.section}>
          <h2>Alerts</h2>
          {dashboard.alerts.map((a, i) => (
            <div key={i} className={`${styles.alert} ${styles[a.severity]}`}>{a.message}</div>
          ))}
        </section>
      )}

      <section className={styles.section}>
        <h2>Recent Arrivals</h2>
        {dashboard.recent.length === 0
          ? <p className={styles.empty}>No cars seen yet.</p>
          : dashboard.recent.map(car => (
            <div key={car.id} className={styles.carRow}>
              {car.fresh && <span className={styles.freshBadge}>Fresh</span>}
              {car.is_vag && <span className={styles.vagBadge}>VAG</span>}
              <span>{car.title}</span>
            </div>
          ))}
      </section>

      {dashboard.picks.length > 0 && (
        <section className={styles.section}>
          <h2>Profitable Picks ({dashboard.picks.length})</h2>
          {dashboard.picks.map((p, i) => (
            <div key={i} className={styles.pickRow}
                 style={{ borderLeftColor: marginColour(p.margin_pct) }}>
              <span className={styles.pickLabel}>
                {p.part_name}
                <span className={styles.pickCar}> on {p.car_title}</span>
              </span>
              <span className={styles.pickMargin}
                    style={{ color: marginColour(p.margin_pct) }}>
                £{p.margin_cash.toFixed(2)} / {p.margin_pct.toFixed(1)}%
              </span>
            </div>
          ))}
        </section>
      )}
    </div>
  )
}
```

- [ ] **Step 3: Add pick styles to CSS**

Replace the entire contents of `frontend/src/views/DashboardView.module.css` with:

```css
.view { padding: 32px; flex: 1; overflow-y: auto; }
.header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }
.header h1 { color: #FFFFFF; font-size: 24px; margin: 0; }
.refreshBtn { background: #0A84FF; color: #fff; border: none; border-radius: 10px;
  padding: 8px 16px; cursor: pointer; font-size: 13px; }
.stats { display: flex; gap: 16px; margin-bottom: 32px; }
.statCard { background: #1C1C1E; border-radius: 12px; padding: 20px 24px; min-width: 120px; }
.statValue { color: #FFFFFF; font-size: 28px; font-weight: 700; }
.statLabel { color: #8E8E93; font-size: 12px; margin-top: 4px; }
.section { margin-bottom: 32px; }
.section h2 { color: #8E8E93; font-size: 13px; text-transform: uppercase;
  letter-spacing: 1px; margin: 0 0 12px; }
.alert { padding: 12px 16px; border-radius: 10px; margin-bottom: 8px; font-size: 14px; }
.urgent { background: rgba(255, 69, 58, 0.15); color: #FF453A; }
.info { background: rgba(10, 132, 255, 0.1); color: #0A84FF; }
.carRow { display: flex; align-items: center; gap: 10px; padding: 10px 0;
  border-bottom: 1px solid #2C2C2E; color: #FFFFFF; font-size: 14px; }
.freshBadge { background: #30D158; color: #000; font-size: 11px; font-weight: 700;
  padding: 2px 8px; border-radius: 10px; }
.vagBadge { background: #0A84FF; color: #fff; font-size: 11px; font-weight: 700;
  padding: 2px 8px; border-radius: 10px; }
.pickRow { display: flex; justify-content: space-between; align-items: center;
  padding: 10px 12px; border-bottom: 1px solid #2C2C2E;
  border-left: 3px solid transparent; }
.pickLabel { color: #FFFFFF; font-size: 14px; }
.pickCar { color: #8E8E93; font-size: 12px; }
.pickMargin { font-size: 14px; font-weight: 600; flex-shrink: 0; margin-left: 16px; }
.empty { color: #8E8E93; font-size: 14px; }
```

- [ ] **Step 4: Build the frontend**

```
cd Z:/H/Coding/MuttCode/Python/MuttSniffer/frontend
npm run build
```

Expected: output in `frontend/dist/`, no TypeScript errors.

- [ ] **Step 5: Verify the running server reflects the changes**

```
curl http://localhost:5002/api/dashboard-summary
```

Expected: JSON with `picks` array (not `upcoming`), entries have `car_title`, `part_name`, `margin_cash` fields.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/types.ts frontend/src/views/DashboardView.tsx frontend/src/views/DashboardView.module.css frontend/dist
git commit -m "feat: add profitable picks section to dashboard UI

-MuttNET-"
```
