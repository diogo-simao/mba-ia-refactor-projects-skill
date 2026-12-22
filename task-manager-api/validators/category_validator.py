from errors import ValidationError
from models.category import DEFAULT_COLOR
from validators.common import INVALID_DATA, is_plain_value, require_payload

NAME_REQUIRED = 'Nome é obrigatório'


def _plain(value):
    if not is_plain_value(value):
        raise ValidationError(INVALID_DATA)
    return value


def validate_create(data):
    require_payload(data)
    name = data.get('name')
    if not name or not isinstance(name, str):
        raise ValidationError(NAME_REQUIRED)
    return {
        'name': name,
        'description': _plain(data.get('description', '')),
        'color': _plain(data.get('color', DEFAULT_COLOR)),
    }


def validate_update(data):
    require_payload(data, allow_empty=True)
    values = {}
    if 'name' in data:
        if not data['name'] or not isinstance(data['name'], str):
            raise ValidationError(NAME_REQUIRED)
        values['name'] = data['name']
    for field in ('description', 'color'):
        if field in data:
            values[field] = _plain(data[field])
    return values
