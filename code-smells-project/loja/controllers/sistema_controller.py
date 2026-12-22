import logging
import sqlite3

from flask import g, jsonify, request

from loja.config import AMBIENTE, VERSAO_API
from loja.database import administracao
from loja.database.conexao import get_db
from loja.erros import ErroValidacao
from loja.models import pedido as pedido_model
from loja.models import produto as produto_model
from loja.models import usuario as usuario_model
from loja.validacao import validar_query_admin

logger = logging.getLogger(__name__)


def index():
    return jsonify({
        "mensagem": "Bem-vindo à API da Loja",
        "versao": VERSAO_API,
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health",
        },
    })


def health_check():
    try:
        db = get_db()
        contagens = {
            "produtos": produto_model.contar(db),
            "usuarios": usuario_model.contar(db),
            "pedidos": pedido_model.contar(db),
        }
    except sqlite3.Error:
        logger.exception("Health check falhou")
        return jsonify({"status": "erro", "detalhes": "Banco de dados indisponível"}), 500
    return jsonify({
        "status": "ok",
        "database": "connected",
        "counts": contagens,
        "versao": VERSAO_API,
        "ambiente": AMBIENTE,
    }), 200


def reset_database():
    administracao.resetar_banco(get_db())
    logger.warning("Banco de dados resetado pelo usuário %s", g.usuario["id"])
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200


def executar_query():
    sql = validar_query_admin(request.get_json(silent=True))
    logger.warning("SQL administrativo executado pelo usuário %s", g.usuario["id"])
    try:
        linhas = administracao.executar_sql(get_db(), sql)
    except sqlite3.Error as erro:
        raise ErroValidacao(str(erro)) from None
    if linhas is not None:
        return jsonify({"dados": linhas, "sucesso": True}), 200
    return jsonify({"mensagem": "Query executada", "sucesso": True}), 200
