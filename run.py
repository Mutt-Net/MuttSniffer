from dotenv import load_dotenv
load_dotenv()
from backend.app import create_app
from backend.extensions import db
from backend.seeder import seed_parts, update_part_queries

app = create_app()

with app.app_context():
    db.create_all()
    seed_parts()
    update_part_queries()

if __name__ == '__main__':
    from waitress import serve
    serve(app, host='0.0.0.0', port=5002, threads=4)
