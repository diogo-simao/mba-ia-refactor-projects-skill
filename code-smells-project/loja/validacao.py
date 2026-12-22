"""Regras de entrada. As mensagens e a ordem das checagens seguem a API original."""
from loja.erros import ErroValidacao
from loja.models.produto import CATEGORIA_PADRAO, CATEGORIAS_VALIDAS, NOME_MAX, NOME_MIN
from loja.models.pedido import STATUS_VALIDOS

DADOS_INVALIDOS = "Dados inválidos"


def _e_numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def _e_inteiro(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)


def _como_id(valor):
    """Aceita inteiro ou texto só com dígitos, como a API original aceitava."""
    if _e_inteiro(valor):
        return valor
    if isinstance(valor, str) and valor.strip().isdigit():
        return int(valor)
    return None


def _exigir_objeto(dados):
    if not isinstance(dados, dict) or not dados:
        raise ErroValidacao(DADOS_INVALIDOS)
    return dados


def validar_produto(dados):
    dados = _exigir_objeto(dados)
    for campo, mensagem in (("nome", "Nome é obrigatório"), ("preco", "Preço é obrigatório"), ("estoque", "Estoque é obrigatório")):
        if campo not in dados:
            raise ErroValidacao(mensagem)

    nome = dados["nome"]
    descricao = dados.get("descricao", "")
    preco = dados["preco"]
    estoque = dados["estoque"]
    categoria = dados.get("categoria", CATEGORIA_PADRAO)

    if not _e_numero(preco):
        raise ErroValidacao("Preço deve ser um número")
    if preco < 0:
        raise ErroValidacao("Preço não pode ser negativo")
    if not _e_numero(estoque):
        raise ErroValidacao("Estoque deve ser um número")
    if estoque < 0:
        raise ErroValidacao("Estoque não pode ser negativo")
    if not isinstance(nome, str):
        raise ErroValidacao("Nome deve ser texto")
    if len(nome) < NOME_MIN:
        raise ErroValidacao("Nome muito curto")
    if len(nome) > NOME_MAX:
        raise ErroValidacao("Nome muito longo")
    if not isinstance(descricao, str):
        raise ErroValidacao("Descrição deve ser texto")
    if categoria not in CATEGORIAS_VALIDAS:
        raise ErroValidacao("Categoria inválida. Válidas: " + str(CATEGORIAS_VALIDAS))

    return {"nome": nome, "descricao": descricao, "preco": preco, "estoque": estoque, "categoria": categoria}


def validar_filtros_busca(args):
    filtros = {"termo": args.get("q", ""), "categoria": args.get("categoria", None)}
    for campo in ("preco_min", "preco_max"):
        valor = args.get(campo, None)
        if valor:
            try:
                valor = float(valor)
            except ValueError:
                raise ErroValidacao(f"Parâmetro {campo} deve ser um número") from None
        filtros[campo] = valor
    return filtros


def validar_usuario(dados):
    dados = _exigir_objeto(dados)
    nome = dados.get("nome", "")
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not nome or not email or not senha:
        raise ErroValidacao("Nome, email e senha são obrigatórios")
    if not all(isinstance(valor, str) for valor in (nome, email, senha)):
        raise ErroValidacao("Nome, email e senha devem ser texto")
    return {"nome": nome, "email": email, "senha": senha, "tipo": dados.get("tipo")}


def validar_login(dados):
    if not isinstance(dados, dict):
        raise ErroValidacao(DADOS_INVALIDOS)
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not email or not senha or not isinstance(email, str) or not isinstance(senha, str):
        raise ErroValidacao("Email e senha são obrigatórios")
    return email, senha


def validar_pedido(dados):
    dados = _exigir_objeto(dados)
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])
    if not usuario_id:
        raise ErroValidacao("Usuario ID é obrigatório")
    if not itens:
        raise ErroValidacao("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise ErroValidacao("Itens devem ser uma lista")

    usuario_id = _como_id(usuario_id)
    if usuario_id is None:
        raise ErroValidacao("Usuario ID inválido")

    itens_validos = []
    for item in itens:
        if not isinstance(item, dict) or "produto_id" not in item or "quantidade" not in item:
            raise ErroValidacao("Cada item precisa de produto_id e quantidade")
        produto_id = _como_id(item["produto_id"])
        if produto_id is None:
            raise ErroValidacao("Produto ID inválido")
        quantidade = item["quantidade"]
        if not _e_inteiro(quantidade) or quantidade <= 0:
            raise ErroValidacao("Quantidade deve ser um número inteiro maior que zero")
        itens_validos.append({"produto_id": produto_id, "quantidade": quantidade})
    return usuario_id, itens_validos


def validar_status(dados):
    if not isinstance(dados, dict):
        raise ErroValidacao(DADOS_INVALIDOS)
    status = dados.get("status", "")
    if status not in STATUS_VALIDOS:
        raise ErroValidacao("Status inválido")
    return status


def validar_query_admin(dados):
    sql = dados.get("sql", "") if isinstance(dados, dict) else ""
    if not sql or not isinstance(sql, str):
        raise ErroValidacao("Query não informada")
    return sql
