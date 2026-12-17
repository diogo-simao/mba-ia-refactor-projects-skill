"""Validação dos dados de task, com a mesma ordem de checagem e as mesmas mensagens da API.

`user_exists` e `category_exists` são funções recebidas do service, para que a checagem
de referência aconteça na mesma posição de antes.
"""
from datetime import datetime

from errors import NotFoundError, ValidationError
from models.task import (
    DEFAULT_PRIORITY, DEFAULT_STATUS, MAX_PRIORITY, MIN_PRIORITY, TAG_SEPARATOR,
    TASK_STATUSES, TITLE_MAX_LENGTH, TITLE_MIN_LENGTH,
)
from validators.common import changes_from, is_container, require_object

DATE_FORMAT = '%Y-%m-%d'
USER_NOT_FOUND = 'Usuário não encontrado'
CATEGORY_NOT_FOUND = 'Categoria não encontrada'


def _check_title(title):
    if not isinstance(title, str):
        raise ValidationError('Título inválido')
    if len(title) < TITLE_MIN_LENGTH:
        raise ValidationError('Título muito curto')
    if len(title) > TITLE_MAX_LENGTH:
        raise ValidationError('Título muito longo')
    return title


def _check_status(status):
    if status not in TASK_STATUSES:
        raise ValidationError('Status inválido')
    return status


def _check_priority(priority):
    if not isinstance(priority, (int, float)):
        raise ValidationError('Prioridade inválida')
    if priority < MIN_PRIORITY or priority > MAX_PRIORITY:
        raise ValidationError('Prioridade deve ser entre 1 e 5')
    if isinstance(priority, float):
        raise ValidationError('Prioridade inválida')
    return priority


def _check_reference(value, exists, message):
    if is_container(value) or (value and not exists(value)):
        raise NotFoundError(message)
    return value


def _parse_due_date(value, message):
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except (TypeError, ValueError):
        raise ValidationError(message)


def _normalize_tags(tags):
    if isinstance(tags, list):
        if not all(isinstance(tag, str) for tag in tags):
            raise ValidationError('Tags inválidas')
        return TAG_SEPARATOR.join(tags)
    if isinstance(tags, dict):
        raise ValidationError('Tags inválidas')
    return tags


def _check_description(description):
    if is_container(description):
        raise ValidationError('Descrição inválida')
    return description


def validate_new_task(data, user_exists, category_exists):
    data = require_object(data)

    title = data.get('title')
    if not title:
        raise ValidationError('Título é obrigatório')
    fields = {'title': _check_title(title)}

    fields['status'] = _check_status(data.get('status', DEFAULT_STATUS))
    fields['priority'] = _check_priority(data.get('priority', DEFAULT_PRIORITY))
    fields['user_id'] = _check_reference(data.get('user_id'), user_exists, USER_NOT_FOUND)
    fields['category_id'] = _check_reference(data.get('category_id'), category_exists, CATEGORY_NOT_FOUND)

    due_date = data.get('due_date')
    if due_date:
        fields['due_date'] = _parse_due_date(due_date, 'Formato de data inválido. Use YYYY-MM-DD')

    tags = data.get('tags')
    if tags:
        fields['tags'] = _normalize_tags(tags)

    fields['description'] = _check_description(data.get('description', ''))
    return fields


def validate_task_changes(data, user_exists, category_exists):
    data = changes_from(data)
    fields = {}

    if 'title' in data:
        fields['title'] = _check_title(data['title'])
    if 'status' in data:
        fields['status'] = _check_status(data['status'])
    if 'priority' in data:
        fields['priority'] = _check_priority(data['priority'])
    if 'user_id' in data:
        fields['user_id'] = _check_reference(data['user_id'], user_exists, USER_NOT_FOUND)
    if 'category_id' in data:
        fields['category_id'] = _check_reference(data['category_id'], category_exists, CATEGORY_NOT_FOUND)
    if 'due_date' in data:
        due_date = data['due_date']
        fields['due_date'] = _parse_due_date(due_date, 'Formato de data inválido') if due_date else None
    if 'tags' in data:
        fields['tags'] = _normalize_tags(data['tags'])
    if 'description' in data:
        fields['description'] = _check_description(data['description'])
    return fields


def parse_search_filters(args):
    filters = {'text': args.get('q', ''), 'status': args.get('status', '')}
    for name, message in (('priority', 'Prioridade inválida'), ('user_id', 'Usuário inválido')):
        raw = args.get(name, '')
        filters[name] = None
        if raw:
            try:
                filters[name] = int(raw)
            except ValueError:
                raise ValidationError(message)
    return filters
