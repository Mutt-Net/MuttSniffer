from unittest.mock import patch
from datetime import datetime
from backend.models import Car, Part, EbayPriceSnapshot, ScrapeRun
from backend.extensions import db


def _seed_part(session):
    p = Part(name='Headlamp', category='Lighting', pull_price=28.00,
             ebay_query='headlamp headlight', applicable_makes=[], applicable_models=[])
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
        db.session.add(Car(car_id='A1', title='FORD FOCUS', details='',
                           url='http://x', fresh=False, first_seen=datetime.utcnow()))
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


def test_poll_upickit_marks_car_removed_when_absent_from_fetch(client, app):
    with app.app_context():
        db.session.add(Car(car_id='GONE1', title='FORD FOCUS', details='',
                           url='http://x', fresh=False, is_vag=False,
                           first_seen=datetime.utcnow()))
        db.session.commit()
    with patch('backend.routes.internal.fetch_vag_cars', return_value=[]):
        with patch('backend.routes.internal.send_telegram'):
            client.post('/api/internal/poll-upickit')
    with client.application.app_context():
        car = Car.query.filter_by(car_id='GONE1').first()
        assert car.removed_at is not None


def test_poll_upickit_keeps_car_active_when_present_in_fetch(client, app):
    with app.app_context():
        db.session.add(Car(car_id='A1', title='VOLKSWAGEN GOLF', details='',
                           url='http://x', fresh=False, is_vag=True,
                           first_seen=datetime.utcnow()))
        db.session.commit()
    mock_cars = [{'car_id': 'A1', 'title': 'VOLKSWAGEN GOLF',
                  'details': '', 'url': 'http://x', 'fresh': False}]
    with patch('backend.routes.internal.fetch_vag_cars', return_value=mock_cars):
        with patch('backend.routes.internal.send_telegram'):
            client.post('/api/internal/poll-upickit')
    with client.application.app_context():
        car = Car.query.filter_by(car_id='A1').first()
        assert car.removed_at is None


def test_poll_upickit_does_not_remark_already_removed_car(client, app):
    original_ts = datetime(2025, 1, 1, 12, 0, 0)
    with app.app_context():
        db.session.add(Car(car_id='OLD1', title='FORD FOCUS', details='',
                           url='http://x', fresh=False, is_vag=False,
                           first_seen=datetime.utcnow(), removed_at=original_ts))
        db.session.commit()
    with patch('backend.routes.internal.fetch_vag_cars', return_value=[]):
        with patch('backend.routes.internal.send_telegram'):
            client.post('/api/internal/poll-upickit')
    with client.application.app_context():
        car = Car.query.filter_by(car_id='OLD1').first()
        assert car.removed_at == original_ts


def test_scrape_ebay_stores_make_on_snapshot(client, app):
    with app.app_context():
        db.session.add(Car(car_id='A1', title='VOLKSWAGEN GOLF', details='',
                           url='http://x', fresh=False, is_vag=True,
                           first_seen=datetime.utcnow()))
        _seed_part(db.session)
    with patch('backend.routes.internal.scrape_sold_prices',
               return_value={'avg_sold_price': 45.00, 'sample_count': 7}) as mock_scrape:
        with patch('backend.routes.internal.time') as mock_time:
            mock_time.sleep = lambda _: None
            r = client.post('/api/internal/scrape-ebay')
    mock_scrape.assert_called_once_with('VOLKSWAGEN headlamp headlight')
    assert r.status_code == 200
    assert r.get_json()['parts_updated'] == 1
    with client.application.app_context():
        snap = EbayPriceSnapshot.query.first()
        assert snap.make == 'VOLKSWAGEN'


def test_scrape_ebay_skips_removed_cars_for_makes(client, app):
    with app.app_context():
        db.session.add(Car(car_id='A1', title='VOLKSWAGEN GOLF', details='',
                           url='http://x', fresh=False, is_vag=True,
                           first_seen=datetime.utcnow(),
                           removed_at=datetime.utcnow()))
        _seed_part(db.session)
    with patch('backend.routes.internal.scrape_sold_prices',
               return_value={'avg_sold_price': 45.00, 'sample_count': 7}) as mock_scrape:
        with patch('backend.routes.internal.time') as mock_time:
            mock_time.sleep = lambda _: None
            r = client.post('/api/internal/scrape-ebay')
    mock_scrape.assert_not_called()
    assert r.get_json()['parts_updated'] == 0


def test_scrape_ebay_deduplicates_makes(client, app):
    with app.app_context():
        db.session.add(Car(car_id='A1', title='VOLKSWAGEN GOLF', details='',
                           url='http://x', fresh=False, first_seen=datetime.utcnow()))
        db.session.add(Car(car_id='A2', title='VOLKSWAGEN POLO', details='',
                           url='http://y', fresh=False, first_seen=datetime.utcnow()))
        _seed_part(db.session)
    with patch('backend.routes.internal.scrape_sold_prices',
               return_value={'avg_sold_price': 45.00, 'sample_count': 7}):
        with patch('backend.routes.internal.time') as mock_time:
            mock_time.sleep = lambda _: None
            r = client.post('/api/internal/scrape-ebay')
    # 2 VW cars → 1 unique make × 1 part = 1 snapshot
    assert r.get_json()['parts_updated'] == 1
    with client.application.app_context():
        assert EbayPriceSnapshot.query.count() == 1
