from flask import Blueprint, jsonify
from backend.models import Car, Part, EbayPriceSnapshot, ScrapeRun
from backend.margin import calculate_margin

summary_bp = Blueprint('summary', __name__)


@summary_bp.get('/summary')
def get_summary():
    total_cars = Car.query.filter(Car.removed_at.is_(None)).count()
    margins = []
    for part in Part.query.all():
        snap = (EbayPriceSnapshot.query.filter_by(part_id=part.id)
                .order_by(EbayPriceSnapshot.scraped_at.desc()).first())
        if snap:
            m = calculate_margin(float(part.pull_price), float(snap.avg_sold_price))
            margins.append(m['pct'])
    avg_margin = round(sum(margins) / len(margins), 1) if margins else None
    last_upickit = (ScrapeRun.query.filter_by(scraper='upickit')
                    .order_by(ScrapeRun.ran_at.desc()).first())
    last_ebay = (ScrapeRun.query.filter_by(scraper='ebay')
                 .order_by(ScrapeRun.ran_at.desc()).first())
    return jsonify({
        'total_cars': total_cars,
        'avg_margin_pct': avg_margin,
        'last_upickit_poll': last_upickit.ran_at.isoformat() if last_upickit else None,
        'last_ebay_scrape': last_ebay.ran_at.isoformat() if last_ebay else None,
    })
