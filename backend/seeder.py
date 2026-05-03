from datetime import datetime
from backend.extensions import db
from backend.models import Part

SEED_PARTS = [
    {'name': 'Headlamp', 'category': 'Lighting', 'pull_price': 28.00,
     'ebay_query': 'headlamp headlight',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Rear Lamp (bulb)', 'category': 'Lighting', 'pull_price': 28.00,
     'ebay_query': 'rear tail lamp bulb',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Rear Lamp (LED)', 'category': 'Lighting', 'pull_price': 33.00,
     'ebay_query': 'LED rear tail light',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Factory Head Unit', 'category': 'Electronics', 'pull_price': 31.00,
     'ebay_query': 'factory radio head unit stereo',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Front Seat (fabric)', 'category': 'Interior', 'pull_price': 41.00,
     'ebay_query': 'front seat fabric',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Door Card', 'category': 'Interior', 'pull_price': 11.00,
     'ebay_query': 'door card panel trim',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Throttle Body', 'category': 'Electronics', 'pull_price': 17.00,
     'ebay_query': 'throttle body',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'MAF Sensor', 'category': 'Electronics', 'pull_price': 11.00,
     'ebay_query': 'mass air flow sensor MAF',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Tow Bar', 'category': 'Body', 'pull_price': 44.00,
     'ebay_query': 'tow bar towing hitch',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Steering Wheel', 'category': 'Interior', 'pull_price': 17.00,
     'ebay_query': 'steering wheel',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Coilpack', 'category': 'Electronics', 'pull_price': 9.00,
     'ebay_query': 'coilpack ignition coil',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Front Wing', 'category': 'Body', 'pull_price': 22.00,
     'ebay_query': 'front wing panel fender',
     'applicable_makes': [], 'applicable_models': []},
    {'name': 'Gearbox (manual)', 'category': 'Drivetrain', 'pull_price': 66.00,
     'ebay_query': 'manual gearbox transmission',
     'applicable_makes': [], 'applicable_models': []},
]


def seed_parts():
    if Part.query.count() > 0:
        return
    for data in SEED_PARTS:
        db.session.add(Part(**data, created_at=datetime.utcnow()))
    db.session.commit()


UPDATED_QUERIES = {row['name']: row['ebay_query'] for row in SEED_PARTS}


def update_part_queries():
    for part in Part.query.all():
        if part.name in UPDATED_QUERIES:
            part.ebay_query = UPDATED_QUERIES[part.name]
    db.session.commit()
