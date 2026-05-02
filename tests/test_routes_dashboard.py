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
