from flask import jsonify, request

from services import user_service
from utils.time import utcnow


def _task_summary(task, now):
    return {
        'id': task.id,
        'title': task.title,
        'description': task.description,
        'status': task.status,
        'priority': task.priority,
        'created_at': str(task.created_at),
        'due_date': str(task.due_date) if task.due_date else None,
        'overdue': task.is_overdue(now),
    }


def list_users():
    result = []
    for user, task_count in user_service.list_users_with_task_count():
        data = user.to_dict()
        data['task_count'] = task_count
        result.append(data)
    return jsonify(result), 200


def get_user(user_id):
    user = user_service.get_user(user_id)
    data = user.to_dict()
    data['tasks'] = [task.to_dict() for task in user_service.tasks_of(user)]
    return jsonify(data), 200


def create_user():
    user = user_service.create_user(request.get_json())
    return jsonify(user.to_dict()), 201


def update_user(user_id):
    user = user_service.get_user(user_id)
    user_service.update_user(user, request.get_json())
    return jsonify(user.to_dict()), 200


def delete_user(user_id):
    user_service.delete_user(user_id)
    return jsonify({'message': 'Usuário deletado com sucesso'}), 200


def get_user_tasks(user_id):
    user = user_service.get_user(user_id)
    now = utcnow()
    return jsonify([_task_summary(task, now) for task in user_service.tasks_of(user)]), 200
