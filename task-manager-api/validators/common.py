from errors import ValidationError

INVALID_DATA = 'Dados inválidos'


def require_payload(data, allow_empty=False):
    """Corpo precisa ser um objeto JSON; vazio só é aceito onde o contrato já aceitava."""
    if not isinstance(data, dict) or (not data and not allow_empty):
        raise ValidationError(INVALID_DATA)
    return data


def is_number(value):
    return isinstance(value, (int, float))


def is_plain_value(value):
    """Valor que cabe numa coluna de texto (rejeita objetos e listas)."""
    return not isinstance(value, (dict, list))
