import os

from flask import Flask
from dotenv import load_dotenv

from app.config import Config
from app.extensions import db, migrate, limiter, jwt


def create_app():
    _root_env = os.path.join(os.path.dirname(__file__), '..', '..', '.env')
    load_dotenv(os.path.abspath(_root_env))
    load_dotenv()
    app = Flask(__name__, template_folder='templates', static_folder='static')
    app.config.from_object(Config)

    inst = os.path.abspath(os.path.join(app.root_path, '..', 'instance'))
    os.makedirs(inst, exist_ok=True)
    # Ensure SQLite parent dir exists when URI points at /app/instance/...
    db_uri = app.config.get('SQLALCHEMY_DATABASE_URI', '')
    if db_uri.startswith('sqlite:///'):
        db_path = db_uri.replace('sqlite:///', '', 1)
        if db_path.startswith('/'):
            os.makedirs(os.path.dirname(db_path), exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    limiter.init_app(app)

    from app.api import api_bp
    from app.admin.routes import admin_bp

    app.register_blueprint(api_bp)
    app.register_blueprint(admin_bp)

    @app.route('/')
    def index():
        return {
            'service': 'Virtual Card Sandbox API',
            'disclaimer': 'Fictional educational system only. No real money.',
            'endpoints': [
                'POST /create-card',
                'POST /validate-card',
                'POST /charge-card',
                'POST /freeze-card',
                'GET /card-balance',
                'GET /transaction-history',
            ],
            'admin_ui': '/admin/dashboard',
        }

    with app.app_context():
        db.create_all()
        from app.db_upgrade import ensure_card_schema
        ensure_card_schema(db)

    return app
