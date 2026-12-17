"""Fábrica da aplicação (composition root)."""
from flask import Flask
from flask_cors import CORS

from loja.config import carregar_config
from loja.database.conexao import fechar_db
from loja.database.inicializacao import inicializar_banco
from loja.middlewares.tratador_erros import registrar_tratadores_erro
from loja.routes.pedido_routes import pedido_bp
from loja.routes.produto_routes import produto_bp
from loja.routes.sistema_routes import sistema_bp
from loja.routes.usuario_routes import usuario_bp


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(carregar_config())
    if config:
        app.config.update(config)

    CORS(app)
    app.teardown_appcontext(fechar_db)
    registrar_tratadores_erro(app)
    for blueprint in (sistema_bp, produto_bp, usuario_bp, pedido_bp):
        app.register_blueprint(blueprint)

    inicializar_banco(app.config["DB_PATH"])
    return app
