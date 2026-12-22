from flask import Blueprint

from controllers import auth_controller as controller

auth_bp = Blueprint('auth', __name__)

# público
auth_bp.add_url_rule('/login', view_func=controller.login, methods=['POST'])
