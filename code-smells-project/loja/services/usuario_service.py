from loja.database.conexao import transacao
from loja.erros import AcessoNegado, ErroValidacao
from loja.models import usuario as usuario_model
from loja.models.usuario import TIPO_ADMIN, TIPO_CLIENTE, TIPOS_VALIDOS
from loja.seguranca import gerar_hash_senha


def criar_usuario(db, dados, solicitante=None):
    """Cadastro público cria só cliente. Outro papel exige um administrador autenticado."""
    tipo = dados.get("tipo") or TIPO_CLIENTE
    if tipo != TIPO_CLIENTE:
        if solicitante is None or solicitante["tipo"] != TIPO_ADMIN:
            raise AcessoNegado("Somente administradores definem o tipo do usuário")
        if tipo not in TIPOS_VALIDOS:
            raise ErroValidacao("Tipo inválido. Válidos: " + str(list(TIPOS_VALIDOS)))

    senha_hash = gerar_hash_senha(dados["senha"])  # fora da transação: o hash é lento
    with transacao(db):
        if usuario_model.email_cadastrado(db, dados["email"]):
            raise ErroValidacao("Email já cadastrado")
        return usuario_model.criar(db, dados["nome"], dados["email"], senha_hash, tipo)
