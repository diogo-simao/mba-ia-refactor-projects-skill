from flask import jsonify, request

from services import category_service


def list_categories():
    result = []
    for category, task_count in category_service.list_categories_with_task_count():
        data = category.to_dict()
        data['task_count'] = task_count
        result.append(data)
    return jsonify(result), 200


def create_category():
    category = category_service.create_category(request.get_json())
    return jsonify(category.to_dict()), 201


def update_category(category_id):
    category = category_service.get_category(category_id)
    category_service.update_category(category, request.get_json())
    return jsonify(category.to_dict()), 200


def delete_category(category_id):
    category_service.delete_category(category_id)
    return jsonify({'message': 'Categoria deletada'}), 200
