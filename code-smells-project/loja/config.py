"""Configuração lida do ambiente, com padrões seguros."""
import os

VERSAO_API = "1.0.0"
AMBIENTE = "producao"


def carregar_config(env=os.environ):
    return {
        "DB_PATH": env.get("DB_PATH", "loja.db"),
        # Sem ADMIN_TOKEN as rotas /admin ficam bloqueadas.
        "ADMIN_TOKEN": env.get("ADMIN_TOKEN", ""),
        "DEBUG": env.get("APP_DEBUG", "false").lower() == "true",
        "HOST": env.get("HOST", "0.0.0.0"),
        "PORT": int(env.get("PORT", "5000")),
    }
