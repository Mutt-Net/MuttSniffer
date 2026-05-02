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
