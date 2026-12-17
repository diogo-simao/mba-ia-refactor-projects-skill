"""Regras de task que envolvem usuário e categoria, e as estatísticas de tasks."""
import logging

from database import commit
from errors import NotFoundError
from models.category import Category
from models.task import DONE_STATUS, TASK_STATUSES, Task
from models.user import User
from utils.stats import completion_rate
from utils.time import utcnow
from validators.task_validator import validate_new_task, validate_task_changes

logger = logging.getLogger(__name__)

TASK_NOT_FOUND = 'Task não encontrada'


def user_exists(user_id):
    return User.find(user_id) is not None


def category_exists(category_id):
    return Category.find(category_id) is not None


def get_task(task_id):
    task = Task.find(task_id)
    if task is None:
        raise NotFoundError(TASK_NOT_FOUND)
    return task


def list_tasks():
    return Task.list_all(with_relations=True)


def search_tasks(filters):
    return Task.search(**filters)


def create_task(data):
    fields = validate_new_task(data, user_exists, category_exists)
    task = Task(**fields)
    task.save('Erro ao criar task')
    logger.info('Task criada: %s - %s', task.id, task.title)
    return task


def update_task(task, data):
    fields = validate_task_changes(data, user_exists, category_exists)
    for name, value in fields.items():
        setattr(task, name, value)
    task.updated_at = utcnow()
    commit('Erro ao atualizar')
    logger.info('Task atualizada: %s', task.id)
    return task


def delete_task(task_id):
    task = get_task(task_id)
    task.remove('Erro ao deletar')
    logger.info('Task deletada: %s', task_id)


def task_stats():
    by_status = Task.count_by_status()
    total = sum(by_status.values())
    now = utcnow()
    overdue = sum(1 for task in Task.list_with_due_date() if task.is_overdue(now))
    stats = {status: by_status.get(status, 0) for status in TASK_STATUSES}
    stats.update({
        'total': total,
        'overdue': overdue,
        'completion_rate': completion_rate(stats[DONE_STATUS], total),
    })
    return stats
