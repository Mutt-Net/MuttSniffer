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


def test_car_removed_at_defaults_none(app):
    with app.app_context():
        car = Car(car_id='X1', title='VOLKSWAGEN GOLF', details='',
                  url='http://x', fresh=False, first_seen=datetime.utcnow())
        db.session.add(car)
        db.session.commit()
        assert car.removed_at is None
        assert car.to_dict()['removed_at'] is None


def test_car_to_dict_includes_removed_at_isostring(app):
    with app.app_context():
        ts = datetime(2025, 1, 15, 12, 0, 0)
        car = Car(car_id='X2', title='FORD FOCUS', details='',
                  url='http://x', fresh=False, first_seen=datetime.utcnow(),
                  removed_at=ts)
        db.session.add(car)
        db.session.commit()
        assert car.to_dict()['removed_at'] == ts.isoformat()


def test_ebay_snapshot_make_stored_and_retrieved(app):
    with app.app_context():
        part = Part(name='Headlamp', category='Lighting', pull_price=28.00,
                    ebay_query='headlamp', applicable_makes=[], applicable_models=[])
        db.session.add(part)
        db.session.commit()
        snap = EbayPriceSnapshot(part_id=part.id, avg_sold_price=45.00,
                                  sample_count=5, make='VOLKSWAGEN',
                                  scraped_at=datetime.utcnow())
        db.session.add(snap)
        db.session.commit()
        fetched = EbayPriceSnapshot.query.first()
        assert fetched.make == 'VOLKSWAGEN'
        assert fetched.to_dict()['make'] == 'VOLKSWAGEN'


def test_ebay_snapshot_make_nullable(app):
    with app.app_context():
        part = Part(name='Headlamp', category='Lighting', pull_price=28.00,
                    ebay_query='headlamp', applicable_makes=[], applicable_models=[])
        db.session.add(part)
        db.session.commit()
        snap = EbayPriceSnapshot(part_id=part.id, avg_sold_price=45.00,
                                  sample_count=5, scraped_at=datetime.utcnow())
        db.session.add(snap)
        db.session.commit()
        assert snap.make is None
        assert snap.to_dict()['make'] is None
