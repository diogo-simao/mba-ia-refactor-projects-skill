from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from loja.erros import NaoAutenticado
from loja.models import usuario as usuario_model
from loja.seguranca import conferir_senha, gerar_hash_senha

TOKEN_INVALIDO = "Token ausente ou inválido"


class AuthService:
    def __init__(self, secret_key, ttl_segundos):
        self._assinador = URLSafeTimedSerializer(secret_key, salt="auth-token")
        self._ttl = ttl_segundos

    def autenticar(self, db, email, senha):
        """Devolve o usuário público se a senha confere, ou None."""
        for usuario, senha_gravada in usuario_model.credenciais_por_email(db, email):
            confere, precisa_regravar = conferir_senha(senha_gravada, senha)
            if confere:
                if precisa_regravar:
                    usuario_model.atualizar_senha(db, usuario["id"], gerar_hash_senha(senha))
                return usuario
        return None

    def emitir_token(self, usuario):
        return self._assinador.dumps({"usuario_id": usuario["id"]})

    def usuario_do_token(self, db, token):
        """Confere assinatura e validade e lê o usuário (e o papel) do banco a cada chamada."""
        try:
            dados = self._assinador.loads(token, max_age=self._ttl)
            usuario_id = dados["usuario_id"]
        except (BadSignature, SignatureExpired, KeyError, TypeError):
            raise NaoAutenticado(TOKEN_INVALIDO) from None
        usuario = usuario_model.buscar_por_id(db, usuario_id)
        if usuario is None:
            raise NaoAutenticado(TOKEN_INVALIDO)
        return usuario
