"""Login: confere credenciais, migra o hash antigo e emite token assinado."""
import logging
import time

from itsdangerous import URLSafeSerializer

from database import commit
from errors import AuthenticationError, ForbiddenError, ValidationError
from models.user import User
from validators.common import INVALID_DATA

logger = logging.getLogger(__name__)

TOKEN_SALT = 'auth-token'
INVALID_CREDENTIALS = 'Credenciais inválidas'


class AuthService:
    def __init__(self, secret_key, token_ttl_seconds):
        self._serializer = URLSafeSerializer(secret_key, salt=TOKEN_SALT)
        self._token_ttl_seconds = token_ttl_seconds

    def issue_token(self, user):
        expires_at = int(time.time()) + self._token_ttl_seconds
        return self._serializer.dumps({'user_id': user.id, 'exp': expires_at})

    def login(self, email, password):
        user = User.find_by_email(email)
        if user is None:
            raise AuthenticationError(INVALID_CREDENTIALS)
        if not isinstance(password, str):
            raise ValidationError(INVALID_DATA)
        if not user.check_password(password):
            raise AuthenticationError(INVALID_CREDENTIALS)
        if user.has_legacy_password():
            user.set_password(password)
            commit('Erro interno')
            logger.info('Hash de senha migrado para o usuário %s', user.id)
        if not user.active:
            raise ForbiddenError('Usuário inativo')
        return user, self.issue_token(user)
