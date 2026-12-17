"""Operações administrativas sobre o banco inteiro (só chamadas por rotas protegidas)."""
from loja.database.conexao import transacao

TABELAS_EM_ORDEM_DE_LIMPEZA = ("itens_pedido", "pedidos", "produtos", "usuarios")


def limpar_tabelas(conexao):
    with transacao(conexao):
        for tabela in TABELAS_EM_ORDEM_DE_LIMPEZA:
            conexao.execute(f"DELETE FROM {tabela}")  # nomes fixos, sem entrada externa


def executar_sql(conexao, sql):
    """Executa SQL recebido do administrador. Devolve as linhas de um SELECT ou None."""
    cursor = conexao.execute(sql)
    if sql.strip().upper().startswith("SELECT"):
        return [dict(linha) for linha in cursor.fetchall()]
    return None
