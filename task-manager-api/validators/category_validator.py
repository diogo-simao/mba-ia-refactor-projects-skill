"""Validação dos dados de categoria, com as mensagens da API."""
from errors import ValidationError
from models.category import DEFAULT_COLOR
from validators.common import INVALID_DATA, changes_from, is_container, require_object

NAME_REQUIRED = 'Nome é obrigatório'


def _check_name(name):
    if name is None or is_container(name):
        raise ValidationError(NAME_REQUIRED)
    return name


def _check_text(value):
    if is_container(value):
        raise ValidationError(INVALID_DATA)
    return value


def validate_new_category(data):
    data = require_object(data)
    name = data.get('name')
    if not name:
        raise ValidationError(NAME_REQUIRED)
    return {
        'name': _check_name(name),
        'description': _check_text(data.get('description', '')),
        'color': _check_text(data.get('color', DEFAULT_COLOR)),
    }


def validate_category_changes(data):
    if data is None:
        raise ValidationError(INVALID_DATA)
    data = changes_from(data, allow_empty=True)
    fields = {}
    if 'name' in data:
        fields['name'] = _check_name(data['name'])
    if 'description' in data:
        fields['description'] = _check_text(data['description'])
    if 'color' in data:
        fields['color'] = _check_text(data['color'])
    return fields
