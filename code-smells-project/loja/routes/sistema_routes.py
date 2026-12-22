from flask import Blueprint

from loja.controllers import sistema_controller as c
from loja.middlewares.auth import require_auth
from loja.models.usuario import TIPO_ADMIN

bp = Blueprint("sistema", __name__)

bp.add_url_rule("/", "index", c.index, methods=["GET"])
bp.add_url_rule("/health", "health_check", c.health_check, methods=["GET"])
bp.add_url_rule("/admin/reset-db", "reset_database", require_auth(TIPO_ADMIN)(c.reset_database), methods=["POST"])
bp.add_url_rule("/admin/query", "executar_query", require_auth(TIPO_ADMIN)(c.executar_query), methods=["POST"])
