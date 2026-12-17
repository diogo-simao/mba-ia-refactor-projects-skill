import logging
import sqlite3

from flask import jsonify

from loja.controllers.requisicao import ler_corpo_json
from loja.database import administracao
from loja.database.conexao import get_db
from loja.erros import ErroValidacao

logger = logging.getLogger(__name__)


def reset_database():
    administracao.limpar_tabelas(get_db())
    logger.warning("Banco de dados resetado por rota administrativa")
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200


def executar_query():
    dados = ler_corpo_json() or {}
    sql = dados.get("sql", "")
    if not sql or not isinstance(sql, str):
        raise ErroValidacao("Query não informada")
    try:
        linhas = administracao.executar_sql(get_db(), sql)
    except sqlite3.Error as erro:
        raise ErroValidacao(str(erro)) from erro
    if linhas is not None:
        return jsonify({"dados": linhas, "sucesso": True}), 200
    return jsonify({"mensagem": "Query executada", "sucesso": True}), 200
