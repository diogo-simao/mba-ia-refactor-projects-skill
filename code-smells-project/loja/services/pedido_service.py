from loja.database.conexao import transacao
from loja.erros import ErroValidacao, NaoEncontrado
from loja.models import pedido as pedido_model
from loja.models import produto as produto_model
from loja.models import usuario as usuario_model
from loja.services import notificacao_service


def criar_pedido(db, usuario_id, itens):
    """Confere usuário, produtos e estoque, grava pedido e itens e baixa o estoque numa transação."""
    with transacao(db):
        if not usuario_model.existe(db, usuario_id):
            raise ErroValidacao("Usuário não encontrado", sucesso=False)

        produtos = produto_model.buscar_por_ids(db, [item["produto_id"] for item in itens])
        total = 0
        reservado = {}
        for item in itens:
            produto = produtos.get(item["produto_id"])
            if produto is None:
                raise ErroValidacao("Produto " + str(item["produto_id"]) + " não encontrado", sucesso=False)
            reservado[produto["id"]] = reservado.get(produto["id"], 0) + item["quantidade"]
            if produto["estoque"] < reservado[produto["id"]]:
                raise ErroValidacao("Estoque insuficiente para " + produto["nome"], sucesso=False)
            total = total + (produto["preco"] * item["quantidade"])

        pedido_id = pedido_model.criar(db, usuario_id, total)
        for item in itens:
            preco_unitario = produtos[item["produto_id"]]["preco"]
            pedido_model.adicionar_item(db, pedido_id, item["produto_id"], item["quantidade"], preco_unitario)
            produto_model.baixar_estoque(db, item["produto_id"], item["quantidade"])

    notificacao_service.pedido_criado(pedido_id, usuario_id)
    return {"pedido_id": pedido_id, "total": total}


def atualizar_status(db, pedido_id, status):
    with transacao(db):
        if not pedido_model.existe(db, pedido_id):
            raise NaoEncontrado("Pedido não encontrado")
        pedido_model.atualizar_status(db, pedido_id, status)
    notificacao_service.status_alterado(pedido_id, status)
