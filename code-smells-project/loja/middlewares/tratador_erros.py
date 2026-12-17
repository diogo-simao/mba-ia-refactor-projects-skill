"""Tratador central: erro de domínio vira 4xx no formato {"erro": ...}; o resto vira 500 com detalhe só no log."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from loja.erros import ErroApi

logger = logging.getLogger(__name__)


def registrar_tratadores_erro(app):
    @app.errorhandler(ErroApi)
    def tratar_erro_api(erro):
        return jsonify(erro.para_dict()), erro.status_code

    @app.errorhandler(Exception)
    def tratar_erro_inesperado(erro):
        if isinstance(erro, HTTPException):
            return erro  # 404/405 de rota continuam com a resposta padrão do Flask
        logger.exception("Erro não tratado")
        return jsonify({"erro": "Erro interno do servidor"}), 500
