from flask import Blueprint, jsonify
from backend.models import Car, Part, EbayPriceSnapshot
from backend.margin import calculate_margin

cars_bp = Blueprint('cars', __name__)


def _extract_make(title: str) -> str:
    return title.strip().split()[0].upper()


def _parts_for_car(car: Car) -> list:
    title = car.title.upper()
    result = []
    for p in Part.query.all():
        makes = p.applicable_makes or []
        models = p.applicable_models or []
        make_ok = not makes or any(m in title for m in makes)
        model_ok = not models or any(m in title for m in models)
        if make_ok and model_ok:
            result.append(p)
    return result


def _enrich_part(part: Part, make: str | None = None) -> dict:
    d = part.to_dict()
    snaps = (EbayPriceSnapshot.query
             .filter_by(part_id=part.id)
             .order_by(EbayPriceSnapshot.scraped_at.desc())
             .limit(10).all())
    if make:
        latest = next((s for s in snaps if s.make == make), None) or \
                 next((s for s in snaps if s.make is None), None)
    else:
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


@cars_bp.get('/cars')
def list_cars():
    cars = Car.query.order_by(Car.first_seen.desc()).all()
    return jsonify([c.to_dict() for c in cars])


@cars_bp.get('/cars/<int:car_id>')
def get_car(car_id: int):
    car = Car.query.get_or_404(car_id)
    data = car.to_dict()
    make = _extract_make(car.title)
    data['parts'] = [_enrich_part(p, make=make) for p in _parts_for_car(car)]
    return jsonify(data)
