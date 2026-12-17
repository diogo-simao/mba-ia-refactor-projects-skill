import logging
import sqlite3

from flask import jsonify

from loja.config import AMBIENTE, VERSAO_API
from loja.database.conexao import get_db
from loja.models import pedido as pedido_model
from loja.models import produto as produto_model
from loja.models import usuario as usuario_model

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
        conexao = get_db()
        contagens = {
            "produtos": produto_model.contar(conexao),
            "usuarios": usuario_model.contar(conexao),
            "pedidos": pedido_model.contar(conexao),
        }
    except sqlite3.Error as erro:
        logger.exception("Health check falhou")
        return jsonify({"status": "erro", "detalhes": str(erro)}), 500
    return jsonify({
        "status": "ok",
        "database": "connected",
        "counts": contagens,
        "versao": VERSAO_API,
        "ambiente": AMBIENTE,
    }), 200
