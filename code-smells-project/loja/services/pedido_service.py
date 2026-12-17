"""Regras de pedido que cruzam pedido, produto e usuário."""
from loja.database.conexao import transacao
from loja.erros import ErroValidacao, NaoEncontrado
from loja.models import pedido as pedido_model
from loja.models import produto as produto_model
from loja.models import usuario as usuario_model
from loja.services import notificacao_service
from loja.validacao import e_inteiro, para_id


def validar_pedido(dados):
    if not dados:
        raise ErroValidacao("Dados inválidos")
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])
    if not usuario_id:
        raise ErroValidacao("Usuario ID é obrigatório")
    if not itens:
        raise ErroValidacao("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise ErroValidacao("Dados inválidos")
    usuario_id = para_id(usuario_id)
    if usuario_id is None:
        raise ErroValidacao("Usuario ID inválido")
    return usuario_id, [_validar_item(item) for item in itens]


def _validar_item(item):
    produto_id = para_id(item.get("produto_id")) if isinstance(item, dict) else None
    if produto_id is None:
        raise ErroValidacao("Produto inválido", sucesso=False)
    quantidade = item.get("quantidade")
    if not e_inteiro(quantidade) or quantidade <= 0:
        raise ErroValidacao("Quantidade inválida", sucesso=False)
    return {"produto_id": produto_id, "quantidade": quantidade}


def criar_pedido(conexao, usuario_id, itens, notificador=notificacao_service):
    if not usuario_model.existe(conexao, usuario_id):
        raise ErroValidacao("Usuário não encontrado", sucesso=False)

    # BEGIN IMMEDIATE: a conferência de estoque e a baixa acontecem sem outra escrita no meio.
    with transacao(conexao, imediata=True):
        produtos = produto_model.buscar_por_ids(conexao, [item["produto_id"] for item in itens])
        total = 0
        reservado = {}
        for item in itens:
            produto_id, quantidade = item["produto_id"], item["quantidade"]
            produto = produtos.get(produto_id)
            if produto is None:
                raise ErroValidacao("Produto " + str(produto_id) + " não encontrado", sucesso=False)
            reservado[produto_id] = reservado.get(produto_id, 0) + quantidade
            if produto["estoque"] < reservado[produto_id]:
                raise ErroValidacao("Estoque insuficiente para " + produto["nome"], sucesso=False)
            total = total + (produto["preco"] * quantidade)

        pedido_id = pedido_model.inserir(conexao, usuario_id, total)
        pedido_model.inserir_itens(
            conexao, pedido_id,
            [(item["produto_id"], item["quantidade"], produtos[item["produto_id"]]["preco"]) for item in itens],
        )
        produto_model.baixar_estoque(conexao, [(item["produto_id"], item["quantidade"]) for item in itens])

    notificador.pedido_criado(pedido_id, usuario_id)
    return {"pedido_id": pedido_id, "total": total}


def atualizar_status(conexao, pedido_id, novo_status, notificador=notificacao_service):
    if novo_status not in pedido_model.STATUS_VALIDOS:
        raise ErroValidacao("Status inválido")
    if not pedido_model.atualizar_status(conexao, pedido_id, novo_status):
        raise NaoEncontrado("Pedido não encontrado")
    notificador.status_alterado(pedido_id, novo_status)
