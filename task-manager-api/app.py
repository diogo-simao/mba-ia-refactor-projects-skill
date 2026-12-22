"""Ponto de entrada: monta a aplicação (composition root) e inicia o servidor."""
import logging

from flask import Flask
from flask_cors import CORS

import models  # noqa: F401  registra as entidades antes do create_all
from config import load_config
from database import db
from middlewares.error_handler import register_error_handlers
from routes import register_routes
from services.auth_service import AuthService


def create_app(config=None):
    config = config or load_config()
    logging.basicConfig(level=config['LOG_LEVEL'], format='%(asctime)s %(levelname)s %(name)s: %(message)s')

    app = Flask(__name__)
    app.config.update(config)
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {'hide_parameters': True}

    CORS(app, origins=config['CORS_ORIGINS'])
    db.init_app(app)
    app.extensions['auth_service'] = AuthService(config['SECRET_KEY'], config['TOKEN_TTL_SECONDS'])

    register_routes(app)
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
