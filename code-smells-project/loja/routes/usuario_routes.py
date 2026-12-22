from flask import Blueprint

from loja.controllers import usuario_controller as c
from loja.middlewares.auth import require_auth
from loja.models.usuario import TIPO_ADMIN

bp = Blueprint("usuarios", __name__)

bp.add_url_rule("/usuarios", "listar_usuarios", require_auth(TIPO_ADMIN)(c.listar_usuarios), methods=["GET"])
bp.add_url_rule("/usuarios/<int:usuario_id>", "buscar_usuario", require_auth(TIPO_ADMIN, dono_param="usuario_id")(c.buscar_usuario), methods=["GET"])
bp.add_url_rule("/usuarios", "criar_usuario", c.criar_usuario, methods=["POST"])
bp.add_url_rule("/login", "login", c.login, methods=["POST"])
