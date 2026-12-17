"""Hash de senha (werkzeug, scrypt com salt) e comparação de token em tempo constante."""
import hashlib
import hmac

from werkzeug.security import check_password_hash, generate_password_hash

_METODOS_HASH = ("scrypt:", "pbkdf2:")


def gerar_hash_senha(senha):
    return generate_password_hash(senha)


def senha_confere(hash_salvo, senha):
    return e_hash_senha(hash_salvo) and check_password_hash(hash_salvo, senha)


def e_hash_senha(valor):
    """Formato do werkzeug: metodo$salt$hash. Texto puro do banco antigo não passa."""
    return isinstance(valor, str) and valor.startswith(_METODOS_HASH) and valor.count("$") == 2


def tokens_iguais(recebido, esperado):
    digest = lambda valor: hashlib.sha256(valor.encode()).digest()  # noqa: E731
    return hmac.compare_digest(digest(recebido), digest(esperado))
