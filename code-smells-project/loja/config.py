import logging
import os
import secrets

logger = logging.getLogger(__name__)

VERSAO_API = "1.0.0"
AMBIENTE = "producao"


def _como_bool(valor):
    return str(valor).strip().lower() in ("1", "true", "sim", "yes")


def carregar_config(env=os.environ):
    secret_key = env.get("SECRET_KEY")
    if not secret_key:
        secret_key = secrets.token_hex(32)
        logger.warning("SECRET_KEY não definida: usando uma chave aleatória. Os tokens deixam de valer a cada reinício.")

    return {
        "SECRET_KEY": secret_key,
        "DEBUG": _como_bool(env.get("DEBUG", "false")),
        "HOST": env.get("HOST", "0.0.0.0"),
        "PORT": int(env.get("PORT", "5000")),
        "DATABASE_PATH": env.get("DATABASE_PATH", "loja.db"),
        "TOKEN_TTL_SEGUNDOS": int(env.get("TOKEN_TTL_SEGUNDOS", "3600")),
        "CORS_ORIGINS": env.get("CORS_ORIGINS", "*"),
    }
