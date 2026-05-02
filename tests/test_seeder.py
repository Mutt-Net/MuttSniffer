from backend.models import Part
from backend.seeder import seed_parts, SEED_PARTS


def test_seed_parts_creates_all(app):
    with app.app_context():
        seed_parts()
        assert Part.query.count() == len(SEED_PARTS)


def test_seed_parts_is_idempotent(app):
    with app.app_context():
        seed_parts()
        seed_parts()
        assert Part.query.count() == len(SEED_PARTS)


def test_seeded_parts_have_pull_prices(app):
    with app.app_context():
        seed_parts()
        assert all(float(p.pull_price) > 0 for p in Part.query.all())
