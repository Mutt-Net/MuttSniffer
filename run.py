from dotenv import load_dotenv
load_dotenv()
import os
from backend.app import create_app
from backend.extensions import db
from backend.seeder import seed_parts, update_part_queries
from backend.telegram import configure as configure_telegram

configure_telegram(
    os.environ.get('TELEGRAM_BOT_TOKEN', ''),
    os.environ.get('TELEGRAM_CHAT_ID', ''),
)

app = create_app()

with app.app_context():
    db.create_all()
    seed_parts()
    update_part_queries()

if __name__ == '__main__':
    from waitress import serve
    serve(app, host='0.0.0.0', port=5002, threads=4)
