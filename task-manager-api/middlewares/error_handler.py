"""Tratador central de erros: formato {"error": ...} da API, detalhe só no log."""
from flask import jsonify
from werkzeug.exceptions import HTTPException

from database import db
from errors import ApiError

INTERNAL_ERROR = 'Erro interno'


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def handle_api_error(error):
        return jsonify(error.to_dict()), error.status_code

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        # 404 de rota, 405, 415 e JSON malformado mantêm a resposta padrão do Flask.
        return error

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        db.session.rollback()
        app.logger.exception('Erro não tratado')
        return jsonify({'error': INTERNAL_ERROR}), 500
