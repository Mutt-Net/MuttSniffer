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


def test_picks_excludes_removed_cars(client, app):
    with app.app_context():
        db.session.add(Car(car_id='A1', title='VOLKSWAGEN GOLF', details='',
                           url='http://x', fresh=False, is_vag=True,
                           first_seen=datetime.utcnow(),
                           removed_at=datetime.utcnow()))
        part = Part(name='Gearbox', category='Drivetrain', pull_price=66.00,
                    ebay_query='gearbox', applicable_makes=[], applicable_models=[])
        db.session.add(part)
        db.session.commit()
        db.session.add(EbayPriceSnapshot(part_id=part.id, avg_sold_price=396.00,
                                          sample_count=5, scraped_at=datetime.utcnow()))
        db.session.commit()
    data = client.get('/api/dashboard-summary').get_json()
    assert data['picks'] == []


def test_picks_uses_make_specific_snapshot_over_generic(client, app):
    with app.app_context():
        car = Car(car_id='A1', title='VOLKSWAGEN GOLF', details='',
                  url='http://x', fresh=False, is_vag=True,
                  first_seen=datetime.utcnow())
        db.session.add(car)
        part = Part(name='Gearbox', category='Drivetrain', pull_price=66.00,
                    ebay_query='gearbox', applicable_makes=[], applicable_models=[])
        db.session.add(part)
        db.session.commit()
        db.session.add(EbayPriceSnapshot(part_id=part.id, make='VOLKSWAGEN',
                                          avg_sold_price=400.00, sample_count=5,
                                          scraped_at=datetime.utcnow()))
        db.session.add(EbayPriceSnapshot(part_id=part.id, make=None,
                                          avg_sold_price=100.00, sample_count=5,
                                          scraped_at=datetime.utcnow()))
        db.session.commit()
    data = client.get('/api/dashboard-summary').get_json()
    assert len(data['picks']) == 1
    assert data['picks'][0]['ebay_avg'] == 400.00


def test_picks_falls_back_to_generic_when_no_make_snap(client, app):
    with app.app_context():
        car = Car(car_id='A1', title='FORD FOCUS', details='',
                  url='http://x', fresh=False, is_vag=False,
                  first_seen=datetime.utcnow())
        db.session.add(car)
        part = Part(name='Headlamp', category='Lighting', pull_price=28.00,
                    ebay_query='headlamp', applicable_makes=[], applicable_models=[])
        db.session.add(part)
        db.session.commit()
        db.session.add(EbayPriceSnapshot(part_id=part.id, make=None,
                                          avg_sold_price=55.00, sample_count=5,
                                          scraped_at=datetime.utcnow()))
        db.session.commit()
    data = client.get('/api/dashboard-summary').get_json()
    assert len(data['picks']) == 1
    assert data['picks'][0]['ebay_avg'] == 55.00


def test_picks_uses_most_recent_make_snapshot(client, app):
    with app.app_context():
        car = Car(car_id='A1', title='VOLKSWAGEN GOLF', details='',
                  url='http://x', fresh=False, is_vag=True,
                  first_seen=datetime.utcnow())
        db.session.add(car)
        part = Part(name='Gearbox', category='Drivetrain', pull_price=66.00,
                    ebay_query='gearbox', applicable_makes=[], applicable_models=[])
        db.session.add(part)
        db.session.commit()
        older = EbayPriceSnapshot(part_id=part.id, make='VOLKSWAGEN',
                                   avg_sold_price=200.00, sample_count=3,
                                   scraped_at=datetime(2025, 1, 1, 10, 0, 0))
        newer = EbayPriceSnapshot(part_id=part.id, make='VOLKSWAGEN',
                                   avg_sold_price=400.00, sample_count=5,
                                   scraped_at=datetime(2025, 6, 1, 10, 0, 0))
        db.session.add_all([older, newer])
        db.session.commit()
    data = client.get('/api/dashboard-summary').get_json()
    assert len(data['picks']) == 1
    assert data['picks'][0]['ebay_avg'] == 400.00
