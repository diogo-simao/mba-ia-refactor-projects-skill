from flask import Blueprint

from loja.controllers import pedido_controller as controller

pedido_bp = Blueprint("pedidos", __name__)

pedido_bp.add_url_rule("/pedidos", view_func=controller.criar_pedido, methods=["POST"])
pedido_bp.add_url_rule("/pedidos", view_func=controller.listar_todos_pedidos, methods=["GET"])
pedido_bp.add_url_rule(
    "/pedidos/usuario/<int:usuario_id>", view_func=controller.listar_pedidos_usuario, methods=["GET"]
)
pedido_bp.add_url_rule(
    "/pedidos/<int:pedido_id>/status", view_func=controller.atualizar_status_pedido, methods=["PUT"]
)
