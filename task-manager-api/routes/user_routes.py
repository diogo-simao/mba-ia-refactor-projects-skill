from flask import Blueprint

from controllers import user_controller as controller
from middlewares.auth import require_auth
from models.user import ADMIN_ROLE

user_bp = Blueprint('users', __name__)
admin_only = require_auth(ADMIN_ROLE)
owner_or_admin = require_auth(ADMIN_ROLE, owner_param='user_id')

user_bp.add_url_rule('/users', view_func=admin_only(controller.list_users), methods=['GET'])
# público: cadastro com o papel padrão (outro papel exige token de admin)
user_bp.add_url_rule('/users', view_func=controller.create_user, methods=['POST'])
user_bp.add_url_rule('/users/<int:user_id>', view_func=owner_or_admin(controller.get_user), methods=['GET'])
user_bp.add_url_rule('/users/<int:user_id>', view_func=owner_or_admin(controller.update_user), methods=['PUT'])
user_bp.add_url_rule('/users/<int:user_id>', view_func=owner_or_admin(controller.delete_user), methods=['DELETE'])
user_bp.add_url_rule('/users/<int:user_id>/tasks', view_func=require_auth()(controller.get_user_tasks), methods=['GET'])
