from flask import Blueprint

from controllers import task_controller as controller
from middlewares.auth import require_auth

task_bp = Blueprint('tasks', __name__)
authenticated = require_auth()

# usuário autenticado; PUT e DELETE conferem no service se é o dono da task ou admin
task_bp.add_url_rule('/tasks', view_func=authenticated(controller.list_tasks), methods=['GET'])
task_bp.add_url_rule('/tasks', view_func=authenticated(controller.create_task), methods=['POST'])
task_bp.add_url_rule('/tasks/search', view_func=authenticated(controller.search_tasks), methods=['GET'])
task_bp.add_url_rule('/tasks/stats', view_func=authenticated(controller.task_stats), methods=['GET'])
task_bp.add_url_rule('/tasks/<int:task_id>', view_func=authenticated(controller.get_task), methods=['GET'])
task_bp.add_url_rule('/tasks/<int:task_id>', view_func=authenticated(controller.update_task), methods=['PUT'])
task_bp.add_url_rule('/tasks/<int:task_id>', view_func=authenticated(controller.delete_task), methods=['DELETE'])
