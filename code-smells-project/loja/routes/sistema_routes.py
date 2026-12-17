"""Rotas de sistema: boas-vindas, saúde, relatório e administração."""
from flask import Blueprint

from loja.controllers import admin_controller, relatorio_controller, sistema_controller
from loja.middlewares.admin import exigir_admin

sistema_bp = Blueprint("sistema", __name__)

sistema_bp.add_url_rule("/", view_func=sistema_controller.index, methods=["GET"])
sistema_bp.add_url_rule("/health", view_func=sistema_controller.health_check, methods=["GET"])
sistema_bp.add_url_rule("/relatorios/vendas", view_func=relatorio_controller.relatorio_vendas, methods=["GET"])
sistema_bp.add_url_rule("/admin/reset-db", view_func=exigir_admin(admin_controller.reset_database), methods=["POST"])
sistema_bp.add_url_rule("/admin/query", view_func=exigir_admin(admin_controller.executar_query), methods=["POST"])
