from flask import Blueprint, jsonify
from datetime import datetime, timedelta
from backend.models import Car, Part, EbayPriceSnapshot
from backend.margin import calculate_margin
from backend.picks import compute_picks

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.get('/dashboard-summary')
def dashboard_summary():
    cutoff = datetime.utcnow() - timedelta(hours=24)
    recent_new = Car.query.filter(Car.first_seen >= cutoff).order_by(Car.first_seen.desc()).all()

    alerts = [{'title': 'New VAG at U-Pick-It', 'detail': c.title, 'severity': 'urgent'}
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
                        'title': part.name,
                        'detail': f"£{m['cash']:.2f} margin on {car.title}",
                        'severity': 'info',
                    })

    recent_all = Car.query.order_by(Car.first_seen.desc()).limit(5).all()

    upcoming = [
        {
            'title': f"{p['part_name']} on {p['car_title']} — £{p['margin_cash']:.0f}",
            'date': p['first_seen'],
        }
        for p in compute_picks()
    ]

    return jsonify({
        'alerts': alerts,
        'recent': [
            {'tool': 'Sniffer', 'text': c.title, 'timestamp': c.first_seen.isoformat()}
            for c in recent_all
        ],
        'upcoming': upcoming,
    })
