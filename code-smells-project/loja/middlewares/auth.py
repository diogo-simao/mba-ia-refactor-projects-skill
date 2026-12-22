from functools import wraps

from flask import current_app, g, request

from loja.database.conexao import get_db
from loja.erros import AcessoNegado, NaoAutenticado
from loja.services.auth_service import TOKEN_INVALIDO


def _token_do_cabecalho():
    esquema, _, token = request.headers.get("Authorization", "").partition(" ")
    if esquema != "Bearer" or not token.strip():
        return None
    return token.strip()


def _usuario_do_token(token):
    return current_app.extensions["auth"].usuario_do_token(get_db(), token)


def usuario_opcional():
    """Para rotas públicas que mudam de regra com um administrador: sem cabeçalho, None."""
    if "Authorization" not in request.headers:
        return None
    token = _token_do_cabecalho()
    if token is None:
        raise NaoAutenticado(TOKEN_INVALIDO)
    return _usuario_do_token(token)


def require_auth(*tipos, dono_param=None):
    """Exige token válido (401). Com tipos, exige o papel ou ser o dono do registro (403)."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            token = _token_do_cabecalho()
            if token is None:
                raise NaoAutenticado(TOKEN_INVALIDO)
            g.usuario = _usuario_do_token(token)
            e_dono = dono_param is not None and kwargs.get(dono_param) == g.usuario["id"]
            if tipos and g.usuario["tipo"] not in tipos and not e_dono:
                raise AcessoNegado("Acesso negado")
            return view(*args, **kwargs)
        return wrapper
    return decorator
