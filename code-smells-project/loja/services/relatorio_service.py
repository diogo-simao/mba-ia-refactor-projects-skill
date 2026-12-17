"""Relatório de vendas e política de desconto."""
from loja.models import pedido as pedido_model

# (faturamento acima de, percentual de desconto), da maior faixa para a menor.
FAIXAS_DESCONTO = ((10000, 0.1), (5000, 0.05), (1000, 0.02))
CASAS_DECIMAIS = 2


def calcular_desconto(faturamento):
    for limite, percentual in FAIXAS_DESCONTO:
        if faturamento > limite:
            return faturamento * percentual
    return 0


def relatorio_vendas(conexao):
    resumo = pedido_model.resumo_vendas(conexao)
    total_pedidos = resumo["total_pedidos"]
    faturamento = resumo["faturamento"] if resumo["faturamento"] is not None else 0
    desconto = calcular_desconto(faturamento)
    return {
        "total_pedidos": total_pedidos,
        "faturamento_bruto": round(faturamento, CASAS_DECIMAIS),
        "desconto_aplicavel": round(desconto, CASAS_DECIMAIS),
        "faturamento_liquido": round(faturamento - desconto, CASAS_DECIMAIS),
        "pedidos_pendentes": resumo["pendentes"],
        "pedidos_aprovados": resumo["aprovados"],
        "pedidos_cancelados": resumo["cancelados"],
        "ticket_medio": round(faturamento / total_pedidos, CASAS_DECIMAIS) if total_pedidos > 0 else 0,
    }
