from backend.models import Part
from backend.extensions import db
from backend.seeder import seed_parts, SEED_PARTS, update_part_queries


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


def test_update_part_queries_patches_all_rows(app):
    with app.app_context():
        seed_parts()
        update_part_queries()
        after = Part.query.filter_by(name='Headlamp').first()
        assert after.ebay_query == 'headlamp headlight'


def test_update_part_queries_is_idempotent(app):
    with app.app_context():
        seed_parts()
        update_part_queries()
        update_part_queries()  # second call must not crash or corrupt
        part = Part.query.filter_by(name='Gearbox (manual)').first()
        assert part.ebay_query == 'manual gearbox transmission'
