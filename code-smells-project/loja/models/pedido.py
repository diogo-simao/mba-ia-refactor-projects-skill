"""Pedido e itens: acesso a dados e serialização."""
STATUS_VALIDOS = ["pendente", "aprovado", "enviado", "entregue", "cancelado"]
STATUS_INICIAL = "pendente"
NOME_PRODUTO_REMOVIDO = "Desconhecido"


def listar(conexao, usuario_id=None):
    """Pedidos com itens em duas consultas (sem N+1). Filtra por usuário quando informado."""
    filtro, parametros = ("WHERE usuario_id = ?", (usuario_id,)) if usuario_id is not None else ("", ())
    pedidos = conexao.execute(
        f"SELECT id, usuario_id, status, total, criado_em FROM pedidos {filtro} ORDER BY id", parametros
    ).fetchall()
    itens = conexao.execute(
        f"""
        SELECT ip.pedido_id, ip.produto_id, ip.quantidade, ip.preco_unitario,
               p.id AS produto_encontrado, p.nome AS produto_nome
        FROM itens_pedido ip
        LEFT JOIN produtos p ON p.id = ip.produto_id
        WHERE ip.pedido_id IN (SELECT id FROM pedidos {filtro})
        ORDER BY ip.id
        """,
        parametros,
    ).fetchall()

    itens_por_pedido = {}
    for item in itens:
        itens_por_pedido.setdefault(item["pedido_id"], []).append({
            "produto_id": item["produto_id"],
            "produto_nome": item["produto_nome"] if item["produto_encontrado"] is not None else NOME_PRODUTO_REMOVIDO,
            "quantidade": item["quantidade"],
            "preco_unitario": item["preco_unitario"],
        })

    return [
        {
            "id": pedido["id"],
            "usuario_id": pedido["usuario_id"],
            "status": pedido["status"],
            "total": pedido["total"],
            "criado_em": pedido["criado_em"],
            "itens": itens_por_pedido.get(pedido["id"], []),
        }
        for pedido in pedidos
    ]


def inserir(conexao, usuario_id, total):
    cursor = conexao.execute(
        "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)", (usuario_id, STATUS_INICIAL, total)
    )
    return cursor.lastrowid


def inserir_itens(conexao, pedido_id, itens):
    """itens: lista de (produto_id, quantidade, preco_unitario)."""
    conexao.executemany(
        "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
        [(pedido_id, produto_id, quantidade, preco) for produto_id, quantidade, preco in itens],
    )


def atualizar_status(conexao, pedido_id, status):
    """Devolve False quando o pedido não existe."""
    cursor = conexao.execute("UPDATE pedidos SET status = ? WHERE id = ?", (status, pedido_id))
    return cursor.rowcount > 0


def resumo_vendas(conexao):
    """Totais do relatório numa consulta só."""
    linha = conexao.execute(
        """
        SELECT COUNT(*) AS total_pedidos,
               SUM(total) AS faturamento,
               COALESCE(SUM(status = 'pendente'), 0) AS pendentes,
               COALESCE(SUM(status = 'aprovado'), 0) AS aprovados,
               COALESCE(SUM(status = 'cancelado'), 0) AS cancelados
        FROM pedidos
        """
    ).fetchone()
    return dict(linha)


def contar(conexao):
    return conexao.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]
