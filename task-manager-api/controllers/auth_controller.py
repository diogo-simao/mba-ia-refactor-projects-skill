from flask import current_app, jsonify, request

from validators.user_validator import validate_login


def login():
    email, password = validate_login(request.get_json())
    user, token = current_app.extensions['auth_service'].login(email, password)
    return jsonify({
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        'token': token,
    }), 200
