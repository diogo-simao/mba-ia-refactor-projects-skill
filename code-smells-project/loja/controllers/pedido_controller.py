from flask import g, jsonify, request

from loja.database.conexao import get_db
from loja.erros import AcessoNegado
from loja.models import pedido as pedido_model
from loja.models.usuario import TIPO_ADMIN
from loja.services import pedido_service, relatorio_service
from loja.validacao import validar_pedido, validar_status


def criar_pedido():
    usuario_id, itens = validar_pedido(request.get_json(silent=True))
    if usuario_id != g.usuario["id"] and g.usuario["tipo"] != TIPO_ADMIN:
        raise AcessoNegado("Acesso negado")
    resultado = pedido_service.criar_pedido(get_db(), usuario_id, itens)
    return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201


def listar_pedidos_usuario(usuario_id):
    return jsonify({"dados": pedido_model.listar(get_db(), usuario_id), "sucesso": True}), 200


def listar_todos_pedidos():
    return jsonify({"dados": pedido_model.listar(get_db()), "sucesso": True}), 200


def atualizar_status_pedido(pedido_id):
    status = validar_status(request.get_json(silent=True))
    pedido_service.atualizar_status(get_db(), pedido_id, status)
    return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200


def relatorio_vendas():
    return jsonify({"dados": relatorio_service.relatorio_vendas(get_db()), "sucesso": True}), 200
