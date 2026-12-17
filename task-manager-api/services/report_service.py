"""Relatórios que cruzam tasks, usuários e categorias."""
from datetime import timedelta

from models.category import Category
from models.task import DONE_STATUS, PRIORITY_LABELS, TASK_STATUSES, Task
from models.user import User
from services.user_service import get_user
from utils.stats import completion_rate
from utils.time import utcnow

RECENT_ACTIVITY_DAYS = 7


def _overdue_tasks(now):
    return [task for task in Task.list_with_due_date() if task.is_overdue(now)]


def _user_productivity():
    tasks_per_user = Task.count_by_user()
    done_per_user = Task.count_done_by_user()
    productivity = []
    for user in User.list_all():
        total = tasks_per_user.get(user.id, 0)
        completed = done_per_user.get(user.id, 0)
        productivity.append({
            'user_id': user.id,
            'user_name': user.name,
            'total_tasks': total,
            'completed_tasks': completed,
            'completion_rate': completion_rate(completed, total),
        })
    return productivity


def summary_report():
    now = utcnow()
    by_status = Task.count_by_status()
    by_priority = Task.count_by_priority()
    since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
    overdue = _overdue_tasks(now)

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': sum(by_status.values()),
            'total_users': User.count(),
            'total_categories': Category.count(),
        },
        'tasks_by_status': {status: by_status.get(status, 0) for status in TASK_STATUSES},
        'tasks_by_priority': {label: by_priority.get(level, 0) for level, label in PRIORITY_LABELS.items()},
        'overdue': {
            'count': len(overdue),
            'tasks': [
                {
                    'id': task.id,
                    'title': task.title,
                    'due_date': str(task.due_date),
                    'days_overdue': (now - task.due_date).days,
                }
                for task in overdue
            ],
        },
        'recent_activity': {
            'tasks_created_last_7_days': Task.count(Task.created_at >= since),
            'tasks_completed_last_7_days': Task.count(Task.status == DONE_STATUS, Task.updated_at >= since),
        },
        'user_productivity': _user_productivity(),
    }


def user_report(user_id):
    user = get_user(user_id)
    tasks = Task.list_by_user(user_id)
    now = utcnow()
    by_status = {status: 0 for status in TASK_STATUSES}
    for task in tasks:
        if task.status in by_status:
            by_status[task.status] += 1

    return {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': {
            'total_tasks': len(tasks),
            **by_status,
            'overdue': sum(1 for task in tasks if task.is_overdue(now)),
            'high_priority': sum(1 for task in tasks if task.is_high_priority()),
            'completion_rate': completion_rate(by_status[DONE_STATUS], len(tasks)),
        },
    }
