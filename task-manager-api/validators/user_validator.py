"""Validação de cadastro, atualização e login, na ordem do contrato original."""
import re

from errors import ValidationError
from models.user import DEFAULT_ROLE, PASSWORD_MIN_LENGTH, VALID_ROLES
from validators.common import INVALID_DATA, require_payload

EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$')
NAME_REQUIRED = 'Nome é obrigatório'
EMAIL_INVALID = 'Email inválido'
PASSWORD_REQUIRED = 'Senha é obrigatória'
ROLE_INVALID = 'Role inválido'


def _is_valid_email(email):
    return isinstance(email, str) and EMAIL_PATTERN.match(email) is not None


def _check_role(role):
    if role not in VALID_ROLES:
        raise ValidationError(ROLE_INVALID)


def validate_create(data, ensure_email_available):
    require_payload(data)
    name, email, password = data.get('name'), data.get('email'), data.get('password')
    role = data.get('role', DEFAULT_ROLE)

    if not name:
        raise ValidationError(NAME_REQUIRED)
    if not email:
        raise ValidationError('Email é obrigatório')
    if not password:
        raise ValidationError(PASSWORD_REQUIRED)
    if not _is_valid_email(email):
        raise ValidationError(EMAIL_INVALID)
    if not isinstance(password, str):
        raise ValidationError(PASSWORD_REQUIRED)
    if len(password) < PASSWORD_MIN_LENGTH:
        raise ValidationError(f'Senha deve ter no mínimo {PASSWORD_MIN_LENGTH} caracteres')
    ensure_email_available(email)
    _check_role(role)
    return {'name': name, 'email': email, 'password': password, 'role': role}


def validate_update(data, ensure_email_available):
    require_payload(data)
    values = {}

    if 'name' in data:
        if not data['name'] or not isinstance(data['name'], str):
            raise ValidationError(NAME_REQUIRED)
        values['name'] = data['name']

    if 'email' in data:
        if not _is_valid_email(data['email']):
            raise ValidationError(EMAIL_INVALID)
        ensure_email_available(data['email'])
        values['email'] = data['email']

    if 'password' in data:
        if not isinstance(data['password'], str) or len(data['password']) < PASSWORD_MIN_LENGTH:
            raise ValidationError('Senha muito curta')
        values['password'] = data['password']

    if 'role' in data:
        _check_role(data['role'])
        values['role'] = data['role']

    if 'active' in data:
        if data['active'] not in (True, False):
            raise ValidationError(INVALID_DATA)
        values['active'] = bool(data['active'])
    return values


def validate_login(data):
    require_payload(data)
    email, password = data.get('email'), data.get('password')
    if not email or not password:
        raise ValidationError('Email e senha são obrigatórios')
    return email, password
