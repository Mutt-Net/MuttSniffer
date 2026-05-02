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
