from flask import Blueprint

from loja.controllers import pedido_controller as c
from loja.middlewares.auth import require_auth
from loja.models.usuario import TIPO_ADMIN

bp = Blueprint("pedidos", __name__)

# POST /pedidos: qualquer usuário autenticado; o controller confere se o usuario_id é dele.
bp.add_url_rule("/pedidos", "criar_pedido", require_auth()(c.criar_pedido), methods=["POST"])
bp.add_url_rule("/pedidos", "listar_todos_pedidos", require_auth(TIPO_ADMIN)(c.listar_todos_pedidos), methods=["GET"])
bp.add_url_rule(
    "/pedidos/usuario/<int:usuario_id>", "listar_pedidos_usuario",
    require_auth(TIPO_ADMIN, dono_param="usuario_id")(c.listar_pedidos_usuario), methods=["GET"],
)
bp.add_url_rule(
    "/pedidos/<int:pedido_id>/status", "atualizar_status_pedido",
    require_auth(TIPO_ADMIN)(c.atualizar_status_pedido), methods=["PUT"],
)
bp.add_url_rule("/relatorios/vendas", "relatorio_vendas", require_auth(TIPO_ADMIN)(c.relatorio_vendas), methods=["GET"])
