"""Proteção das rotas administrativas: cabeçalho X-Admin-Token igual à variável ADMIN_TOKEN."""
from functools import wraps

from flask import current_app, request

from loja.erros import AcessoNegado
from loja.seguranca import tokens_iguais


def exigir_admin(view):
    @wraps(view)
    def protegida(*args, **kwargs):
        esperado = current_app.config.get("ADMIN_TOKEN", "")
        recebido = request.headers.get("X-Admin-Token", "")
        if not esperado or not tokens_iguais(recebido, esperado):
            raise AcessoNegado("Acesso negado")
        return view(*args, **kwargs)

    return protegida
