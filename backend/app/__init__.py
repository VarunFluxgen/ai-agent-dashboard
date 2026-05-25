"""AI Agent Dashboard - Flask Application Factory"""

import os
import logging
from flask import Flask
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_app():
    """Create and configure Flask application"""
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
    app.config['DEBUG'] = os.getenv('DEBUG', 'false').lower() == 'true'
    app.config['SESSION_COOKIE_SAMESITE'] = 'None'  # Allow cross-origin cookie
    app.config['SESSION_COOKIE_SECURE'] = False       # Allow HTTP (localhost)

    CORS(app, resources={
        r"/api/*": {
            "origins": ["http://localhost:5173", "http://localhost:3000"],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization", "X-Session-ID"],
            "supports_credentials": True
        }
    })

    from backend.app.api.health import health_bp
    from backend.app.api.auth import auth_bp
    from backend.app.api.chat import chat_bp
    from backend.app.api.skills import skills_bp
    from backend.app.api.insights import insights_bp
    from backend.app.api.landing_page import landing_page_bp

    app.register_blueprint(health_bp, url_prefix='/api')
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(chat_bp, url_prefix='/api')
    app.register_blueprint(skills_bp, url_prefix='/api')
    app.register_blueprint(insights_bp, url_prefix='/api')
    app.register_blueprint(landing_page_bp, url_prefix='/api')

    logger.info("Flask application initialized")
    return app


# Create app instance for gunicorn
app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)
