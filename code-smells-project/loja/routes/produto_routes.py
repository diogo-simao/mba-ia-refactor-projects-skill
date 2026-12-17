from flask import Blueprint

from loja.controllers import produto_controller as controller

produto_bp = Blueprint("produtos", __name__)

produto_bp.add_url_rule("/produtos", view_func=controller.listar_produtos, methods=["GET"])
produto_bp.add_url_rule("/produtos/busca", view_func=controller.buscar_produtos, methods=["GET"])
produto_bp.add_url_rule("/produtos/<int:produto_id>", view_func=controller.buscar_produto, methods=["GET"])
produto_bp.add_url_rule("/produtos", view_func=controller.criar_produto, methods=["POST"])
produto_bp.add_url_rule("/produtos/<int:produto_id>", view_func=controller.atualizar_produto, methods=["PUT"])
produto_bp.add_url_rule("/produtos/<int:produto_id>", view_func=controller.deletar_produto, methods=["DELETE"])
