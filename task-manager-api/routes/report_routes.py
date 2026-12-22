from flask import Blueprint

from controllers import report_controller as controller
from middlewares.auth import require_auth
from models.user import ADMIN_ROLE

report_bp = Blueprint('reports', __name__)

report_bp.add_url_rule('/reports/summary', view_func=require_auth(ADMIN_ROLE)(controller.summary_report),
                       methods=['GET'])
report_bp.add_url_rule('/reports/user/<int:user_id>',
                       view_func=require_auth(ADMIN_ROLE, owner_param='user_id')(controller.user_report),
                       methods=['GET'])
