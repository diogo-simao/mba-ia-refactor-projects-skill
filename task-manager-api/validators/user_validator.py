"""Validação dos dados de usuário e de login, na ordem e com as mensagens da API.

`email_owner` recebe um email e devolve o id do usuário que o usa (ou None).
"""
from errors import ConflictError, ValidationError
from models.user import DEFAULT_ROLE, MIN_PASSWORD_LENGTH, USER_ROLES, is_valid_email
from validators.common import INVALID_DATA, changes_from, is_container, require_object

EMAIL_TAKEN = 'Email já cadastrado'
NAME_REQUIRED = 'Nome é obrigatório'


def _check_email(email):
    if not is_valid_email(email):
        raise ValidationError('Email inválido')
    return email


def _check_password(password, too_short_message):
    if not isinstance(password, str):
        raise ValidationError('Senha inválida')
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(too_short_message)
    return password


def _check_role(role):
    if role not in USER_ROLES:
        raise ValidationError('Role inválido')
    return role


def _check_name(name):
    if name is None or is_container(name):
        raise ValidationError(NAME_REQUIRED)
    return name


def _check_active(active):
    # Mesmo conjunto que a coluna Boolean aceita: None, True, False, 0 e 1.
    if active is not None and not (isinstance(active, (bool, int, float)) and active in (True, False)):
        raise ValidationError('Campo active inválido')
    return active


def validate_new_user(data, email_owner):
    data = require_object(data)
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    role = data.get('role', DEFAULT_ROLE)

    if not name:
        raise ValidationError(NAME_REQUIRED)
    if not email:
        raise ValidationError('Email é obrigatório')
    if not password:
        raise ValidationError('Senha é obrigatória')
    _check_email(email)
    _check_password(password, 'Senha deve ter no mínimo 4 caracteres')
    if email_owner(email) is not None:
        raise ConflictError(EMAIL_TAKEN)
    _check_role(role)
    _check_name(name)
    return {'name': name, 'email': email, 'password': password, 'role': role}


def validate_user_changes(data, user_id, email_owner):
    data = changes_from(data)
    fields = {}

    if 'email' in data:
        email = _check_email(data['email'])
        owner = email_owner(email)
        if owner is not None and owner != user_id:
            raise ConflictError(EMAIL_TAKEN)
        fields['email'] = email
    if 'password' in data:
        fields['password'] = _check_password(data['password'], 'Senha muito curta')
    if 'role' in data:
        fields['role'] = _check_role(data['role'])
    if 'name' in data:
        fields['name'] = _check_name(data['name'])
    if 'active' in data:
        fields['active'] = _check_active(data['active'])
    return fields


def validate_credentials(data):
    data = require_object(data)
    email = data.get('email')
    password = data.get('password')
    if not email or not password:
        raise ValidationError('Email e senha são obrigatórios')
    if is_container(email):
        raise ValidationError(INVALID_DATA)
    return email, password
