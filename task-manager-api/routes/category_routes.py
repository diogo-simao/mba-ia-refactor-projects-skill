from flask import Blueprint

from controllers import category_controller as controller
from middlewares.auth import require_auth
from models.user import ADMIN_ROLE

category_bp = Blueprint('categories', __name__)
admin_only = require_auth(ADMIN_ROLE)

# público
category_bp.add_url_rule('/categories', view_func=controller.list_categories, methods=['GET'])
# administrador
category_bp.add_url_rule('/categories', view_func=admin_only(controller.create_category), methods=['POST'])
category_bp.add_url_rule('/categories/<int:cat_id>', view_func=admin_only(controller.update_category), methods=['PUT'])
category_bp.add_url_rule('/categories/<int:cat_id>', view_func=admin_only(controller.delete_category),
                         methods=['DELETE'])
