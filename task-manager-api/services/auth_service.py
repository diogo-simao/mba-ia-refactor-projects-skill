import logging

from itsdangerous import BadData, URLSafeTimedSerializer

from database import commit
from errors import AuthenticationError, ForbiddenError
from models.user import User

logger = logging.getLogger(__name__)

INVALID_CREDENTIALS = 'Credenciais inválidas'
INVALID_TOKEN = 'Token inválido'


class AuthService:
    """Login e tokens assinados com validade. O papel é sempre lido do banco."""

    def __init__(self, secret_key, ttl_seconds):
        self._signer = URLSafeTimedSerializer(secret_key, salt='auth-token')
        self._ttl_seconds = ttl_seconds

    def login(self, email, password):
        user = User.find_by_email(email) if isinstance(email, str) else None
        if user is None or not isinstance(password, str) or not user.check_password(password):
            raise AuthenticationError(INVALID_CREDENTIALS)
        if not user.active:
            raise ForbiddenError('Usuário inativo')
        if user.has_legacy_password():
            user.set_password(password)
            commit('Erro interno')
            logger.info('hash de senha migrado para o formato novo: user_id=%s', user.id)
        return user, self.issue_token(user)

    def issue_token(self, user):
        return self._signer.dumps({'user_id': user.id})

    def user_from_token(self, token):
        try:
            payload = self._signer.loads(token, max_age=self._ttl_seconds)
        except BadData as error:
            raise AuthenticationError(INVALID_TOKEN) from error
        user = User.find(payload.get('user_id')) if isinstance(payload, dict) else None
        if user is None or not user.active:
            raise AuthenticationError(INVALID_TOKEN)
        return user
