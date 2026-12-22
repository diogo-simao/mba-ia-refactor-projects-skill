import logging

from flask import jsonify, request

from loja.database.conexao import get_db
from loja.erros import NaoEncontrado
from loja.models import produto as produto_model
from loja.validacao import validar_filtros_busca, validar_produto

logger = logging.getLogger(__name__)


def _produto_ou_404(db, produto_id, **extra):
    produto = produto_model.buscar_por_id(db, produto_id)
    if produto is None:
        raise NaoEncontrado("Produto não encontrado", **extra)
    return produto


def listar_produtos():
    produtos = produto_model.listar(get_db())
    return jsonify({"dados": produtos, "sucesso": True}), 200


def buscar_produto(produto_id):
    produto = _produto_ou_404(get_db(), produto_id, sucesso=False)
    return jsonify({"dados": produto, "sucesso": True}), 200


def buscar_produtos():
    filtros = validar_filtros_busca(request.args)
    resultados = produto_model.buscar(get_db(), **filtros)
    return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200


def criar_produto():
    dados = validar_produto(request.get_json(silent=True))
    produto_id = produto_model.criar(get_db(), **dados)
    logger.info("Produto criado com ID %s", produto_id)
    return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201


def atualizar_produto(produto_id):
    db = get_db()
    _produto_ou_404(db, produto_id)
    dados = validar_produto(request.get_json(silent=True))
    produto_model.atualizar(db, produto_id, **dados)
    return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200


def deletar_produto(produto_id):
    db = get_db()
    _produto_ou_404(db, produto_id)
    produto_model.deletar(db, produto_id)
    logger.info("Produto %s deletado", produto_id)
    return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200
