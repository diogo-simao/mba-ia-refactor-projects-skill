"""Regras de usuário: cadastro, alteração e exclusão junto com as tasks dele."""
import logging

from database import commit
from errors import ConflictError, NotFoundError
from models.task import Task
from models.user import User
from validators.user_validator import EMAIL_TAKEN, validate_new_user, validate_user_changes

logger = logging.getLogger(__name__)

USER_NOT_FOUND = 'Usuário não encontrado'


def email_owner(email):
    user = User.find_by_email(email)
    return user.id if user else None


def get_user(user_id):
    user = User.find(user_id)
    if user is None:
        raise NotFoundError(USER_NOT_FOUND)
    return user


def list_users_with_task_count():
    counts = Task.count_by_user()
    return [(user, counts.get(user.id, 0)) for user in User.list_all()]


def tasks_of(user):
    return Task.list_by_user(user.id)


def create_user(data):
    fields = validate_new_user(data, email_owner)
    user = User(name=fields['name'], email=fields['email'], role=fields['role'])
    user.set_password(fields['password'])
    user.save('Erro ao criar usuário', conflict=ConflictError(EMAIL_TAKEN))
    logger.info('Usuário criado: %s', user.id)
    return user


def update_user(user, data):
    fields = validate_user_changes(data, user.id, email_owner)
    password = fields.pop('password', None)
    for name, value in fields.items():
        setattr(user, name, value)
    if password is not None:
        user.set_password(password)
    commit('Erro ao atualizar', conflict=ConflictError(EMAIL_TAKEN))
    return user


def delete_user(user_id):
    """Apaga o usuário e as tasks dele numa única transação (regra atual da API)."""
    user = get_user(user_id)
    Task.delete_by_user(user_id)
    user.remove('Erro ao deletar')
    logger.info('Usuário deletado: %s', user_id)
