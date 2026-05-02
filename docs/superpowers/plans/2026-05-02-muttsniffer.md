# MuttSniffer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build MuttSniffer, a Flask/PostgreSQL/React service (port 5002) that monitors U-Pick-It for new VAG cars, scrapes eBay sold prices for parts, and surfaces per-car flip margins in a dashboard.

**Architecture:** Flask app factory pattern with PostgreSQL (SQLite for tests). Two scheduled scripts POST to internal Flask endpoints that do scraping and persistence. React/TypeScript SPA (Vite) served as static files in production; dev proxy routes `/api/*` to Flask on port 5002.

**Tech Stack:** Python 3.11+, Flask 3.0, SQLAlchemy, psycopg2-binary, requests, BeautifulSoup4, python-dotenv, waitress, pytest, React 18, TypeScript, Vite, Vitest, React Testing Library

---

## File Map

```
backend/
  __init__.py          — empty package marker
  app.py               — create_app factory
  extensions.py        — db = SQLAlchemy() singleton
  models.py            — Car, Part, EbayPriceSnapshot, ScrapeRun
  margin.py            — calculate_margin(pull, avg) → {cash, pct}
  seeder.py            — seed_parts() idempotent seed from SEED_PARTS list
  telegram.py          — send_telegram(), format_car_alert()
  scrapers/
    __init__.py        — empty
    upickit.py         — fetch_vag_cars() → list[dict]
    ebay.py            — scrape_sold_prices(query) → {avg, count} | None
  routes/
    __init__.py        — register_routes(app)
    cars.py            — /api/cars, /api/cars/<id>
    parts.py           — /api/parts, /api/parts/<id>, /api/parts/<id>/refresh
    summary.py         — /api/summary
    dashboard.py       — /api/dashboard-summary
    internal.py        — /api/internal/poll-upickit, /api/internal/scrape-ebay
tests/
  conftest.py          — app + client fixtures (SQLite in-memory)
  test_models.py
  test_margin.py
  test_seeder.py
  test_scraper_upickit.py
  test_scraper_ebay.py
  test_routes_cars.py
  test_routes_parts.py
  test_routes_summary.py
  test_routes_internal.py
  test_routes_dashboard.py
scripts/
  poll_upickit.py      — thin cron script: POST /api/internal/poll-upickit
  scrape_ebay.py       — thin cron script: POST /api/internal/scrape-ebay
run.py                 — create_app, db.create_all, seed_parts, waitress on 5002
pytest.ini
requirements.txt
.env.example
frontend/
  package.json
  vite.config.ts
  tsconfig.json
  index.html
  css-modules.d.ts
  src/
    main.tsx
    test-setup.ts
    types.ts           — all TypeScript interfaces + View type
    api.ts             — typed API client
    margin.ts          — marginColour(), formatMargin()
    App.tsx            — state routing, data fetching
    App.module.css
    components/
      NavSidebar.tsx
      NavSidebar.module.css
    views/
      DashboardView.tsx + .module.css
      CarsView.tsx + .module.css
      CarDetailView.tsx + .module.css
      PartsView.tsx + .module.css
    __tests__/
      margin.test.ts
      NavSidebar.test.tsx
      DashboardView.test.tsx
      CarsView.test.tsx
      CarDetailView.test.tsx
      PartsView.test.tsx
      App.test.tsx
```

---

### Task 1: Project Scaffold

**Files:**
- Create: `requirements.txt`
- Create: `pytest.ini`
- Create: `.env.example`
- Create: `backend/__init__.py`
- Create: `backend/extensions.py`
- Create: `backend/app.py`
- Create: `backend/routes/__init__.py`
- Create: `tests/conftest.py`
- Create: `run.py`

- [ ] **Step 1: Create directory structure**

```bash
mkdir -p backend/routes backend/scrapers tests scripts
touch backend/__init__.py backend/scrapers/__init__.py backend/routes/__init__.py
```

- [ ] **Step 2: Write requirements.txt**

```
flask>=3.0
flask-sqlalchemy>=3.1
flask-cors>=4.0
psycopg2-binary>=2.9
requests>=2.31
beautifulsoup4>=4.12
python-dotenv>=1.0
waitress>=3.0
pytest>=8.0
pytest-flask>=1.3
```

- [ ] **Step 3: Write pytest.ini**

```ini
[pytest]
testpaths = tests
pythonpath = .
```

- [ ] **Step 4: Write .env.example**

```
DATABASE_URL=postgresql://user:password@localhost:5432/muttsniffer
TELEGRAM_BOT_TOKEN=YOUR_BOT_TOKEN_HERE
TELEGRAM_CHAT_ID=YOUR_CHAT_ID_HERE
```

- [ ] **Step 5: Write backend/extensions.py**

```python
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
```

- [ ] **Step 6: Write backend/app.py**

```python
from flask import Flask
from flask_cors import CORS
import os
from backend.extensions import db


def create_app(test_config=None):
    app = Flask(__name__, static_folder='../frontend/dist', static_url_path='')
    if test_config:
        app.config.update(test_config)
    else:
        db_url = os.environ.get('DATABASE_URL')
        if not db_url:
            raise RuntimeError('DATABASE_URL environment variable is not set')
        app.config['SQLALCHEMY_DATABASE_URI'] = db_url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    CORS(app)
    db.init_app(app)
    from backend.routes import register_routes
    register_routes(app)

    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve_frontend(path):
        return app.send_static_file('index.html')

    return app
```

- [ ] **Step 7: Write backend/routes/__init__.py**

```python
def register_routes(app):
    from backend.routes.cars import cars_bp
    from backend.routes.parts import parts_bp
    from backend.routes.summary import summary_bp
    from backend.routes.dashboard import dashboard_bp
    from backend.routes.internal import internal_bp
    for bp in [cars_bp, parts_bp, summary_bp, dashboard_bp, internal_bp]:
        app.register_blueprint(bp, url_prefix='/api')
```

- [ ] **Step 8: Write tests/conftest.py**

```python
import pytest
from backend.app import create_app
from backend.extensions import db as _db


@pytest.fixture
def app():
    application = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
    })
    with application.app_context():
        _db.create_all()
        yield application
        _db.session.remove()
        _db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()
```

- [ ] **Step 9: Write run.py**

```python
from dotenv import load_dotenv
load_dotenv()
from backend.app import create_app
from backend.extensions import db
from backend.seeder import seed_parts

app = create_app()

with app.app_context():
    db.create_all()
    seed_parts()

if __name__ == '__main__':
    from waitress import serve
    serve(app, host='0.0.0.0', port=5002, threads=4)
```

- [ ] **Step 10: Install dependencies**

```bash
pip install -r requirements.txt
```

- [ ] **Step 11: Verify app factory imports cleanly**

```bash
python -c "from backend.app import create_app; print('OK')"
```

Expected: `OK`

- [ ] **Step 12: Commit**

```bash
git add requirements.txt pytest.ini .env.example backend/ tests/conftest.py run.py
git commit -m "feat: project scaffold — app factory, extensions, route registry

-MuttNET-"
```

---

### Task 2: Data Models

**Files:**
- Create: `backend/models.py`
- Create: `tests/test_models.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_models.py
import pytest
from datetime import datetime
from backend.models import Car, Part, EbayPriceSnapshot, ScrapeRun
from backend.extensions import db


def test_car_car_id_unique(app):
    with app.app_context():
        db.session.add(Car(car_id='A123456', title='VW Golf', details='',
                           url='http://x', fresh=False, first_seen=datetime.utcnow()))
        db.session.commit()
        db.session.add(Car(car_id='A123456', title='VW Polo', details='',
                           url='http://y', fresh=False, first_seen=datetime.utcnow()))
        with pytest.raises(Exception):
            db.session.commit()


def test_car_to_dict(app):
    with app.app_context():
        c = Car(car_id='A999', title='Audi A3', details='TDI',
                url='http://u', fresh=True, first_seen=datetime.utcnow())
        db.session.add(c)
        db.session.commit()
        d = c.to_dict()
        assert d['car_id'] == 'A999'
        assert d['fresh'] is True


def test_ebay_price_snapshot_to_dict(app):
    with app.app_context():
        part = Part(name='Headlamp', category='Lighting', pull_price=28.00,
                    ebay_query='vw headlamp', applicable_makes=[], applicable_models=[])
        db.session.add(part)
        db.session.commit()
        snap = EbayPriceSnapshot(part_id=part.id, avg_sold_price=45.00,
                                  sample_count=8, scraped_at=datetime.utcnow())
        db.session.add(snap)
        db.session.commit()
        d = snap.to_dict()
        assert d['avg_sold_price'] == 45.0
        assert d['sample_count'] == 8


def test_scrape_run_fields(app):
    with app.app_context():
        s = ScrapeRun(scraper='upickit', ran_at=datetime.utcnow())
        db.session.add(s)
        db.session.commit()
        assert ScrapeRun.query.filter_by(scraper='upickit').count() == 1
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_models.py -v
```

Expected: FAIL with `ModuleNotFoundError` (models not created yet)

- [ ] **Step 3: Write backend/models.py**

```python
from backend.extensions import db
from datetime import datetime


class Car(db.Model):
    __tablename__ = 'car'
    id = db.Column(db.Integer, primary_key=True)
    car_id = db.Column(db.String(20), unique=True, nullable=False)
    title = db.Column(db.String(300), nullable=False)
    details = db.Column(db.String(500), default='')
    url = db.Column(db.String(300), nullable=False)
    fresh = db.Column(db.Boolean, default=False)
    first_seen = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'car_id': self.car_id,
            'title': self.title,
            'details': self.details,
            'url': self.url,
            'fresh': self.fresh,
            'first_seen': self.first_seen.isoformat(),
        }


class Part(db.Model):
    __tablename__ = 'part'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    pull_price = db.Column(db.Numeric(8, 2), nullable=False)
    ebay_query = db.Column(db.String(300), nullable=False)
    applicable_makes = db.Column(db.JSON, default=list)
    applicable_models = db.Column(db.JSON, default=list)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category,
            'pull_price': float(self.pull_price),
            'ebay_query': self.ebay_query,
            'applicable_makes': self.applicable_makes or [],
            'applicable_models': self.applicable_models or [],
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class EbayPriceSnapshot(db.Model):
    __tablename__ = 'ebay_price_snapshot'
    id = db.Column(db.Integer, primary_key=True)
    part_id = db.Column(db.Integer, db.ForeignKey('part.id'), nullable=False)
    avg_sold_price = db.Column(db.Numeric(8, 2), nullable=False)
    sample_count = db.Column(db.Integer, nullable=False)
    scraped_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'part_id': self.part_id,
            'avg_sold_price': float(self.avg_sold_price),
            'sample_count': self.sample_count,
            'scraped_at': self.scraped_at.isoformat(),
        }


class ScrapeRun(db.Model):
    __tablename__ = 'scrape_run'
    id = db.Column(db.Integer, primary_key=True)
    scraper = db.Column(db.String(50), nullable=False)
    ran_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_models.py -v
```

Expected: 4 PASSED

- [ ] **Step 5: Commit**

```bash
git add backend/models.py tests/test_models.py
git commit -m "feat: data models — Car, Part, EbayPriceSnapshot, ScrapeRun

-MuttNET-"
```

---

### Task 3: Margin Calculation

**Files:**
- Create: `backend/margin.py`
- Create: `tests/test_margin.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_margin.py
from backend.margin import calculate_margin


def test_standard_margin():
    r = calculate_margin(28.00, 47.00)
    assert r == {'cash': 19.0, 'pct': 67.9}


def test_negative_margin():
    r = calculate_margin(28.00, 20.00)
    assert r == {'cash': -8.0, 'pct': -28.6}


def test_zero_pull_price_guard():
    r = calculate_margin(0, 50.00)
    assert r == {'cash': 50.0, 'pct': 0.0}


def test_exact_doubling():
    r = calculate_margin(10.00, 20.00)
    assert r == {'cash': 10.0, 'pct': 100.0}
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_margin.py -v
```

Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Write backend/margin.py**

```python
def calculate_margin(pull_price: float, ebay_avg: float) -> dict:
    pull = float(pull_price)
    avg = float(ebay_avg)
    if pull == 0:
        return {'cash': round(avg, 2), 'pct': 0.0}
    cash = round(avg - pull, 2)
    pct = round((cash / pull) * 100, 1)
    return {'cash': cash, 'pct': pct}
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_margin.py -v
```

Expected: 4 PASSED

- [ ] **Step 5: Commit**

```bash
git add backend/margin.py tests/test_margin.py
git commit -m "feat: margin calculation with zero-pull-price guard

-MuttNET-"
```

---

### Task 4: Part Seeder

**Files:**
- Create: `backend/seeder.py`
- Create: `tests/test_seeder.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_seeder.py
from backend.models import Part
from backend.seeder import seed_parts, SEED_PARTS


def test_seed_parts_creates_all(app):
    with app.app_context():
        seed_parts()
        assert Part.query.count() == len(SEED_PARTS)


def test_seed_parts_is_idempotent(app):
    with app.app_context():
        seed_parts()
        seed_parts()
        assert Part.query.count() == len(SEED_PARTS)


def test_seeded_parts_have_pull_prices(app):
    with app.app_context():
        seed_parts()
        assert all(float(p.pull_price) > 0 for p in Part.query.all())
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_seeder.py -v
```

Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Write backend/seeder.py**

```python
from datetime import datetime
from backend.extensions import db
from backend.models import Part

SEED_PARTS = [
    {'name': 'Headlamp', 'category': 'Lighting', 'pull_price': 28.00,
     'ebay_query': 'VAG VW Audi headlamp headlight',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Rear Lamp (bulb)', 'category': 'Lighting', 'pull_price': 28.00,
     'ebay_query': 'VAG VW Audi rear tail lamp bulb type',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Rear Lamp (LED)', 'category': 'Lighting', 'pull_price': 33.00,
     'ebay_query': 'VAG VW Audi LED rear tail light',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Factory Head Unit', 'category': 'Electronics', 'pull_price': 31.00,
     'ebay_query': 'VW Audi factory radio head unit stereo',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Front Seat (fabric)', 'category': 'Interior', 'pull_price': 41.00,
     'ebay_query': 'VW Audi front seat fabric drivers passenger',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Door Card', 'category': 'Interior', 'pull_price': 11.00,
     'ebay_query': 'VW Audi door card panel trim interior',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Throttle Body', 'category': 'Electronics', 'pull_price': 17.00,
     'ebay_query': 'VW Audi Seat throttle body 1.6 2.0 TDI',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'MAF Sensor', 'category': 'Electronics', 'pull_price': 11.00,
     'ebay_query': 'VW Audi mass air flow sensor MAF',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Tow Bar', 'category': 'Body', 'pull_price': 44.00,
     'ebay_query': 'VW Audi Seat tow bar towing hitch',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Steering Wheel', 'category': 'Interior', 'pull_price': 17.00,
     'ebay_query': 'VW Audi Seat Skoda steering wheel',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Coilpack', 'category': 'Electronics', 'pull_price': 9.00,
     'ebay_query': 'VW Audi coilpack ignition coil',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Front Wing', 'category': 'Body', 'pull_price': 22.00,
     'ebay_query': 'VW Audi Seat front wing panel fender',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Gearbox (manual)', 'category': 'Drivetrain', 'pull_price': 66.00,
     'ebay_query': 'VW Audi manual gearbox transmission 5 speed 6 speed',
     'applicable_makes': [], 'applicable_models': []},
]


def seed_parts():
    if Part.query.count() > 0:
        return
    for data in SEED_PARTS:
        db.session.add(Part(**data, created_at=datetime.utcnow()))
    db.session.commit()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_seeder.py -v
```

Expected: 3 PASSED

- [ ] **Step 5: Commit**

```bash
git add backend/seeder.py tests/test_seeder.py
git commit -m "feat: part seeder with 13 VAG parts, idempotent on re-run

-MuttNET-"
```

---

### Task 5: U-Pick-It Scraper + Telegram

**Files:**
- Create: `backend/scrapers/upickit.py`
- Create: `backend/telegram.py`
- Create: `tests/test_scraper_upickit.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_scraper_upickit.py
from bs4 import BeautifulSoup
from backend.scrapers.upickit import _parse_cars

MOCK_HTML = """
<html><body>
<a href="/A123456"><h5>2018 VOLKSWAGEN GOLF 1.6 TDI</h5><p>Manual Diesel Fresh!</p></a>
<a href="/C789012"><h5>2015 AUDI A3 1.4 TFSI</h5><p>Manual Petrol</p></a>
<a href="/A999999"><h5>2010 FORD FOCUS 1.6</h5><p>Manual Petrol</p></a>
<a href="/about">About us</a>
</body></html>
"""


def test_parse_cars_filters_vag():
    soup = BeautifulSoup(MOCK_HTML, "html.parser")
    assert len(_parse_cars(soup)) == 2


def test_parse_cars_car_id():
    soup = BeautifulSoup(MOCK_HTML, "html.parser")
    cars = _parse_cars(soup)
    assert cars[0]['car_id'] == 'A123456'


def test_parse_cars_fresh_flag():
    soup = BeautifulSoup(MOCK_HTML, "html.parser")
    cars = _parse_cars(soup)
    golf = next(c for c in cars if 'GOLF' in c['title'])
    a3 = next(c for c in cars if 'A3' in c['title'])
    assert golf['fresh'] is True
    assert a3['fresh'] is False


def test_parse_cars_deduplicates():
    html = """<html><body>
    <a href="/A111"><h5>VOLKSWAGEN GOLF</h5></a>
    <a href="/A111"><h5>VOLKSWAGEN GOLF</h5></a>
    </body></html>"""
    soup = BeautifulSoup(html, "html.parser")
    assert len(_parse_cars(soup)) == 1
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_scraper_upickit.py -v
```

Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Write backend/scrapers/upickit.py**

```python
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.upickit.co.uk"
WATCHED_MAKES = ["VOLKSWAGEN", "AUDI", "SEAT", "SKODA"]

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-GB,en;q=0.9",
}


def _parse_cars(soup: BeautifulSoup) -> list[dict]:
    cars = []
    seen_ids: set[str] = set()
    for link in soup.find_all("a", href=True):
        href = link["href"]
        if not (href.startswith("/A") or href.startswith("/C")) or len(href) < 5:
            continue
        if "/site-map/" in href:
            continue
        car_id = href.strip("/")
        if car_id in seen_ids:
            continue
        seen_ids.add(car_id)
        title_tag = link.find("h5")
        if not title_tag:
            continue
        title = title_tag.get_text(strip=True)
        if not any(make in title.upper() for make in WATCHED_MAKES):
            continue
        details = " ".join(p.get_text(strip=True) for p in link.find_all(["p", "li"]))
        cars.append({
            "car_id": car_id,
            "title": title,
            "details": details,
            "url": f"{BASE_URL}/{car_id}",
            "fresh": "Fresh!" in link.get_text(),
        })
    return cars


def fetch_vag_cars() -> list[dict]:
    try:
        r = requests.get(BASE_URL + "/", headers=_HEADERS, timeout=15)
        r.raise_for_status()
    except Exception as e:
        print(f"[UPICKIT FETCH ERROR] {e}")
        return []
    return _parse_cars(BeautifulSoup(r.text, "html.parser"))
```

- [ ] **Step 4: Write backend/telegram.py**

```python
import requests

TELEGRAM_BOT_TOKEN = ""
TELEGRAM_CHAT_ID = ""


def configure(token: str, chat_id: str) -> None:
    global TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
    TELEGRAM_BOT_TOKEN = token
    TELEGRAM_CHAT_ID = chat_id


def send_telegram(message: str) -> None:
    if not TELEGRAM_BOT_TOKEN or TELEGRAM_BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print(f"[TELEGRAM NOT CONFIGURED] {message}")
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        r = requests.post(url, json={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": message,
            "parse_mode": "HTML",
        }, timeout=10)
        r.raise_for_status()
    except Exception as e:
        print(f"[TELEGRAM ERROR] {e}")


def format_car_alert(car_data: dict) -> str:
    badge = "🟢 FRESH" if car_data.get("fresh") else "🔵 NEW"
    return (
        f"🚗 <b>NEW VAG AT U-PICK-IT</b> {badge}\n\n"
        f"<b>{car_data['title']}</b>\n"
        f"{car_data.get('details', '')}\n\n"
        f"🔗 {car_data['url']}\n\n"
        f"📍 Row Ash, Botley Rd, Shedfield SO32 2HL\n"
        f"⏰ Mon-Fri 8:30-6, Sat 8:30-4, Sun 9:30-1"
    )
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
pytest tests/test_scraper_upickit.py -v
```

Expected: 4 PASSED

- [ ] **Step 6: Commit**

```bash
git add backend/scrapers/upickit.py backend/telegram.py tests/test_scraper_upickit.py
git commit -m "feat: U-Pick-It scraper and Telegram helper

-MuttNET-"
```

---

### Task 6: eBay Scraper

**Files:**
- Create: `backend/scrapers/ebay.py`
- Create: `tests/test_scraper_ebay.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_scraper_ebay.py
from bs4 import BeautifulSoup
from backend.scrapers.ebay import _parse_sold_prices

MOCK_EBAY_HTML = """
<ul class="srp-results">
  <li class="s-item s-item--placeholder"></li>
  <li class="s-item"><span class="s-item__price">£25.00</span></li>
  <li class="s-item"><span class="s-item__price">£30.50</span></li>
  <li class="s-item"><span class="s-item__price">£15.00 to £25.00</span></li>
  <li class="s-item"><span class="s-item__price">£20.00</span></li>
</ul>
"""


def test_parse_extracts_single_prices():
    soup = BeautifulSoup(MOCK_EBAY_HTML, "html.parser")
    prices = _parse_sold_prices(soup)
    assert prices == [25.0, 30.5, 20.0]


def test_parse_skips_ranges():
    soup = BeautifulSoup(MOCK_EBAY_HTML, "html.parser")
    prices = _parse_sold_prices(soup)
    assert 15.0 not in prices


def test_parse_skips_placeholder():
    soup = BeautifulSoup(MOCK_EBAY_HTML, "html.parser")
    assert len(_parse_sold_prices(soup)) == 3


def test_parse_caps_at_ten():
    items = "\n".join(
        f'<li class="s-item"><span class="s-item__price">£{i}.00</span></li>'
        for i in range(1, 20)
    )
    soup = BeautifulSoup(f'<ul class="srp-results">{items}</ul>', "html.parser")
    assert len(_parse_sold_prices(soup)) == 10
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_scraper_ebay.py -v
```

Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Write backend/scrapers/ebay.py**

```python
import requests
from urllib.parse import quote
from bs4 import BeautifulSoup

_BASE = "https://www.ebay.co.uk/sch/i.html"

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-GB,en;q=0.9",
}


def _parse_sold_prices(soup: BeautifulSoup) -> list[float]:
    prices = []
    for item in soup.find_all("li", class_="s-item"):
        if "s-item--placeholder" in (item.get("class") or []):
            continue
        price_span = item.find("span", class_="s-item__price")
        if not price_span:
            continue
        text = price_span.get_text(strip=True)
        if " to " in text:
            continue
        text = text.replace("£", "").replace(",", "").strip()
        try:
            prices.append(float(text))
        except ValueError:
            continue
    return prices[:10]


def scrape_sold_prices(query: str) -> dict | None:
    url = f"{_BASE}?_nkw={quote(query)}&LH_Sold=1&LH_Complete=1&_sop=13"
    try:
        r = requests.get(url, headers=_HEADERS, timeout=15)
        r.raise_for_status()
    except Exception as e:
        print(f"[EBAY FETCH ERROR] {e}")
        return None
    prices = _parse_sold_prices(BeautifulSoup(r.text, "html.parser"))
    if not prices:
        return None
    return {"avg_sold_price": round(sum(prices) / len(prices), 2), "sample_count": len(prices)}
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_scraper_ebay.py -v
```

Expected: 4 PASSED

- [ ] **Step 5: Commit**

```bash
git add backend/scrapers/ebay.py tests/test_scraper_ebay.py
git commit -m "feat: eBay completed listings scraper

-MuttNET-"
```

---

### Task 7: Cars Routes

**Files:**
- Create: `backend/routes/cars.py`
- Create: `tests/test_routes_cars.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_routes_cars.py
from datetime import datetime
from backend.models import Car, Part, EbayPriceSnapshot
from backend.extensions import db


def _make_car(session, car_id='A123456', title='2018 VOLKSWAGEN GOLF 1.6 TDI'):
    c = Car(car_id=car_id, title=title, details='Manual Diesel',
            url=f'https://www.upickit.co.uk/{car_id}', fresh=True,
            first_seen=datetime.utcnow())
    session.add(c)
    session.commit()
    return c


def test_list_cars_empty(client):
    r = client.get('/api/cars')
    assert r.status_code == 200
    assert r.get_json() == []


def test_list_cars_returns_cars(client, app):
    with app.app_context():
        _make_car(db.session)
    r = client.get('/api/cars')
    data = r.get_json()
    assert len(data) == 1
    assert data[0]['car_id'] == 'A123456'


def test_get_car_not_found(client):
    assert client.get('/api/cars/999').status_code == 404


def test_get_car_detail_includes_parts(client, app):
    with app.app_context():
        car = _make_car(db.session)
        part = Part(name='Headlamp', category='Lighting', pull_price=28.00,
                    ebay_query='vw headlamp', applicable_makes=[], applicable_models=[])
        db.session.add(part)
        db.session.commit()
        snap = EbayPriceSnapshot(part_id=part.id, avg_sold_price=47.00,
                                  sample_count=5, scraped_at=datetime.utcnow())
        db.session.add(snap)
        db.session.commit()
        car_db_id = car.id
    r = client.get(f'/api/cars/{car_db_id}')
    assert r.status_code == 200
    data = r.get_json()
    assert 'parts' in data
    assert len(data['parts']) == 1
    assert data['parts'][0]['margin_cash'] == 19.0


def test_get_car_detail_parts_no_snapshot(client, app):
    with app.app_context():
        car = _make_car(db.session)
        part = Part(name='MAF Sensor', category='Electronics', pull_price=11.00,
                    ebay_query='vw maf', applicable_makes=[], applicable_models=[])
        db.session.add(part)
        db.session.commit()
        car_db_id = car.id
    r = client.get(f'/api/cars/{car_db_id}')
    data = r.get_json()
    assert data['parts'][0]['ebay_avg'] is None
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_routes_cars.py -v
```

Expected: FAIL (routes not created)

- [ ] **Step 3: Write backend/routes/cars.py**

```python
from flask import Blueprint, jsonify
from backend.models import Car, Part, EbayPriceSnapshot
from backend.margin import calculate_margin

cars_bp = Blueprint('cars', __name__)


def _parts_for_car(car: Car) -> list:
    title = car.title.upper()
    result = []
    for p in Part.query.all():
        makes = p.applicable_makes or []
        models = p.applicable_models or []
        make_ok = not makes or any(m in title for m in makes)
        model_ok = not models or any(m in title for m in models)
        if make_ok and model_ok:
            result.append(p)
    return result


def _enrich_part(part: Part) -> dict:
    d = part.to_dict()
    snaps = (EbayPriceSnapshot.query
             .filter_by(part_id=part.id)
             .order_by(EbayPriceSnapshot.scraped_at.desc())
             .limit(3).all())
    latest = snaps[0] if snaps else None
    if latest:
        m = calculate_margin(float(part.pull_price), float(latest.avg_sold_price))
        d['ebay_avg'] = float(latest.avg_sold_price)
        d['margin_cash'] = m['cash']
        d['margin_pct'] = m['pct']
        d['last_scraped'] = latest.scraped_at.isoformat()
    else:
        d['ebay_avg'] = None
        d['margin_cash'] = None
        d['margin_pct'] = None
        d['last_scraped'] = None
    d['recent_snapshots'] = [s.to_dict() for s in snaps]
    return d


@cars_bp.get('/cars')
def list_cars():
    cars = Car.query.order_by(Car.first_seen.desc()).all()
    return jsonify([c.to_dict() for c in cars])


@cars_bp.get('/cars/<int:car_id>')
def get_car(car_id: int):
    car = Car.query.get_or_404(car_id)
    data = car.to_dict()
    data['parts'] = [_enrich_part(p) for p in _parts_for_car(car)]
    return jsonify(data)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_routes_cars.py -v
```

Expected: 5 PASSED

- [ ] **Step 5: Commit**

```bash
git add backend/routes/cars.py tests/test_routes_cars.py
git commit -m "feat: cars routes — list and detail with part margins

-MuttNET-"
```

---

### Task 8: Parts Routes

**Files:**
- Create: `backend/routes/parts.py`
- Create: `tests/test_routes_parts.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_routes_parts.py
from datetime import datetime
from unittest.mock import patch
from backend.models import Part, EbayPriceSnapshot
from backend.extensions import db


def _make_part(session):
    p = Part(name='Headlamp', category='Lighting', pull_price=28.00,
             ebay_query='vw headlamp', applicable_makes=[], applicable_models=[])
    session.add(p)
    session.commit()
    return p


def test_list_parts_empty(client):
    assert client.get('/api/parts').get_json() == []


def test_list_parts_without_snapshot(client, app):
    with app.app_context():
        _make_part(db.session)
    data = client.get('/api/parts').get_json()
    assert data[0]['ebay_avg'] is None


def test_list_parts_with_snapshot(client, app):
    with app.app_context():
        p = _make_part(db.session)
        db.session.add(EbayPriceSnapshot(part_id=p.id, avg_sold_price=47.00,
                                          sample_count=5, scraped_at=datetime.utcnow()))
        db.session.commit()
    data = client.get('/api/parts').get_json()
    assert data[0]['margin_cash'] == 19.0


def test_get_part_detail_includes_history(client, app):
    with app.app_context():
        p = _make_part(db.session)
        db.session.add(EbayPriceSnapshot(part_id=p.id, avg_sold_price=45.00,
                                          sample_count=6, scraped_at=datetime.utcnow()))
        db.session.commit()
        part_id = p.id
    r = client.get(f'/api/parts/{part_id}')
    data = r.get_json()
    assert 'part' in data
    assert 'history' in data
    assert len(data['history']) == 1


def test_refresh_part_creates_snapshot(client, app):
    with app.app_context():
        p = _make_part(db.session)
        part_id = p.id
    with patch('backend.routes.parts.scrape_sold_prices',
               return_value={'avg_sold_price': 50.00, 'sample_count': 8}):
        r = client.post(f'/api/parts/{part_id}/refresh')
    assert r.status_code == 200
    assert r.get_json()['ebay_avg'] == 50.0


def test_refresh_part_returns_502_on_failure(client, app):
    with app.app_context():
        p = _make_part(db.session)
        part_id = p.id
    with patch('backend.routes.parts.scrape_sold_prices', return_value=None):
        r = client.post(f'/api/parts/{part_id}/refresh')
    assert r.status_code == 502
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_routes_parts.py -v
```

Expected: FAIL

- [ ] **Step 3: Write backend/routes/parts.py**

```python
from flask import Blueprint, jsonify
from datetime import datetime
from backend.models import Part, EbayPriceSnapshot
from backend.margin import calculate_margin
from backend.scrapers.ebay import scrape_sold_prices
from backend.extensions import db

parts_bp = Blueprint('parts', __name__)


def _enrich_part(part: Part) -> dict:
    d = part.to_dict()
    snaps = (EbayPriceSnapshot.query
             .filter_by(part_id=part.id)
             .order_by(EbayPriceSnapshot.scraped_at.desc())
             .limit(3).all())
    latest = snaps[0] if snaps else None
    if latest:
        m = calculate_margin(float(part.pull_price), float(latest.avg_sold_price))
        d['ebay_avg'] = float(latest.avg_sold_price)
        d['margin_cash'] = m['cash']
        d['margin_pct'] = m['pct']
        d['last_scraped'] = latest.scraped_at.isoformat()
    else:
        d['ebay_avg'] = None
        d['margin_cash'] = None
        d['margin_pct'] = None
        d['last_scraped'] = None
    d['recent_snapshots'] = [s.to_dict() for s in snaps]
    return d


@parts_bp.get('/parts')
def list_parts():
    parts = Part.query.order_by(Part.name).all()
    return jsonify([_enrich_part(p) for p in parts])


@parts_bp.get('/parts/<int:part_id>')
def get_part(part_id: int):
    part = Part.query.get_or_404(part_id)
    history = (EbayPriceSnapshot.query
               .filter_by(part_id=part_id)
               .order_by(EbayPriceSnapshot.scraped_at.desc()).all())
    return jsonify({'part': _enrich_part(part), 'history': [s.to_dict() for s in history]})


@parts_bp.post('/parts/<int:part_id>/refresh')
def refresh_part(part_id: int):
    part = Part.query.get_or_404(part_id)
    result = scrape_sold_prices(part.ebay_query)
    if not result:
        return jsonify({'error': 'eBay scrape returned no results'}), 502
    db.session.add(EbayPriceSnapshot(
        part_id=part.id,
        avg_sold_price=result['avg_sold_price'],
        sample_count=result['sample_count'],
        scraped_at=datetime.utcnow(),
    ))
    db.session.commit()
    return jsonify(_enrich_part(part))
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_routes_parts.py -v
```

Expected: 6 PASSED

- [ ] **Step 5: Commit**

```bash
git add backend/routes/parts.py tests/test_routes_parts.py
git commit -m "feat: parts routes — list, detail, per-part eBay refresh

-MuttNET-"
```

---

### Task 9: Summary + Internal + Dashboard Routes

**Files:**
- Create: `backend/routes/summary.py`
- Create: `backend/routes/internal.py`
- Create: `backend/routes/dashboard.py`
- Create: `tests/test_routes_summary.py`
- Create: `tests/test_routes_internal.py`
- Create: `tests/test_routes_dashboard.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_routes_summary.py
from datetime import datetime
from backend.models import Car, Part, EbayPriceSnapshot, ScrapeRun
from backend.extensions import db


def test_summary_empty(client):
    data = client.get('/api/summary').get_json()
    assert data['total_cars'] == 0
    assert data['avg_margin_pct'] is None
    assert data['last_upickit_poll'] is None
    assert data['last_ebay_scrape'] is None


def test_summary_total_cars(client, app):
    with app.app_context():
        db.session.add(Car(car_id='A1', title='VW GOLF', details='',
                           url='http://x', fresh=False, first_seen=datetime.utcnow()))
        db.session.commit()
    assert client.get('/api/summary').get_json()['total_cars'] == 1


def test_summary_last_scrape_times(client, app):
    with app.app_context():
        db.session.add(ScrapeRun(scraper='upickit', ran_at=datetime.utcnow()))
        db.session.add(ScrapeRun(scraper='ebay', ran_at=datetime.utcnow()))
        db.session.commit()
    data = client.get('/api/summary').get_json()
    assert data['last_upickit_poll'] is not None
    assert data['last_ebay_scrape'] is not None
```

```python
# tests/test_routes_internal.py
from unittest.mock import patch
from datetime import datetime
from backend.models import Car, Part, EbayPriceSnapshot, ScrapeRun
from backend.extensions import db


def _seed_part(session):
    p = Part(name='Headlamp', category='Lighting', pull_price=28.00,
             ebay_query='vw headlamp', applicable_makes=[], applicable_models=[])
    session.add(p)
    session.commit()
    return p


def test_poll_upickit_persists_new_car(client):
    mock_cars = [{'car_id': 'A123456', 'title': '2018 VOLKSWAGEN GOLF',
                  'details': 'Manual', 'url': 'https://x', 'fresh': True}]
    with patch('backend.routes.internal.fetch_vag_cars', return_value=mock_cars):
        with patch('backend.routes.internal.send_telegram'):
            r = client.post('/api/internal/poll-upickit')
    assert r.status_code == 200
    assert r.get_json()['new_cars'] == 1
    with client.application.app_context():
        assert Car.query.count() == 1


def test_poll_upickit_skips_existing(client, app):
    with app.app_context():
        db.session.add(Car(car_id='A123456', title='VW Golf', details='',
                           url='http://x', fresh=False, first_seen=datetime.utcnow()))
        db.session.commit()
    mock_cars = [{'car_id': 'A123456', 'title': '2018 VOLKSWAGEN GOLF',
                  'details': 'Manual', 'url': 'https://x', 'fresh': True}]
    with patch('backend.routes.internal.fetch_vag_cars', return_value=mock_cars):
        with patch('backend.routes.internal.send_telegram'):
            r = client.post('/api/internal/poll-upickit')
    assert r.get_json()['new_cars'] == 0


def test_poll_upickit_records_scrape_run(client):
    with patch('backend.routes.internal.fetch_vag_cars', return_value=[]):
        with patch('backend.routes.internal.send_telegram'):
            client.post('/api/internal/poll-upickit')
    with client.application.app_context():
        assert ScrapeRun.query.filter_by(scraper='upickit').count() == 1


def test_scrape_ebay_creates_snapshots(client, app):
    with app.app_context():
        _seed_part(db.session)
    with patch('backend.routes.internal.scrape_sold_prices',
               return_value={'avg_sold_price': 45.00, 'sample_count': 7}):
        with patch('backend.routes.internal.time') as mock_time:
            mock_time.sleep = lambda _: None
            r = client.post('/api/internal/scrape-ebay')
    assert r.status_code == 200
    assert r.get_json()['parts_updated'] == 1
    with client.application.app_context():
        assert EbayPriceSnapshot.query.count() == 1
```

```python
# tests/test_routes_dashboard.py
from datetime import datetime, timedelta
from backend.models import Car, Part, EbayPriceSnapshot
from backend.extensions import db


def test_dashboard_empty(client):
    data = client.get('/api/dashboard-summary').get_json()
    assert data['alerts'] == []
    assert data['recent'] == []
    assert data['upcoming'] == []


def test_dashboard_recent_car_creates_urgent_alert(client, app):
    with app.app_context():
        db.session.add(Car(car_id='A1', title='2018 VOLKSWAGEN GOLF',
                           details='', url='http://x', fresh=True,
                           first_seen=datetime.utcnow()))
        db.session.commit()
    data = client.get('/api/dashboard-summary').get_json()
    urgent = [a for a in data['alerts'] if a['severity'] == 'urgent']
    assert len(urgent) == 1


def test_dashboard_old_car_no_alert(client, app):
    with app.app_context():
        db.session.add(Car(car_id='A1', title='VOLKSWAGEN GOLF', details='',
                           url='http://x', fresh=False,
                           first_seen=datetime.utcnow() - timedelta(hours=25)))
        db.session.commit()
    data = client.get('/api/dashboard-summary').get_json()
    assert data['alerts'] == []


def test_dashboard_top_parts_by_margin(client, app):
    with app.app_context():
        p = Part(name='Headlamp', category='Lighting', pull_price=28.00,
                 ebay_query='vw headlamp', applicable_makes=[], applicable_models=[])
        db.session.add(p)
        db.session.commit()
        db.session.add(EbayPriceSnapshot(part_id=p.id, avg_sold_price=55.00,
                                          sample_count=5, scraped_at=datetime.utcnow()))
        db.session.commit()
    data = client.get('/api/dashboard-summary').get_json()
    assert len(data['upcoming']) == 1
    assert data['upcoming'][0]['margin_cash'] == 27.0
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_routes_summary.py tests/test_routes_internal.py tests/test_routes_dashboard.py -v
```

Expected: FAIL (routes not created)

- [ ] **Step 3: Write backend/routes/summary.py**

```python
from flask import Blueprint, jsonify
from backend.models import Car, Part, EbayPriceSnapshot, ScrapeRun
from backend.margin import calculate_margin

summary_bp = Blueprint('summary', __name__)


@summary_bp.get('/summary')
def get_summary():
    total_cars = Car.query.count()
    margins = []
    for part in Part.query.all():
        snap = (EbayPriceSnapshot.query.filter_by(part_id=part.id)
                .order_by(EbayPriceSnapshot.scraped_at.desc()).first())
        if snap:
            m = calculate_margin(float(part.pull_price), float(snap.avg_sold_price))
            margins.append(m['pct'])
    avg_margin = round(sum(margins) / len(margins), 1) if margins else None
    last_upickit = (ScrapeRun.query.filter_by(scraper='upickit')
                    .order_by(ScrapeRun.ran_at.desc()).first())
    last_ebay = (ScrapeRun.query.filter_by(scraper='ebay')
                 .order_by(ScrapeRun.ran_at.desc()).first())
    return jsonify({
        'total_cars': total_cars,
        'avg_margin_pct': avg_margin,
        'last_upickit_poll': last_upickit.ran_at.isoformat() if last_upickit else None,
        'last_ebay_scrape': last_ebay.ran_at.isoformat() if last_ebay else None,
    })
```

- [ ] **Step 4: Write backend/routes/internal.py**

```python
import time
from flask import Blueprint, jsonify
from datetime import datetime
from backend.models import Car, Part, EbayPriceSnapshot, ScrapeRun
from backend.extensions import db
from backend.scrapers.upickit import fetch_vag_cars
from backend.scrapers.ebay import scrape_sold_prices
from backend.telegram import send_telegram, format_car_alert

internal_bp = Blueprint('internal', __name__)


@internal_bp.post('/internal/poll-upickit')
def poll_upickit():
    cars = fetch_vag_cars()
    new_count = 0
    for car_data in cars:
        if Car.query.filter_by(car_id=car_data['car_id']).first():
            continue
        db.session.add(Car(
            car_id=car_data['car_id'],
            title=car_data['title'],
            details=car_data.get('details', ''),
            url=car_data['url'],
            fresh=car_data.get('fresh', False),
            first_seen=datetime.utcnow(),
        ))
        send_telegram(format_car_alert(car_data))
        new_count += 1
    db.session.add(ScrapeRun(scraper='upickit', ran_at=datetime.utcnow()))
    db.session.commit()
    return jsonify({'new_cars': new_count})


@internal_bp.post('/internal/scrape-ebay')
def scrape_ebay():
    parts = Part.query.all()
    success_count = 0
    for i, part in enumerate(parts):
        if i > 0:
            time.sleep(2)
        result = scrape_sold_prices(part.ebay_query)
        if not result:
            print(f"[EBAY] No results for {part.name}, skipping")
            continue
        db.session.add(EbayPriceSnapshot(
            part_id=part.id,
            avg_sold_price=result['avg_sold_price'],
            sample_count=result['sample_count'],
            scraped_at=datetime.utcnow(),
        ))
        success_count += 1
    db.session.add(ScrapeRun(scraper='ebay', ran_at=datetime.utcnow()))
    db.session.commit()
    return jsonify({'parts_updated': success_count})
```

- [ ] **Step 5: Write backend/routes/dashboard.py**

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
              for c in recent_new]

    for car in recent_new:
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

    part_margins = []
    for part in Part.query.all():
        snap = (EbayPriceSnapshot.query.filter_by(part_id=part.id)
                .order_by(EbayPriceSnapshot.scraped_at.desc()).first())
        if snap:
            m = calculate_margin(float(part.pull_price), float(snap.avg_sold_price))
            d = part.to_dict()
            d.update({'ebay_avg': float(snap.avg_sold_price),
                      'margin_cash': m['cash'], 'margin_pct': m['pct']})
            part_margins.append((m['cash'], d))
    part_margins.sort(key=lambda x: x[0], reverse=True)

    return jsonify({
        'alerts': alerts,
        'recent': [c.to_dict() for c in recent_all],
        'upcoming': [d for _, d in part_margins[:5]],
    })
```

- [ ] **Step 6: Run all three test files**

```bash
pytest tests/test_routes_summary.py tests/test_routes_internal.py tests/test_routes_dashboard.py -v
```

Expected: all PASSED

- [ ] **Step 7: Run full backend suite**

```bash
pytest -v
```

Expected: all PASSED (no failures)

- [ ] **Step 8: Commit**

```bash
git add backend/routes/summary.py backend/routes/internal.py backend/routes/dashboard.py \
        tests/test_routes_summary.py tests/test_routes_internal.py tests/test_routes_dashboard.py
git commit -m "feat: summary, internal, and dashboard-summary routes

-MuttNET-"
```

---

### Task 10: Scheduled Scripts

**Files:**
- Create: `scripts/poll_upickit.py`
- Create: `scripts/scrape_ebay.py`

No tests — these are thin HTTP wrappers, all logic is in the Flask routes.

- [ ] **Step 1: Write scripts/poll_upickit.py**

```python
#!/usr/bin/env python3
import sys
import requests

if __name__ == '__main__':
    try:
        r = requests.post('http://localhost:5002/api/internal/poll-upickit', timeout=60)
        r.raise_for_status()
        data = r.json()
        print(f"Poll complete. New cars: {data['new_cars']}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
```

- [ ] **Step 2: Write scripts/scrape_ebay.py**

```python
#!/usr/bin/env python3
import sys
import requests

if __name__ == '__main__':
    try:
        r = requests.post('http://localhost:5002/api/internal/scrape-ebay', timeout=300)
        r.raise_for_status()
        data = r.json()
        print(f"Scrape complete. Parts updated: {data['parts_updated']}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
```

- [ ] **Step 3: Commit**

```bash
git add scripts/
git commit -m "feat: scheduled poller and scraper scripts

-MuttNET-"
```

---

### Task 11: Frontend Scaffold

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/tsconfig.json`
- Create: `frontend/index.html`
- Create: `frontend/css-modules.d.ts`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/test-setup.ts`

- [ ] **Step 1: Write frontend/package.json**

```json
{
  "name": "muttsniffer-frontend",
  "version": "1.0.0",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "test": "vitest run"
  },
  "dependencies": {
    "react": "^18.3.1",
    "react-dom": "^18.3.1"
  },
  "devDependencies": {
    "@vitejs/plugin-react": "^4.3.1",
    "@testing-library/react": "^16.0.0",
    "@testing-library/jest-dom": "^6.4.6",
    "@types/react": "^18.3.3",
    "@types/react-dom": "^18.3.0",
    "jsdom": "^24.1.1",
    "typescript": "^5.5.3",
    "vite": "^5.3.4",
    "vitest": "^2.0.4"
  }
}
```

- [ ] **Step 2: Write frontend/vite.config.ts**

```typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': 'http://localhost:5002',
    },
  },
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: ['./src/test-setup.ts'],
  },
})
```

- [ ] **Step 3: Write frontend/tsconfig.json**

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "moduleResolution": "bundler",
    "jsx": "react-jsx",
    "strict": true,
    "noEmit": true,
    "skipLibCheck": true
  },
  "include": ["src"]
}
```

- [ ] **Step 4: Write frontend/index.html**

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>MuttSniffer</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

- [ ] **Step 5: Write frontend/css-modules.d.ts**

```typescript
declare module '*.module.css' {
  const classes: { [key: string]: string }
  export default classes
}
```

- [ ] **Step 6: Write frontend/src/test-setup.ts**

```typescript
import '@testing-library/jest-dom'
```

- [ ] **Step 7: Write frontend/src/main.tsx**

```tsx
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>
)
```

- [ ] **Step 8: Install dependencies**

Run from `Z:/H/Coding/MuttCode/Python/MuttSniffer/frontend` (use Z: drive — UNC path breaks npm):

```bash
cd "Z:/H/Coding/MuttCode/Python/MuttSniffer/frontend" && npm install
```

- [ ] **Step 9: Commit**

```bash
git add frontend/
git commit -m "feat: frontend scaffold — Vite, React, TypeScript, Vitest

-MuttNET-"
```

---

### Task 12: Types, API Client, Margin Utils

**Files:**
- Create: `frontend/src/types.ts`
- Create: `frontend/src/api.ts`
- Create: `frontend/src/margin.ts`
- Create: `frontend/src/__tests__/margin.test.ts`

- [ ] **Step 1: Write failing test**

```typescript
// frontend/src/__tests__/margin.test.ts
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
```

- [ ] **Step 2: Run test to verify it fails**

Run from `Z:/H/Coding/MuttCode/Python/MuttSniffer/frontend`:

```bash
cd "Z:/H/Coding/MuttCode/Python/MuttSniffer/frontend" && npm test
```

Expected: FAIL with `Cannot find module '../margin'`

- [ ] **Step 3: Write frontend/src/types.ts**

```typescript
export type View = 'dashboard' | 'cars' | 'car-detail' | 'parts'

export interface Car {
  id: number
  car_id: string
  title: string
  details: string
  url: string
  fresh: boolean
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

export interface DashboardSummary {
  alerts: Alert[]
  recent: Car[]
  upcoming: PartWithMargin[]
}
```

- [ ] **Step 4: Write frontend/src/margin.ts**

```typescript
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
```

- [ ] **Step 5: Write frontend/src/api.ts**

```typescript
import type {
  Car, CarDetail, DashboardSummary, EbayPriceSnapshot,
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
  summary: () => get<Summary>('/summary'),
  cars: () => get<Car[]>('/cars'),
  carDetail: (id: number) => get<CarDetail>(`/cars/${id}`),
  parts: () => get<PartWithMargin[]>('/parts'),
  partDetail: (id: number) =>
    get<{ part: PartWithMargin; history: EbayPriceSnapshot[] }>(`/parts/${id}`),
  refreshPart: (id: number) => post<PartWithMargin>(`/parts/${id}/refresh`),
}
```

- [ ] **Step 6: Run tests to verify they pass**

```bash
cd "Z:/H/Coding/MuttCode/Python/MuttSniffer/frontend" && npm test
```

Expected: 8 PASSED

- [ ] **Step 7: Commit**

```bash
git add frontend/src/types.ts frontend/src/api.ts frontend/src/margin.ts frontend/src/__tests__/
git commit -m "feat: TypeScript types, API client, margin colour utils

-MuttNET-"
```

---

### Task 13: NavSidebar Component

**Files:**
- Create: `frontend/src/components/NavSidebar.tsx`
- Create: `frontend/src/components/NavSidebar.module.css`
- Create: `frontend/src/__tests__/NavSidebar.test.tsx`

- [ ] **Step 1: Write failing test**

```tsx
// frontend/src/__tests__/NavSidebar.test.tsx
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
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd "Z:/H/Coding/MuttCode/Python/MuttSniffer/frontend" && npm test
```

Expected: FAIL with `Cannot find module '../components/NavSidebar'`

- [ ] **Step 3: Write frontend/src/components/NavSidebar.tsx**

```tsx
import type { View } from '../types'
import styles from './NavSidebar.module.css'

interface Props {
  activeView: View
  onNavigate: (view: View) => void
}

const NAV_ITEMS: { view: Exclude<View, 'car-detail'>; label: string }[] = [
  { view: 'dashboard', label: 'Dashboard' },
  { view: 'cars', label: 'Cars' },
  { view: 'parts', label: 'Parts' },
]

export default function NavSidebar({ activeView, onNavigate }: Props) {
  return (
    <nav className={styles.sidebar}>
      <div className={styles.logo}>MuttSniffer</div>
      {NAV_ITEMS.map(({ view, label }) => (
        <button
          key={view}
          className={`${styles.navItem} ${
            activeView === view || (activeView === 'car-detail' && view === 'cars')
              ? styles.active
              : ''
          }`}
          onClick={() => onNavigate(view)}
        >
          {label}
        </button>
      ))}
    </nav>
  )
}
```

- [ ] **Step 4: Write frontend/src/components/NavSidebar.module.css**

```css
.sidebar {
  width: 180px;
  background: #1C1C1E;
  padding: 24px 0;
  display: flex;
  flex-direction: column;
  border-right: 1px solid #2C2C2E;
  flex-shrink: 0;
}

.logo {
  color: #0A84FF;
  font-size: 16px;
  font-weight: 700;
  padding: 0 20px 24px;
  letter-spacing: 0.5px;
}

.navItem {
  background: none;
  border: none;
  color: #8E8E93;
  text-align: left;
  padding: 12px 20px;
  cursor: pointer;
  font-size: 14px;
  border-radius: 0;
  transition: color 0.15s;
}

.navItem:hover { color: #FFFFFF; }

.navItem.active {
  color: #FFFFFF;
  background: #2C1010;
  border-left: 3px solid #0A84FF;
}
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
cd "Z:/H/Coding/MuttCode/Python/MuttSniffer/frontend" && npm test
```

Expected: all PASSED (10 total)

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/ frontend/src/__tests__/NavSidebar.test.tsx
git commit -m "feat: NavSidebar component

-MuttNET-"
```

---

### Task 14: DashboardView + CarsView + CarDetailView

**Files:**
- Create: `frontend/src/views/DashboardView.tsx` + `.module.css`
- Create: `frontend/src/views/CarsView.tsx` + `.module.css`
- Create: `frontend/src/views/CarDetailView.tsx` + `.module.css`
- Create: `frontend/src/__tests__/DashboardView.test.tsx`
- Create: `frontend/src/__tests__/CarsView.test.tsx`
- Create: `frontend/src/__tests__/CarDetailView.test.tsx`

- [ ] **Step 1: Write failing tests**

```tsx
// frontend/src/__tests__/DashboardView.test.tsx
import { render, screen } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import DashboardView from '../views/DashboardView'

const mockDashboard = {
  alerts: [{ message: 'New car: VW Golf', severity: 'urgent' as const }],
  recent: [{ id: 1, car_id: 'A123', title: '2018 VW GOLF', details: '',
             url: 'http://x', fresh: true, first_seen: '2026-05-02T10:00:00' }],
  upcoming: [],
}
const mockSummary = { total_cars: 5, avg_margin_pct: 72.3,
  last_upickit_poll: null, last_ebay_scrape: null }

describe('DashboardView', () => {
  it('renders alert message', () => {
    render(<DashboardView dashboard={mockDashboard} summary={mockSummary} onRefresh={vi.fn()} />)
    expect(screen.getByText('New car: VW Golf')).toBeDefined()
  })
  it('renders recent car', () => {
    render(<DashboardView dashboard={mockDashboard} summary={mockSummary} onRefresh={vi.fn()} />)
    expect(screen.getByText('2018 VW GOLF')).toBeDefined()
  })
})
```

```tsx
// frontend/src/__tests__/CarsView.test.tsx
import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import CarsView from '../views/CarsView'

const mockCars = [
  { id: 1, car_id: 'A123', title: '2018 VW GOLF', details: 'Manual',
    url: 'http://x', fresh: true, first_seen: '2026-05-02T10:00:00' },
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
```

```tsx
// frontend/src/__tests__/CarDetailView.test.tsx
import { render, screen } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import CarDetailView from '../views/CarDetailView'

const mockCar = {
  id: 1, car_id: 'A123456', title: '2018 VOLKSWAGEN GOLF 1.6 TDI',
  details: 'Manual Diesel', url: 'http://x', fresh: true,
  first_seen: '2026-05-02T10:00:00',
  parts: [{
    id: 1, name: 'Headlamp', category: 'Lighting', pull_price: 28,
    ebay_query: '', applicable_makes: [], applicable_models: [],
    created_at: '', recent_snapshots: [],
    ebay_avg: 47, margin_cash: 19, margin_pct: 67.9,
    last_scraped: '2026-05-02T09:00:00',
  }],
}

describe('CarDetailView', () => {
  it('renders car title', () => {
    render(<CarDetailView car={mockCar} onRefreshPart={vi.fn()} onBack={vi.fn()} />)
    expect(screen.getByText('2018 VOLKSWAGEN GOLF 1.6 TDI')).toBeDefined()
  })
  it('renders part with formatted margin', () => {
    render(<CarDetailView car={mockCar} onRefreshPart={vi.fn()} onBack={vi.fn()} />)
    expect(screen.getByText('Headlamp')).toBeDefined()
    expect(screen.getByText('£19.00 / 67.9%')).toBeDefined()
  })
})
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd "Z:/H/Coding/MuttCode/Python/MuttSniffer/frontend" && npm test
```

Expected: FAIL (view components not created)

- [ ] **Step 3: Write frontend/src/views/DashboardView.tsx**

```tsx
import type { DashboardSummary, Summary } from '../types'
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
              <span>{car.title}</span>
            </div>
          ))}
      </section>

      {dashboard.upcoming.length > 0 && (
        <section className={styles.section}>
          <h2>Top Parts by Margin</h2>
          {dashboard.upcoming.map(p => (
            <div key={p.id} className={styles.partRow}>
              <span>{p.name}</span>
              <span>{p.margin_cash !== null
                ? `£${p.margin_cash.toFixed(2)} / ${p.margin_pct?.toFixed(1)}%`
                : '—'}</span>
            </div>
          ))}
        </section>
      )}
    </div>
  )
}
```

- [ ] **Step 4: Write frontend/src/views/DashboardView.module.css**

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
.partRow { display: flex; justify-content: space-between; padding: 10px 0;
  border-bottom: 1px solid #2C2C2E; color: #FFFFFF; font-size: 14px; }
.empty { color: #8E8E93; font-size: 14px; }
```

- [ ] **Step 5: Write frontend/src/views/CarsView.tsx**

```tsx
import type { Car } from '../types'
import styles from './CarsView.module.css'

interface Props {
  cars: Car[]
  onSelectCar: (id: number) => void
}

export default function CarsView({ cars, onSelectCar }: Props) {
  return (
    <div className={styles.view}>
      <h1>Cars ({cars.length})</h1>
      {cars.length === 0
        ? <p className={styles.empty}>No cars seen yet.</p>
        : (
          <div className={styles.list}>
            {cars.map(car => (
              <button key={car.id} className={styles.carRow} onClick={() => onSelectCar(car.id)}>
                <div className={styles.carMeta}>
                  {car.fresh && <span className={styles.freshBadge}>Fresh</span>}
                  <span className={styles.carTitle}>{car.title}</span>
                  <span className={styles.carDetails}>{car.details}</span>
                </div>
                <span className={styles.carDate}>
                  {new Date(car.first_seen).toLocaleDateString('en-GB')}
                </span>
              </button>
            ))}
          </div>
        )}
    </div>
  )
}
```

- [ ] **Step 6: Write frontend/src/views/CarsView.module.css**

```css
.view { padding: 32px; flex: 1; overflow-y: auto; }
.view h1 { color: #FFFFFF; font-size: 24px; margin: 0 0 24px; }
.list { display: flex; flex-direction: column; gap: 8px; }
.carRow { background: #1C1C1E; border: 1px solid #2C2C2E; border-radius: 10px;
  padding: 14px 18px; cursor: pointer; display: flex; justify-content: space-between;
  align-items: center; text-align: left; width: 100%; }
.carRow:hover { border-color: #0A84FF; }
.carMeta { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.freshBadge { background: #30D158; color: #000; font-size: 11px; font-weight: 700;
  padding: 2px 8px; border-radius: 10px; }
.carTitle { color: #FFFFFF; font-size: 14px; font-weight: 600; }
.carDetails { color: #8E8E93; font-size: 13px; }
.carDate { color: #8E8E93; font-size: 12px; flex-shrink: 0; }
.empty { color: #8E8E93; font-size: 14px; }
```

- [ ] **Step 7: Write frontend/src/views/CarDetailView.tsx**

```tsx
import type { CarDetail } from '../types'
import { marginColour, formatMargin } from '../margin'
import styles from './CarDetailView.module.css'

interface Props {
  car: CarDetail
  onRefreshPart: (partId: number) => void
  onBack: () => void
}

export default function CarDetailView({ car, onRefreshPart, onBack }: Props) {
  return (
    <div className={styles.view}>
      <button className={styles.backBtn} onClick={onBack}>← Cars</button>

      <div className={styles.carHeader}>
        {car.fresh && <span className={styles.freshBadge}>Fresh</span>}
        <h1>{car.title}</h1>
        <p className={styles.details}>{car.details}</p>
        <a href={car.url} target="_blank" rel="noreferrer" className={styles.link}>
          View on U-Pick-It ↗
        </a>
      </div>

      <table className={styles.table}>
        <thead>
          <tr>
            <th>Part</th>
            <th>Category</th>
            <th>Pull Price</th>
            <th>eBay Avg</th>
            <th>Margin</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {car.parts.map(part => (
            <tr key={part.id}>
              <td>{part.name}</td>
              <td className={styles.secondary}>{part.category}</td>
              <td>£{part.pull_price.toFixed(2)}</td>
              <td>{part.ebay_avg !== null ? `£${part.ebay_avg.toFixed(2)}` : '—'}</td>
              <td style={{ color: marginColour(part.margin_pct), fontWeight: 600 }}>
                {formatMargin(part.margin_cash, part.margin_pct)}
              </td>
              <td>
                <button className={styles.refreshBtn} onClick={() => onRefreshPart(part.id)}>
                  Refresh
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
```

- [ ] **Step 8: Write frontend/src/views/CarDetailView.module.css**

```css
.view { padding: 32px; flex: 1; overflow-y: auto; }
.backBtn { background: none; border: none; color: #0A84FF; cursor: pointer;
  font-size: 14px; padding: 0 0 20px; }
.carHeader { margin-bottom: 28px; }
.carHeader h1 { color: #FFFFFF; font-size: 22px; margin: 8px 0 4px; }
.freshBadge { background: #30D158; color: #000; font-size: 11px; font-weight: 700;
  padding: 2px 8px; border-radius: 10px; }
.details { color: #8E8E93; font-size: 14px; margin: 0 0 8px; }
.link { color: #0A84FF; font-size: 13px; text-decoration: none; }
.table { width: 100%; border-collapse: collapse; font-size: 14px; }
.table th { color: #8E8E93; font-weight: 500; text-align: left;
  padding: 10px 12px; border-bottom: 1px solid #2C2C2E; font-size: 12px; }
.table td { color: #FFFFFF; padding: 12px; border-bottom: 1px solid #2C2C2E; }
.secondary { color: #8E8E93; }
.refreshBtn { background: #2C2C2E; border: none; color: #8E8E93; padding: 4px 10px;
  border-radius: 6px; cursor: pointer; font-size: 12px; }
.refreshBtn:hover { color: #FFFFFF; }
```

- [ ] **Step 9: Run tests to verify they pass**

```bash
cd "Z:/H/Coding/MuttCode/Python/MuttSniffer/frontend" && npm test
```

Expected: all PASSED (16 total)

- [ ] **Step 10: Commit**

```bash
git add frontend/src/views/DashboardView* frontend/src/views/CarsView* \
        frontend/src/views/CarDetailView* frontend/src/__tests__/Dashboard* \
        frontend/src/__tests__/Cars* frontend/src/__tests__/CarDetail*
git commit -m "feat: DashboardView, CarsView, CarDetailView components

-MuttNET-"
```

---

### Task 15: PartsView + App.tsx

**Files:**
- Create: `frontend/src/views/PartsView.tsx` + `.module.css`
- Create: `frontend/src/App.tsx` + `App.module.css`
- Create: `frontend/src/__tests__/PartsView.test.tsx`
- Create: `frontend/src/__tests__/App.test.tsx`

- [ ] **Step 1: Write failing tests**

```tsx
// frontend/src/__tests__/PartsView.test.tsx
import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import PartsView from '../views/PartsView'

const mockParts = [
  { id: 1, name: 'Headlamp', category: 'Lighting', pull_price: 28, ebay_query: '',
    applicable_makes: [], applicable_models: [], created_at: '', recent_snapshots: [],
    ebay_avg: 47, margin_cash: 19, margin_pct: 67.9, last_scraped: '2026-05-02T09:00:00' },
  { id: 2, name: 'MAF Sensor', category: 'Electronics', pull_price: 11, ebay_query: '',
    applicable_makes: [], applicable_models: [], created_at: '', recent_snapshots: [],
    ebay_avg: null, margin_cash: null, margin_pct: null, last_scraped: null },
]

describe('PartsView', () => {
  it('renders all parts', () => {
    render(<PartsView parts={mockParts} onRefreshPart={vi.fn()} />)
    expect(screen.getByText('Headlamp')).toBeDefined()
    expect(screen.getByText('MAF Sensor')).toBeDefined()
  })
  it('filters by category', () => {
    render(<PartsView parts={mockParts} onRefreshPart={vi.fn()} />)
    fireEvent.change(screen.getByRole('combobox'), { target: { value: 'Electronics' } })
    expect(screen.queryByText('Headlamp')).toBeNull()
    expect(screen.getByText('MAF Sensor')).toBeDefined()
  })
})
```

```tsx
// frontend/src/__tests__/App.test.tsx
import { render, screen } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import App from '../App'

vi.mock('../api', () => ({
  api: {
    dashboardSummary: vi.fn().mockResolvedValue({ alerts: [], recent: [], upcoming: [] }),
    cars: vi.fn().mockResolvedValue([]),
    parts: vi.fn().mockResolvedValue([]),
    summary: vi.fn().mockResolvedValue({ total_cars: 0, avg_margin_pct: null,
      last_upickit_poll: null, last_ebay_scrape: null }),
  },
}))

describe('App', () => {
  it('renders nav sidebar', () => {
    render(<App />)
    expect(screen.getByText('Dashboard')).toBeDefined()
  })
})
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd "Z:/H/Coding/MuttCode/Python/MuttSniffer/frontend" && npm test
```

Expected: FAIL (PartsView, App not created)

- [ ] **Step 3: Write frontend/src/views/PartsView.tsx**

```tsx
import { useState, useMemo } from 'react'
import type { PartWithMargin } from '../types'
import { marginColour, formatMargin } from '../margin'
import styles from './PartsView.module.css'

interface Props {
  parts: PartWithMargin[]
  onRefreshPart: (partId: number) => void
}

export default function PartsView({ parts, onRefreshPart }: Props) {
  const [categoryFilter, setCategoryFilter] = useState('')

  const categories = useMemo(
    () => Array.from(new Set(parts.map(p => p.category))).sort(),
    [parts]
  )

  const filtered = useMemo(() => {
    const list = categoryFilter ? parts.filter(p => p.category === categoryFilter) : parts
    return [...list].sort((a, b) => {
      if (a.margin_pct === null) return 1
      if (b.margin_pct === null) return -1
      return b.margin_pct - a.margin_pct
    })
  }, [parts, categoryFilter])

  return (
    <div className={styles.view}>
      <div className={styles.header}>
        <h1>Parts Catalogue</h1>
        <select
          value={categoryFilter}
          onChange={e => setCategoryFilter(e.target.value)}
          className={styles.filter}
        >
          <option value="">All Categories</option>
          {categories.map(c => <option key={c} value={c}>{c}</option>)}
        </select>
      </div>

      <table className={styles.table}>
        <thead>
          <tr>
            <th>Part</th>
            <th>Category</th>
            <th>Pull Price</th>
            <th>eBay Avg</th>
            <th>Margin</th>
            <th>Last Scraped</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {filtered.map(part => (
            <tr key={part.id}>
              <td>{part.name}</td>
              <td className={styles.secondary}>{part.category}</td>
              <td>£{part.pull_price.toFixed(2)}</td>
              <td>{part.ebay_avg !== null ? `£${part.ebay_avg.toFixed(2)}` : '—'}</td>
              <td style={{ color: marginColour(part.margin_pct), fontWeight: 600 }}>
                {formatMargin(part.margin_cash, part.margin_pct)}
              </td>
              <td className={styles.secondary}>
                {part.last_scraped
                  ? new Date(part.last_scraped).toLocaleDateString('en-GB')
                  : '—'}
              </td>
              <td>
                <button className={styles.refreshBtn} onClick={() => onRefreshPart(part.id)}>
                  Refresh
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
```

- [ ] **Step 4: Write frontend/src/views/PartsView.module.css**

```css
.view { padding: 32px; flex: 1; overflow-y: auto; }
.header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }
.header h1 { color: #FFFFFF; font-size: 24px; margin: 0; }
.filter { background: #1C1C1E; border: 1px solid #2C2C2E; color: #FFFFFF;
  padding: 8px 12px; border-radius: 10px; font-size: 13px; }
.table { width: 100%; border-collapse: collapse; font-size: 14px; }
.table th { color: #8E8E93; font-weight: 500; text-align: left;
  padding: 10px 12px; border-bottom: 1px solid #2C2C2E; font-size: 12px; }
.table td { color: #FFFFFF; padding: 12px; border-bottom: 1px solid #2C2C2E; }
.secondary { color: #8E8E93; }
.refreshBtn { background: #2C2C2E; border: none; color: #8E8E93; padding: 4px 10px;
  border-radius: 6px; cursor: pointer; font-size: 12px; }
.refreshBtn:hover { color: #FFFFFF; }
```

- [ ] **Step 5: Write frontend/src/App.tsx**

```tsx
import { useState, useEffect } from 'react'
import type { View, Car, CarDetail, DashboardSummary, PartWithMargin, Summary } from './types'
import { api } from './api'
import NavSidebar from './components/NavSidebar'
import DashboardView from './views/DashboardView'
import CarsView from './views/CarsView'
import CarDetailView from './views/CarDetailView'
import PartsView from './views/PartsView'
import styles from './App.module.css'

export default function App() {
  const [view, setView] = useState<View>('dashboard')
  const [cars, setCars] = useState<Car[]>([])
  const [parts, setParts] = useState<PartWithMargin[]>([])
  const [dashboard, setDashboard] = useState<DashboardSummary | null>(null)
  const [summary, setSummary] = useState<Summary | null>(null)
  const [selectedCar, setSelectedCar] = useState<CarDetail | null>(null)

  useEffect(() => {
    Promise.all([api.dashboardSummary(), api.summary(), api.cars(), api.parts()])
      .then(([dash, sum, c, p]) => {
        setDashboard(dash)
        setSummary(sum)
        setCars(c)
        setParts(p)
      })
      .catch(console.error)
  }, [])

  const handleSelectCar = async (id: number) => {
    try {
      const detail = await api.carDetail(id)
      setSelectedCar(detail)
      setView('car-detail')
    } catch (e) {
      console.error(e)
    }
  }

  const handleRefreshPart = async (partId: number) => {
    try {
      const updated = await api.refreshPart(partId)
      setParts(prev => prev.map(p => p.id === partId ? { ...p, ...updated } : p))
      if (selectedCar) {
        setSelectedCar(prev => prev
          ? { ...prev, parts: prev.parts.map(p => p.id === partId ? { ...p, ...updated } : p) }
          : prev
        )
      }
    } catch (e) {
      console.error(e)
    }
  }

  const handleRefreshAllPrices = async () => {
    try {
      await fetch('/api/internal/scrape-ebay', { method: 'POST' })
      const [p, sum] = await Promise.all([api.parts(), api.summary()])
      setParts(p)
      setSummary(sum)
    } catch (e) {
      console.error(e)
    }
  }

  const navigate = (v: View) => {
    if (v !== 'car-detail') setSelectedCar(null)
    setView(v)
  }

  return (
    <div className={styles.app}>
      <NavSidebar activeView={view} onNavigate={navigate} />
      <main className={styles.main}>
        {view === 'dashboard' && dashboard && summary && (
          <DashboardView dashboard={dashboard} summary={summary} onRefresh={handleRefreshAllPrices} />
        )}
        {view === 'cars' && (
          <CarsView cars={cars} onSelectCar={handleSelectCar} />
        )}
        {view === 'car-detail' && selectedCar && (
          <CarDetailView car={selectedCar} onRefreshPart={handleRefreshPart} onBack={() => setView('cars')} />
        )}
        {view === 'parts' && (
          <PartsView parts={parts} onRefreshPart={handleRefreshPart} />
        )}
      </main>
    </div>
  )
}
```

- [ ] **Step 6: Write frontend/src/App.module.css**

```css
* { box-sizing: border-box; margin: 0; padding: 0; }

body {
  background: #1A0808;
  color: #FFFFFF;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  min-height: 100vh;
}

.app {
  display: flex;
  min-height: 100vh;
}

.main {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}
```

- [ ] **Step 7: Run tests to verify they pass**

```bash
cd "Z:/H/Coding/MuttCode/Python/MuttSniffer/frontend" && npm test
```

Expected: all PASSED (20 total)

- [ ] **Step 8: Commit**

```bash
git add frontend/src/views/PartsView* frontend/src/App* frontend/src/__tests__/PartsView* \
        frontend/src/__tests__/App*
git commit -m "feat: PartsView and App with state-based routing

-MuttNET-"
```

---

### Task 16: Production Build + Smoke Test

**Files:** none new — verification only

- [ ] **Step 1: Run full backend test suite**

```bash
cd "//ARDOUGNE/Data/H/Coding/MuttCode/Python/MuttSniffer" && pytest -v
```

Expected: all PASSED

- [ ] **Step 2: Run full frontend test suite**

```bash
cd "Z:/H/Coding/MuttCode/Python/MuttSniffer/frontend" && npm test
```

Expected: all PASSED (20 total)

- [ ] **Step 3: Build frontend (must use Z: drive)**

```bash
cd "Z:/H/Coding/MuttCode/Python/MuttSniffer/frontend" && npm run build
```

Expected: `✓ built in Xs` with no errors. Chunk size warnings for large dependencies are acceptable.

- [ ] **Step 4: Verify build output exists**

```bash
ls "//ARDOUGNE/Data/H/Coding/MuttCode/Python/MuttSniffer/frontend/dist"
```

Expected: `index.html`, `assets/` directory present

- [ ] **Step 5: Final commit**

```bash
cd "//ARDOUGNE/Data/H/Coding/MuttCode/Python/MuttSniffer"
git add .
git commit -m "feat: MuttSniffer v1 complete — U-Pick-It watcher, eBay scraper, margin dashboard

-MuttNET-"
```

---

## Post-Implementation

**To run MuttSniffer:**
1. Set `DATABASE_URL` in `.env`
2. Set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in `.env`
3. `python run.py` — creates tables, seeds parts, starts on port 5002

**To configure Telegram:**
1. Message @BotFather on Telegram, create a bot, get the token
2. Message your bot, then `curl https://api.telegram.org/bot<TOKEN>/getUpdates` for chat_id
3. Set in `.env`

**To schedule scrapers (Windows Task Scheduler):**
- `python scripts/poll_upickit.py` every 30 minutes
- `python scripts/scrape_ebay.py` once daily at 3am

**MuttDash registration:**
Add to `\\ARDOUGNE\Data\H\Coding\MuttCode\Python\MuttDash\config\tools.json`:
```json
{ "id": "muttsniffer", "name": "MuttSniffer", "url": "http://<YOUR_IP>:5002", "color": "#0A84FF" }
```
