from flask import Flask
from flask_cors import CORS
import os
from backend.extensions import db


def create_app(test_config=None):
    app = Flask(__name__, static_folder='../frontend/dist', static_url_path='')
    if test_config:
        app.config.update(test_config)
    else:
        db_url = os.environ.get('DATABASE_URL')
        if not db_url:
            raise RuntimeError('DATABASE_URL environment variable is not set')
        app.config['SQLALCHEMY_DATABASE_URI'] = db_url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    CORS(app)
    db.init_app(app)
    from backend.routes import register_routes
    register_routes(app)

    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve_frontend(path):
        return app.send_static_file('index.html')

    return app
