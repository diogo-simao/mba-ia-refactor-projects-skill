from flask import jsonify, request

from validators.user_validator import validate_credentials


def create_auth_controller(auth_service):
    def login():
        email, password = validate_credentials(request.get_json())
        user, token = auth_service.login(email, password)
        return jsonify({
            'message': 'Login realizado com sucesso',
            'user': user.to_dict(),
            'token': token,
        }), 200

    return login
