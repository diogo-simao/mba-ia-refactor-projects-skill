from flask import g, jsonify, request

from middlewares.auth import current_requester
from services import user_service


def list_users():
    return jsonify(user_service.list_users()), 200


def get_user(user_id):
    return jsonify(user_service.get_user_with_tasks(user_id)), 200


def create_user():
    # cadastro público: o token é opcional e só serve para um admin escolher outro papel
    requester = current_requester(optional=True)
    user = user_service.create_user(request.get_json(), requester)
    return jsonify(user.to_dict()), 201


def update_user(user_id):
    user = user_service.update_user(user_id, request.get_json(), g.current_user)
    return jsonify(user.to_dict()), 200


def delete_user(user_id):
    user_service.delete_user(user_id)
    return jsonify({'message': 'Usuário deletado com sucesso'}), 200


def get_user_tasks(user_id):
    return jsonify(user_service.get_user_tasks(user_id)), 200
