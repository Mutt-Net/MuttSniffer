from flask import Blueprint, jsonify
from datetime import datetime, timedelta
from backend.models import Car, Part, EbayPriceSnapshot
from backend.margin import calculate_margin

dashboard_bp = Blueprint('dashboard', __name__)


def _extract_make(title: str) -> str:
    return title.strip().split()[0].upper()


@dashboard_bp.get('/dashboard-summary')
def dashboard_summary():
    cutoff = datetime.utcnow() - timedelta(hours=24)
    recent_new = Car.query.filter(Car.first_seen >= cutoff).order_by(Car.first_seen.desc()).all()

    alerts = [{'message': f"New VAG at U-Pick-It: {c.title}", 'severity': 'urgent'}
              for c in recent_new if c.is_vag]

    for car in [c for c in recent_new if c.is_vag]:
        title = car.title.upper()
        for part in Part.query.all():
            makes = part.applicable_makes or []
            models = part.applicable_models or []
            if makes and not any(m in title for m in makes):
                continue
            if models and not any(m in title for m in models):
                continue
            snap = (EbayPriceSnapshot.query.filter_by(part_id=part.id)
                    .order_by(EbayPriceSnapshot.scraped_at.desc()).first())
            if snap:
                m = calculate_margin(float(part.pull_price), float(snap.avg_sold_price))
                if m['cash'] > 20:
                    alerts.append({
                        'message': f"{part.name} on {car.title}: £{m['cash']:.2f} margin",
                        'severity': 'info',
                    })

    recent_all = Car.query.order_by(Car.first_seen.desc()).limit(5).all()

    snaps = EbayPriceSnapshot.query.order_by(EbayPriceSnapshot.scraped_at.desc()).all()
    snap_map = {}
    for s in reversed(snaps):
        snap_map[(s.part_id, s.make)] = s
        if s.make is None:
            snap_map[(s.part_id, None)] = s

    all_parts = Part.query.all()
    picks = []
    for car in Car.query.filter(Car.removed_at.is_(None)).all():
        title = car.title.upper()
        make = _extract_make(car.title)
        for part in all_parts:
            makes = part.applicable_makes or []
            models = part.applicable_models or []
            if makes and not any(m in title for m in makes):
                continue
            if models and not any(m in title for m in models):
                continue
            snap = snap_map.get((part.id, make)) or snap_map.get((part.id, None))
            if not snap:
                continue
            m = calculate_margin(float(part.pull_price), float(snap.avg_sold_price))
            if m['cash'] > 0:
                picks.append({
                    'car_id': car.id,
                    'car_title': car.title,
                    'part_id': part.id,
                    'part_name': part.name,
                    'pull_price': float(part.pull_price),
                    'ebay_avg': float(snap.avg_sold_price),
                    'margin_cash': m['cash'],
                    'margin_pct': m['pct'],
                })
    picks.sort(key=lambda x: x['margin_cash'], reverse=True)

    return jsonify({
        'alerts': alerts,
        'recent': [c.to_dict() for c in recent_all],
        'picks': picks,
    })
