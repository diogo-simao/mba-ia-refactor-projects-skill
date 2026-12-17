"""Produto: acesso a dados, serialização e regras da entidade."""
from loja.erros import ErroValidacao
from loja.validacao import e_inteiro, e_numero

CATEGORIAS_VALIDAS = ["informatica", "moveis", "vestuario", "geral", "eletronicos", "livros"]
CATEGORIA_PADRAO = "geral"
NOME_TAMANHO_MINIMO = 2
NOME_TAMANHO_MAXIMO = 200
CAMPOS_OBRIGATORIOS = (
    ("nome", "Nome é obrigatório"),
    ("preco", "Preço é obrigatório"),
    ("estoque", "Estoque é obrigatório"),
)

_COLUNAS = "id, nome, descricao, preco, estoque, categoria, ativo, criado_em"


def serializar(linha):
    return {
        "id": linha["id"],
        "nome": linha["nome"],
        "descricao": linha["descricao"],
        "preco": linha["preco"],
        "estoque": linha["estoque"],
        "categoria": linha["categoria"],
        "ativo": linha["ativo"],
        "criado_em": linha["criado_em"],
    }


def validar(dados):
    """Mesma regra para criar e atualizar, na ordem das mensagens originais."""
    if not dados:
        raise ErroValidacao("Dados inválidos")
    for campo, mensagem in CAMPOS_OBRIGATORIOS:
        if campo not in dados:
            raise ErroValidacao(mensagem)

    nome = dados["nome"]
    descricao = dados.get("descricao", "")
    preco = dados["preco"]
    estoque = dados["estoque"]
    categoria = dados.get("categoria", CATEGORIA_PADRAO)

    if not e_numero(preco):
        raise ErroValidacao("Preço inválido")
    if preco < 0:
        raise ErroValidacao("Preço não pode ser negativo")
    if not e_inteiro(estoque):
        raise ErroValidacao("Estoque inválido")
    if estoque < 0:
        raise ErroValidacao("Estoque não pode ser negativo")
    if not isinstance(nome, str):
        raise ErroValidacao("Nome inválido")
    if len(nome) < NOME_TAMANHO_MINIMO:
        raise ErroValidacao("Nome muito curto")
    if len(nome) > NOME_TAMANHO_MAXIMO:
        raise ErroValidacao("Nome muito longo")
    if not isinstance(descricao, str):
        raise ErroValidacao("Descrição inválida")
    if categoria not in CATEGORIAS_VALIDAS:
        raise ErroValidacao("Categoria inválida. Válidas: " + str(CATEGORIAS_VALIDAS))

    return {"nome": nome, "descricao": descricao, "preco": preco, "estoque": estoque, "categoria": categoria}


def listar(conexao):
    linhas = conexao.execute(f"SELECT {_COLUNAS} FROM produtos ORDER BY id").fetchall()
    return [serializar(linha) for linha in linhas]


def buscar_por_id(conexao, produto_id):
    linha = conexao.execute(f"SELECT {_COLUNAS} FROM produtos WHERE id = ?", (produto_id,)).fetchone()
    return serializar(linha) if linha else None


def buscar_por_ids(conexao, produto_ids):
    """Produtos dos ids informados numa consulta só, indexados por id."""
    ids = list(set(produto_ids))
    marcadores = ", ".join("?" for _ in ids)
    linhas = conexao.execute(f"SELECT {_COLUNAS} FROM produtos WHERE id IN ({marcadores})", ids).fetchall()
    return {linha["id"]: serializar(linha) for linha in linhas}


def buscar(conexao, termo, categoria=None, preco_min=None, preco_max=None):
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
    linhas = conexao.execute(f"SELECT {_COLUNAS} FROM produtos{where} ORDER BY id", parametros).fetchall()
    return [serializar(linha) for linha in linhas]


def criar(conexao, produto):
    cursor = conexao.execute(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        (produto["nome"], produto["descricao"], produto["preco"], produto["estoque"], produto["categoria"]),
    )
    return cursor.lastrowid


def atualizar(conexao, produto_id, produto):
    conexao.execute(
        "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
        (produto["nome"], produto["descricao"], produto["preco"], produto["estoque"], produto["categoria"], produto_id),
    )


def deletar(conexao, produto_id):
    conexao.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))


def baixar_estoque(conexao, baixas):
    """baixas: lista de (produto_id, quantidade)."""
    conexao.executemany(
        "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
        [(quantidade, produto_id) for produto_id, quantidade in baixas],
    )


def contar(conexao):
    return conexao.execute("SELECT COUNT(*) FROM produtos").fetchone()[0]
