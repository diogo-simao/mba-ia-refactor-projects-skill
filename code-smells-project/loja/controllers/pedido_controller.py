from flask import jsonify

from loja.controllers.requisicao import ler_corpo_json
from loja.database.conexao import get_db
from loja.erros import ErroValidacao
from loja.models import pedido as pedido_model
from loja.services import pedido_service


def criar_pedido():
    usuario_id, itens = pedido_service.validar_pedido(ler_corpo_json())
    resultado = pedido_service.criar_pedido(get_db(), usuario_id, itens)
    return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201


def listar_pedidos_usuario(usuario_id):
    return jsonify({"dados": pedido_model.listar(get_db(), usuario_id), "sucesso": True}), 200


def listar_todos_pedidos():
    return jsonify({"dados": pedido_model.listar(get_db()), "sucesso": True}), 200


def atualizar_status_pedido(pedido_id):
    dados = ler_corpo_json()
    if dados is None:
        raise ErroValidacao("Dados inválidos")
    pedido_service.atualizar_status(get_db(), pedido_id, dados.get("status", ""))
    return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200
