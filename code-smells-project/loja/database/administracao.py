from loja.database.conexao import transacao

TABELAS_NA_ORDEM_DE_LIMPEZA = ("itens_pedido", "pedidos", "produtos", "usuarios")


def resetar_banco(db):
    with transacao(db):
        for tabela in TABELAS_NA_ORDEM_DE_LIMPEZA:
            db.execute(f"DELETE FROM {tabela}")  # nomes fixos, nunca vindos da requisição


def executar_sql(db, sql):
    """Executa o SQL de um administrador. Devolve as linhas de um SELECT ou None."""
    cursor = db.execute(sql)
    if sql.strip().upper().startswith("SELECT"):
        return [dict(row) for row in cursor.fetchall()]
    return None
