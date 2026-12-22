from flask import Blueprint

from loja.controllers import produto_controller as c
from loja.middlewares.auth import require_auth
from loja.models.usuario import TIPO_ADMIN

bp = Blueprint("produtos", __name__)

# Catálogo público; alterações só por administrador.
bp.add_url_rule("/produtos", "listar_produtos", c.listar_produtos, methods=["GET"])
bp.add_url_rule("/produtos/busca", "buscar_produtos", c.buscar_produtos, methods=["GET"])
bp.add_url_rule("/produtos/<int:produto_id>", "buscar_produto", c.buscar_produto, methods=["GET"])
bp.add_url_rule("/produtos", "criar_produto", require_auth(TIPO_ADMIN)(c.criar_produto), methods=["POST"])
bp.add_url_rule("/produtos/<int:produto_id>", "atualizar_produto", require_auth(TIPO_ADMIN)(c.atualizar_produto), methods=["PUT"])
bp.add_url_rule("/produtos/<int:produto_id>", "deletar_produto", require_auth(TIPO_ADMIN)(c.deletar_produto), methods=["DELETE"])
