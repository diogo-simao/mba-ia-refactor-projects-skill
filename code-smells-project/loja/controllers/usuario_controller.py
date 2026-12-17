import logging

from flask import jsonify

from loja.controllers.requisicao import ler_corpo_json
from loja.database.conexao import get_db
from loja.erros import ErroValidacao, NaoAutenticado, NaoEncontrado
from loja.models import usuario as usuario_model

logger = logging.getLogger(__name__)


def listar_usuarios():
    return jsonify({"dados": usuario_model.listar(get_db()), "sucesso": True}), 200


def buscar_usuario(usuario_id):
    usuario = usuario_model.buscar_por_id(get_db(), usuario_id)
    if not usuario:
        raise NaoEncontrado("Usuário não encontrado")
    return jsonify({"dados": usuario, "sucesso": True}), 200


def criar_usuario():
    cadastro = usuario_model.validar_cadastro(ler_corpo_json())
    usuario_id = usuario_model.criar(get_db(), cadastro["nome"], cadastro["email"], cadastro["senha"])
    logger.info("Usuário criado com ID %s", usuario_id)
    return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201


def login():
    dados = ler_corpo_json()
    if dados is None:
        raise ErroValidacao("Dados inválidos")
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not email or not senha:
        raise ErroValidacao("Email e senha são obrigatórios")
    if not isinstance(email, str) or not isinstance(senha, str):
        raise ErroValidacao("Dados inválidos")

    usuario = usuario_model.autenticar(get_db(), email, senha)
    if not usuario:
        logger.info("Login recusado")
        raise NaoAutenticado("Email ou senha inválidos", sucesso=False)
    logger.info("Login do usuário %s", usuario["id"])
    return jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK"}), 200
