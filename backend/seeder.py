from datetime import datetime
from backend.extensions import db
from backend.models import Part

SEED_PARTS = [
    {'name': 'Headlamp', 'category': 'Lighting', 'pull_price': 28.00,
     'ebay_query': 'VAG VW Audi headlamp headlight',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Rear Lamp (bulb)', 'category': 'Lighting', 'pull_price': 28.00,
     'ebay_query': 'VAG VW Audi rear tail lamp bulb type',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Rear Lamp (LED)', 'category': 'Lighting', 'pull_price': 33.00,
     'ebay_query': 'VAG VW Audi LED rear tail light',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Factory Head Unit', 'category': 'Electronics', 'pull_price': 31.00,
     'ebay_query': 'VW Audi factory radio head unit stereo',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Front Seat (fabric)', 'category': 'Interior', 'pull_price': 41.00,
     'ebay_query': 'VW Audi front seat fabric drivers passenger',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Door Card', 'category': 'Interior', 'pull_price': 11.00,
     'ebay_query': 'VW Audi door card panel trim interior',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Throttle Body', 'category': 'Electronics', 'pull_price': 17.00,
     'ebay_query': 'VW Audi Seat throttle body 1.6 2.0 TDI',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'MAF Sensor', 'category': 'Electronics', 'pull_price': 11.00,
     'ebay_query': 'VW Audi mass air flow sensor MAF',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Tow Bar', 'category': 'Body', 'pull_price': 44.00,
     'ebay_query': 'VW Audi Seat tow bar towing hitch',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Steering Wheel', 'category': 'Interior', 'pull_price': 17.00,
     'ebay_query': 'VW Audi Seat Skoda steering wheel',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Coilpack', 'category': 'Electronics', 'pull_price': 9.00,
     'ebay_query': 'VW Audi coilpack ignition coil',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Front Wing', 'category': 'Body', 'pull_price': 22.00,
     'ebay_query': 'VW Audi Seat front wing panel fender',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Gearbox (manual)', 'category': 'Drivetrain', 'pull_price': 66.00,
     'ebay_query': 'VW Audi manual gearbox transmission 5 speed 6 speed',
     'applicable_makes': [], 'applicable_models': []},
]


def seed_parts():
    if Part.query.count() > 0:
        return
    for data in SEED_PARTS:
        db.session.add(Part(**data, created_at=datetime.utcnow()))
    db.session.commit()
