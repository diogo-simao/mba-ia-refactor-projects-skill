import logging

from database import commit, db
from errors import ConflictError, ForbiddenError, NotFoundError
from models.task import Task
from models.user import DEFAULT_ROLE, User
from validators import user_validator

logger = logging.getLogger(__name__)

USER_NOT_FOUND = 'Usuário não encontrado'
ROLE_FORBIDDEN = 'Acesso negado'


def get_or_404(user_id):
    user = User.find(user_id)
    if user is None:
        raise NotFoundError(USER_NOT_FOUND)
    return user


def _email_availability_check(current_user_id=None):
    def ensure_available(email):
        existing = User.find_by_email(email)
        if existing is not None and existing.id != current_user_id:
            raise ConflictError('Email já cadastrado')
    return ensure_available


def list_users():
    return [{**user.to_dict(), 'task_count': task_count} for user, task_count in User.all_with_task_count()]


def get_user_with_tasks(user_id):
    data = get_or_404(user_id).to_dict()
    data['tasks'] = [task.to_dict() for task in Task.for_user(user_id)]
    return data


def get_user_tasks(user_id):
    get_or_404(user_id)
    return [task.to_summary_dict() for task in Task.for_user(user_id)]


def create_user(data, requester=None):
    """Cadastro público só cria o papel padrão; outro papel exige administrador."""
    values = user_validator.validate_create(data, _email_availability_check())
    if values['role'] != DEFAULT_ROLE and (requester is None or not requester.is_admin()):
        raise ForbiddenError(ROLE_FORBIDDEN)

    user = User(name=values['name'], email=values['email'], role=values['role'])
    user.set_password(values['password'])
    db.session.add(user)
    commit('Erro ao criar usuário')
    logger.info('usuário criado: id=%s', user.id)
    return user


def update_user(user_id, data, requester):
    user = get_or_404(user_id)
    values = user_validator.validate_update(data, _email_availability_check(user_id))
    if 'role' in values and values['role'] != user.role and not requester.is_admin():
        raise ForbiddenError(ROLE_FORBIDDEN)

    password = values.pop('password', None)
    for field, value in values.items():
        setattr(user, field, value)
    if password is not None:
        user.set_password(password)
    commit('Erro ao atualizar')
    return user


def delete_user(user_id):
    """Regra existente: as tarefas do usuário são apagadas junto, na mesma transação."""
    user = get_or_404(user_id)
    for task in Task.for_user(user_id):
        db.session.delete(task)
    db.session.delete(user)
    commit('Erro ao deletar')
    logger.info('usuário deletado: id=%s', user_id)
