"""Configuração da aplicação lida do ambiente (e do arquivo .env, se existir)."""
import logging
import os
import secrets

from dotenv import load_dotenv

logger = logging.getLogger(__name__)

DEFAULT_DATABASE_URL = 'sqlite:///tasks.db'
DEFAULT_TOKEN_TTL_SECONDS = 3600
DEFAULT_HOST = '0.0.0.0'
DEFAULT_PORT = 5000


def _as_bool(value):
    return str(value).strip().lower() in ('1', 'true', 'yes', 'on')


def load_config(env=None):
    if env is None:
        load_dotenv()
        env = os.environ

    secret_key = env.get('SECRET_KEY')
    if not secret_key:
        secret_key = secrets.token_hex(32)
        logger.warning('SECRET_KEY não definida: usando chave aleatória; os tokens deixam de valer no restart')

    cors_origins = env.get('CORS_ORIGINS', '*')

    return {
        'SQLALCHEMY_DATABASE_URI': env.get('DATABASE_URL', DEFAULT_DATABASE_URL),
        'SQLALCHEMY_TRACK_MODIFICATIONS': False,
        'SECRET_KEY': secret_key,
        'TOKEN_TTL_SECONDS': int(env.get('TOKEN_TTL_SECONDS', DEFAULT_TOKEN_TTL_SECONDS)),
        'CORS_ORIGINS': '*' if cors_origins.strip() == '*' else [o.strip() for o in cors_origins.split(',') if o.strip()],
        'DEBUG': _as_bool(env.get('FLASK_DEBUG', 'false')),
        'HOST': env.get('HOST', DEFAULT_HOST),
        'PORT': int(env.get('PORT', DEFAULT_PORT)),
        'LOG_LEVEL': env.get('LOG_LEVEL', 'INFO').upper(),
    }
