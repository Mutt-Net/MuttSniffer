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
