import logging

from database import commit, db
from errors import ForbiddenError, NotFoundError, ValidationError
from models.category import Category
from models.task import STATUS_CANCELLED, STATUS_DONE, STATUS_IN_PROGRESS, STATUS_PENDING, Task, completion_rate
from models.user import User
from utils.dates import utc_now
from validators import task_validator
from validators.common import INVALID_DATA

logger = logging.getLogger(__name__)

TASK_NOT_FOUND = 'Task não encontrada'


def _ensure_reference(model, reference_id, message):
    if not isinstance(reference_id, (int, str)):
        raise ValidationError(INVALID_DATA)
    if model.find(reference_id) is None:
        raise NotFoundError(message)


def _check_references(user_id, category_id):
    if user_id:
        _ensure_reference(User, user_id, 'Usuário não encontrado')
    if category_id:
        _ensure_reference(Category, category_id, 'Categoria não encontrada')


def get_or_404(task_id):
    task = Task.find(task_id)
    if task is None:
        raise NotFoundError(TASK_NOT_FOUND)
    return task


def _ensure_can_modify(task, requester):
    if not requester.is_admin() and task.user_id != requester.id:
        raise ForbiddenError('Acesso negado')


def list_tasks():
    now = utc_now()
    return [
        {
            **task.to_dict(),
            'overdue': task.is_overdue(now),
            'user_name': task.user.name if task.user else None,
            'category_name': task.category.name if task.category else None,
        }
        for task in Task.all_with_relations()
    ]


def get_task(task_id):
    task = get_or_404(task_id)
    return {**task.to_dict(), 'overdue': task.is_overdue()}


def search_tasks(args):
    filters = task_validator.validate_search(args)
    return [task.to_dict() for task in Task.search(**filters)]


def create_task(data):
    values = task_validator.validate_create(data, _check_references)
    task = Task(**values)
    db.session.add(task)
    commit('Erro ao criar task')
    logger.info('task criada: id=%s', task.id)
    return task


def update_task(task_id, data, requester):
    task = get_or_404(task_id)
    _ensure_can_modify(task, requester)
    values = task_validator.validate_update(data, _check_references)
    for field, value in values.items():
        setattr(task, field, value)
    task.updated_at = utc_now()
    commit('Erro ao atualizar')
    logger.info('task atualizada: id=%s', task.id)
    return task


def delete_task(task_id, requester):
    task = get_or_404(task_id)
    _ensure_can_modify(task, requester)
    db.session.delete(task)
    commit('Erro ao deletar')
    logger.info('task deletada: id=%s', task_id)


def task_stats():
    by_status = Task.count_by(Task.status)
    total = Task.count()
    done = by_status.get(STATUS_DONE, 0)
    now = utc_now()
    return {
        'total': total,
        'pending': by_status.get(STATUS_PENDING, 0),
        'in_progress': by_status.get(STATUS_IN_PROGRESS, 0),
        'done': done,
        'cancelled': by_status.get(STATUS_CANCELLED, 0),
        'overdue': sum(1 for task in Task.open_with_due_date() if task.is_overdue(now)),
        'completion_rate': completion_rate(done, total),
    }
