import logging

from flask import jsonify, request

from loja.controllers.requisicao import ler_corpo_json
from loja.database.conexao import get_db
from loja.erros import ErroValidacao, NaoEncontrado
from loja.models import produto as produto_model

logger = logging.getLogger(__name__)


def listar_produtos():
    produtos = produto_model.listar(get_db())
    logger.info("Listando %s produtos", len(produtos))
    return jsonify({"dados": produtos, "sucesso": True}), 200


def buscar_produto(produto_id):
    produto = produto_model.buscar_por_id(get_db(), produto_id)
    if not produto:
        raise NaoEncontrado("Produto não encontrado", sucesso=False)
    return jsonify({"dados": produto, "sucesso": True}), 200


def criar_produto():
    produto = produto_model.validar(ler_corpo_json())
    produto_id = produto_model.criar(get_db(), produto)
    logger.info("Produto criado com ID %s", produto_id)
    return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201


def atualizar_produto(produto_id):
    conexao = get_db()
    if not produto_model.buscar_por_id(conexao, produto_id):
        raise NaoEncontrado("Produto não encontrado")
    produto = produto_model.validar(ler_corpo_json())
    produto_model.atualizar(conexao, produto_id, produto)
    return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200


def deletar_produto(produto_id):
    conexao = get_db()
    if not produto_model.buscar_por_id(conexao, produto_id):
        raise NaoEncontrado("Produto não encontrado")
    produto_model.deletar(conexao, produto_id)
    logger.info("Produto %s deletado", produto_id)
    return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200


def buscar_produtos():
    termo = request.args.get("q", "")
    categoria = request.args.get("categoria", None)
    preco_min = _parametro_decimal("preco_min")
    preco_max = _parametro_decimal("preco_max")
    resultados = produto_model.buscar(get_db(), termo, categoria, preco_min, preco_max)
    return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200


def _parametro_decimal(nome):
    valor = request.args.get(nome, None)
    if not valor:
        return None
    try:
        return float(valor)
    except ValueError:
        raise ErroValidacao("Parâmetro " + nome + " inválido") from None
