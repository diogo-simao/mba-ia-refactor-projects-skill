"""Conferências de tipo usadas por models e services."""
import math
import re

_INTEIRO_TEXTO = re.compile(r"\s*\d+\s*", re.ASCII)


def e_numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool) and math.isfinite(valor)


def e_inteiro(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)


def para_id(valor):
    """Aceita inteiro ou texto só com dígitos (o banco antigo aceitava "3"). Devolve None se inválido."""
    if e_inteiro(valor):
        return valor
    if isinstance(valor, str) and _INTEIRO_TEXTO.fullmatch(valor):
        return int(valor)
    return None
