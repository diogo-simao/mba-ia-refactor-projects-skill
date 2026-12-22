import logging

from flask import Flask
from flask_cors import CORS

from loja.config import carregar_config
from loja.database.conexao import abrir_conexao, fechar_db
from loja.database.inicializacao import inicializar_banco
from loja.middlewares.tratador_erros import registrar_tratadores
from loja.routes import pedido_routes, produto_routes, sistema_routes, usuario_routes
from loja.services.auth_service import AuthService


def create_app(config=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.config.update(carregar_config() if config is None else config)
    CORS(app, origins=app.config["CORS_ORIGINS"])

    conexao = abrir_conexao(app.config["DATABASE_PATH"])
    try:
        inicializar_banco(conexao)
    finally:
        conexao.close()

    app.extensions["auth"] = AuthService(app.config["SECRET_KEY"], app.config["TOKEN_TTL_SEGUNDOS"])
    app.teardown_appcontext(fechar_db)
    registrar_tratadores(app)
    for modulo in (produto_routes, usuario_routes, pedido_routes, sistema_routes):
        app.register_blueprint(modulo.bp)
    return app
