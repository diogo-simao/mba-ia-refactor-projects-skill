"""Regras de formato de corpo comuns a todos os domínios."""
from errors import ValidationError

INVALID_DATA = 'Dados inválidos'


def is_container(value):
    return isinstance(value, (dict, list))


def require_object(data):
    """Corpo obrigatório de criação: objeto JSON não vazio."""
    if not data or not isinstance(data, dict):
        raise ValidationError(INVALID_DATA)
    return data


def changes_from(data, allow_empty=False):
    """Corpo de atualização.

    Lista ou texto não alteram nenhum campo (resposta 200, como antes).
    Número, booleano ou null não são aceitos. Com `allow_empty`, objeto ou lista
    vazios valem como "nenhuma alteração" (PUT /categories); sem ele, são recusados.
    """
    if not allow_empty and not data:
        raise ValidationError(INVALID_DATA)
    if isinstance(data, dict):
        return data
    if isinstance(data, (list, str)):
        return {}
    raise ValidationError(INVALID_DATA)
