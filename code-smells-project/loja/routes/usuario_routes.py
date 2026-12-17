from flask import Blueprint

from loja.controllers import usuario_controller as controller

usuario_bp = Blueprint("usuarios", __name__)

usuario_bp.add_url_rule("/usuarios", view_func=controller.listar_usuarios, methods=["GET"])
usuario_bp.add_url_rule("/usuarios/<int:usuario_id>", view_func=controller.buscar_usuario, methods=["GET"])
usuario_bp.add_url_rule("/usuarios", view_func=controller.criar_usuario, methods=["POST"])
usuario_bp.add_url_rule("/login", view_func=controller.login, methods=["POST"])
