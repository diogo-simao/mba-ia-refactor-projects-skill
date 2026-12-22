"""Controle de acesso: quem é (token assinado, 401) e o que pode (papel ou dono, 403)."""
from functools import wraps

from flask import current_app, g, request

from errors import AuthenticationError, ForbiddenError

INVALID_TOKEN = 'Token inválido'
ACCESS_DENIED = 'Acesso negado'


def _bearer_token():
    scheme, _, token = request.headers.get('Authorization', '').partition(' ')
    token = token.strip()
    return token if scheme == 'Bearer' and token else None


def current_requester(optional=False):
    """Usuário do token. Com optional=True, a ausência do cabeçalho devolve None."""
    if optional and 'Authorization' not in request.headers:
        return None
    token = _bearer_token()
    if token is None:
        raise AuthenticationError(INVALID_TOKEN)
    return current_app.extensions['auth_service'].user_from_token(token)


def require_auth(*roles, owner_param=None):
    """Sem papéis: basta estar autenticado. Com papéis: o papel ou o dono do recurso (owner_param)."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            g.current_user = current_requester()
            if roles:
                is_owner = owner_param is not None and kwargs.get(owner_param) == g.current_user.id
                if g.current_user.role not in roles and not is_owner:
                    raise ForbiddenError(ACCESS_DENIED)
            return view(*args, **kwargs)
        return wrapper
    return decorator
