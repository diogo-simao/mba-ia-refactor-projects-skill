"""Ponto de entrada: monta a aplicação (composition root) e inicia o servidor."""
import logging

from flask import Flask
from flask_cors import CORS

from config import load_config
from database import db
from middlewares.error_handler import register_error_handlers
from middlewares.json_request import ApiRequest
from routes.auth_routes import create_auth_blueprint
from routes.category_routes import category_bp
from routes.health_routes import health_bp
from routes.report_routes import report_bp
from routes.task_routes import task_bp
from routes.user_routes import user_bp
from services.auth_service import AuthService


def create_app(overrides=None):
    config = load_config()
    if overrides:
        config.update(overrides)

    logging.basicConfig(level=config['LOG_LEVEL'], format='%(asctime)s %(levelname)s %(name)s: %(message)s')

    app = Flask(__name__)
    app.request_class = ApiRequest
    app.config.update(config)

    CORS(app, origins=config['CORS_ORIGINS'])
    db.init_app(app)

    auth_service = AuthService(config['SECRET_KEY'], config['TOKEN_TTL_SECONDS'])
    for blueprint in (health_bp, task_bp, user_bp, create_auth_blueprint(auth_service), report_bp, category_bp):
        app.register_blueprint(blueprint)
    register_error_handlers(app)

    with app.app_context():
        db.create_all()

    return app


if __name__ == '__main__':
    application = create_app()
    application.run(
        debug=application.config['DEBUG'],
        host=application.config['HOST'],
        port=application.config['PORT'],
    )
