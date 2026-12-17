"""Leitura do corpo JSON comum a todos os controllers."""
from flask import request


def ler_corpo_json():
    """Objeto JSON do corpo, ou None quando falta, é malformado, não é JSON ou não é um objeto."""
    dados = request.get_json(silent=True)
    return dados if isinstance(dados, dict) else None
