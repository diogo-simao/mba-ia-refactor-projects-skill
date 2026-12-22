import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from loja.erros import ErroAplicacao

logger = logging.getLogger(__name__)


def registrar_tratadores(app):
    @app.errorhandler(ErroAplicacao)
    def erro_aplicacao(erro):
        return jsonify(erro.to_dict()), erro.status_code

    @app.errorhandler(Exception)
    def erro_inesperado(erro):
        if isinstance(erro, HTTPException):
            return erro  # 404/405 de rota inexistente: resposta padrão do Flask, como antes
        logger.exception("Erro não tratado")
        return jsonify({"erro": "Erro interno do servidor"}), 500
