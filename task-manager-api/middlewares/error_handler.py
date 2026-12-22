"""Tratador central: erro da aplicação vira {'error': ...} com o status certo."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from database import db
from errors import AppError

logger = logging.getLogger(__name__)


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        db.session.rollback()
        return jsonify(error.to_dict()), error.status_code

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        # 404 de rota, 405, 415 e JSON malformado mantêm a resposta padrão do Flask
        return error

    @app.errorhandler(Exception)
    def handle_unexpected(error):
        db.session.rollback()
        logger.exception('erro não tratado: %s', type(error).__name__)
        return jsonify({'error': 'Erro interno'}), 500
