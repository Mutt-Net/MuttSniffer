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
