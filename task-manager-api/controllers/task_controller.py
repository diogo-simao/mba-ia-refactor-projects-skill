from flask import jsonify, request

from services import task_service
from utils.time import utcnow
from validators.task_validator import parse_search_filters


def _with_overdue(task, now):
    data = task.to_dict()
    data['overdue'] = task.is_overdue(now)
    return data


def _list_item(task, now):
    data = _with_overdue(task, now)
    data['user_name'] = task.user.name if task.user else None
    data['category_name'] = task.category.name if task.category else None
    return data


def list_tasks():
    now = utcnow()
    return jsonify([_list_item(task, now) for task in task_service.list_tasks()]), 200


def get_task(task_id):
    return jsonify(_with_overdue(task_service.get_task(task_id), utcnow())), 200


def create_task():
    task = task_service.create_task(request.get_json())
    return jsonify(task.to_dict()), 201


def update_task(task_id):
    task = task_service.get_task(task_id)
    task_service.update_task(task, request.get_json())
    return jsonify(task.to_dict()), 200


def delete_task(task_id):
    task_service.delete_task(task_id)
    return jsonify({'message': 'Task deletada com sucesso'}), 200


def search_tasks():
    filters = parse_search_filters(request.args)
    return jsonify([task.to_dict() for task in task_service.search_tasks(filters)]), 200


def task_stats():
    return jsonify(task_service.task_stats()), 200
