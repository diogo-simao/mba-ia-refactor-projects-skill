from hmac import compare_digest

from werkzeug.security import check_password_hash, generate_password_hash

METODO_HASH = "pbkdf2:sha256"
PREFIXOS_HASH = ("pbkdf2:", "scrypt:")


def gerar_hash_senha(senha):
    return generate_password_hash(senha, method=METODO_HASH)


def senha_tem_hash(valor_gravado):
    return isinstance(valor_gravado, str) and valor_gravado.startswith(PREFIXOS_HASH)


def conferir_senha(valor_gravado, senha):
    """Devolve (confere, precisa_regravar). Aceita o texto puro legado uma última vez."""
    if not valor_gravado:
        return False, False
    if senha_tem_hash(valor_gravado):
        return check_password_hash(valor_gravado, senha), False
    confere = compare_digest(str(valor_gravado).encode(), senha.encode())
    return confere, confere
