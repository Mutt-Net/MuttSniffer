from flask import Blueprint, jsonify
from datetime import datetime, timedelta
from backend.models import Car, Part, EbayPriceSnapshot
from backend.margin import calculate_margin

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.get('/dashboard-summary')
def dashboard_summary():
    cutoff = datetime.utcnow() - timedelta(hours=24)
    recent_new = Car.query.filter(Car.first_seen >= cutoff).order_by(Car.first_seen.desc()).all()

    alerts = [{'message': f"New VAG at U-Pick-It: {c.title}", 'severity': 'urgent'}
              for c in recent_new]

    for car in recent_new:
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

    part_margins = []
    for part in Part.query.all():
        snap = (EbayPriceSnapshot.query.filter_by(part_id=part.id)
                .order_by(EbayPriceSnapshot.scraped_at.desc()).first())
        if snap:
            m = calculate_margin(float(part.pull_price), float(snap.avg_sold_price))
            d = part.to_dict()
            d.update({'ebay_avg': float(snap.avg_sold_price),
                      'margin_cash': m['cash'], 'margin_pct': m['pct']})
            part_margins.append((m['cash'], d))
    part_margins.sort(key=lambda x: x[0], reverse=True)

    return jsonify({
        'alerts': alerts,
        'recent': [c.to_dict() for c in recent_all],
        'upcoming': [d for _, d in part_margins[:5]],
    })
