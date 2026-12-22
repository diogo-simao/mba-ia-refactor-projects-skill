from datetime import datetime, timezone

DATE_FORMAT = '%Y-%m-%d'


def utc_now():
    """UTC sem fuso, no mesmo formato que já está gravado no banco."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_date(value):
    """Converte 'YYYY-MM-DD' em datetime; devolve None se o valor não estiver no formato."""
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except (TypeError, ValueError):
        return None
