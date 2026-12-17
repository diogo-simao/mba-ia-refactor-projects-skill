from flask import Blueprint

from controllers.auth_controller import create_auth_controller


def create_auth_blueprint(auth_service):
    auth_bp = Blueprint('auth', __name__)
    auth_bp.add_url_rule('/login', view_func=create_auth_controller(auth_service), methods=['POST'])
    return auth_bp
