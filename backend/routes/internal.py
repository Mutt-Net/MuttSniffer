import time
from flask import Blueprint, jsonify
from datetime import datetime
from backend.models import Car, Part, EbayPriceSnapshot, ScrapeRun
from backend.extensions import db
from backend.scrapers.upickit import fetch_vag_cars, WATCHED_MAKES
from backend.scrapers.ebay import scrape_sold_prices
from backend.telegram import send_telegram, format_car_alert

internal_bp = Blueprint('internal', __name__)


def _extract_make(title: str) -> str:
    return title.strip().split()[0].upper()


@internal_bp.post('/internal/poll-upickit')
def poll_upickit():
    cars = fetch_vag_cars()
    new_count = 0
    for car_data in cars:
        if Car.query.filter_by(car_id=car_data['car_id']).first():
            continue
        is_vag = any(make in car_data['title'].upper() for make in WATCHED_MAKES)
        db.session.add(Car(
            car_id=car_data['car_id'],
            title=car_data['title'],
            details=car_data.get('details', ''),
            url=car_data['url'],
            fresh=car_data.get('fresh', False),
            is_vag=is_vag,
            first_seen=datetime.utcnow(),
        ))
        send_telegram(format_car_alert(car_data, is_vag=is_vag))
        new_count += 1

    fetched_ids = {c['car_id'] for c in cars}
    for car in Car.query.filter(Car.removed_at.is_(None)).all():
        if car.car_id not in fetched_ids:
            car.removed_at = datetime.utcnow()

    db.session.add(ScrapeRun(scraper='upickit', ran_at=datetime.utcnow()))
    db.session.commit()
    return jsonify({'new_cars': new_count})


@internal_bp.post('/internal/scrape-ebay')
def scrape_ebay():
    active_cars = Car.query.filter(Car.removed_at.is_(None)).all()
    makes = {_extract_make(c.title) for c in active_cars}
    parts = Part.query.all()
    success_count = 0
    first = True
    for make in makes:
        for part in parts:
            if not first:
                time.sleep(2)
            first = False
            result = scrape_sold_prices(f"{make} {part.ebay_query}")
            if not result:
                print(f"[EBAY] No results for {make} {part.name}, skipping")
                continue
            db.session.add(EbayPriceSnapshot(
                part_id=part.id,
                make=make,
                avg_sold_price=result['avg_sold_price'],
                sample_count=result['sample_count'],
                scraped_at=datetime.utcnow(),
            ))
            success_count += 1
    db.session.add(ScrapeRun(scraper='ebay', ran_at=datetime.utcnow()))
    db.session.commit()
    return jsonify({'parts_updated': success_count})
