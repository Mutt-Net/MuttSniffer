from backend.extensions import db
from datetime import datetime


class Car(db.Model):
    __tablename__ = 'car'
    id = db.Column(db.Integer, primary_key=True)
    car_id = db.Column(db.String(20), unique=True, nullable=False)
    title = db.Column(db.String(300), nullable=False)
    details = db.Column(db.String(500), default='')
    url = db.Column(db.String(300), nullable=False)
    fresh = db.Column(db.Boolean, default=False)
    is_vag = db.Column(db.Boolean, default=False)
    first_seen = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    removed_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'car_id': self.car_id,
            'title': self.title,
            'details': self.details,
            'url': self.url,
            'fresh': self.fresh,
            'is_vag': self.is_vag,
            'first_seen': self.first_seen.isoformat(),
            'removed_at': self.removed_at.isoformat() if self.removed_at else None,
        }


class Part(db.Model):
    __tablename__ = 'part'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    pull_price = db.Column(db.Numeric(8, 2), nullable=False)
    ebay_query = db.Column(db.String(300), nullable=False)
    applicable_makes = db.Column(db.JSON, default=list)
    applicable_models = db.Column(db.JSON, default=list)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category,
            'pull_price': float(self.pull_price),
            'ebay_query': self.ebay_query,
            'applicable_makes': self.applicable_makes or [],
            'applicable_models': self.applicable_models or [],
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class EbayPriceSnapshot(db.Model):
    __tablename__ = 'ebay_price_snapshot'
    id = db.Column(db.Integer, primary_key=True)
    part_id = db.Column(db.Integer, db.ForeignKey('part.id'), nullable=False)
    avg_sold_price = db.Column(db.Numeric(8, 2), nullable=False)
    sample_count = db.Column(db.Integer, nullable=False)
    scraped_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    make = db.Column(db.String(50), nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'part_id': self.part_id,
            'avg_sold_price': float(self.avg_sold_price),
            'sample_count': self.sample_count,
            'scraped_at': self.scraped_at.isoformat(),
            'make': self.make,
        }


class ScrapeRun(db.Model):
    __tablename__ = 'scrape_run'
    id = db.Column(db.Integer, primary_key=True)
    scraper = db.Column(db.String(50), nullable=False)
    ran_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
