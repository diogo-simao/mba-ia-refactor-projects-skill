from datetime import timedelta

from models.category import Category
from models.task import (
    HIGH_PRIORITY_MAX, STATUS_CANCELLED, STATUS_DONE, STATUS_IN_PROGRESS, STATUS_PENDING,
    Task, completion_rate,
)
from models.user import User
from services.user_service import get_or_404 as get_user_or_404
from utils.dates import utc_now

RECENT_ACTIVITY_DAYS = 7
PRIORITY_LABELS = {1: 'critical', 2: 'high', 3: 'medium', 4: 'low', 5: 'minimal'}
REPORTED_STATUSES = (STATUS_PENDING, STATUS_IN_PROGRESS, STATUS_DONE, STATUS_CANCELLED)


def _overdue_tasks(now, *conditions):
    return [task for task in Task.open_with_due_date(*conditions) if task.is_overdue(now)]


def summary_report():
    now = utc_now()
    by_status = Task.count_by(Task.status)
    by_priority = Task.count_by(Task.priority)
    overdue = _overdue_tasks(now)
    recent_since = now - timedelta(days=RECENT_ACTIVITY_DAYS)

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': Task.count(),
            'total_users': User.count(),
            'total_categories': Category.count(),
        },
        'tasks_by_status': {status: by_status.get(status, 0) for status in REPORTED_STATUSES},
        'tasks_by_priority': {label: by_priority.get(priority, 0) for priority, label in PRIORITY_LABELS.items()},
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
            'tasks_created_last_7_days': Task.count(Task.created_at >= recent_since),
            'tasks_completed_last_7_days': Task.count(Task.status == STATUS_DONE, Task.updated_at >= recent_since),
        },
        'user_productivity': [
            {
                'user_id': user_id,
                'user_name': user_name,
                'total_tasks': total,
                'completed_tasks': completed,
                'completion_rate': completion_rate(completed, total),
            }
            for user_id, user_name, total, completed in Task.completion_by_user()
        ],
    }


def user_report(user_id):
    user = get_user_or_404(user_id)
    belongs_to_user = Task.user_id == user_id
    by_status = Task.count_by(Task.status, belongs_to_user)
    total = Task.count(belongs_to_user)
    done = by_status.get(STATUS_DONE, 0)

    return {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': {
            'total_tasks': total,
            'done': done,
            'pending': by_status.get(STATUS_PENDING, 0),
            'in_progress': by_status.get(STATUS_IN_PROGRESS, 0),
            'cancelled': by_status.get(STATUS_CANCELLED, 0),
            'overdue': len(_overdue_tasks(utc_now(), belongs_to_user)),
            'high_priority': Task.count(belongs_to_user, Task.priority <= HIGH_PRIORITY_MAX),
            'completion_rate': completion_rate(done, total),
        },
    }
