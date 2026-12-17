"""Configuração da aplicação, lida do ambiente (e do arquivo .env, se existir)."""
import logging
import os
import secrets

from dotenv import load_dotenv

logger = logging.getLogger(__name__)

TRUE_VALUES = ('1', 'true', 'yes', 'on')


def _parse_origins(raw):
    """'*' continua string (resposta 'Access-Control-Allow-Origin: *'); a lista vira lista de origens."""
    origins = [origin.strip() for origin in raw.split(',') if origin.strip()]
    return '*' if origins == ['*'] else origins


def load_config(env=None):
    """Monta a configuração a partir das variáveis de ambiente. Variável vazia vale como ausente."""
    if env is None:
        load_dotenv()
        env = os.environ

    def get(name, default):
        return env.get(name) or default

    secret_key = get('SECRET_KEY', None)
    if not secret_key:
        secret_key = secrets.token_hex(32)
        logger.warning('SECRET_KEY não definida: usando uma chave aleatória, válida só até o próximo restart.')

    return {
        'SQLALCHEMY_DATABASE_URI': get('DATABASE_URL', 'sqlite:///tasks.db'),
        'SQLALCHEMY_TRACK_MODIFICATIONS': False,
        'SECRET_KEY': secret_key,
        'DEBUG': get('FLASK_DEBUG', 'false').lower() in TRUE_VALUES,
        'HOST': get('HOST', '0.0.0.0'),
        'PORT': int(get('PORT', '5000')),
        'CORS_ORIGINS': _parse_origins(get('CORS_ORIGINS', '*')),
        'TOKEN_TTL_SECONDS': int(get('TOKEN_TTL_SECONDS', '3600')),
        'LOG_LEVEL': get('LOG_LEVEL', 'INFO').upper(),
    }
