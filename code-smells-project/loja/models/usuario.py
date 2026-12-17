"""Usuário: acesso a dados, serialização pública (sem senha) e autenticação."""
from loja.erros import ErroValidacao
from loja.seguranca import gerar_hash_senha, senha_confere

TIPO_PADRAO = "cliente"

_COLUNAS_PUBLICAS = "id, nome, email, tipo, criado_em"


def serializar(linha):
    return {
        "id": linha["id"],
        "nome": linha["nome"],
        "email": linha["email"],
        "tipo": linha["tipo"],
        "criado_em": linha["criado_em"],
    }


def validar_cadastro(dados):
    if not dados:
        raise ErroValidacao("Dados inválidos")
    nome = dados.get("nome", "")
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not nome or not email or not senha:
        raise ErroValidacao("Nome, email e senha são obrigatórios")
    if not all(isinstance(valor, str) for valor in (nome, email, senha)):
        raise ErroValidacao("Dados inválidos")
    return {"nome": nome, "email": email, "senha": senha}


def listar(conexao):
    linhas = conexao.execute(f"SELECT {_COLUNAS_PUBLICAS} FROM usuarios ORDER BY id").fetchall()
    return [serializar(linha) for linha in linhas]


def buscar_por_id(conexao, usuario_id):
    linha = conexao.execute(f"SELECT {_COLUNAS_PUBLICAS} FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
    return serializar(linha) if linha else None


def existe(conexao, usuario_id):
    return conexao.execute("SELECT 1 FROM usuarios WHERE id = ?", (usuario_id,)).fetchone() is not None


def criar(conexao, nome, email, senha, tipo=TIPO_PADRAO):
    cursor = conexao.execute(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        (nome, email, gerar_hash_senha(senha), tipo),
    )
    return cursor.lastrowid


def autenticar(conexao, email, senha):
    """Primeiro usuário (por id) com esse e-mail cuja senha confere, como na consulta original."""
    linhas = conexao.execute(
        "SELECT id, nome, email, tipo, senha FROM usuarios WHERE email = ? ORDER BY id", (email,)
    ).fetchall()
    for linha in linhas:
        if senha_confere(linha["senha"], senha):
            return {"id": linha["id"], "nome": linha["nome"], "email": linha["email"], "tipo": linha["tipo"]}
    return None


def contar(conexao):
    return conexao.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
