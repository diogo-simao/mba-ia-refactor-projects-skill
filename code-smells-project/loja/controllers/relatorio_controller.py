from flask import jsonify

from loja.database.conexao import get_db
from loja.services import relatorio_service


def relatorio_vendas():
    return jsonify({"dados": relatorio_service.relatorio_vendas(get_db()), "sucesso": True}), 200
