CATEGORIAS_VALIDAS = ["informatica", "moveis", "vestuario", "geral", "eletronicos", "livros"]
CATEGORIA_PADRAO = "geral"
NOME_MIN = 2
NOME_MAX = 200

_CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")
_SELECT = "SELECT " + ", ".join(_CAMPOS) + " FROM produtos"


def _serializar(row):
    return {campo: row[campo] for campo in _CAMPOS}


def listar(db):
    return [_serializar(row) for row in db.execute(_SELECT + " ORDER BY id")]


def buscar_por_id(db, produto_id):
    row = db.execute(_SELECT + " WHERE id = ?", (produto_id,)).fetchone()
    return _serializar(row) if row else None


def buscar_por_ids(db, produto_ids):
    """Vários produtos numa consulta só, indexados por id."""
    ids = list(dict.fromkeys(produto_ids))
    if not ids:
        return {}
    marcadores = ", ".join("?" for _ in ids)
    rows = db.execute(_SELECT + f" WHERE id IN ({marcadores})", ids)  # só marcadores "?" no texto
    return {row["id"]: _serializar(row) for row in rows}


def buscar(db, termo=None, categoria=None, preco_min=None, preco_max=None):
    condicoes, parametros = [], []
    if termo:
        condicoes.append("(nome LIKE ? OR descricao LIKE ?)")
        parametros += [f"%{termo}%", f"%{termo}%"]
    if categoria:
        condicoes.append("categoria = ?")
        parametros.append(categoria)
    if preco_min:
        condicoes.append("preco >= ?")
        parametros.append(preco_min)
    if preco_max:
        condicoes.append("preco <= ?")
        parametros.append(preco_max)
    where = " WHERE " + " AND ".join(condicoes) if condicoes else ""
    return [_serializar(row) for row in db.execute(_SELECT + where + " ORDER BY id", parametros)]


def criar(db, nome, descricao, preco, estoque, categoria):
    cursor = db.execute(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        (nome, descricao, preco, estoque, categoria),
    )
    return cursor.lastrowid


def atualizar(db, produto_id, nome, descricao, preco, estoque, categoria):
    db.execute(
        "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
        (nome, descricao, preco, estoque, categoria, produto_id),
    )


def deletar(db, produto_id):
    db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))


def baixar_estoque(db, produto_id, quantidade):
    db.execute("UPDATE produtos SET estoque = estoque - ? WHERE id = ?", (quantidade, produto_id))


def contar(db):
    return db.execute("SELECT COUNT(*) FROM produtos").fetchone()[0]
