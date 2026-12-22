"""Validação do corpo de criação e atualização de tarefas, na ordem do contrato original."""
from errors import ValidationError
from models.task import (
    DEFAULT_PRIORITY, DEFAULT_STATUS, PRIORITY_MAX, PRIORITY_MIN,
    TITLE_MAX_LENGTH, TITLE_MIN_LENGTH, VALID_STATUSES, Task,
)
from utils.dates import parse_date
from validators.common import INVALID_DATA, is_number, is_plain_value, require_payload

TITLE_REQUIRED = 'Título é obrigatório'
PRIORITY_RANGE = f'Prioridade deve ser entre {PRIORITY_MIN} e {PRIORITY_MAX}'
DATE_FORMAT_CREATE = 'Formato de data inválido. Use YYYY-MM-DD'
DATE_FORMAT_UPDATE = 'Formato de data inválido'


def _check_title_length(title):
    if len(title) < TITLE_MIN_LENGTH:
        raise ValidationError('Título muito curto')
    if len(title) > TITLE_MAX_LENGTH:
        raise ValidationError('Título muito longo')


def _check_status(status):
    if status not in VALID_STATUSES:
        raise ValidationError('Status inválido')


def _check_priority(priority):
    if not is_number(priority) or priority < PRIORITY_MIN or priority > PRIORITY_MAX:
        raise ValidationError(PRIORITY_RANGE)


def _normalize_tags(tags):
    if isinstance(tags, list):
        if not all(isinstance(tag, str) for tag in tags):
            raise ValidationError(INVALID_DATA)
        return Task.join_tags(tags)
    if tags is not None and not isinstance(tags, str):
        raise ValidationError(INVALID_DATA)
    return tags


def _check_description(description):
    if not is_plain_value(description):
        raise ValidationError(INVALID_DATA)
    return description


def validate_create(data, check_references):
    """check_references(user_id, category_id) levanta NotFoundError se a referência não existir."""
    require_payload(data)

    title = data.get('title')
    if not title or not isinstance(title, str):
        raise ValidationError(TITLE_REQUIRED)
    _check_title_length(title)

    values = {
        'title': title,
        'description': _check_description(data.get('description', '')),
        'status': data.get('status', DEFAULT_STATUS),
        'priority': data.get('priority', DEFAULT_PRIORITY),
        'user_id': data.get('user_id'),
        'category_id': data.get('category_id'),
        'due_date': None,
        'tags': None,
    }
    _check_status(values['status'])
    _check_priority(values['priority'])
    check_references(values['user_id'], values['category_id'])

    due_date = data.get('due_date')
    if due_date:
        values['due_date'] = parse_date(due_date)
        if values['due_date'] is None:
            raise ValidationError(DATE_FORMAT_CREATE)

    if data.get('tags'):
        values['tags'] = _normalize_tags(data['tags'])
    return values


def validate_update(data, check_references):
    """Devolve só os campos enviados, já convertidos para gravação."""
    require_payload(data)
    values = {}

    if 'title' in data:
        if not isinstance(data['title'], str):
            raise ValidationError(TITLE_REQUIRED)
        _check_title_length(data['title'])
        values['title'] = data['title']

    if 'description' in data:
        values['description'] = _check_description(data['description'])

    if 'status' in data:
        _check_status(data['status'])
        values['status'] = data['status']

    if 'priority' in data:
        _check_priority(data['priority'])
        values['priority'] = data['priority']

    if 'user_id' in data:
        check_references(data['user_id'], None)
        values['user_id'] = data['user_id']

    if 'category_id' in data:
        check_references(None, data['category_id'])
        values['category_id'] = data['category_id']

    if 'due_date' in data:
        if data['due_date']:
            values['due_date'] = parse_date(data['due_date'])
            if values['due_date'] is None:
                raise ValidationError(DATE_FORMAT_UPDATE)
        else:
            values['due_date'] = None

    if 'tags' in data:
        values['tags'] = _normalize_tags(data['tags'])
    return values


def _optional_int(value):
    if not value:
        return None
    try:
        return int(value)
    except ValueError as error:
        raise ValidationError('Parâmetro inválido') from error


def validate_search(args):
    """Filtros da busca vindos da query string; números inválidos viram 400."""
    return {
        'text': args.get('q', ''),
        'status': args.get('status', ''),
        'priority': _optional_int(args.get('priority', '')),
        'user_id': _optional_int(args.get('user_id', '')),
    }
