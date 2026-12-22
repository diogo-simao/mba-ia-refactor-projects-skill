import logging

from flask import current_app, jsonify, request

from loja.database.conexao import get_db
from loja.erros import NaoAutenticado, NaoEncontrado
from loja.middlewares.auth import usuario_opcional
from loja.models import usuario as usuario_model
from loja.services import usuario_service
from loja.validacao import validar_login, validar_usuario

logger = logging.getLogger(__name__)

CAMPOS_LOGIN = ("id", "nome", "email", "tipo")


def listar_usuarios():
    return jsonify({"dados": usuario_model.listar(get_db()), "sucesso": True}), 200


def buscar_usuario(usuario_id):
    usuario = usuario_model.buscar_por_id(get_db(), usuario_id)
    if usuario is None:
        raise NaoEncontrado("Usuário não encontrado")
    return jsonify({"dados": usuario, "sucesso": True}), 200


def criar_usuario():
    dados = validar_usuario(request.get_json(silent=True))
    usuario_id = usuario_service.criar_usuario(get_db(), dados, solicitante=usuario_opcional())
    logger.info("Usuário %s criado", usuario_id)
    return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201


def login():
    email, senha = validar_login(request.get_json(silent=True))
    auth = current_app.extensions["auth"]
    usuario = auth.autenticar(get_db(), email, senha)
    if usuario is None:
        logger.info("Login recusado")
        raise NaoAutenticado("Email ou senha inválidos", sucesso=False)

    logger.info("Login do usuário %s", usuario["id"])
    dados = {campo: usuario[campo] for campo in CAMPOS_LOGIN}
    dados["token"] = auth.emitir_token(usuario)
    return jsonify({"dados": dados, "sucesso": True, "mensagem": "Login OK"}), 200
