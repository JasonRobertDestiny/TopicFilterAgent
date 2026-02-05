"""Flask application factory and configuration."""

import atexit

from flask import Flask
from flask_cors import CORS

from app.extensions import db, migrate
from app.config import Config


def create_app(config_class=Config):
    """Create and configure Flask application."""
    app = Flask(__name__, static_folder='static', static_url_path='')
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    CORS(app)

    # Register blueprints
    register_blueprints(app)

    # Create tables
    with app.app_context():
        db.create_all()

    # Initialize scheduler if enabled
    if app.config.get('COLLECTION_ENABLE_SCHEDULE', False):
        from app.core.scheduler import init_scheduler, shutdown_scheduler
        with app.app_context():
            init_scheduler(app)
        atexit.register(shutdown_scheduler)

    # Root route serves SPA
    @app.route('/')
    def index():
        return app.send_static_file('index.html')

    # Health check
    @app.route('/api/health')
    def health():
        return {'status': 'ok', 'service': 'topic-filter-agent'}

    return app


def register_blueprints(app):
    """Register all API blueprints."""
    from app.api.topics import topics_bp
    app.register_blueprint(topics_bp, url_prefix='/api')
