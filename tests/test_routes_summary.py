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
