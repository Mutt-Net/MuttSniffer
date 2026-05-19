from backend.models import Car, Part, EbayPriceSnapshot
from backend.margin import calculate_margin


def _extract_make(title: str) -> str:
    return title.strip().split()[0].upper()


def compute_picks() -> list[dict]:
    """Profitable car x part opportunities, richest-margin first.

    Shared by the standalone /api/picks endpoint and the MuttDash
    /api/dashboard-summary contract (which maps these into `upcoming`).
    """
    snaps = EbayPriceSnapshot.query.order_by(EbayPriceSnapshot.scraped_at.asc()).all()
    snap_map = {}
    for s in snaps:
        snap_map[(s.part_id, s.make)] = s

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
                    'first_seen': car.first_seen.date().isoformat(),
                })
    picks.sort(key=lambda x: x['margin_cash'], reverse=True)
    return picks
